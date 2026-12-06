#!/usr/bin/env bash
# Install a static ffmpeg binary into ./bin if ffmpeg is not already on PATH.
# Used by the Render build so browser WebM uploads can be converted to WAV.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
if command -v ffmpeg >/dev/null 2>&1; then
  echo "ffmpeg already on PATH: $(command -v ffmpeg)"
  exit 0
fi
mkdir -p "$ROOT/bin"
# John Van Sickle amd64 static build (GPL). Fallback: skip if download fails; WAV uploads still work.
URL="https://johnvansickle.com/ffmpeg/releases/ffmpeg-release-amd64-static.tar.xz"
tmp="$(mktemp -d)"
if curl -L --fail -o "$tmp/ffmpeg.tar.xz" "$URL"; then
  tar -xJf "$tmp/ffmpeg.tar.xz" -C "$tmp"
  src="$(find "$tmp" -type f -name ffmpeg | head -1)"
  cp "$src" "$ROOT/bin/ffmpeg"
  chmod +x "$ROOT/bin/ffmpeg"
  echo "installed $ROOT/bin/ffmpeg"
else
  echo "warning: could not download ffmpeg; WebM conversion may fail" >&2
fi
rm -rf "$tmp"
