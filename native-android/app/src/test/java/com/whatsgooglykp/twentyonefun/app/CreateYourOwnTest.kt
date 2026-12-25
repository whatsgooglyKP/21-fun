package com.whatsgooglykp.twentyonefun.app

import com.whatsgooglykp.twentyonefun.app.content.ContentJson
import com.whatsgooglykp.twentyonefun.app.content.CreateLogic
import com.whatsgooglykp.twentyonefun.app.content.CreateLogic.QuoteSort
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File

class CreateYourOwnTest {
    private val quotes by lazy { ContentJson.pool(File(TestData.webRoot, "app/content/phrase_pool.json").readText()) }
    private val bank get() = TestData.bank.celebrities

    @Test fun poolIsExactlyOneHundredRankedPresidentialQuotes() {
        assertEquals(100, quotes.size)
        assertEquals((1..100).toList(), quotes.map { it.rank })
        assertEquals("jfk-ask-not", quotes.first().id)
        quotes.forEach { assertTrue(it.id, it.author.isNotBlank() && it.work.isNotBlank() && it.year.isNotBlank()) }
        assertEquals("#1 of 100 most recognized", quotes.first().rankLine)
    }

    @Test fun everyBankProfileCarriesARankedPoolQuote() {
        val ids = quotes.map { it.text }.toSet()
        bank.forEach { c ->
            assertTrue(c.id, c.phrase.text in ids)
            assertTrue(c.id, c.phrase.rank in 1..100)
            assertEquals("#${c.phrase.rank} of 100 most recognized", c.rankLine)
        }
    }

    @Test fun celebrityPickerSearchesAndFiltersAcrossTheWholeRoster() {
        assertEquals(bank.size, CreateLogic.filterCelebs(bank, "", null).size)
        assertTrue(bank.size in 35..50)
        assertEquals("Morgan Freeman", CreateLogic.filterCelebs(bank, "morgan freeman", null).first().name)
        val cats = CreateLogic.categories(bank)
        assertTrue(cats.isNotEmpty())
        val one = CreateLogic.filterCelebs(bank, "", cats.first())
        assertTrue(one.isNotEmpty() && one.all { it.category == cats.first() })
        assertTrue(CreateLogic.filterCelebs(bank, "zzzzqqq", null).isEmpty())
    }

    @Test fun quotePickerIsOrderedByRankAndFitsTheVoice() {
        val freeman = bank.first { it.id == "morgan-freeman" }
        assertEquals(quotes.map { it.id }, CreateLogic.filterQuotes(quotes, "", null, QuoteSort.RANK).map { it.id })
        val fit = CreateLogic.filterQuotes(quotes, "", freeman, QuoteSort.RANK)
        assertTrue(fit.isNotEmpty() && fit.all { CreateLogic.secsFor(it, freeman) <= 21.0 })
        assertEquals(listOf("lincoln-gettysburg-open"), CreateLogic.filterQuotes(quotes, "four score", null, QuoteSort.RANK).map { it.id }.take(1))
        val short = CreateLogic.filterQuotes(quotes, "", null, QuoteSort.SHORT)
        assertTrue(short.first().wordCount <= short.last().wordCount)
    }

    @Test fun lockedPairScoresWithTheCelebrityProfileAndTheLockedText() {
        val c = bank.first { it.id == "jack-nicholson" }
        val q = quotes.first { it.id == "fdr-fear" }
        val card = CreateLogic.withQuote(c, q)
        assertEquals(c.id, card.id)
        assertEquals(c.deliveryProfile, card.deliveryProfile)          // the voice profile comes from the locked celebrity
        assertEquals(q.text, card.phrase.text)                          // the text comes from the locked quote
        assertEquals(q.rank, card.phrase.rank)
        assertNotEquals(c.phrase.text, card.phrase.text)
        assertEquals("#${q.rank} of 100 most recognized", card.rankLine)
    }
}
