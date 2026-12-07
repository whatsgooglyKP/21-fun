"""Native Android app (native-android/) + privacy page: guardrails that keep the web deploy safe."""
import re
import subprocess

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.services import Hotline
from tests.conftest import ROOT


@pytest.fixture
def client(tmp_settings):
    app = create_app(tmp_settings, Hotline(tmp_settings))
    with TestClient(app) as c:
        yield c

NATIVE = ROOT / "native-android"


def test_privacy_page(client):
    r = client.get("/privacy")
    assert r.status_code == 200
    body = r.text
    for must in ("Privacy Policy", "Microphone", "Firebase", "Deleting your data", "Anonymous", "Votes and reports",
                 "not affiliated"):
        assert must.lower() in body.lower(), must


def test_render_ignores_native_android():
    y = (ROOT / "render.yaml").read_text()
    assert "buildFilter" in y and "native-android/**" in y


def test_native_has_no_signing_material_or_firebase_config_tracked():
    out = subprocess.run(["git", "ls-files", "native-android"], cwd=ROOT, capture_output=True, text=True).stdout
    for bad in (".jks", ".keystore", ".apk", ".aab", "keystore-password", "google-services.json\n", "/build/",
                "node_modules", "local.properties"):
        assert bad not in out, bad


def test_native_code_has_no_payment_code():
    banned = re.compile(r"stripe|paypal|braintree|billingclient|com\.android\.billingclient|paywall|in-app purchase", re.I)
    hits = [str(p.relative_to(ROOT)) for p in (NATIVE / "app").rglob("*")
            if p.is_file() and p.suffix in {".kt", ".kts", ".xml"} and "build" not in p.parts and banned.search(p.read_text(errors="ignore"))]
    assert hits == []


def test_native_app_id_does_not_collide_with_twa():
    gradle = (NATIVE / "app/build.gradle.kts").read_text()
    assert 'applicationId = "com.whatsgooglykp.twentyonefun.app"' in gradle
    assert "minSdk = 26" in gradle
