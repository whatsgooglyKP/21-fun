from app import content_filter
from app.script_match import score_script, tokens
from app.security import hash_value

PHRASE = "Four score and seven years ago our fathers brought forth on this continent, a new nation."


def test_exact_match():
    r = score_script(PHRASE, "four score and seven years ago our fathers brought forth on this continent a new nation")
    assert r.accuracy == 1.0 and not r.missed and not r.extra


def test_digits_normalized():
    assert tokens("4 score and 7") == ["four", "score", "and", "seven"]


def test_partial_and_offscript():
    half = score_script(PHRASE, "four score and seven years ago our fathers")
    off = score_script(PHRASE, "hello is this the pizza place")
    assert 0.3 < half.recall < 0.7
    assert off.accuracy < 0.15 < half.accuracy
    assert score_script(PHRASE, "").accuracy == 0


def test_filter_blocks_and_allows():
    assert content_filter.check(PHRASE).ok
    assert not content_filter.check("you are a f***ing idiot fuck").ok
    assert "possible_phone_number" in content_filter.check("call me at 555 123 4567").reasons
    assert "possible_phone_number" in content_filter.check("five five five one two three four five six seven").reasons
    assert "possible_email" in content_filter.check("mail me at a@b.com").reasons


def test_hashing():
    h = hash_value("+15555550123", "salt")
    assert h != "+15555550123" and len(h) == 64 and "5555550123" not in h
    assert h == hash_value("+15555550123", "salt") != hash_value("+15555550123", "other")



