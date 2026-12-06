/* Generate tab: swipeable cards + 21-second browser recording + scoring + consent. */
(function () {
  const swipe = window.ImpressionSwipe;
  const deck = document.getElementById("deck");
  const cardEl = document.getElementById("card");
  const nextEl = document.getElementById("card-next");
  if (!deck || !cardEl || !swipe) return;

  const overlay = document.getElementById("overlay");
  const ovTitle = document.getElementById("ov-title");
  const ovBody = document.getElementById("ov-body");
  const ovCount = document.getElementById("ov-count");
  const ovTimer = document.getElementById("ov-timer");
  const ovSecs = document.getElementById("ov-secs");
  const ovMeter = document.getElementById("ov-meter");
  const ovScore = document.getElementById("ov-score");
  const ovActions = document.getElementById("ov-actions");
  const buzzer = document.getElementById("buzzer");

  let pool = [];
  let current = null;
  let upcoming = null;
  let recent = [];
  let busy = false;
  let rec = { stream: null, recorder: null, chunks: [], timer: null, started: 0 };

  function fillCard(el, c, isShadow) {
    if (!el || !c) return;
    const pill = el.querySelector(".pill") || el.querySelector("#card-name");
    const phrase = el.querySelector(".phrase") || el.querySelector("#card-phrase");
    const src = el.querySelector(".src") || el.querySelector("#card-src");
    if (pill) pill.textContent = c.name;
    if (phrase) phrase.textContent = "“" + c.phrase + "”";
    if (src) {
      src.textContent = c.phrase_source || "";
      if (c.source_url && c.phrase_source) {
        src.innerHTML = "";
        const a = document.createElement("a");
        a.href = c.source_url; a.rel = "nofollow noopener"; a.target = "_blank";
        a.textContent = c.phrase_source;
        src.appendChild(a);
      }
    }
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
    const nxt = swipe.pickNext(pool, recent.concat(upcoming ? [upcoming.id] : []), 1);
    return nxt;
  }

  function skip() {
    if (busy || !current) return;
    busy = true;
    cardEl.classList.add("fly-left");
    const shown = upcoming || swipe.pickNext(pool, [current.id], 1);
    const after = queueNew(current.id);
    setTimeout(function () { commit(shown, after === shown ? swipe.pickNext(pool, [shown.id], 1) : after); busy = false; }, 220);
  }

  function startRecord() {
    if (busy || !current) return;
    busy = true;
    cardEl.classList.add("fly-right");
    const target = current;
    const shown = upcoming || swipe.pickNext(pool, [current.id], 1);
    const after = queueNew(current.id);
    setTimeout(function () {
      commit(shown, after === shown ? swipe.pickNext(pool, [shown.id], 1) : after);
      busy = false;
      runSession(target);
    }, 220);
  }

  /* ----- pointer swipe (touch + mouse) ----- */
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
  // Fallback for older browsers
  cardEl.addEventListener("touchstart", down, { passive: true });
  cardEl.addEventListener("touchmove", move, { passive: false });
  cardEl.addEventListener("touchend", up);

  document.getElementById("btn-skip").addEventListener("click", skip);
  document.getElementById("btn-record").addEventListener("click", startRecord);
  document.addEventListener("keydown", function (e) {
    if (overlay && !overlay.hidden) return;
    if (e.key === "ArrowLeft") { e.preventDefault(); skip(); }
    if (e.key === "ArrowRight") { e.preventDefault(); startRecord(); }
  });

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

  function showOverlay(title, body, extras) {
    overlay.hidden = false;
    ovTitle.textContent = title;
    ovBody.textContent = body || "";
    ovCount.hidden = true; ovTimer.hidden = true; ovMeter.hidden = true; ovScore.hidden = true;
    ovActions.innerHTML = "";
    if (extras) extras();
  }
  function hideOverlay() { overlay.hidden = true; stopMic(); }

  function stopMic() {
    if (rec.timer) { clearInterval(rec.timer); rec.timer = null; }
    if (rec.recorder && rec.recorder.state !== "inactive") try { rec.recorder.stop(); } catch (e) {}
    if (rec.stream) rec.stream.getTracks().forEach(function (t) { t.stop(); });
    rec.stream = null; rec.recorder = null;
  }

  function sleep(ms) { return new Promise(function (r) { setTimeout(r, ms); }); }

  async function runSession(celeb) {
    showOverlay("Your line", celeb.name + " — read this in your own voice:\n\n“" + celeb.phrase + "”");
    await speak(celeb.name + ". Here's your line. " + celeb.phrase);
    showOverlay("Countdown", "Twenty-one seconds after the beep.");
    ovCount.hidden = false;
    for (const n of [3, 2, 1]) {
      ovCount.textContent = String(n);
      speak(String(n));
      await sleep(900);
    }
    ovCount.textContent = "GO";
    if (buzzer) { try { buzzer.currentTime = 0; buzzer.play(); } catch (e) {} }
    await sleep(350);
    await capture(celeb);
  }

  async function capture(celeb) {
    let stream;
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    } catch (err) {
      showOverlay("Microphone needed", "Allow the mic to record your impression, then try Record again.");
      ovActions.innerHTML = '<button type="button" class="btn skip" id="ov-close">Close</button>';
      document.getElementById("ov-close").onclick = hideOverlay;
      return;
    }
    rec.stream = stream;
    rec.chunks = [];
    const mime = MediaRecorder.isTypeSupported("audio/webm;codecs=opus") ? "audio/webm;codecs=opus"
               : (MediaRecorder.isTypeSupported("audio/webm") ? "audio/webm" : "");
    rec.recorder = mime ? new MediaRecorder(stream, { mimeType: mime }) : new MediaRecorder(stream);
    rec.recorder.ondataavailable = function (e) { if (e.data && e.data.size) rec.chunks.push(e.data); };
    const finished = new Promise(function (resolve) { rec.recorder.onstop = function () { resolve(); }; });
    rec.recorder.start();
    rec.started = Date.now();
    const CAP = 21;
    showOverlay("You're on", "Give it everything.");
    ovTimer.hidden = false; ovMeter.hidden = false; ovSecs.textContent = String(CAP);
    ovMeter.querySelector("i").style.width = "0%";
    rec.timer = setInterval(function () {
      const elapsed = (Date.now() - rec.started) / 1000;
      const left = Math.max(0, CAP - elapsed);
      ovSecs.textContent = String(Math.ceil(left));
      ovMeter.querySelector("i").style.width = Math.min(100, (elapsed / CAP) * 100) + "%";
      if (elapsed >= CAP) {
        clearInterval(rec.timer); rec.timer = null;
        if (buzzer) { try { buzzer.currentTime = 0; buzzer.play(); } catch (e) {} }
        if (rec.recorder && rec.recorder.state !== "inactive") rec.recorder.stop();
      }
    }, 100);
    await finished;
    const chunks = rec.chunks.slice();
    const mimeType = (rec.recorder && rec.recorder.mimeType) || "audio/webm";
    stopMic();
    const blob = new Blob(chunks, { type: mimeType });
    await upload(celeb, blob);
  }

  async function upload(celeb, blob) {
    showOverlay("The judges are in", "Scoring your take…");
    const fd = new FormData();
    fd.append("celebrity_id", celeb.id);
    fd.append("origin", "generator");
    fd.append("audio", blob, "take.webm");
    let data;
    try {
      const r = await fetch("/api/take", { method: "POST", body: fd });
      data = await r.json();
    } catch (e) {
      showOverlay("Something broke", "We couldn't score that take. Try again.");
      ovActions.innerHTML = '<button type="button" class="btn skip" id="ov-close">Close</button>';
      document.getElementById("ov-close").onclick = hideOverlay;
      return;
    }
    if (!data.ok) {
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
    ovScore.hidden = false;
    ovScore.innerHTML = "<strong>" + Math.round(s.total || 0) + "</strong> / 100"
      + "<div class='bd'>pace " + (b.pace ?? "–") + " · energy " + (b.energy ?? "–")
      + " · pitch " + (b.pitch ?? "–") + " · style " + (b.style_match ?? "–") + "</div>";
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

  /* boot */
  fetch("/api/pool").then(function (r) { return r.json(); }).then(function (data) {
    pool = data.celebrities || [];
    const want = new URLSearchParams(location.search).get("celeb");
    const first = (want && pool.find(function (c) { return c.id === want; })) || swipe.pickNext(pool, [], 0);
    const nxt = swipe.pickNext(pool, first ? [first.id] : [], 1);
    recent = first ? [first.id] : [];
    commit(first, nxt);
  }).catch(function () { /* server-rendered card stays */ });
})();
