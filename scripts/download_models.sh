#!/usr/bin/env bash
# Download free local models (Piper TTS voice + Whisper tiny.en).
# These files are gitignored and must not be committed (they can exceed 50MB).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
MODELS="${PIPER_MODEL_DIR:-$ROOT/../voice-identities/tts-models}"
WHISPER_DIR="${WHISPER_CACHE:-$ROOT/data/whisper-cache}"
mkdir -p "$MODELS" "$WHISPER_DIR"

# Piper en_US ryan-high (used for optional host TTS)
PIPER_BASE="https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/ryan/high"
if [[ ! -f "$MODELS/en_US-ryan-high.onnx" ]]; then
  echo "Downloading Piper voice en_US-ryan-high…"
  curl -L --fail -o "$MODELS/en_US-ryan-high.onnx" "$PIPER_BASE/en_US-ryan-high.onnx"
  curl -L --fail -o "$MODELS/en_US-ryan-high.onnx.json" "$PIPER_BASE/en_US-ryan-high.onnx.json"
fi

# Whisper tiny.en via faster-whisper (optional STT)
if [[ -x "$ROOT/venv/bin/python" ]]; then
  echo "Prefetching Whisper tiny.en into $WHISPER_DIR…"
  HF_HOME="$WHISPER_DIR" "$ROOT/venv/bin/python" - << 'PY'
import os
from faster_whisper import WhisperModel
WhisperModel("tiny.en", device="cpu", compute_type="int8", download_root=os.environ.get("WHISPER_CACHE") or None)
print("whisper tiny.en ready")
PY
fi
echo "Models ready. They stay local and gitignored."
