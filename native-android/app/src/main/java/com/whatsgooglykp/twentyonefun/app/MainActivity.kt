package com.whatsgooglykp.twentyonefun.app

import android.Manifest
import android.content.pm.PackageManager
import android.os.Bundle
import android.provider.Settings
import android.widget.Toast
import androidx.activity.ComponentActivity
import androidx.activity.compose.BackHandler
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.activity.result.contract.ActivityResultContracts
import androidx.activity.viewModels
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Add
import androidx.compose.material.icons.filled.DateRange
import androidx.compose.material.icons.filled.Home
import androidx.compose.material.icons.filled.List
import androidx.compose.material3.Icon
import androidx.compose.material3.NavigationBar
import androidx.compose.material3.NavigationBarItem
import androidx.compose.material3.NavigationBarItemDefaults
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import androidx.core.content.ContextCompat
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.whatsgooglykp.twentyonefun.app.content.Celebrity
import com.whatsgooglykp.twentyonefun.app.ui.Brand
import com.whatsgooglykp.twentyonefun.app.ui.CreateScreen
import com.whatsgooglykp.twentyonefun.app.ui.DisclaimerBar
import com.whatsgooglykp.twentyonefun.app.ui.FeedScreen
import com.whatsgooglykp.twentyonefun.app.ui.LocalReducedMotion
import com.whatsgooglykp.twentyonefun.app.ui.ParodyChip
import com.whatsgooglykp.twentyonefun.app.ui.PlayScreen
import com.whatsgooglykp.twentyonefun.app.ui.RecordScreen
import com.whatsgooglykp.twentyonefun.app.ui.TwentyOneFunTheme
import com.whatsgooglykp.twentyonefun.app.ui.WeekScreen
import com.whatsgooglykp.twentyonefun.app.ui.Wordmark

class MainActivity : ComponentActivity() {
    private val vm: AppViewModel by viewModels()

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        val reduced = Settings.Global.getFloat(contentResolver, Settings.Global.ANIMATOR_DURATION_SCALE, 1f) == 0f
        setContent {
            CompositionLocalProvider(LocalReducedMotion provides reduced) {
                TwentyOneFunTheme { AppRoot(vm) }
            }
        }
    }
}

@Composable
fun AppRoot(vm: AppViewModel) {
    val s by vm.state.collectAsStateWithLifecycle()
    val ctx = LocalContext.current
    var pending by remember { mutableStateOf<Pair<Celebrity, String?>?>(null) }
    val askMic = rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) { granted ->
        val p = pending
        pending = null
        if (granted && p != null) vm.startRecording(p.first, p.second)
        else if (!granted) Toast.makeText(ctx, "The mic is needed to record your take.", Toast.LENGTH_LONG).show()
    }
    fun record(c: Celebrity, week: String?) {
        if (ContextCompat.checkSelfPermission(ctx, Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED) {
            vm.startRecording(c, week)
        } else { pending = c to week; askMic.launch(Manifest.permission.RECORD_AUDIO) }
    }
    BackHandler(enabled = s.session == null && s.tab == Tab.CREATE && s.create.step > 1) { vm.createBack() }
    LaunchedEffect(s.toast) { s.toast?.let { Toast.makeText(ctx, it, Toast.LENGTH_LONG).show(); vm.clearToast() } }

    AppFrame(tab = s.tab, onTab = vm::selectTab, showTabs = s.session == null) {
        val session = s.session
        when {
            session != null -> RecordScreen(session, s.post, s.community,
                onStop = vm::stopEarly, onScoreIt = vm::scoreIt, onDoOver = vm::doOver, onClose = vm::closeSession, onRetry = vm::retry, onNext = vm::nextAfterResult,
                onPlay = vm::playMine, onConsent = vm::setConsent, onPost = vm::post)
            s.tab == Tab.PLAY -> PlayScreen(s.card, s.bankSize, onRecord = { s.card?.let { record(it, null) } }, onSkip = vm::nextCard)
            s.tab == Tab.CREATE -> CreateScreen(s.create, s.allCelebs, s.quotes, vm::createLockCeleb, vm::createLockQuote,
                vm::createChangeCeleb, vm::createChangeQuote, vm::createBack, onRecord = { vm.createCard()?.let { record(it, null) } })
            s.tab == Tab.WEEK -> WeekScreen(s.challenge) { c, w -> record(c, w) }
            else -> FeedScreen(s.feed, s.community, s.myUid, s.myVotes, s.reported, s.playingId,
                vm::playTake, vm::vote, vm::report)
        }
    }
}

/** Shared chrome: wordmark + PARODY chip on top, disclaimer + tab bar at the bottom of every screen. */
@Composable
fun AppFrame(tab: Tab, onTab: (Tab) -> Unit, showTabs: Boolean = true, content: @Composable () -> Unit) {
    Scaffold(
        containerColor = Brand.Bg,
        topBar = {
            Row(Modifier.fillMaxWidth().background(Brand.Bg).padding(top = 36.dp, start = 16.dp, end = 16.dp, bottom = 8.dp),
                verticalAlignment = Alignment.CenterVertically) {
                Wordmark()
                Spacer(Modifier.width(10.dp))
                ParodyChip()
            }
        },
        bottomBar = {
            Column {
                DisclaimerBar()
                if (showTabs) NavigationBar(containerColor = Brand.Card) {
                    val colors = NavigationBarItemDefaults.colors(selectedIconColor = Brand.White, selectedTextColor = Brand.White,
                        indicatorColor = Brand.Red, unselectedIconColor = Brand.Muted, unselectedTextColor = Brand.Muted)
                    NavigationBarItem(tab == Tab.PLAY, { onTab(Tab.PLAY) }, { Icon(Icons.Filled.Home, null) }, label = { Text("Play") }, colors = colors)
                    NavigationBarItem(tab == Tab.CREATE, { onTab(Tab.CREATE) }, { Icon(Icons.Filled.Add, null) }, label = { Text("Create") }, colors = colors)
                    NavigationBarItem(tab == Tab.WEEK, { onTab(Tab.WEEK) }, { Icon(Icons.Filled.DateRange, null) }, label = { Text("This week") }, colors = colors)
                    @Suppress("DEPRECATION")
                    NavigationBarItem(tab == Tab.FEED, { onTab(Tab.FEED) }, { Icon(Icons.Filled.List, null) }, label = { Text("Feed") }, colors = colors)
                }
            }
        },
    ) { pad -> Box(Modifier.fillMaxSize().padding(pad)) { content() } }
}
