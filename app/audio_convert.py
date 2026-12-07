"""Turn browser uploads (webm/ogg/mp4/wav) into a 16 kHz mono WAV via ffmpeg."""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

ALLOWED_SUFFIX = {".wav", ".webm", ".ogg", ".oga", ".mp3", ".mp4", ".m4a", ".aac", ".flac"}

# Takes shorter than this are rejected (client and server) instead of being scored as silence.
MIN_TAKE_SECONDS = 2.0


def _ffmpeg() -> str:
    local = Path(__file__).resolve().parent.parent / "bin" / "ffmpeg"
    if local.exists():
        return str(local)
    return shutil.which("ffmpeg") or "ffmpeg"


def to_wav(src: Path, dest: Path, max_seconds: float = 21.5) -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    src = Path(src)
    if src.suffix.lower() not in ALLOWED_SUFFIX:
        raise ValueError(f"unsupported audio type: {src.suffix}")
    cmd = [_ffmpeg(), "-y", "-loglevel", "error", "-i", str(src), "-ac", "1", "-ar", "16000",
           "-t", str(max_seconds), "-f", "wav", str(dest)]
    subprocess.run(cmd, check=True, capture_output=True)
    if not dest.exists() or dest.stat().st_size < 44:
        raise RuntimeError("ffmpeg produced an empty file")
    return dest


def wav_duration_s(path: Path) -> float:
    """Duration of a PCM WAV, used to accept early-stopped takes and reject tiny ones."""
    import wave
    with wave.open(str(path), "rb") as w:
        rate = w.getframerate() or 1
        return w.getnframes() / float(rate)
