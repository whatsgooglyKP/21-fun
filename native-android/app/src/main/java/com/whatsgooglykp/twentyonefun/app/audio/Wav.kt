package com.whatsgooglykp.twentyonefun.app.audio

import java.io.File
import java.nio.ByteBuffer
import java.nio.ByteOrder

/** 16-bit PCM mono WAV. 21 s at 16 kHz is ~672 KB, under the 1 MB Storage rule. */
object Wav {
    fun encode(pcm: ShortArray, sampleRate: Int = 16000): ByteArray {
        val dataLen = pcm.size * 2
        val bb = ByteBuffer.allocate(44 + dataLen).order(ByteOrder.LITTLE_ENDIAN)
        bb.put("RIFF".toByteArray()); bb.putInt(36 + dataLen); bb.put("WAVE".toByteArray())
        bb.put("fmt ".toByteArray()); bb.putInt(16); bb.putShort(1); bb.putShort(1)
        bb.putInt(sampleRate); bb.putInt(sampleRate * 2); bb.putShort(2); bb.putShort(16)
        bb.put("data".toByteArray()); bb.putInt(dataLen)
        for (s in pcm) bb.putShort(s)
        return bb.array()
    }

    fun write(file: File, pcm: ShortArray, sampleRate: Int = 16000) = file.writeBytes(encode(pcm, sampleRate))

    data class Decoded(val sampleRate: Int, val pcm: ShortArray)

    /** Reads PCM16 WAV (mono, or averages channels). Enough for our own files and test fixtures. */
    fun decode(bytes: ByteArray): Decoded {
        val bb = ByteBuffer.wrap(bytes).order(ByteOrder.LITTLE_ENDIAN)
        require(String(bytes, 0, 4) == "RIFF" && String(bytes, 8, 4) == "WAVE") { "not a WAV file" }
        var pos = 12
        var channels = 1
        var rate = 16000
        var bits = 16
        while (pos + 8 <= bytes.size) {
            val id = String(bytes, pos, 4)
            val len = bb.getInt(pos + 4)
            if (id == "fmt ") {
                channels = bb.getShort(pos + 10).toInt()
                rate = bb.getInt(pos + 12)
                bits = bb.getShort(pos + 22).toInt()
            } else if (id == "data") {
                require(bits == 16) { "only PCM16 supported" }
                val frames = minOf(len, bytes.size - pos - 8) / (2 * channels)
                val out = ShortArray(frames) { f ->
                    var acc = 0
                    for (c in 0 until channels) acc += bb.getShort(pos + 8 + (f * channels + c) * 2)
                    (acc / channels).toShort()
                }
                return Decoded(rate, out)
            }
            pos += 8 + len + (len and 1)
        }
        error("no data chunk")
    }

    fun concat(chunks: List<ShortArray>): ShortArray {
        val out = ShortArray(chunks.sumOf { it.size })
        var p = 0
        for (c in chunks) { c.copyInto(out, p); p += c.size }
        return out
    }
}
