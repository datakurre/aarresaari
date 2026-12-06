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
  },
});
connectAudio(app.ports.audio);

// Remember a preference (only the map scale today).
app.ports.storePref.subscribe(({ key, value }) => {
  if (key !== 'scale') return;
  try {
    localStorage.setItem(SCALE_KEY, value);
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
