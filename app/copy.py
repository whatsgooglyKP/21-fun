"""Host copy for on-screen and spoken verdicts. Original MC character; never imitates a celebrity."""
from __future__ import annotations

import hashlib
from typing import Any, Optional

from . import DISCLAIMER, HOST_NAME, SHOW_NAME
from .challenges import Celebrity

CHEERS = [
    "Now THAT is how you work a stage. The crowd is losing it!",
    "Chef's kiss. I'd put that on a highlight reel.",
    "Somebody check the studio, because the roof just came off!",
]
SOLID = [
    "Solid take! A little more swagger and you're on the podium.",
    "Not bad at all. The judges are nodding. Slowly. But nodding.",
    "Respectable! Your mom would vote for it twice.",
]
ROASTS = [
    "Bold choice. Wrong choice, but bold.",
    "I've heard more {name} from a parking meter. Keep practicing!",
    "That impression went into witness protection halfway through.",
    "Twenty-one seconds I will never get back. Kidding! Mostly.",
]


def reaction(score: dict, take_id: str, celeb: Celebrity, cfg: dict) -> str:
    if score.get("llm_reaction"):
        return score["llm_reaction"]
    n = int(hashlib.sha256((take_id or "").encode()).hexdigest()[:6], 16)
    total = score["total"]
    r = cfg.get("reactions", {})
    pool = CHEERS if total >= r.get("cheer_at", 75) else ROASTS if total < r.get("roast_below", 50) else SOLID
    return pool[n % len(pool)].format(name=celeb.name)


def verdict_line(score: dict, take_id: str, celeb: Celebrity, cfg: dict) -> str:
    b = score["breakdown"]
    s = score.get("script")
    words = f" You hit {s['matched']} of {s['phrase_words']} words." if s else ""
    ref = ", measured against the reference" if score["mode"] == "reference" else ""
    comp = score.get("completeness") or {}
    cut = f" {comp['message']}" if comp.get("message") else ""
    return (
        f"The judges have spoken! Your {celeb.name} scored {round(score['total'])} out of 100{ref}. "
        f"Pace {b['pace']:.0f}, energy {b['energy']:.0f}, pitch {b['pitch']:.0f}, style {b['style_match']:.0f}, out of ten."
        f"{words}{cut} {reaction(score, take_id, celeb, cfg)}"
    )


def intro_blurb() -> str:
    return (
        f"Welcome to {SHOW_NAME}. I'm {HOST_NAME}. "
        f"{DISCLAIMER} You perform in your own voice. Twenty-one seconds, then the buzzer."
    )
