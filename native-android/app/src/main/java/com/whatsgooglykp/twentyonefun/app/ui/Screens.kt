package com.whatsgooglykp.twentyonefun.app.ui

import androidx.compose.animation.core.Animatable
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.gestures.detectHorizontalDragGestures
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.offset
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.PlayArrow
import androidx.compose.material.icons.filled.Star
import androidx.compose.material.icons.filled.Warning
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Checkbox
import androidx.compose.material3.CheckboxDefaults
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.IntOffset
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.whatsgooglykp.twentyonefun.app.MAX_TAKE_SECONDS
import com.whatsgooglykp.twentyonefun.app.PostState
import com.whatsgooglykp.twentyonefun.app.EndReason
import com.whatsgooglykp.twentyonefun.app.RecordPhase
import com.whatsgooglykp.twentyonefun.app.RecordSession
import com.whatsgooglykp.twentyonefun.app.scoring.Completeness
import com.whatsgooglykp.twentyonefun.app.community.CommunityStatus
import com.whatsgooglykp.twentyonefun.app.community.REPORT_REASONS
import com.whatsgooglykp.twentyonefun.app.community.TakeDoc
import com.whatsgooglykp.twentyonefun.app.content.Celebrity
import com.whatsgooglykp.twentyonefun.app.content.Challenge
import kotlinx.coroutines.launch
import kotlin.math.roundToInt

private val CardShape = RoundedCornerShape(20.dp)

@Composable
fun CelebCardBody(celeb: Celebrity, modifier: Modifier = Modifier) {
    Column(modifier.fillMaxWidth().clip(CardShape).background(Brand.Card).border(1.dp, Brand.Line, CardShape).padding(20.dp),
        horizontalAlignment = Alignment.CenterHorizontally, verticalArrangement = Arrangement.spacedBy(14.dp)) {
        NamePill(celeb.name)
        Text("\u201C${celeb.phrase.text}\u201D", color = Brand.Fg, fontSize = 20.sp, lineHeight = 27.sp,
            textAlign = TextAlign.Center, fontWeight = FontWeight.Medium)
        AttributionText(celeb.attribution, center = true, rank = celeb.rankLine)
        if (celeb.styleRubric.summary.isNotBlank()) {
            Text("Do it like: ${celeb.styleRubric.summary}", color = Brand.Muted, fontSize = 13.sp, textAlign = TextAlign.Center)
        }
    }
}

@Composable
fun PlayScreen(card: Celebrity?, bankSize: Int, onRecord: () -> Unit, onSkip: () -> Unit) {
    val reduced = LocalReducedMotion.current
    val scope = rememberCoroutineScope()
    val offset = remember(card?.id) { Animatable(0f) }
    val threshold = with(LocalDensity.current) { 110.dp.toPx() }
    Column(Modifier.fillMaxSize().padding(16.dp), horizontalAlignment = Alignment.CenterHorizontally,
        verticalArrangement = Arrangement.spacedBy(14.dp)) {
        Text("21 seconds. One line. Your best impression.", color = Brand.Muted, fontSize = 14.sp)
        if (card == null) { Text("Loading the deck...", color = Brand.Fg); return@Column }
        Box(Modifier.weight(1f, fill = false)
            .offset { IntOffset(offset.value.roundToInt(), 0) }
            .graphicsLayer { rotationZ = if (reduced) 0f else offset.value / 45f }
            .pointerInput(card.id) {
                detectHorizontalDragGestures(
                    onDragEnd = {
                        val v = offset.value
                        when {
                            v > threshold -> onRecord()
                            v < -threshold -> onSkip()
                        }
                        scope.launch { if (reduced) offset.snapTo(0f) else offset.animateTo(0f) }
                    },
                    onHorizontalDrag = { ch, dx -> ch.consume(); scope.launch { offset.snapTo(offset.value + dx) } },
                )
            }) {
            Column(Modifier.verticalScroll(rememberScrollState())) { CelebCardBody(card) }
        }
        Row(horizontalArrangement = Arrangement.spacedBy(14.dp)) {
            OutlinedButton(onClick = onSkip, modifier = Modifier.heightIn(min = 52.dp)) {
                Text("\u2190 Skip", color = Brand.Fg, fontSize = 17.sp)
            }
            Button(onClick = onRecord, colors = ButtonDefaults.buttonColors(containerColor = Brand.Red),
                modifier = Modifier.heightIn(min = 52.dp)) {
                Text("Record \u2192", color = Brand.White, fontSize = 17.sp, fontWeight = FontWeight.Bold)
            }
        }
        Text("Swipe right to record, left to skip \u00B7 ${"%,d".format(bankSize)} celebrities", color = Brand.Muted, fontSize = 12.sp)
    }
}

