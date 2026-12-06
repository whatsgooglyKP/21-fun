import json
import shutil
import sys
from pathlib import Path

import numpy as np
import pytest
import soundfile as sf

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.config import Settings  # noqa: E402


def speechlike(path: Path, seconds: float = 10.0, f0: float = 120.0, syll_rate: float = 4.0, pauses=(3.0, 6.5),
               sr: int = 8000, seed: int = 0, vibrato: float = 0.08) -> Path:
    """Synthetic 'speech-like' audio: harmonic voice with syllable-rate envelope, pitch movement and pauses."""
    rng = np.random.default_rng(seed)
    t = np.arange(int(seconds * sr)) / sr
    pitch = f0 * (1 + vibrato * np.sin(2 * np.pi * 0.7 * t) + 0.03 * np.sin(2 * np.pi * 2.3 * t))
    phase = 2 * np.pi * np.cumsum(pitch) / sr
    voice = sum(np.sin(k * phase) / k for k in range(1, 8))
    env = np.clip(np.sin(np.pi * syll_rate * t) ** 2, 0, 1) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.3 * t) ** 2)
    for p in pauses:
        env[(t > p) & (t < p + 0.5)] = 0
    env[t < 0.3] = 0
    x = 0.3 * voice * env + 0.002 * rng.standard_normal(len(t))
    path.parent.mkdir(parents=True, exist_ok=True)
    sf.write(path, x.astype(np.float32), sr, subtype="PCM_16")
    return path


@pytest.fixture
def tmp_settings(tmp_path):
    (tmp_path / "data").mkdir()
    return Settings(public_base_url="https://hotline.test", database_path=tmp_path / "data" / "t.sqlite3",
                    recordings_dir=tmp_path / "data" / "recordings", challenges_dir=ROOT / "challenges",
                    scoring_config=ROOT / "config" / "scoring.json", take_stt="none",
                    admin_token="admin-test-token", caller_hash_salt="salt-a", ip_hash_salt="salt-b",
                    celebrity_bank=tmp_path / "no-such-bank.json")


@pytest.fixture
def week1():
    from app.challenges import current_challenge
    return current_challenge(ROOT / "challenges")


@pytest.fixture
def samples_dir():
    d = ROOT / "samples"
    d.mkdir(exist_ok=True)
    return d
