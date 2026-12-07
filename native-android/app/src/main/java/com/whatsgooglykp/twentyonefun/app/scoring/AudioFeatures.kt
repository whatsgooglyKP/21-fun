package com.whatsgooglykp.twentyonefun.app.scoring

import kotlin.math.abs
import kotlin.math.ceil
import kotlin.math.log10
import kotlin.math.ln
import kotlin.math.sqrt

/**
 * On-device port of app/audio_features.py (profile mode). Input: mono float samples at 16 kHz.
 * Same frame sizes, thresholds and syllable/pause logic as the web scorer so scores line up.
 */
data class AudioFeatures(
    val durationS: Double,
    val speechS: Double,
    val speechSpanS: Double,
    val activeRatio: Double,
    val medianDb: Double,
    val energyVarDb: Double,
    val pitchMedianHz: Double,
    val pitchVarSt: Double,
    val pitchedRatio: Double,
    val syllables: Int,
    val rateSps: Double,
    val pauseCount: Int,
    val pauseRatio: Double,
    val clippedRatio: Double,
)

object FeatureExtractor {
    const val SR = 16000
    const val FRAME = 400 // 25 ms
    const val HOP = 160 // 10 ms
    private const val PITCH_FRAME = 640 // 40 ms

    fun extract(input: FloatArray, maxSeconds: Double? = null): AudioFeatures {
        val x = if (maxSeconds != null) input.copyOf(minOf(input.size, (maxSeconds * SR).toInt())) else input
        val duration = x.size.toDouble() / SR
        val clipped = if (x.isNotEmpty()) x.count { abs(it) > 0.99f }.toDouble() / x.size else 0.0
        val nFrames = frameCount(x.size, FRAME)
        val db = DoubleArray(nFrames) { i ->
            val start = i * HOP
            var sum = 0.0
            for (k in 0 until FRAME) { val v = sample(x, start + k); sum += v * v }
            val rms = sqrt(sum / FRAME + 1e-12)
            20 * log10(rms + 1e-9)
        }
        val peak = if (db.isNotEmpty()) percentile(db, 98.0) else -120.0
        val floor = if (db.isNotEmpty()) percentile(db, 10.0) else -120.0
        val thr = maxOf(floor + 12.0, peak - 35.0, -60.0)
        var active = BooleanArray(nFrames) { db[it] > thr }
        active = closeGaps(active, 12)
        active = dropShort(active, 6)
        val actIdx = active.indices.filter { active[it] }
        val speechS = actIdx.size.toDouble() * HOP / SR
        if (actIdx.isEmpty()) {
            return AudioFeatures(duration, 0.0, 0.0, 0.0, if (db.isNotEmpty()) median(db) else -120.0, 0.0, 0.0, 0.0,
                0.0, 0, 0.0, 0, 0.0, clipped)
        }
        val first = actIdx.first()
        val last = actIdx.last()
        val spanFrames = last - first + 1
        val spanS = spanFrames.toDouble() * HOP / SR

        // Pitch on 40 ms windows at active frames.
        val nPitchFrames = frameCount(x.size, PITCH_FRAME)
        val f0 = DoubleArray(nFrames)
        val buf = DoubleArray(PITCH_FRAME)
        for (i in actIdx) {
            if (i < nPitchFrames) {
                for (k in 0 until PITCH_FRAME) buf[k] = sample(x, i * HOP + k).toDouble()
                f0[i] = pitch(buf)
            }
        }
        val pitchedVals = f0.filter { it > 0 }
        val pitchVar: Double
        val pitchMed: Double
        if (pitchedVals.size >= 5) {
            val med = median(pitchedVals.toDoubleArray())
            val st = pitchedVals.map { 12 * log2(it / med) }.filter { abs(it) < 12 }
            pitchVar = if (st.isNotEmpty()) std(st.toDoubleArray()) else 0.0
            pitchMed = med
        } else { pitchVar = 0.0; pitchMed = 0.0 }

        // Syllable nuclei: peaks in smoothed energy within active regions.
        val env = convolveSame5(db)
        val sig = DoubleArray(nFrames) { if (active[it]) env[it] else thr - 20 }
        val syl = Peaks.find(sig, prominence = 2.5, distance = 10).size
        val rate = if (spanS > 0) syl / spanS else 0.0

        // Pauses: inactive runs >= 200 ms inside the speech span.
        var pauseFrames = 0
        var pauseCount = 0
        var runStart = -1
        for (i in first..last) {
            if (!active[i] && runStart < 0) runStart = i
            else if (active[i] && runStart >= 0) {
                if (i - runStart >= 20) { pauseFrames += i - runStart; pauseCount++ }
                runStart = -1
            }
        }
        val pauseTime = pauseFrames.toDouble() * HOP / SR
        val vdb = actIdx.map { db[it] }.toDoubleArray()
        return AudioFeatures(
            durationS = duration, speechS = speechS, speechSpanS = spanS,
            activeRatio = if (duration > 0) speechS / duration else 0.0,
            medianDb = median(vdb), energyVarDb = std(vdb), pitchMedianHz = pitchMed, pitchVarSt = pitchVar,
            pitchedRatio = pitchedVals.size.toDouble() / maxOf(1, actIdx.size), syllables = syl, rateSps = rate,
            pauseCount = pauseCount, pauseRatio = if (spanS > 0) pauseTime / spanS else 0.0, clippedRatio = clipped,
        )
    }