@Composable
fun RecordScreen(
    session: RecordSession,
    post: PostState,
    community: CommunityStatus,
    onStop: () -> Unit,
    onScoreIt: () -> Unit,
    onDoOver: () -> Unit,
    onClose: () -> Unit,
    onRetry: () -> Unit,
    onNext: () -> Unit,
    onPlay: () -> Unit,
    onConsent: (Boolean) -> Unit,
    onPost: () -> Unit,
) {
    val celeb = session.celeb
    val recording = session.phase is RecordPhase.Recording || session.phase is RecordPhase.Review
    Column(Modifier.fillMaxSize().then(if (recording) Modifier else Modifier.verticalScroll(rememberScrollState())).padding(18.dp),
        horizontalAlignment = Alignment.CenterHorizontally, verticalArrangement = Arrangement.spacedBy(14.dp)) {
        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.CenterVertically) {
            NamePill(celeb.name)
            TextButton(onClick = onClose) { Text("Close", color = Brand.Muted) }
        }
        when (val p = session.phase) {
            is RecordPhase.Countdown -> {
                Text("${p.n}", color = Brand.Yellow, fontSize = 96.sp, fontWeight = FontWeight.Black)
                Text("Get ready. Recording starts after the beep.", color = Brand.Muted, fontSize = 14.sp)
                LineText(celeb.phrase.text)
                AttributionText(celeb.attribution, center = true, rank = celeb.rankLine)
            }
            is RecordPhase.Recording -> {
                Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    Box(Modifier.size(12.dp).clip(RoundedCornerShape(50)).background(Brand.Red))
                    Text("REC  %.1fs / %.0fs".format(p.elapsedS, MAX_TAKE_SECONDS), color = Brand.White, fontWeight = FontWeight.Bold)
                }
                MeterBar((p.elapsedS / MAX_TAKE_SECONDS).toFloat())
                MeterBar(p.level, Brand.Yellow, Modifier.padding(horizontal = 60.dp))
                LineText(celeb.phrase.text)
                AttributionText(celeb.attribution, center = true, rank = celeb.rankLine)
                if (p.wrappingUp) {
                    Text("Wrapping up…", color = Brand.Muted, fontSize = 14.sp, fontWeight = FontWeight.SemiBold)
                }
                Spacer(Modifier.weight(1f))
                Button(
                    onClick = onStop,
                    colors = ButtonDefaults.buttonColors(containerColor = Brand.Red),
                    modifier = Modifier.fillMaxWidth().heightIn(min = 56.dp),
                ) {
                    Text("Stop", color = Brand.White, fontSize = 20.sp, fontWeight = FontWeight.Bold)
                }
            }
            is RecordPhase.Review -> {
                val why = when (p.reason) {
                    EndReason.SILENCE -> "We heard you finish."
                    EndReason.MAX -> "That's the 21 second limit."
                    EndReason.STOP -> "You stopped the take."
                }
                Text("Score it?", color = Brand.White, fontSize = 26.sp, fontWeight = FontWeight.Bold)
                Text("$why (${p.durationS.roundToInt()} s)", color = Brand.Muted, fontSize = 14.sp)
                LineText(celeb.phrase.text)
                AttributionText(celeb.attribution, center = true, rank = celeb.rankLine)
                Spacer(Modifier.weight(1f))
                Button(
                    onClick = onScoreIt,
                    colors = ButtonDefaults.buttonColors(containerColor = Brand.ScoreGreen),
                    modifier = Modifier.fillMaxWidth().heightIn(min = 56.dp),
                ) { Text("Score It?", color = Brand.White, fontSize = 20.sp, fontWeight = FontWeight.Bold) }
                Button(
                    onClick = onDoOver,
                    colors = ButtonDefaults.buttonColors(containerColor = Brand.Red),
                    modifier = Modifier.fillMaxWidth().heightIn(min = 56.dp),
                ) { Text("Do-Over", color = Brand.White, fontSize = 20.sp, fontWeight = FontWeight.Bold) }
            }
            RecordPhase.Analyzing -> Text("Scoring on your phone...", color = Brand.Fg, fontSize = 20.sp)
            RecordPhase.TooShort -> {
                Text("Too short, try again", color = Brand.White, fontSize = 22.sp, fontWeight = FontWeight.Bold)
                Text("That take was under 2 seconds, so we didn't score it. Hit Retry and give it a little more.",
                    color = Brand.Muted, fontSize = 16.sp, textAlign = TextAlign.Center)
                Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                    Button(onClick = onRetry, colors = ButtonDefaults.buttonColors(containerColor = Brand.Red)) {
                        Text("Retry", color = Brand.White, fontWeight = FontWeight.Bold)
                    }
                    OutlinedButton(onClick = onClose) { Text("Skip", color = Brand.Fg) }
                }
            }
            is RecordPhase.Failed -> {
                Text(p.message, color = Brand.Red, fontSize = 16.sp, textAlign = TextAlign.Center)
                Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                    Button(onClick = onRetry, colors = ButtonDefaults.buttonColors(containerColor = Brand.Red)) {
                        Text("Retry", color = Brand.White)
                    }
                    OutlinedButton(onClick = onClose) { Text("Skip", color = Brand.Fg) }
                }
            }
            is RecordPhase.Result -> ResultView(p, post, community, onRetry, onNext, onPlay, onConsent, onPost)
        }
    }
}

