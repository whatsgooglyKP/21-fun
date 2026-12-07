package com.whatsgooglykp.twentyonefun.app.community

import com.whatsgooglykp.twentyonefun.app.content.Challenge
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.flowOf

/** A posted take as stored in Firestore `takes/{takeId}`. */
data class TakeDoc(
    val id: String,
    val uid: String,
    val celebId: String,
    val celebName: String,
    val weekId: String?,
    val phraseText: String,
    val attribution: String,
    val score: Double,
    val audioPath: String,
    val voteCount: Long,
    val voteSum: Long,
    val reportCount: Long,
    val hidden: Boolean,
    val createdAtMs: Long?,
) {
    val avgRating: Double? get() = if (voteCount > 0) voteSum.toDouble() / voteCount else null
}

data class NewTake(
    val celebId: String,
    val celebName: String,
    val weekId: String?,
    val phraseText: String,
    val attribution: String,
    val score: Double,
    val breakdown: Map<String, Double>,
    val durationS: Double,
    val wavBytes: ByteArray,
)

sealed interface CommunityStatus {
    data object Ready : CommunityStatus
    data class Disabled(val reason: String) : CommunityStatus
}

interface Community {
    val status: CommunityStatus
    val myUid: String?
    suspend fun signIn(): String?
    suspend fun post(take: NewTake): String
    fun feed(limit: Long = 50): Flow<List<TakeDoc>>
    suspend fun vote(take: TakeDoc, rating: Int)
    suspend fun report(take: TakeDoc, reason: String)
    suspend fun audioUrl(take: TakeDoc): String
    suspend fun challenges(): List<Challenge>
}

/** Used when no Firebase project is configured (release build without google-services.json). */
class OfflineCommunity(reason: String) : Community {
    override val status = CommunityStatus.Disabled(reason)
    override val myUid: String? = null
    override suspend fun signIn(): String? = null
    override suspend fun post(take: NewTake): String = error((status as CommunityStatus.Disabled).reason)
    override fun feed(limit: Long): Flow<List<TakeDoc>> = flowOf(emptyList())
    override suspend fun vote(take: TakeDoc, rating: Int) = error(status.reason)
    override suspend fun report(take: TakeDoc, reason: String) = error(status.reason)
    override suspend fun audioUrl(take: TakeDoc): String = error(status.reason)
    override suspend fun challenges(): List<Challenge> = emptyList()
}

const val REPORTS_TO_AUTO_HIDE = 3
val REPORT_REASONS = listOf("Offensive or hateful", "Not a parody / impersonation", "Spam", "Something else")
