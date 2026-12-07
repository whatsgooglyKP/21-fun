package com.whatsgooglykp.twentyonefun.app.audio

import kotlin.math.pow
import kotlin.math.sqrt

/**
 * After the user has been speaking for [minSpeechS], [silenceAfterS] of continuous quiet
 * ends the take (same as tapping Stop). Quiet before the first speech is ignored so people
 * can take a breath after the countdown. Threshold is set from ambient RMS collected
 * during the 3-2-1 countdown.
 *
 * Constants are easy to change in the companion object.
 */
class SilenceDetector(
    val threshold: Double,
    val silenceAfterS: Double = SILENCE_AFTER_S,
    val minSpeechS: Double = MIN_SPEECH_S,
) {
    var speechS: Double = 0.0
        private set
    var silentS: Double = 0.0
        private set
    var started: Boolean = false
        private set

    enum class State { WAIT, SPEECH, HOLD, STOP }

    fun observe(level: Double, dt: Double): State {
        val step = if (dt > 0 && dt.isFinite()) dt else 0.0
        if (level >= threshold) {
            speechS += step
            silentS = 0.0
            if (speechS >= minSpeechS) started = true
            return State.SPEECH
        }
        if (!started) {
            silentS = 0.0
            return State.WAIT
        }
        silentS += step
        return if (silentS >= silenceAfterS) State.STOP else State.HOLD
    }

    fun showCue(): Boolean = started && silentS >= (silenceAfterS - CUE_BEFORE_STOP_S)

    companion object {
        const val SILENCE_AFTER_S = 2.5
        const val MIN_SPEECH_S = 0.5
        const val CUE_BEFORE_STOP_S = 1.0
        const val MARGIN_DB = 8.0
        const val MIN_THRESHOLD = 0.01
        const val MAX_THRESHOLD = 0.08
        const val DEFAULT_THRESHOLD = 0.02

        fun rms(samples: FloatArray, n: Int = samples.size): Double {
            if (n <= 0) return 0.0
            var s = 0.0
            for (i in 0 until n) s += samples[i] * samples[i]
            return sqrt(s / n)
        }

        fun rms(pcm: ShortArray, n: Int = pcm.size): Double {
            if (n <= 0) return 0.0
            var s = 0.0
            for (i in 0 until n) {
                val v = pcm[i] / 32768.0
                s += v * v
            }
            return sqrt(s / n)
        }

        fun median(values: List<Double>): Double {
            val a = values.filter { it.isFinite() && it >= 0 }.sorted()
            if (a.isEmpty()) return 0.0
            val m = a.size / 2
            return if (a.size % 2 == 1) a[m] else (a[m - 1] + a[m]) / 2
        }

        fun thresholdFromAmbient(rmsSamples: List<Double>): Double {
            val floor = median(rmsSamples)
            if (floor <= 0) return DEFAULT_THRESHOLD
            val raised = floor * 10.0.pow(MARGIN_DB / 20.0)
            return raised.coerceIn(MIN_THRESHOLD, MAX_THRESHOLD)
        }
    }
}
