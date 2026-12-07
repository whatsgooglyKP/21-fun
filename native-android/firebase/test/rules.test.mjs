// Security rules tests against the local emulators (project demo-21fun; nothing real is touched).
// Run: npm run test:rules
import { test, before, after, beforeEach } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { initializeTestEnvironment, assertSucceeds, assertFails } from '@firebase/rules-unit-testing';
import { doc, setDoc, getDoc, updateDoc, deleteDoc, writeBatch, increment, serverTimestamp, collection, query, where, getDocs } from 'firebase/firestore';
import { ref, uploadBytes, getBytes } from 'firebase/storage';

let env;
const OWNER = 'alice', VOTER = 'bob', OTHER = 'carol';

before(async () => {
  env = await initializeTestEnvironment({
    projectId: 'demo-21fun',
    firestore: { rules: readFileSync(new URL('../firestore.rules', import.meta.url), 'utf8'), host: '127.0.0.1', port: 8085 },
    storage: { rules: readFileSync(new URL('../storage.rules', import.meta.url), 'utf8'), host: '127.0.0.1', port: 9199 },
  });
});
after(async () => { await env?.cleanup(); });
beforeEach(async () => { await env.clearFirestore(); });

const db = (uid) => (uid ? env.authenticatedContext(uid) : env.unauthenticatedContext()).firestore();
const st = (uid) => (uid ? env.authenticatedContext(uid) : env.unauthenticatedContext()).storage();

function newTake(uid, id, extra = {}) {
  return {
    uid, celebId: 'morgan-freeman', celebName: 'Morgan Freeman', weekId: '2026-W49',
    phraseText: 'Four score and seven years ago', attribution: 'Abraham Lincoln, Gettysburg Address, 1863',
    score: 72.5, breakdown: { pace: 8, energy: 7, pitch: 6, style_match: 7 }, durationS: 21,
    audioPath: `takes/${uid}/${id}.wav`, consent: true, parody: true,
    voteCount: 0, voteSum: 0, reportCount: 0, hidden: false, createdAt: serverTimestamp(), ...extra,
  };
}
async function seedTake(id = 't1', uid = OWNER, extra = {}) {
  await env.withSecurityRulesDisabled(async (ctx) => {
    await setDoc(doc(ctx.firestore(), 'takes', id), { ...newTake(uid, id), createdAt: new Date(), ...extra });
  });
}
function voteBatch(uid, id, rating, bump = rating) {
  const d = db(uid);
  const b = writeBatch(d);
  b.set(doc(d, 'takes', id, 'votes', uid), { uid, rating, createdAt: serverTimestamp() });
  b.update(doc(d, 'takes', id), { voteCount: increment(1), voteSum: increment(bump) });
  return b.commit();
}
function reportBatch(uid, id, nextCount, hidden) {
  const d = db(uid);
  const b = writeBatch(d);
  b.set(doc(d, 'takes', id, 'reports', uid), { uid, reason: 'Spam', createdAt: serverTimestamp() });
  b.update(doc(d, 'takes', id), { reportCount: nextCount, hidden });
  return b.commit();
}

test('signed-out users cannot read or write takes', async () => {
  await seedTake();
  await assertFails(getDoc(doc(db(null), 'takes', 't1')));
  await assertFails(setDoc(doc(db(null), 'takes', 'x'), newTake('nobody', 'x')));
});

test('a user can post their own take; not as someone else or with fake counters/consent', async () => {
  await assertSucceeds(setDoc(doc(db(OWNER), 'takes', 'a1'), newTake(OWNER, 'a1')));
  await assertFails(setDoc(doc(db(OWNER), 'takes', 'a2'), newTake(VOTER, 'a2')));
  await assertFails(setDoc(doc(db(OWNER), 'takes', 'a3'), newTake(OWNER, 'a3', { voteCount: 50, voteSum: 250 })));
  await assertFails(setDoc(doc(db(OWNER), 'takes', 'a4'), newTake(OWNER, 'a4', { consent: false })));
  await assertFails(setDoc(doc(db(OWNER), 'takes', 'a5'), newTake(OWNER, 'a5', { score: 150 })));
  await assertFails(setDoc(doc(db(OWNER), 'takes', 'a6'), newTake(OWNER, 'a6', { audioPath: 'takes/bob/a6.wav' })));
});

test('nobody can edit someone else\'s take content; owner can delete own take', async () => {
  await seedTake();
  await assertFails(updateDoc(doc(db(VOTER), 'takes', 't1'), { score: 100 }));
  await assertFails(updateDoc(doc(db(OWNER), 'takes', 't1'), { score: 100 }));
  await assertFails(deleteDoc(doc(db(VOTER), 'takes', 't1')));
  await assertSucceeds(deleteDoc(doc(db(OWNER), 'takes', 't1')));
});

