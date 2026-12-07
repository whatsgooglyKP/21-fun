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
 *
 * Tough grading (same as the web scorer): component values are raised to `difficultyExponent`, and a completeness
 * multiplier cuts the total steeply when the take clearly doesn't cover the whole line.
 */
data class CompletenessConfig(
    val fullAt: Double = 0.90,
    val zeroAt: Double = 0.55,
    val power: Double = 2.0,
    val fullRatio: Double = 0.80,
    val briskFactor: Double = 1.25,
    val minVoicedShare: Double = 0.60,
)

data class ScoringConfig(
    val weights: Map<String, Double>,
    val maxTakeSeconds: Double = 21.0,
    val difficultyExponent: Double = 1.0,
    val completeness: CompletenessConfig = CompletenessConfig(),
) {
    companion object {
        /** Same defaults as config/scoring.json "without_reference". */
        val DEFAULT = ScoringConfig(
            linkedMapOf("delivery_profile" to 40.0, "script_accuracy" to 20.0, "style" to 25.0, "commitment" to 15.0),
            difficultyExponent = 1.25,
        )

        fun fromJson(text: String): ScoringConfig {
            val root = Json.parseToJsonElement(text).jsonObject
            val w = root["weights"]!!.jsonObject["without_reference"]!!.jsonObject
            val max = root["max_take_seconds"]?.jsonPrimitive?.double ?: 21.0
            val exp = root["difficulty"]?.jsonObject?.get("exponent")?.jsonPrimitive?.double ?: 1.0
            val c = root["completeness"]?.jsonObject
            val d = CompletenessConfig()
            fun g(k: String, def: Double) = c?.get(k)?.jsonPrimitive?.double ?: def
            val cc = CompletenessConfig(g("full_at", d.fullAt), g("zero_at", d.zeroAt), g("power", d.power),
                g("full_ratio", d.fullRatio), g("brisk_factor", d.briskFactor), g("min_voiced_share", d.minVoicedShare))
            return ScoringConfig(LinkedHashMap(w.mapValues { it.value.jsonPrimitive.double }), max, exp, cc)
        }
    }
}

/** How much of the line the take plausibly covers. Audio-only: it cannot verify WHICH words were said. */
data class Completeness(
    val factor: Double,
    val coverage: Double,
    val parts: Map<String, Double>,
    val expectedSyllables: Int,
    val heardSyllables: Int,
    val minSpanS: Double,
    val heardSpanS: Double,
    val message: String?,
)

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
    /** The multiplier applied to [rawTotal] to give [total]. */
    val completeness: Completeness,
    /** Sum of the component points before the completeness cut. */
    val rawTotal: Double,
)

object Scoring {
    fun clip01(v: Double) = v.coerceIn(0.0, 1.0)

    /** 1.0 at the middle of the profile range, 0.75 at its edges, then a steep fall-off outside it. */
    fun rangeScore(v: Double, lo: Double, hi: Double): Double {
        if (v in lo..hi) {
            val mid = (lo + hi) / 2
            val half = maxOf((hi - lo) / 2, 1e-6)
            val z = (v - mid) / half
            return 1.0 - 0.25 * z * z
        }
        val d = if (v < lo) (lo - v) / maxOf(lo, 1e-6) else (v - hi) / maxOf(hi, 1e-6)
        return 0.75 * exp(-4.0 * d)
    }

    /** Rough English syllable count (vowel groups, silent e). Same algorithm as app/scoring.py. */
    fun estimateSyllables(text: String): Int {
        var total = 0
        for (tok in text.lowercase().split(Regex("[\\s\\-\\u2014\\u2013]+"))) {
            val w = tok.filter { it in 'a'..'z' }
            if (w.isEmpty()) continue
            var n = Regex("[aeiouy]+").findAll(w).count()
            if (n > 1 && w.endsWith("e") && !(w.endsWith("le") || w.endsWith("ee") || w.endsWith("ye"))) n -= 1
            else if (n > 1 && w.endsWith("ed") && !(w.endsWith("ted") || w.endsWith("ded"))) n -= 1
            total += maxOf(1, n)
        }
        return total
    }

    /** 0..1 multiplier: 1 above fullAt, 0 at/below zeroAt, squared ramp in between. */
    fun completenessFactor(coverage: Double, cc: CompletenessConfig): Double {
        if (coverage >= cc.fullAt) return 1.0
        if (coverage <= cc.zeroAt) return 0.0
        return Math.pow((coverage - cc.zeroAt) / (cc.fullAt - cc.zeroAt), cc.power)
    }

