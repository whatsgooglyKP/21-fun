package com.whatsgooglykp.twentyonefun.app.ui

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.SpanStyle
import androidx.compose.ui.text.buildAnnotatedString
import androidx.compose.ui.text.font.FontStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.withStyle
import androidx.compose.ui.unit.TextUnit
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.whatsgooglykp.twentyonefun.app.content.Attribution
import com.whatsgooglykp.twentyonefun.app.content.Karaoke

const val DISCLAIMER = "Parody. Not affiliated with or endorsed by anyone named."

/** "..2-1 fun": yellow countdown dots, red 2-1, white fun (same as the web logo). */
@Composable
fun Wordmark(size: TextUnit = 26.sp, modifier: Modifier = Modifier) {
    Text(
        buildAnnotatedString {
            withStyle(SpanStyle(color = Brand.Yellow)) { append("..") }
            withStyle(SpanStyle(color = Brand.Red)) { append("2-1") }
            withStyle(SpanStyle(color = Brand.White)) { append(" fun") }
        },
        fontSize = size, fontWeight = FontWeight.Black, modifier = modifier.semantics { contentDescription = "..2-1 fun" },
    )
}

@Composable
fun NamePill(name: String, modifier: Modifier = Modifier) {
    Box(modifier.clip(RoundedCornerShape(50)).background(Brand.Red).padding(horizontal = 16.dp, vertical = 6.dp)) {
        Text(name, color = Brand.White, fontWeight = FontWeight.ExtraBold, fontSize = 18.sp)
    }
}

@Composable
fun ParodyChip() {
    Box(Modifier.clip(RoundedCornerShape(6.dp)).border(1.dp, Brand.Yellow, RoundedCornerShape(6.dp))
        .padding(horizontal = 6.dp, vertical = 2.dp)) {
        Text("PARODY", color = Brand.Yellow, fontSize = 10.sp, fontWeight = FontWeight.Bold)
    }
}

@Composable
fun DisclaimerBar() {
    Text(DISCLAIMER, color = Brand.Muted, fontSize = 11.sp, textAlign = TextAlign.Center,
        modifier = Modifier.fillMaxWidth().background(Brand.Bg).padding(vertical = 4.dp, horizontal = 8.dp))
}

@Composable
fun AttributionText(a: Attribution, center: Boolean = false, modifier: Modifier = Modifier) {
    Column(modifier, horizontalAlignment = if (center) Alignment.CenterHorizontally else Alignment.Start) {
        Text("— ${a.line}", color = Brand.Fg, fontStyle = FontStyle.Italic, fontSize = 14.sp,
            textAlign = if (center) TextAlign.Center else TextAlign.Start)
        Text(a.detail, color = Brand.Muted, fontSize = 11.sp)
    }
}

/** The whole quote, with words lit up up to [currentIdx] (-1 = none yet, e.g. during the countdown). */
@Composable
fun KaraokeText(phrase: String, currentIdx: Int, fontSize: TextUnit = 26.sp, modifier: Modifier = Modifier) {
    val words = Karaoke.splitWords(phrase)
    Text(
        buildAnnotatedString {
            words.forEachIndexed { i, w ->
                when (Karaoke.wordState(i, currentIdx, words.size)) {
                    Karaoke.WordState.DONE -> withStyle(SpanStyle(color = Brand.Yellow)) { append(w) }
                    Karaoke.WordState.NOW -> withStyle(SpanStyle(color = Brand.White, fontWeight = FontWeight.ExtraBold,
                        background = Brand.Yellow.copy(alpha = 0.2f))) { append(w) }
                    Karaoke.WordState.WAIT -> withStyle(SpanStyle(color = Brand.Fg.copy(alpha = 0.6f))) { append(w) }
                }
                if (i < words.size - 1) append(" ")
            }
        },
        fontSize = fontSize, lineHeight = fontSize * 1.3f, fontWeight = FontWeight.SemiBold, textAlign = TextAlign.Center,
        modifier = modifier.semantics { contentDescription = phrase },
    )
}

@Composable
fun MeterBar(fraction: Float, color: Color = Brand.Red, modifier: Modifier = Modifier) {
    Box(modifier.fillMaxWidth().height(8.dp).clip(RoundedCornerShape(4.dp)).background(Brand.Line)) {
        Box(Modifier.fillMaxWidth(fraction.coerceIn(0f, 1f)).height(8.dp).background(color))
    }
}

@Composable
fun BreakdownRow(label: String, value10: Double) {
    Row(Modifier.fillMaxWidth().padding(vertical = 3.dp), verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(10.dp)) {
        Text(label, color = Brand.Fg, fontSize = 14.sp, modifier = Modifier.fillMaxWidth(0.28f))
        MeterBar((value10 / 10).toFloat(), if (value10 >= 7) Brand.Mint else if (value10 >= 4) Brand.Yellow else Brand.Red,
            Modifier.weight(1f))
        Text("%.1f".format(value10), color = Brand.Muted, fontSize = 13.sp)
    }
}
