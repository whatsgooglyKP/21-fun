"""End-to-end tests for the standalone web app (no Twilio)."""
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import DISCLAIMER
from app.main import create_app
from app.services import Hotline
from app.stt import FixedTranscriber
from tests.conftest import ROOT, speechlike


@pytest.fixture
def env(tmp_settings, week1, samples_dir):
    take_wav = speechlike(samples_dir / "pytest-web-take.wav", seconds=11)
    hl = Hotline(tmp_settings, transcriber=FixedTranscriber(week1.get("morgan-freeman").phrase))
    app = create_app(tmp_settings, hl)
    with TestClient(app) as c:
        yield c, hl, take_wav, week1
    take_wav.unlink(missing_ok=True)


def post_take_file(c, wav, celebrity_id="morgan-freeman", origin="generator"):
    with open(wav, "rb") as f:
        return c.post("/api/take", data={"celebrity_id": celebrity_id, "origin": origin},
                      files={"audio": ("take.wav", f, "audio/wav")})


def test_tabs_and_disclaimer(env):
    c, hl, wav, week1 = env
    for path, tab in [("/", "Generate"), ("/challenge", "Challenge"), ("/gallery", "Gallery"), ("/leaderboard", "Board")]:
        html = c.get(path).text
        assert DISCLAIMER in html
        assert 'class="tabs"' in html
        assert tab in html
        assert "<img" not in html


def test_challenge_page_has_three_cards(env):
    c, hl, wav, week1 = env
    html = c.get("/challenge").text
    assert html.count('class="week-card"') == 3 or html.count("week-card") == 3
    for celeb in week1.celebrities:
        assert celeb.name in html
        # phrases may be HTML-escaped (apostrophes)
        assert celeb.phrase[:20] in html or celeb.phrase.replace("'", "&#39;") in html or celeb.phrase.split(",")[0] in html
        assert "public domain" in html.lower() or celeb.phrase_source.split("(")[0].strip()[:20] in html


def test_generate_page_has_swipe_card(env):
    c, *_ = env
    html = c.get("/").text
    assert "impr-card" in html and "btn-skip" in html and "btn-record" in html
    assert "/static/swipe.js" in html


def test_pool_fallback_is_weekly_three(env):
    c, hl, wav, week1 = env
    pool = c.get("/api/pool").json()["celebrities"]
    assert [x["id"] for x in pool] == [x.id for x in week1.celebrities]
    assert "path" not in json.dumps(pool)  # never leak a reference file path
    assert "reference_clip" not in json.dumps(pool)


def test_full_flow_score_consent_vote_report(env):
    c, hl, wav, week1 = env
    r = post_take_file(c, wav, "morgan-freeman")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["ok"] and body["score"]["script"]["accuracy"] == 1.0
    tid = body["take_id"]
    assert "+1555" not in json.dumps(hl.db.get_take(tid))
    assert "out of 100" in body["verdict"]
    assert c.get(f"/media/{tid}.wav").status_code == 404  # not public yet

    no = c.post("/api/consent", data={"take_id": tid, "post": "no"})
    # that take is now private; do a second take and post it
    r = post_take_file(c, wav, "morgan-freeman")
    tid = r.json()["take_id"]
    yes = c.post("/api/consent", data={"take_id": tid, "post": "yes"}).json()
    assert yes["ok"] and yes["status"] == "posted"
    assert c.get(f"/media/{tid}.wav").status_code == 200
    assert tid in c.get("/gallery").text

    v = c.post("/api/vote", data={"take_id": tid, "rating": 5})
    assert v.status_code == 200 and v.json()["votes"] == 1
    assert c.post("/api/vote", data={"take_id": tid, "rating": 1}).json()["reason"] == "already_voted"
    assert c.post("/api/vote", data={"take_id": tid, "rating": 9}).status_code == 422
    board = c.get("/api/leaderboard").json()
    assert board[0]["take_id"] == tid

    for _ in range(3):
        with TestClient(c.app) as other:
            other.post("/api/report", data={"take_id": tid, "reason": "test"})
    assert hl.db.get_take(tid)["status"] == "hidden"
    assert c.get(f"/media/{tid}.wav").status_code == 404


def test_filter_blocks_post(env, week1):
    c, hl, wav, _ = env
    hl.transcriber = FixedTranscriber("four score and seven fuck this")
    tid = post_take_file(c, wav).json()["take_id"]
    res = c.post("/api/consent", data={"take_id": tid, "post": "yes"}).json()
    assert res["ok"] is False and "blocked_language" in res["reasons"]
    assert hl.db.get_take(tid)["status"] == "rejected"


def test_unknown_celebrity(env):
    c, hl, wav, _ = env
    r = post_take_file(c, wav, "not-a-person")
    assert r.status_code == 404


def test_references_are_not_served(env, tmp_path):
    c, hl, wav, _ = env
    # even a real file under references/ must 404
    sneak = ROOT / "references" / "README.md"
    assert sneak.exists()
    assert c.get("/references/README.md").status_code == 404
    assert c.get("/references/stand-in-morgan-freeman.wav").status_code == 404