@Composable
private fun ResultView(
    r: RecordPhase.Result, post: PostState, community: CommunityStatus, onRetry: () -> Unit, onNext: () -> Unit,
    onPlay: () -> Unit, onConsent: (Boolean) -> Unit, onPost: () -> Unit,
) {
    val rep = r.report
    Text("${rep.total.roundToInt()}", color = Brand.Yellow, fontSize = 84.sp, fontWeight = FontWeight.Black)
    Text("out of 100 \u00B7 AI score (beta, uncalibrated)", color = Brand.Muted, fontSize = 13.sp)
    Column(Modifier.fillMaxWidth().clip(RoundedCornerShape(12.dp)).background(Brand.Card).padding(12.dp)) {
        BreakdownRow("Pace", rep.breakdown["pace"] ?: 0.0)
        BreakdownRow("Energy", rep.breakdown["energy"] ?: 0.0)
        BreakdownRow("Pitch", rep.breakdown["pitch"] ?: 0.0)
        BreakdownRow("Style", rep.breakdown["style_match"] ?: 0.0)
        CompletenessRow(rep.completeness)
        Spacer(Modifier.height(6.dp))
        Text(rep.components.entries.joinToString("  \u00B7  ") { (k, c) -> "${label(k)} ${c.points.roundToInt()}/${c.weight.roundToInt()}" },
            color = Brand.Muted, fontSize = 12.sp)
        rep.notes.forEach { Text(it, color = Brand.Muted, fontSize = 11.sp) }
    }
    Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
        OutlinedButton(onClick = onPlay) { Icon(Icons.Filled.PlayArrow, null, tint = Brand.Fg); Text(" Hear it", color = Brand.Fg) }
        OutlinedButton(onClick = onRetry) { Text("Try again", color = Brand.Fg) }
        Button(onClick = onNext, colors = ButtonDefaults.buttonColors(containerColor = Brand.Line)) { Text("Next card", color = Brand.White) }
    }
    Column(Modifier.fillMaxWidth().clip(RoundedCornerShape(12.dp)).border(1.dp, Brand.Line, RoundedCornerShape(12.dp)).padding(12.dp)) {
        when {
            post.postedId != null -> Text("Posted! Find it in the Feed tab.", color = Brand.Mint, fontWeight = FontWeight.Bold)
            community is CommunityStatus.Disabled -> Text("Posting is off: ${community.reason}", color = Brand.Muted, fontSize = 13.sp)
            else -> {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Checkbox(post.consent, onConsent, colors = CheckboxDefaults.colors(checkedColor = Brand.Red))
                    Text("This is my own voice doing a parody impression, and I agree to post it publicly for votes.",
                        color = Brand.Fg, fontSize = 13.sp)
                }
                Button(onClick = onPost, enabled = post.consent && !post.posting,
                    colors = ButtonDefaults.buttonColors(containerColor = Brand.Red), modifier = Modifier.fillMaxWidth()) {
                    Text(if (post.posting) "Posting..." else "Post to the feed", color = Brand.White, fontWeight = FontWeight.Bold)
                }
                post.error?.let { Text(it, color = Brand.Red, fontSize = 12.sp) }
            }
        }
    }
}

@Composable
private fun CompletenessRow(c: Completeness) {
    val f = c.factor
    Row(Modifier.fillMaxWidth().padding(vertical = 3.dp), verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(10.dp)) {
        Text("Complete", color = Brand.Fg, fontSize = 14.sp, modifier = Modifier.fillMaxWidth(0.28f))
        MeterBar(f.toFloat(), if (f >= 0.9) Brand.Mint else if (f >= 0.4) Brand.Yellow else Brand.Red, Modifier.weight(1f))
        Text("\u00D7%.2f".format(f), color = Brand.Muted, fontSize = 13.sp)
    }
    c.message?.let { Text(it, color = Brand.Red, fontSize = 13.sp, fontWeight = FontWeight.Bold) }
}

private fun label(k: String) = when (k) {
    "delivery_profile" -> "Delivery"; "style" -> "Style"; "commitment" -> "Commitment"; else -> k
}

