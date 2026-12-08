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


def test_native_app_has_score_it_do_over_and_no_karaoke():
    kt = ROOT / "native-android/app/src/main/java/com/whatsgooglykp/twentyonefun/app"
    assert not (kt / "content/Karaoke.kt").exists()
    src = "\n".join(p.read_text() for p in kt.rglob("*.kt"))
    assert "Karaoke" not in src and "karaoke" not in src
    screens = (kt / "ui/Screens.kt").read_text()
    assert '"Score It?"' in screens and '"Do-Over"' in screens
    assert "ScoreGreen" in screens and "containerColor = Brand.Red" in screens
    vm = (kt / "AppViewModel.kt").read_text()
    # Stop / silence / cap all end in Review; only scoreIt() scores
    assert "RecordPhase.Review(pcm, capturedS, endReason)" in vm
    record = vm.split("fun startRecording")[1].split("fun scoreIt")[0]
    assert "Scoring.score" not in record
    assert "Scoring.score" in vm.split("fun scoreIt")[1].split("fun doOver")[0]
    gradle = (ROOT / "native-android/app/build.gradle.kts").read_text()
    assert 'versionName = "0.1.3"' in gradle and "versionCode = 4" in gradle
    assert 'app/content/phrase_pool.json' in gradle                       # the 100 quotes are synced into the app assets


def test_native_create_your_own_exists():
    kt = ROOT / "native-android/app/src/main/java/com/whatsgooglykp/twentyonefun/app"
    screen = (kt / "ui/CreateScreen.kt").read_text()
    for needle in ("HorizontalPager", "Lock in this text", "Lock in ${", "Prev", "Next", "most recognized"):
        assert needle in screen, needle
    assert "BackHandler" in (kt / "MainActivity.kt").read_text() and "Tab.CREATE" in (kt / "MainActivity.kt").read_text()
    assert "withQuote" in (kt / "content/CreateLogic.kt").read_text()
