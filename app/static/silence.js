/* End-of-take silence detector. Also loaded by Node tests (module.exports).
 *
 * After the user has been speaking for MIN_SPEECH_S, SILENCE_AFTER_S of
 * continuous quiet ends the take (same as tapping Stop). Quiet before the
 * first speech is ignored so people can take a breath after the countdown.
 * The threshold is set from ambient RMS collected during the 3-2-1 countdown.
 */
(function (root) {
  var SILENCE_AFTER_S = 2.5;
  var MIN_SPEECH_S = 0.5;
  var WRAP_UP_S = 0.4;
  var CUE_BEFORE_STOP_S = 1.0;
  var MARGIN_DB = 8;
  var MIN_THRESHOLD = 0.01;
  var MAX_THRESHOLD = 0.08;
  var DEFAULT_THRESHOLD = 0.02;

  function median(values) {
    var a = (values || []).filter(function (v) { return typeof v === "number" && isFinite(v) && v >= 0; }).sort(function (x, y) { return x - y; });
    if (!a.length) return 0;
    var m = Math.floor(a.length / 2);
    return a.length % 2 ? a[m] : (a[m - 1] + a[m]) / 2;
  }

  function rms(samples) {
    if (!samples || !samples.length) return 0;
    var s = 0;
    for (var i = 0; i < samples.length; i++) s += samples[i] * samples[i];
    return Math.sqrt(s / samples.length);
  }

  /* threshold = ambient floor plus MARGIN_DB, clamped so a silent room still
   * needs real speech and a noisy room can still go above the floor. */
  function thresholdFromAmbient(rmsSamples) {
    var floor = median(rmsSamples);
    if (!(floor > 0)) return DEFAULT_THRESHOLD;
    var raised = floor * Math.pow(10, MARGIN_DB / 20);
    var t = Math.max(raised, MIN_THRESHOLD);
    if (t > MAX_THRESHOLD) t = MAX_THRESHOLD;
    if (!isFinite(t) || t <= 0) return DEFAULT_THRESHOLD;
    return t;
  }

  function Detector(opts) {
    opts = opts || {};
    this.threshold = (opts.threshold > 0 && isFinite(opts.threshold)) ? opts.threshold : DEFAULT_THRESHOLD;
    this.silenceAfterS = opts.silenceAfterS != null ? opts.silenceAfterS : SILENCE_AFTER_S;
    this.minSpeechS = opts.minSpeechS != null ? opts.minSpeechS : MIN_SPEECH_S;
    this.speechS = 0;
    this.silentS = 0;
    this.started = false;
  }

  /* Feed one frame of RMS. dt is the frame length in seconds.
   * Returns: "wait" (no speech yet), "speech", "hold" (quiet after speech),
   * or "stop" (quiet for silenceAfterS after speech has started). */
  Detector.prototype.observe = function (level, dt) {
    dt = (dt > 0 && isFinite(dt)) ? dt : 0;
    if (level >= this.threshold) {
      this.speechS += dt;
      this.silentS = 0;
      if (this.speechS >= this.minSpeechS) this.started = true;
      return "speech";
    }
    if (!this.started) {
      this.silentS = 0;
      return "wait";
    }
    this.silentS += dt;
    return this.silentS >= this.silenceAfterS ? "stop" : "hold";
  };

  var api = {
    SILENCE_AFTER_S: SILENCE_AFTER_S,
    MIN_SPEECH_S: MIN_SPEECH_S,
    WRAP_UP_S: WRAP_UP_S,
    CUE_BEFORE_STOP_S: CUE_BEFORE_STOP_S,
    MARGIN_DB: MARGIN_DB,
    MIN_THRESHOLD: MIN_THRESHOLD,
    MAX_THRESHOLD: MAX_THRESHOLD,
    DEFAULT_THRESHOLD: DEFAULT_THRESHOLD,
    median: median,
    rms: rms,
    thresholdFromAmbient: thresholdFromAmbient,
    Detector: Detector
  };
  if (typeof module === "object" && module.exports) module.exports = api;
  root.ImpressionSilence = api;
})(typeof globalThis !== "undefined" ? globalThis : this);