def test_admin_takedown(env):
    c, hl, wav, _ = env
    tid = post_take_file(c, wav).json()["take_id"]
    hl.post_take(tid)
    assert c.post(f"/admin/takedown/{tid}").status_code == 403
    assert c.post(f"/admin/takedown/{tid}", headers={"X-Admin-Token": "wrong"}).status_code == 403
    assert c.post(f"/admin/takedown/{tid}", headers={"X-Admin-Token": "admin-test-token"}).status_code == 200
    assert hl.db.get_take(tid)["status"] == "removed"


def test_healthz(env):
    c, *_ = env
    h = c.get("/healthz").json()
    assert h["ok"] and h["pool"] >= 3 and "twilio" not in json.dumps(h).lower()


def test_gitignore_hides_reference_wavs():
    gi = (ROOT / ".gitignore").read_text()
    assert "references/*.wav" in gi
    assert "data/" in gi


def test_head_on_root_and_health(env):
    c, *_ = env
    for path in ("/", "/health", "/healthz"):
        r = c.head(path)
        assert r.status_code == 200, (path, r.status_code, r.text)
        assert r.content == b""
    assert c.get("/health").json()["ok"]


def test_record_overlay_keeps_karaoke_line(env):
    c, *_ = env
    for path in ("/", "/challenge"):
        html = c.get(path).text
        assert 'id="ov-karaoke"' in html
        assert 'id="ov-celeb"' in html
        assert "/static/karaoke.js" in html
        assert 'class="karaoke"' in html
    css = c.get("/static/style.css").text
    assert ".karaoke" in css
    assert "prefers-reduced-motion" in css
    js = c.get("/static/app.js").text
    assert "showLine" in js and "startKaraoke" in js
    assert "ov-retry" in js and "ov-skip" in js


def test_record_does_not_read_the_line_aloud(env):
    c, *_ = env
    js = c.get("/static/app.js").text
    assert "Here's your line" not in js
    assert "speak(String(n))" not in js
    assert "Here's your line. " not in js
    # Countdown is visual only; a short beep/buzzer starts and ends the take.
    assert "buzzer.play()" in js
    # Host may still speak the verdict after scoring, but not the quote.
    assert "speak(data.verdict" in js


def test_stop_button_ends_recording_early(env):
    c, *_ = env
    js = c.get("/static/app.js").text
    css = c.get("/static/style.css").text
    assert "function stopRecording" in js
    assert 'id="ov-stop"' in js and "bindStopAction" in js
    assert "MIN_TAKE_S = 2" in js
    assert "showTooShort" in js and "Too short, try again" in js
    # Generate and Challenge both load the same overlay + app.js
    for path in ("/", "/challenge"):
        html = c.get(path).text
        assert "/static/app.js" in html
        assert "/static/silence.js" in html
        assert 'id="ov-actions"' in html
        assert 'id="buzzer"' in html
    # Stop is large, brand red, white, thumb-reachable at the bottom of the recording sheet
    assert ".btn.stop" in css
    assert "var(--brand)" in css.split(".btn.stop")[1][:200]
    assert "min-height:56px" in css
    assert "overlay.recording" in css
    # Tapping Stop plays the buzzer, freezes karaoke, and stops MediaRecorder
    assert "rec.karaokeAt = 0" in js
    assert "rec.recorder.stop()" in js
    # Early stop scores what was captured unless it's under 2 seconds
    stop_fn = js.split("function stopRecording")[1].split("function cancelSession")[0]
    assert "buzzer.play()" in stop_fn
    assert "elapsed < MIN_TAKE_S" in js


def test_service_worker_cache_version_bumped(env):
    c, *_ = env
    sw = c.get("/sw.js").text
    assert 'const VERSION = "v5"' in sw


def test_server_accepts_short_early_stop_and_rejects_tiny_takes(env, tmp_path):
    c, hl, _, _ = env
    mid = speechlike(tmp_path / "early-stop.wav", seconds=6, f0=110, syll_rate=4.0, pauses=(2.5,))
    r = post_take_file(c, mid, "morgan-freeman")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["ok"] is True
    dur = body["score"]["features"]["duration_s"]
    assert 5.5 < dur < 7.0  # not padded out to 21 seconds
    # Pause ratio is computed inside the speech span, not against a 21s pad
    assert body["score"]["features"]["pause_ratio"] < 0.5

    tiny = speechlike(tmp_path / "too-short.wav", seconds=1.2, f0=110, syll_rate=4.0, pauses=())
    r = post_take_file(c, tiny, "morgan-freeman")
    assert r.status_code == 422
    err = r.json()
    assert err["ok"] is False
    assert err["error"] == "too_short" or "too_short" in str(err.get("error"))



def test_silence_auto_stop_is_wired(env):
    c, *_ = env
    js = c.get("/static/app.js").text
    sil = c.get("/static/silence.js").text
    html = c.get("/").text
    assert "ImpressionSilence" in js
    assert "thresholdFromAmbient" in js and "detector.observe" in js
    assert "openMic" in js  # mic opens during the countdown to measure ambient noise
    assert "Wrapping up" in html or "ov-wrap" in html
    assert "SILENCE_AFTER_S = 2.5" in sil
    assert "MIN_SPEECH_S = 0.5" in sil
    css = c.get("/static/style.css").text
    assert ".wrap-up" in css and ".wrap-ring" in css
