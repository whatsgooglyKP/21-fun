"""Optional free local Piper TTS for spoken host lines. Falls back to none (the browser uses speechSynthesis)."""
from __future__ import annotations

import hashlib
import subprocess
from pathlib import Path
from typing import Optional


def synth(text: str, dest_dir: Path, piper_bin: Path, model: Path) -> Optional[Path]:
    if not text.strip() or not piper_bin.exists() or not model.exists():
        return None
    dest_dir.mkdir(parents=True, exist_ok=True)
    key = hashlib.sha256(f"{model.name}|{text}".encode()).hexdigest()[:20]
    out = dest_dir / f"{key}.wav"
    if out.exists() and out.stat().st_size > 44:
        return out
    cfg = model.with_suffix(".onnx.json")
    cmd = [str(piper_bin), "-m", str(model), "-f", str(out)]
    if cfg.exists():
        cmd += ["-c", str(cfg)]
    try:
        subprocess.run(cmd, input=text.encode(), check=True, capture_output=True, timeout=30)
    except (OSError, subprocess.SubprocessError, subprocess.TimeoutExpired):
        if out.exists():
            out.unlink(missing_ok=True)
        return None
    return out if out.exists() else None
