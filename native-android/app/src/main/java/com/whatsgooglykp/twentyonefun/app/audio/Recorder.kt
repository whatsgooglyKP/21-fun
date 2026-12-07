package com.whatsgooglykp.twentyonefun.app.audio

import android.annotation.SuppressLint
import android.media.AudioFormat
import android.media.AudioRecord
import android.media.MediaRecorder
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.isActive
import kotlinx.coroutines.withContext
import kotlin.coroutines.coroutineContext
import kotlin.math.abs

/** Captures up to [maxSeconds] of 16 kHz mono PCM. Caller must hold RECORD_AUDIO. */
class Recorder(private val sampleRate: Int = 16000) {
    @Volatile private var stopRequested = false

    fun requestStop() { stopRequested = true }

    @SuppressLint("MissingPermission")
    suspend fun record(maxSeconds: Double, onLevel: (Float, Double) -> Unit = { _, _ -> }): ShortArray =
        withContext(Dispatchers.IO) {
            stopRequested = false
            val minBuf = AudioRecord.getMinBufferSize(sampleRate, AudioFormat.CHANNEL_IN_MONO, AudioFormat.ENCODING_PCM_16BIT)
            val rec = AudioRecord(MediaRecorder.AudioSource.MIC, sampleRate, AudioFormat.CHANNEL_IN_MONO,
                AudioFormat.ENCODING_PCM_16BIT, maxOf(minBuf, sampleRate / 5 * 2))
            check(rec.state == AudioRecord.STATE_INITIALIZED) { "Microphone unavailable" }
            val total = (maxSeconds * sampleRate).toInt()
            val out = ShortArray(total)
            val chunk = ShortArray(sampleRate / 20) // 50 ms
            var n = 0
            try {
                rec.startRecording()
                while (n < total && !stopRequested && coroutineContext.isActive) {
                    val r = rec.read(chunk, 0, minOf(chunk.size, total - n))
                    if (r <= 0) break
                    chunk.copyInto(out, n, 0, r)
                    n += r
                    var peak = 0
                    for (i in 0 until r) peak = maxOf(peak, abs(chunk[i].toInt()))
                    onLevel(peak / 32768f, n.toDouble() / sampleRate)
                }
            } finally {
                runCatching { rec.stop() }
                rec.release()
            }
            out.copyOf(n)
        }
}
