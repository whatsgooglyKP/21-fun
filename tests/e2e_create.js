// Real-browser run of Create Your Own on a phone-sized viewport (needs playwright + a Chrome).
// Run: NODE_PATH=<dir with playwright> node tests/e2e_create.js        SHOT_DIR=/some/dir to also save screenshots.
const assert = require("assert");
const { spawn } = require("child_process");
const fs = require("fs");
const os = require("os");
const path = require("path");
const http = require("http");
const { chromium } = require("playwright");

const ROOT = path.join(__dirname, "..");
const PORT = 8700 + Math.floor(Math.random() * 200);
const BASE = "http://127.0.0.1:" + PORT;
const SHOT = process.env.SHOT_DIR || "";
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "create-e2e-"));

function up() {
  return new Promise((res) => http.get(BASE + "/api/create/quotes", (r) => { r.resume(); res(r.statusCode === 200); }).on("error", () => res(false)));
}
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

(async () => {
  const server = spawn(path.join(ROOT, "venv/bin/python"), ["-m", "uvicorn", "app.main:create_app", "--factory", "--port", String(PORT)], {
    cwd: ROOT, stdio: "ignore",
    env: { ...process.env, DATABASE_PATH: path.join(tmp, "t.sqlite3"), RECORDINGS_DIR: path.join(tmp, "rec"), TAKE_STT: "none", LLM_PROVIDER: "mock", TTS_CACHE: path.join(tmp, "tts") },
  });
  let browser;
  try {
    for (let i = 0; i < 60 && !(await up()); i++) await sleep(500);
    assert(await up(), "server did not start");
    browser = await chromium.launch({ executablePath: process.env.CHROME || "/usr/bin/google-chrome", headless: true,
      args: ["--no-sandbox", "--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", "--autoplay-policy=no-user-gesture-required"] });
    const ctx = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true, permissions: ["microphone"] });
    const page = await ctx.newPage();
    const errors = [];
    page.on("pageerror", (e) => errors.push(String(e)));
    page.on("console", (m) => { if (m.type() === "error") { errors.push("console: " + m.text()); console.error("console:", m.text()); } });
    await page.addInitScript(() => {            // record the non-file fields of the upload (Playwright can't read multipart blobs)
      const f = window.fetch;
      window.fetch = function (url, opts) {
        try { if (String(url).endsWith("/api/take") && opts && opts.body instanceof FormData) { window.__take = {}; opts.body.forEach((v, k) => { if (typeof v === "string") window.__take[k] = v; }); } } catch (e) {}
        return f.apply(this, arguments);
      };
    });
    const shot = async (name) => { if (SHOT) await page.screenshot({ path: path.join(SHOT, name + ".png") }); };
    const txt = (sel) => page.locator(sel).innerText();

    // home → entry point
    await page.goto(BASE + "/", { waitUntil: "networkidle" });
    assert(await page.locator("#create-cta").isVisible(), "Create Your Own entry visible on home");
    await shot("00-home-create-entry");
    await page.click("#create-cta");
    await page.waitForURL("**/create");

    // step 1: celebrity picker
    await page.waitForFunction(() => !document.querySelector("#c-name").textContent.includes("Loading"));
    assert.strictEqual(await page.locator("#c-lock").isDisabled(), false);
    const first = await txt("#c-name");
    assert(/of (3[5-9]|4\d|50)$/.test((await txt("#c-pos")).trim()), "position shows x of the 35-50 roster: " + (await txt("#c-pos")));
    assert((await page.locator("#c-carousel .pick-card").count()) === 1, "only one celebrity card in the DOM");
    await page.click("#c-next");
    const second = await txt("#c-name");
    assert.notStrictEqual(first, second, "next button moves");
    await page.click("#c-prev");
    assert.strictEqual(await txt("#c-name"), first, "prev button moves back");
    await page.focus("#c-carousel");
    await page.keyboard.press("ArrowRight");
    assert.strictEqual(await txt("#c-name"), second, "arrow key moves");
    await page.keyboard.press("ArrowLeft");
    // touch swipe (left = next)
    const box = await page.locator("#c-card").boundingBox();
    const cx = box.x + box.width / 2, cy = box.y + box.height / 2;
    const cdp = await ctx.newCDPSession(page);
    const swipe = async (dx) => {
      await cdp.send("Input.dispatchTouchEvent", { type: "touchStart", touchPoints: [{ x: cx, y: cy }] });
      for (let i = 1; i <= 6; i++) await cdp.send("Input.dispatchTouchEvent", { type: "touchMove", touchPoints: [{ x: cx + (dx * i) / 6, y: cy }] });
      await cdp.send("Input.dispatchTouchEvent", { type: "touchEnd", touchPoints: [] });
      await sleep(250);
    };
    await swipe(-140);
    assert.strictEqual(await txt("#c-name"), second, "swipe left = next");
    await swipe(140);
    assert.strictEqual(await txt("#c-name"), first, "swipe right = previous");
    // search + filter
    await page.fill("#c-search", "Morgan Freeman");
    await page.waitForSelector("#c-suggest button");
    await page.click("#c-suggest button >> nth=0");
    assert.strictEqual(await txt("#c-name"), "Morgan Freeman");
    await page.fill("#c-search", "");
    await shot("01-create-celebrity-picker");
    const chips = page.locator("#c-chips button");
    assert((await chips.count()) >= 5, "category chips");
    await page.click("#c-lock");

    // step 2: text picker
    await page.waitForSelector("#step-2:not([hidden])");
    assert(await page.locator("#locked-bar").isVisible(), "locked celebrity shown");
    assert((await txt("#locked-bar")).includes("Morgan Freeman"));
    await page.waitForFunction(() => document.querySelector("#q-rank").textContent.includes("#"));
    assert((await txt("#q-rank")).includes("#1 of 100"), "ordered by rank, starts at #1: " + (await txt("#q-rank")));
    const q1 = await txt("#q-text");
    await page.click("#q-next");
    assert((await txt("#q-rank")).includes("#2 of 100") || (await txt("#q-rank")).includes("#2 "), "next quote is #2 " + (await txt("#q-rank")));
    await page.focus("#q-carousel");
    await page.keyboard.press("ArrowLeft");
    assert.strictEqual(await txt("#q-text"), q1);
    await page.fill("#q-search", "Gettysburg");
    await sleep(300);
    assert((await txt("#q-attrib")).includes("Lincoln"), "quote search filters: " + (await txt("#q-attrib")));
    await page.fill("#q-search", "");
    await sleep(300);
    assert((await txt("#q-rank")).includes("of 100 most recognized"), "clearing the search keeps your place");
    await page.focus("#q-carousel");
    await page.keyboard.press("Home");
    assert((await txt("#q-rank")).includes("#1 of 100"), "Home key jumps to #1");
    await shot("02-create-text-picker");
    // back button keeps the celebrity
    await page.click("#q-back");
    await page.waitForSelector("#step-1:not([hidden])");
    assert.strictEqual(await txt("#c-name"), "Morgan Freeman", "going back keeps the celebrity");
    await page.click("#c-lock");
    await page.waitForSelector("#step-2:not([hidden])");
    await page.click("#q-lock");

    // step 3: ready → record using the normal flow
    await page.waitForSelector("#step-3:not([hidden])");
    assert((await txt("#r-name")).includes("Morgan Freeman"));
    assert((await txt("#r-text")).length > 20 && (await txt("#r-attrib")).includes("Kennedy"), "locked quote shown with attribution");
    await shot("03-create-ready-to-record");
    await page.click("#r-go");
    await page.waitForSelector("#ov-count:not([hidden])", { timeout: 8000 });
    await shot("04-presidential-quote-card-countdown");
    assert((await txt("#ov-line")).toLowerCase().includes("ask not"), "overlay shows the locked quote, plain text");
    assert((await txt("#ov-attrib")).includes("#1 of 100"), "overlay attribution has the rank: " + (await txt("#ov-attrib")));
    await page.waitForSelector("#ov-stop", { timeout: 10000 });
    await sleep(3000);
    await page.click("#ov-stop");
    await page.waitForSelector("#ov-score-it", { timeout: 8000 });
    assert(await page.locator("#ov-do-over").isVisible(), "Score It? / Do-Over");
    await shot("05-score-it-or-do-over");
    await page.click("#ov-score-it");
    await page.waitForSelector("#ov-yes", { timeout: 60000 });
    assert(/\d/.test(await txt("#ov-score")), "a score is shown");
    const sent = await page.evaluate(() => window.__take);
    assert.strictEqual(sent.celebrity_id, "morgan-freeman");
    assert.strictEqual(sent.quote_id, "jfk-ask-not");
    assert.strictEqual(sent.origin, "create");
    await shot("06-create-score");
    await page.click("#ov-no");
    assert.deepStrictEqual(errors, [], "no page errors");
    console.log("e2e ok");
  } catch (e) {
    console.error(e && e.stack || e);
    process.exitCode = 1;
  } finally {
    if (browser) await browser.close();
    server.kill();
    fs.rmSync(tmp, { recursive: true, force: true });
  }
})();
