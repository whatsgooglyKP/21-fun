"""Celebrity pool for the Generate screen.

Reads the committed bank at app/content/celebrity_bank.json (override with
CELEBRITY_BANK). Falls back to the current week's three challenge profiles if
the file is missing or unreadable.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Iterable, Optional

from .challenges import ALLOWED_CLIP_LICENSES, Celebrity, Challenge, clip_duration_s, phrase_meta_from, sentence_count

DEFAULT_PROFILE = {
    "rate_sps": [2.5, 4.5],
    "pitch_var_st": [1.5, 6.0],
    "pause_ratio": [0.08, 0.35],
    "energy_var_db": [4.0, 12.0],
}
DEFAULT_RUBRIC = {
    "summary": "A recognizable public speaking style.",
    "traits": ["clear diction", "committed delivery"],
    "avoid": ["famous film lines", "slurs or mocking any group"],
}


def _phrase(raw: dict[str, Any]) -> tuple[str, str]:
    clip = raw.get("reference_clip") or {}
    if clip.get("transcript"):
        src = f"Reference clip: {clip.get('attribution', '')} ({clip.get('license', '')})".strip()
        return clip["transcript"], src
    ph = raw.get("phrase")
    if isinstance(ph, str):
        return ph, str(raw.get("phrase_source") or raw.get("source") or "")
    if isinstance(ph, dict) and ph.get("text"):
        return ph["text"], str(ph.get("source") or "")
    if raw.get("text"):
        return str(raw["text"]), str(raw.get("source") or "")
    return "", ""


def _clip(raw: dict[str, Any], root: Path) -> Optional[dict[str, Any]]:
    clip = raw.get("reference_clip")
    if not clip or not clip.get("path"):
        return None
    if clip.get("license") and clip["license"] not in ALLOWED_CLIP_LICENSES:
        return None
    p = Path(clip["path"])
    out = {**clip, "path": str(p if p.is_absolute() else root / p)}
    dur = clip_duration_s(out)
    if dur is not None:
        out["duration_s"] = dur
    return out


def celebrity_from_dict(raw: dict[str, Any], root: Path, dtmf: str = "") -> Optional[Celebrity]:
    cid = str(raw.get("id") or "").strip()
    name = str(raw.get("name") or "").strip()
    phrase, src = _phrase(raw)
    if not cid or not name or not phrase:
        return None
    # 1-3 sentences, or up to 4 short ones for a verified pool quote (e.g. Truman's "pass the buck" passage)
    ph_obj = raw.get("phrase")
    if sentence_count(phrase) > (4 if isinstance(ph_obj, dict) and ph_obj.get("pool_id") else 3):
        return None
    aliases = raw.get("aliases") or []
    if isinstance(aliases, str):
        aliases = [aliases]
    rubric = raw.get("style_rubric") or DEFAULT_RUBRIC
    profile = raw.get("delivery_profile") or DEFAULT_PROFILE
    for key, default in DEFAULT_PROFILE.items():
        profile.setdefault(key, default)
    return Celebrity(
        id=cid, name=name, aliases=list(aliases), dtmf=str(raw.get("dtmf") or dtmf),
        phrase=phrase, phrase_source=src, reference_clip=_clip(raw, root),
        style_rubric=rubric, delivery_profile=profile,
        phrase_meta=phrase_meta_from(raw.get("phrase")) if not raw.get("reference_clip") else {},
    )


def _items(raw: Any) -> list[dict[str, Any]]:
    if isinstance(raw, list):
        return [x for x in raw if isinstance(x, dict)]
    if isinstance(raw, dict):
        for k in ("celebrities", "profiles", "people", "bank"):
            if isinstance(raw.get(k), list):
                return [x for x in raw[k] if isinstance(x, dict)]
    return []


_BANK_CACHE: dict = {}


def load_bank_file(path: Path, root: Optional[Path] = None) -> list[Celebrity]:
    """Parse the bank once per file version (path + mtime + size) so a 1,000-entry JSON isn't re-read per request."""
    if not path.exists():
        return []
    try:
        st = path.stat()
    except OSError:
        return []
    key = (str(path), st.st_mtime_ns, st.st_size, str(root))
    if key not in _BANK_CACHE:
        if len(_BANK_CACHE) > 8:
            _BANK_CACHE.clear()
        _BANK_CACHE[key] = _load_bank_file(path, root)
    return list(_BANK_CACHE[key])


