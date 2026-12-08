package com.whatsgooglykp.twentyonefun.app

import android.app.Application
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import com.whatsgooglykp.twentyonefun.app.audio.Recorder
import com.whatsgooglykp.twentyonefun.app.audio.SilenceDetector
import com.whatsgooglykp.twentyonefun.app.audio.Sounds
import com.whatsgooglykp.twentyonefun.app.audio.Wav
import com.whatsgooglykp.twentyonefun.app.community.Community
import com.whatsgooglykp.twentyonefun.app.community.CommunityStatus
import com.whatsgooglykp.twentyonefun.app.community.FirebaseCommunity
import com.whatsgooglykp.twentyonefun.app.community.NewTake
import com.whatsgooglykp.twentyonefun.app.community.TakeDoc
import com.whatsgooglykp.twentyonefun.app.content.Celebrity
import com.whatsgooglykp.twentyonefun.app.content.Challenge
import com.whatsgooglykp.twentyonefun.app.content.ContentJson
import com.whatsgooglykp.twentyonefun.app.content.ContentRepo
import com.whatsgooglykp.twentyonefun.app.content.CreateLogic
import com.whatsgooglykp.twentyonefun.app.content.PoolQuote
import com.whatsgooglykp.twentyonefun.app.scoring.FeatureExtractor
import com.whatsgooglykp.twentyonefun.app.scoring.ScoreReport
import com.whatsgooglykp.twentyonefun.app.scoring.Scoring
import com.whatsgooglykp.twentyonefun.app.scoring.ScoringConfig
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import java.io.File
import java.time.LocalDate

enum class Tab { PLAY, CREATE, WEEK, FEED }

enum class EndReason { STOP, SILENCE, MAX }

sealed interface RecordPhase {
    data class Countdown(val n: Int) : RecordPhase
    data class Recording(val elapsedS: Double, val level: Float, val wrappingUp: Boolean = false) : RecordPhase
    /** The take has ended (Stop, 2.5 s of quiet, or the 21 s cap). Nothing is scored until the player taps Score It?. */
    class Review(val pcm: ShortArray, val durationS: Double, val reason: EndReason) : RecordPhase
    data object Analyzing : RecordPhase
    data class Result(val report: ScoreReport, val file: File, val durationS: Double) : RecordPhase
    data object TooShort : RecordPhase
    data class Failed(val message: String) : RecordPhase
}

data class RecordSession(val celeb: Celebrity, val weekId: String?, val phase: RecordPhase)

data class PostState(val consent: Boolean = false, val posting: Boolean = false, val postedId: String? = null, val error: String? = null)

/** Create Your Own: step 1 pick a celebrity, step 2 pick a presidential quote, step 3 record. */
data class CreateState(val step: Int = 1, val celeb: Celebrity? = null, val quote: PoolQuote? = null)

data class UiState(
    val loading: Boolean = true,
    val tab: Tab = Tab.PLAY,
    val card: Celebrity? = null,
    val bankSize: Int = 0,
    val allCelebs: List<Celebrity> = emptyList(),
    val quotes: List<PoolQuote> = emptyList(),
    val create: CreateState = CreateState(),
    val challenge: Challenge? = null,
    val session: RecordSession? = null,
    val post: PostState = PostState(),
    val feed: List<TakeDoc> = emptyList(),
    val community: CommunityStatus = CommunityStatus.Disabled("Connecting..."),
    val myUid: String? = null,
    val myVotes: Map<String, Int> = emptyMap(),
    val reported: Set<String> = emptySet(),
    val playingId: String? = null,
    val toast: String? = null,
)

const val MAX_TAKE_SECONDS = 21.0
const val MIN_TAKE_SECONDS = 2.0

class AppViewModel(app: Application) : AndroidViewModel(app) {
    private val _state = MutableStateFlow(UiState())
    val state: StateFlow<UiState> = _state

    private val repo = ContentRepo(app.assets)
    private val sounds = Sounds(app)
    private val recorder = Recorder()
    private var deck: MutableList<Celebrity> = mutableListOf()
    private var bank: List<Celebrity> = emptyList()
    private var cfg: ScoringConfig = ScoringConfig.DEFAULT
    private var recordJob: Job? = null
    @Volatile private var endReason = EndReason.MAX
    private val community: Community = FirebaseCommunity.create(app)

