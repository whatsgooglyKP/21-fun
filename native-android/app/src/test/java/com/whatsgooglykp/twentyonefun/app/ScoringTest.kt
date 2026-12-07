package com.whatsgooglykp.twentyonefun.app

import com.whatsgooglykp.twentyonefun.app.MIN_TAKE_SECONDS
import com.whatsgooglykp.twentyonefun.app.content.DeliveryProfile
import com.whatsgooglykp.twentyonefun.app.scoring.FeatureExtractor
import com.whatsgooglykp.twentyonefun.app.scoring.Peaks
import com.whatsgooglykp.twentyonefun.app.scoring.Scoring
import com.whatsgooglykp.twentyonefun.app.scoring.ScoringConfig
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File
import kotlin.math.PI
import kotlin.math.exp
import kotlin.math.sin

class ScoringTest {
    private val profile = DeliveryProfile(listOf(3.0, 4.0), listOf(2.0, 5.0), listOf(0.1, 0.3), listOf(6.0, 12.0))

    @Test fun rangeScoreInsideIsOneAndDecaysOutside() {
        assertEquals(1.0, Scoring.rangeScore(3.5, 3.0, 4.0), 1e-9)          // middle of the range
        assertEquals(0.75, Scoring.rangeScore(3.0, 3.0, 4.0), 1e-9)         // edge of the range
        assertEquals(0.75 * exp(-4.0 * 0.5), Scoring.rangeScore(1.5, 3.0, 4.0), 1e-9)
        assertEquals(0.75 * exp(-4.0 * 0.25), Scoring.rangeScore(5.0, 3.0, 4.0), 1e-9)
    }

    @Test fun syllableEstimateMatchesWeb() {
        assertEquals(0, Scoring.estimateSyllables(""))
        assertEquals(7, Scoring.estimateSyllables("Twinkle, twinkle, little star"))
        assertEquals(3, Scoring.estimateSyllables("fear itself"))
        assertEquals(10, Scoring.estimateSyllables("ask not what your country can do for you"))
        assertEquals(5, Scoring.estimateSyllables("one small step\u2014for man"))
    }

    @Test fun completenessFactorCurveIsSteep() {
        val cc = ScoringConfig.DEFAULT.completeness
        assertEquals(1.0, Scoring.completenessFactor(0.95, cc), 0.0)
        assertEquals(1.0, Scoring.completenessFactor(0.9, cc), 0.0)
        assertEquals(0.0, Scoring.completenessFactor(0.55, cc), 0.0)
        assertTrue(Scoring.completenessFactor(0.6, cc) < 0.05)
        assertTrue(Scoring.completenessFactor(0.75, cc) in 0.2..0.5)
    }

    @Test fun configCarriesDifficultyAndCompleteness() {
        val cfg = ScoringConfig.fromJson(File(TestData.webRoot, "config/scoring.json").readText())
        assertEquals(ScoringConfig.DEFAULT.difficultyExponent, cfg.difficultyExponent, 0.0)
        assertEquals(ScoringConfig.DEFAULT.completeness, cfg.completeness)
        assertTrue(cfg.difficultyExponent > 1.0)
    }

    @Test fun shortTakeOfALongLineGetsHeavyPenaltyAndMessage() {
        val line = "Four score and seven years ago our fathers brought forth on this continent a new nation conceived in liberty"
        val short = Scoring.score(FeatureExtractor.extract(tone(180.0, 3.0)), line, profile)
        assertTrue(short.completeness.factor < 0.25)
        assertTrue(short.completeness.message!!.contains("didn't finish the line"))
        assertTrue(short.notes.any { it.contains("finish the line") })
        assertEquals(short.rawTotal * short.completeness.factor, short.total, 0.11)
        val oneWord = Scoring.score(FeatureExtractor.extract(tone(180.0, 3.0)), "go", profile)   // a tone is one syllable
        assertEquals(1.0, oneWord.completeness.factor, 0.0)
        assertTrue(oneWord.total > short.total)
    }

