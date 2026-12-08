#!/usr/bin/env python3
"""Build app/content/phrase_pool.json: exactly 100 verified presidential quotes, ranked 1..100.

Reads scripts/presidential_candidates.py (text + our recognition ORDER) and the source check written by
scripts/verify_pool_sources.py. Anything not verified word for word is left out. Then run
scripts/assign_pool_phrases.py to map the 1,000 profiles and the weekly challenge onto the pool.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from app.challenges import norm_text, sentence_count  # noqa: E402
from app.phrase_pool import POOL_PATH  # noqa: E402
from presidential_candidates import E, ORDER, POOL_SIZE  # noqa: E402

VERIFY = ROOT / "docs" / "presidential-pool-verification.json"

BASIS = {
    "fed": "Federal government work (17 U.S.C. § 105): said or written by the U.S. President in his official duties, so there is no copyright.",
    "fedage": "Said or written by the President in his official duties (a federal government work, 17 U.S.C. § 105), and published before 1931, so it is public domain either way.",
    "age": "Published in {year}, before 1931, so it is public domain in the U.S. by age. It was said outside his time as President, so we rely on age, not on 17 U.S.C. § 105.",
}


def main() -> None:
    ver = json.loads(VERIFY.read_text())
    by_id = {e["id"]: e for e in E}
    kept, cut = [], []
    for rank, pid in enumerate(ORDER, start=1):
        e, v = by_id[pid], ver[pid]
        if v["status"] != "verified":
            cut.append((pid, "not verified word for word against a source"))
            continue
        if len(kept) < POOL_SIZE:
            kept.append((e, v))
        else:
            cut.append((pid, "less recognized than the 100 kept (rank cap)"))
    phrases = []
    for i, (e, v) in enumerate(kept, start=1):
        year = e["date"][:4]
        phrases.append({
            "id": e["id"], "rank": i, "text": e["text"], "author": e["president"], "work": e["work"], "year": year,
            "date": e["date"], "kind": e["kind"], "delivery": e["delivery"],
            "source": f"{e['president']}, {e['work']}, {year} (public domain)", "source_url": v["url"],
            "public_domain_basis": BASIS[e["basis"]].format(year=year),
            "word_count": len(norm_text(e["text"]).split()), "sentence_count": sentence_count(e["text"]),
            "verification": "Checked word for word against the cited source text on 2026-12-08.",
        })
    out = {
        "schema_version": 2,
        "count": len(phrases),
        "policy": {
            "scope": "Quotes by U.S. presidents only: no nursery rhymes, proverbs, movie or TV lines, song lyrics, or non-president officials.",
            "copyright": ("Official presidential addresses and remarks are U.S. federal government works (17 U.S.C. § 105), so they have no "
                          "copyright. Campaign speeches, books, private remarks and anything uncertain were left out. A few lines said before "
                          "or outside the presidency are included only because they were published before 1931 (public domain by age)."),
            "ranking": ("rank 1 = most widely recognized by the general U.S. public, 100 = least. This is OUR ESTIMATE of how iconic "
                        "and often quoted each line is. It is not survey data."),
            "assignment": ("Celebrity profiles are assigned lines weighted toward the more recognized ones (rank 1 about 4x as likely as "
                           "rank 100); every line is used by at least one profile and fits the profile's pace (5 to 21 seconds)."),
        },
        "phrases": phrases,
    }
    POOL_PATH.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n")
    print(f"{len(phrases)} quotes written; cut: {len(cut)}")
    for pid, why in cut:
        print("  cut", pid, "-", why)


if __name__ == "__main__":
    main()
