"""Basic content filter for posting. Conservative: when in doubt, don't post.

Transcript-based only (STT can miss things), so the site also has a report button
and an admin takedown endpoint.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

# Kept short and generic on purpose; extend via BLOCKLIST_EXTRA env or file in production.
_BLOCK = [
    r"f+u+c+k\w*", r"sh[i1]t\w*", r"c+u+n+t\w*", r"bitch\w*", r"asshole\w*", r"motherf\w*", r"dick(head)?s?",
    r"n[i1]gg\w*", r"f[a@]gg?[o0]?t\w*", r"retard\w*", r"sp[i1]c\b", r"ch[i1]nk\w*", r"k[i1]ke\w*", r"tr[a@]nny\w*",
    r"rape\w*", r"kill (yourself|urself)", r"\bkys\b", r"nazi\w*", r"heil",
]
_BLOCK_RE = re.compile(r"\b(" + "|".join(_BLOCK) + r")", re.IGNORECASE)
_PHONE_RE = re.compile(r"(\+?\d[\d\s().-]{8,}\d)")
_EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
_DIGITS_WORDS = re.compile(r"\b((zero|one|two|three|four|five|six|seven|eight|nine|oh)\b[\s,-]*){7,}", re.IGNORECASE)


@dataclass
class FilterResult:
    ok: bool
    reasons: list[str]


def check(transcript: str) -> FilterResult:
    t = transcript or ""
    reasons = []
    if _BLOCK_RE.search(t):
        reasons.append("blocked_language")
    if _PHONE_RE.search(t) or _DIGITS_WORDS.search(t):
        reasons.append("possible_phone_number")
    if _EMAIL_RE.search(t):
        reasons.append("possible_email")
    return FilterResult(ok=not reasons, reasons=reasons)
