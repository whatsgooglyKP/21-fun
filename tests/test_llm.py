import json

import httpx
import pytest

from app.audio_features import extract
from app.llm import AnthropicProvider, GeminiProvider, MockProvider, OpenAIProvider, make_provider
from app.scoring import judge_style, delivery_profile_score
from tests.conftest import speechlike


def client(capture, payload):
    def handler(req: httpx.Request):
        capture.append(req)
        return httpx.Response(200, json=payload)
    return httpx.Client(transport=httpx.MockTransport(handler))


def test_mock_default():
    assert make_provider("mock").name == "mock"
    with pytest.raises(ValueError):
        make_provider("nope")


def test_missing_key(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    with pytest.raises(ValueError, match="missing API key"):
        make_provider("openai")


def test_openai_shape():
    cap = []
    p = OpenAIProvider("k", "m", client=client(cap, {"choices": [{"message": {"content": '{"style": 7}'}}]}))
    assert p.complete("sys", "usr") == '{"style": 7}'
    body = json.loads(cap[0].content)
    assert cap[0].url == "https://api.openai.com/v1/chat/completions"
    assert body["messages"][0] == {"role": "system", "content": "sys"} and body["response_format"]["type"] == "json_object"
    assert cap[0].headers["authorization"] == "Bearer k"


def test_anthropic_shape():
    cap = []
    p = AnthropicProvider("k", "m", client=client(cap, {"content": [{"type": "text", "text": "{}"}]}))
    assert p.complete("sys", "usr") == "{}"
    assert cap[0].url == "https://api.anthropic.com/v1/messages"
    assert cap[0].headers["x-api-key"] == "k" and json.loads(cap[0].content)["system"] == "sys"


def test_gemini_shape():
    cap = []
    p = GeminiProvider("k", "gm", client=client(cap, {"candidates": [{"content": {"parts": [{"text": "{}"}]}}]}))
    assert p.complete("sys", "usr") == "{}"
    assert str(cap[0].url).endswith("/models/gm:generateContent") and cap[0].headers["x-goog-api-key"] == "k"


class FakeLLM:
    name = "fake"

    def __init__(self, reply=None, boom=False):
        self.reply, self.boom, self.prompts = reply, boom, []

    def complete(self, system, user, json_mode=True):
        self.prompts.append((system, user))
        if self.boom:
            raise httpx.ConnectError("down")
        return self.reply


@pytest.fixture
def feats(tmp_path):
    return extract(speechlike(tmp_path / "a.wav"))


def test_style_uses_llm(week1, feats):
    c = week1.celebrities[2]
    llm = FakeLLM('{"style": 8, "reaction": "Smooth as a jazz radio host at midnight."}')
    r = judge_style(llm, c, c.phrase, feats, delivery_profile_score(feats, c.delivery_profile), None)
    assert r.score == pytest.approx(0.8) and r.source == "llm:fake" and r.reaction
    system, user = llm.prompts[0]
    assert "never write lines in the celebrity's voice" in system and "style_rubric" in user


def test_style_falls_back(week1, feats):
    c = week1.celebrities[2]
    d = delivery_profile_score(feats, c.delivery_profile)
    assert judge_style(FakeLLM(boom=True), c, c.phrase, feats, d, None).source == "heuristic-fallback"
    assert judge_style(FakeLLM("not json"), c, c.phrase, feats, d, None).source == "heuristic-fallback"
    assert judge_style(MockProvider(), c, c.phrase, feats, d, None).source == "heuristic"


def test_offensive_llm_reaction_dropped(week1, feats):
    c = week1.celebrities[0]
    r = judge_style(FakeLLM('{"style": 5, "reaction": "that was shit"}'), c, c.phrase, feats,
                    delivery_profile_score(feats, c.delivery_profile), None)
    assert r.reaction is None
