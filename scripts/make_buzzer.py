"""Generate the original game-show buzzer (8 kHz mono WAV, phone-friendly). No third-party audio."""
from pathlib import Path

import numpy as np
import soundfile as sf

SR = 8000
t = np.arange(int(0.9 * SR)) / SR
tone = sum(np.sign(np.sin(2 * np.pi * f * t)) * a for f, a in [(110, 0.5), (147, 0.3), (220, 0.15)])
env = np.minimum(1, t / 0.02) * np.minimum(1, (0.9 - t) / 0.1)
out = Path(__file__).resolve().parent.parent / "app" / "static" / "buzzer.wav"
sf.write(out, (0.6 * tone * env / np.max(np.abs(tone))).astype(np.float32), SR, subtype="PCM_16")
print(f"wrote {out}")
