"""The shared phrase pool: ~30 short, widely known, public-domain lines that every celebrity profile reuses.

app/content/phrase_pool.json is the source of truth. Each entry carries its attribution (author, work,
year) and a short public-domain basis note. scripts/assign_pool_phrases.py maps every celebrity profile
in celebrity_bank.json (and the weekly challenge) onto these entries.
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
    "shakespeare", "king james",
    "lyrics", "song lyric", "movie", "film", "tv show", "television",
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

    def seconds_at(self, rate_sps_mid: float) -> float:
        wps = rate_sps_mid / SYLLABLES_PER_WORD
        return self.word_count / wps if wps > 0 else float("inf")

    def phrase_object(self) -> dict[str, Any]:
        """The `phrase` object stored on a bank or challenge profile."""
        obj: dict[str, Any] = {
            "text": self.text, "source": self.source, "source_url": self.source_url,
            "pool_id": self.id, "author": self.author, "work": self.work, "year": self.year,
            "kind": self.kind, "public_domain_basis": self.basis,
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
            word_count=len(norm_text(e["text"]).split()),
        ))
    return out


def pool_by_id(path: Path = POOL_PATH) -> dict[str, PoolPhrase]:
    return {p.id: p for p in load_pool(path)}
