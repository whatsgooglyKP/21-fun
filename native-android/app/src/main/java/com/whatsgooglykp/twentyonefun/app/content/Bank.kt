package com.whatsgooglykp.twentyonefun.app.content

import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable
import kotlinx.serialization.json.Json
import java.time.LocalDate

/** Mirrors app/content/celebrity_bank.json and challenges/WEEK.json from the web app. */
@Serializable
data class DeliveryProfile(
    @SerialName("rate_sps") val rateSps: List<Double>,
    @SerialName("pitch_var_st") val pitchVarSt: List<Double>,
    @SerialName("pause_ratio") val pauseRatio: List<Double>,
    @SerialName("energy_var_db") val energyVarDb: List<Double>,
)

@Serializable
data class Phrase(
    val text: String,
    val source: String = "",
    @SerialName("source_url") val sourceUrl: String? = null,
)

@Serializable
data class StyleRubric(
    val summary: String = "",
    val traits: List<String> = emptyList(),
)

@Serializable
data class Celebrity(
    val id: String,
    val name: String,
    val gender: String? = null,
    val category: String? = null,
    val era: String? = null,
    val phrase: Phrase,
    @SerialName("style_rubric") val styleRubric: StyleRubric = StyleRubric(),
    @SerialName("delivery_profile") val deliveryProfile: DeliveryProfile,
) {
    val attribution: Attribution get() = Attribution.parse(phrase.source, phrase.sourceUrl)
}

@Serializable
data class Bank(
    val count: Int? = null,
    val positioning: String? = null,
    val celebrities: List<Celebrity>,
)

@Serializable
data class Challenge(
    @SerialName("week_id") val weekId: String,
    val title: String,
    val starts: String,
    val ends: String? = null,
    val celebrities: List<Celebrity>,
) {
    fun isActive(today: LocalDate): Boolean {
        val s = LocalDate.parse(starts)
        val e = ends?.let(LocalDate::parse) ?: s.plusDays(6)
        return !today.isBefore(s) && !today.isAfter(e)
    }
}

object ContentJson {
    val json = Json { ignoreUnknownKeys = true; isLenient = true }
    fun bank(text: String): Bank = json.decodeFromString(Bank.serializer(), text)
    fun challenge(text: String): Challenge = json.decodeFromString(Challenge.serializer(), text)

    /** Active challenge for [today]; otherwise the most recent one that has started; otherwise the first. */
    fun pickChallenge(all: List<Challenge>, today: LocalDate): Challenge? =
        all.firstOrNull { it.isActive(today) }
            ?: all.filter { !LocalDate.parse(it.starts).isAfter(today) }.maxByOrNull { it.starts }
            ?: all.minByOrNull { it.starts }
}
