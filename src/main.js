import './style.css';
import './dice.css';
import './theme.css';
// The moon theme's rules are scoped under .theme-moon.
import '../static/themes/moon/theme.css';
// Joulusaari's winter palette is scoped under .theme-christmas.
import '../static/themes/christmas/theme.css';
// Viidakkosaari's rainforest palette is scoped under .theme-jungle.
import '../static/themes/jungle/theme.css';
// Marsin kartta's dust-and-copper palette is scoped under .theme-martian.
import '../static/themes/martian/theme.css';
// Vedenalainen kartta's abyssal-teal and brass palette is scoped under .theme-subnautical.
import '../static/themes/subnautical/theme.css';
import { Elm } from './Main.elm';
import { connectAudio, initialTheme, initiallyMuted } from './audio.js';

// The map scale chosen on an earlier visit, in half-steps 2..6 (2 = scale 1).
// Anything else (missing, unreadable, out of range) is scale 1.
const SCALE_KEY = 'aarrekartta-scale';
function initialScale() {
  try {
    const raw = localStorage.getItem(SCALE_KEY);
    const n = Number(raw);
    return raw !== null && Number.isInteger(n) && n >= 2 && n <= 6 ? n : 2;
  } catch (_) {
    return 2;
  }
}

// The stamp albums kept across games, one per theme, under
// "aarrekartta-album-<theme>" (a JSON list of event slugs). They are passed to
// Elm as raw strings and checked there (Postcard.decodeAlbum); anything
// unreadable is simply no album.
const ALBUM_PREFIX = 'aarrekartta-album-';
function storedAlbums() {
  const albums = [];
  try {
    for (let i = 0; i < localStorage.length; i += 1) {
      const key = localStorage.key(i);
      if (key && key.startsWith(ALBUM_PREFIX)) {
        const json = localStorage.getItem(key);
        if (typeof json === 'string') albums.push({ theme: key.slice(ALBUM_PREFIX.length), json });
      }
    }
  } catch (_) {
    // storage unavailable: no albums
  }
  return albums;
}

// A fresh seed on every page load: a reload is a new, procedurally generated map.
const seed = Math.floor(Math.random() * 2147483647);
const app = Elm.Main.init({
  node: document.getElementById('app'),
  flags: {
    seed,
    width: window.innerWidth,
    height: window.innerHeight,
    muted: initiallyMuted(),
    theme: initialTheme(),
    scale: initialScale(),
    // landscape postcards found at build time (vite.config.js)
    postcards: __LANDSCAPE_POSTCARDS__,
    albums: storedAlbums(),
  },
});
connectAudio(app.ports.audio);

// Remember a preference: the map scale, or a theme's stamp album ("album-<theme>").
app.ports.storePref.subscribe(({ key, value }) => {
  let storageKey;
  if (key === 'scale') storageKey = SCALE_KEY;
  else if (/^album-[a-z]+$/.test(key)) storageKey = `aarrekartta-${key}`;
  else return;
  try {
    localStorage.setItem(storageKey, value);
  } catch (_) {
    // storage unavailable: the choice just isn't remembered
  }
});

// Keep the dragged die receiving pointer events even when the pointer outruns
// it (mouse); touch pointers are captured implicitly.
document.addEventListener(
  'pointerdown',
  (event) => {
    const handle = event.target instanceof Element && event.target.closest('.die-drag');
    if (handle) handle.setPointerCapture(event.pointerId);
  },
  true,
);

// The service worker caches aggressively (cache-first), which would serve stale
// modules during Vite dev/HMR, so only register it in production builds.
if (import.meta.env.PROD && 'serviceWorker' in navigator) {
  window.addEventListener('load', () => {
    navigator.serviceWorker.register(`${import.meta.env.BASE_URL}sw.js`).catch((err) => {
      console.warn('Service worker -rekisterointi epaonnistui', err);
    });
  });
}
