"""Android wrapper consistency: ids/fingerprints line up and no signing material is in the repo."""
import json
import re
import subprocess

from tests.conftest import ROOT

ANDROID = ROOT / "android"


def test_assetlinks_matches_twa_manifest():
    twa = json.loads((ANDROID / "twa-manifest.json").read_text())
    links = json.loads((ROOT / "config" / "assetlinks.json").read_text())
    assert links and links[0]["target"]["package_name"] == twa["packageId"] == "com.whatsgooglykp.twentyonefun"
    fps = links[0]["target"]["sha256_cert_fingerprints"]
    assert fps and all(re.fullmatch(r"([0-9A-F]{2}:){31}[0-9A-F]{2}", f) for f in fps)
    assert twa["fingerprints"][0]["value"] in fps
    assert twa["host"] == "two1-fun.onrender.com" and twa["display"] == "standalone" and twa["orientation"] == "portrait"


def test_android_manifest_has_mic_permission():
    m = (ANDROID / "app/src/main/AndroidManifest.xml").read_text()
    assert "android.permission.RECORD_AUDIO" in m
    assert "<uses-permission android:name=\"android.permission.RECORD_AUDIO\"" in m


def test_no_signing_material_tracked():
    out = subprocess.run(["git", "ls-files", "android"], cwd=ROOT, capture_output=True, text=True).stdout
    for bad in (".jks", ".keystore", ".apk", ".aab", "keystore-password", "/build/", ".gradle/"):
        assert bad not in out, bad
    tracked = (ANDROID / "twa-manifest.json").read_text()
    assert "password" not in tracked.lower()


def test_android_app_label_and_version():
    twa = json.loads((ANDROID / "twa-manifest.json").read_text())
    assert twa["name"] == "..2-1 fun" and twa["launcherName"] == "..2-1 fun"
    assert twa["appVersion"] == "1.0.1" and twa["appVersionName"] == "1.0.1"
    assert twa["appVersionCode"] == 2
    gradle = (ANDROID / "app/build.gradle").read_text()
    assert "versionCode 2" in gradle and 'versionName "1.0.1"' in gradle
    assert "name: '..2-1 fun'" in gradle and "launcherName: '..2-1 fun'" in gradle
    # Package id and host stay the same.
    assert twa["packageId"] == "com.whatsgooglykp.twentyonefun"
    assert twa["host"] == "two1-fun.onrender.com"
