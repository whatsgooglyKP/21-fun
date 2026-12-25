/* Create Your Own: swipe through celebrities and lock one in, swipe through presidential quotes and lock one in,
   then record with the normal flow (app.js, window.ImpressionRecord). Only the current card is in the DOM, so
   the celebrity list stays light. Touch swipe, arrow buttons, arrow keys and Enter all work. */
(function () {
  const root = document.getElementById("create");
  if (!root) return;

  const SYL_PER_WORD = 1.3, MAX_S = 21;
  const $ = function (id) { return document.getElementById(id); };
  const CAT = { "actor": "Actors", "musician": "Musicians", "comedian": "Comedians", "tv-host": "TV hosts",
    "politician": "Politicians", "sports": "Sports", "broadcaster": "Broadcasters", "public-figure": "Public figures" };

  const state = { celebs: [], quotes: [], cList: [], qList: [], ci: 0, qi: 0, cat: "", locked: { celeb: null, quote: null }, step: 1 };

  function norm(s) { return (s || "").toLowerCase().normalize("NFKD").replace(/[\u0300-\u036f]/g, "").replace(/[^a-z0-9 ]+/g, " ").replace(/\s+/g, " ").trim(); }
  function midRate(c) { const r = c && c.rate_sps; return r && r.length ? (Number(r[0]) + Number(r[r.length - 1])) / 2 : 3.5; }
  function secsFor(quote, celeb) { const wps = midRate(celeb) / SYL_PER_WORD; return quote.word_count / wps; }
  function paceWord(c) { const m = midRate(c); return m < 3.0 ? "slow, deliberate" : m < 4.0 ? "medium pace" : "fast, punchy"; }
  function mod(n, m) { return m ? ((n % m) + m) % m : 0; }

  /* ---------- a swipeable one-card carousel ---------- */
  function makePicker(o) {
    const card = $(o.card), box = $(o.box);
    let drag = null;
    function go(delta) {
      const n = o.count();
      if (n < 2) return;
      o.setIndex(mod(o.getIndex() + delta, n));
      card.classList.remove("slide-l", "slide-r");
      void card.offsetWidth;                                   // restart the CSS animation
      card.classList.add(delta > 0 ? "slide-l" : "slide-r");
      o.render();
    }
    $(o.prev).addEventListener("click", function () { go(-1); });
    $(o.next).addEventListener("click", function () { go(1); });
    box.addEventListener("keydown", function (e) {
      if (e.target && e.target.tagName === "INPUT") return;
      if (e.key === "ArrowLeft") { e.preventDefault(); go(-1); }
      else if (e.key === "ArrowRight") { e.preventDefault(); go(1); }
      else if (e.key === "Home") { e.preventDefault(); o.setIndex(0); o.render(); }
      else if (e.key === "End") { e.preventDefault(); o.setIndex(Math.max(0, o.count() - 1)); o.render(); }
      else if (e.key === "Enter" && e.target === box) { e.preventDefault(); o.lock(); }
    });
    function down(ev) {
      if (ev.button) return;
      drag = { x: ev.clientX, y: ev.clientY, id: ev.pointerId };
      card.classList.add("dragging");
    }
    function move(ev) {
      if (!drag) return;
      const dx = ev.clientX - drag.x, dy = ev.clientY - drag.y;
      if (Math.abs(dx) > Math.abs(dy)) card.style.transform = "translateX(" + dx * 0.6 + "px) rotate(" + dx / 40 + "deg)";
    }
    function up(ev) {
      if (!drag) return;
      const dx = ev.clientX - drag.x, dy = ev.clientY - drag.y;
      drag = null;
      card.classList.remove("dragging");
      card.style.transform = "";
      if (Math.abs(dx) > 48 && Math.abs(dx) > Math.abs(dy) * 1.2) go(dx < 0 ? 1 : -1);
    }
    card.addEventListener("pointerdown", down);
    card.addEventListener("pointermove", move);
    card.addEventListener("pointerup", up);
    card.addEventListener("pointercancel", function () { drag = null; card.classList.remove("dragging"); card.style.transform = ""; });
    return { go: go };
  }

  /* ---------- step 1: celebrities ---------- */
  function celebMatches(c, q, cat) {
    if (cat && c.category !== cat) return false;
    if (!q) return true;
    const hay = norm([c.name].concat(c.aliases || [], [c.category, c.era]).join(" "));
    return q.split(" ").every(function (t) { return hay.indexOf(t) !== -1; });
  }

  function filterCelebs(keepId) {
    const q = norm($("c-search").value);
    const keep = keepId || (state.cList[state.ci] && state.cList[state.ci].id);
    state.cList = state.celebs.filter(function (c) { return celebMatches(c, q, state.cat); });
    const at = keep ? state.cList.findIndex(function (c) { return c.id === keep; }) : -1;
    state.ci = at >= 0 ? at : 0;
    renderCeleb();
    renderSuggest(q);
  }

  function renderCeleb() {
    const list = state.cList, c = list[state.ci];
    const lock = $("c-lock");
    if (!c) {
      $("c-pos").textContent = "";
      $("c-name").textContent = "No matches";
      $("c-meta").textContent = "";
      $("c-sum").textContent = "Try a different name or clear the filter.";
      $("c-pace").textContent = "";
      $("c-peek").textContent = "";
      $("c-count").textContent = "0 celebrities";
      lock.disabled = true; lock.removeAttribute("aria-label");
      return;
    }
    $("c-pos").textContent = (state.ci + 1) + " of " + list.length;
    $("c-name").textContent = c.name;
    $("c-meta").textContent = [CAT[c.category] ? CAT[c.category].replace(/s$/, "") : c.category, c.era, c.accent].filter(Boolean).join(" · ");
    $("c-sum").textContent = c.summary || "";
    $("c-pace").textContent = "Voice: " + paceWord(c);
    const prev = list[mod(state.ci - 1, list.length)], next = list[mod(state.ci + 1, list.length)];
    $("c-peek").textContent = list.length > 1 ? "‹ " + prev.name + "   ·   " + next.name + " ›" : "";
    lock.disabled = false;
    lock.textContent = "Lock in " + c.name;
    lock.setAttribute("aria-label", "Lock in " + c.name + " as the celebrity");
    $("c-count").textContent = list.length === state.celebs.length ? state.celebs.length + " celebrities" : list.length + " of " + state.celebs.length + " celebrities";
  }

  function renderSuggest(q) {
    const box = $("c-suggest");
    if (!q) { box.hidden = true; box.innerHTML = ""; return; }
    const hits = state.cList.slice(0, 6);
    box.innerHTML = "";
    hits.forEach(function (c, i) {
      const b = document.createElement("button");
      b.type = "button"; b.setAttribute("role", "option"); b.className = "sug";
      b.textContent = c.name;
      b.addEventListener("click", function () { state.ci = i; renderCeleb(); $("c-carousel").focus({ preventScroll: true }); });
      box.appendChild(b);
    });
    box.hidden = hits.length === 0;
  }

  function buildChips() {
    const cats = {};
    state.celebs.forEach(function (c) { if (c.category) cats[c.category] = (cats[c.category] || 0) + 1; });
    const wrap = $("c-chips");
    wrap.innerHTML = "";
    function chip(key, label) {
      const b = document.createElement("button");
      b.type = "button"; b.className = "chip" + (state.cat === key ? " on" : ""); b.textContent = label;
      b.setAttribute("aria-pressed", state.cat === key ? "true" : "false");
      b.addEventListener("click", function () { state.cat = key; buildChips(); filterCelebs(); });
      wrap.appendChild(b);
    }
    chip("", "All");
    Object.keys(cats).sort(function (a, b) { return cats[b] - cats[a]; }).forEach(function (k) { chip(k, CAT[k] || k); });
  }

  function lockCeleb() {
    const c = state.cList[state.ci];
    if (!c) return;
    state.locked.celeb = c;
    // a locked text that no longer fits this voice is dropped
    if (state.locked.quote && secsFor(state.locked.quote, c) > MAX_S) state.locked.quote = null;
    setStep(2);
  }

  /* ---------- step 2: quotes ---------- */
  function filterQuotes(keepId) {
    const q = norm($("q-search").value), fit = $("q-fit").checked, sort = $("q-sort").value;
    const c = state.locked.celeb;
    const keep = keepId || (state.qList[state.qi] && state.qList[state.qi].id);
    let list = state.quotes.filter(function (x) {
      if (fit && c && secsFor(x, c) > MAX_S) return false;
      if (!q) return true;
      const hay = norm(x.text + " " + x.author + " " + x.work + " " + x.year);
      return q.split(" ").every(function (t) { return hay.indexOf(t) !== -1; });
    });
    if (sort === "short") list = list.slice().sort(function (a, b) { return a.word_count - b.word_count || a.rank - b.rank; });
    else if (sort === "long") list = list.slice().sort(function (a, b) { return b.word_count - a.word_count || a.rank - b.rank; });
    state.qList = list;
    const at = keep ? list.findIndex(function (x) { return x.id === keep; }) : -1;
    state.qi = at >= 0 ? at : 0;
    renderQuote();
  }

  function renderQuote() {
    const list = state.qList, x = list[state.qi], c = state.locked.celeb;
    const lock = $("q-lock"), warn = $("q-warn");
    $("q-count").textContent = list.length + " of " + state.quotes.length + " quotes" + (list.length ? "  ·  " + (state.qi + 1) + " of " + list.length : "");
    if (!x) {
      $("q-rank").textContent = "";
      $("q-text").textContent = "No quotes match.";
      $("q-attrib").textContent = ""; $("q-pace").textContent = "";
      lock.disabled = true; lock.textContent = "Lock in this text"; warn.textContent = "Clear the search, or untick the fit filter.";
      return;
    }
    $("q-rank").textContent = "#" + x.rank + " of " + x.pool_size + " most recognized";
    $("q-rank").title = "Our estimate of how widely recognized this line is. Not survey data.";
    $("q-text").textContent = "“" + x.text + "”";
    $("q-attrib").textContent = "— " + [x.author, x.work, x.year].join(", ");
    const s = c ? secsFor(x, c) : 0;
    $("q-pace").textContent = c ? "About " + Math.round(s) + " s at " + c.name + "’s pace" : "";
    const tooLong = c && s > MAX_S;
    lock.disabled = !!tooLong;
    lock.textContent = "Lock in this text";
    lock.setAttribute("aria-label", "Lock in this quote by " + x.author);
    warn.textContent = tooLong ? "Too long for this voice: about " + Math.round(s) + " s, but takes max out at 21 s. Pick a shorter line." : "Swipe, tap the arrows or use your arrow keys.";
  }

  function lockQuote() {
    const x = state.qList[state.qi];
    if (!x || ($("q-lock").disabled)) return;
    state.locked.quote = x;
    setStep(3);
  }

  /* ---------- step 3: record ---------- */
  function buildCard() {
    const c = state.locked.celeb, x = state.locked.quote;
    return Object.assign({}, c, {
      phrase: x.text, phrase_source: x.source, author: x.author, work: x.work, year: x.year, basis: x.basis,
      rank: x.rank, pool_size: x.pool_size, source_url: x.source_url, quote_id: x.id, has_reference: false
    });
  }

  function renderReady() {
    const c = state.locked.celeb, x = state.locked.quote;
    $("r-name").textContent = "As " + c.name;
    $("r-rank").textContent = "#" + x.rank + " of " + x.pool_size + " most recognized";
    $("r-text").textContent = "“" + x.text + "”";
    $("r-attrib").textContent = "— " + [x.author, x.work, x.year].join(", ");
    $("r-pace").textContent = "About " + Math.round(secsFor(x, c)) + " s at " + c.name + "’s pace";
  }

  /* ---------- steps ---------- */
  function setStep(n) {
    if (n === 2 && !state.locked.celeb) n = 1;
    if (n === 3 && !(state.locked.celeb && state.locked.quote)) n = state.locked.celeb ? 2 : 1;
    state.step = n;
    [1, 2, 3].forEach(function (i) { $("step-" + i).hidden = i !== n; });
    document.querySelectorAll("#steps .step").forEach(function (b) {
      const i = Number(b.getAttribute("data-step"));
      b.classList.toggle("on", i === n);
      b.classList.toggle("done", i < n);
      if (i === n) b.setAttribute("aria-current", "step"); else b.removeAttribute("aria-current");
      b.disabled = i > 1 && !(i === 2 ? state.locked.celeb : (state.locked.celeb && state.locked.quote));
    });
    const bar = $("locked-bar");
    const parts = [];
    if (state.locked.celeb) parts.push("<span class='lk'>🔒 " + escapeHtml(state.locked.celeb.name) + "</span>");
    if (state.locked.quote && n === 3) parts.push("<span class='lk'>🔒 #" + state.locked.quote.rank + " " + escapeHtml(state.locked.quote.author) + "</span>");
    bar.innerHTML = parts.join("");
    bar.hidden = parts.length === 0 || n === 1;
    if (n === 2) { filterQuotes(state.locked.quote && state.locked.quote.id); $("q-carousel").focus({ preventScroll: true }); }
    if (n === 3) renderReady();
    if (n === 1) $("c-carousel").focus({ preventScroll: true });
    try { history.replaceState(null, "", "#" + ["", "celebrity", "text", "record"][n]); } catch (e) {}
    window.scrollTo(0, 0);
  }

  function escapeHtml(s) { return String(s).replace(/[&<>"]/g, function (m) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[m]; }); }

  /* ---------- boot ---------- */
  const cp = makePicker({ box: "c-carousel", card: "c-card", prev: "c-prev", next: "c-next",
    count: function () { return state.cList.length; }, getIndex: function () { return state.ci; },
    setIndex: function (i) { state.ci = i; }, render: renderCeleb, lock: lockCeleb });
  const qp = makePicker({ box: "q-carousel", card: "q-card", prev: "q-prev", next: "q-next",
    count: function () { return state.qList.length; }, getIndex: function () { return state.qi; },
    setIndex: function (i) { state.qi = i; }, render: renderQuote, lock: lockQuote });

  $("c-lock").addEventListener("click", lockCeleb);
  $("q-lock").addEventListener("click", lockQuote);
  $("c-search").addEventListener("input", function () { filterCelebs(); });
  $("q-search").addEventListener("input", function () { filterQuotes(); });
  $("q-fit").addEventListener("change", function () { filterQuotes(); });
  $("q-sort").addEventListener("change", function () { filterQuotes(); });
  $("q-back").addEventListener("click", function () { setStep(1); });
  $("r-change-c").addEventListener("click", function () { setStep(1); });
  $("r-change-q").addEventListener("click", function () { setStep(2); });
  document.querySelectorAll("#steps .step").forEach(function (b) {
    b.addEventListener("click", function () { if (!b.disabled) setStep(Number(b.getAttribute("data-step"))); });
  });
  $("r-go").addEventListener("click", function () {
    if (!(state.locked.celeb && state.locked.quote) || !window.ImpressionRecord) return;
    window.ImpressionRecord.run(buildCard(), "create");
  });

  Promise.all([
    fetch("/api/create/celebrities").then(function (r) { return r.json(); }),
    fetch("/api/create/quotes").then(function (r) { return r.json(); })
  ]).then(function (res) {
    state.celebs = res[0].celebrities || [];
    if (state.celebs.length) $("c-search").placeholder = "Search " + state.celebs.length + " names";
    state.quotes = res[1].quotes || [];
    state.cList = state.celebs.slice();
    const want = new URLSearchParams(location.search).get("celeb");
    const at = want ? state.cList.findIndex(function (c) { return c.id === want; }) : -1;
    state.ci = at >= 0 ? at : 0;
    buildChips();
    renderCeleb();
    window.ImpressionCreateState = state;                    // read by tests and the screenshot script
  }).catch(function (err) {
    if (window.console) console.error("create: celebrity picker failed", err);
    $("c-name").textContent = "Couldn't load the celebrity list";
    $("c-sum").textContent = "Check your connection and reload.";
  });
})();
