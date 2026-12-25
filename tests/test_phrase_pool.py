"""The shared phrase pool: exactly 100 verified quotes by U.S. presidents, ranked 1..100 (our recognition estimate)."""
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
RAW_BANK_BY = {c["id"]: c for c in RAW_BANK["celebrities"]}
ARCHAIC = re.compile(r"(?<![\w'])(thee|thou|thy|hath|doth|'tis|ere|wherefore)(?![\w'])", re.I)

PRESIDENTS = {
    "George Washington", "John Adams", "Thomas Jefferson", "James Madison", "James Monroe", "Andrew Jackson", "Abraham Lincoln",
    "Ulysses S. Grant", "Theodore Roosevelt", "William Howard Taft", "Woodrow Wilson", "Warren G. Harding", "Calvin Coolidge",
    "Herbert Hoover", "Franklin D. Roosevelt", "Harry S. Truman", "Dwight D. Eisenhower", "John F. Kennedy", "Lyndon B. Johnson",
    "Richard Nixon", "Gerald Ford", "Jimmy Carter", "Ronald Reagan", "George H. W. Bush", "Bill Clinton", "George W. Bush",
    "Barack Obama", "Donald Trump", "Joe Biden",
}


def test_exactly_100_quotes_with_unique_ids_and_text():
    assert len(POOL) == 100 == RAW_POOL["count"] == len({p.id for p in POOL})
    assert len({p.text for p in POOL}) == 100


def test_ranks_are_unique_1_to_100_and_the_file_is_in_rank_order():
    ranks = [p.rank for p in POOL]
    assert sorted(ranks) == list(range(1, 101))
    assert ranks == sorted(ranks)
    assert "estimate" in RAW_POOL["policy"]["ranking"].lower() and "not survey data" in RAW_POOL["policy"]["ranking"].lower()


def test_every_quote_is_by_a_us_president_and_fully_attributed():
    for e in RAW_POOL["phrases"]:
        assert e["author"] in PRESIDENTS, (e["id"], e["author"])
        for k in ("author", "work", "year", "date", "source", "source_url", "public_domain_basis", "kind", "verification", "delivery"):
            assert str(e.get(k) or "").strip(), f"{e['id']} missing {k}"
        for k in ("author", "work", "year"):
            assert e[k] in e["source"], (e["id"], k)
        assert e["source"].lower().endswith("(public domain)")
        assert e["date"].startswith(e["year"])
        assert e["source_url"].startswith("https://")
        assert "17 U.S.C." in e["public_domain_basis"] or "before 1931" in e["public_domain_basis"]
        # quotes said outside the presidency rely on being published before 1931
        if "before 1931" in e["public_domain_basis"]:
            assert int(e["year"]) < 1931, e["id"]


def test_no_excluded_content_and_no_campaign_or_estate_material():
    for e in RAW_POOL["phrases"]:
        hay = " ".join(str(e[k]) for k in ("text", "author", "work", "source", "source_url") if e.get(k)).lower()
        for marker in EXCLUDED_MARKERS:
            assert not re.search(r"\b" + re.escape(marker) + r"\b", hay), (e["id"], marker)
        assert e["kind"] in {"inaugural", "address", "speech", "remarks", "state-of-the-union", "letter"}
    texts = " ".join(p.text.lower() for p in POOL)
    for gone in ("have a dream", "twinkle", "humpty", "jack and jill", "one small step", "make america great", "read my lips"):
        assert gone not in texts
    assert not any(p.author in {"Neil Armstrong", "Martin Luther King Jr."} for p in POOL)
    # whole bank too: nothing but pool quotes
    for c in RAW_BANK["celebrities"]:
        assert c["phrase"]["author"] in PRESIDENTS and c["phrase"]["kind"] != "nursery-rhyme"


def test_pool_is_modern_readable_and_fits_a_take():
    for p in POOL:
        assert not ARCHAIC.search(p.text.replace("\u2019", "'")), p.id
        assert 8 <= p.word_count <= 55 and 1 <= sentence_count(p.text) <= 4, p.id
        assert any(MIN_SECONDS <= p.seconds_at(r) <= MAX_SECONDS for r in (2.4, 3.0, 3.5, 4.0, 4.5, 5.0)), p.id


def test_includes_the_iconic_lines():
    texts = " ".join(p.text for p in POOL)
    for needle in ("ask not what your country can do for you", "We choose to go to the Moon", "only thing we have to fear is fear itself",
                   "Four score and seven years ago", "tear down this wall", "a date which will live in infamy",
                   "I am not a crook", "long national nightmare is over", "military-industrial complex", "A house divided against itself"):
        assert needle in texts, needle
    top = [p.id for p in POOL if p.rank <= 5]
    assert "jfk-ask-not" in top and "lincoln-gettysburg-open" in top


