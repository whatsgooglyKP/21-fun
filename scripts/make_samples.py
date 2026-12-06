"""Generate local sample audio with free Piper TTS (no celebrity audio, no network).

- samples/take-<celeb>.wav          : a "caller" reading the weekly phrase (8 kHz, like a phone recording)
- samples/take-offscript.wav        : a caller saying something else (for negative checks)
- references/stand-in-<celeb>.wav   : a different synthetic voice reading the phrase, used ONLY as a
                                      stand-in for a licensed reference clip in tests and the simulator
"""
from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from app.challenges import current_challenge  # noqa: E402

MODELS = ROOT.parent / "voice-identities" / "tts-models"
PIPER = ROOT / "venv" / "bin" / "piper"


def tts(text: str, model: str, out: Path, length_scale: float = 1.0, rate: int = 8000) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(suffix=".wav") as tmp:
        subprocess.run([str(PIPER), "-m", str(MODELS / f"{model}.onnx"), "-f", tmp.name,
                        "--length-scale", str(length_scale), "--sentence-silence", "0.35"],
                       input=text.encode(), check=True, capture_output=True)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", tmp.name, "-ac", "1", "-ar", str(rate),
                        "-t", "21", str(out)], check=True)


def main() -> None:
    ch = current_challenge(ROOT / "challenges")
    pace = {"jack-nicholson": 1.05, "jason-statham": 0.95, "morgan-freeman": 1.25}
    for c in ch.celebrities:
        tts(c.phrase, "en_US-joe-medium", ROOT / "samples" / f"take-{c.id}.wav", pace.get(c.id, 1.0))
        tts(c.phrase, "en_US-norman-medium", ROOT / "references" / f"stand-in-{c.id}.wav", pace.get(c.id, 1.0) * 1.05, 16000)
        print("generated", c.id)
    tts("Um, hello? Is this the pizza place? I would like a large pepperoni with extra cheese please.",
        "en_US-joe-medium", ROOT / "samples" / "take-offscript.wav")
    print("generated offscript")


if __name__ == "__main__":
    main()
