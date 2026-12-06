"""Word-level script accuracy: STT transcript vs. the weekly locked phrase."""
from __future__ import annotations

import difflib
from dataclasses import dataclass

from .challenges import norm_text

_NUM = {"4": "four", "7": "seven", "1": "one", "2": "two", "3": "three", "20": "twenty", "21": "twenty-one"}


def tokens(s: str) -> list[str]:
    out = []
    for w in norm_text(s).replace("-", " ").split():
        w = _NUM.get(w, w).replace("'", "")
        out.extend(w.split("-"))
    return [w for w in out if w]


@dataclass
class ScriptResult:
    accuracy: float      # 0..1
    recall: float        # share of phrase words said, in order
    precision: float     # share of spoken words that belong to the phrase
    matched: int
    phrase_words: int
    spoken_words: int
    missed: list[str]
    extra: list[str]


def score_script(phrase: str, transcript: str) -> ScriptResult:
    p, t = tokens(phrase), tokens(transcript or "")
    if not p:
        return ScriptResult(0, 0, 0, 0, 0, len(t), [], t)
    sm = difflib.SequenceMatcher(None, p, t, autojunk=False)
    matched = sum(b.size for b in sm.get_matching_blocks())
    missed, extra = [], []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag in ("delete", "replace"):
            missed += p[i1:i2]
        if tag in ("insert", "replace"):
            extra += t[j1:j2]
    recall = matched / len(p)
    precision = matched / len(t) if t else 0.0
    acc = 0.8 * recall + 0.2 * precision
    return ScriptResult(round(acc, 4), round(recall, 4), round(precision, 4), matched, len(p), len(t), missed, extra)
