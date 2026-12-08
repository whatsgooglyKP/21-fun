"""Glue between the web app, storage, and the scoring pipeline."""
from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from typing import Optional

from .audio_convert import MIN_TAKE_SECONDS, to_wav, wav_duration_s
from .audio_features import AudioFeatures, extract, trim_wav_trailing_silence
from .bank import find_in, generator_pool
from .challenges import Celebrity, Challenge, current_challenge, load_all
from .config import Settings
from . import content_filter
from .copy import verdict_line
from .db import DB
from .llm import LLMProvider, make_provider
from .phrase_pool import pool_by_id
from .scoring import load_scoring_config, score_take
from .security import hash_value
from .stt import Transcriber, make_transcriber


class Hotline:
    def __init__(self, settings: Settings, llm: Optional[LLMProvider] = None, transcriber: Optional[Transcriber] = None):
        self.s = settings
        self.db = DB(settings.database_path)
        self.llm = llm or make_provider(settings.llm_provider, settings.llm_model)
        self.transcriber = transcriber or make_transcriber(settings.take_stt, settings.whisper_model)
        self.s.recordings_dir.mkdir(parents=True, exist_ok=True)
        self._ref_cache: dict[str, AudioFeatures] = {}

    def challenge(self) -> Challenge:
        return current_challenge(self.s.challenges_dir)

    def challenge_for_week(self, week_id: str) -> Optional[Challenge]:
        return next((c for c in load_all(self.s.challenges_dir) if c.week_id == week_id), None)

    @property
    def scoring_cfg(self) -> dict:
        return load_scoring_config(self.s.scoring_config, self.challenge().scoring_overrides)

    def pool(self) -> list[Celebrity]:
        return generator_pool(self.s.celebrity_bank, self.challenge(), self.s.challenges_dir.parent)

    def find_celebrity(self, celeb_id: str) -> Optional[Celebrity]:
        return find_in(self.pool(), celeb_id) or find_in(self.challenge().celebrities, celeb_id)

    def with_quote(self, celeb: Celebrity, quote_id: Optional[str]) -> Celebrity:
        """Create Your Own: the locked celebrity's voice profile, reading the locked presidential quote."""
        if not quote_id:
            return celeb
        q = pool_by_id().get(quote_id)
        if not q:
            raise ValueError("unknown quote")
        meta = {k: v for k, v in q.phrase_object().items()
                if k in ("pool_id", "author", "work", "year", "kind", "public_domain_basis", "source_url", "rank")}
        return replace(celeb, phrase=q.text, phrase_source=q.source, reference_clip=None, phrase_meta=meta)

    def caller_hash(self, raw_id: str) -> str:
        return hash_value(raw_id, self.s.caller_hash_salt)

    def start_take(self, week_id: str, celebrity_id: str, caller_hash: str, origin: str = "generator",
                   celebrity_name: str = "", quote_id: Optional[str] = None) -> str:
        tid = self.db.create_take(week_id, celebrity_id, caller_hash)
        self.db.update_take(tid, origin=origin, celebrity_name=celebrity_name, quote_id=quote_id or None)
        return tid

    def score_upload(self, take_id: str, upload_path: Path, heard: Optional[str] = None) -> Optional[dict]:
        take = self.db.get_take(take_id)
        if not take or take["status"] not in ("recording", "failed"):
            return None
        if take["status"] == "private":
            return None
        self.db.update_take(take_id, status="scoring")
        try:
            wav = self.s.recordings_dir / f"{take_id}.wav"
            to_wav(upload_path, wav)
            self.db.update_take(take_id, audio_path=str(wav))
            if wav_duration_s(wav) < MIN_TAKE_SECONDS:
                self.db.update_take(take_id, status="failed", filter_reasons="too_short")
                self._delete_audio(take_id)
                return None
            # Too-short is decided on the captured length; trimming only affects scoring.
            trim_wav_trailing_silence(wav)
            transcript = take.get("transcript")
            if not transcript:
                transcript = self.transcriber.transcribe(str(wav))
            celeb = self.find_celebrity(take["celebrity_id"])
            if not celeb:
                raise ValueError("unknown celebrity")
            celeb = self.with_quote(celeb, take.get("quote_id"))
            ref = self._ref_features(celeb) if celeb.has_reference else None
            ch = self.challenge_for_week(take["week_id"]) or self.challenge()
            cfg = load_scoring_config(self.s.scoring_config, ch.scoring_overrides)
            report = score_take(str(wav), celeb, transcript, self.llm, cfg, ref_features=ref, browser_transcript=heard)
            if self.db.get_take(take_id)["status"] == "private":
                self._delete_audio(take_id)
                return None
            self.db.update_take(take_id, status="scored", transcript=transcript, score=report.to_dict(),
                                ai_score=report.total)
            return report.to_dict()
        except Exception as e:
            self.db.update_take(take_id, status="failed", filter_reasons=f"error:{type(e).__name__}")
            return None

    def _ref_features(self, celeb: Celebrity) -> Optional[AudioFeatures]:
        key = celeb.reference_clip["path"]
        p = Path(key)
        if not p.exists():
            return None
        if key not in self._ref_cache:
            self._ref_cache[key] = extract(key, max_seconds=21.5)
        return self._ref_cache[key]

    def verdict_text(self, take_id: str) -> Optional[str]:
        t = self.db.get_take(take_id)
        if not t or not t.get("score"):
            return None
        celeb = self.find_celebrity(t["celebrity_id"])
        if not celeb:
            return None
        return verdict_line(t["score"], take_id, celeb, self.scoring_cfg)

    def post_take(self, take_id: str) -> tuple[bool, list[str]]:
        t = self.db.get_take(take_id)
        if not t or t["status"] != "scored":
            return False, ["not_scored"]
        res = content_filter.check(t.get("transcript") or "")
        if not res.ok:
            self.db.update_take(take_id, status="rejected", filter_reasons=",".join(res.reasons))
            self._delete_audio(take_id)
            return False, res.reasons
        import time
        self.db.update_take(take_id, status="posted", consent_at=time.time())
        return True, []

    def keep_private(self, take_id: Optional[str]) -> None:
        if not take_id:
            return
        t = self.db.get_take(take_id)
        if t and t["status"] not in ("posted",):
            self.db.update_take(take_id, status="private")
            self._delete_audio(take_id)

    def takedown(self, take_id: str) -> bool:
        t = self.db.get_take(take_id)
        if not t:
            return False
        self.db.update_take(take_id, status="removed")
        self._delete_audio(take_id)
        return True

    def _delete_audio(self, take_id: str) -> None:
        p = self.s.recordings_dir / f"{take_id}.wav"
        if p.exists():
            p.unlink()
        self.db.update_take(take_id, audio_path=None)
