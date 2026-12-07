"""Score a 21-second take out of 100.

With a hidden reference clip:  reference_similarity 40 | script_accuracy 20 | style 25 | commitment 15
Without one:                   delivery_profile 40     | script_accuracy 20 | style 25 | commitment 15
Weights live in config/scoring.json (overridable per week).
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
    if lo <= v <= hi:
        return 1.0
    d = (lo - v) / max(lo, 1e-6) if v < lo else (v - hi) / max(hi, 1e-6)
    return math.exp(-2.5 * d)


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
        rate = math.exp(-2.0 * abs(math.log(f.rate_sps / ref.rate_sps)))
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
    attempt = _clip01(f.speech_s / 3.0)
    loud = _clip01((f.median_db + 45) / 20)
    dyn = _clip01(f.energy_var_db / 6.0)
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
                delivery: dict, script: Optional[ScriptResult]) -> StyleResult:
    heuristic = _clip01(0.75 * delivery["overall"] + 0.25 * (script.recall if script else 0.5))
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
    components: dict[str, dict[str, float]]     # name -> {value 0..1, weight, points}
    breakdown: dict[str, float]                 # pace/energy/pitch/style_match on 0..10 for the host + site
    script: Optional[dict[str, Any]]
    features: dict[str, Any]
    style_source: str
    llm_reaction: Optional[str]
    notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


def score_take(audio_path: str, celeb: Celebrity, transcript: Optional[str], llm: LLMProvider, cfg: dict,
               ref_features: Optional[AudioFeatures] = None) -> ScoreReport:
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
    style = judge_style(llm, celeb, transcript, f, delivery, script)
    values["style"] = style.score
    values["commitment"] = commitment_score(f, min(expected, max_s, f.duration_s))
    if script is not None:
        values["script_accuracy"] = script.accuracy
    else:
        weights.pop("script_accuracy", None)

    wsum = sum(weights.values())
    comps = {}
    total = 0.0
    for k, w in weights.items():
        pts = 100.0 * w / wsum * values[k]
        comps[k] = {"value": round(values[k], 4), "weight": round(100.0 * w / wsum, 2), "points": round(pts, 2)}
        total += pts
    if f.speech_s < 0.5:
        notes.append("Almost no speech detected.")
    breakdown = {"pace": round(10 * pace, 1), "energy": round(10 * energy, 1), "pitch": round(10 * pitch, 1),
                 "style_match": round(10 * style.score, 1)}
    return ScoreReport(total=round(total, 1), mode=mode, components=comps, breakdown=breakdown,
                       script=asdict(script) if script else None, features=f.summary(),
                       style_source=style.source, llm_reaction=style.reaction, notes=notes)