test('one vote per user per take, 1-5, counters must match, no self-votes', async () => {
  await seedTake();
  await assertSucceeds(voteBatch(VOTER, 't1', 4));
  await assertFails(voteBatch(VOTER, 't1', 5));            // second vote by same user
  await assertFails(voteBatch(OWNER, 't1', 5));            // self-vote
  await assertFails(voteBatch(OTHER, 't1', 6));            // out of range
  await assertFails(voteBatch(OTHER, 't1', 3, 30));        // counter doesn't match rating
  await assertFails(setDoc(doc(db(OTHER), 'takes', 't1', 'votes', OTHER), { uid: OTHER, rating: 3, createdAt: serverTimestamp() })); // vote without bump
  await assertFails(updateDoc(doc(db(OTHER), 'takes', 't1'), { voteCount: increment(1), voteSum: increment(5) })); // bump without vote
  await assertSucceeds(voteBatch(OTHER, 't1', 2));
  let snap;
  await env.withSecurityRulesDisabled(async (ctx) => { snap = (await getDoc(doc(ctx.firestore(), 'takes', 't1'))).data(); });
  assert.equal(snap.voteCount, 2);
  assert.equal(snap.voteSum, 6);
});

test('votes cannot be changed or deleted, and only your own vote is readable', async () => {
  await seedTake();
  await voteBatch(VOTER, 't1', 4);
  await assertFails(updateDoc(doc(db(VOTER), 'takes', 't1', 'votes', VOTER), { rating: 5 }));
  await assertFails(deleteDoc(doc(db(VOTER), 'takes', 't1', 'votes', VOTER)));
  await assertSucceeds(getDoc(doc(db(VOTER), 'takes', 't1', 'votes', VOTER)));
  await assertFails(getDoc(doc(db(OTHER), 'takes', 't1', 'votes', VOTER)));
});

test('three reports auto-hide a take; hidden takes are invisible to others', async () => {
  await seedTake();
  await assertSucceeds(reportBatch('r1', 't1', 1, false));
  await assertFails(reportBatch('r1', 't1', 2, false));    // same reporter twice
  await assertSucceeds(reportBatch('r2', 't1', 2, false));
  await assertFails(reportBatch('r3', 't1', 3, false));    // 3rd report must hide
  await assertFails(reportBatch('r3', 't1', 2, true));     // count must go up by exactly 1
  await assertSucceeds(reportBatch('r3', 't1', 3, true));
  await assertFails(getDoc(doc(db(VOTER), 'takes', 't1')));
  await assertSucceeds(getDoc(doc(db(OWNER), 'takes', 't1'))); // owner still sees it
  await assertFails(voteBatch(VOTER, 't1', 5));               // no votes on hidden takes
  await assertSucceeds(getDocs(query(collection(db(VOTER), 'takes'), where('hidden', '==', false))));
  await assertFails(getDoc(doc(db(OWNER), 'takes', 't1', 'reports', 'r1'))); // reports are private
});

test('challenges are read-only for clients', async () => {
  await env.withSecurityRulesDisabled(async (ctx) => {
    await setDoc(doc(ctx.firestore(), 'challenges', '2026-W49'), { week_id: '2026-W49', title: 'Launch Week', starts: '2026-11-30', celebrities: [] });
  });
  await assertSucceeds(getDoc(doc(db(VOTER), 'challenges', '2026-W49')));
  await assertFails(setDoc(doc(db(VOTER), 'challenges', '2026-W50'), { title: 'mine' }));
  await assertFails(getDoc(doc(db(null), 'challenges', '2026-W49')));
});

test('storage: owner-only audio uploads under 1 MB with audio content types', async () => {
  const small = new Uint8Array(672_044);
  const big = new Uint8Array(1_100_000);
  await assertSucceeds(uploadBytes(ref(st(OWNER), 'takes/alice/t1.wav'), small, { contentType: 'audio/wav' }));
  await assertFails(uploadBytes(ref(st(OWNER), 'takes/alice/t2.wav'), big, { contentType: 'audio/wav' }));
  await assertFails(uploadBytes(ref(st(OWNER), 'takes/alice/t3.wav'), small, { contentType: 'text/plain' }));
  await assertFails(uploadBytes(ref(st(OWNER), 'takes/alice/t4.html'), small, { contentType: 'audio/wav' }));
  await assertFails(uploadBytes(ref(st(VOTER), 'takes/alice/t5.wav'), small, { contentType: 'audio/wav' }));
  await assertFails(uploadBytes(ref(st(null), 'takes/alice/t6.wav'), small, { contentType: 'audio/wav' }));
  await assertFails(uploadBytes(ref(st(OWNER), 'other/x.wav'), small, { contentType: 'audio/wav' }));
  await assertSucceeds(getBytes(ref(st(VOTER), 'takes/alice/t1.wav')));
  await assertFails(getBytes(ref(st(null), 'takes/alice/t1.wav')));
  await assertFails(uploadBytes(ref(st(OWNER), 'takes/alice/t1.wav'), small, { contentType: 'audio/wav' })); // no overwrite
});