    fun pcm16ToFloat(pcm: ShortArray): FloatArray = FloatArray(pcm.size) { pcm[it] / 32768f }

    private fun sample(x: FloatArray, i: Int): Float = if (i < x.size) x[i] else 0f
    private fun frameCount(len: Int, size: Int): Int = if (len < size) 1 else 1 + (len - size) / HOP
    private fun log2(v: Double) = ln(v) / ln(2.0)

    /** Autocorrelation pitch (same as the web: 70-400 Hz, 0.45 clarity gate, parabolic refinement). */
    fun pitch(frame: DoubleArray, fmin: Double = 70.0, fmax: Double = 400.0): Double {
        val n = frame.size
        val mean = frame.average()
        val f = DoubleArray(n) { frame[it] - mean }
        if (f.all { it == 0.0 }) return 0.0
        val lo = (SR / fmax).toInt()
        val hi = minOf((SR / fmin).toInt(), n - 1)
        if (hi <= lo) return 0.0
        var ac0 = 0.0
        for (i in 0 until n) ac0 += f[i] * f[i]
        if (ac0 <= 0) return 0.0
        val seg = DoubleArray(hi - lo)
        for (lag in lo until hi) {
            var s = 0.0
            for (i in 0 until n - lag) s += f[i] * f[i + lag]
            seg[lag - lo] = s / ac0
        }
        var k = 0
        for (i in seg.indices) if (seg[i] > seg[k]) k = i
        if (seg[k] < 0.45) return 0.0
        var lag = (lo + k).toDouble()
        if (k >= 1 && k < seg.size - 1) {
            val a = seg[k - 1]; val b = seg[k]; val c = seg[k + 1]
            val denom = a - 2 * b + c
            if (denom != 0.0) lag += 0.5 * (a - c) / denom
        }
        return SR / lag
    }

    fun percentile(v: DoubleArray, p: Double): Double {
        val s = v.sortedArray()
        val pos = p / 100.0 * (s.size - 1)
        val lo = pos.toInt()
        val hi = minOf(lo + 1, s.size - 1)
        return s[lo] + (s[hi] - s[lo]) * (pos - lo)
    }

    fun median(v: DoubleArray): Double = percentile(v, 50.0)

    fun std(v: DoubleArray): Double {
        if (v.isEmpty()) return 0.0
        val m = v.average()
        return sqrt(v.sumOf { (it - m) * (it - m) } / v.size)
    }

    private fun convolveSame5(v: DoubleArray): DoubleArray = DoubleArray(v.size) { i ->
        var s = 0.0
        for (j in -2..2) { val k = i + j; if (k in v.indices) s += v[k] }
        s / 5
    }

    fun closeGaps(a: BooleanArray, n: Int): BooleanArray {
        val out = a.copyOf()
        var i = 0
        while (i < out.size) {
            if (!out[i]) {
                var j = i
                while (j < out.size && !out[j]) j++
                if (i > 0 && j < out.size && j - i < n) for (k in i until j) out[k] = true
                i = j
            } else i++
        }
        return out
    }

