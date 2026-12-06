/* Karaoke line helpers. Also loaded by Node tests (module.exports). */
(function (root) {
  var DEFAULT_WPS = 2.6;
  var SYLLABLES_PER_WORD = 1.3;
  var CAP_S = 19; // finish the guide before the 21s cap

  function splitWords(phrase) {
    return String(phrase || "").trim().split(/\s+/).filter(Boolean);
  }

  function wordsPerSecond(rateSps) {
    var mid;
    if (Array.isArray(rateSps) && rateSps.length >= 1) {
      var a = Number(rateSps[0]);
      var b = Number(rateSps.length > 1 ? rateSps[1] : rateSps[0]);
      if (isFinite(a) && isFinite(b) && a > 0 && b > 0) mid = (a + b) / 2;
    } else if (typeof rateSps === "number" && isFinite(rateSps) && rateSps > 0) {
      mid = rateSps;
    }
    if (mid) return mid / SYLLABLES_PER_WORD;
    return DEFAULT_WPS;
  }

  function highlightDuration(wordCount, rateSps, cap) {
    var n = Math.max(0, wordCount | 0);
    if (!n) return 0;
    cap = cap == null ? CAP_S : cap;
    var dur = n / wordsPerSecond(rateSps);
    if (dur > cap) dur = cap;
    if (dur < 0.4) dur = 0.4;
    return dur;
  }

  /* elapsedSec < 0 => not started (all waiting).
     elapsedSec >= duration => all done (index === wordCount). */
  function currentWordIndex(elapsedSec, durationSec, wordCount) {
    var n = wordCount | 0;
    if (n <= 0) return 0;
    if (!(elapsedSec >= 0)) return -1;
    if (!durationSec || elapsedSec >= durationSec) return n;
    return Math.min(n - 1, Math.floor((elapsedSec / durationSec) * n));
  }

  function wordClass(i, currentIdx, wordCount) {
    if (currentIdx < 0) return "wait";
    if (currentIdx >= wordCount) return "done";
    if (i < currentIdx) return "done";
    if (i === currentIdx) return "now";
    return "wait";
  }

  function render(el, phrase) {
    if (!el) return 0;
    var words = splitWords(phrase);
    el.innerHTML = "";
    el.setAttribute("aria-label", words.join(" "));
    words.forEach(function (w) {
      var s = document.createElement("span");
      s.className = "w wait";
      s.textContent = w;
      el.appendChild(s);
      el.appendChild(document.createTextNode(" "));
    });
    return words.length;
  }

  function apply(el, currentIdx) {
    if (!el) return;
    var nodes = el.querySelectorAll(".w");
    var n = nodes.length;
    for (var i = 0; i < n; i++) {
      nodes[i].className = "w " + wordClass(i, currentIdx, n);
    }
  }

  function reset(el) {
    apply(el, -1);
  }

  var api = {
    DEFAULT_WPS: DEFAULT_WPS,
    CAP_S: CAP_S,
    splitWords: splitWords,
    wordsPerSecond: wordsPerSecond,
    highlightDuration: highlightDuration,
    currentWordIndex: currentWordIndex,
    wordClass: wordClass,
    render: render,
    apply: apply,
    reset: reset
  };
  if (typeof module === "object" && module.exports) module.exports = api;
  root.ImpressionKaraoke = api;
})(typeof globalThis !== "undefined" ? globalThis : this);
