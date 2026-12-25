import re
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
    assert "rate_sps" in card and len(card["rate_sps"]) == 2
    assert "shakespeare" not in card["phrase"].lower()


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



def test_committed_bank_loads_full_pool(week1):
    from app.config import COMMITTED_BANK, default_bank_path, load_settings
    assert COMMITTED_BANK.exists()
    assert default_bank_path() == COMMITTED_BANK
    bank = load_bank_file(COMMITTED_BANK, ROOT)
    n = json.loads(COMMITTED_BANK.read_text())["count"]
    assert 35 <= n <= 50 and len(bank) == n  # narrowed roster: 35-50 iconic celebrities (owner decision, Dec 25, 2026)
    ids = [c.id for c in bank]
    assert len(set(ids)) == n
    names = {c.name for c in bank}
    assert {"Jack Nicholson", "Jason Statham", "Morgan Freeman", "Christopher Walken"} <= names
    assert all(c.reference_clip is None and not c.has_reference for c in bank)
    phrases = [c.phrase.strip().lower() for c in bank]
    # One shared pool of phrases, reused by every profile (see tests/test_phrase_pool.py).
    from app.phrase_pool import load_pool
    # Every default line comes from the 100-quote pool (44 celebrities can't cover all 100; Create Your Own offers them all).
    assert all(p for p in phrases) and set(phrases) <= {p.text.strip().lower() for p in load_pool()}
    pool = generator_pool(COMMITTED_BANK, week1, ROOT)
    assert len(pool) == n
    assert [c.id for c in pool[:3]] == [c.id for c in week1.celebrities]
    # Settings default points at the committed file
    assert load_settings().celebrity_bank == COMMITTED_BANK


def test_committed_bank_is_used_by_app(tmp_settings, week1):
    from app.config import COMMITTED_BANK
    from app.main import create_app
    from app.services import Hotline
    from fastapi.testclient import TestClient
    tmp_settings.celebrity_bank = COMMITTED_BANK
    hl = Hotline(tmp_settings)
    with TestClient(create_app(tmp_settings, hl)) as c:
        health = c.get("/health").json()
        n = json.loads(COMMITTED_BANK.read_text())["count"]
        assert health["ok"] and health["pool"] == n
        pool = c.get("/api/pool").json()["celebrities"]
        assert len(pool) == n
        ids = [x["id"] for x in pool]
        assert ids[:3] == [c.id for c in week1.celebrities]
        # deck has more than the weekly three and they vary
        assert 32 <= len(set(ids[3:])) <= 47 and len(set(ids)) == n
        for card in pool:
            assert card["name"] and card["phrase"]
            assert "path" not in card and "reference_clip" not in card


ARCHAIC = re.compile(r"(?<![\w'])(thee|thou|thy|hath|doth|'tis|ere|wherefore)(?![\w'])", re.I)


def test_committed_bank_uses_modern_language_only():
    """Owner rule: no Shakespeare, no King James Bible, no archaic wording in any phrase."""
    from app.config import COMMITTED_BANK
    raw = json.loads(COMMITTED_BANK.read_text())
    bad = []
    for c in raw["celebrities"]:
        p = c["phrase"]
        src = (p["source"] + " " + p.get("source_url", "")).lower()
        if ARCHAIC.search(p["text"].replace("\u2019", "'")) or "shakespeare" in src or "king james" in src:
            bad.append(c["id"])
    assert bad == []
    assert all(c["phrase"]["text_verified"] for c in raw["celebrities"])
    assert not [p for p in __import__("json").loads((COMMITTED_BANK.parent / "phrase_pool.json").read_text())["phrases"]
                if ARCHAIC.search(p["text"].replace("\u2019", "'"))]


def test_archaic_marker_regex_catches_examples():
    for t in ["Wherefore art thou Romeo", "'Tis the season", "I come to thee", "Thy will be done", "He hath", "Ere long", "Doth protest"]:
        assert ARCHAIC.search(t), t
    assert not ARCHAIC.search("There were three ferrets here, tis-sue, thyme, and therefore heretics.")
