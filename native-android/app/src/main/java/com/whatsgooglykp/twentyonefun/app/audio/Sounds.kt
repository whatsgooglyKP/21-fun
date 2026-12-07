package com.whatsgooglykp.twentyonefun.app.audio

import android.content.Context
import android.media.AudioManager
import android.media.MediaPlayer
import android.media.ToneGenerator
import com.whatsgooglykp.twentyonefun.app.R
import java.io.File

/** Start beep + end buzzer (no speech: the line is never read aloud), and take playback. */
class Sounds(private val context: Context) {
    private var player: MediaPlayer? = null

    fun startBeep() {
        runCatching {
            val tg = ToneGenerator(AudioManager.STREAM_MUSIC, 80)
            tg.startTone(ToneGenerator.TONE_PROP_BEEP, 180)
            android.os.Handler(context.mainLooper).postDelayed({ tg.release() }, 400)
        }
    }

    fun buzzer() {
        runCatching { MediaPlayer.create(context, R.raw.buzzer)?.apply { setOnCompletionListener { it.release() }; start() } }
    }

    fun play(file: File, onDone: () -> Unit = {}) = play(file.absolutePath, onDone)

    fun play(pathOrUrl: String, onDone: () -> Unit = {}) {
        stop()
        player = MediaPlayer().apply {
            setDataSource(pathOrUrl)
            setOnPreparedListener { it.start() }
            setOnCompletionListener { onDone(); stop() }
            setOnErrorListener { _, _, _ -> onDone(); stop(); true }
            prepareAsync()
        }
    }

    fun stop() {
        player?.let { runCatching { it.stop() }; it.release() }
        player = null
    }
}