def _load_bank_file(path: Path, root: Optional[Path] = None) -> list[Celebrity]:
    try:
        raw = json.loads(path.read_text())
    except (OSError, json.JSONDecodeError):
        return []
    if root is None:
        # app/content/celebrity_bank.json or data/celebrity-bank/celebrity_bank.json -> project root
        if path.parent.name in {"content", "celebrity-bank"}:
            root = path.parent.parent.parent if path.parent.name == "celebrity-bank" or path.parent.parent.name == "app" else path.parent.parent
        else:
            root = path.parent
    out, seen = [], set()
    for item in _items(raw):
        c = celebrity_from_dict(item, root)
        if c and c.id not in seen:
            seen.add(c.id)
            out.append(c)
    return out


_META_CACHE: dict = {}


def load_bank_meta(path: Path) -> dict[str, dict[str, Any]]:
    """id -> {category, era, accent} straight from the bank file, for the Create Your Own picker (cached per file version)."""
    try:
        st = path.stat()
    except OSError:
        return {}
    key = (str(path), st.st_mtime_ns, st.st_size)
    if key not in _META_CACHE:
        _META_CACHE.clear()
        try:
            raw = json.loads(path.read_text())
        except (OSError, json.JSONDecodeError):
            raw = {}
        _META_CACHE[key] = {str(x.get("id")): {"category": x.get("category") or "", "era": x.get("era") or "",
                                               "accent": x.get("accent") or ""} for x in _items(raw)}
    return _META_CACHE[key]


def picker_card(c: Celebrity, meta: Optional[dict[str, Any]] = None) -> dict[str, Any]:
    """Compact JSON for the Create Your Own celebrity picker (no phrase, so 1,000 of them stay small)."""
    meta = meta or {}
    return {
        "id": c.id, "name": c.name, "category": meta.get("category", ""), "era": meta.get("era", ""),
        "accent": meta.get("accent", ""), "summary": (c.style_rubric or {}).get("summary", ""),
        "rate_sps": (c.delivery_profile or {}).get("rate_sps") or list(DEFAULT_PROFILE["rate_sps"]),
        "aliases": [a for a in (c.aliases or []) if a.lower() != c.name.lower()][:4],
    }


def generator_pool(bank_path: Path, weekly: Challenge, root: Optional[Path] = None) -> list[Celebrity]:
    """Bank profiles when the file is present and valid; otherwise the weekly three."""
    bank = load_bank_file(bank_path, root)
    if bank:
        # Weekly profiles win on id collision so the challenge set is consistent.
        by_id = {c.id: c for c in bank}
        for c in weekly.celebrities:
            by_id[c.id] = c
        # Keep weekly three first, then the rest of the bank in file order.
        ordered = list(weekly.celebrities)
        seen = {c.id for c in ordered}
        ordered.extend(c for c in bank if c.id not in seen)
        return ordered
    return list(weekly.celebrities)


def public_card(c: Celebrity) -> dict[str, Any]:
    """JSON for the client. Never includes a reference-clip path or audio URL."""
    card = {
        "id": c.id,
        "name": c.name,
        "phrase": c.phrase,
        "phrase_id": (c.phrase_meta or {}).get("pool_id"),
        "phrase_source": c.phrase_source,
        "style_summary": (c.style_rubric or {}).get("summary", ""),
        "has_reference": c.has_reference,
        "dtmf": c.dtmf or None,
        "rate_sps": (c.delivery_profile or {}).get("rate_sps") or list(DEFAULT_PROFILE["rate_sps"]),
    }
    meta = c.phrase_meta or {}
    if meta:
        # Who wrote or said the line, from the shared phrase pool (shown on the cards).
        card["author"] = meta.get("author")
        card["work"] = meta.get("work")
        card["year"] = meta.get("year")
        card["basis"] = meta.get("public_domain_basis")
        if meta.get("rank"):
            card["rank"] = meta["rank"]
            card["pool_size"] = 100
        if meta.get("source_url"):
            card["source_url"] = meta["source_url"]
    if c.has_reference and c.reference_clip:
        card["attribution"] = c.reference_clip.get("attribution")
        card["license"] = c.reference_clip.get("license")
        card["source_url"] = c.reference_clip.get("source_url")
        card["license_url"] = c.reference_clip.get("license_url")
    return card


def find_in(celebs: Iterable[Celebrity], celeb_id: str) -> Optional[Celebrity]:
    return next((c for c in celebs if c.id == celeb_id), None)
