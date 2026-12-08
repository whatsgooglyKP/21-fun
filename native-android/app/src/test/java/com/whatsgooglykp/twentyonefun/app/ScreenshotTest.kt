package com.whatsgooglykp.twentyonefun.app

import android.graphics.Bitmap
import androidx.compose.runtime.Composable
import android.graphics.Canvas
import androidx.activity.ComponentActivity
import androidx.compose.ui.test.junit4.createAndroidComposeRule
import com.whatsgooglykp.twentyonefun.app.community.CommunityStatus
import com.whatsgooglykp.twentyonefun.app.community.TakeDoc
import com.whatsgooglykp.twentyonefun.app.content.ContentJson
import com.whatsgooglykp.twentyonefun.app.scoring.AudioFeatures
import com.whatsgooglykp.twentyonefun.app.scoring.Scoring
import com.whatsgooglykp.twentyonefun.app.ui.CreateScreen
import com.whatsgooglykp.twentyonefun.app.ui.FeedScreen
import com.whatsgooglykp.twentyonefun.app.ui.PlayScreen
import com.whatsgooglykp.twentyonefun.app.ui.RecordScreen
import com.whatsgooglykp.twentyonefun.app.ui.TwentyOneFunTheme
import com.whatsgooglykp.twentyonefun.app.ui.WeekScreen
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode
import java.io.File
import java.time.LocalDate

/**
 * Renders the main screens off-device (Robolectric native graphics) into native-android/docs/screenshots/.
 * 411x820 dp at xxhdpi = 1233x2460 px, which also satisfies Play's 2:1 max aspect ratio for phone screenshots.
 * These are renders with sample data, not captures from a real phone.
 */
@RunWith(RobolectricTestRunner::class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@Config(sdk = [34], qualifiers = "w411dp-h820dp-xxhdpi")
class ScreenshotTest {
    @get:Rule val rule = createAndroidComposeRule<ComponentActivity>()

    private val outDir = File(System.getProperty("screenshotDir") ?: "build/screenshots").apply { mkdirs() }
    private val week = File(TestData.webRoot, "challenges").listFiles { f -> f.name.endsWith(".json") }!!
        .map { ContentJson.challenge(it.readText()) }.let { ContentJson.pickChallenge(it, LocalDate.of(2026, 12, 6))!! }
    private val freeman = week.celebrities.first { it.id == "morgan-freeman" }
    private val nicholson = week.celebrities.first { it.id == "jack-nicholson" }

    private fun shoot(name: String, tab: Tab = Tab.PLAY, tabs: Boolean = true, content: @Composable () -> Unit) {
        rule.setContent { TwentyOneFunTheme { AppFrame(tab, {}, tabs) { content() } } }
        rule.waitForIdle()
        val view = rule.activity.window.decorView
        val bmp = Bitmap.createBitmap(view.width, view.height, Bitmap.Config.ARGB_8888)
        rule.runOnUiThread { view.draw(Canvas(bmp)) }
        File(outDir, "$name.png").outputStream().use { bmp.compress(Bitmap.CompressFormat.PNG, 100, it) }
    }

    private val quotes by lazy { ContentJson.pool(File(TestData.webRoot, "app/content/phrase_pool.json").readText()) }

    @Test fun createCelebrityPicker() = shoot("07-create-celebrity", tab = Tab.CREATE) {
        CreateScreen(CreateState(), TestData.bank.celebrities, quotes, {}, {}, {}, {}, { true }, {})
    }

    @Test fun createTextPicker() = shoot("08-create-text", tab = Tab.CREATE) {
        CreateScreen(CreateState(step = 2, celeb = freeman), TestData.bank.celebrities, quotes, {}, {}, {}, {}, { true }, {})
    }

    @Test fun createReady() = shoot("09-create-ready", tab = Tab.CREATE) {
        CreateScreen(CreateState(step = 3, celeb = freeman, quote = quotes.first()), TestData.bank.celebrities, quotes, {}, {}, {}, {}, { true }, {})
    }

    @Test fun play() = shoot("01-play") { PlayScreen(nicholson, 1000, {}, {}) }

    @Test fun countdown() = shoot("02-countdown", tabs = false) {
        RecordScreen(RecordSession(freeman, week.weekId, RecordPhase.Countdown(2)), PostState(), CommunityStatus.Ready,
            {}, {}, {}, {}, {}, {}, {}, {}, {})
    }

    @Test fun recording() = shoot("03-recording", tabs = false) {
        RecordScreen(RecordSession(freeman, week.weekId, RecordPhase.Recording(7.4, 0.55f)), PostState(),
            CommunityStatus.Ready, {}, {}, {}, {}, {}, {}, {}, {}, {})
    }

    @Test fun review() = shoot("03b-score-it-do-over", tabs = false) {
        RecordScreen(RecordSession(freeman, week.weekId, RecordPhase.Review(ShortArray(16000 * 9), 9.0, EndReason.STOP)), PostState(),
            CommunityStatus.Ready, {}, {}, {}, {}, {}, {}, {}, {}, {})
    }

    @Test fun result() = shoot("04-score", tabs = false) {
        val f = AudioFeatures(21.0, 14.2, 18.5, 0.68, -24.0, 9.8, 118.0, 3.1, 0.8, 52, 2.8, 4, 0.18, 0.0)
        val rep = Scoring.score(f, freeman.phrase.text, freeman.deliveryProfile)
        RecordScreen(RecordSession(freeman, week.weekId, RecordPhase.Result(rep, File("x.wav"), 21.0)),
            PostState(consent = true), CommunityStatus.Ready, {}, {}, {}, {}, {}, {}, {}, {}, {})
    }

    @Test fun weekly() = shoot("05-this-week", Tab.WEEK) { WeekScreen(week) { _, _ -> } }

    @Test fun feed() = shoot("06-feed", Tab.FEED) {
        val takes = week.celebrities.mapIndexed { i, c ->
            TakeDoc("t$i", "u$i", c.id, c.name, week.weekId, c.phrase.text, c.attribution.line, listOf(78.0, 64.0, 85.0)[i],
                "takes/u$i/t$i.wav", listOf(4L, 2L, 7L)[i], listOf(17L, 7L, 31L)[i], 0, false, null)
        }
        FeedScreen(takes, CommunityStatus.Ready, "me", mapOf("t1" to 4), emptySet(), null, {}, { _, _ -> }, { _, _ -> })
    }
}
