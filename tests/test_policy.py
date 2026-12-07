"""Guardrails as tests: no payment code, no secrets, required files present."""
import re

from tests.conftest import ROOT

CODE = [p for p in ROOT.rglob("*") if p.is_file() and p.suffix in {".py", ".html", ".js", ".css", ".txt", ".json"}
        and "venv" not in p.parts and ".pytest_cache" not in p.parts and "tests" not in p.parts
        and "data" not in p.parts and "extras" not in p.parts and "android" not in p.parts
        # Generated/third-party trees inside the native app (git-ignored); its own files are still scanned.
        and "node_modules" not in p.parts and "build" not in p.parts and ".gradle" not in p.parts
        and p.name != "package-lock.json"]


def test_no_payment_code_or_dependencies():
    banned = re.compile(r"stripe|paypal|braintree|square_?up|checkout|adsense|<Pay\b|venmo|cash ?app|coinbase|subscription|paywall", re.I)
    hits = [str(p.relative_to(ROOT)) for p in CODE if banned.search(p.read_text(errors="ignore"))]
    assert hits == []


def test_env_example_has_only_placeholders():
    text = (ROOT / ".env.example").read_text()
    assert not re.search(r"sk-[A-Za-z0-9]{10,}|AC[0-9a-f]{32}", text)
    assert ".env" in (ROOT / ".gitignore").read_text().split()


def test_required_files():
    assert "MIT License" in (ROOT / "LICENSE").read_text()
    assert (ROOT / "README.md").exists()
    assert (ROOT / "app" / "static" / "buzzer.wav").exists()


def test_disclaimer_text():
    from app import DISCLAIMER
    assert DISCLAIMER == "Parody. Not affiliated with or endorsed by anyone named."


def test_core_has_no_twilio():
    banned = re.compile(r"twilio|ConversationRelay|TwiML|<Record\\b", re.I)
    # README may mention the extras folder once; allow only extras path mentions in README? We'll keep README Twilio-free.
    hits = []
    for p in CODE:
        text = p.read_text(errors="ignore")
        if banned.search(text):
            hits.append(str(p.relative_to(ROOT)))
    assert hits == [], hits


def test_gitignore_reference_wavs():
    gi = (ROOT / ".gitignore").read_text()
    assert "references/*.wav" in gi
