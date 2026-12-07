import json
import shutil
import subprocess

import numpy as np
import pytest
import soundfile as sf

from app.audio_features import dtw_distance, extract
from app.llm import MockProvider
from app.scoring import load_scoring_config, range_score, score_take
from tests.conftest import ROOT, speechlike

CFG = load_scoring_config(ROOT / "config" / "scoring.json")


def test_silence(tmp_path):
    p = tmp_path / "s.wav"
    sf.write(p, np.zeros(8000 * 5, dtype=np.float32), 8000)
    f = extract(p)
    assert f.speech_s == 0 and f.syllables == 0


def test_features_on_synthetic(tmp_path):
    f = extract(speechlike(tmp_path / "a.wav", seconds=10, f0=120, syll_rate=4.0, pauses=(3.0, 6.5)))
    assert 100 < f.pitch_median_hz < 140
    assert f.pitch_var_st > 0.3
    assert f.pause_count >= 2
    assert 2.0 < f.rate_sps < 6.0
    assert 8.5 < f.speech_span_s <= 10.0


def test_take_capped_at_21s(tmp_path):
    f = extract(speechlike(tmp_path / "long.wav", seconds=30), max_seconds=21.5)
    assert f.duration_s <= 21.5


def test_dtw():
    a = np.sin(np.linspace(0, 6, 120))
    assert dtw_distance(a, a) == pytest.approx(0.0)
    stretched = np.sin(np.linspace(0, 6, 150))
    assert dtw_distance(a, stretched) < dtw_distance(a, np.cos(np.linspace(0, 17, 120)))


def test_range_score():
    assert range_score(3, 2, 4) == 1.0
    assert range_score(5, 2, 4) < 1.0 and range_score(8, 2, 4) < range_score(5, 2, 4)


def test_default_weights_match_spec():
    assert CFG["weights"]["with_reference"] == {"reference_similarity": 40, "script_accuracy": 20, "style": 25, "commitment": 15}
    assert CFG["weights"]["without_reference"] == {"delivery_profile": 40, "script_accuracy": 20, "style": 25, "commitment": 15}


def test_profile_mode_and_points_sum(tmp_path, week1):
    c = week1.celebrities[2]
    r = score_take(str(speechlike(tmp_path / "t.wav")), c, c.phrase, MockProvider(), CFG)
    assert r.mode == "profile"
    assert set(r.components) == {"delivery_profile", "script_accuracy", "style", "commitment"}
    assert sum(v["weight"] for v in r.components.values()) == pytest.approx(100)
    assert r.total == pytest.approx(sum(v["points"] for v in r.components.values()), abs=0.2)
    assert 0 <= r.total <= 100


def test_reference_mode(tmp_path, week1):
    c = week1.celebrities[0]
    take = speechlike(tmp_path / "t.wav", seed=1)
    ref = extract(speechlike(tmp_path / "r.wav", seed=2, f0=110))
    r = score_take(str(take), c, c.phrase, MockProvider(), CFG, ref_features=ref)
    assert r.mode == "reference" and "reference_similarity" in r.components


def test_weights_configurable(tmp_path, week1):
    c = week1.celebrities[0]
    cfg = load_scoring_config(ROOT / "config" / "scoring.json",
                              {"weights": {"without_reference": {"delivery_profile": 0, "script_accuracy": 100, "style": 0, "commitment": 0}}})
    r = score_take(str(speechlike(tmp_path / "t.wav")), c, c.phrase, MockProvider(), cfg)
    assert r.total == pytest.approx(100.0)
    r = score_take(str(speechlike(tmp_path / "t.wav")), c, "nothing like it", MockProvider(), cfg)
    assert r.total < 20


def test_no_transcript_redistributes(tmp_path, week1):
    r = score_take(str(speechlike(tmp_path / "t.wav")), week1.celebrities[0], None, MockProvider(), CFG)
    assert "script_accuracy" not in r.components
    assert sum(v["weight"] for v in r.components.values()) == pytest.approx(100)
    assert any("No transcript" in n for n in r.notes)


def test_offscript_gate(tmp_path, week1):
    c = week1.celebrities[1]
    p = str(speechlike(tmp_path / "t.wav"))
    on = score_take(p, c, c.phrase, MockProvider(), CFG)
    off = score_take(p, c, "hello is this the pizza place", MockProvider(), CFG)
    assert off.total < on.total - 20
    assert any("Off-script" in n for n in off.notes)


def test_silent_take_scores_low(tmp_path, week1):
    p = tmp_path / "s.wav"
    sf.write(p, np.zeros(8000 * 21, dtype=np.float32), 8000)
    r = score_take(str(p), week1.celebrities[0], "", MockProvider(), CFG)
    assert r.total < 25


