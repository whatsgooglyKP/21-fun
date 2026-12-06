const assert = require("assert");
const path = require("path");
const k = require(path.join(__dirname, "..", "app", "static", "karaoke.js"));

assert.deepStrictEqual(k.splitWords("  Ask not what your country can do.  "),
  ["Ask", "not", "what", "your", "country", "can", "do."]);
assert.deepStrictEqual(k.splitWords(""), []);

assert.strictEqual(k.wordsPerSecond(), k.DEFAULT_WPS);
assert.strictEqual(k.wordsPerSecond(null), k.DEFAULT_WPS);
assert.ok(Math.abs(k.wordsPerSecond([2.6, 2.6]) - 2.6 / 1.3) < 1e-9);
// Midpoint of a profile range, converted from syllables/sec.
const freeman = k.wordsPerSecond([2.2, 3.6]);
assert.ok(Math.abs(freeman - ((2.2 + 3.6) / 2) / 1.3) < 1e-9);
assert.ok(freeman < k.DEFAULT_WPS); // slower speaker, slower guide

const words = k.splitWords("And so, my fellow Americans: ask not what your country can do for you. Ask what you can do for your country.");
assert.ok(words.length >= 20);
const dur = k.highlightDuration(words.length, [2.8, 4.2]);
assert.ok(dur > 0 && dur <= k.CAP_S);
assert.ok(dur < 21);

// Long line is capped so the guide finishes before 21s.
const longDur = k.highlightDuration(200, 2.6);
assert.strictEqual(longDur, k.CAP_S);

assert.strictEqual(k.currentWordIndex(-1, 8, 20), -1);
assert.strictEqual(k.currentWordIndex(0, 8, 20), 0);
assert.strictEqual(k.currentWordIndex(4, 8, 20), 10);
assert.strictEqual(k.currentWordIndex(8, 8, 20), 20);
assert.strictEqual(k.currentWordIndex(30, 8, 20), 20);

assert.strictEqual(k.wordClass(0, -1, 5), "wait");
assert.strictEqual(k.wordClass(4, -1, 5), "wait");
assert.strictEqual(k.wordClass(0, 0, 5), "now");
assert.strictEqual(k.wordClass(1, 0, 5), "wait");
assert.strictEqual(k.wordClass(0, 2, 5), "done");
assert.strictEqual(k.wordClass(2, 2, 5), "now");
assert.strictEqual(k.wordClass(3, 2, 5), "wait");
assert.strictEqual(k.wordClass(0, 5, 5), "done");
assert.strictEqual(k.wordClass(4, 5, 5), "done");

// Reset means every word is waiting again (Skip / Retry).
assert.strictEqual(k.wordClass(0, k.currentWordIndex(-1, 8, 20), 20), "wait");

console.log("ok 24 karaoke assertions");
