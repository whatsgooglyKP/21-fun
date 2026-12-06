/* Swipe decision helpers. Also loaded by Node tests (module.exports). */
(function (root) {
  function swipeDecision(dx, dy, width, opts) {
    opts = opts || {};
    var ratio = opts.thresholdRatio == null ? 0.28 : opts.thresholdRatio;
    var minPx = opts.minPx == null ? 80 : opts.minPx;
    var maxVertical = opts.maxVertical == null ? 1.15 : opts.maxVertical;
    if (Math.abs(dy) > Math.abs(dx) * maxVertical) return null;
    var thresh = Math.max(minPx, Math.abs(width) * ratio);
    if (dx <= -thresh) return "skip";
    if (dx >= thresh) return "record";
    return null;
  }

  function tiltStyle(dx, width) {
    var w = Math.max(1, Math.abs(width));
    var p = Math.max(-1, Math.min(1, dx / w));
    return {
      rotate: p * 14,
      skipOpacity: p < 0 ? Math.min(1, -p / 0.28) : 0,
      recordOpacity: p > 0 ? Math.min(1, p / 0.28) : 0,
      tint: p < 0 ? "rgba(255, 60, 80, " + Math.min(0.28, -p * 0.4) + ")"
          : p > 0 ? "rgba(62, 224, 160, " + Math.min(0.28, p * 0.4) + ")"
          : "transparent"
    };
  }

  function pickNext(pool, recentIds, avoidCount) {
    if (!pool || !pool.length) return null;
    avoidCount = avoidCount == null ? 1 : avoidCount;
    var avoid = (recentIds || []).slice(-Math.max(1, avoidCount));
    var opts = pool.filter(function (c) { return avoid.indexOf(c.id) === -1; });
    var src = opts.length ? opts : pool;
    return src[Math.floor(Math.random() * src.length)];
  }

  var api = { swipeDecision: swipeDecision, tiltStyle: tiltStyle, pickNext: pickNext };
  if (typeof module === "object" && module.exports) module.exports = api;
  root.ImpressionSwipe = api;
})(typeof globalThis !== "undefined" ? globalThis : this);
