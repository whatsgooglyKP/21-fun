"""Score a 21-second take out of 100.

With a hidden reference clip:  reference_similarity 40 | script_accuracy 20 | style 25 | commitment 15
Without one:                   delivery_profile 40     | script_accuracy 20 | style 25 | commitment 15
Weights live in config/scoring.json (overridable per week).

Two things make grading tough:
  * a difficulty curve: every component value is raised to `difficulty.exponent` (>1), so average takes land lower;
  * a completeness multiplier (see `completeness`): the whole line has to be read, or the total is cut steeply.
"""
from __future__ import annotations

import json
import math
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Optional

from . import content_filter
from .audio_features import AudioFeatures, dtw_distance, extract
from .challenges import Celebrity
from .llm import LLMProvider, MockProvider
from .script_match import ScriptResult, score_script


def load_scoring_config(path: Path, overrides: Optional[dict] = None) -> dict:
    cfg = json.loads(Path(path).read_text())
    if overrides:
        for k, v in overrides.items():
            cfg[k] = {**cfg.get(k, {}), **v} if isinstance(v, dict) and isinstance(cfg.get(k), dict) else v
    return cfg


def _clip01(v: float) -> float:
    return max(0.0, min(1.0, float(v)))


def range_score(v: float, lo: float, hi: float) -> float:
    """1.0 at the middle of the profile range, 0.75 at its edges, then a steep fall-off outside it."""
    if lo <= v <= hi:
        mid, half = (lo + hi) / 2, max((hi - lo) / 2, 1e-6)
        return 1.0 - 0.25 * ((v - mid) / half) ** 2
    d = (lo - v) / max(lo, 1e-6) if v < lo else (v - hi) / max(hi, 1e-6)
    return 0.75 * math.exp(-4.0 * d)


# ---- completeness: did the caller read the whole line? -------------------------------------------------
DEFAULT_COMPLETENESS = {
    "full_at": 0.90,          # coverage at or above this: no penalty
    "zero_at": 0.55,          # coverage at or below this: factor 0
    "power": 2.0,             # steepness between the two
    "full_ratio": 0.80,       # heard/expected syllables that counts as "all of it" (nucleus counting is noisy)
    "brisk_factor": 1.25,     # fastest plausible pace = profile rate_sps upper bound x this
    "min_voiced_share": 0.60,  # voiced time / span, lower bound for normal speech
    "asr_full_recall": 0.85,  # share of words a transcript must match to count as "all of it"
}


def estimate_syllables(text: str) -> int:
    """Rough English syllable count (vowel groups, silent e). Same algorithm as the Kotlin app."""
    total = 0
    for tok in re.split(r"[\s\-\u2014\u2013]+", text.lower()):
        w = re.sub(r"[^a-z]", "", tok)
        if not w:
            continue
        n = len(re.findall(r"[aeiouy]+", w))
        if n > 1 and w.endswith("e") and not w.endswith(("le", "ee", "ye")):
            n -= 1
        elif n > 1 and w.endswith("ed") and not w.endswith(("ted", "ded")):
            n -= 1
        total += max(1, n)
    return total


def completeness_factor(coverage: float, cc: dict) -> float:
    """0..1 multiplier: 1 above `full_at`, 0 at/below `zero_at`, squared ramp in between."""
    lo, hi = cc["zero_at"], cc["full_at"]
    if coverage >= hi:
        return 1.0
    if coverage <= lo:
        return 0.0
    return ((coverage - lo) / (hi - lo)) ** cc["power"]


def completeness(f: AudioFeatures, phrase: str, profile: dict, cfg: dict,
                 ref_features: Optional[AudioFeatures] = None, recall: Optional[float] = None,
                 recall_source: Optional[str] = None) -> dict:
    """How much of the line the take plausibly covers. Audio-only, so it cannot verify WHICH words were said.

    coverage = min of
      syllable coverage : detected syllable nuclei / estimated syllables of the line (noisy, so 0.80 counts as all)
      duration coverage : speech span vs the shortest plausible read of the line (profile rate upper bound x 1.25)
      voiced coverage   : voiced speech seconds vs the shortest plausible voiced time
      word coverage     : only when a transcript exists (server STT or the browser's Web Speech): recall / 0.85
    """
    cc = {**DEFAULT_COMPLETENESS, **(cfg.get("completeness") or {})}
    expected_syl = max(1, estimate_syllables(phrase))
    fast_sps = max(profile["rate_sps"][1] * cc["brisk_factor"], 1.0)
    min_span = expected_syl / fast_sps
    if ref_features is not None and ref_features.speech_span_s > 0:
        min_span = max(min_span, 0.75 * ref_features.speech_span_s)
    syl_cov = _clip01((f.syllables / expected_syl) / cc["full_ratio"])
    dur_cov = _clip01(f.speech_span_s / (0.9 * min_span))
    voiced_cov = _clip01(f.speech_s / (0.9 * min_span * cc["min_voiced_share"]))
    parts = {"syllables": syl_cov, "duration": dur_cov, "voiced": voiced_cov}
    if recall is not None:
        parts["words"] = _clip01(recall / cc["asr_full_recall"])
    cov = min(parts.values())
    factor = completeness_factor(cov, cc)
    message = None
    if factor < 0.9:
        message = f"You didn't finish the line: only about {round(100 * min(cov, 1.0))}% of it came through, so your score was cut."
    return {"factor": round(factor, 3), "coverage": round(cov, 3), "parts": {k: round(v, 3) for k, v in parts.items()},
            "expected_syllables": expected_syl, "heard_syllables": int(f.syllables),
            "min_span_s": round(min_span, 2), "heard_span_s": round(f.speech_span_s, 2),
            "words_source": recall_source if recall is not None else None, "message": message}


