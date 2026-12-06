"""Settings from environment variables (optionally a .env file). Never log secret values."""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

COMMITTED_BANK = ROOT / "app" / "content" / "celebrity_bank.json"
LEGACY_BANK = ROOT / "data" / "celebrity-bank" / "celebrity_bank.json"


def default_bank_path() -> Path:
    """Prefer the committed bank; fall back to a local data/ copy if present."""
    if COMMITTED_BANK.exists():
        return COMMITTED_BANK
    return LEGACY_BANK


def _load_dotenv(path: Path) -> None:
    if not path.exists():
        return
    for line in path.read_text().splitlines():
        line = line.split(" #", 1)[0].strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip())


def _bool(name: str, default: bool) -> bool:
    v = os.environ.get(name)
    if v is None or v == "":
        return default
    return v.strip().lower() in {"1", "true", "yes", "on"}


def _path(name: str, default: Path) -> Path:
    v = os.environ.get(name)
    if not v:
        return default
    p = Path(v)
    return p if p.is_absolute() else ROOT / p


@dataclass
class Settings:
    public_base_url: str = "http://127.0.0.1:8000"
    caller_hash_salt: str = field(default="dev-caller-salt", repr=False)
    ip_hash_salt: str = field(default="dev-ip-salt", repr=False)
    admin_token: str = field(default="", repr=False)
    llm_provider: str = "mock"
    llm_model: str = ""
    take_stt: str = "whisper"
    whisper_model: str = "tiny.en"
    database_path: Path = ROOT / "data" / "hotline.sqlite3"
    recordings_dir: Path = ROOT / "data" / "recordings"
    challenges_dir: Path = ROOT / "challenges"
    scoring_config: Path = ROOT / "config" / "scoring.json"
    celebrity_bank: Path = COMMITTED_BANK
    piper_bin: Path = ROOT / "venv" / "bin" / "piper"
    piper_model: Path = ROOT.parent / "voice-identities" / "tts-models" / "en_US-ryan-high.onnx"
    tts_cache: Path = ROOT / "data" / "tts-cache"


def load_settings() -> Settings:
    _load_dotenv(ROOT / ".env")
    e = os.environ.get
    return Settings(
        public_base_url=e("PUBLIC_BASE_URL", "http://127.0.0.1:8000"),
        caller_hash_salt=e("CALLER_HASH_SALT", e("PHONE_HASH_SALT", "dev-caller-salt")),
        ip_hash_salt=e("IP_HASH_SALT", "dev-ip-salt"),
        admin_token=e("ADMIN_TOKEN", ""),
        llm_provider=e("LLM_PROVIDER", "mock").lower(),
        llm_model=e("LLM_MODEL", ""),
        take_stt=e("TAKE_STT", "whisper").lower(),
        whisper_model=e("WHISPER_MODEL", "tiny.en"),
        database_path=_path("DATABASE_PATH", ROOT / "data" / "hotline.sqlite3"),
        recordings_dir=_path("RECORDINGS_DIR", ROOT / "data" / "recordings"),
        challenges_dir=_path("CHALLENGES_DIR", ROOT / "challenges"),
        scoring_config=_path("SCORING_CONFIG", ROOT / "config" / "scoring.json"),
        celebrity_bank=_path("CELEBRITY_BANK", default_bank_path()),
        piper_bin=_path("PIPER_BIN", ROOT / "venv" / "bin" / "piper"),
        piper_model=_path("PIPER_MODEL", ROOT.parent / "voice-identities" / "tts-models" / "en_US-ryan-high.onnx"),
        tts_cache=_path("TTS_CACHE", ROOT / "data" / "tts-cache"),
    )
