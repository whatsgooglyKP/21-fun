package com.whatsgooglykp.twentyonefun.app.ui

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ColumnScope
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyRow
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.pager.HorizontalPager
import androidx.compose.foundation.pager.PagerState
import androidx.compose.foundation.pager.rememberPagerState
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Checkbox
import androidx.compose.material3.CheckboxDefaults
import androidx.compose.material3.FilterChip
import androidx.compose.material3.FilterChipDefaults
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.key
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.whatsgooglykp.twentyonefun.app.CreateState
import com.whatsgooglykp.twentyonefun.app.content.Celebrity
import com.whatsgooglykp.twentyonefun.app.content.CreateLogic
import com.whatsgooglykp.twentyonefun.app.content.CreateLogic.QuoteSort
import com.whatsgooglykp.twentyonefun.app.content.PoolQuote
import kotlinx.coroutines.launch
import kotlin.math.roundToInt

private val PickShape = RoundedCornerShape(20.dp)

/**
 * Create Your Own. Step 1: swipe through the celebrity roster (search + type filter) and lock one.
 * Step 2: swipe through the 100 presidential quotes (most recognized first) and lock one.
 * Step 3: record with the normal 3-2-1, Stop, Score It? / Do-Over flow, scored against that celebrity's voice profile and that quote.
 * The pagers are lazy (one page composed at a time), so the full celebrity list never means many heavy cards.
 */
@Composable
fun CreateScreen(
    create: CreateState,
    celebs: List<Celebrity>,
    quotes: List<PoolQuote>,
    onLockCeleb: (Celebrity) -> Unit,
    onLockQuote: (PoolQuote) -> Unit,
    onChangeCeleb: () -> Unit,
    onChangeQuote: () -> Unit,
    onBack: () -> Boolean,
    onRecord: () -> Unit,
) {
    Column(Modifier.fillMaxSize().padding(horizontal = 16.dp, vertical = 8.dp), verticalArrangement = Arrangement.spacedBy(10.dp),
        horizontalAlignment = Alignment.CenterHorizontally) {
        Text("Create Your Own", color = Brand.White, fontSize = 22.sp, fontWeight = FontWeight.Bold)
        StepBar(create.step)
        when (create.step) {
            1 -> CelebrityStep(celebs, create.celeb, onLockCeleb)
            2 -> QuoteStep(quotes, create.celeb, create.quote, onLockQuote, onChangeCeleb)
            else -> ReadyStep(create.celeb, create.quote, onRecord, onChangeCeleb, onChangeQuote)
        }
    }
}

@Composable
private fun StepBar(step: Int) {
    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
        listOf("1 Celebrity", "2 Text", "3 Record").forEachIndexed { i, label ->
            val on = step == i + 1
            Text(label, color = if (on) Brand.Bg else if (step > i + 1) Brand.Mint else Brand.Muted, fontSize = 13.sp, fontWeight = FontWeight.Bold,
                modifier = Modifier.clip(RoundedCornerShape(50)).background(if (on) Brand.Yellow else Brand.Card)
                    .border(1.dp, if (step > i + 1) Brand.Mint else Brand.Line, RoundedCornerShape(50)).padding(horizontal = 12.dp, vertical = 6.dp))
        }
    }
}

@Composable
private fun PickCardFrame(content: @Composable ColumnScope.() -> Unit) {
    Column(Modifier.fillMaxWidth().clip(PickShape).background(Brand.Card).border(1.dp, Brand.Line, PickShape).padding(18.dp),
        horizontalAlignment = Alignment.CenterHorizontally, verticalArrangement = Arrangement.spacedBy(8.dp)) { content() }
}

@Composable
private fun PagerNav(state: PagerState, count: Int, label: String, onPrev: () -> Unit, onNext: () -> Unit) {
    Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.CenterVertically) {
        OutlinedButton(onClick = onPrev, enabled = count > 1, modifier = Modifier.heightIn(min = 48.dp)) { Text("\u2039 Prev", color = Brand.Fg) }
        Text(if (count == 0) "" else "${state.currentPage + 1} of $count $label", color = Brand.Muted, fontSize = 13.sp)
        OutlinedButton(onClick = onNext, enabled = count > 1, modifier = Modifier.heightIn(min = 48.dp)) { Text("Next \u203A", color = Brand.Fg) }
    }
}