def delivery_profile_score(f: AudioFeatures, profile: dict) -> dict[str, float]:
    parts = {
        "pace": range_score(f.rate_sps, *profile["rate_sps"]),
        "pitch": range_score(f.pitch_var_st, *profile["pitch_var_st"]),
        "pauses": range_score(f.pause_ratio, *profile["pause_ratio"]),
        "energy": range_score(f.energy_var_db, *profile["energy_var_db"]),
    }
    parts["overall"] = sum(parts.values()) / 4
    return parts


def reference_similarity(f: AudioFeatures, ref: AudioFeatures, part_weights: dict) -> dict[str, float]:
    # Mapping constants calibrated on local Piper samples (see tests/test_scoring.py); revisit with real calls.
    pitch = _clip01(1 - (dtw_distance(f.pitch_contour, ref.pitch_contour) - 0.25) / 0.45)
    energy = _clip01(1 - (dtw_distance(f.energy_contour, ref.energy_contour) - 0.10) / 0.50)
    if f.rate_sps > 0 and ref.rate_sps > 0:
        rate = math.exp(-3.0 * abs(math.log(f.rate_sps / ref.rate_sps)))
    else:
        rate = 0.0
    pause = 0.6 * _clip01(1 - abs(f.pause_ratio - ref.pause_ratio) / 0.25) + 0.4 * math.exp(-abs(f.pause_count - ref.pause_count) / 3)
    parts = {"pitch_contour": pitch, "energy_contour": energy, "speaking_rate": rate, "pause_timing": pause}
    tot = sum(part_weights.values())
    parts["overall"] = sum(parts[k] * part_weights[k] for k in part_weights) / tot
    return parts


def commitment_score(f: AudioFeatures, expected_span_s: float) -> float:
    if f.speech_s < 0.5:
        return 0.0
    fill = _clip01(f.speech_span_s / max(expected_span_s, 1.0))
    attempt = _clip01(f.speech_s / max(0.6 * expected_span_s, 3.0))
    loud = _clip01((f.median_db + 40) / 18)
    dyn = _clip01(f.energy_var_db / 8.0)
    return 0.35 * fill + 0.25 * attempt + 0.2 * loud + 0.2 * dyn


STYLE_SYSTEM = """You judge a comedy impressions hotline. Callers read a fixed public-domain phrase in their OWN voice
while doing an impression of a named public figure. Judge ONLY how well the delivery (from the transcript and the
measured audio features) matches the general style rubric. Rules: never write lines in the celebrity's voice, never
quote films or invent quotes attributed to anyone, keep it family-friendly, roast the performance, never the person
or any group. Output JSON: {"style": <0-10 number>, "reaction": "<one short punchy host line, max 25 words>"}"""


@dataclass
class StyleResult:
    score: float               # 0..1
    reaction: Optional[str]
    source: str                # "llm:<name>" or "heuristic"


def judge_style(llm: LLMProvider, celeb: Celebrity, transcript: Optional[str], f: AudioFeatures,
                delivery: dict, script: Optional[ScriptResult], coverage: float = 1.0) -> StyleResult:
    heuristic = _clip01(0.8 * delivery["overall"] + 0.2 * (script.recall if script else coverage))
    if isinstance(llm, MockProvider) or getattr(llm, "name", "") == "mock":
        return StyleResult(heuristic, None, "heuristic")
    user = json.dumps({
        "impression_of": celeb.name,
        "style_rubric": celeb.style_rubric,
        "locked_phrase": celeb.phrase,
        "transcript": transcript or "(unavailable)",
        "audio_features": f.summary(),
        "delivery_match_0_to_1": {k: round(v, 2) for k, v in delivery.items()},
    })
    try:
        raw = llm.complete(STYLE_SYSTEM, user, json_mode=True)
        m = re.search(r"\{.*\}", raw, re.S)
        data = json.loads(m.group(0) if m else raw)
        s = _clip01(float(data["style"]) / 10.0)
        reaction = str(data.get("reaction") or "").strip()[:200] or None
        if reaction and not content_filter.check(reaction).ok:
            reaction = None
        return StyleResult(s, reaction, f"llm:{llm.name}")
    except Exception:  # network/parse errors fall back to the free heuristic
        return StyleResult(heuristic, None, "heuristic-fallback")


