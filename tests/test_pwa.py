"""PWA: manifest, icons, service worker rules, install hint, assetlinks."""
import json
import re
import struct
from pathlib import Path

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


def png_size(data: bytes):
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    return struct.unpack(">II", data[16:24])


def test_manifest_fields(client):
    r = client.get("/manifest.webmanifest")
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("application/manifest+json")
    m = r.json()
    assert m["name"] == "21-fun" and m["short_name"] == "21-fun"
    assert m["display"] == "standalone" and m["orientation"] == "portrait"
    assert m["start_url"].startswith("/") and m["scope"] == "/"
    assert m["theme_color"] == "#0f0c1d" and m["background_color"] == "#0f0c1d"
    purposes = {(i["sizes"], i["purpose"]) for i in m["icons"]}
    assert {("192x192", "any"), ("512x512", "any"), ("512x512", "maskable")} <= purposes


def test_manifest_icons_exist_with_right_size(client):
    for icon in client.get("/manifest.webmanifest").json()["icons"]:
        r = client.get(icon["src"])
        assert r.status_code == 200 and r.headers["content-type"] == "image/png"
        w, h = (int(x) for x in icon["sizes"].split("x"))
        assert png_size(r.content) == (w, h)


def test_theme_color_matches_css_and_manifest(client):
    css = client.get("/static/style.css").text
    bg = re.search(r"--bg:(#[0-9a-fA-F]{6})", css).group(1).lower()
    assert client.get("/manifest.webmanifest").json()["theme_color"].lower() == bg
    assert f'content="{bg}"' in client.get("/").text.lower()


def test_pages_link_manifest_icons_and_sw_script(client):
    for path in ["/", "/challenge", "/gallery", "/leaderboard"]:
        html = client.get(path).text
        assert 'rel="manifest" href="/manifest.webmanifest"' in html
        assert "apple-touch-icon" in html
        assert "/static/pwa.js" in html
        assert 'id="install-banner"' in html


def test_service_worker_served_at_root_scope(client):
    r = client.get("/sw.js")
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("text/javascript")
    assert r.headers["service-worker-allowed"] == "/"
    assert "no-cache" in r.headers["cache-control"]


def test_service_worker_never_caches_api_or_uploads(client):
    sw = client.get("/sw.js").text
    assert 'req.method !== "GET") return' in sw           # POST uploads bypass
    for rx in ["/^\\/api\\//", "/^\\/media\\//", "/^\\/admin\\//", "/^\\/references\\//"]:
        assert rx in sw
    # nothing under /api or /media is ever listed in the precache shell
    shell = re.search(r"const SHELL = \[(.*?)\];", sw, re.S).group(1)
    assert "/api" not in shell and "/media" not in shell and "/references" not in shell


def test_service_worker_precache_urls_all_resolve(client):
    sw = client.get("/sw.js").text
    shell = re.search(r"const SHELL = \[(.*?)\];", sw, re.S).group(1)
    for u in re.findall(r'"(/[^"]*)"', shell):
        assert client.get(u).status_code == 200, u


def test_offline_page_and_install_hint_script(client):
    assert "offline" in client.get("/offline").text.lower()
    js = client.get("/static/pwa.js").text
    assert "beforeinstallprompt" in js and "Add to Home" in js and "display-mode: standalone" in js


def test_assetlinks_route(client, tmp_path):
    r = client.get("/.well-known/assetlinks.json")
    assert r.status_code == 200
    assert isinstance(r.json(), list)
    cfg = json.loads((ROOT / "config" / "assetlinks.json").read_text())
    for entry in cfg:
        assert entry["relation"] == ["delegate_permission/common.handle_all_urls"]
        fp = entry["target"]["sha256_cert_fingerprints"]
        assert all(re.fullmatch(r"([0-9A-F]{2}:){31}[0-9A-F]{2}", x) for x in fp)
        assert entry["target"]["namespace"] == "android_app"