# --- end-to-end on locally generated Piper TTS (skipped if Piper samples cannot be generated)
@pytest.fixture(scope="module")
def piper_samples():
    need = [ROOT / "samples" / "take-jack-nicholson.wav", ROOT / "references" / "stand-in-jack-nicholson.wav",
            ROOT / "samples" / "take-jason-statham.wav", ROOT / "samples" / "take-morgan-freeman.wav",
            ROOT / "samples" / "take-offscript.wav", ROOT / "references" / "stand-in-jason-statham.wav",
            ROOT / "references" / "stand-in-morgan-freeman.wav"]
    if not all(p.exists() for p in need):
        piper = ROOT / "venv" / "bin" / "piper"
        if not piper.exists() or not shutil.which("ffmpeg"):
            pytest.skip("Piper/ffmpeg not available")
        subprocess.run([str(ROOT / "venv" / "bin" / "python"), str(ROOT / "scripts" / "make_samples.py")], check=True)
    return need


def test_reference_similarity_prefers_same_phrase(piper_samples, week1):
    """Audio-only similarity (before the script gate): the matching phrase beats every other phrase.
    Margin is modest on synthetic voices, which is why script accuracy is a separate component."""
    from app.scoring import reference_similarity
    ids = [c.id for c in week1.celebrities]
    takes = {i: extract(ROOT / "samples" / f"take-{i}.wav") for i in ids}
    takes["off"] = extract(ROOT / "samples" / "take-offscript.wav")
    for r in ids:
        ref = extract(ROOT / "references" / f"stand-in-{r}.wav")
        sims = {t: reference_similarity(f, ref, CFG["reference_similarity_parts"])["overall"] for t, f in takes.items()}
        assert all(sims[r] > v + 0.05 for t, v in sims.items() if t != r), (r, sims)


def test_early_stop_is_scored_on_actual_duration_not_padded(tmp_path, week1):
    """A 6s take must not be treated as 15s of trailing silence."""
    from app.scoring import commitment_score

    wav = speechlike(tmp_path / "short-take.wav", seconds=6, f0=120, syll_rate=4.0, pauses=(2.0,))
    f = extract(wav)
    assert 5.5 < f.duration_s < 6.5
    assert f.pause_ratio < 0.45
    # Commitment target is capped by the file length, so filling the captured
    # window scores like a full take of that length — not like a 21s silence pad.
    capped = commitment_score(f, min(15.0, 21.0, f.duration_s))
    uncapped = commitment_score(f, 15.0)
    assert capped > uncapped
    assert capped > 0.6

    celeb = week1.get("morgan-freeman")
    r = score_take(str(wav), celeb, celeb.phrase, MockProvider(), CFG)
    assert r.features["duration_s"] == pytest.approx(f.duration_s, abs=0.05)
    assert 0 < r.total <= 100


def test_trim_trailing_silence_keeps_speech_and_drops_the_tail(tmp_path):
    from app.audio_features import load_audio, trim_trailing_silence, trim_wav_trailing_silence

    # 4s of speech-like audio followed by 3s of digital silence.
    speak = speechlike(tmp_path / "body.wav", seconds=4, f0=120, syll_rate=4.0, pauses=(1.5,))
    x = load_audio(speak)
    silence = np.zeros(16000 * 3, dtype=np.float32)
    padded = tmp_path / "padded.wav"
    sf.write(padded, np.concatenate([x, silence]), 16000, subtype="PCM_16")
    raw = load_audio(padded)
    assert raw.shape[0] >= 16000 * 6.5
    trimmed = trim_trailing_silence(raw)
    # Leaves a short pad (~0.15s) after the last speech, not the 3s tail.
    assert trimmed.shape[0] < raw.shape[0] - 16000 * 2
    assert trimmed.shape[0] > 16000 * 3
    trim_wav_trailing_silence(padded)
    on_disk = load_audio(padded)
    assert on_disk.shape[0] == trimmed.shape[0]


# --- completeness: the whole line has to be read -------------------------------------------------------
def test_estimate_syllables():
    from app.scoring import estimate_syllables
    assert estimate_syllables("") == 0
    assert estimate_syllables("Twinkle, twinkle, little star") == 7   # twin-kle twin-kle lit-tle star
    assert estimate_syllables("fear itself") == 3
    assert estimate_syllables("ask not what your country can do for you") == 10
    assert estimate_syllables("one small step—for man") == 5          # em dash splits words


