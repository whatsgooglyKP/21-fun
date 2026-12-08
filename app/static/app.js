/* Generate tab + challenge Record: 21-second capture, plain white line, Score It?/Do-Over review, scoring, consent. */
(function () {
  const swipe = window.ImpressionSwipe;
  const silence = window.ImpressionSilence;
  const overlay = document.getElementById("overlay");
  if (!overlay) return;

  const ovTitle = document.getElementById("ov-title");
  const ovCeleb = document.getElementById("ov-celeb");
  const ovLine = document.getElementById("ov-line");
  const ovAttrib = document.getElementById("ov-attrib");
  const ovBody = document.getElementById("ov-body");
  const ovCount = document.getElementById("ov-count");
  const ovTimer = document.getElementById("ov-timer");
  const ovSecs = document.getElementById("ov-secs");
  const ovMeter = document.getElementById("ov-meter");
  const ovScore = document.getElementById("ov-score");
  const ovActions = document.getElementById("ov-actions");
  const buzzer = document.getElementById("buzzer");
  const ovWrap = document.getElementById("ov-wrap");

  const deck = document.getElementById("deck");
  const cardEl = document.getElementById("card");
  const nextEl = document.getElementById("card-next");
  const canSwipe = !!(deck && cardEl && swipe);

  let pool = [];
  let current = null;
  let upcoming = null;
  let recent = [];
  let busy = false;
  let sessionGen = 0;
  const MIN_TAKE_S = 2;
  const CAP_S = 21;
  let rec = { stream: null, recorder: null, chunks: [], timer: null, started: 0, celeb: null, origin: "generator", endReason: "",
    audioCtx: null, analyser: null, levelBuf: null, ambient: [], detector: null, asr: null, heard: "" };

  function fillCard(el, c, isShadow) {
    if (!el || !c) return;
    const pill = el.querySelector(".pill") || el.querySelector("#card-name");
    const phrase = el.querySelector(".phrase") || el.querySelector("#card-phrase");
    const src = el.querySelector(".src") || el.querySelector("#card-src");
    const rankEl = el.querySelector(".rank-line");
    if (pill) pill.textContent = c.name;
    if (phrase) phrase.textContent = "“" + c.phrase + "”";
    if (src) {
      const label = c.phrase_source || "";
      src.textContent = label;
      src.title = c.basis || "";
      if (c.source_url && label) {
        src.innerHTML = "";
        const a = document.createElement("a");
        a.href = c.source_url; a.rel = "nofollow noopener"; a.target = "_blank";
        a.textContent = label;
        src.appendChild(a);
      }
    }
    if (rankEl) rankEl.textContent = c.rank ? "#" + c.rank + " of " + (c.pool_size || 100) + " most recognized" : "";
    const words = (c.phrase || "").split(/\s+/).length;
    if (phrase) phrase.classList.toggle("long", words > 34);
    if (!isShadow) { const deckEl = document.getElementById("deck"); if (deckEl) deckEl.classList.toggle("tall", words > 34); }   // longer presidential lines get a taller card
    if (!isShadow) el.setAttribute("aria-label", "Impression card for " + c.name);
  }

  function commit(nextCurrent, nextUpcoming) {
    current = nextCurrent;
    upcoming = nextUpcoming;
    fillCard(cardEl, current, false);
    if (nextEl) {
      if (upcoming) { fillCard(nextEl, upcoming, true); nextEl.hidden = false; }
      else nextEl.hidden = true;
    }
    cardEl.classList.remove("fly-left", "fly-right", "dragging");
    cardEl.style.transform = "";
    cardEl.style.background = "";
    cardEl.style.boxShadow = "";
    const sk = cardEl.querySelector(".stamp.skip");
    const recs = cardEl.querySelector(".stamp.record");
    if (sk) { sk.hidden = true; sk.style.opacity = 0; }
    if (recs) { recs.hidden = true; recs.style.opacity = 0; }
  }

  function queueNew(avoidId) {
    recent.push(avoidId);
    if (recent.length > 8) recent.shift();
    return swipe.pickNext(pool, recent.concat(upcoming ? [upcoming.id] : []), 1);
  }

  function skip() {
    if (busy || !current || !canSwipe) return;
    busy = true;
    cardEl.classList.add("fly-left");
    const shown = upcoming || swipe.pickNext(pool, [current.id], 1);
    const after = queueNew(current.id);
    setTimeout(function () { commit(shown, after === shown ? swipe.pickNext(pool, [shown.id], 1) : after); busy = false; }, 220);
  }

  function startRecord() {
    if (busy || !current || !canSwipe) return;
    busy = true;
    cardEl.classList.add("fly-right");
    const target = current;
    const shown = upcoming || swipe.pickNext(pool, [current.id], 1);
    const after = queueNew(current.id);
    setTimeout(function () {
      commit(shown, after === shown ? swipe.pickNext(pool, [shown.id], 1) : after);
      busy = false;
      runSession(target, "generator");
    }, 220);
  }

  /* ----- pointer swipe (touch + mouse) ----- */
  if (canSwipe) {
    let drag = null;
    function down(ev) {
      if (busy || ev.button) return;
      const t = ev.touches ? ev.touches[0] : ev;
      drag = { x: t.clientX, y: t.clientY, w: cardEl.getBoundingClientRect().width, pointer: ev.pointerId };
      if (cardEl.setPointerCapture && ev.pointerId != null) try { cardEl.setPointerCapture(ev.pointerId); } catch (e) {}
      cardEl.classList.add("dragging");
    }
    function move(ev) {
      if (!drag) return;
      ev.preventDefault();
      const t = ev.touches ? ev.touches[0] : ev;
      const dx = t.clientX - drag.x, dy = t.clientY - drag.y;
      const st = swipe.tiltStyle(dx, drag.w);
      cardEl.style.transform = "translate(" + dx + "px," + (dy * 0.15) + "px) rotate(" + st.rotate + "deg)";
      cardEl.style.background = "linear-gradient(" + (dx < 0 ? "90deg" : "270deg") + ", " + st.tint + ", var(--card) 55%)";
      const sk = cardEl.querySelector(".stamp.skip");
      const recs = cardEl.querySelector(".stamp.record");
      if (sk) { sk.hidden = st.skipOpacity < 0.05; sk.style.opacity = st.skipOpacity; }
      if (recs) { recs.hidden = st.recordOpacity < 0.05; recs.style.opacity = st.recordOpacity; }
    }
    function up(ev) {
      if (!drag) return;
      const t = (ev.changedTouches && ev.changedTouches[0]) || ev;
      const dx = t.clientX - drag.x, dy = t.clientY - drag.y;
      const decision = swipe.swipeDecision(dx, dy, drag.w);
      drag = null;
      cardEl.classList.remove("dragging");
      if (decision === "skip") return skip();
      if (decision === "record") return startRecord();
      cardEl.style.transform = "";
      cardEl.style.background = "";
      const sk = cardEl.querySelector(".stamp.skip");
      const recs = cardEl.querySelector(".stamp.record");
      if (sk) sk.hidden = true;
      if (recs) recs.hidden = true;
    }
    cardEl.addEventListener("pointerdown", down);
    cardEl.addEventListener("pointermove", move);
    cardEl.addEventListener("pointerup", up);
    cardEl.addEventListener("pointercancel", up);
    cardEl.addEventListener("touchstart", down, { passive: true });
    cardEl.addEventListener("touchmove", move, { passive: false });
    cardEl.addEventListener("touchend", up);

    const btnSkip = document.getElementById("btn-skip");
    const btnRecord = document.getElementById("btn-record");
    if (btnSkip) btnSkip.addEventListener("click", skip);
    if (btnRecord) btnRecord.addEventListener("click", startRecord);
    document.addEventListener("keydown", function (e) {
      if (overlay && !overlay.hidden) return;
      if (e.key === "ArrowLeft") { e.preventDefault(); skip(); }
      if (e.key === "ArrowRight") { e.preventDefault(); startRecord(); }
    });
  }

  /* ----- speech ----- */
  function speak(text) {
    return new Promise(function (resolve) {
      fetch("/api/tts?text=" + encodeURIComponent(text)).then(function (r) {
        if (!r.ok) throw new Error("no tts");
        return r.blob();
      }).then(function (blob) {
        const a = new Audio(URL.createObjectURL(blob));
        a.onended = function () { resolve(); }; a.onerror = function () { resolve(); }; a.play().catch(function () { resolve(); });
      }).catch(function () {
        if (!window.speechSynthesis) return resolve();
        const u = new SpeechSynthesisUtterance(text);
        u.rate = 1.05; u.onend = function () { resolve(); }; u.onerror = function () { resolve(); };
        speechSynthesis.cancel(); speechSynthesis.speak(u);
      });
    });
  }

  /* "Author, Work, Year" for a card (pool phrases carry the pieces; older cards fall back to phrase_source). */
  function attributionText(c) {
    if (!c) return "";
    const parts = [c.author, c.work, c.year].filter(Boolean);
    const base = parts.length ? parts.join(", ") : (c.phrase_source || "");
    return base && c.rank ? base + " · #" + c.rank + " of " + (c.pool_size || 100) + " most recognized" : base;
  }

  function showAttrib(c) {
    if (!ovAttrib) return;
    const t = attributionText(c);
    ovAttrib.textContent = t ? "— " + t : "";
    ovAttrib.title = (c && c.basis) || "";
    ovAttrib.hidden = !t;
  }

  function hideLine() {
    if (ovAttrib) { ovAttrib.hidden = true; ovAttrib.textContent = ""; }
    if (ovLine) { ovLine.hidden = true; ovLine.textContent = ""; }
    if (ovCeleb) { ovCeleb.hidden = true; ovCeleb.textContent = ""; }
  }

  /* The line is plain white text the whole time: no word timing, no highlight. */
  function showLine(celeb) {
    if (ovCeleb) {
      ovCeleb.hidden = false;
      ovCeleb.textContent = celeb.name;
    }
    if (ovLine) {
      ovLine.hidden = false;
      ovLine.textContent = celeb.phrase;
      showAttrib(celeb);
    }
  }

  function showOverlay(title, body, extras) {
    overlay.hidden = false;
    overlay.classList.toggle("recording", !!(extras && extras.recording));
    if (ovWrap) ovWrap.hidden = true;
    ovTitle.textContent = title;
    ovBody.textContent = body || "";
    ovCount.hidden = true; ovTimer.hidden = true; ovMeter.hidden = true; ovScore.hidden = true;
    ovActions.innerHTML = "";
    if (!extras || !extras.keepLine) hideLine();
    if (extras && extras.fn) extras.fn();
  }

  function bindRecordActions(celeb, origin) {
    ovActions.innerHTML =
      '<button type="button" class="btn skip" id="ov-retry">Retry</button>' +
      '<button type="button" class="btn skip" id="ov-skip">Skip</button>';
    const retry = document.getElementById("ov-retry");
    const sk = document.getElementById("ov-skip");
    if (retry) retry.onclick = function () { retrySession(celeb, origin); };
    if (sk) sk.onclick = skipSession;
  }

  function bindStopAction() {
    ovActions.innerHTML = '<button type="button" class="btn stop" id="ov-stop">Stop</button>';
    const btn = document.getElementById("ov-stop");
    if (btn) btn.onclick = function () { stopRecording("stop"); };
  }

  /* End the take now: buzzer, stop MediaRecorder, then show the Score It? / Do-Over screen. Nothing is scored yet.
     reason: "stop" (Stop button), "silence" (2.5 s quiet) or "max" (21 s cap). */
  function stopRecording(reason) {
    if (!rec.recorder || rec.recorder.state === "inactive") return;
    rec.endReason = reason || "stop";
    if (rec.timer) { clearInterval(rec.timer); rec.timer = null; }
    if (buzzer) { try { buzzer.currentTime = 0; buzzer.play(); } catch (e) {} }
    try { rec.recorder.stop(); } catch (e) {}
  }

  function cancelSession() {
    sessionGen += 1;
    stopAsr();
    try { if (window.speechSynthesis) speechSynthesis.cancel(); } catch (e) {}
    if (buzzer) { try { buzzer.pause(); buzzer.currentTime = 0; } catch (e) {} }
    stopMic();
  }

  function hideOverlay() {
    cancelSession();
    hideLine();
    overlay.classList.remove("recording");
    overlay.hidden = true;
  }

  function showTooShort(celeb, origin) {
    showOverlay("Too short, try again",
      "That take was under 2 seconds, so we didn't score it. Hit Retry and give it a little more.");
    bindRecordActions(celeb, origin);
  }

  function skipSession() { hideOverlay(); }

  function retrySession(celeb, origin) {
    cancelSession();
    runSession(celeb, origin);
  }

  function stopMic() {
    if (rec.timer) { clearInterval(rec.timer); rec.timer = null; }
    if (rec.recorder && rec.recorder.state !== "inactive") try { rec.recorder.stop(); } catch (e) {}
    if (rec.stream) rec.stream.getTracks().forEach(function (t) { t.stop(); });
    if (rec.audioCtx) { try { rec.audioCtx.close(); } catch (e) {} }
    rec.stream = null; rec.recorder = null; rec.audioCtx = null; rec.analyser = null; rec.detector = null;
    if (ovWrap) ovWrap.hidden = true;
  }

  /* Mic + level meter. Opened before the countdown so ambient noise can be measured. */
  async function openMic() {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    rec.stream = stream;
    rec.ambient = [];
    try {
      const Ctx = window.AudioContext || window.webkitAudioContext;
      if (Ctx && silence) {
        rec.audioCtx = new Ctx();
        const src = rec.audioCtx.createMediaStreamSource(stream);
        rec.analyser = rec.audioCtx.createAnalyser();
        rec.analyser.fftSize = 2048;
        src.connect(rec.analyser);
        rec.levelBuf = new Float32Array(rec.analyser.fftSize);
      }
    } catch (e) { rec.audioCtx = null; rec.analyser = null; }
    return stream;
  }

  function levelNow() {
    if (!rec.analyser || !rec.levelBuf || !silence) return null;
    rec.analyser.getFloatTimeDomainData(rec.levelBuf);
    return silence.rms(rec.levelBuf);
  }

  function sleep(ms) { return new Promise(function (r) { setTimeout(r, ms); }); }
  function stale(gen) { return gen !== sessionGen; }

  async function runSession(celeb, origin) {
    const gen = ++sessionGen;
    rec.celeb = celeb;
    rec.origin = origin || "generator";
    try {
      await openMic();
    } catch (err) {
      if (stale(gen)) return;
      showOverlay("Microphone needed", "Allow the mic to record your impression, then try Record again.");
      ovActions.innerHTML = '<button type="button" class="btn skip" id="ov-close">Close</button>';
      document.getElementById("ov-close").onclick = hideOverlay;
      return;
    }
    if (stale(gen)) { stopMic(); return; }
    showOverlay("Get ready", "", {
      keepLine: true,
      fn: function () {
        showLine(celeb);
        ovCount.hidden = false;
        bindRecordActions(celeb, rec.origin);
      }
    });
    for (const n of [3, 2, 1]) {
      if (stale(gen)) return;
      ovCount.textContent = String(n);
      // Sample ambient RMS through the countdown (about 9 samples per second).
      for (let i = 0; i < 9; i++) {
        const lv = levelNow();
        if (lv != null) rec.ambient.push(lv);
        await sleep(100);
        if (stale(gen)) return;
      }
    }
    if (stale(gen)) return;
    ovCount.textContent = "GO";
    if (buzzer) { try { buzzer.currentTime = 0; buzzer.play(); } catch (e) {} }
    await sleep(350);
    if (stale(gen)) return;
    await capture(celeb, rec.origin, gen);
  }

  async function capture(celeb, origin, gen) {
    const stream = rec.stream;
    if (!stream || stale(gen)) { stopMic(); return; }
    rec.chunks = [];
    rec.detector = silence
      ? new silence.Detector({ threshold: silence.thresholdFromAmbient(rec.ambient) })
      : null;
    const mime = MediaRecorder.isTypeSupported("audio/webm;codecs=opus") ? "audio/webm;codecs=opus"
               : (MediaRecorder.isTypeSupported("audio/webm") ? "audio/webm" : "");
    rec.recorder = mime ? new MediaRecorder(stream, { mimeType: mime }) : new MediaRecorder(stream);
    rec.recorder.ondataavailable = function (e) { if (e.data && e.data.size) rec.chunks.push(e.data); };
    const finished = new Promise(function (resolve) { rec.recorder.onstop = function () { resolve(); }; });
    rec.recorder.start();
    rec.started = Date.now();
    rec.endReason = "";
    startAsr();
    showOverlay("You're on", "", {
      keepLine: true,
      recording: true,
      fn: function () {
        showLine(celeb);
        ovCount.hidden = true;
        ovTimer.hidden = false; ovMeter.hidden = false; ovSecs.textContent = String(CAP_S);
        ovMeter.querySelector("i").style.width = "0%";
        bindStopAction();
      }
    });
    rec.timer = setInterval(function () {
      if (stale(gen)) { clearInterval(rec.timer); rec.timer = null; return; }
      const elapsed = (Date.now() - rec.started) / 1000;
      const left = Math.max(0, CAP_S - elapsed);
      ovSecs.textContent = String(Math.ceil(left));
      ovMeter.querySelector("i").style.width = Math.min(100, (elapsed / CAP_S) * 100) + "%";
      if (rec.detector) {
        const lv = levelNow();
        if (lv != null) {
          const st = rec.detector.observe(lv, 0.1);
          // Subtle cue for the last second of the quiet window.
          if (ovWrap) ovWrap.hidden = !(st === "hold" && rec.detector.silentS >= silence.SILENCE_AFTER_S - silence.CUE_BEFORE_STOP_S);
          if (st === "stop") { stopRecording("silence"); return; }
        }
      }
      if (elapsed >= CAP_S) {
        clearInterval(rec.timer); rec.timer = null;
        rec.endReason = "max";
        if (buzzer) { try { buzzer.currentTime = 0; buzzer.play(); } catch (e) {} }
        if (rec.recorder && rec.recorder.state !== "inactive") rec.recorder.stop();
      }
    }, 100);
    await finished;
    const elapsed = (Date.now() - rec.started) / 1000;
    const reason = rec.endReason || "stop";
    const chunks = rec.chunks.slice();
    const mimeType = (rec.recorder && rec.recorder.mimeType) || "audio/webm";
    stopMic();
    await finishAsr();
    if (stale(gen)) return;
    if (elapsed < MIN_TAKE_S) {
      showTooShort(celeb, origin);
      return;
    }
    const blob = new Blob(chunks, { type: mimeType });
    showReview(celeb, origin, blob, elapsed, reason, gen);
  }

  /* After Stop, silence auto-stop or the 21 s cap, the take is NOT scored automatically. */
  function showReview(celeb, origin, blob, elapsed, reason, gen) {
    const why = reason === "silence" ? "We heard you finish."
              : reason === "max" ? "That's the 21 second limit."
              : "You stopped the take.";
    showOverlay("Score it?", why + " (" + Math.round(elapsed) + " s)", {
      keepLine: true,
      fn: function () {
        showLine(celeb);
        ovActions.innerHTML =
          '<button type="button" class="btn score" id="ov-score-it">Score It?</button>' +
          '<button type="button" class="btn redo" id="ov-do-over">Do-Over</button>';
        document.getElementById("ov-score-it").onclick = function () { upload(celeb, blob, origin, gen); };
        document.getElementById("ov-do-over").onclick = function () { retrySession(celeb, origin); };
      }
    });
  }

  /* Bonus word check: the browser's Web Speech API, only where it exists (free, no key). Any failure is ignored. */
  function startAsr() {
    rec.heard = "";
    rec.asr = null;
    const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SR) return;
    try {
      const r = new SR();
      r.lang = "en-US"; r.continuous = true; r.interimResults = true;
      const st = { r: r, done: "", live: "", active: true, restarts: 0, ended: null };
      r.onresult = function (ev) {
        let live = "";
        for (let i = ev.resultIndex; i < ev.results.length; i++) {
          const t = ev.results[i][0] ? ev.results[i][0].transcript : "";
          if (ev.results[i].isFinal) st.done += " " + t; else live += " " + t;
        }
        st.live = live;
      };
      r.onerror = function () { /* not-allowed, no-speech, network...: just no bonus signal */ };
      r.onend = function () {
        if (st.active && st.restarts < 6) { st.restarts += 1; try { r.start(); return; } catch (e) {} }
        if (st.ended) st.ended();
      };
      rec.asr = st;
      r.start();
    } catch (e) { rec.asr = null; }
  }

  function stopAsr() {
    const st = rec.asr;
    if (!st) return;
    st.active = false;
    try { st.r.abort(); } catch (e) {}
    rec.asr = null;
  }

  /* Stop listening, wait briefly for the last result, keep the text for upload. */
  function finishAsr() {
    const st = rec.asr;
    if (!st) { rec.heard = ""; return Promise.resolve(); }
    return new Promise(function (resolve) {
      let settled = false;
      function done() {
        if (settled) return; settled = true;
        rec.heard = (st.done + " " + st.live).replace(/\s+/g, " ").trim();
        rec.asr = null;
        resolve();
      }
      st.active = false;
      st.ended = done;
      try { st.r.stop(); } catch (e) { done(); }
      setTimeout(done, 700);
    });
  }

  async function upload(celeb, blob, origin, gen) {
    showOverlay("The judges are in", "Scoring your take…");
    const fd = new FormData();
    fd.append("celebrity_id", celeb.id);
    fd.append("origin", origin === "weekly" ? "weekly" : (origin === "create" ? "create" : "generator"));
    if (celeb.quote_id) fd.append("quote_id", celeb.quote_id);   // Create Your Own: score against the locked quote
    fd.append("audio", blob, "take.webm");
    if (rec.heard && rec.heard.split(" ").length >= 2) fd.append("heard", rec.heard);
    let data;
    try {
      const r = await fetch("/api/take", { method: "POST", body: fd });
      data = await r.json();
    } catch (e) {
      if (stale(gen)) return;
      showOverlay("Something broke", "We couldn't score that take. Try again.");
      ovActions.innerHTML = '<button type="button" class="btn skip" id="ov-close">Close</button>';
      document.getElementById("ov-close").onclick = hideOverlay;
      return;
    }
    if (stale(gen)) return;
    if (!data.ok) {
      if (data.error === "too_short") { showTooShort(celeb, origin); return; }
      showOverlay("No score", "That take didn't land. Try another.");
      ovActions.innerHTML = '<button type="button" class="btn skip" id="ov-close">Close</button>';
      document.getElementById("ov-close").onclick = hideOverlay;
      return;
    }
    showVerdict(data);
  }

  function showVerdict(data) {
    const s = data.score || {};
    const b = s.breakdown || {};
    showOverlay("The judges have spoken", data.verdict || "");
    showAttrib(rec.celeb);
    ovScore.hidden = false;
    const cp = s.completeness || null;
    const cf = cp ? Number(cp.factor) : null;
    ovScore.innerHTML = "<strong>" + Math.round(s.total || 0) + "</strong> / 100"
      + "<div class='bd'>pace " + (b.pace ?? "–") + " · energy " + (b.energy ?? "–")
      + " · pitch " + (b.pitch ?? "–") + " · style " + (b.style_match ?? "–")
      + (cp ? " · completeness ×" + cf.toFixed(2) : "") + "</div>"
      + (cp && cp.message ? "<div class='ov-warn'></div>" : "");
    const warn = ovScore.querySelector(".ov-warn");
    if (warn && cp) warn.textContent = cp.message;
    ovBody.textContent = data.verdict || "";
    ovActions.innerHTML =
      '<button type="button" class="btn record" id="ov-yes">Post it</button>' +
      '<button type="button" class="btn skip" id="ov-no">Keep private</button>';
    document.getElementById("ov-yes").onclick = function () { consent(data.take_id, true); };
    document.getElementById("ov-no").onclick = function () { consent(data.take_id, false); };
    speak(data.verdict || "");
  }

  async function consent(takeId, yes) {
    const fd = new FormData();
    fd.append("take_id", takeId);
    fd.append("post", yes ? "yes" : "no");
    const r = await fetch("/api/consent", { method: "POST", body: fd });
    const j = await r.json();
    if (yes && j.ok && j.status === "posted") {
      showOverlay("Posted!", "It's live in this week's gallery, where people can listen and vote.");
      ovActions.innerHTML = '<a class="btn record slim" href="/gallery">Open gallery</a>'
        + '<button type="button" class="btn skip" id="ov-close">Keep playing</button>';
    } else if (yes && !j.ok) {
      showOverlay("Kept private", "Our content filter flagged that take, so it stays off the gallery.");
      ovActions.innerHTML = '<button type="button" class="btn skip" id="ov-close">OK</button>';
    } else {
      showOverlay("Kept private", "The recording has been deleted.");
      ovActions.innerHTML = '<button type="button" class="btn skip" id="ov-close">OK</button>';
    }
    const c = document.getElementById("ov-close");
    if (c) c.onclick = hideOverlay;
  }

  /* Create Your Own (create.js) starts the normal recording flow with a celebrity + locked quote card. */
  window.ImpressionRecord = {
    run: function (celeb, origin) { if (!overlay.hidden) return; runSession(celeb, origin || "generator"); },
    busy: function () { return !overlay.hidden; }
  };

  /* boot */
  if (canSwipe) {
    fetch("/api/pool").then(function (r) { return r.json(); }).then(function (data) {
      pool = data.celebrities || [];
      const want = new URLSearchParams(location.search).get("celeb");
      const first = (want && pool.find(function (c) { return c.id === want; })) || swipe.pickNext(pool, [], 0);
      const nxt = swipe.pickNext(pool, first ? [first.id] : [], 1);
      recent = first ? [first.id] : [];
      commit(first, nxt);
    }).catch(function () { /* server-rendered card stays */ });
  }

  const recordLinks = document.querySelectorAll("[data-record]");
  if (recordLinks.length) {
    fetch("/api/challenge").then(function (r) { return r.json(); }).then(function (data) {
      const list = data.celebrities || [];
      recordLinks.forEach(function (el) {
        el.addEventListener("click", function (e) {
          const id = el.getAttribute("data-record");
          const celeb = list.find(function (c) { return c.id === id; });
          if (!celeb || (overlay && !overlay.hidden)) return;
          e.preventDefault();
          runSession(celeb, "weekly");
        });
      });
    }).catch(function () { /* links still go to /?celeb= */ });
  }
})();
