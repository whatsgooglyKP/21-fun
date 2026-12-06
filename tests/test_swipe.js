const assert = require("assert");
const path = require("path");
const swipe = require(path.join(__dirname, "..", "app", "static", "swipe.js"));

assert.strictEqual(swipe.swipeDecision(-80, 0, 200), "skip");
assert.strictEqual(swipe.swipeDecision(80, 0, 200), "record"); // 28% of 200 = 56, 80 > 56
assert.strictEqual(swipe.swipeDecision(40, 0, 200), null);     // below threshold
assert.strictEqual(swipe.swipeDecision(-200, 400, 300), null); // mostly vertical
assert.strictEqual(swipe.swipeDecision(0, 0, 300), null);

const left = swipe.tiltStyle(-80, 280);
assert.ok(left.rotate < 0 && left.skipOpacity > 0 && left.recordOpacity === 0);
assert.ok(left.tint.indexOf("255") !== -1);
const right = swipe.tiltStyle(80, 280);
assert.ok(right.rotate > 0 && right.recordOpacity > 0 && right.skipOpacity === 0);

const pool = [{id: "a"}, {id: "b"}, {id: "c"}];
for (let i = 0; i < 30; i++) {
  const n = swipe.pickNext(pool, ["a"], 1);
  assert.ok(n && n.id !== "a");
}
assert.ok(swipe.pickNext(pool, ["a", "b", "c"], 3)); // falls back when all recent
assert.strictEqual(swipe.pickNext([], []), null);

console.log("ok 14 swipe assertions");
