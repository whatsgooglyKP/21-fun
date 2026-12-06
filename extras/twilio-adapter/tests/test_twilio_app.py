import json
import time
import xml.etree.ElementTree as ET
from urllib.parse import urlparse

import pytest
from fastapi.testclient import TestClient

from app import DISCLAIMER
from app.main import create_app
from app.security import twilio_signature
from app.services import Hotline
from app.stt import FixedTranscriber
from tests.conftest import ROOT, speechlike

CALLER = {"From": "+15555550123", "To": "+15555550100", "CallSid": "CAtest0001"}


@pytest.fixture
def env(tmp_settings, week1, samples_dir):
    take_wav = speechlike(samples_dir / "pytest-take.wav", seconds=11)
    hl = Hotline(tmp_settings, transcriber=FixedTranscriber(week1.get("morgan-freeman").phrase))
    app = create_app(tmp_settings, hl)
    with TestClient(app) as c:
        yield c, hl, take_wav
    take_wav.unlink(missing_ok=True)


def record_take(c, hl, wav, celeb="morgan-freeman"):
    handoff = json.dumps({"action": "record", "celebrity_id": celeb, "week_id": "2026-W49"})
    tw = c.post("/twilio/connect-action", data={**CALLER, "HandoffData": handoff, "SessionStatus": "ended"}).text
    rec = ET.fromstring(tw).find("Record")
    a, s = urlparse(rec.get("action")), urlparse(rec.get("recordingStatusCallback"))
    tid = a.query.split("take_id=")[1].split("&")[0]
    return tid, a, s


def score_it(c, hl, wav, celeb="morgan-freeman"):
    tid, a, s = record_take(c, hl, wav, celeb)
    url = f"file://{wav.resolve()}"
    tw = c.post(f"{a.path}?{a.query}", data={**CALLER, "RecordingUrl": url, "Digits": ""}).text
    c.post(f"{s.path}?{s.query}", data={**CALLER, "RecordingStatus": "completed", "RecordingUrl": url})
    for _ in range(100):
        if hl.db.get_take(tid)["status"] in ("scored", "failed"):
            break
        time.sleep(0.05)
    return tid, tw


def test_voice_webhook(env):
    c, hl, _ = env
    root = ET.fromstring(c.post("/twilio/voice", data=CALLER).text)
    cr = root.find("./Connect/ConversationRelay")
    assert cr.get("url") == "wss://hotline.test/ws"
    assert DISCLAIMER in cr.get("welcomeGreeting")
    assert root.find("Connect").get("action") == "https://hotline.test/twilio/connect-action"


def test_full_flow_post_vote_report(env):
    c, hl, wav = env
    tid, tw = score_it(c, hl, wav)
    root = ET.fromstring(tw)
    assert root.find("Play").text.endswith("/static/buzzer.wav")
    params = {p.get("name"): p.get("value") for p in root.find("./Connect/ConversationRelay").findall("Parameter")}
    assert params == {"phase": "verdict", "take_id": tid, "celebrity_id": "morgan-freeman"}
    t = hl.db.get_take(tid)
    assert t["status"] == "scored" and t["score"]["script"]["accuracy"] == 1.0
    assert "+15555550123" not in json.dumps(t)  # only the hash is stored
    assert c.get(f"/media/{tid}.wav").status_code == 404  # not public before consent

    with c.websocket_connect("/ws") as ws:
        ws.send_text(json.dumps({"type": "setup", "customParameters": params}))
        verdict = json.loads(ws.receive_text())
        assert "out of 100" in verdict["token"]
        ws.send_text(json.dumps({"type": "prompt", "voicePrompt": "yes", "last": True}))
        assert "Posted" in json.loads(ws.receive_text())["token"]
    assert hl.db.get_take(tid)["status"] == "posted"
    assert c.get(f"/media/{tid}.wav").status_code == 200
    g = c.get("/gallery").text
    assert tid in g and DISCLAIMER in g

    r = c.post("/api/vote", data={"take_id": tid, "rating": 5})
    assert r.status_code == 200 and r.json()["votes"] == 1
    assert c.post("/api/vote", data={"take_id": tid, "rating": 1}).json()["reason"] == "already_voted"
    assert c.post("/api/vote", data={"take_id": tid, "rating": 9}).status_code == 422
    board = c.get("/api/leaderboard").json()
    assert board[0]["take_id"] == tid and board[0]["votes"] == 1

    # three different browsers report -> auto-hidden
    for _ in range(3):
        with TestClient(c.app) as other:
            other.post("/api/report", data={"take_id": tid, "reason": "test"})
    assert hl.db.get_take(tid)["status"] == "hidden"
    assert c.get(f"/media/{tid}.wav").status_code == 404


