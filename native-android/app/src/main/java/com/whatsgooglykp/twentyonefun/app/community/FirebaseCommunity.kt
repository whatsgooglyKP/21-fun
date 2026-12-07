package com.whatsgooglykp.twentyonefun.app.community

import android.content.Context
import android.util.Log
import com.google.firebase.FirebaseApp
import com.google.firebase.FirebaseOptions
import com.google.firebase.Timestamp
import com.google.firebase.auth.FirebaseAuth
import com.google.firebase.firestore.DocumentSnapshot
import com.google.firebase.firestore.FieldValue
import com.google.firebase.firestore.FirebaseFirestore
import com.google.firebase.firestore.Query
import com.google.firebase.storage.FirebaseStorage
import com.google.firebase.storage.StorageMetadata
import com.whatsgooglykp.twentyonefun.app.BuildConfig
import com.whatsgooglykp.twentyonefun.app.content.Challenge
import com.whatsgooglykp.twentyonefun.app.content.Celebrity
import com.whatsgooglykp.twentyonefun.app.content.DeliveryProfile
import com.whatsgooglykp.twentyonefun.app.content.Phrase
import kotlinx.coroutines.channels.awaitClose
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.callbackFlow
import kotlinx.coroutines.tasks.await

/**
 * Firestore layout (see firebase/firestore.rules):
 *   takes/{takeId}                   one posted take (owner-written, counters bumped by voters/reporters)
 *   takes/{takeId}/votes/{uid}       one vote per user per take (1-5)
 *   takes/{takeId}/reports/{uid}     one report per user per take; 3 reports => hidden
 *   challenges/{weekId}              read-only weekly challenge (same shape as challenges/WEEK.json)
 * Storage: takes/{uid}/{takeId}.wav  (audio/wav, < 1 MB)
 */
