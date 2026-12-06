"""Speech-to-text for the recorded 21-second take.

- whisper: faster-whisper running locally on CPU (free; model downloads once).
- none: no transcript (script accuracy scores 0 and is flagged as unavailable).
"""
from __future__ import annotations

from typing import Optional, Protocol


class Transcriber(Protocol):
    name: str

    def transcribe(self, path: str) -> Optional[str]: ...


class NoTranscriber:
    name = "none"

    def transcribe(self, path: str) -> Optional[str]:
        return None


class FixedTranscriber:
    """Test helper: returns a preset transcript."""
    name = "fixed"

    def __init__(self, text: str):
        self.text = text

    def transcribe(self, path: str) -> Optional[str]:
        return self.text


class WhisperTranscriber:
    name = "whisper"
    _models: dict = {}

    def __init__(self, model: str = "tiny.en"):
        self.model_name = model

    def transcribe(self, path: str) -> Optional[str]:
        from faster_whisper import WhisperModel  # optional dependency
        m = self._models.get(self.model_name)
        if m is None:
            m = WhisperModel(self.model_name, device="cpu", compute_type="int8")
            self._models[self.model_name] = m
        from .audio_features import load_audio  # 16 kHz float32; avoids PyAV decode differences
        segments, _ = m.transcribe(load_audio(path), language="en", beam_size=1, vad_filter=False)
        return " ".join(s.text.strip() for s in segments).strip()


def make_transcriber(kind: str, whisper_model: str = "tiny.en") -> Transcriber:
    if kind == "whisper":
        try:
            import faster_whisper  # noqa: F401
            return WhisperTranscriber(whisper_model)
        except ImportError:
            return NoTranscriber()
    return NoTranscriber()
