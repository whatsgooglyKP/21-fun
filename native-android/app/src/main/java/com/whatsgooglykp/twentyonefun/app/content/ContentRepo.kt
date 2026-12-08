package com.whatsgooglykp.twentyonefun.app.content

import android.content.res.AssetManager
import com.whatsgooglykp.twentyonefun.app.scoring.ScoringConfig

/** Loads the bundled copy of the web app's content (synced at build time by :app:syncWebContent). */
class ContentRepo(private val assets: AssetManager) {
    fun bank(): Bank = ContentJson.bank(read("celebrity_bank.json"))
    fun quotes(): List<PoolQuote> = ContentJson.pool(read("phrase_pool.json"))
    fun scoring(): ScoringConfig = runCatching { ScoringConfig.fromJson(read("scoring.json")) }.getOrDefault(ScoringConfig.DEFAULT)
    fun challenges(): List<Challenge> = (assets.list("challenges") ?: emptyArray())
        .filter { it.endsWith(".json") }
        .mapNotNull { runCatching { ContentJson.challenge(read("challenges/$it")) }.getOrNull() }

    private fun read(name: String) = assets.open(name).bufferedReader().use { it.readText() }
}
