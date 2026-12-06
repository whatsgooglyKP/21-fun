#!/usr/bin/env bash
# One command to run 21 Fun locally (no accounts, no keys).
# On Render, HOST is 0.0.0.0 and PORT is provided by the platform.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
if [[ ! -x venv/bin/uvicorn ]]; then
  python3 -m venv venv
  ./venv/bin/pip install -r requirements.txt
fi
export LLM_PROVIDER="${LLM_PROVIDER:-mock}"
export TAKE_STT="${TAKE_STT:-whisper}"
PORT="${PORT:-8000}"
if [[ -n "${RENDER:-}" ]]; then
  HOST="${HOST:-0.0.0.0}"
  UVICORN="${UVICORN:-uvicorn}"
else
  HOST="${HOST:-127.0.0.1}"
  UVICORN="${UVICORN:-./venv/bin/uvicorn}"
fi
echo "21 Fun  →  http://${HOST}:${PORT}"
echo "Open that URL and allow the microphone when you hit Record."
exec "$UVICORN" app.main:get_app --factory --host "$HOST" --port "$PORT"
