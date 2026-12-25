#!/usr/bin/env python3
"""Map every celebrity profile (and the weekly challenge) onto the shared presidential quote pool.

Deterministic: running it twice gives the same files. Each profile gets a pool quote that takes
roughly 5-21 seconds at that profile's average rate. With fewer profiles than quotes (the 44-celebrity
roster), each profile gets the best-ranked quote not yet taken, so the deck leans on the most
recognized lines. With more profiles than quotes, assignment is weighted toward the better recognized
quotes (rank 1 gets about 4x the profiles of rank 100) and every quote is used at least once.
A quote is never assigned to the president who said it.
Profile voice-style data (aliases, style_rubric, delivery_profile, ...) is never touched.

    python scripts/assign_pool_phrases.py
"""
from __future__ import annotations

import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.challenges import sentence_count  # noqa: E402
from app.phrase_pool import MAX_SECONDS, MIN_SECONDS, POOL_PATH, load_pool  # noqa: E402

BANK = ROOT / "app" / "content" / "celebrity_bank.json"
CHALLENGE = ROOT / "challenges" / "2026-W49.json"


# This week's three keep the lines they launched with (all three are in the pool).
PINNED = {"jack-nicholson": "jfk-ask-not", "jason-statham": "tr-big-stick", "morgan-freeman": "lincoln-gettysburg-open"}


def weight(rank: int, size: int = 100) -> float:
    """Share weight of a quote: 1.6 for rank 1 down to 0.4 for rank 100 (4x)."""
    return 1.6 - 1.2 * (rank - 1) / max(1, size - 1)


def mid_rate(profile: dict) -> float:
    r = (profile or {}).get("rate_sps") or [2.5, 4.5]
    return (float(r[0]) + float(r[-1])) / 2


def tie(cid: str, pid: str) -> str:
    return hashlib.sha1(f"{cid}|{pid}".encode()).hexdigest()


def assign(profiles: list[dict], pool) -> dict[str, str]:
    """profile id -> pool id. Least-used feasible phrase first; ties broken by a stable hash."""
    usage: Counter = Counter({p.id: 0 for p in pool})
    w = {p.id: weight(p.rank, len(pool)) for p in pool}
    out: dict[str, str] = {}
    for cid, pid in PINNED.items():
        if any(c["id"] == cid for c in profiles):
            out[cid] = pid
            usage[pid] += 1
    few = len(profiles) < len(pool)
    rest = [c for c in profiles if c["id"] not in out]
    # small roster: walk the deck in file order so earlier cards get the better-ranked lines
    order = rest if few else sorted(rest, key=lambda c: tie(c["id"], "order"))
    for prof in order:
        rate = mid_rate(prof.get("delivery_profile"))
        fits = [p for p in pool if MIN_SECONDS <= p.seconds_at(rate) <= MAX_SECONDS and p.author != prof.get("name")]
        if not fits:  # closest to the window
            mid = (MIN_SECONDS + MAX_SECONDS) / 2
            fits = sorted(pool, key=lambda p: abs(p.seconds_at(rate) - mid))[:5]
        # fewest profiles relative to its weight first; a quote nobody has yet always goes before the rest
        if few:
            unused = [p for p in fits if usage[p.id] == 0] or fits
            best = min(unused, key=lambda p: (p.rank, tie(prof["id"], p.id)))
        else:
            best = min(fits, key=lambda p: (usage[p.id] > 0, (usage[p.id] + 1) / w[p.id], tie(prof["id"], p.id)))
        usage[best.id] += 1
        out[prof["id"]] = best.id
    return out


def main() -> None:
    pool = load_pool()
    by_id = {p.id: p for p in pool}
    # keep the pool file's sentence/word counts honest
    raw_pool = json.loads(POOL_PATH.read_text())
    for e in raw_pool["phrases"]:
        e["word_count"] = by_id[e["id"]].word_count
        e["sentence_count"] = sentence_count(e["text"])
    raw_pool["count"] = len(raw_pool["phrases"])
    POOL_PATH.write_text(json.dumps(raw_pool, indent=2, ensure_ascii=False) + "\n")

    bank = json.loads(BANK.read_text())
    mapping = assign(bank["celebrities"], pool)
    for c in bank["celebrities"]:
        p = by_id[mapping[c["id"]]]
        c["phrase"] = p.phrase_object()
    bank["positioning"] = ("Parody. Names only: no photos, no voice cloning, no real audio, no payments. "
                           "Every profile reads one of 100 verified presidential quotes, ranked by recognition "
                           "(app/content/phrase_pool.json), never a celebrity quote.")
    bank["phrase_pool"] = "phrase_pool.json"
    BANK.write_text(json.dumps(bank, indent=2, ensure_ascii=False) + "\n")

    ch = json.loads(CHALLENGE.read_text())
    for c in ch["celebrities"]:
        c["phrase"] = by_id[mapping[c["id"]]].phrase_object()
    CHALLENGE.write_text(json.dumps(ch, indent=2, ensure_ascii=False) + "\n")

    use = Counter(mapping.values())
    print(f"{len(mapping)} profiles -> {len(use)} pool quotes (min {min(use.values())}, max {max(use.values())} profiles each)")
    print("rank 1-10 profiles:", sum(use[p.id] for p in pool if p.rank <= 10), "| rank 91-100 profiles:", sum(use[p.id] for p in pool if p.rank > 90))
    for c in ch["celebrities"]:
        print("weekly", c["id"], "->", mapping[c["id"]])


if __name__ == "__main__":
    main()
