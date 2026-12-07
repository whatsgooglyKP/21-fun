package com.whatsgooglykp.twentyonefun.app

import com.whatsgooglykp.twentyonefun.app.content.Bank
import com.whatsgooglykp.twentyonefun.app.content.ContentJson
import java.io.File

object TestData {
    val webRoot = File(System.getProperty("webRoot") ?: "../..")
    val bank: Bank by lazy { ContentJson.bank(File(webRoot, "app/content/celebrity_bank.json").readText()) }
    fun resource(name: String): ByteArray = TestData::class.java.classLoader!!.getResourceAsStream(name)!!.readBytes()
}