def test_ip_rate_limit(env):
    c, hl, wav = env
    tid, _ = score_it(c, hl, wav)
    hl.post_take(tid)
    codes = []
    for _ in range(7):
        with TestClient(c.app) as browser:  # new cookie each time, same IP
            codes.append(browser.post("/api/vote", data={"take_id": tid, "rating": 4}).json()["reason"])
    assert codes[:5] == ["ok"] * 5 and codes[5] == "ip_limit_take"


def test_consent_no_deletes_audio(env):
    c, hl, wav = env
    tid, _ = score_it(c, hl, wav)
    with c.websocket_connect("/ws") as ws:
        ws.send_text(json.dumps({"type": "setup", "customParameters": {"phase": "verdict", "take_id": tid, "celebrity_id": "morgan-freeman"}}))
        ws.receive_text()
        ws.send_text(json.dumps({"type": "prompt", "voicePrompt": "no thanks", "last": True}))
        ws.receive_text()
    t = hl.db.get_take(tid)
    assert t["status"] == "private" and t["audio_path"] is None
    assert not (hl.s.recordings_dir / f"{tid}.wav").exists()


def test_hangup_mid_verdict_never_posts(env):
    c, hl, wav = env
    tid, _ = score_it(c, hl, wav)
    with c.websocket_connect("/ws") as ws:
        ws.send_text(json.dumps({"type": "setup", "customParameters": {"phase": "verdict", "take_id": tid, "celebrity_id": "morgan-freeman"}}))
        ws.receive_text()
    time.sleep(0.2)
    assert hl.db.get_take(tid)["status"] == "private"


def test_hangup_during_record(env):
    c, hl, wav = env
    tid, a, s = record_take(c, hl, wav)
    c.post(f"{a.path}?{a.query}", data={**CALLER, "RecordingUrl": f"file://{wav.resolve()}", "Digits": "hangup"})
    c.post(f"{s.path}?{s.query}", data={**CALLER, "RecordingStatus": "completed", "RecordingUrl": f"file://{wav.resolve()}"})
    time.sleep(0.3)
    t = hl.db.get_take(tid)
    assert t["status"] == "private" and t["score_json"] is None


def test_filter_blocks_post(env, week1):
    c, hl, wav = env
    hl.transcriber = FixedTranscriber("four score and seven fuck this")
    tid, _ = score_it(c, hl, wav)
    ok, reasons = hl.post_take(tid)
    assert not ok and "blocked_language" in reasons and hl.db.get_take(tid)["status"] == "rejected"


def test_recording_url_restrictions(env):
    c, hl, wav = env
    with pytest.raises(PermissionError):
        hl._download("x", "https://evil.example.com/rec")
    with pytest.raises(PermissionError):
        hl._download("x", "file:///etc/passwd")
    hl.s.allow_file_recordings = False
    with pytest.raises(PermissionError):
        hl._download("x", f"file://{wav.resolve()}")


def test_admin_takedown(env):
    c, hl, wav = env
    tid, _ = score_it(c, hl, wav)
    hl.post_take(tid)
    assert c.post(f"/admin/takedown/{tid}").status_code == 403
    assert c.post(f"/admin/takedown/{tid}", headers={"X-Admin-Token": "wrong"}).status_code == 403
    assert c.post(f"/admin/takedown/{tid}", headers={"X-Admin-Token": "admin-test-token"}).status_code == 200
    assert hl.db.get_take(tid)["status"] == "removed" and c.get(f"/media/{tid}.wav").status_code == 404


def test_pages_show_disclaimer_and_no_celebrity_media(env):
    c, _, _ = env
    for path in ["/", "/gallery", "/leaderboard"]:
        html = c.get(path).text
        assert DISCLAIMER in html
        assert "<img" not in html  # no celebrity photos
    assert c.get("/references/README.md").status_code == 404


def test_signature_enforced(tmp_settings, week1):
    tmp_settings.validate_signature = True
    tmp_settings.twilio_auth_token = "test-token-not-real"
    app = create_app(tmp_settings, Hotline(tmp_settings, transcriber=FixedTranscriber("")))
    with TestClient(app) as c:
        assert c.post("/twilio/voice", data=CALLER).status_code == 403
        sig = twilio_signature("test-token-not-real", "https://hotline.test/twilio/voice", CALLER)
        assert c.post("/twilio/voice", data=CALLER, headers={"X-Twilio-Signature": sig}).status_code == 200


def test_weekly_reset(env):
    c, hl, wav = env
    tid, _ = score_it(c, hl, wav)
    hl.post_take(tid)
    hl.db.update_take(tid, week_id="2026-W40")  # pretend it was last month's week
    assert c.get("/api/leaderboard").json() == []
