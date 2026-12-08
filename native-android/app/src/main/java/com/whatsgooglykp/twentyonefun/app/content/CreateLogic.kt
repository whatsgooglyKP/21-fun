package com.whatsgooglykp.twentyonefun.app.content

/** Pure helpers for Create Your Own (celebrity picker, text picker, pairing). Mirrors app/static/create.js. */
object CreateLogic {
    const val MAX_TAKE_S = 21.0
    private const val SYL_PER_WORD = 1.3

    enum class QuoteSort { RANK, SHORT, LONG }

    fun midRate(c: Celebrity): Double {
        val r = c.deliveryProfile.rateSps
        return if (r.isEmpty()) 3.5 else (r.first() + r.last()) / 2
    }

    /** Estimated seconds for [c] to say [q] at their pace. */
    fun secsFor(q: PoolQuote, c: Celebrity): Double {
        val words = if (q.wordCount > 0) q.wordCount else q.text.trim().split(Regex("\\s+")).size
        return words / (midRate(c) / SYL_PER_WORD)
    }

    fun paceWord(c: Celebrity): String = midRate(c).let { if (it < 3.0) "slow, deliberate" else if (it < 4.0) "medium pace" else "fast, punchy" }

    private fun norm(s: String) = java.text.Normalizer.normalize(s.lowercase(), java.text.Normalizer.Form.NFKD)
        .replace(Regex("\\p{M}+"), "").replace(Regex("[^a-z0-9 ]+"), " ").replace(Regex("\\s+"), " ").trim()

    fun categories(all: List<Celebrity>): List<String> = all.mapNotNull { it.category }.distinct().sorted()

    fun filterCelebs(all: List<Celebrity>, query: String, category: String?): List<Celebrity> {
        val terms = norm(query).split(" ").filter { it.isNotEmpty() }
        return all.filter { c ->
            (category == null || c.category == category) &&
                (terms.isEmpty() || norm(c.name).let { n -> terms.all { n.contains(it) } })
        }
    }

    fun filterQuotes(all: List<PoolQuote>, query: String, fitFor: Celebrity?, sort: QuoteSort): List<PoolQuote> {
        val terms = norm(query).split(" ").filter { it.isNotEmpty() }
        val list = all.filter { q ->
            (fitFor == null || secsFor(q, fitFor) <= MAX_TAKE_S) &&
                (terms.isEmpty() || norm("${q.text} ${q.author} ${q.work} ${q.year}").let { h -> terms.all { h.contains(it) } })
        }
        return when (sort) {
            QuoteSort.RANK -> list.sortedBy { it.rank }
            QuoteSort.SHORT -> list.sortedWith(compareBy({ it.wordCount }, { it.rank }))
            QuoteSort.LONG -> list.sortedWith(compareBy({ -it.wordCount }, { it.rank }))
        }
    }

    /** The locked celebrity (voice profile, pace) reading the locked quote. Scoring uses [Celebrity.deliveryProfile] and [Phrase.text]. */
    fun withQuote(c: Celebrity, q: PoolQuote): Celebrity =
        c.copy(phrase = Phrase(text = q.text, source = q.source, sourceUrl = q.sourceUrl, rank = q.rank))
}
