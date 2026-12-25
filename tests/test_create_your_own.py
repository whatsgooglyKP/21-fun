"""Create Your Own: pick a celebrity, pick a presidential quote, record, get scored against that celebrity and that quote."""
import json
import re
import shutil
import subprocess

import pytest
from fastapi.testclient import TestClient

from app.challenges import norm_text
from app.config import COMMITTED_BANK
from app.main import create_app
from app.phrase_pool import load_pool
from app.services import Hotline
from app.stt import FixedTranscriber
from tests.conftest import ROOT, speechlike

POOL = {p.id: p for p in load_pool()}
QUOTE = POOL["fdr-fear"]


@pytest.fixture
def env(tmp_settings, samples_dir):
    tmp_settings.celebrity_bank = COMMITTED_BANK
    wav = speechlike(samples_dir / "pytest-create-take.wav", seconds=12)
    hl = Hotline(tmp_settings, transcriber=FixedTranscriber(QUOTE.text))
    with TestClient(create_app(tmp_settings, hl)) as c:
        yield c, hl, wav
    wav.unlink(missing_ok=True)


def post(c, wav, **data):
    with open(wav, "rb") as f:
        return c.post("/api/take", data=data, files={"audio": ("take.wav", f, "audio/wav")})


def test_home_screen_has_a_visible_entry_point_and_a_tab(env):
    c, *_ = env
    home = c.get("/").text
    assert 'id="create-cta"' in home and 'href="/create"' in home and "Create Your Own" in home
    assert home.index('id="create-cta"') < home.index('id="deck"')          # above the card deck, no scrolling needed
    assert '<a href="/create"' in home and "<span>Create</span>" in home    # also in the tab bar


def test_create_page_has_three_steps_search_filters_and_lock_in_buttons(env):
    c, *_ = env
    html = c.get("/create").text
    for needle in ('id="step-1"', 'id="step-2"', 'id="step-3"', 'id="c-search"', 'id="c-chips"', 'id="q-search"', 'id="q-sort"',
                   'id="c-lock"', "Lock in this celebrity", 'id="q-lock"', "Lock in this text", 'id="c-prev"', 'id="c-next"',
                   'id="q-prev"', 'id="q-next"', 'id="r-go"', 'id="r-change-c"', 'id="r-change-q"', 'id="q-back"',
                   'role="group" aria-roledescription="carousel"'):
        assert needle in html, needle
    assert "/static/create.js" in html and "/static/app.js" in html
    assert 'id="overlay"' in html                                           # the normal recording overlay is on this page too


def test_celebrity_picker_api_is_compact_and_covers_the_whole_roster(env):
    c, *_ = env
    r = c.get("/api/create/celebrities")
    celebs = r.json()["celebrities"]
    n = json.loads(COMMITTED_BANK.read_text())["count"]
    assert 35 <= n <= 50 and len(celebs) == n and len({x["id"] for x in celebs}) == n
    assert {"id", "name", "category", "era", "summary", "rate_sps", "aliases"} <= set(celebs[0])
    assert all("phrase" not in x for x in celebs)                           # no per-celebrity text: the quote is chosen separately
    assert len(r.content) < 450_000                                         # one small download, not heavy cards
    assert {x["category"] for x in celebs} >= {"actor", "musician", "comedian", "politician", "tv-host"}
    assert [x["name"] for x in celebs[:3]] == ["Jack Nicholson", "Jason Statham", "Morgan Freeman"]


def test_quote_picker_api_is_the_ranked_presidential_pool(env):
    c, *_ = env
    qs = c.get("/api/create/quotes").json()
    assert "not survey data" in qs["ranking_note"]
    quotes = qs["quotes"]
    assert [q["rank"] for q in quotes] == list(range(1, 101))
    assert quotes[0]["id"] == "jfk-ask-not" and all(q["pool_size"] == 100 and q["author"] and q["work"] and q["year"] for q in quotes)


