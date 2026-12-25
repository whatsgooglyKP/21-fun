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
    for path, tab in [("/", "Generate"), ("/create", "Create"), ("/challenge", "Challenge"), ("/gallery", "Gallery"), ("/leaderboard", "Board")]:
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


def test_record_overlay_shows_plain_white_line_with_no_karaoke(env):
    c, *_ = env
    for path in ("/", "/challenge"):
        html = c.get(path).text
        assert 'id="ov-line"' in html and 'class="line-text"' in html
        assert 'id="ov-celeb"' in html
        assert "karaoke" not in html.lower()
    css = c.get("/static/style.css").text
    assert ".line-text" in css and "karaoke" not in css
    assert "color:#fff" in css.split(".line-text{")[1].split("}")[0]
    assert "prefers-reduced-motion" in css
    js = c.get("/static/app.js").text
    assert "showLine" in js
    # no timing / highlight code left
    for gone in ("karaoke", "Karaoke", "highlightDuration", "currentWordIndex", "tickKaraoke", "w now", "wordClass"):
        assert gone not in js, gone
    assert c.get("/static/karaoke.js").status_code == 404
    assert "/static/karaoke.js" not in c.get("/sw.js").text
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
    # Tapping Stop plays the buzzer and stops MediaRecorder; it does not upload or score by itself
    assert "rec.recorder.stop()" in js
    stop_fn = js.split("function stopRecording")[1].split("function cancelSession")[0]
    assert "buzzer.play()" in stop_fn
    assert "upload(" not in stop_fn and "/api/take" not in stop_fn
    assert "elapsed < MIN_TAKE_S" in js


def test_stop_silence_and_cap_land_on_score_it_do_over_screen(env):
    c, *_ = env
    js = c.get("/static/app.js").text
    css = c.get("/static/style.css").text
    capture = js.split("async function capture")[1].split("async function upload")[0]
    # every way a take ends (Stop, 2.5 s silence, 21 s cap) goes through showReview, never straight to upload
    assert 'stopRecording("silence")' in capture and 'rec.endReason = "max"' in capture
    assert "showReview(celeb, origin, blob" in capture
    assert "await upload(" not in capture
    review = js.split("function showReview")[1].split("function startAsr")[0]
    assert "Score It?" in review and "Do-Over" in review
    assert 'id="ov-score-it"' in review and 'id="ov-do-over"' in review
    assert "upload(celeb, blob, origin, gen)" in review          # Score It? submits the take
    assert "retrySession(celeb, origin)" in review               # Do-Over restarts the 3-2-1 for the same phrase
    retry = js.split("function retrySession")[1].split("function stopMic")[0]
    assert "runSession(celeb, origin)" in retry
    # green + red buttons
    assert ".btn.score{background:#16a34a" in css
    assert ".btn.redo{background:var(--brand)" in css
    # completeness shows in the score breakdown
    assert "completeness ×" in js and "cp.message" in js


def test_web_speech_is_optional_and_only_adds_a_heard_field(env):
    c, *_ = env
    js = c.get("/static/app.js").text
    assert "SpeechRecognition" in js and "if (!SR) return;" in js
    assert 'fd.append("heard"' in js


def test_service_worker_cache_version_bumped(env):
    c, *_ = env
    sw = c.get("/sw.js").text
    assert 'const VERSION = "v9"' in sw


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


def test_api_take_reports_completeness_and_accepts_heard(env, tmp_path):
    c, hl, _, _ = env
    short = speechlike(tmp_path / "short.wav", seconds=3.5, f0=110, syll_rate=4.0, pauses=())
    r = post_take_file(c, short, "morgan-freeman")
    body = r.json()
    comp = body["score"]["completeness"]
    assert comp["factor"] < 0.25 and "didn't finish the line" in comp["message"]
    assert "didn't finish the line" in body["verdict"]
    full = speechlike(tmp_path / "full.wav", seconds=16, f0=110, syll_rate=4.0, pauses=(5.0,))
    with open(full, "rb") as f:
        r = c.post("/api/take", data={"celebrity_id": "jack-nicholson", "origin": "weekly", "heard": "and so my fellow"},
                   files={"audio": ("take.wav", f, "audio/wav")})
    assert r.status_code == 200 and r.json()["ok"]       # the optional field is accepted