def test_completeness_factor_curve():
    from app.scoring import DEFAULT_COMPLETENESS as cc, completeness_factor as cf
    assert cf(1.0, cc) == 1.0 and cf(0.9, cc) == 1.0
    assert cf(0.55, cc) == 0.0 and cf(0.2, cc) == 0.0
    assert cf(0.6, cc) < 0.05                      # near zero around 60% coverage
    assert 0.2 < cf(0.75, cc) < 0.5                # steep in the middle
    xs = [cf(v / 100, cc) for v in range(40, 101)]
    assert xs == sorted(xs)


def test_config_has_completeness_and_difficulty():
    assert CFG["difficulty"]["exponent"] > 1.0
    assert CFG["completeness"]["zero_at"] < CFG["completeness"]["full_at"]


def test_short_take_gets_heavy_penalty_on_every_weekly_line(tmp_path, week1):
    full = speechlike(tmp_path / "full.wav", seconds=14, f0=120, syll_rate=4.0, pauses=(5.0,))
    short = speechlike(tmp_path / "short.wav", seconds=3.5, f0=120, syll_rate=4.0, pauses=())
    for c in week1.celebrities:                       # all three featured challenge lines
        a = score_take(str(full), c, None, MockProvider(), CFG)
        b = score_take(str(short), c, None, MockProvider(), CFG)
        assert a.completeness["factor"] == 1.0 and a.completeness["message"] is None, c.id
        assert b.completeness["factor"] < 0.25, (c.id, b.completeness)
        assert "didn't finish the line" in b.completeness["message"]
        assert any("finish the line" in n for n in b.notes)
        assert b.total < a.total * 0.4
        # points are shown before the cut; the total is points x factor
        assert b.total == pytest.approx(b.raw_total * b.completeness["factor"], abs=0.11)


def test_completeness_uses_reference_span_in_reference_mode(tmp_path, week1):
    c = week1.celebrities[0]
    ref = extract(speechlike(tmp_path / "r.wav", seconds=14, f0=110, syll_rate=4.0, seed=2))
    short = speechlike(tmp_path / "t.wav", seconds=5.0, f0=120, syll_rate=4.0, pauses=(), seed=1)
    r = score_take(str(short), c, None, MockProvider(), CFG, ref_features=ref)
    assert r.mode == "reference" and r.completeness["factor"] < 0.5


def test_difficulty_curve_lowers_scores(tmp_path, week1):
    c = week1.celebrities[2]
    wav = str(speechlike(tmp_path / "t.wav", seconds=14, f0=120, syll_rate=4.0, pauses=(5.0,)))
    easy = load_scoring_config(ROOT / "config" / "scoring.json", {"difficulty": {"exponent": 1.0}})
    assert score_take(wav, c, None, MockProvider(), CFG).total < score_take(wav, c, None, MockProvider(), easy).total


def test_tougher_range_score_edges_not_perfect():
    assert range_score(3, 2, 4) == 1.0                 # middle of the range
    assert range_score(2, 2, 4) == pytest.approx(0.75)  # edge of the range
    assert range_score(1.5, 2, 4) < 0.75 * 0.6


def test_transcript_recall_lowers_completeness(tmp_path, week1):
    c = week1.celebrities[0]
    wav = str(speechlike(tmp_path / "t.wav", seconds=14, f0=120, syll_rate=4.0, pauses=(5.0,)))
    words = c.phrase.split()
    full = score_take(wav, c, c.phrase, MockProvider(), CFG)
    half = score_take(wav, c, " ".join(words[: len(words) // 2]), MockProvider(), CFG)
    assert full.completeness["factor"] == 1.0
    assert half.completeness["factor"] < 0.3 and half.completeness["words_source"] == "server"
    assert half.total < full.total * 0.4


def test_browser_transcript_can_only_lower_the_score(tmp_path, week1):
    c = week1.celebrities[0]
    wav = str(speechlike(tmp_path / "t.wav", seconds=14, f0=120, syll_rate=4.0, pauses=(5.0,)))
    base = score_take(wav, c, None, MockProvider(), CFG)
    full = score_take(wav, c, None, MockProvider(), CFG, browser_transcript=c.phrase)
    half = score_take(wav, c, None, MockProvider(), CFG, browser_transcript=" ".join(c.phrase.split()[:8]))
    assert full.total == base.total                      # a perfect "heard" text adds nothing
    assert half.total < base.total * 0.5
    assert half.completeness["words_source"] == "browser"
    assert "script_accuracy" not in half.components      # client text never earns script points
    one = score_take(wav, c, None, MockProvider(), CFG, browser_transcript="hmm")
    assert one.total == base.total                       # <2 words: recognizer probably failed, ignored