    fun completeness(f: AudioFeatures, phrase: String, profile: DeliveryProfile, cc: CompletenessConfig): Completeness {
        val expectedSyl = maxOf(1, estimateSyllables(phrase))
        val fastSps = maxOf(profile.rateSps[1] * cc.briskFactor, 1.0)
        val minSpan = expectedSyl / fastSps
        val syl = clip01((f.syllables.toDouble() / expectedSyl) / cc.fullRatio)
        val dur = clip01(f.speechSpanS / (0.9 * minSpan))
        val voiced = clip01(f.speechS / (0.9 * minSpan * cc.minVoicedShare))
        val parts = linkedMapOf("syllables" to syl, "duration" to dur, "voiced" to voiced)
        val cov = parts.values.min()
        val factor = round(completenessFactor(cov, cc), 3)
        val message = if (factor < 0.9) {
            "You didn't finish the line: only about ${Math.round(100 * minOf(cov, 1.0))}% of it came through, so your score was cut."
        } else null
        return Completeness(factor, round(cov, 3), parts.mapValues { round(it.value, 3) }, expectedSyl, f.syllables,
            round(minSpan, 2), round(f.speechSpanS, 2), message)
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
        val attempt = clip01(f.speechS / maxOf(0.6 * expectedSpanS, 3.0))
        val loud = clip01((f.medianDb + 40) / 18)
        val dyn = clip01(f.energyVarDb / 8.0)
        return 0.35 * fill + 0.25 * attempt + 0.2 * loud + 0.2 * dyn
    }

    /** Free heuristic style judge (what the web uses with the mock LLM and no transcript). */
    fun styleHeuristic(deliveryOverall: Double, coverage: Double): Double = clip01(0.8 * deliveryOverall + 0.2 * coverage)

    fun scoreTake(samples: FloatArray, celeb: Celebrity, cfg: ScoringConfig = ScoringConfig.DEFAULT): ScoreReport =
        score(FeatureExtractor.extract(samples, cfg.maxTakeSeconds + 0.5), celeb.phrase.text, celeb.deliveryProfile, cfg)

    fun score(f: AudioFeatures, phrase: String, profile: DeliveryProfile, cfg: ScoringConfig = ScoringConfig.DEFAULT): ScoreReport {
        val notes = mutableListOf("No transcript on device; script accuracy weight redistributed.")
        val delivery = deliveryProfileScore(f, profile)
        val weights = LinkedHashMap(cfg.weights).apply { remove("script_accuracy") }
        val expected = phrase.trim().split(Regex("\\s+")).filter { it.isNotEmpty() }.size / 2.6
        val comp = completeness(f, phrase, profile, cfg.completeness)
        comp.message?.let { notes += it }
        val style = styleHeuristic(delivery.getValue("overall"), comp.coverage)
        val values = mapOf(
            "delivery_profile" to delivery.getValue("overall"),
            "style" to style,
            "commitment" to commitmentScore(f, minOf(expected, cfg.maxTakeSeconds, f.durationS)),
        )
        val wsum = weights.values.sum()
        var rawTotal = 0.0
        val comps = linkedMapOf<String, Component>()
        for ((k, w) in weights) {
            val v = Math.pow(clip01(values[k] ?: 0.0), cfg.difficultyExponent)
            val pts = 100.0 * w / wsum * v
            comps[k] = Component(round(v, 4), round(100.0 * w / wsum, 2), round(pts, 2))
            rawTotal += pts
        }
        val total = rawTotal * comp.factor
        if (f.speechS < 0.5) notes += "Almost no speech detected."
        val breakdown = linkedMapOf(
            "pace" to round(10 * delivery.getValue("pace"), 1),
            "energy" to round(10 * delivery.getValue("energy"), 1),
            "pitch" to round(10 * delivery.getValue("pitch"), 1),
            "style_match" to round(10 * style, 1),
        )
        return ScoreReport(round(total, 1), comps, breakdown, delivery, f, notes, comp, round(rawTotal, 1))
    }

    private fun round(v: Double, digits: Int): Double {
        var m = 1.0
        repeat(digits) { m *= 10 }
        return Math.round(v * m) / m
    }
}
