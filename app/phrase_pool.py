"""The shared phrase pool: exactly 100 verified quotes by U.S. presidents, ranked 1..100 by how widely the
general public recognizes them (our estimate, not survey data). Every celebrity profile reuses them.

app/content/phrase_pool.json is the source of truth. Each entry carries its attribution (president, work,
year), its recognition rank and a short public-domain basis note. scripts/assign_pool_phrases.py maps every
celebrity profile in celebrity_bank.json (and the weekly challenge) onto these entries.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional

from .challenges import norm_text

POOL_PATH = Path(__file__).resolve().parent / "content" / "phrase_pool.json"

# Words per second at a profile's average rate (rate_sps is syllables per second, about 1.3 per word).
SYLLABLES_PER_WORD = 1.3
MIN_SECONDS, MAX_SECONDS = 5.0, 21.0

# Never allowed in the pool. Checked against text, author, work and source of every entry.
EXCLUDED_MARKERS = (
    "i have a dream", "martin luther king", "mlk", "king estate",
    "shakespeare", "king james", "nursery", "mother goose",
    "lyrics", "song lyric", "movie", "tv show", "neil armstrong", "nasa",
)


@dataclass(frozen=True)
class PoolPhrase:
    id: str
    text: str
    author: str
    work: str
    year: str
    kind: str
    source: str
    source_url: Optional[str]
    basis: str
    word_count: int
    rank: int = 0
    date: str = ""

    def seconds_at(self, rate_sps_mid: float) -> float:
        wps = rate_sps_mid / SYLLABLES_PER_WORD
        return self.word_count / wps if wps > 0 else float("inf")

    def phrase_object(self) -> dict[str, Any]:
        """The `phrase` object stored on a bank or challenge profile."""
        obj: dict[str, Any] = {
            "text": self.text, "source": self.source, "source_url": self.source_url,
            "pool_id": self.id, "author": self.author, "work": self.work, "year": self.year,
            "kind": self.kind, "public_domain_basis": self.basis, "rank": self.rank,
            "modern_language": True, "text_verified": True,
        }
        return {k: v for k, v in obj.items() if v is not None}


def load_pool(path: Path = POOL_PATH) -> list[PoolPhrase]:
    raw = json.loads(Path(path).read_text())
    out = []
    for e in raw["phrases"]:
        out.append(PoolPhrase(
            id=e["id"], text=e["text"], author=e["author"], work=e["work"], year=str(e["year"]), kind=e["kind"],
            source=e["source"], source_url=e.get("source_url"), basis=e["public_domain_basis"],
            word_count=len(norm_text(e["text"]).split()), rank=int(e.get("rank") or 0), date=str(e.get("date") or ""),
        ))
    return out


_POOL_CACHE: dict = {}


def pool_by_id(path: Path = POOL_PATH) -> dict[str, PoolPhrase]:
    path = Path(path)
    try:
        st = path.stat()
        key = (str(path), st.st_mtime_ns, st.st_size)
    except OSError:
        return {}
    if key not in _POOL_CACHE:
        _POOL_CACHE.clear()
        _POOL_CACHE[key] = {p.id: p for p in load_pool(path)}
    return _POOL_CACHE[key]


POOL_SIZE = 100


def pool_cards(path: Path = POOL_PATH) -> list[dict[str, Any]]:
    """The 100 quotes, best recognized first, as plain JSON for the Create Your Own text picker."""
    out = []
    for p in sorted(load_pool(path), key=lambda p: p.rank):
        out.append({"id": p.id, "rank": p.rank, "pool_size": POOL_SIZE, "text": p.text, "author": p.author, "work": p.work,
                    "year": p.year, "source": p.source, "source_url": p.source_url, "basis": p.basis, "word_count": p.word_count})
    return out