    init {
        viewModelScope.launch {
            val (b, c, ch) = withContext(Dispatchers.IO) { Triple(repo.bank(), repo.scoring(), repo.challenges()) }
            val pool = withContext(Dispatchers.IO) { runCatching { repo.quotes() }.getOrDefault(emptyList()) }
            bank = b.celebrities
            cfg = c
            _state.update { it.copy(loading = false, bankSize = bank.size, allCelebs = bank, quotes = pool, challenge = ContentJson.pickChallenge(ch, LocalDate.now()),
                community = community.status) }
            nextCard()
            if (community.status is CommunityStatus.Ready) startCommunity(ch)
        }
    }

    private fun startCommunity(bundled: List<Challenge>) {
        viewModelScope.launch {
            runCatching { community.signIn() }.onSuccess { uid -> _state.update { it.copy(myUid = uid) } }
                .onFailure { e -> _state.update { it.copy(toast = "Community offline: ${e.message ?: "sign-in failed"}") } }
            val remote = community.challenges()
            if (remote.isNotEmpty()) ContentJson.pickChallenge(remote + bundled, LocalDate.now())?.let { ch ->
                _state.update { it.copy(challenge = ch) }
            }
        }
        viewModelScope.launch { community.feed().collect { list -> _state.update { it.copy(feed = list) } } }
    }

    // ---- Create Your Own ----
    fun createLockCeleb(c: Celebrity) = _state.update { st ->
        val keep = st.create.quote?.takeIf { CreateLogic.secsFor(it, c) <= CreateLogic.MAX_TAKE_S }   // a locked text that no longer fits this voice is dropped
        st.copy(create = CreateState(step = 2, celeb = c, quote = keep))
    }
    fun createLockQuote(q: PoolQuote) = _state.update { st ->
        val c = st.create.celeb ?: return@update st
        st.copy(create = CreateState(step = 3, celeb = c, quote = q))
    }
    fun createChangeCeleb() = _state.update { it.copy(create = it.create.copy(step = 1)) }
    fun createChangeQuote() = _state.update { st -> if (st.create.celeb == null) st else st.copy(create = st.create.copy(step = 2)) }
    /** Back: 3 to 2 to 1. Returns false when already on step 1 (the system Back then leaves the tab as usual). */
    fun createBack(): Boolean {
        val st = _state.value.create
        if (st.step <= 1) return false
        _state.update { it.copy(create = it.create.copy(step = st.step - 1)) }
        return true
    }
    /** Locked celebrity (voice profile) reading the locked quote, then the normal 3-2-1, Stop, Score It? / Do-Over flow. */
    fun createCard(): Celebrity? {
        val c = _state.value.create
        return if (c.celeb != null && c.quote != null) CreateLogic.withQuote(c.celeb, c.quote) else null
    }

    fun selectTab(t: Tab) = _state.update { it.copy(tab = t) }
    fun clearToast() = _state.update { it.copy(toast = null) }

    fun nextCard() {
        if (bank.isEmpty()) return
        if (deck.isEmpty()) deck = bank.shuffled().toMutableList()
        val prev = _state.value.card
        var c = deck.removeAt(deck.lastIndex)
        if (c.id == prev?.id && deck.isNotEmpty()) c = deck.removeAt(deck.lastIndex)
        _state.update { it.copy(card = c) }
    }

    /** Visual-only 3-2-1 (the line is never read aloud), start beep, 21 s capture, buzzer, then the Score It? / Do-Over screen. */
    fun startRecording(celeb: Celebrity, weekId: String?) {
        recordJob?.cancel()
        endReason = EndReason.MAX
        _state.update { it.copy(session = RecordSession(celeb, weekId, RecordPhase.Countdown(3)), post = PostState()) }
        recordJob = viewModelScope.launch {
            val ambient = try {
                recorder.collectAmbient(3.0) { _, elapsed ->
                    val n = when {
                        elapsed < 1.0 -> 3
                        elapsed < 2.0 -> 2
                        else -> 1
                    }
                    setPhase(RecordPhase.Countdown(n))
                }
            } catch (e: Exception) {
                setPhase(RecordPhase.Failed(e.message ?: "Microphone unavailable")); return@launch
            }
            val det = SilenceDetector(SilenceDetector.thresholdFromAmbient(ambient))
            sounds.startBeep()
            setPhase(RecordPhase.Recording(0.0, 0f))
            val pcm = try {
                recorder.record(MAX_TAKE_SECONDS) { peak, t, rms ->
                    val st = det.observe(rms, 0.05)
                    if (st == SilenceDetector.State.STOP) { endReason = EndReason.SILENCE; recorder.requestStop() }
                    setPhase(RecordPhase.Recording(t, peak, wrappingUp = det.showCue()))
                }
            } catch (e: Exception) {
                setPhase(RecordPhase.Failed(e.message ?: "Recording failed")); return@launch
            }
            sounds.buzzer()
            val capturedS = pcm.size / 16000.0
            if (capturedS < MIN_TAKE_SECONDS) {
                setPhase(RecordPhase.TooShort)
                return@launch
            }
            setPhase(RecordPhase.Review(pcm, capturedS, endReason))
        }
    }

