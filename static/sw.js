'use strict';
// Network first: index.html and the hashed JS/CSS are always fetched fresh when
// online; the cache is only an offline fallback. (The map seed comes from
// Math.random() at page load, so even an offline reload draws a new map.)
//
// Install precaches only SHELL (page, manifest, icons, art and menu images)
// plus the hashed JS/CSS entry that index.html links. Audio (.ogg/.m4a) is
// never precached: src/audio.js asks for one format only, and each file it
// asks for is stored on first use and then served cache first, so a theme
// already played keeps its sounds offline. Bump CACHE whenever a file under
// static/ is added, renamed or changed, audio included.
var CACHE = 'aarrekartta-v15';
var SHELL = [
  './', 'index.html', 'manifest.webmanifest',
  'icons/icon-192.png', 'icons/icon-512.png', 'icons/maskable-512.png',
  'art/balloon.svg',
  'art/coin-blank.svg',
  'art/coin-emerald.svg',
  'art/coin-face-down.svg',
  'art/coin-horseshoe.svg',
  'art/coin-pirates.svg',
  'art/coin-ruby.svg',
  'art/coin-topaz.svg',
  'art/coin-treasure.svg',
  'art/coin-treasuremap.svg',
  'art/compass-rose.svg',
  'art/die-face-1.svg',
  'art/die-face-2.svg',
  'art/die-face-3.svg',
  'art/die-face-4.svg',
  'art/die-face-5.svg',
  'art/die-face-6.svg',
  'art/frame.svg',
  'art/frame.webp',
  'art/island-palm.svg',
  'art/island-rocky.svg',
  'art/island-small.svg',
  'art/party-walk.svg',
  'art/pirate-flag.svg',
  'art/port-fort.svg',
  'art/port-town.svg',
  'art/sea-monster.svg',
  'art/sea-tile.svg',
  'art/ship-sketch.svg',
  'art/ship.svg',
  'art/x-mark.svg',
  'coins/moon-back.svg',
  'coins/pirate-back.svg',
  'coins/faces/moon-blank.webp',
  'coins/faces/moon-emerald.webp',
  'coins/faces/moon-gold.webp',
  'coins/faces/moon-horseshoe.webp',
  'coins/faces/moon-pirates.webp',
  'coins/faces/moon-ruby.webp',
  'coins/faces/moon-silver.webp',
  'coins/faces/moon-treasure.webp',
  'coins/faces/pirate-blank.webp',
  'coins/faces/pirate-emerald.webp',
  'coins/faces/pirate-horseshoe.webp',
  'coins/faces/pirate-pirates.webp',
  'coins/faces/pirate-ruby.webp',
  'coins/faces/pirate-topaz.webp',
  'coins/faces/pirate-treasure.webp',
  'coins/faces/moon-blank-256.webp',
  'coins/faces/moon-emerald-256.webp',
  'coins/faces/moon-gold-256.webp',
  'coins/faces/moon-horseshoe-256.webp',
  'coins/faces/moon-pirates-256.webp',
  'coins/faces/moon-ruby-256.webp',
  'coins/faces/moon-silver-256.webp',
  'coins/faces/moon-treasure-256.webp',
  'coins/faces/pirate-blank-256.webp',
  'coins/faces/pirate-emerald-256.webp',
  'coins/faces/pirate-horseshoe-256.webp',
  'coins/faces/pirate-pirates-256.webp',
  'coins/faces/pirate-ruby-256.webp',
  'coins/faces/pirate-topaz-256.webp',
  'coins/faces/pirate-treasure-256.webp',
  'menu/backdrop.webp',
  'menu/coin-moon.webp',
  'menu/coin-pirate.webp',
  'themes/moon/balloon-star.svg',
  'themes/moon/balloon.svg',
  'themes/moon/board-sea.svg',
  'themes/moon/coin-blank.svg',
  'themes/moon/coin-emerald.svg',
  'themes/moon/coin-face-down.svg',
  'themes/moon/coin-gold.svg',
  'themes/moon/coin-horseshoe.svg',
  'themes/moon/coin-pirates.svg',
  'themes/moon/coin-ruby.svg',
  'themes/moon/coin-silver.svg',
  'themes/moon/coin-topaz.svg',
  'themes/moon/coin-treasure.svg',
  'themes/moon/coin-treasuremap.svg',
  'themes/moon/compass-rose.svg',
  'themes/moon/frame.svg',
  'themes/moon/frame.webp',
  'themes/moon/island-crater.svg',
  'themes/moon/island-dome.svg',
  'themes/moon/island-palm.svg',
  'themes/moon/island-ridge.svg',
  'themes/moon/island-rocky.svg',
  'themes/moon/island-small.svg',
  'themes/moon/party-walk.svg',
  'themes/moon/piece-lander.svg',
  'themes/moon/piece-rover-walk.svg',
  'themes/moon/piece-rover.svg',
  'themes/moon/port-dome.svg',
  'themes/moon/port-fort.svg',
  'themes/moon/port-town.svg',
  'themes/moon/sea-tile.svg',
  'themes/moon/ship.svg',
  'themes/moon/theme.css'
];

// The hashed entry files (assets/index-*.js and .css) that index.html links.
function entryAssets(html) {
  var out = [];
  var re = /(?:src|href)="(?:\.\/)?(assets\/[^"]+)"/g;
  var m;
  while ((m = re.exec(html))) out.push(m[1]);
  return out;
}

self.addEventListener('install', function (event) {
  event.waitUntil(
    caches.open(CACHE)
      .then(function (c) {
        return c.addAll(SHELL)
          .then(function () { return c.match('index.html'); })
          .then(function (res) { return res ? res.text() : ''; })
          .then(function (html) { return c.addAll(entryAssets(html)); });
      })
      .then(function () { return self.skipWaiting(); })
  );
});

self.addEventListener('activate', function (event) {
  event.waitUntil(
    caches.keys()
      .then(function (keys) {
        return Promise.all(keys.filter(function (k) { return k !== CACHE; })
          .map(function (k) { return caches.delete(k); }));
      })
      .then(function () { return self.clients.claim(); })
  );
});

function store(event, req, res) {
  var copy = res.clone();
  event.waitUntil(caches.open(CACHE).then(function (c) { return c.put(req, copy); }));
}

// Audio: cache first. Fetched on first use, then served from the cache.
// Only a whole 200 reply is stored, never a 206 range reply.
function cacheFirst(event) {
  var req = event.request;
  return caches.match(req).then(function (hit) {
    if (hit) return hit;
    return fetch(req).then(function (res) {
      if (res && res.status === 200) store(event, req, res);
      return res;
    });
  });
}

// Everything else: network first, with the cache as the offline fallback.
function networkFirst(event) {
  var req = event.request;
  return fetch(req).then(function (res) {
    if (res && res.ok) store(event, req, res);
    return res;
  }).catch(function () {
    return caches.match(req).then(function (hit) {
      if (hit) return hit;
      if (req.mode === 'navigate') return caches.match('index.html');
      return Response.error();
    });
  });
}

self.addEventListener('fetch', function (event) {
  var req = event.request;
  if (req.method !== 'GET') return;
  var url = new URL(req.url);
  if (url.origin !== self.location.origin) return;
  if (/\.(ogg|m4a)$/.test(url.pathname)) {
    // A ranged request (from an <audio> element) is left to the network.
    if (req.headers.has('range')) return;
    event.respondWith(cacheFirst(event));
    return;
  }
  event.respondWith(networkFirst(event));
});
