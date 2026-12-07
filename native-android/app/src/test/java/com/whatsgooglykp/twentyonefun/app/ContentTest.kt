package com.whatsgooglykp.twentyonefun.app

import com.whatsgooglykp.twentyonefun.app.audio.Wav
import com.whatsgooglykp.twentyonefun.app.content.Attribution
import com.whatsgooglykp.twentyonefun.app.content.ContentJson
import com.whatsgooglykp.twentyonefun.app.content.Karaoke
import org.junit.Assert.assertArrayEquals
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File
import java.time.LocalDate

class ContentTest {
    @Test fun bankHasThousandProfilesAndEveryCardGetsAnAttribution() {
        val b = TestData.bank
        assertEquals(1000, b.celebrities.size)
        for (c in b.celebrities) {
            val a = c.attribution
            assertTrue(c.id, a.line.isNotBlank())
            // Never invented: every piece must come from the bank's own source string.
            a.author?.let { assertTrue("${c.id} author", c.phrase.source.startsWith(it)) }
            a.work?.let { assertTrue("${c.id} work", c.phrase.source.contains(it)) }
            a.year?.let { assertTrue("${c.id} year", c.phrase.source.contains(it)) }
            assertTrue(c.id, c.phrase.text.split(" ").size in 3..80)
        }
    }

    @Test fun attributionParsing() {
        val g = Attribution.parse("O. Henry, Sixes and Sevens (Project Gutenberg eBook #2851) (public domain)")
        assertEquals("O. Henry", g.author); assertEquals("Sixes and Sevens", g.work); assertNull(g.year)
        assertEquals("Project Gutenberg #2851", g.note)
        val k = Attribution.parse("John F. Kennedy, Inaugural Address, 1961 (public domain)")
        assertEquals("John F. Kennedy, Inaugural Address, 1961", k.line)
        val m = Attribution.parse("Lewis Carroll, Alice's Adventures in Wonderland, 1865 (Mock Turtle's song) (public domain)")
        assertEquals("1865", m.year); assertEquals("Mock Turtle's song", m.note)
        val o = Attribution.parse("Barack Obama, State of the Union Addresses of Barack Obama, 2009-2016 (US government work) (Project Gutenberg eBook #1) (public domain)")
        assertEquals("2009-2016", o.year); assertEquals("Barack Obama", o.author)
        val t = Attribution.parse("Traditional English nursery rhyme (public domain)")
        assertNull(t.author); assertEquals("Traditional English nursery rhyme", t.work)
        val j = Attribution.parse("Traditional nursery rhyme, Jack and Jill, c. 1765 (public domain)")
        assertEquals("Traditional nursery rhyme", j.author); assertEquals("Jack and Jill", j.work); assertEquals("c. 1765", j.year)
        val pr = Attribution.parse("Traditional proverbs, English folk sayings, centuries old (public domain)")
        assertEquals("Traditional proverbs", pr.author); assertEquals("English folk sayings, centuries old", pr.work)
        val p = Attribution.parse("Jerome K. Jerome, Three men in a boat (to say nothing of the dog) (Project Gutenberg eBook #308) (public domain)")
        assertEquals("Three men in a boat (to say nothing of the dog)", p.work)
    }

    @Test fun challengeFilesParseWithThreeCelebritiesAndAttribution() {
        val files = File(TestData.webRoot, "challenges").listFiles { f -> f.name.endsWith(".json") }!!
        assertTrue(files.isNotEmpty())
        val all = files.map { ContentJson.challenge(it.readText()) }
        all.forEach { ch ->
            assertEquals(3, ch.celebrities.size)
            ch.celebrities.forEach { assertTrue(it.attribution.line.isNotBlank()) }
        }
        val w49 = all.first { it.weekId == "2026-W49" }
        assertTrue(w49.isActive(LocalDate.of(2026, 12, 6)))
        assertEquals("2026-W49", ContentJson.pickChallenge(all, LocalDate.of(2026, 12, 6))!!.weekId)
    }

    @Test fun karaokeTimingMatchesWeb() {
        assertEquals(2.6, Karaoke.wordsPerSecond(null), 1e-9)
        assertEquals(3.5 / 1.3, Karaoke.wordsPerSecond(listOf(3.0, 4.0)), 1e-9)
        assertEquals(10 / 2.6, Karaoke.highlightDuration(10, null), 1e-9)
        assertEquals(19.0, Karaoke.highlightDuration(200, null), 1e-9) // finishes before the 21 s cap
        assertEquals(-1, Karaoke.currentWordIndex(-0.1, 5.0, 10))
        assertEquals(0, Karaoke.currentWordIndex(0.0, 5.0, 10))
        assertEquals(5, Karaoke.currentWordIndex(2.5, 5.0, 10))
        assertEquals(10, Karaoke.currentWordIndex(5.0, 5.0, 10))
        assertEquals(Karaoke.WordState.NOW, Karaoke.wordState(5, 5, 10))
        assertEquals(Karaoke.WordState.DONE, Karaoke.wordState(4, 5, 10))
        assertEquals(Karaoke.WordState.WAIT, Karaoke.wordState(0, -1, 10))
    }

    @Test fun wavRoundTripAndSizeUnderStorageCap() {
        val pcm = ShortArray(16000 * 21) { (it % 200 - 100).toShort() }
        val bytes = Wav.encode(pcm)
        assertTrue("21 s take must fit the 1 MB rule", bytes.size < 1024 * 1024)
        val d = Wav.decode(bytes)
        assertEquals(16000, d.sampleRate)
        assertArrayEquals(pcm, d.pcm)
    }
}
