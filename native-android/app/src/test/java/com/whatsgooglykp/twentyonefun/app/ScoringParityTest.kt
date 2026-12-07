package com.whatsgooglykp.twentyonefun.app

import com.whatsgooglykp.twentyonefun.app.audio.Wav
import com.whatsgooglykp.twentyonefun.app.scoring.FeatureExtractor
import com.whatsgooglykp.twentyonefun.app.scoring.Scoring
import com.whatsgooglykp.twentyonefun.app.scoring.ScoringConfig
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.double
import kotlinx.serialization.json.int
import kotlinx.serialization.json.jsonArray
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.jsonPrimitive
import org.junit.Assert.assertEquals
import org.junit.Test
import java.io.File

/** Kotlin scorer vs the web app's Python scorer on the same WAVs (fixtures from tools/make_parity_fixtures.py). */
class ScoringParityTest {
    private val cfg = ScoringConfig.fromJson(File(TestData.webRoot, "config/scoring.json").readText())

    @Test
    fun matchesWebScorer() {
        val cases = Json.parseToJsonElement(String(TestData.resource("parity/expected.json"))).jsonArray
        for (c in cases) {
            val o = c.jsonObject
            val name = o["file"]!!.jsonPrimitive.content
            val celeb = TestData.bank.celebrities.first { it.id == o["celeb_id"]!!.jsonPrimitive.content }
            val wav = Wav.decode(TestData.resource("parity/$name"))
            assertEquals(16000, wav.sampleRate)
            val f = FeatureExtractor.extract(FeatureExtractor.pcm16ToFloat(wav.pcm), 21.5)
            val exp = o["features"]!!.jsonObject
            fun e(k: String) = exp[k]!!.jsonPrimitive.double
            assertEquals("$name speech_s", e("speech_s"), f.speechS, 0.02)
            assertEquals("$name span", e("speech_span_s"), f.speechSpanS, 0.02)
            assertEquals("$name syllables", exp["syllables"]!!.jsonPrimitive.int, f.syllables)
            assertEquals("$name rate", e("rate_sps"), f.rateSps, 0.01)
            assertEquals("$name pause_ratio", e("pause_ratio"), f.pauseRatio, 0.005)
            assertEquals("$name energy_var", e("energy_var_db"), f.energyVarDb, 0.02)
            assertEquals("$name median_db", e("median_db"), f.medianDb, 0.02)
            assertEquals("$name pitch_var", e("pitch_var_st"), f.pitchVarSt, 0.05)
            assertEquals("$name pitch_med", e("pitch_median_hz"), f.pitchMedianHz, 0.5)
            val r = Scoring.score(f, celeb.phrase.text, celeb.deliveryProfile, cfg)
            assertEquals("$name total", o["total"]!!.jsonPrimitive.double, r.total, 0.25)
            assertEquals("$name raw total", o["raw_total"]!!.jsonPrimitive.double, r.rawTotal, 0.25)
            val comp = o["completeness"]!!.jsonObject
            assertEquals("$name completeness factor", comp["factor"]!!.jsonPrimitive.double, r.completeness.factor, 0.002)
            assertEquals("$name coverage", comp["coverage"]!!.jsonPrimitive.double, r.completeness.coverage, 0.002)
            assertEquals("$name expected syllables", comp["expected_syllables"]!!.jsonPrimitive.int, r.completeness.expectedSyllables)
            assertEquals("$name has message", comp["message"] !is kotlinx.serialization.json.JsonNull, r.completeness.message != null)
            val bd = o["breakdown"]!!.jsonObject
            for (k in listOf("pace", "energy", "pitch", "style_match")) {
                assertEquals("$name $k", bd[k]!!.jsonPrimitive.double, r.breakdown[k]!!, 0.15)
            }
        }
    }
}
