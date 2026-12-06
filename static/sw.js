'use strict';
// Network first: index.html and the hashed JS/CSS are always fetched fresh when
// online; the cache is only an offline fallback. (The map seed comes from
// Math.random() at page load, so even an offline reload draws a new map.)
//
// Install precaches the shell, all map/menu art, and the Christmas, jungle,
// martian and subnautical soundtracks.
// Pirate and moon audio still cache on first use. The event postcards
// (postcards/<theme>/<slug>-landscape.webp) are not precached either: each is
// stored the first time it is shown (network first, below), so a card added
// later needs no list change here. Offline, a card never shown before fails
// to load and the game skips it. The album stamps reuse these same card
// pictures (an earned stamp's card was shown, so it is cached). Bump CACHE whenever a file
// under static/ is added, renamed or changed, including audio.
var CACHE = 'aarrekartta-v22';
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
  'coins/faces/christmas-blank.webp',
  'coins/faces/christmas-emerald.webp',
  'coins/faces/christmas-horseshoe.webp',
  'coins/faces/christmas-pirates.webp',
  'coins/faces/christmas-ruby.webp',
  'coins/faces/christmas-topaz.webp',
  'coins/faces/christmas-treasure.webp',
  'coins/faces/christmas-blank-256.webp',
  'coins/faces/christmas-emerald-256.webp',
  'coins/faces/christmas-horseshoe-256.webp',
  'coins/faces/christmas-pirates-256.webp',
  'coins/faces/christmas-ruby-256.webp',
  'coins/faces/christmas-topaz-256.webp',
  'coins/faces/christmas-treasure-256.webp',
  'coins/faces/jungle-blank.webp',
  'coins/faces/jungle-emerald.webp',
  'coins/faces/jungle-horseshoe.webp',
  'coins/faces/jungle-pirates.webp',
  'coins/faces/jungle-ruby.webp',
  'coins/faces/jungle-topaz.webp',
  'coins/faces/jungle-treasure.webp',
  'coins/faces/jungle-blank-256.webp',
  'coins/faces/jungle-emerald-256.webp',
  'coins/faces/jungle-horseshoe-256.webp',
  'coins/faces/jungle-pirates-256.webp',
  'coins/faces/jungle-ruby-256.webp',
  'coins/faces/jungle-topaz-256.webp',
  'coins/faces/jungle-treasure-256.webp',
  'coins/faces/martian-blank.webp',
  'coins/faces/martian-emerald.webp',
  'coins/faces/martian-horseshoe.webp',
  'coins/faces/martian-pirates.webp',
  'coins/faces/martian-ruby.webp',
  'coins/faces/martian-topaz.webp',
  'coins/faces/martian-treasure.webp',
  'coins/faces/martian-blank-256.webp',
  'coins/faces/martian-emerald-256.webp',
  'coins/faces/martian-horseshoe-256.webp',
  'coins/faces/martian-pirates-256.webp',
  'coins/faces/martian-ruby-256.webp',
  'coins/faces/martian-topaz-256.webp',
  'coins/faces/martian-treasure-256.webp',
  'coins/faces/subnautical-blank.webp',
  'coins/faces/subnautical-emerald.webp',
  'coins/faces/subnautical-horseshoe.webp',
  'coins/faces/subnautical-pirates.webp',
  'coins/faces/subnautical-ruby.webp',
  'coins/faces/subnautical-topaz.webp',
  'coins/faces/subnautical-treasure.webp',
  'coins/faces/subnautical-blank-256.webp',
  'coins/faces/subnautical-emerald-256.webp',
  'coins/faces/subnautical-horseshoe-256.webp',
  'coins/faces/subnautical-pirates-256.webp',
  'coins/faces/subnautical-ruby-256.webp',
  'coins/faces/subnautical-topaz-256.webp',
  'coins/faces/subnautical-treasure-256.webp',
  'menu/backdrop.webp',
  'menu/coin-moon.webp',
  'menu/coin-pirate.webp',
  'menu/coin-christmas.webp',
  'menu/coin-jungle.webp',
  'menu/coin-martian.webp',
  'menu/coin-subnautical.webp',
  'themes/christmas/audio/music-menu.ogg',
  'themes/christmas/audio/music-menu.m4a',
  'themes/christmas/audio/music-main.ogg',
  'themes/christmas/audio/music-main.m4a',
  'themes/christmas/audio/music-treasure.ogg',
  'themes/christmas/audio/music-treasure.m4a',
  'themes/christmas/audio/music-tension.ogg',
  'themes/christmas/audio/music-tension.m4a',
  'themes/christmas/audio/sfx-dice-roll.ogg',
  'themes/christmas/audio/sfx-dice-roll.m4a',
  'themes/christmas/audio/sfx-coin-flip.ogg',
  'themes/christmas/audio/sfx-coin-flip.m4a',
  'themes/christmas/audio/sfx-coin-gain.ogg',
  'themes/christmas/audio/sfx-coin-gain.m4a',
  'themes/christmas/audio/sfx-snowstorm.ogg',
  'themes/christmas/audio/sfx-snowstorm.m4a',
  'themes/christmas/audio/sfx-balloon.ogg',
  'themes/christmas/audio/sfx-balloon.m4a',
  'themes/christmas/audio/sfx-win-fanfare.ogg',
  'themes/christmas/audio/sfx-win-fanfare.m4a',
  'themes/christmas/balloon.svg',
  'themes/christmas/coin-back.svg',
  'themes/christmas/coin-pirates.svg',
  'themes/christmas/coin-treasure.svg',
  'themes/christmas/coin-treasuremap.svg',
  'themes/christmas/compass-rose.svg',
  'themes/christmas/frame.svg',
  'themes/christmas/frame.webp',
  'themes/christmas/island-palm.svg',
  'themes/christmas/island-rocky.svg',
  'themes/christmas/island-small.svg',
  'themes/christmas/party-walk.svg',
  'themes/christmas/port-fort.svg',
  'themes/christmas/port-town.svg',
  'themes/christmas/sea-tile.svg',
  'themes/christmas/ship.svg',
  'themes/christmas/theme.css',
  'themes/jungle/audio/music-menu.ogg',
  'themes/jungle/audio/music-menu.m4a',
  'themes/jungle/audio/music-main.ogg',
  'themes/jungle/audio/music-main.m4a',
  'themes/jungle/audio/music-treasure.ogg',
  'themes/jungle/audio/music-treasure.m4a',
  'themes/jungle/audio/music-tension.ogg',
  'themes/jungle/audio/music-tension.m4a',
  'themes/jungle/audio/sfx-dice-roll.ogg',
  'themes/jungle/audio/sfx-dice-roll.m4a',
  'themes/jungle/audio/sfx-coin-flip.ogg',
  'themes/jungle/audio/sfx-coin-flip.m4a',
  'themes/jungle/audio/sfx-coin-gain.ogg',
  'themes/jungle/audio/sfx-coin-gain.m4a',
  'themes/jungle/audio/sfx-monkeys.ogg',
  'themes/jungle/audio/sfx-monkeys.m4a',
  'themes/jungle/audio/sfx-balloon.ogg',
  'themes/jungle/audio/sfx-balloon.m4a',
  'themes/jungle/audio/sfx-win-fanfare.ogg',
  'themes/jungle/audio/sfx-win-fanfare.m4a',
  'themes/jungle/balloon.svg',
  'themes/jungle/coin-back.svg',
  'themes/jungle/coin-pirates.svg',
  'themes/jungle/coin-treasure.svg',
  'themes/jungle/coin-treasuremap.svg',
  'themes/jungle/compass-rose.svg',
  'themes/jungle/frame.svg',
  'themes/jungle/frame.webp',
  'themes/jungle/island-palm.svg',
  'themes/jungle/island-rocky.svg',
  'themes/jungle/island-small.svg',
  'themes/jungle/party-walk.svg',
  'themes/jungle/port-fort.svg',
  'themes/jungle/port-town.svg',
  'themes/jungle/sea-tile.svg',
  'themes/jungle/ship.svg',
  'themes/jungle/theme.css',
  'themes/martian/audio/music-menu.ogg',
  'themes/martian/audio/music-menu.m4a',
  'themes/martian/audio/music-main.ogg',
  'themes/martian/audio/music-main.m4a',
  'themes/martian/audio/music-treasure.ogg',
  'themes/martian/audio/music-treasure.m4a',
  'themes/martian/audio/music-tension.ogg',
  'themes/martian/audio/music-tension.m4a',
  'themes/martian/audio/sfx-dice-roll.ogg',
  'themes/martian/audio/sfx-dice-roll.m4a',
  'themes/martian/audio/sfx-coin-flip.ogg',
  'themes/martian/audio/sfx-coin-flip.m4a',
  'themes/martian/audio/sfx-coin-gain.ogg',
  'themes/martian/audio/sfx-coin-gain.m4a',
  'themes/martian/audio/sfx-dust-storm.ogg',
  'themes/martian/audio/sfx-dust-storm.m4a',
  'themes/martian/audio/sfx-balloon.ogg',
  'themes/martian/audio/sfx-balloon.m4a',
  'themes/martian/audio/sfx-win-fanfare.ogg',
  'themes/martian/audio/sfx-win-fanfare.m4a',
  'themes/martian/balloon.svg',
  'themes/martian/coin-back.svg',
  'themes/martian/coin-pirates.svg',
  'themes/martian/coin-treasure.svg',
  'themes/martian/coin-treasuremap.svg',
  'themes/martian/compass-rose.svg',
  'themes/martian/frame.svg',
  'themes/martian/frame.webp',
  'themes/martian/island-palm.svg',
  'themes/martian/island-rocky.svg',
  'themes/martian/island-small.svg',
  'themes/martian/party-walk.svg',
  'themes/martian/port-fort.svg',
  'themes/martian/port-town.svg',
  'themes/martian/sea-tile.svg',
  'themes/martian/ship.svg',
  'themes/martian/theme.css',
  'themes/subnautical/audio/music-menu.ogg',
  'themes/subnautical/audio/music-menu.m4a',
  'themes/subnautical/audio/music-main.ogg',
  'themes/subnautical/audio/music-main.m4a',
  'themes/subnautical/audio/music-treasure.ogg',
  'themes/subnautical/audio/music-treasure.m4a',
  'themes/subnautical/audio/music-tension.ogg',
  'themes/subnautical/audio/music-tension.m4a',
  'themes/subnautical/audio/sfx-dice-roll.ogg',
  'themes/subnautical/audio/sfx-dice-roll.m4a',
  'themes/subnautical/audio/sfx-coin-flip.ogg',
  'themes/subnautical/audio/sfx-coin-flip.m4a',
  'themes/subnautical/audio/sfx-coin-gain.ogg',
  'themes/subnautical/audio/sfx-coin-gain.m4a',
  'themes/subnautical/audio/sfx-undertow.ogg',
  'themes/subnautical/audio/sfx-undertow.m4a',
  'themes/subnautical/audio/sfx-balloon.ogg',
  'themes/subnautical/audio/sfx-balloon.m4a',
  'themes/subnautical/audio/sfx-win-fanfare.ogg',
  'themes/subnautical/audio/sfx-win-fanfare.m4a',
  'themes/subnautical/balloon.svg',
  'themes/subnautical/coin-back.svg',
  'themes/subnautical/coin-pirates.svg',
  'themes/subnautical/coin-treasure.svg',
  'themes/subnautical/coin-treasuremap.svg',
  'themes/subnautical/compass-rose.svg',
  'themes/subnautical/frame.svg',
  'themes/subnautical/frame.webp',
  'themes/subnautical/island-palm.svg',
  'themes/subnautical/island-rocky.svg',
  'themes/subnautical/island-small.svg',
  'themes/subnautical/party-walk.svg',
  'themes/subnautical/port-fort.svg',
  'themes/subnautical/port-town.svg',
  'themes/subnautical/sea-tile.svg',
  'themes/subnautical/ship.svg',
  'themes/subnautical/theme.css',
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