@Composable
private fun ColumnScope.CelebrityStep(all: List<Celebrity>, locked: Celebrity?, onLock: (Celebrity) -> Unit) {
    var query by remember { mutableStateOf("") }
    var cat by remember { mutableStateOf<String?>(null) }
    val cats = remember(all) { CreateLogic.categories(all) }
    val list = remember(all, query, cat) { CreateLogic.filterCelebs(all, query, cat) }
    val scope = rememberCoroutineScope()
    OutlinedTextField(query, { query = it }, singleLine = true, modifier = Modifier.fillMaxWidth(),
        placeholder = { Text("Search ${"%,d".format(all.size)} names", color = Brand.Muted) })
    LazyRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
        item { TypeChip("All", cat == null) { cat = null } }
        items(cats) { c -> TypeChip(c.replace('-', ' ').replaceFirstChar { it.uppercase() }, cat == c) { cat = if (cat == c) null else c } }
    }
    if (list.isEmpty()) {
        Text("No celebrity matches. Clear the search or the type filter.", color = Brand.Muted, modifier = Modifier.padding(top = 24.dp))
        return
    }
    key(query, cat) {
        val start = remember { locked?.let { l -> list.indexOfFirst { it.id == l.id } }?.takeIf { it >= 0 } ?: 0 }
        val pager = rememberPagerState(initialPage = start) { list.size }
        HorizontalPager(pager, Modifier.fillMaxWidth().weight(1f, fill = false), pageSpacing = 12.dp, key = { list[it].id }) { page ->
            val c = list[page]
            PickCardFrame {
                Text(c.name, color = Brand.White, fontSize = 26.sp, fontWeight = FontWeight.Bold, textAlign = TextAlign.Center)
                Text(listOfNotNull(c.category?.replace('-', ' ')?.replaceFirstChar { it.uppercase() }, c.era).joinToString(" · "),
                    color = Brand.Yellow, fontSize = 13.sp, fontWeight = FontWeight.SemiBold)
                if (c.styleRubric.summary.isNotBlank()) Text(c.styleRubric.summary, color = Brand.Fg, fontSize = 15.sp, textAlign = TextAlign.Center)
                Text("Voice: ${CreateLogic.paceWord(c)}", color = Brand.Muted, fontSize = 13.sp)
            }
        }
        PagerNav(pager, list.size, "celebrities",
            { scope.launch { pager.animateScrollToPage((pager.currentPage - 1 + list.size) % list.size) } },
            { scope.launch { pager.animateScrollToPage((pager.currentPage + 1) % list.size) } })
        LockButton("Lock in ${list[pager.currentPage.coerceIn(0, list.size - 1)].name}", true) { onLock(list[pager.currentPage.coerceIn(0, list.size - 1)]) }
        Text("Swipe left or right, or tap Prev and Next.", color = Brand.Muted, fontSize = 12.sp)
    }
}

@Composable
private fun TypeChip(label: String, selected: Boolean, onClick: () -> Unit) {
    FilterChip(selected, onClick, label = { Text(label, fontSize = 13.sp) },
        colors = FilterChipDefaults.filterChipColors(selectedContainerColor = Brand.Red, selectedLabelColor = Brand.White, labelColor = Brand.Fg))
}

