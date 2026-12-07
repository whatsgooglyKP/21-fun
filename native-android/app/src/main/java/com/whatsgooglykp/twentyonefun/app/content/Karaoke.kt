package com.whatsgooglykp.twentyonefun.app.content

/** Port of app/static/karaoke.js so the phone and the web light words up on the same schedule. */
object Karaoke {
    const val DEFAULT_WPS = 2.6
    const val SYLLABLES_PER_WORD = 1.3
    const val CAP_S = 19.0 // finish the guide before the 21 s cap

    fun splitWords(phrase: String): List<String> = phrase.trim().split(Regex("\\s+")).filter { it.isNotEmpty() }

    fun wordsPerSecond(rateSps: List<Double>?): Double {
        if (rateSps.isNullOrEmpty()) return DEFAULT_WPS
        val a = rateSps[0]
        val b = if (rateSps.size > 1) rateSps[1] else rateSps[0]
        return if (a > 0 && b > 0 && a.isFinite() && b.isFinite()) ((a + b) / 2) / SYLLABLES_PER_WORD else DEFAULT_WPS
    }

    fun highlightDuration(wordCount: Int, rateSps: List<Double>?, cap: Double = CAP_S): Double {
        if (wordCount <= 0) return 0.0
        return (wordCount / wordsPerSecond(rateSps)).coerceAtMost(cap).coerceAtLeast(0.4)
    }

    /** -1 = not started; wordCount = finished. */
    fun currentWordIndex(elapsedSec: Double, durationSec: Double, wordCount: Int): Int {
        if (wordCount <= 0) return 0
        if (!(elapsedSec >= 0)) return -1
        if (durationSec <= 0 || elapsedSec >= durationSec) return wordCount
        return minOf(wordCount - 1, kotlin.math.floor(elapsedSec / durationSec * wordCount).toInt())
    }

    enum class WordState { WAIT, NOW, DONE }

    fun wordState(i: Int, currentIdx: Int, wordCount: Int): WordState = when {
        currentIdx < 0 -> WordState.WAIT
        currentIdx >= wordCount -> WordState.DONE
        i < currentIdx -> WordState.DONE
        i == currentIdx -> WordState.NOW
        else -> WordState.WAIT
    }
}
