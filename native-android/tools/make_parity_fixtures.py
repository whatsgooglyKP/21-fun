"""Generate WAV fixtures + the web scorer's expected output so the Kotlin port can be checked against it.

Run from the repo root with the web app's venv:
    venv/bin/python native-android/tools/make_parity_fixtures.py
Writes native-android/app/src/test/resources/parity/{*.wav,expected.json}.
"""
import json
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from app.audio_features import extract  # noqa: E402
from app.challenges import Celebrity  # noqa: E402
from app.llm import MockProvider  # noqa: E402
from app.scoring import load_scoring_config, score_take  # noqa: E402
from tests.conftest import speechlike  # noqa: E402

OUT = ROOT / "native-android/app/src/test/resources/parity"
OUT.mkdir(parents=True, exist_ok=True)
bank = {c["id"]: c for c in json.loads((ROOT / "app/content/celebrity_bank.json").read_text())["celebrities"]}
cfg = load_scoring_config(ROOT / "config/scoring.json")

cases = [
    ("calm", dict(seconds=12.0, f0=110.0, syll_rate=3.0, pauses=(3.0, 7.0), seed=1, vibrato=0.05), "morgan-freeman"),
    ("fast", dict(seconds=15.0, f0=180.0, syll_rate=5.0, pauses=(6.0,), seed=2, vibrato=0.15), "jack-nicholson"),
    ("wide", dict(seconds=18.0, f0=140.0, syll_rate=4.0, pauses=(2.5, 8.0, 13.0), seed=3, vibrato=0.25), "guy-fieri"),
    ("short", dict(seconds=3.5, f0=120.0, syll_rate=4.0, pauses=(), seed=4, vibrato=0.1), "morgan-freeman"),
    ("part", dict(seconds=8.0, f0=120.0, syll_rate=4.0, pauses=(), seed=4, vibrato=0.1), "morgan-freeman"),
    ("mid", dict(seconds=7.0, f0=130.0, syll_rate=4.0, pauses=(3.0,), seed=5, vibrato=0.1), "jack-nicholson"),
]
expected = []
for name, kw, cid in cases:
    wav = speechlike(OUT / f"{name}.wav", sr=16000, **kw)
    # Re-read as PCM16 so Python sees exactly the samples Kotlin will read.
    x, _ = sf.read(str(wav), dtype="int16")
    xf = (x.astype(np.float32) / 32768.0)
    f = extract(xf, max_seconds=21.5)
    raw = bank.get(cid) or next(iter(bank.values()))
    celeb = Celebrity(raw["id"], raw["name"], raw.get("aliases", []), "", raw["phrase"]["text"], raw["phrase"]["source"],
                      None, raw.get("style_rubric", {}), raw["delivery_profile"])
    rep = score_take(str(wav), celeb, None, MockProvider(), cfg)
    expected.append({"file": f"{name}.wav", "celeb_id": raw["id"], "features": f.summary(), "total": rep.total,
                     "breakdown": rep.breakdown, "components": rep.components,
                     "completeness": rep.completeness, "raw_total": rep.raw_total})
(OUT / "expected.json").write_text(json.dumps(expected, indent=1))
print(json.dumps([{k: e[k] for k in ("file", "total", "raw_total")} | {"factor": e["completeness"]["factor"]} for e in expected], indent=1))