@dataclass
class ScoreReport:
    total: float
    mode: str                                   # "reference" | "profile"
    components: dict[str, dict[str, float]]     # name -> {value 0..1, weight, points}; points are before the completeness cut
    breakdown: dict[str, float]                 # pace/energy/pitch/style_match on 0..10 for the host + site
    script: Optional[dict[str, Any]]
    features: dict[str, Any]
    style_source: str
    llm_reaction: Optional[str]
    notes: list[str] = field(default_factory=list)
    completeness: dict[str, Any] = field(default_factory=dict)   # factor 0..1 multiplies the summed points
    raw_total: float = 0.0                      # sum of component points before the completeness multiplier

    def to_dict(self) -> dict:
        return asdict(self)


def score_take(audio_path: str, celeb: Celebrity, transcript: Optional[str], llm: LLMProvider, cfg: dict,
               ref_features: Optional[AudioFeatures] = None, browser_transcript: Optional[str] = None) -> ScoreReport:
    """`transcript` is a trusted server-side transcript. `browser_transcript` is what the caller's browser heard
    (Web Speech); it is client-supplied, so it can only LOWER the completeness factor, never add script points."""
    max_s = cfg.get("max_take_seconds", 21)
    f = extract(audio_path, max_seconds=max_s + 0.5)
    notes: list[str] = []
    script = score_script(celeb.phrase, transcript) if transcript is not None else None
    if script is None:
        notes.append("No transcript available; script accuracy weight redistributed.")
    delivery = delivery_profile_score(f, celeb.delivery_profile)

    if ref_features is None and celeb.has_reference:
        try:
            ref_features = extract(celeb.reference_clip["path"], max_seconds=21.5)
        except Exception:
            notes.append("Reference clip unreadable; fell back to style profile.")
    mode = "reference" if ref_features is not None else "profile"
    weights = dict(cfg["weights"]["with_reference" if mode == "reference" else "without_reference"])

    # Completeness: audio coverage, plus word recall from whichever transcript we have.
    recall, recall_src = None, None
    if script is not None:
        recall, recall_src = script.recall, "server"
    elif browser_transcript and len(browser_transcript.split()) >= 2:
        recall, recall_src = score_script(celeb.phrase, browser_transcript[:2000]).recall, "browser"
    comp = completeness(f, celeb.phrase, celeb.delivery_profile, cfg, ref_features, recall, recall_src)
    if comp["message"]:
        notes.append(comp["message"])

    values: dict[str, float] = {}
    if mode == "reference":
        refsim = reference_similarity(f, ref_features, cfg["reference_similarity_parts"])
        values["reference_similarity"] = refsim["overall"]
        expected = ref_features.speech_span_s
        pace, pitch, energy = refsim["speaking_rate"], refsim["pitch_contour"], refsim["energy_contour"]
    else:
        values["delivery_profile"] = delivery["overall"]
        expected = len(celeb.phrase.split()) / 2.6
        pace, pitch, energy = delivery["pace"], delivery["pitch"], delivery["energy"]
    # Off-script gate: the weekly phrase is locked so scores are comparable. Saying something else
    # can't earn full delivery/reference credit.
    if script is not None and script.recall < 0.5:
        gate = script.recall / 0.5
        key = "reference_similarity" if mode == "reference" else "delivery_profile"
        values[key] *= gate
        notes.append(f"Off-script take (recall {script.recall:.0%}); delivery credit scaled by {gate:.2f}.")
    style = judge_style(llm, celeb, transcript, f, delivery, script, comp["coverage"])
    values["style"] = style.score
    values["commitment"] = commitment_score(f, min(expected, max_s, f.duration_s))
    if script is not None:
        values["script_accuracy"] = script.accuracy
    else:
        weights.pop("script_accuracy", None)

    # Difficulty curve: raising 0..1 values to a power > 1 pulls middling takes down, perfect ones stay at 1.
    exponent = float((cfg.get("difficulty") or {}).get("exponent", 1.0))
    wsum = sum(weights.values())
    comps = {}
    raw_total = 0.0
    for k, w in weights.items():
        v = _clip01(values[k]) ** exponent
        pts = 100.0 * w / wsum * v
        comps[k] = {"value": round(v, 4), "weight": round(100.0 * w / wsum, 2), "points": round(pts, 2)}
        raw_total += pts
    total = raw_total * comp["factor"]
    if f.speech_s < 0.5:
        notes.append("Almost no speech detected.")
    breakdown = {"pace": round(10 * pace, 1), "energy": round(10 * energy, 1), "pitch": round(10 * pitch, 1),
                 "style_match": round(10 * style.score, 1)}
    return ScoreReport(total=round(total, 1), mode=mode, components=comps, breakdown=breakdown,
                       script=asdict(script) if script else None, features=f.summary(),
                       style_source=style.source, llm_reaction=style.reaction, notes=notes,
                       completeness=comp, raw_total=round(raw_total, 1))
