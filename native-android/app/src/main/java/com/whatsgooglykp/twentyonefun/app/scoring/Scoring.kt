package com.whatsgooglykp.twentyonefun.app.scoring

import com.whatsgooglykp.twentyonefun.app.content.Celebrity
import com.whatsgooglykp.twentyonefun.app.content.DeliveryProfile
import kotlinx.serialization.Serializable
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.double
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.jsonPrimitive
import kotlin.math.exp

/**
 * Port of app/scoring.py in "profile" mode with no transcript (the same path the live web app takes
 * with TAKE_STT=none and LLM_PROVIDER=mock): delivery_profile 40 | style 25 | commitment 15, and the
 * script_accuracy weight (20) is dropped and the rest renormalized to 100.
 */
data class ScoringConfig(val weights: Map<String, Double>, val maxTakeSeconds: Double = 21.0) {
    companion object {
        /** Same defaults as config/scoring.json "without_reference". */
        val DEFAULT = ScoringConfig(
            linkedMapOf("delivery_profile" to 40.0, "script_accuracy" to 20.0, "style" to 25.0, "commitment" to 15.0),
        )

        fun fromJson(text: String): ScoringConfig {
            val root = Json.parseToJsonElement(text).jsonObject
            val w = root["weights"]!!.jsonObject["without_reference"]!!.jsonObject
            val max = root["max_take_seconds"]?.jsonPrimitive?.double ?: 21.0
            return ScoringConfig(LinkedHashMap(w.mapValues { it.value.jsonPrimitive.double }), max)
        }
    }
}

@Serializable
data class Component(val value: Double, val weight: Double, val points: Double)

data class ScoreReport(
    val total: Double,
    val components: Map<String, Component>,
    /** pace / energy / pitch / style_match on 0..10, like the web result card. */
    val breakdown: Map<String, Double>,
    val delivery: Map<String, Double>,
    val features: AudioFeatures,
    val notes: List<String>,
)

object Scoring {
    fun clip01(v: Double) = v.coerceIn(0.0, 1.0)

    fun rangeScore(v: Double, lo: Double, hi: Double): Double {
        if (v in lo..hi) return 1.0
        val d = if (v < lo) (lo - v) / maxOf(lo, 1e-6) else (v - hi) / maxOf(hi, 1e-6)
        return exp(-2.5 * d)
    }

    fun deliveryProfileScore(f: AudioFeatures, p: DeliveryProfile): Map<String, Double> {
        val parts = linkedMapOf(
            "pace" to rangeScore(f.rateSps, p.rateSps[0], p.rateSps[1]),
            "pitch" to rangeScore(f.pitchVarSt, p.pitchVarSt[0], p.pitchVarSt[1]),
            "pauses" to rangeScore(f.pauseRatio, p.pauseRatio[0], p.pauseRatio[1]),
            "energy" to rangeScore(f.energyVarDb, p.energyVarDb[0], p.energyVarDb[1]),
        )
        parts["overall"] = parts.values.sum() / 4
        return parts
    }

    fun commitmentScore(f: AudioFeatures, expectedSpanS: Double): Double {
        if (f.speechS < 0.5) return 0.0
        val fill = clip01(f.speechSpanS / maxOf(expectedSpanS, 1.0))
        val attempt = clip01(f.speechS / 3.0)
        val loud = clip01((f.medianDb + 45) / 20)
        val dyn = clip01(f.energyVarDb / 6.0)
        return 0.35 * fill + 0.25 * attempt + 0.2 * loud + 0.2 * dyn
    }

    /** Free heuristic style judge (what the web uses with the mock LLM and no transcript). */
    fun styleHeuristic(deliveryOverall: Double): Double = clip01(0.75 * deliveryOverall + 0.25 * 0.5)

    fun scoreTake(samples: FloatArray, celeb: Celebrity, cfg: ScoringConfig = ScoringConfig.DEFAULT): ScoreReport =
        score(FeatureExtractor.extract(samples, cfg.maxTakeSeconds + 0.5), celeb.phrase.text, celeb.deliveryProfile, cfg)

    fun score(f: AudioFeatures, phrase: String, profile: DeliveryProfile, cfg: ScoringConfig = ScoringConfig.DEFAULT): ScoreReport {
        val notes = mutableListOf("No transcript on device; script accuracy weight redistributed.")
        val delivery = deliveryProfileScore(f, profile)
        val weights = LinkedHashMap(cfg.weights).apply { remove("script_accuracy") }
        val expected = phrase.trim().split(Regex("\\s+")).filter { it.isNotEmpty() }.size / 2.6
        val style = styleHeuristic(delivery.getValue("overall"))
        val values = mapOf(
            "delivery_profile" to delivery.getValue("overall"),
            "style" to style,
            "commitment" to commitmentScore(f, minOf(expected, cfg.maxTakeSeconds, f.durationS)),
        )
        val wsum = weights.values.sum()
        var total = 0.0
        val comps = linkedMapOf<String, Component>()
        for ((k, w) in weights) {
            val v = values[k] ?: 0.0
            val pts = 100.0 * w / wsum * v
            comps[k] = Component(round(v, 4), round(100.0 * w / wsum, 2), round(pts, 2))
            total += pts
        }
        if (f.speechS < 0.5) notes += "Almost no speech detected."
        val breakdown = linkedMapOf(
            "pace" to round(10 * delivery.getValue("pace"), 1),
            "energy" to round(10 * delivery.getValue("energy"), 1),
            "pitch" to round(10 * delivery.getValue("pitch"), 1),
            "style_match" to round(10 * style, 1),
        )
        return ScoreReport(round(total, 1), comps, breakdown, delivery, f, notes)
    }

    private fun round(v: Double, digits: Int): Double {
        var m = 1.0
        repeat(digits) { m *= 10 }
        return Math.round(v * m) / m
    }
}
