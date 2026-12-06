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
    assert m["name"] == "..2-1 fun" and m["short_name"] == "..2-1 fun"
    assert m["display"] == "standalone" and m["orientation"] == "portrait"
    assert m["start_url"].startswith("/") and m["scope"] == "/"
    assert m["theme_color"].lower() == "#f22f46" and m["background_color"].lower() == "#0f0c1d"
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
    brand = re.search(r"--brand:(#[0-9a-fA-F]{6})", css).group(1).lower()
    bg = re.search(r"--bg:(#[0-9a-fA-F]{6})", css).group(1).lower()
    assert brand == "#f22f46"
    manifest = client.get("/manifest.webmanifest").json()
    assert manifest["theme_color"].lower() == brand
    assert manifest["background_color"].lower() == bg
    html = client.get("/").text
    assert f'content="{brand}"' in html.lower()
    assert 'aria-label="..2-1 fun"' in html
    assert 'logo-mark' in html and 'logo-fun' in html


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


def _rel_lum(hex_color: str) -> float:
    h = hex_color.lstrip("#")
    rgb = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    def to_lin(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (to_lin(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _contrast(a: str, b: str) -> float:
    lo, hi = sorted((_rel_lum(a), _rel_lum(b)))
    return (hi + 0.05) / (lo + 0.05)


def test_body_text_meets_wcag_aa(client):
    css = client.get("/static/style.css").text
    def var(name):
        return re.search(rf"--{name}:(#[0-9a-fA-F]{{6}})", css).group(1)
    bg, fg, muted, acc, brand = var("bg"), var("fg"), var("muted"), var("acc"), var("brand")
    assert _contrast(fg, bg) >= 4.5
    assert _contrast(muted, bg) >= 4.5
    assert _contrast(acc, bg) >= 4.5
    assert _contrast(brand, bg) >= 4.5  # large logo / timer on the dark canvas
    assert _contrast("#ffffff", bg) >= 4.5  # "fun" wordmark