def test_create_take_is_scored_with_the_locked_celebrity_and_the_locked_quote(env):
    c, hl, wav = env
    r = post(c, wav, celebrity_id="jack-nicholson", origin="create", quote_id=QUOTE.id)
    body = r.json()
    assert r.status_code == 200 and body["ok"], body
    # the card that comes back is the locked celebrity reading the locked quote
    assert body["celebrity"]["name"] == "Jack Nicholson" and body["celebrity"]["phrase"] == QUOTE.text
    assert body["celebrity"]["author"] == "Franklin D. Roosevelt" and body["celebrity"]["rank"] == QUOTE.rank
    # script accuracy was measured against the quote, not against Nicholson's usual line
    assert body["score"]["script"]["phrase_words"] == len(norm_text(QUOTE.text).split())
    assert body["score"]["script"]["recall"] > 0.95
    take = hl.db.get_take(body["take_id"])
    assert take["origin"] == "create" and take["quote_id"] == QUOTE.id and take["celebrity_id"] == "jack-nicholson"
    # the same celebrity's normal take still uses their own line
    normal = post(c, wav, celebrity_id="jack-nicholson", origin="generator").json()
    assert normal["score"]["script"]["phrase_words"] != body["score"]["script"]["phrase_words"] or normal["score"]["script"]["recall"] < 0.95


def test_create_voice_profile_comes_from_the_locked_celebrity(env):
    c, hl, wav = env
    a = post(c, wav, celebrity_id="jack-nicholson", origin="create", quote_id=QUOTE.id).json()
    b = post(c, wav, celebrity_id="morgan-freeman", origin="create", quote_id=QUOTE.id).json()
    assert a["ok"] and b["ok"]
    assert a["score"]["breakdown"] != b["score"]["breakdown"]               # different voice profiles judge the same take differently
    assert hl.with_quote(hl.find_celebrity("morgan-freeman"), QUOTE.id).delivery_profile == hl.find_celebrity("morgan-freeman").delivery_profile


def test_create_accepts_any_roster_celebrity_with_any_of_the_100_quotes(env):
    c, hl, _ = env
    celebs = c.get("/api/create/celebrities").json()["celebrities"]
    quotes = c.get("/api/create/quotes").json()["quotes"]
    assert len(quotes) == 100
    for celeb in celebs:
        for q in quotes:
            locked = hl.with_quote(hl.find_celebrity(celeb["id"]), q["id"])
            assert locked is not None and locked.phrase == POOL[q["id"]].text, (celeb["id"], q["id"])
            assert locked.delivery_profile == hl.find_celebrity(celeb["id"]).delivery_profile


def test_create_rejects_unknown_or_missing_quote(env):
    c, hl, wav = env
    assert post(c, wav, celebrity_id="jack-nicholson", origin="create", quote_id="nope").status_code == 404
    assert post(c, wav, celebrity_id="jack-nicholson", origin="create").status_code == 400
    assert post(c, wav, celebrity_id="nobody-here", origin="create", quote_id=QUOTE.id).status_code == 404


def test_create_js_swipe_keyboard_and_lazy_rendering():
    js = (ROOT / "app" / "static" / "create.js").read_text()
    for needle in ("pointerdown", "pointerup", '"ArrowLeft"', '"ArrowRight"', '"Home"', '"End"', 'e.key === "Enter"',
                   "setStep(2)", "setStep(3)", "ImpressionRecord.run(buildCard(), \"create\")", "quote_id: x.id", "aria-pressed"):
        assert needle in js, needle
    # only the current card is in the DOM: no loop renders the whole celebrity list
    assert "state.cList.slice(0, 6)" in js
    assert not re.search(r"cList\.forEach|celebs\.forEach\([^)]*createElement", js)
    app_js = (ROOT / "app" / "static" / "app.js").read_text()
    assert "window.ImpressionRecord" in app_js and 'fd.append("quote_id"' in app_js and '"create"' in app_js
    # the locked card keeps the normal recording flow: plain line, Stop, Score It? / Do-Over
    assert "showReview(" in app_js and "ov-do-over" in app_js


def test_service_worker_caches_create_js(env):
    c, *_ = env
    sw = c.get("/sw.js").text
    assert "/static/create.js" in sw and 'const VERSION = "v9"' in sw


NODE_PATH = "/workspace/oawc/pw/node_modules"


@pytest.mark.skipif(not shutil.which("node") or not shutil.which("google-chrome"), reason="needs node + a browser")
def test_create_flow_in_a_real_browser():
    import os
    if not os.path.isdir(NODE_PATH):
        pytest.skip("playwright not installed")
    r = subprocess.run(["node", str(ROOT / "tests" / "e2e_create.js")], capture_output=True, text=True, timeout=240,
                       env={**os.environ, "NODE_PATH": NODE_PATH})
    assert r.returncode == 0, r.stdout[-3000:] + r.stderr[-3000:]
    assert "e2e ok" in r.stdout
