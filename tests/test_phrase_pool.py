"""The shared phrase pool: ~30 widely known public-domain lines reused by every celebrity profile."""
import json
import re

import pytest
from fastapi.testclient import TestClient

from app.bank import load_bank_file, public_card
from app.challenges import load_challenge, sentence_count
from app.config import COMMITTED_BANK
from app.phrase_pool import EXCLUDED_MARKERS, MAX_SECONDS, MIN_SECONDS, POOL_PATH, load_pool
from tests.conftest import ROOT

RAW_POOL = json.loads(POOL_PATH.read_text())
POOL = load_pool()
BY_ID = {p.id: p for p in POOL}
RAW_BANK = json.loads(COMMITTED_BANK.read_text())
ARCHAIC = re.compile(r"(?<![\w'])(thee|thou|thy|hath|doth|'tis|ere|wherefore)(?![\w'])", re.I)


def test_pool_size_is_25_to_35():
    assert 25 <= len(POOL) <= 35
    assert RAW_POOL["count"] == len(POOL) == len({p.id for p in POOL})
    assert len({p.text for p in POOL}) == len(POOL)


@pytest.mark.parametrize("e", RAW_POOL["phrases"], ids=lambda e: e["id"])
def test_every_phrase_is_attributed(e):
    for k in ("author", "work", "year", "source", "public_domain_basis", "kind", "verification"):
        assert str(e.get(k) or "").strip(), f"{e['id']} missing {k}"
    # author, work and year all appear in the one-line source shown on cards
    for k in ("author", "work", "year"):
        assert e[k] in e["source"], (e["id"], k)
    assert e["source"].lower().endswith("(public domain)")
    assert len(e["public_domain_basis"]) >= 25
    if e["kind"] == "nursery-rhyme":
        assert "Traditional nursery rhyme" in e["author"] or e["author"] in ("Jane Taylor", "Sarah Josepha Hale")
    if e["kind"] == "proverbs":
        assert e["author"] == "Traditional proverbs"
    if e["source_url"]:
        assert e["source_url"].startswith("https://")


def test_no_mlk_and_no_excluded_content():
    for e in RAW_POOL["phrases"]:
        hay = " ".join(str(e[k]) for k in ("text", "author", "work", "source", "source_url") if e.get(k)).lower()
        for marker in EXCLUDED_MARKERS:
            assert not re.search(r"\b" + re.escape(marker) + r"\b", hay), (e["id"], marker)
    texts = " ".join(p.text.lower() for p in POOL)
    assert "have a dream" not in texts and "free at last" not in texts
    assert not any("king" == p.author.split()[-1].lower() for p in POOL)  # no Martin Luther King Jr.
    # whole bank too: nothing but pool phrases, so nothing excluded can slip in per profile
    for c in RAW_BANK["celebrities"]:
        blob = json.dumps(c["phrase"]).lower()
        assert "dream" not in blob and "martin luther" not in blob and "shakespeare" not in blob and "king james" not in blob


def test_pool_is_modern_readable_and_fits_a_take():
    for p in POOL:
        assert not ARCHAIC.search(p.text.replace("\u2019", "'")), p.id
        assert 8 <= p.word_count and 1 <= sentence_count(p.text) <= 3, p.id
    # every phrase is a sensible length for at least one style of speaker (5 to 21 seconds)
    for p in POOL:
        assert any(MIN_SECONDS <= p.seconds_at(r) <= MAX_SECONDS for r in (2.4, 3.0, 3.5, 4.0, 4.5)), p.id


def test_includes_the_requested_lines():
    texts = " ".join(p.text for p in POOL)
    for needle in ("ask not what your country can do for you", "We choose to go to the Moon",
                   "one small step for man", "only thing we have to fear is fear itself",
                   "Four score and seven years ago", "tear down this wall"):
        assert needle in texts, needle
    kinds = {p.kind for p in POOL}
    assert {"speech", "nursery-rhyme", "proverbs"} <= kinds


def test_every_profile_resolves_to_pool_phrases():
    profiles = RAW_BANK["celebrities"]
    assert len(profiles) == RAW_BANK["count"] == 1000
    used = set()
    for c in profiles:
        ph = c["phrase"]
        p = BY_ID[ph["pool_id"]]
        assert ph["text"] == p.text and ph["source"] == p.source
        assert ph["author"] == p.author and ph["work"] == p.work and ph["year"] == p.year
        assert c["delivery_profile"] and c["style_rubric"]  # voice-style data untouched
        used.add(p.id)
    assert used == set(BY_ID)  # every pool phrase is used
    # and the app's loader sees the same thing
    loaded = load_bank_file(COMMITTED_BANK, ROOT)
    assert len(loaded) == 1000
    for c in loaded:
        assert c.phrase in {p.text for p in POOL} and c.phrase_meta["pool_id"] in BY_ID
        assert 8 <= len(c.phrase.split()) and sentence_count(c.phrase) <= 3


def test_profile_phrase_fits_its_pace():
    for c in RAW_BANK["celebrities"]:
        rate = sum(c["delivery_profile"]["rate_sps"]) / 2
        secs = BY_ID[c["phrase"]["pool_id"]].seconds_at(rate)
        assert MIN_SECONDS - 0.5 <= secs <= MAX_SECONDS, (c["id"], secs)


def test_assignment_is_reproducible():
    from scripts.assign_pool_phrases import assign
    mapping = assign(RAW_BANK["celebrities"], POOL)
    assert all(RAW_BANK_BY[cid]["phrase"]["pool_id"] == pid for cid, pid in mapping.items())


RAW_BANK_BY = {c["id"]: c for c in RAW_BANK["celebrities"]}


def test_weekly_challenge_uses_pool_phrases():
    ch = load_challenge(ROOT / "challenges" / "2026-W49.json")
    assert [c.name for c in ch.celebrities] == ["Jack Nicholson", "Jason Statham", "Morgan Freeman"]
    for c in ch.celebrities:
        assert c.phrase in {p.text for p in POOL}
        assert c.phrase_meta["pool_id"] in BY_ID and "public domain" in c.phrase_source.lower()
        card = public_card(c)
        assert card["author"] and card["work"] and card["year"] and card["basis"]
        # same phrase in the bank for the same person
        assert RAW_BANK_BY[c.id]["phrase"]["pool_id"] == c.phrase_meta["pool_id"]


def test_mr_is_not_a_sentence_end():
    assert sentence_count("Come here to this gate! Mr. Gorbachev, open this gate! Mr. Gorbachev, tear down this wall!") == 3


def test_cards_and_pages_show_attribution(tmp_settings):
    from app.main import create_app
    from app.services import Hotline
    tmp_settings.celebrity_bank = COMMITTED_BANK
    with TestClient(create_app(tmp_settings, Hotline(tmp_settings))) as c:
        cards = c.get("/api/pool").json()["celebrities"]
        assert len(cards) == 1000
        for card in cards:
            assert card["author"] and card["work"] and card["year"] and card["basis"]
            assert card["phrase_source"].startswith(card["author"])
        home = c.get("/").text
        assert "John F. Kennedy, Inaugural Address, 1961" in home  # attribution printed on the card
        week = c.get("/challenge")
        assert week.status_code == 200 and "Abraham Lincoln, Gettysburg Address, 1863" in week.text
        assert 'id="ov-attrib"' in home  # recording and score overlay attribution line
    js = (ROOT / "app" / "static" / "app.js").read_text()
    assert "showAttrib(celeb)" in js and "showAttrib(rec.celeb)" in js