@Composable
private fun ColumnScope.QuoteStep(all: List<PoolQuote>, celeb: Celebrity?, locked: PoolQuote?, onLock: (PoolQuote) -> Unit, onChangeCeleb: () -> Unit) {
    var query by remember { mutableStateOf("") }
    var fit by remember { mutableStateOf(true) }
    var sort by remember { mutableStateOf(QuoteSort.RANK) }
    val list = remember(all, query, fit, sort, celeb?.id) { CreateLogic.filterQuotes(all, query, if (fit) celeb else null, sort) }
    val scope = rememberCoroutineScope()
    Text("Voice: ${celeb?.name ?: "none"}", color = Brand.Mint, fontSize = 14.sp, fontWeight = FontWeight.Bold,
        modifier = Modifier.clip(RoundedCornerShape(50)).background(Brand.Card).border(1.dp, Brand.Mint, RoundedCornerShape(50)).padding(horizontal = 12.dp, vertical = 4.dp))
    var showFilters by remember { mutableStateOf(false) }
    androidx.compose.material3.TextButton(onClick = { showFilters = !showFilters }, modifier = Modifier.heightIn(min = 40.dp)) {
        Text(if (showFilters) "Hide search and filters \u25B4" else "Search and filters \u25BE", color = Brand.Yellow, fontSize = 14.sp)
    }
    if (showFilters) {
        OutlinedTextField(query, { query = it }, singleLine = true, modifier = Modifier.fillMaxWidth(),
            placeholder = { Text("Search by president or words", color = Brand.Muted) })
        Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
            Checkbox(fit, { fit = it }, colors = CheckboxDefaults.colors(checkedColor = Brand.Red))
            Text("Fits this voice (21 s)", color = Brand.Fg, fontSize = 13.sp, modifier = Modifier.weight(1f))
        }
        LazyRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            item { TypeChip("Most recognized", sort == QuoteSort.RANK) { sort = QuoteSort.RANK } }
            item { TypeChip("Shortest", sort == QuoteSort.SHORT) { sort = QuoteSort.SHORT } }
            item { TypeChip("Longest", sort == QuoteSort.LONG) { sort = QuoteSort.LONG } }
        }
    }
    if (list.isEmpty()) {
        Text("No quote matches. Clear the search or untick the fit filter.", color = Brand.Muted, modifier = Modifier.padding(top = 24.dp))
        OutlinedButton(onChangeCeleb) { Text("\u2190 Change celebrity", color = Brand.Fg) }
        return
    }
    key(query, fit, sort, celeb?.id) {
        val start = remember { locked?.let { l -> list.indexOfFirst { it.id == l.id } }?.takeIf { it >= 0 } ?: 0 }
        val pager = rememberPagerState(initialPage = start) { list.size }
        HorizontalPager(pager, Modifier.fillMaxWidth().weight(1f, fill = false), pageSpacing = 12.dp, key = { list[it].id }) { page ->
            val q = list[page]
            PickCardFrame {
                Text(q.rankLine, color = Brand.Bg, fontSize = 12.sp, fontWeight = FontWeight.ExtraBold,
                    modifier = Modifier.clip(RoundedCornerShape(50)).background(Brand.Yellow).padding(horizontal = 10.dp, vertical = 3.dp))
                Text("\u201C${q.text}\u201D", color = Brand.Fg, fontSize = 18.sp, lineHeight = 25.sp, fontWeight = FontWeight.Medium, textAlign = TextAlign.Center)
                Text("— ${q.attributionLine}", color = Brand.Muted, fontSize = 13.sp, textAlign = TextAlign.Center)
                celeb?.let { Text("About ${CreateLogic.secsFor(q, it).roundToInt()} s at ${it.name}\u2019s pace", color = Brand.Fg, fontSize = 12.sp, fontWeight = FontWeight.Bold) }
            }
        }
        PagerNav(pager, list.size, "quotes",
            { scope.launch { pager.animateScrollToPage((pager.currentPage - 1 + list.size) % list.size) } },
            { scope.launch { pager.animateScrollToPage((pager.currentPage + 1) % list.size) } })
        val cur = list[pager.currentPage.coerceIn(0, list.size - 1)]
        val fits = celeb == null || CreateLogic.secsFor(cur, celeb) <= CreateLogic.MAX_TAKE_S
        LockButton("Lock in this text", fits) { onLock(cur) }
        if (!fits) Text("Too long for this voice (21 s max). Pick a shorter line.", color = Brand.Red, fontSize = 12.sp)
        OutlinedButton(onChangeCeleb, modifier = Modifier.heightIn(min = 44.dp)) { Text("\u2190 Change celebrity", color = Brand.Fg) }
    }
}

@Composable
private fun ReadyStep(celeb: Celebrity?, quote: PoolQuote?, onRecord: () -> Unit, onChangeCeleb: () -> Unit, onChangeQuote: () -> Unit) {
    if (celeb == null || quote == null) { Text("Pick a celebrity and a text first.", color = Brand.Muted); return }
    Column(Modifier.fillMaxWidth().verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(10.dp),
        horizontalAlignment = Alignment.CenterHorizontally) {
        PickCardFrame {
            Text("Ready to record", color = Brand.Muted, fontSize = 12.sp)
            Text("As ${celeb.name}", color = Brand.White, fontSize = 24.sp, fontWeight = FontWeight.Bold, textAlign = TextAlign.Center)
            Text(quote.rankLine, color = Brand.Yellow, fontSize = 12.sp, fontWeight = FontWeight.ExtraBold)
            Text("\u201C${quote.text}\u201D", color = Brand.Fg, fontSize = 17.sp, lineHeight = 24.sp, textAlign = TextAlign.Center)
            Text("— ${quote.attributionLine}", color = Brand.Muted, fontSize = 13.sp, textAlign = TextAlign.Center)
            Text("About ${CreateLogic.secsFor(quote, celeb).roundToInt()} s at their pace", color = Brand.Fg, fontSize = 12.sp, fontWeight = FontWeight.Bold)
        }
        Button(onRecord, colors = ButtonDefaults.buttonColors(containerColor = Brand.Red), modifier = Modifier.fillMaxWidth().heightIn(min = 56.dp)) {
            Text("Record my impression", color = Brand.White, fontSize = 18.sp, fontWeight = FontWeight.Bold)
        }
        Text("3-2-1 countdown, 21 seconds max, a Stop button. Then choose Score It? or Do-Over.", color = Brand.Muted, fontSize = 12.sp, textAlign = TextAlign.Center)
        Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
            OutlinedButton(onChangeCeleb) { Text("Change celebrity", color = Brand.Fg) }
            OutlinedButton(onChangeQuote) { Text("Change text", color = Brand.Fg) }
        }
    }
}

@Composable
private fun LockButton(label: String, enabled: Boolean, onClick: () -> Unit) {
    Button(onClick, enabled = enabled, colors = ButtonDefaults.buttonColors(containerColor = Brand.Mint, contentColor = Brand.Bg, disabledContainerColor = Brand.Line),
        modifier = Modifier.fillMaxWidth().heightIn(min = 56.dp)) { Text(label, fontSize = 18.sp, fontWeight = FontWeight.Bold, maxLines = 1) }
}