    fun dropShort(a: BooleanArray, n: Int): BooleanArray {
        val out = a.copyOf()
        var i = 0
        while (i < out.size) {
            if (out[i]) {
                var j = i
                while (j < out.size && out[j]) j++
                if (j - i < n) for (k in i until j) out[k] = false
                i = j
            } else i++
        }
        return out
    }

    const val PAD_AFTER_SPEECH_S = 0.15

    /** Cut after the last active frame plus a short pad, so a 2.5s auto-stop tail is not scored. */
    fun trimTrailingSilence(input: FloatArray, padS: Double = PAD_AFTER_SPEECH_S): FloatArray {
        val nFrames = frameCount(input.size, FRAME)
        if (nFrames <= 0) return input
        val db = DoubleArray(nFrames) { i ->
            val start = i * HOP
            var sum = 0.0
            for (k in 0 until FRAME) { val v = sample(input, start + k); sum += v * v }
            val rms = kotlin.math.sqrt(sum / FRAME + 1e-12)
            20 * kotlin.math.log10(rms + 1e-9)
        }
        val peak = if (db.isNotEmpty()) percentile(db, 98.0) else -120.0
        val floor = if (db.isNotEmpty()) percentile(db, 10.0) else -120.0
        val thr = maxOf(floor + 12.0, peak - 35.0, -60.0)
        var active = BooleanArray(nFrames) { db[it] > thr }
        active = dropShort(closeGaps(active, 12), 6)
        var last = -1
        for (i in active.indices.reversed()) if (active[i]) { last = i; break }
        if (last < 0) return input
        val cut = minOf(input.size, last * HOP + FRAME + (padS * SR).toInt())
        return input.copyOf(maxOf(cut, FRAME))
    }

    fun trimTrailingSilence(pcm: ShortArray, padS: Double = PAD_AFTER_SPEECH_S): ShortArray {
        val f = trimTrailingSilence(pcm16ToFloat(pcm), padS)
        return ShortArray(f.size) { i -> (f[i].coerceIn(-1f, 1f) * 32767f).toInt().toShort() }
    }
}

/** Minimal port of scipy.signal.find_peaks(x, prominence=p, distance=d). */
object Peaks {
    fun find(x: DoubleArray, prominence: Double, distance: Int): List<Int> {
        var peaks = localMaxima(x)
        peaks = byDistance(peaks, x, distance)
        return peaks.filter { prominenceOf(x, it) >= prominence }
    }

    fun localMaxima(x: DoubleArray): List<Int> {
        val out = mutableListOf<Int>()
        var i = 1
        val iMax = x.size - 1
        while (i < iMax) {
            if (x[i - 1] < x[i]) {
                var ahead = i + 1
                while (ahead < iMax && x[ahead] == x[i]) ahead++
                if (x[ahead] < x[i]) {
                    out += (i + ahead - 1) / 2
                    i = ahead
                }
            }
            i++
        }
        return out
    }

    private fun byDistance(peaks: List<Int>, x: DoubleArray, distance: Int): List<Int> {
        if (peaks.size < 2) return peaks
        val d = ceil(distance.toDouble()).toInt()
        val keep = BooleanArray(peaks.size) { true }
        val order = peaks.indices.sortedBy { x[peaks[it]] } // ascending priority
        for (idx in order.indices.reversed()) {
            val j = order[idx]
            if (!keep[j]) continue
            var k = j - 1
            while (k >= 0 && peaks[j] - peaks[k] < d) { keep[k] = false; k-- }
            k = j + 1
            while (k < peaks.size && peaks[k] - peaks[j] < d) { keep[k] = false; k++ }
        }
        return peaks.filterIndexed { i, _ -> keep[i] }
    }

    fun prominenceOf(x: DoubleArray, peak: Int): Double {
        var leftMin = x[peak]
        var i = peak
        while (i >= 0 && x[i] <= x[peak]) { if (x[i] < leftMin) leftMin = x[i]; i-- }
        var rightMin = x[peak]
        i = peak
        while (i < x.size && x[i] <= x[peak]) { if (x[i] < rightMin) rightMin = x[i]; i++ }
        return x[peak] - maxOf(leftMin, rightMin)
    }
}
