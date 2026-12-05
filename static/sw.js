'use strict';
// Network first: index.html and the hashed JS/CSS are always fetched fresh when
// online; the cache is only an offline fallback. (The map seed comes from
// Math.random() at page load, so even an offline reload draws a new map.)
var CACHE = 'aarrekartta-v11';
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
  'audio/music-shanty-fanfare.ogg',
  'audio/music-shanty-march.ogg',
  'audio/music-storm.ogg',
  'audio/music-tavern.ogg',
  'audio/music-treasure.ogg',
  'audio/music-voyage.ogg',
  'audio/sfx-balloon.ogg',
  'audio/sfx-coin-flip.ogg',
  'audio/sfx-coin-gain.ogg',
  'audio/sfx-dice-roll.ogg',
  'audio/sfx-pirates.ogg',
  'audio/sfx-win-fanfare.ogg',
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
  'menu/coin-jyvaskyla.webp',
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
  'themes/moon/audio/music-menu.ogg',
  'themes/moon/audio/music-tension.ogg',
  'themes/moon/audio/music-treasure.ogg',
  'themes/moon/audio/sfx-coin-flip.ogg',
  'themes/moon/audio/sfx-coin-gain.ogg',
  'themes/moon/audio/sfx-comet-take.ogg',
  'themes/moon/audio/sfx-dice-roll.ogg',
  'themes/moon/audio/sfx-lander.ogg',
  'themes/moon/audio/sfx-win-fanfare.ogg',
  'themes/jyvaskyla/balloon.svg',
  'themes/jyvaskyla/board-sea.svg',
  'themes/jyvaskyla/coin-back.svg',
  'themes/jyvaskyla/coin-birch.svg',
  'themes/jyvaskyla/coin-blank.svg',
  'themes/jyvaskyla/coin-emerald.svg',
  'themes/jyvaskyla/coin-face-down.svg',
  'themes/jyvaskyla/coin-horseshoe.svg',
  'themes/jyvaskyla/coin-lake.svg',
  'themes/jyvaskyla/coin-lantern.svg',
  'themes/jyvaskyla/coin-pine.svg',
  'themes/jyvaskyla/coin-pirates.svg',
  'themes/jyvaskyla/coin-ruby.svg',
  'themes/jyvaskyla/coin-topaz.svg',
  'themes/jyvaskyla/coin-treasure.svg',
  'themes/jyvaskyla/coin-treasuremap.svg',
  'themes/jyvaskyla/compass-rose.svg',
  'themes/jyvaskyla/frame.svg',
  'themes/jyvaskyla/island-forest.svg',
  'themes/jyvaskyla/island-palm.svg',
  'themes/jyvaskyla/island-rock.svg',
  'themes/jyvaskyla/island-rocky.svg',
  'themes/jyvaskyla/island-shore.svg',
  'themes/jyvaskyla/island-small.svg',
  'themes/jyvaskyla/loon.svg',
  'themes/jyvaskyla/party-walk.svg',
  'themes/jyvaskyla/piece-boat.svg',
  'themes/jyvaskyla/piece-hiker-walk.svg',
  'themes/jyvaskyla/piece-hiker.svg',
  'themes/jyvaskyla/port-church.svg',
  'themes/jyvaskyla/port-cottage.svg',
  'themes/jyvaskyla/port-fort.svg',
  'themes/jyvaskyla/port-tower.svg',
  'themes/jyvaskyla/port-town.svg',
  'themes/jyvaskyla/sea-monster.svg',
  'themes/jyvaskyla/sea-tile.svg',
  'themes/jyvaskyla/ship-sketch.svg',
  'themes/jyvaskyla/ship.svg',
  'themes/jyvaskyla/steamer.svg',
  'themes/jyvaskyla/theme.css',
  'themes/jyvaskyla/x-mark.svg',
  'themes/jyvaskyla/audio/music-main.ogg',
  'themes/jyvaskyla/audio/music-menu.ogg',
  'themes/jyvaskyla/audio/music-tension.ogg',
  'themes/jyvaskyla/audio/music-treasure.ogg',
  'themes/jyvaskyla/audio/sfx-balloon.ogg',
  'themes/jyvaskyla/audio/sfx-coin-flip.ogg',
  'themes/jyvaskyla/audio/sfx-coin-gain.ogg',
  'themes/jyvaskyla/audio/sfx-dice-roll.ogg',
  'themes/jyvaskyla/audio/sfx-pirates.ogg',
  'themes/jyvaskyla/audio/sfx-win-fanfare.ogg'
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
