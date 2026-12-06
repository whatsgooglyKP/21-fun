#!/usr/bin/env python3
"""Trim and normalize a local audio file into a hidden 10-21 s reference WAV.

This script never downloads anything. You provide a file you already have.

  ./venv/bin/python scripts/ingest_reference.py --input /path/to/local.wav \\
      --start 2.0 --end 18.5 --output references/morgan-freeman.wav

Then point the weekly challenge `reference_clip` at that output path, with
source_url, license, start_s, end_s, attribution, and transcript.
"""
from __future__ import annotations

import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parent.parent


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--input", required=True, type=Path)
    ap.add_argument("--start", required=True, type=float, help="start time in seconds")
    ap.add_argument("--end", required=True, type=float, help="end time in seconds")
    ap.add_argument("--output", required=True, type=Path)
    args = ap.parse_args()
    if not args.input.exists():
        print(f"input not found: {args.input}", file=sys.stderr)
        return 2
    dur = args.end - args.start
    if not 10 <= dur <= 21:
        print(f"clip length must be 10-21 s (got {dur:.2f})", file=sys.stderr)
        return 2
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(suffix=".wav") as tmp:
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-ss", str(args.start), "-to", str(args.end),
               "-i", str(args.input), "-ac", "1", "-ar", "16000", tmp.name]
        subprocess.run(cmd, check=True)
        data, sr = sf.read(tmp.name, dtype="float32", always_2d=True)
        x = data.mean(axis=1)
        peak = float(np.max(np.abs(x))) or 1.0
        x = (0.89 * x / peak).astype(np.float32)  # ~ -1 dBFS peak
        sf.write(args.output, x, sr, subtype="PCM_16")
    print(f"wrote {args.output} ({dur:.2f}s, 16 kHz mono WAV, peak-normalized)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
