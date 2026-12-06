import asyncio
import json
import xml.etree.ElementTree as ET

import pytest

from app import DISCLAIMER, twiml
from app.host import HostSession, intro_greeting


class FakeSvc:
    scoring_cfg = {"reactions": {"cheer_at": 75, "roast_below": 50}}

    def __init__(self, score=None, post_ok=True):
        self.score, self.post_ok, self.posted, self.private = score, post_ok, [], []

    async def wait_for_score(self, take_id):
        return self.score

    def post_take(self, take_id):
        self.posted.append(take_id)
        return (self.post_ok, [] if self.post_ok else ["blocked_language"])

    def keep_private(self, take_id):
        self.private.append(take_id)


SCORE = {"total": 82.4, "mode": "profile", "breakdown": {"pace": 8, "energy": 7, "pitch": 9, "style_match": 8},
         "script": {"matched": 28, "phrase_words": 30}, "llm_reaction": None}


def run(coro):
    return asyncio.run(coro)


def prompt(t):
    return {"type": "prompt", "voicePrompt": t, "last": True}


def setup(phase="intro", **p):
    return {"type": "setup", "callSid": "CA1", "from": "+1555", "customParameters": {"phase": phase, **p}}


def test_intro_greeting_has_disclaimer_and_names(week1):
    g = intro_greeting(week1)
    assert DISCLAIMER in g and "twenty-one seconds" in g
    for c in week1.celebrities:
        assert c.name in g


def test_pick_confirm_record(week1):
    s = HostSession(week1, FakeSvc())
    assert run(s.handle(setup())) == []
    out = run(s.handle(prompt("JASON STATHAM")))
    assert "Jason Statham" in out[0]["token"] and week1.get("jason-statham").phrase in out[0]["token"]
    out = run(s.handle(prompt("say that again")))
    assert "again" in out[0]["token"].lower()
    out = run(s.handle(prompt("ready")))
    end = out[-1]
    assert end["type"] == "end"
    assert json.loads(end["handoffData"]) == {"action": "record", "celebrity_id": "jason-statham", "week_id": week1.week_id}
    assert any("_sleep" in m for m in out)  # lets TTS finish before ending the session


def test_dtmf_pick_and_partial_prompts_ignored(week1):
    s = HostSession(week1, FakeSvc())
    run(s.handle(setup()))
    assert run(s.handle({"type": "prompt", "voicePrompt": "Mor", "last": False})) == []
    out = run(s.handle({"type": "dtmf", "digit": "3"}))
    assert "Morgan Freeman" in out[0]["token"]


def test_unknown_pick_reprompts(week1):
    s = HostSession(week1, FakeSvc())
    out = run(s.handle(prompt("pizza")))
    assert "Didn't catch that" in out[0]["token"]


def verdict_session(week1, svc):
    s = HostSession(week1, svc)
    out = run(s.handle(setup("verdict", take_id="t1", celebrity_id="morgan-freeman")))
    return s, out


def test_verdict_and_consent_yes(week1):
    svc = FakeSvc(SCORE)
    s, out = verdict_session(week1, svc)
    t = out[0]["token"]
    assert "82 out of 100" in t and "post" in t.lower() and "yes or no" in t
    out = run(s.handle(prompt("yes, post it")))
    assert svc.posted == ["t1"] and "Posted" in out[0]["token"]


@pytest.mark.parametrize("answer", ["no", "don't post it", "do not post that", "nah keep it private"])
def test_consent_no_variants(week1, answer):
    svc = FakeSvc(SCORE)
    s, _ = verdict_session(week1, svc)
    run(s.handle(prompt(answer)))
    assert svc.posted == [] and svc.private == ["t1"]


def test_unclear_twice_defaults_private(week1):
    svc = FakeSvc(SCORE)
    s, _ = verdict_session(week1, svc)
    out = run(s.handle(prompt("hmm maybe")))
    assert "clear yes or no" in out[0]["token"]
    run(s.handle(prompt("what was the score again")))
    assert svc.posted == [] and svc.private == ["t1"]


def test_dtmf_consent(week1):
    svc = FakeSvc(SCORE)
    s, _ = verdict_session(week1, svc)
    run(s.handle({"type": "dtmf", "digit": "1"}))
    assert svc.posted == ["t1"]


def test_filter_rejection_message(week1):
    svc = FakeSvc(SCORE, post_ok=False)
    s, _ = verdict_session(week1, svc)
    out = run(s.handle(prompt("yes")))
    assert "stays private" in out[0]["token"]


def test_hangup_during_verdict_is_private(week1):
    svc = FakeSvc(SCORE)
    s, _ = verdict_session(week1, svc)
    s.on_close()
    assert svc.private == ["t1"] and svc.posted == []


def test_score_failure(week1):
    s, out = verdict_session(week1, FakeSvc(None))
    assert "stays private" in out[0]["token"]


def test_goodbye_and_again(week1):
    s, _ = verdict_session(week1, FakeSvc(SCORE))
    run(s.handle(prompt("no")))
    out = run(s.handle(prompt("goodbye")))
    assert json.loads(out[-1]["handoffData"]) == {"action": "hangup"} and DISCLAIMER in out[0]["token"]
    s, _ = verdict_session(week1, FakeSvc(SCORE))
    run(s.handle(prompt("no")))
    out = run(s.handle(prompt("again")))
    assert json.loads(out[-1]["handoffData"]) == {"action": "restart"}


def test_host_lines_have_no_impersonation_markers(week1):
    import app.host as h
    lines = h.CHEERS + h.SOLID + h.ROASTS
    for c in week1.celebrities:
        lines += [h.confirm_line(c), h.countdown_line(c)]
    text = " ".join(lines).lower()
    for marker in ["in my voice", "as i always say", "my catchphrase", "*in a"]:
        assert marker not in text


def test_twiml_conversation_relay():
    x = twiml.response(twiml.conversation_relay("wss://h.test/ws", "https://h.test/a", 'Hi & "welcome"', {"phase": "intro"},
                                                "Google", "en-US-Chirp3-HD-Charon"))
    root = ET.fromstring(x)
    conn = root.find("Connect")
    cr = conn.find("ConversationRelay")
    assert conn.get("action") == "https://h.test/a"
    assert cr.get("url") == "wss://h.test/ws" and cr.get("welcomeGreeting") == 'Hi & "welcome"'
    assert cr.get("dtmfDetection") == "true" and cr.get("ttsProvider") == "Google"
    assert cr.find("Parameter").attrib == {"name": "phase", "value": "intro"}


def test_twiml_record():
    root = ET.fromstring(twiml.response(twiml.record("https://h.test/r?take_id=1&x=2", "https://h.test/s")))
    r = root.find("Record")
    assert r.get("maxLength") == "21" and r.get("playBeep") == "true" and r.get("finishOnKey") == "#"
    assert r.get("action") == "https://h.test/r?take_id=1&x=2" and r.get("recordingStatusCallbackEvent") == "completed"
    assert r.get("transcribe") is None
