package com.whatsgooglykp.twentyonefun.app

import com.whatsgooglykp.twentyonefun.app.audio.SilenceDetector
import com.whatsgooglykp.twentyonefun.app.audio.SilenceDetector.State
import com.whatsgooglykp.twentyonefun.app.scoring.FeatureExtractor
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import kotlin.math.PI
import kotlin.math.sin

class SilenceDetectorTest {
    private val dt = 0.1

    @Test fun constantsAreEasyToChange() {
        assertEquals(2.5, SilenceDetector.SILENCE_AFTER_S, 0.0)
        assertEquals(0.5, SilenceDetector.MIN_SPEECH_S, 0.0)
    }

    @Test fun quietRoomThresholdIsAtLeastTheMinimum() {
        val t = SilenceDetector.thresholdFromAmbient(listOf(0.0, 0.001, 0.002, 0.001, 0.0))
        assertTrue(t >= SilenceDetector.MIN_THRESHOLD)
    }

    @Test fun noisyRoomThresholdSitsAMarginAboveTheFloor() {
        val noisy = SilenceDetector.thresholdFromAmbient(listOf(0.03, 0.032, 0.028, 0.031))
        assertTrue(noisy > 0.028)
        assertTrue(noisy <= SilenceDetector.MAX_THRESHOLD)
        assertTrue(noisy > SilenceDetector.thresholdFromAmbient(listOf(0.001, 0.001)))
    }

    @Test fun emptyAmbientUsesTheDefault() {
        assertEquals(SilenceDetector.DEFAULT_THRESHOLD, SilenceDetector.thresholdFromAmbient(emptyList()), 0.0)
    }

    @Test fun silenceBeforeSpeechNeverTriggersStop() {
        val d = SilenceDetector(0.02)
        repeat(30) { assertEquals(State.WAIT, d.observe(0.005, dt)) }
        assertFalse(d.started)
        assertEquals(0.0, d.speechS, 0.0)
    }

    @Test fun aShortBlipDoesNotArmTheDetector() {
        val d = SilenceDetector(0.02)
        repeat(3) { assertEquals(State.SPEECH, d.observe(0.05, dt)) }
        assertFalse(d.started)
        assertEquals(State.WAIT, d.observe(0.001, dt))
    }

    @Test fun twoAndAHalfSecondsOfQuietAfterSpeechStopsTheTake() {
        val d = SilenceDetector(0.02)
        repeat(6) { d.observe(0.05, dt) }
        assertTrue(d.started)
        repeat(24) { assertEquals(State.HOLD, d.observe(0.001, dt)) }
        assertTrue(d.showCue())
        assertEquals(State.STOP, d.observe(0.001, dt))
    }

    @Test fun speechInTheQuietWindowResetsTheTimer() {
        val d = SilenceDetector(0.02)
        repeat(6) { d.observe(0.05, dt) }
        repeat(20) { d.observe(0.001, dt) }
        assertEquals(State.SPEECH, d.observe(0.05, dt))
        assertEquals(0.0, d.silentS, 1e-9)
        repeat(24) { assertEquals(State.HOLD, d.observe(0.001, dt)) }
        assertEquals(State.STOP, d.observe(0.001, dt))
    }

    @Test fun trimTrailingSilenceDropsTheTailAndKeepsSpeech() {
        val sr = 16000
        val speech = FloatArray(sr * 4) { (0.3 * sin(2 * PI * 180 * it / sr)).toFloat() }
        // 0.3s of silence in the middle, 3s of silence at the end
        for (i in (sr * 2) until (sr * 2 + sr / 5)) speech[i] = 0f
        val padded = speech + FloatArray(sr * 3)
        val trimmed = FeatureExtractor.trimTrailingSilence(padded)
        assertTrue(trimmed.size < padded.size - sr * 2)
        assertTrue(trimmed.size > sr * 3)
    }
}