def test_every_profile_resolves_to_pool_quotes():
    profiles = RAW_BANK["celebrities"]
    assert len(profiles) == RAW_BANK["count"] and 35 <= len(profiles) <= 50
    used = set()
    for c in profiles:
        ph = c["phrase"]
        p = BY_ID[ph["pool_id"]]
        assert ph["text"] == p.text and ph["source"] == p.source and ph["rank"] == p.rank
        assert ph["author"] == p.author and ph["work"] == p.work and ph["year"] == p.year
        assert c["delivery_profile"] and c["style_rubric"]  # voice-style data untouched
        used.add(p.id)
    assert used <= set(BY_ID) and len(used) == len(profiles)  # each celebrity gets its own pool quote
    assert all(BY_ID[c["phrase"]["pool_id"]].rank <= len(profiles) + 3 for c in profiles)  # drawn from the top-ranked lines
    loaded = load_bank_file(COMMITTED_BANK, ROOT)
    assert len(loaded) == len(profiles)
    for c in loaded:
        assert c.phrase in {p.text for p in POOL} and c.phrase_meta["pool_id"] in BY_ID and c.phrase_meta["rank"] in range(1, 101)


def test_every_profile_has_valid_voice_style_and_a_pool_quote():
    profiles = RAW_BANK["celebrities"]
    assert 35 <= len(profiles) <= 50
    assert {"jack-nicholson", "jason-statham", "morgan-freeman"} <= {c["id"] for c in profiles}  # weekly three stay
    for c in profiles:
        dp = c["delivery_profile"]
        for k in ("rate_sps", "pitch_var_st", "pause_ratio", "energy_var_db"):
            lo, hi = dp[k]
            assert 0 <= lo < hi, (c["id"], k, dp[k])
        assert 1.0 <= dp["rate_sps"][0] and dp["rate_sps"][1] <= 8.0, c["id"]
        assert c["style_rubric"]["summary"] and c["style_rubric"]["traits"]
        assert c["aliases"] and c["name"] and c["gender"] in {"male", "female"}
        ph = c["phrase"]
        assert ph["pool_id"] in BY_ID, c["id"]
        assert ph["text"] == BY_ID[ph["pool_id"]].text
        assert ph["author"] != c["name"], c["id"]  # never the president's own quote


def test_profile_quote_fits_its_pace():
    for c in RAW_BANK["celebrities"]:
        rate = sum(c["delivery_profile"]["rate_sps"]) / 2
        secs = BY_ID[c["phrase"]["pool_id"]].seconds_at(rate)
        assert MIN_SECONDS - 0.5 <= secs <= MAX_SECONDS, (c["id"], secs)


def test_assignment_favors_recognized_lines_and_is_reproducible():
    from collections import Counter
    from scripts.assign_pool_phrases import assign
    mapping = assign(RAW_BANK["celebrities"], POOL)
    assert all(RAW_BANK_BY[cid]["phrase"]["pool_id"] == pid for cid, pid in mapping.items())
    use = Counter(mapping.values())
    top = sum(use[p.id] for p in POOL if p.rank <= 10)
    bottom = sum(use[p.id] for p in POOL if p.rank > 90)
    assert top > bottom * 2 and bottom == 0  # small roster: top-ranked lines only, none from the least recognized ten


def test_weekly_challenge_uses_three_pool_quotes():
    ch = load_challenge(ROOT / "challenges" / "2026-W49.json")
    assert [c.name for c in ch.celebrities] == ["Jack Nicholson", "Jason Statham", "Morgan Freeman"]
    for c in ch.celebrities:
        assert c.phrase in {p.text for p in POOL}
        assert c.phrase_meta["pool_id"] in BY_ID and c.phrase_meta["author"] in PRESIDENTS and "public domain" in c.phrase_source.lower()
        card = public_card(c)
        assert card["author"] and card["work"] and card["year"] and card["basis"] and card["rank"] in range(1, 101)
        assert RAW_BANK_BY[c.id]["phrase"]["pool_id"] == c.phrase_meta["pool_id"]  # same quote in the bank


def test_mr_is_not_a_sentence_end():
    assert sentence_count("Come here to this gate! Mr. Gorbachev, open this gate! Mr. Gorbachev, tear down this wall!") == 3


def test_cards_and_pages_show_attribution_and_rank(tmp_settings):
    from app.main import create_app
    from app.services import Hotline
    tmp_settings.celebrity_bank = COMMITTED_BANK
    with TestClient(create_app(tmp_settings, Hotline(tmp_settings))) as c:
        cards = c.get("/api/pool").json()["celebrities"]
        assert len(cards) == RAW_BANK["count"] and 35 <= len(cards) <= 50
        for card in cards:
            assert card["author"] and card["work"] and card["year"] and card["basis"] and 1 <= card["rank"] <= 100
            assert card["phrase_source"].startswith(card["author"])
        home = c.get("/").text
        assert "John F. Kennedy, Inaugural Address, 1961" in home and "#1 of 100 most recognized" in home
        week = c.get("/challenge")
        assert week.status_code == 200 and "Abraham Lincoln, Gettysburg Address, 1863" in week.text
        assert "of 100 most recognized" in week.text
        assert 'id="ov-attrib"' in home
    js = (ROOT / "app" / "static" / "app.js").read_text()
    assert "showAttrib(celeb)" in js and "showAttrib(rec.celeb)" in js and "most recognized" in js
