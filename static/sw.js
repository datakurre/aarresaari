'use strict';
// Network first: index.html and the hashed JS/CSS are always fetched fresh when
// online; the cache is only an offline fallback. (The map seed comes from
// Math.random() at page load, so even an offline reload draws a new map.)
var CACHE = 'aarrekartta-v13';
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
  'audio/music-shanty-chorus.ogg',
  'audio/music-shanty-chorus.m4a',
  'audio/music-shanty-fanfare.ogg',
  'audio/music-shanty-fanfare.m4a',
  'audio/music-shanty-march.ogg',
  'audio/music-shanty-march.m4a',
  'audio/music-storm.ogg',
  'audio/music-storm.m4a',
  'audio/music-tavern.ogg',
  'audio/music-tavern.m4a',
  'audio/music-treasure.ogg',
  'audio/music-treasure.m4a',
  'audio/music-voyage.ogg',
  'audio/music-voyage.m4a',
  'audio/sfx-balloon.ogg',
  'audio/sfx-balloon.m4a',
  'audio/sfx-coin-flip.ogg',
  'audio/sfx-coin-flip.m4a',
  'audio/sfx-coin-gain.ogg',
  'audio/sfx-coin-gain.m4a',
  'audio/sfx-dice-roll.ogg',
  'audio/sfx-dice-roll.m4a',
  'audio/sfx-pirates.ogg',
  'audio/sfx-pirates.m4a',
  'audio/sfx-win-fanfare.ogg',
  'audio/sfx-win-fanfare.m4a',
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
  'themes/moon/theme.css',
  'themes/moon/audio/music-main.ogg',
  'themes/moon/audio/music-main.m4a',
  'themes/moon/audio/music-menu.ogg',
  'themes/moon/audio/music-menu.m4a',
  'themes/moon/audio/music-tension.ogg',
  'themes/moon/audio/music-tension.m4a',
  'themes/moon/audio/music-treasure.ogg',
  'themes/moon/audio/music-treasure.m4a',
  'themes/moon/audio/sfx-coin-flip.ogg',
  'themes/moon/audio/sfx-coin-flip.m4a',
  'themes/moon/audio/sfx-coin-gain.ogg',
  'themes/moon/audio/sfx-coin-gain.m4a',
  'themes/moon/audio/sfx-comet-take.ogg',
  'themes/moon/audio/sfx-comet-take.m4a',
  'themes/moon/audio/sfx-dice-roll.ogg',
  'themes/moon/audio/sfx-dice-roll.m4a',
  'themes/moon/audio/sfx-lander.ogg',
  'themes/moon/audio/sfx-lander.m4a',
  'themes/moon/audio/sfx-win-fanfare.ogg',
  'themes/moon/audio/sfx-win-fanfare.m4a'
];

self.addEventListener('install', function (event) {
  event.waitUntil(
    caches.open(CACHE)
      .then(function (c) { return c.addAll(SHELL); })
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

self.addEventListener('fetch', function (event) {
  var req = event.request;
  if (req.method !== 'GET') return;
  var url = new URL(req.url);
  if (url.origin !== self.location.origin) return;
  event.respondWith(
    fetch(req).then(function (res) {
      if (res && res.ok) {
        var copy = res.clone();
        caches.open(CACHE).then(function (c) { return c.put(req, copy); });
      }
      return res;
    }).catch(function () {
      return caches.match(req).then(function (hit) {
        if (hit) return hit;
        if (req.mode === 'navigate') return caches.match('index.html');
        return Response.error();
      });
    })
  );
});