class FirebaseCommunity private constructor(
    private val auth: FirebaseAuth,
    private val db: FirebaseFirestore,
    private val storage: FirebaseStorage,
) : Community {
    override val status: CommunityStatus = CommunityStatus.Ready
    override val myUid: String? get() = auth.currentUser?.uid

    override suspend fun signIn(): String? = auth.currentUser?.uid ?: auth.signInAnonymously().await().user?.uid

    override suspend fun post(take: NewTake): String {
        val uid = signIn() ?: error("Sign-in failed")
        require(take.wavBytes.size < MAX_AUDIO_BYTES) { "Take is too large to upload" }
        val ref = db.collection("takes").document()
        val audioPath = "takes/$uid/${ref.id}.wav"
        storage.reference.child(audioPath)
            .putBytes(take.wavBytes, StorageMetadata.Builder().setContentType("audio/wav").build()).await()
        ref.set(
            mapOf(
                "uid" to uid, "celebId" to take.celebId, "celebName" to take.celebName, "weekId" to take.weekId,
                "phraseText" to take.phraseText, "attribution" to take.attribution, "score" to take.score,
                "breakdown" to take.breakdown, "durationS" to take.durationS, "audioPath" to audioPath,
                "consent" to true, "parody" to true, "voteCount" to 0L, "voteSum" to 0L, "reportCount" to 0L,
                "hidden" to false, "createdAt" to FieldValue.serverTimestamp(),
            ),
        ).await()
        return ref.id
    }

    override fun feed(limit: Long): Flow<List<TakeDoc>> = callbackFlow {
        signIn()
        val reg = db.collection("takes").whereEqualTo("hidden", false)
            .orderBy("createdAt", Query.Direction.DESCENDING).limit(limit)
            .addSnapshotListener { snap, err ->
                if (err != null) { Log.w(TAG, "feed failed", err); trySend(emptyList()); return@addSnapshotListener }
                trySend(snap?.documents?.mapNotNull(::toTake) ?: emptyList())
            }
        awaitClose { reg.remove() }
    }

    override suspend fun vote(take: TakeDoc, rating: Int) {
        require(rating in 1..5)
        val uid = signIn() ?: error("Sign-in failed")
        val takeRef = db.collection("takes").document(take.id)
        db.batch()
            .set(takeRef.collection("votes").document(uid),
                mapOf("uid" to uid, "rating" to rating.toLong(), "createdAt" to FieldValue.serverTimestamp()))
            .update(takeRef, mapOf("voteCount" to FieldValue.increment(1), "voteSum" to FieldValue.increment(rating.toLong())))
            .commit().await()
    }

    override suspend fun report(take: TakeDoc, reason: String) {
        val uid = signIn() ?: error("Sign-in failed")
        val takeRef = db.collection("takes").document(take.id)
        db.runTransaction { tx ->
            val cur = tx.get(takeRef)
            val next = (cur.getLong("reportCount") ?: 0L) + 1
            tx.set(takeRef.collection("reports").document(uid),
                mapOf("uid" to uid, "reason" to reason.take(200), "createdAt" to FieldValue.serverTimestamp()))
            tx.update(takeRef, mapOf("reportCount" to next,
                "hidden" to ((cur.getBoolean("hidden") ?: false) || next >= REPORTS_TO_AUTO_HIDE)))
        }.await()
    }

    override suspend fun audioUrl(take: TakeDoc): String =
        storage.reference.child(take.audioPath).downloadUrl.await().toString()

    @Suppress("UNCHECKED_CAST")
    override suspend fun challenges(): List<Challenge> = runCatching {
        signIn()
        db.collection("challenges").get().await().documents.mapNotNull { d ->
            val celebs = (d.get("celebrities") as? List<Map<String, Any?>>)?.mapNotNull(::toCeleb) ?: return@mapNotNull null
            Challenge(d.getString("week_id") ?: d.id, d.getString("title") ?: d.id, d.getString("starts") ?: return@mapNotNull null,
                d.getString("ends"), celebs)
        }
    }.getOrElse { Log.w(TAG, "challenges failed", it); emptyList() }

    private fun toTake(d: DocumentSnapshot): TakeDoc? = runCatching {
        TakeDoc(
            id = d.id, uid = d.getString("uid")!!, celebId = d.getString("celebId") ?: "",
            celebName = d.getString("celebName") ?: "", weekId = d.getString("weekId"),
            phraseText = d.getString("phraseText") ?: "", attribution = d.getString("attribution") ?: "",
            score = d.getDouble("score") ?: 0.0, audioPath = d.getString("audioPath") ?: "",
            voteCount = d.getLong("voteCount") ?: 0, voteSum = d.getLong("voteSum") ?: 0,
            reportCount = d.getLong("reportCount") ?: 0, hidden = d.getBoolean("hidden") ?: false,
            createdAtMs = (d.get("createdAt") as? Timestamp)?.toDate()?.time,
        )
    }.getOrNull()

    @Suppress("UNCHECKED_CAST")
    private fun toCeleb(m: Map<String, Any?>): Celebrity? = runCatching {
        val ph = m["phrase"] as Map<String, Any?>
        val dp = m["delivery_profile"] as Map<String, List<Number>>
        fun r(k: String) = dp.getValue(k).map { it.toDouble() }
        Celebrity(
            id = m["id"] as String, name = m["name"] as String,
            phrase = Phrase(ph["text"] as String, ph["source"] as? String ?: "", ph["source_url"] as? String),
            deliveryProfile = DeliveryProfile(r("rate_sps"), r("pitch_var_st"), r("pause_ratio"), r("energy_var_db")),
        )
    }.getOrNull()

    companion object {
        private const val TAG = "21fun"
        const val MAX_AUDIO_BYTES = 1024 * 1024
        const val DEMO_PROJECT = "demo-21fun"

        /**
         * Debug: always the local emulator suite (project demo-21fun, no real Google project).
         * Release: the real project from google-services.json, or offline if there is none.
         */
        fun create(context: Context): Community {
            return try {
                if (BuildConfig.USE_EMULATOR) {
                    val app = FirebaseApp.getApps(context).firstOrNull() ?: FirebaseApp.initializeApp(
                        context,
                        FirebaseOptions.Builder().setProjectId(DEMO_PROJECT)
                            .setApplicationId("1:000000000000:android:0000000000000000")
                            .setApiKey("demo-not-a-real-key").setStorageBucket("$DEMO_PROJECT.appspot.com").build(),
                    )
                    val host = BuildConfig.EMULATOR_HOST
                    val auth = FirebaseAuth.getInstance(app).apply { useEmulator(host, 9099) }
                    val db = FirebaseFirestore.getInstance(app).apply { useEmulator(host, 8085) }
                    val st = FirebaseStorage.getInstance(app).apply { useEmulator(host, 9199) }
                    FirebaseCommunity(auth, db, st)
                } else {
                    val app = FirebaseApp.getApps(context).firstOrNull()
                        ?: return OfflineCommunity("Community features aren't connected in this build yet. Scoring still works on your phone.")
                    FirebaseCommunity(FirebaseAuth.getInstance(app), FirebaseFirestore.getInstance(app), FirebaseStorage.getInstance(app))
                }
            } catch (t: Throwable) {
                Log.w(TAG, "Firebase unavailable", t)
                OfflineCommunity("Couldn't reach the community service.")
            }
        }
    }
}
