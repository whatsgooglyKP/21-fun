import json

from app.bank import generator_pool, load_bank_file, public_card
from app.challenges import current_challenge
from tests.conftest import ROOT


def test_missing_bank_falls_back(week1, tmp_path):
    pool = generator_pool(tmp_path / "nope.json", week1, ROOT)
    assert [c.id for c in pool] == [c.id for c in week1.celebrities]


def test_bank_file_extends_pool(week1, tmp_path):
    raw = {"celebrities": [
        {"id": "walken", "name": "Christopher Walken",
         "phrase": {"text": "I think the most important thing is to be still. Then everything else can happen around you.",
                    "source": "public-domain style stand-in line"},
         "style_rubric": {"summary": "Start-stop cadence.", "traits": ["pauses"], "avoid": []},
         "delivery_profile": {"rate_sps": [2.0, 3.5], "pitch_var_st": [2, 6], "pause_ratio": [0.2, 0.5], "energy_var_db": [4, 10]}},
        {"id": "morgan-freeman", "name": "Should be overridden by weekly",
         "phrase": week1.get("morgan-freeman").phrase},
    ]}
    path = tmp_path / "celebrity_bank.json"
    path.write_text(json.dumps(raw))
    loaded = load_bank_file(path, ROOT)
    assert {c.id for c in loaded} == {"walken", "morgan-freeman"}
    pool = generator_pool(path, week1, ROOT)
    ids = [c.id for c in pool]
    assert ids[:3] == [c.id for c in week1.celebrities]
    assert "walken" in ids
    assert pool[ids.index("morgan-freeman")].name == "Morgan Freeman"  # weekly wins


def test_public_card_hides_paths(week1):
    card = public_card(week1.celebrities[0])
    assert "path" not in card and "reference_clip" not in card
    assert card["name"] == "Jack Nicholson" and card["phrase"]


def test_skips_four_sentence_profiles(week1, tmp_path):
    raw = {"celebrities": [
        {"id": "too-long", "name": "Too Long",
         "phrase": "One. Two. Three. Four."},
        {"id": "ok", "name": "Ok Person",
         "phrase": "Just one solid sentence that is long enough to score."},
    ]}
    path = tmp_path / "celebrity_bank.json"
    path.write_text(json.dumps(raw))
    ids = [c.id for c in load_bank_file(path, ROOT)]
    assert ids == ["ok"]
