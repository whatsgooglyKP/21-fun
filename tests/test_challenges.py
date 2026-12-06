import copy
import datetime as dt
import json

import pytest

from app.challenges import ChallengeError, current_challenge, load_challenge
from tests.conftest import ROOT

RAW = json.loads((ROOT / "challenges" / "2026-W49.json").read_text())


def write(tmp_path, raw, name="w.json"):
    d = tmp_path / "challenges"
    d.mkdir(exist_ok=True)
    p = d / name
    p.write_text(json.dumps(raw))
    return p


def test_week1_targets(week1):
    assert week1.week_id == "2026-W49"
    assert [c.name for c in week1.celebrities] == ["Jack Nicholson", "Jason Statham", "Morgan Freeman"]
    for c in week1.celebrities:
        assert not c.has_reference  # no celebrity audio is shipped
        assert "public domain" in c.phrase_source.lower()


@pytest.mark.parametrize("said,expected", [
    ("Jason Statham", "jason-statham"), ("JASON STATHAM", "jason-statham"), ("jason statham", "jason-statham"),
    ("I'll do jAcK nIcHoLsOn please", "jack-nicholson"), ("Morgan", "morgan-freeman"), ("3", "morgan-freeman"),
    ("number two", "jason-statham"), ("the first one", "jack-nicholson"), ("Jack Nickelson", "jack-nicholson"),
    ("morgan freedman", "morgan-freeman"), ("Mórgan Fréeman", "morgan-freeman"), ("statham!", "jason-statham"),
])
def test_match_all_forms(week1, said, expected):
    assert week1.match(said).id == expected


@pytest.mark.parametrize("said", ["", "pizza", "uh I don't know"])
def test_match_none(week1, said):
    assert week1.match(said) is None


def test_requires_three(tmp_path):
    raw = copy.deepcopy(RAW)
    raw["celebrities"] = raw["celebrities"][:2]
    with pytest.raises(ChallengeError, match="exactly 3"):
        load_challenge(write(tmp_path, raw))


def test_phrase_length_checked(tmp_path):
    raw = copy.deepcopy(RAW)
    raw["celebrities"][0]["phrase"]["text"] = "Too short."
    with pytest.raises(ChallengeError, match="words"):
        load_challenge(write(tmp_path, raw))


def test_shared_phrase(tmp_path):
    raw = copy.deepcopy(RAW)
    raw["shared_phrase"] = {"text": "Mary had a little lamb, its fleece was white as snow, and everywhere that Mary went, the lamb was sure to go. It followed her to school one day, which was against the rule.", "source": "Sarah Josepha Hale, 1830 (public domain)"}
    for c in raw["celebrities"]:
        c.pop("phrase")
    ch = load_challenge(write(tmp_path, raw))
    assert len({c.phrase for c in ch.celebrities}) == 1


def _with_clip(**over):
    raw = copy.deepcopy(RAW)
    clip = {"path": "references/x.wav", "source_url": "https://commons.wikimedia.org/wiki/File:X.flac",
            "license": "CC BY 3.0", "license_url": "https://creativecommons.org/licenses/by/3.0/",
            "attribution": "BBC", "transcript": RAW["celebrities"][2]["phrase"]["text"],
            "start_s": 2.0, "end_s": 17.0, "duration_s": 15}
    clip.update(over)
    raw["celebrities"][2]["reference_clip"] = clip
    return raw


def test_reference_clip_ok(tmp_path):
    ch = load_challenge(write(tmp_path, _with_clip()))
    assert ch.celebrities[2].has_reference
    assert ch.celebrities[2].reference_clip["path"].endswith("references/x.wav")


@pytest.mark.parametrize("over,msg", [
    ({"license": "Standard YouTube License"}, "not allowed"),
    ({"source_url": "https://www.youtube.com/watch?v=abc", "license": "Public domain"}, "Creative Commons"),
    ({"attribution": ""}, "attribution"),
    ({"start_s": 0, "end_s": 45}, "10-21"),
    ({"start_s": None}, "start_s"),
])
def test_reference_clip_rules(tmp_path, over, msg):
    with pytest.raises(ChallengeError, match=msg):
        load_challenge(write(tmp_path, _with_clip(**over)))


def test_current_week_rolls_over(tmp_path):
    w1 = copy.deepcopy(RAW)
    w2 = copy.deepcopy(RAW)
    w2.update(week_id="2026-W51", starts="2026-12-14", title="Week 2")
    write(tmp_path, w1, "a.json")
    write(tmp_path, w2, "b.json")
    d = tmp_path / "challenges"
    assert current_challenge(d, dt.date(2026, 12, 5)).week_id == "2026-W49"
    assert current_challenge(d, dt.date(2026, 12, 14)).week_id == "2026-W51"
    assert current_challenge(d, dt.date(2026, 1, 1)).week_id == "2026-W49"


def test_sentence_count_limit(tmp_path):
    from app.challenges import sentence_count
    assert sentence_count("One sentence only.") == 1
    assert sentence_count("One. Two.") == 2
    assert sentence_count("One. Two. Three.") == 3
    raw = copy.deepcopy(RAW)
    raw["celebrities"][0]["phrase"]["text"] = "One sentence. Two sentences. Three sentences. And a forbidden fourth."
    with pytest.raises(ChallengeError, match="sentences"):
        load_challenge(write(tmp_path, raw))


def test_week1_phrases_are_1_to_3_sentences(week1):
    from app.challenges import sentence_count
    for c in week1.celebrities:
        assert 1 <= sentence_count(c.phrase) <= 3


def test_week1_phrases_use_modern_language(week1):
    for c in week1.celebrities:
        blob = (c.phrase + " " + c.phrase_source).lower()
        assert "shakespeare" not in blob
        assert "public domain" in c.phrase_source.lower()
