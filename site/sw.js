// Sanivius offline support. Pages and data: network first, falling back to the last copy saved here when offline.
// Icons and other files: saved copy first. Other websites (fonts, story images) are not stored.
// Phone notifications are delivered by OneSignal's worker code, loaded into this one service worker.
try { importScripts('https://cdn.onesignal.com/sdks/web/v16/OneSignalSDK.sw.js'); } catch (e) { /* offline or blocked: the site still works */ }
var CACHE = 'sanivius-v157';

// Number on the app icon (iPhone and Android home screen apps, desktop Chrome/Edge apps): each phone notification adds one;
// opening Sanivius sets it to the unread count shown on the bell. Kept in IndexedDB because a worker has no localStorage.
function badgeCount(update) {
  return new Promise(function (res) {
    try {
      var r = indexedDB.open('sanivius-badge', 1);
      r.onupgradeneeded = function () { r.result.createObjectStore('kv'); };
      r.onsuccess = function () {
        var tx = r.result.transaction('kv', 'readwrite'), st = tx.objectStore('kv'), g = st.get('n');
        g.onsuccess = function () { var n = Math.max(0, update(g.result || 0)); st.put(n, 'n'); tx.oncomplete = function () { res(n); }; };
        tx.onerror = function () { res(0); };
      };
      r.onerror = function () { res(0); };
    } catch (e) { res(0); }
  });
}
function showBadge(n) {
  var nav = self.navigator;
  if (!nav || !nav.setAppBadge) return Promise.resolve();
  return (n > 0 ? nav.setAppBadge(n) : nav.clearAppBadge()).catch(function () {});
}
self.addEventListener('push', function (e) {
  e.waitUntil(badgeCount(function (n) { return n + 1; }).then(showBadge));
});
self.addEventListener('message', function (e) {
  // The page sets the icon number itself; here we only remember it, so the next notification adds one to the right count.
  if (e.data && e.data.sanivius === 'badge') e.waitUntil(badgeCount(function () { return +e.data.n || 0; }));
});
var SHELL = ['./', 'index.html', 'about.html', 'methodology.html', 'privacy.html', 'manifest.webmanifest',
  'icons/icon-192.png', 'icons/icon-512.png', 'icons/apple-touch-icon.png', 'icons/favicon-32.png'];

self.addEventListener('install', function (e) {
  e.waitUntil(caches.open(CACHE).then(function (c) { return c.addAll(SHELL); }).then(function () { return self.skipWaiting(); }));
});

self.addEventListener('activate', function (e) {
  e.waitUntil(caches.keys().then(function (keys) {
    return Promise.all(keys.filter(function (k) { return k !== CACHE; }).map(function (k) { return caches.delete(k); }));
  }).then(function () { return self.clients.claim(); }).then(function () {
    return self.clients.matchAll({ type: 'window' }).then(function (cs) { cs.forEach(function (c) { c.postMessage({ sanivius: 'version', v: CACHE }); }); });
  }));
});

// Pages ask which version is running, so an open page can offer "Refresh" after an update.
self.addEventListener('message', function (e) {
  if (e.data && e.data.sanivius === 'version?' && e.source) e.source.postMessage({ sanivius: 'version', v: CACHE });
});

self.addEventListener('fetch', function (e) {
  var req = e.request, url = new URL(req.url);
  if (req.method !== 'GET' || url.origin !== self.location.origin) return;
  if (url.pathname.indexOf('/video/') >= 0 || /\.(mp4|vtt)$/.test(url.pathname)) return;  // videos stream straight from the site (range requests), never stored here
  var fresh = req.mode === 'navigate' || /\.(html|json|xml)$/.test(url.pathname) || url.pathname.endsWith('/');
  if (fresh) {
    e.respondWith(fetch(req).then(function (res) {
      if (res.ok) { var copy = res.clone(); caches.open(CACHE).then(function (c) { c.put(req, copy); }); }
      return res;
    }).catch(function () {
      return caches.match(req, { ignoreSearch: true }).then(function (hit) {
        return hit || (req.mode === 'navigate' ? caches.match('./') : Response.error());
      });
    }));
  } else {
    e.respondWith(caches.match(req).then(function (hit) {
      return hit || fetch(req).then(function (res) {
        if (res.ok) { var copy = res.clone(); caches.open(CACHE).then(function (c) { c.put(req, copy); }); }
        return res;
      });
    }));
  }
});
