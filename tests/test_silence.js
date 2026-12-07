const assert = require("assert");
const path = require("path");
const S = require(path.join(__dirname, "..", "app", "static", "silence.js"));

assert.strictEqual(S.SILENCE_AFTER_S, 2.5);
assert.strictEqual(S.MIN_SPEECH_S, 0.5);

assert.ok(Math.abs(S.rms([0.3, -0.3, 0.3, -0.3]) - 0.3) < 1e-9);
assert.strictEqual(S.rms([]), 0);
assert.strictEqual(S.median([3, 1, 2]), 2);
assert.strictEqual(S.median([1, 2, 3, 4]), 2.5);

// Silent room: threshold sits at the minimum, not at zero.
const quiet = S.thresholdFromAmbient([0, 0.001, 0.002, 0.001, 0]);
assert.ok(quiet >= S.MIN_THRESHOLD);

// Noisy room: threshold is a margin above the floor, not so high speech is impossible.
const noisy = S.thresholdFromAmbient([0.03, 0.032, 0.028, 0.031]);
assert.ok(noisy > 0.028);
assert.ok(noisy <= S.MAX_THRESHOLD);
assert.ok(noisy > S.thresholdFromAmbient([0.001, 0.001]));

// Empty / junk samples fall back to a default.
assert.strictEqual(S.thresholdFromAmbient([]), S.DEFAULT_THRESHOLD);

const dt = 0.1;
const d = new S.Detector({ threshold: 0.02, silenceAfterS: 2.5, minSpeechS: 0.5 });

// Quiet after the countdown does not start the timer.
for (let i = 0; i < 30; i++) assert.strictEqual(d.observe(0.005, dt), "wait");
assert.strictEqual(d.started, false);
assert.strictEqual(d.speechS, 0);

// A short blip under 0.5s is not enough.
for (let i = 0; i < 3; i++) assert.strictEqual(d.observe(0.05, dt), "speech");
assert.strictEqual(d.started, false);
assert.strictEqual(d.observe(0.001, dt), "wait");

// 0.5s of speech arms the detector.
for (let i = 0; i < 5; i++) d.observe(0.05, dt);
assert.strictEqual(d.started, true);
assert.strictEqual(d.observe(0.05, dt), "speech");

// Then 2.4s of quiet is a hold, 2.5s is a stop.
for (let i = 0; i < 24; i++) assert.strictEqual(d.observe(0.001, dt), "hold");
assert.strictEqual(d.observe(0.001, dt), "stop");

// Speech in the middle of the quiet window resets it.
const d2 = new S.Detector({ threshold: 0.02 });
for (let i = 0; i < 6; i++) d2.observe(0.05, dt);
for (let i = 0; i < 20; i++) d2.observe(0.001, dt);
assert.strictEqual(d2.observe(0.05, dt), "speech");
assert.ok(d2.silentS < 1e-9);
for (let i = 0; i < 24; i++) assert.strictEqual(d2.observe(0.001, dt), "hold");
assert.strictEqual(d2.observe(0.001, dt), "stop");

console.log("test_silence.js ok");