@Composable
fun WeekScreen(challenge: Challenge?, onRecord: (Celebrity, String) -> Unit) {
    LazyColumn(Modifier.fillMaxSize().padding(horizontal = 16.dp), verticalArrangement = Arrangement.spacedBy(14.dp)) {
        item {
            Spacer(Modifier.height(8.dp))
            if (challenge == null) { Text("No weekly challenge yet.", color = Brand.Fg); return@item }
            Text("This week: ${challenge.title}", color = Brand.White, fontSize = 22.sp, fontWeight = FontWeight.Bold)
            Text("${challenge.weekId} \u00B7 ${challenge.starts} to ${challenge.ends ?: "?"} \u00B7 3 celebrities, same line for everyone",
                color = Brand.Muted, fontSize = 13.sp)
        }
        if (challenge != null) items(challenge.celebrities, key = { it.id }) { c ->
            Column(horizontalAlignment = Alignment.CenterHorizontally) {
                CelebCardBody(c)
                Button(onClick = { onRecord(c, challenge.weekId) }, colors = ButtonDefaults.buttonColors(containerColor = Brand.Red),
                    modifier = Modifier.padding(top = 8.dp)) { Text("Record ${c.name.substringBefore(' ')}", color = Brand.White) }
            }
        }
        item { Spacer(Modifier.height(12.dp)) }
    }
}

@Composable
fun FeedScreen(
    feed: List<TakeDoc>, status: CommunityStatus, myUid: String?, myVotes: Map<String, Int>, reported: Set<String>,
    playingId: String?, onPlay: (TakeDoc) -> Unit, onVote: (TakeDoc, Int) -> Unit, onReport: (TakeDoc, String) -> Unit,
) {
    var reporting by remember { mutableStateOf<TakeDoc?>(null) }
    LazyColumn(Modifier.fillMaxSize().padding(horizontal = 16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
        item {
            Spacer(Modifier.height(8.dp))
            Text("Community feed", color = Brand.White, fontSize = 22.sp, fontWeight = FontWeight.Bold)
            Text("Rate takes 1-5 stars (one vote per take). 3 reports hide a take automatically.", color = Brand.Muted, fontSize = 13.sp)
        }
        if (status is CommunityStatus.Disabled) item { Text(status.reason, color = Brand.Muted) }
        else if (feed.isEmpty()) item { Text("No takes yet. Be the first!", color = Brand.Fg) }
        items(feed, key = { it.id }) { t ->
            Column(Modifier.fillMaxWidth().clip(RoundedCornerShape(14.dp)).background(Brand.Card).padding(12.dp),
                verticalArrangement = Arrangement.spacedBy(6.dp)) {
                Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    NamePill(t.celebName)
                    Spacer(Modifier.weight(1f))
                    Text("AI ${t.score.roundToInt()}", color = Brand.Yellow, fontWeight = FontWeight.Bold)
                }
                Text("\u201C${t.phraseText}\u201D", color = Brand.Fg, fontSize = 14.sp, maxLines = 3)
                if (t.attribution.isNotBlank()) Text("— ${t.attribution}", color = Brand.Muted, fontSize = 12.sp)
                Row(verticalAlignment = Alignment.CenterVertically) {
                    IconButton(onClick = { onPlay(t) }) {
                        Icon(Icons.Filled.PlayArrow, "Play take", tint = if (playingId == t.id) Brand.Yellow else Brand.Fg)
                    }
                    val mine = myVotes[t.id]
                    val own = t.uid == myUid
                    (1..5).forEach { n ->
                        IconButton(onClick = { onVote(t, n) }, enabled = mine == null && !own, modifier = Modifier.size(36.dp)) {
                            Icon(Icons.Filled.Star, "$n stars", tint = if (mine != null && n <= mine) Brand.Yellow else Brand.Line)
                        }
                    }
                    Spacer(Modifier.weight(1f))
                    Text(t.avgRating?.let { "%.1f\u2605 (%d)".format(it, t.voteCount) } ?: "no votes", color = Brand.Muted, fontSize = 12.sp)
                    IconButton(onClick = { reporting = t }, enabled = t.id !in reported && !own) {
                        Icon(Icons.Filled.Warning, "Report", tint = if (t.id in reported) Brand.Red else Brand.Muted)
                    }
                }
                Text("Parody impression by a fan. Not the real ${t.celebName}.", color = Brand.Muted, fontSize = 10.sp)
            }
        }
        item { Spacer(Modifier.height(12.dp)) }
    }
    reporting?.let { t ->
        AlertDialog(onDismissRequest = { reporting = null }, title = { Text("Report this take?") },
            text = {
                Column { REPORT_REASONS.forEach { r ->
                    TextButton(onClick = { onReport(t, r); reporting = null }) { Text(r) }
                } }
            },
            confirmButton = {}, dismissButton = { TextButton(onClick = { reporting = null }) { Text("Cancel") } })
    }
}
