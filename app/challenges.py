"""Weekly, data-driven challenge config: one JSON file per week in challenges/."""
from __future__ import annotations

import datetime as dt
import difflib
import json
import re
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional

ALLOWED_CLIP_LICENSES = {"CC BY", "CC BY 3.0", "CC BY 4.0", "CC BY-SA", "CC BY-SA 3.0", "CC BY-SA 4.0",
                         "CC0", "Public domain", "Public domain (US federal government work)"}
NUMBER_WORDS = {"one": "1", "first": "1", "won": "1", "two": "2", "second": "2", "too": "2",
                "three": "3", "third": "3", "tree": "3"}


class ChallengeError(ValueError):
    pass


def norm_text(s: str) -> str:
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = s.lower().replace("\u2019", "'")
    s = re.sub(r"[^a-z0-9' ]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def sentence_count(text: str) -> int:
    """Count sentences. A phrase may be 1-2 sentences, 3 max."""
    t = re.sub(r"\b(Mr|Mrs|Ms|Dr|St|Jr|Sr)\.", r"\1", (text or "").strip())  # "Mr. Gorbachev" is not a sentence end
    if not t:
        return 0
    parts = re.findall(r"[^.!?]+[.!?]+|[^.!?]+$", t)
    return len([p for p in parts if p.strip()])


PHRASE_META_KEYS = ("pool_id", "author", "work", "year", "kind", "public_domain_basis", "source_url", "rank")


def phrase_meta_from(ph: Any) -> dict[str, Any]:
    """Attribution fields carried on a phrase object (from the shared phrase pool)."""
    if not isinstance(ph, dict):
        return {}
    return {k: ph[k] for k in PHRASE_META_KEYS if ph.get(k)}


def clip_duration_s(clip: dict[str, Any]) -> Optional[float]:
    if clip.get("start_s") is not None and clip.get("end_s") is not None:
        return float(clip["end_s"]) - float(clip["start_s"])
    if clip.get("duration_s") is not None:
        return float(clip["duration_s"])
    return None


@dataclass
class Celebrity:
    id: str
    name: str
    aliases: list[str]
    dtmf: str
    phrase: str
    phrase_source: str
    reference_clip: Optional[dict[str, Any]]
    style_rubric: dict[str, Any]
    delivery_profile: dict[str, list[float]]
    # Attribution for the line: pool_id, author, work, year, basis, source_url (all optional).
    phrase_meta: dict[str, Any] = field(default_factory=dict)

    @property
    def has_reference(self) -> bool:
        return bool(self.reference_clip and self.reference_clip.get("path"))


@dataclass
class Challenge:
    week_id: str
    title: str
    starts: dt.date
    ends: Optional[dt.date]
    celebrities: list[Celebrity]
    scoring_overrides: Optional[dict[str, Any]]
    source_file: Path

    def get(self, celeb_id: str) -> Optional[Celebrity]:
        return next((c for c in self.celebrities if c.id == celeb_id), None)

    def match(self, utterance: str) -> Optional[Celebrity]:
        """Match a caller's spoken or keyed choice (name in any case/form, alias, digit, ordinal)."""
        t = norm_text(utterance or "")
        if not t:
            return None
        for c in self.celebrities:
            if t == c.dtmf:
                return c
        words = t.split()
        # full-name / alias containment (longest alias first)
        scored = []
        for c in self.celebrities:
            for a in sorted({norm_text(c.name), *map(norm_text, c.aliases)}, key=len, reverse=True):
                if a and re.search(rf"\b{re.escape(a)}\b", t):
                    scored.append((len(a), c))
                    break
        if scored:
            scored.sort(key=lambda x: -x[0])
            if len(scored) == 1 or scored[0][0] > scored[1][0]:
                return scored[0][1]
            return None  # ambiguous
        for w in words:
            d = NUMBER_WORDS.get(w, w if w.isdigit() else None)
            if d:
                hit = [c for c in self.celebrities if c.dtmf == d]
                if hit:
                    return hit[0]
        # fuzzy match on names/aliases
        best, best_r = None, 0.0
        for c in self.celebrities:
            for a in [c.name, *c.aliases]:
                r = difflib.SequenceMatcher(None, t, norm_text(a)).ratio()
                if r > best_r:
                    best, best_r = c, r
        return best if best_r >= 0.72 else None


def _validate(raw: dict[str, Any], path: Path, root: Path) -> None:
    for k in ("week_id", "starts", "celebrities"):
        if k not in raw:
            raise ChallengeError(f"{path.name}: missing '{k}'")
    celebs = raw["celebrities"]
    if len(celebs) != 3:
        raise ChallengeError(f"{path.name}: each week needs exactly 3 celebrities")
    shared = raw.get("shared_phrase")
    seen_dtmf = set()
    for c in celebs:
        for k in ("id", "name", "dtmf", "style_rubric", "delivery_profile"):
            if k not in c:
                raise ChallengeError(f"{path.name}: celebrity missing '{k}'")
        if c["dtmf"] in seen_dtmf:
            raise ChallengeError(f"{path.name}: duplicate dtmf {c['dtmf']}")
        seen_dtmf.add(c["dtmf"])
        clip = c.get("reference_clip")
        phrase = (clip or {}).get("transcript") or (c.get("phrase") or {}).get("text") or (shared or {}).get("text")
        if not phrase:
            raise ChallengeError(f"{path.name}: {c['id']} has no phrase (phrase, shared_phrase, or clip transcript)")
        n = len(norm_text(phrase).split())
        if n < 8:
            raise ChallengeError(f"{path.name}: {c['id']} phrase has {n} words; need a real 1-3 sentence line")
        sc = sentence_count(phrase)
        if not 1 <= sc <= 3:
            raise ChallengeError(f"{path.name}: {c['id']} phrase has {sc} sentences; allow 1-2, max 3")
        if clip:
            for k in ("path", "source_url", "license", "attribution", "transcript", "start_s", "end_s"):
                if clip.get(k) is None or clip.get(k) == "":
                    raise ChallengeError(f"{path.name}: {c['id']} reference_clip missing '{k}'")
            if clip["license"] not in ALLOWED_CLIP_LICENSES:
                raise ChallengeError(f"{path.name}: {c['id']} clip license '{clip['license']}' not allowed")
            if "youtube.com" in clip["source_url"] and not str(clip["license"]).startswith("CC"):
                raise ChallengeError(f"{path.name}: YouTube clips must be Creative Commons licensed")
            if float(clip["end_s"]) <= float(clip["start_s"]):
                raise ChallengeError(f"{path.name}: {c['id']} clip end_s must be after start_s")
            dur = clip_duration_s(clip)
            if dur is None or not 10 <= dur <= 21:
                raise ChallengeError(f"{path.name}: {c['id']} clip must be 10-21 s (got {dur})")


def load_challenge(path: Path, root: Optional[Path] = None) -> Challenge:
    root = root or path.parent.parent
    raw = json.loads(path.read_text())
    _validate(raw, path, root)
    shared = raw.get("shared_phrase") or {}
    celebs = []
    for c in raw["celebrities"]:
        clip = c.get("reference_clip")
        meta: dict[str, Any] = {}
        if clip:
            phrase, src = clip["transcript"], f"Reference clip: {clip['attribution']} ({clip['license']})"
            p = Path(clip["path"])
            clip = {**clip, "path": str(p if p.is_absolute() else root / p),
                    "duration_s": clip_duration_s(clip)}
        elif c.get("phrase"):
            phrase, src = c["phrase"]["text"], c["phrase"].get("source", "")
            meta = phrase_meta_from(c["phrase"])
        else:
            phrase, src = shared["text"], shared.get("source", "")
            meta = phrase_meta_from(shared)
        celebs.append(Celebrity(id=c["id"], name=c["name"], aliases=c.get("aliases", []), dtmf=str(c["dtmf"]),
                                phrase=phrase, phrase_source=src, reference_clip=clip,
                                style_rubric=c["style_rubric"], delivery_profile=c["delivery_profile"],
                                phrase_meta=meta))
    return Challenge(week_id=raw["week_id"], title=raw.get("title", raw["week_id"]),
                     starts=dt.date.fromisoformat(raw["starts"]),
                     ends=dt.date.fromisoformat(raw["ends"]) if raw.get("ends") else None,
                     celebrities=celebs, scoring_overrides=raw.get("scoring_overrides"), source_file=path)


def load_all(challenges_dir: Path) -> list[Challenge]:
    out = [load_challenge(p, challenges_dir.parent) for p in sorted(challenges_dir.glob("*.json"))]
    ids = [c.week_id for c in out]
    if len(ids) != len(set(ids)):
        raise ChallengeError("duplicate week_id across challenge files")
    return sorted(out, key=lambda c: c.starts)


def current_challenge(challenges_dir: Path, today: Optional[dt.date] = None) -> Challenge:
    """The newest week whose start date has passed; the earliest week if none has started yet."""
    today = today or dt.date.today()
    weeks = load_all(challenges_dir)
    if not weeks:
        raise ChallengeError("no challenge files found")
    started = [w for w in weeks if w.starts <= today]
    return started[-1] if started else weeks[0]
