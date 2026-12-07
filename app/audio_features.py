"""Free, local audio analysis with numpy/scipy only (no paid APIs).

Extracts pace, energy, pitch and pause features plus normalized contours for
DTW comparison against a hidden reference clip.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from math import gcd
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import find_peaks, resample_poly

SR = 16000
FRAME = 400   # 25 ms
HOP = 160     # 10 ms
CONTOUR_HZ = 20


@dataclass
class AudioFeatures:
    duration_s: float
    speech_s: float              # voiced/active time
    speech_span_s: float         # first to last active frame
    active_ratio: float
    median_db: float
    energy_var_db: float
    pitch_median_hz: float
    pitch_var_st: float          # std of pitch in semitones around the median
    pitched_ratio: float
    syllables: int
    rate_sps: float              # syllable nuclei per second of speech span
    pause_count: int
    pause_ratio: float           # pause time / speech span
    pause_positions: list[float] = field(default_factory=list)  # 0..1 within span
    pitch_contour: list[float] = field(default_factory=list)    # z-normalized semitones @20 Hz
    energy_contour: list[float] = field(default_factory=list)   # z-normalized dB @20 Hz
    clipped_ratio: float = 0.0

    def summary(self) -> dict:
        d = asdict(self)
        for k in ("pitch_contour", "energy_contour", "pause_positions"):
            d.pop(k)
        return {k: (round(v, 3) if isinstance(v, float) else v) for k, v in d.items()}


def load_audio(path: str | Path) -> np.ndarray:
    data, sr = sf.read(str(path), dtype="float32", always_2d=True)
    x = data.mean(axis=1)
    if sr != SR:
        g = gcd(int(sr), SR)
        x = resample_poly(x, SR // g, int(sr) // g).astype(np.float32)
    return x


def _frames(x: np.ndarray, size: int) -> np.ndarray:
    if len(x) < size:
        x = np.pad(x, (0, size - len(x)))
    n = 1 + (len(x) - size) // HOP
    idx = np.arange(size)[None, :] + HOP * np.arange(n)[:, None]
    return x[idx]


def _pitch(frame: np.ndarray, fmin: float = 70.0, fmax: float = 400.0) -> float:
    f = frame - frame.mean()
    if not np.any(f):
        return 0.0
    ac = np.fft.irfft(np.abs(np.fft.rfft(f, 2 * len(f))) ** 2)[: len(f)]
    if ac[0] <= 0:
        return 0.0
    ac = ac / ac[0]
    lo, hi = int(SR / fmax), min(int(SR / fmin), len(ac) - 1)
    seg = ac[lo:hi]
    if len(seg) == 0:
        return 0.0
    k = int(np.argmax(seg))
    if seg[k] < 0.45:
        return 0.0
    lag = lo + k
    if 1 <= k < len(seg) - 1:  # parabolic interpolation
        a, b, c = seg[k - 1], seg[k], seg[k + 1]
        denom = a - 2 * b + c
        if denom:
            lag = lag + 0.5 * (a - c) / denom
    return SR / lag


def _resample_contour(v: np.ndarray, step: int) -> np.ndarray:
    if len(v) == 0:
        return v
    n = max(1, len(v) // step)
    return np.array([v[i * step:(i + 1) * step].mean() for i in range(n)])


def _znorm(v: np.ndarray) -> np.ndarray:
    if len(v) == 0:
        return v
    s = v.std()
    return (v - v.mean()) / s if s > 1e-6 else v - v.mean()


def extract(path_or_audio, max_seconds: float | None = None) -> AudioFeatures:
    x = load_audio(path_or_audio) if not isinstance(path_or_audio, np.ndarray) else path_or_audio.astype(np.float32)
    if max_seconds:
        x = x[: int(max_seconds * SR)]
    duration = len(x) / SR
    clipped = float(np.mean(np.abs(x) > 0.99)) if len(x) else 0.0
    fr = _frames(x, FRAME)
    rms = np.sqrt(np.mean(fr ** 2, axis=1) + 1e-12)
    db = 20 * np.log10(rms + 1e-9)
    peak = float(np.percentile(db, 98)) if len(db) else -120.0
    floor = float(np.percentile(db, 10)) if len(db) else -120.0
    thr = max(floor + 12.0, peak - 35.0, -60.0)
    active = db > thr
    # smooth activity: fill gaps < 120 ms, drop blips < 60 ms
    active = _close_gaps(active, 12)
    active = _drop_short(active, 6)
    act_idx = np.flatnonzero(active)
    speech_s = float(active.sum() * HOP / SR)
    if len(act_idx) == 0:
        return AudioFeatures(duration, 0.0, 0.0, 0.0, float(np.median(db)) if len(db) else -120.0, 0.0, 0.0, 0.0,
                             0.0, 0, 0.0, 0, 0.0, [], [], [], clipped)
    first, last = int(act_idx[0]), int(act_idx[-1])
    span_frames = last - first + 1
    span_s = span_frames * HOP / SR

    # pitch on 40 ms windows centered at active frames
    pw = _frames(x, 640)
    f0 = np.zeros(len(db))
    for i in act_idx:
        if i < len(pw):
            f0[i] = _pitch(pw[i])
    pitched = f0 > 0
    if pitched.sum() >= 5:
        st = 12 * np.log2(f0[pitched] / np.median(f0[pitched]))
        st = st[np.abs(st) < 12]  # drop octave errors
        pitch_var = float(st.std()) if len(st) else 0.0
        pitch_med = float(np.median(f0[pitched]))
    else:
        pitch_var, pitch_med = 0.0, 0.0

    # syllable nuclei: peaks in smoothed energy within active regions
    env = np.convolve(db, np.ones(5) / 5, mode="same")
    peaks, _ = find_peaks(np.where(active, env, thr - 20), prominence=2.5, distance=10)
    syl = int(len(peaks))
    rate = syl / span_s if span_s > 0 else 0.0

    # pauses: inactive runs >= 200 ms inside the speech span
    pauses = []
    run_start = None
    for i in range(first, last + 1):
        if not active[i] and run_start is None:
            run_start = i
        elif active[i] and run_start is not None:
            if (i - run_start) >= 20:
                pauses.append((run_start, i))
            run_start = None
    pause_time = sum(b - a for a, b in pauses) * HOP / SR
    pause_pos = [((a + b) / 2 - first) / span_frames for a, b in pauses]

    # contours within span at 20 Hz
    step = int(SR / HOP / CONTOUR_HZ)
    span_db = db[first:last + 1]
    span_f0 = f0[first:last + 1].copy()
    if (span_f0 > 0).sum() >= 2:
        idx = np.arange(len(span_f0))
        good = span_f0 > 0
        span_st = np.interp(idx, idx[good], 12 * np.log2(span_f0[good] / np.median(span_f0[good])))
    else:
        span_st = np.zeros(len(span_f0))
    pitch_c = _znorm(_resample_contour(span_st, step))
    energy_c = _znorm(_resample_contour(span_db, step))

    vdb = db[active]
    return AudioFeatures(
        duration_s=duration, speech_s=speech_s, speech_span_s=span_s, active_ratio=speech_s / duration if duration else 0,
        median_db=float(np.median(vdb)), energy_var_db=float(vdb.std()), pitch_median_hz=pitch_med,
        pitch_var_st=pitch_var, pitched_ratio=float(pitched.sum() / max(1, active.sum())), syllables=syl,
        rate_sps=rate, pause_count=len(pauses), pause_ratio=pause_time / span_s if span_s else 0.0,
        pause_positions=[float(p) for p in pause_pos], pitch_contour=[float(v) for v in pitch_c],
        energy_contour=[float(v) for v in energy_c], clipped_ratio=clipped)


def _close_gaps(a: np.ndarray, n: int) -> np.ndarray:
    a = a.copy()
    i = 0
    L = len(a)
    while i < L:
        if not a[i]:
            j = i
            while j < L and not a[j]:
                j += 1
            if i > 0 and j < L and (j - i) < n:
                a[i:j] = True
            i = j
        else:
            i += 1
    return a


def _drop_short(a: np.ndarray, n: int) -> np.ndarray:
    a = a.copy()
    i = 0
    L = len(a)
    while i < L:
        if a[i]:
            j = i
            while j < L and a[j]:
                j += 1
            if (j - i) < n:
                a[i:j] = False
            i = j
        else:
            i += 1
    return a


def _smooth(v: np.ndarray, k: int = 5) -> np.ndarray:
    return np.convolve(v, np.ones(k) / k, mode="same") if len(v) >= k else v


def dtw_distance(a: list[float] | np.ndarray, b: list[float] | np.ndarray, band: float = 0.2,
                 step_penalty: float = 1.0) -> float:
    """DTW over smoothed, z-normalized contours with a Sakoe-Chiba band and a penalty for
    non-diagonal steps (limits over-warping). Returns cost / (n + m). 0 = identical."""
    a, b = _smooth(np.asarray(a, float)), _smooth(np.asarray(b, float))
    n, m = len(a), len(b)
    if n == 0 or m == 0:
        return float("inf")
    w = max(int(band * max(n, m)), abs(n - m) + 1)
    D = np.full((n + 1, m + 1), np.inf)
    D[0, 0] = 0.0
    for i in range(1, n + 1):
        lo, hi = max(1, i - w), min(m, i + w)
        for j in range(lo, hi + 1):
            D[i, j] = abs(a[i - 1] - b[j - 1]) + min(D[i - 1, j - 1], D[i - 1, j] + step_penalty, D[i, j - 1] + step_penalty)
    return float(D[n, m] / (n + m))


PAD_AFTER_SPEECH_S = 0.15


def trim_trailing_silence(x, pad_s: float = PAD_AFTER_SPEECH_S):
    """Cut the file after the last active frame plus a short pad.

    Uses the same energy gate as extract(), so an auto-stop that waited 2.5s
    of quiet is not scored as a long trailing pause. Unchanged if no speech.
    """
    import numpy as np
    x = np.asarray(x, dtype=np.float32)
    if len(x) < FRAME:
        return x
    fr = _frames(x, FRAME)
    rms = np.sqrt(np.mean(fr ** 2, axis=1) + 1e-12)
    db = 20 * np.log10(rms + 1e-9)
    peak = float(np.percentile(db, 98)) if len(db) else -120.0
    floor = float(np.percentile(db, 10)) if len(db) else -120.0
    thr = max(floor + 12.0, peak - 35.0, -60.0)
    active = _drop_short(_close_gaps(db > thr, 12), 6)
    act = np.flatnonzero(active)
    if len(act) == 0:
        return x
    last = int(act[-1])
    cut = min(len(x), last * HOP + FRAME + int(pad_s * SR))
    return x[: max(cut, FRAME)]


def trim_wav_trailing_silence(path: Path, pad_s: float = PAD_AFTER_SPEECH_S) -> Path:
    """Rewrite a WAV in place with trailing silence removed. Used after an early stop."""
    import soundfile as sf
    x = load_audio(path)
    y = trim_trailing_silence(x, pad_s)
    if len(y) < len(x):
        sf.write(str(path), y, SR, subtype="PCM_16")
    return path