    @Test fun difficultyCurveLowersMiddlingScores() {
        val f = FeatureExtractor.extract(tone(220.0, 6.0))
        val tough = Scoring.score(f, "one two three four five six", profile, ScoringConfig.DEFAULT)
        val easy = Scoring.score(f, "one two three four five six", profile, ScoringConfig.DEFAULT.copy(difficultyExponent = 1.0))
        assertTrue(tough.rawTotal < easy.rawTotal)
    }

    @Test fun weightsMatchWebConfigWithScriptDropped() {
        val cfg = ScoringConfig.fromJson(File(TestData.webRoot, "config/scoring.json").readText())
        assertEquals(ScoringConfig.DEFAULT.weights, cfg.weights)
        val f = FeatureExtractor.extract(tone(220.0, 3.0))
        val r = Scoring.score(f, "one two three four five", profile, cfg)
        assertEquals(setOf("delivery_profile", "style", "commitment"), r.components.keys)
        assertEquals(50.0, r.components.getValue("delivery_profile").weight, 0.01)
        assertEquals(31.25, r.components.getValue("style").weight, 0.01)
        assertEquals(18.75, r.components.getValue("commitment").weight, 0.01)
        assertEquals(r.components.values.sumOf { it.points }, r.rawTotal, 0.2)
        assertEquals(r.rawTotal * r.completeness.factor, r.total, 0.11)
    }

    @Test fun silenceScoresLowWithNote() {
        val r = Scoring.score(FeatureExtractor.extract(FloatArray(16000 * 5)), "hello there", profile)
        assertEquals(0.0, r.components.getValue("commitment").value, 1e-9)
        assertTrue(r.notes.any { it.contains("Almost no speech") })
        assertTrue(r.total < 50)
    }

    @Test fun pitchDetectorFindsSineFrequency() {
        for (hz in listOf(100.0, 150.0, 220.0, 300.0)) {
            val frame = DoubleArray(640) { sin(2 * PI * hz * it / 16000) }
            assertEquals(hz, FeatureExtractor.pitch(frame), hz * 0.02)
        }
        assertEquals(0.0, FeatureExtractor.pitch(DoubleArray(640)), 0.0)
    }

    @Test fun steadyToneHasNoPitchVariation() {
        val f = FeatureExtractor.extract(tone(180.0, 4.0))
        assertEquals(180.0, f.pitchMedianHz, 3.0)
        assertTrue(f.pitchVarSt < 0.3)
    }

    @Test fun peaksMatchScipySemantics() {
        val x = doubleArrayOf(0.0, 5.0, 0.0, 1.0, 0.0, 6.0, 6.0, 0.0, 2.0, 0.0)
        assertEquals(listOf(1, 3, 5, 8), Peaks.localMaxima(x))
        assertEquals(listOf(1, 5), Peaks.find(x, prominence = 2.5, distance = 1))
        assertEquals(listOf(5), Peaks.find(x, prominence = 0.0, distance = 10))
    }

    @Test fun percentileMatchesNumpyLinear() {
        val v = doubleArrayOf(1.0, 2.0, 3.0, 4.0)
        assertEquals(2.5, FeatureExtractor.median(v), 1e-9)
        assertEquals(3.94, FeatureExtractor.percentile(v, 98.0), 1e-9)
    }

    @Test fun commitmentUsesCapturedDurationNotUnrecordedTail() {
        val f = FeatureExtractor.extract(tone(180.0, 5.0))
        val capped = Scoring.commitmentScore(f, minOf(15.0, f.durationS))
        val uncapped = Scoring.commitmentScore(f, 15.0)
        assertTrue(capped > uncapped)
        assertTrue(capped > 0.5)
    }

    @Test fun takesUnderTwoSecondsAreTooShortToScore() {
        assertEquals(2.0, MIN_TAKE_SECONDS, 0.0)
        assertTrue(1.5 < MIN_TAKE_SECONDS)
        assertTrue(2.0 >= MIN_TAKE_SECONDS)
    }

        /** Tone with 1 s of silence on each side (a gapless constant tone has no detectable "speech" activity). */
    private fun tone(hz: Double, seconds: Double): FloatArray {
        val pad = 16000
        val n = (16000 * seconds).toInt()
        return FloatArray(n + 2 * pad) { i -> if (i in pad until pad + n) (0.3 * sin(2 * PI * hz * i / 16000)).toFloat() else 0f }
    }
}
