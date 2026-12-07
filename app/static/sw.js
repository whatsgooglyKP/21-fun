/* 21-fun service worker: caches the app shell only.
 * NEVER caches: non-GET requests, /api/*, /media/*, /admin/*, /references/*, or anything cross-origin.
 * Uploads (POST /api/take) and audio always go straight to the network. */
const VERSION = "v6";
const SHELL_CACHE = "21fun-shell-" + VERSION;
const PAGE_CACHE = "21fun-pages-" + VERSION;
const SHELL = [
  "/offline",
  "/static/style.css",
  "/static/app.js",
  "/static/swipe.js",
  "/static/karaoke.js",
  "/static/silence.js",
  "/static/pwa.js",
  "/static/buzzer.wav",
  "/static/manifest.webmanifest",
  "/static/icons/icon-192.png",
  "/static/icons/icon-512.png",
];
const NEVER = [/^\/api\//, /^\/media\//, /^\/admin\//, /^\/references\//, /^\/health/];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(SHELL_CACHE).then((c) => c.addAll(SHELL)).then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => k.startsWith("21fun-") && k !== SHELL_CACHE && k !== PAGE_CACHE)
        .map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", (event) => {
  const req = event.request;
  if (req.method !== "GET") return;                       // uploads, votes, consent: network only
  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;
  if (NEVER.some((re) => re.test(url.pathname))) return;  // API / audio: network only
  if (req.headers.has("range")) return;                   // media range requests: network only

  if (req.mode === "navigate") {
    // Network first so tabs are always fresh; fall back to the last copy, then the offline page.
    event.respondWith(
      fetch(req).then((res) => {
        if (res.ok) { const copy = res.clone(); caches.open(PAGE_CACHE).then((c) => c.put(req, copy)); }
        return res;
      }).catch(() => caches.match(req).then((hit) => hit || caches.match("/offline")))
    );
    return;
  }

  if (url.pathname.startsWith("/static/")) {
    // Stale-while-revalidate for static shell assets.
    event.respondWith(
      caches.open(SHELL_CACHE).then((cache) =>
        cache.match(req).then((hit) => {
          const net = fetch(req).then((res) => { if (res.ok) cache.put(req, res.clone()); return res; }).catch(() => hit);
          return hit || net;
        })
      )
    );
  }
});