    /** Score It?: scores the take that is waiting on the review screen. */
    fun scoreIt() {
        val s = _state.value.session ?: return
        val review = s.phase as? RecordPhase.Review ?: return
        recordJob?.cancel()
        recordJob = viewModelScope.launch {
            setPhase(RecordPhase.Analyzing)
            val ctx = getApplication<Application>()
            val (report, file, durationS) = withContext(Dispatchers.Default) {
                val trimmed = FeatureExtractor.trimTrailingSilence(review.pcm)
                val r = Scoring.score(FeatureExtractor.extract(FeatureExtractor.pcm16ToFloat(trimmed), cfg.maxTakeSeconds + 0.5),
                    s.celeb.phrase.text, s.celeb.deliveryProfile, cfg)
                val f = File(ctx.cacheDir, "take-latest.wav").also { Wav.write(it, trimmed) }
                Triple(r, f, trimmed.size / 16000.0)
            }
            setPhase(RecordPhase.Result(report, file, durationS))
        }
    }

    /** Do-Over: throw the take away and restart the 3-2-1 for the same line. */
    fun doOver() = retry()

    fun stopEarly() { endReason = EndReason.STOP; recorder.requestStop() }

    fun closeSession() {
        recordJob?.cancel(); recorder.requestStop(); sounds.stop()
        _state.update { it.copy(session = null, post = PostState()) }
    }

    fun retry() { _state.value.session?.let { startRecording(it.celeb, it.weekId) } }

    fun nextAfterResult() { closeSession(); nextCard() }

    fun playMine() { (_state.value.session?.phase as? RecordPhase.Result)?.let { sounds.play(it.file) } }

    fun setConsent(v: Boolean) = _state.update { it.copy(post = it.post.copy(consent = v)) }

    fun post() {
        val s = _state.value.session ?: return
        val res = s.phase as? RecordPhase.Result ?: return
        if (!_state.value.post.consent) return
        _state.update { it.copy(post = it.post.copy(posting = true, error = null)) }
        viewModelScope.launch {
            runCatching {
                community.post(NewTake(s.celeb.id, s.celeb.name, s.weekId, s.celeb.phrase.text, s.celeb.attribution.line,
                    res.report.total, res.report.breakdown, res.durationS, withContext(Dispatchers.IO) { res.file.readBytes() }))
            }.onSuccess { id -> _state.update { it.copy(post = it.post.copy(posting = false, postedId = id)) } }
                .onFailure { e -> _state.update { it.copy(post = it.post.copy(posting = false, error = e.message ?: "Couldn't post")) } }
        }
    }

    fun vote(take: TakeDoc, rating: Int) {
        if (_state.value.myVotes.containsKey(take.id)) return
        _state.update { it.copy(myVotes = it.myVotes + (take.id to rating)) }
        viewModelScope.launch {
            runCatching { community.vote(take, rating) }.onFailure { e ->
                _state.update { it.copy(myVotes = it.myVotes - take.id, toast = "Vote not counted (${e.message ?: "error"})") }
            }
        }
    }

    fun report(take: TakeDoc, reason: String) {
        if (take.id in _state.value.reported) return
        _state.update { it.copy(reported = it.reported + take.id) }
        viewModelScope.launch {
            runCatching { community.report(take, reason) }
                .onSuccess { _state.update { it.copy(toast = "Thanks. Takes with 3 reports are hidden automatically.") } }
                .onFailure { e -> _state.update { it.copy(reported = it.reported - take.id, toast = "Report failed (${e.message ?: "error"})") } }
        }
    }

    fun playTake(take: TakeDoc) {
        viewModelScope.launch {
            runCatching { community.audioUrl(take) }.onSuccess { url ->
                _state.update { it.copy(playingId = take.id) }
                sounds.play(url) { _state.update { st -> st.copy(playingId = null) } }
            }.onFailure { e -> _state.update { it.copy(toast = "Can't play (${e.message ?: "error"})") } }
        }
    }

    private fun setPhase(p: RecordPhase) = _state.update { st -> st.copy(session = st.session?.copy(phase = p)) }

    override fun onCleared() { sounds.stop(); recorder.requestStop() }
}
