/* PWA glue: registers the service worker and shows an Add-to-Home-screen hint. No tracking, no network calls. */
(function () {
  "use strict";
  var standalone = window.matchMedia("(display-mode: standalone)").matches || window.navigator.standalone === true
    || document.referrer.indexOf("android-app://") === 0;
  document.documentElement.classList.toggle("is-standalone", standalone);

  if ("serviceWorker" in navigator && (location.protocol === "https:" || location.hostname === "localhost" || location.hostname === "127.0.0.1")) {
    window.addEventListener("load", function () {
      navigator.serviceWorker.register("/sw.js", { scope: "/" }).catch(function () { /* non-fatal */ });
    });
  }

  var banner = document.getElementById("install-banner");
  if (!banner || standalone) return;
  var KEY = "21fun-install-dismissed";
  try { if (localStorage.getItem(KEY)) return; } catch (e) { /* storage blocked: still show once */ }

  var text = banner.querySelector(".install-text");
  var btn = banner.querySelector(".install-go");
  var close = banner.querySelector(".install-close");
  var deferred = null;

  function show() { banner.hidden = false; }
  function dismiss() {
    banner.hidden = true;
    try { localStorage.setItem(KEY, String(Date.now())); } catch (e) { /* ignore */ }
  }
  close.addEventListener("click", dismiss);

  window.addEventListener("beforeinstallprompt", function (e) {
    e.preventDefault();
    deferred = e;
    text.textContent = "Install ..2-1 fun on your phone for full-screen play.";
    btn.hidden = false;
    show();
  });
  btn.addEventListener("click", function () {
    if (!deferred) return;
    deferred.prompt();
    deferred.userChoice.finally(function () { deferred = null; dismiss(); });
  });
  window.addEventListener("appinstalled", dismiss);

  // Browsers without beforeinstallprompt (iOS Safari, Firefox): show a manual hint after a moment.
  setTimeout(function () {
    if (deferred || !banner.hidden) return;
    var ua = navigator.userAgent || "";
    var ios = /iphone|ipad|ipod/i.test(ua);
    text.textContent = ios
      ? "Add to Home Screen: tap Share, then \u201cAdd to Home Screen\u201d."
      : "Add to Home screen: open your browser menu (\u22EE) and tap \u201cInstall app\u201d or \u201cAdd to Home screen\u201d.";
    btn.hidden = true;
    show();
  }, 4000);
})();
