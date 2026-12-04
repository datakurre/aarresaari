import './style.css';
import './dice.css';
import './theme.css';
// The other themes' rules are scoped under .theme-moon and .theme-jyvaskyla.
import '../static/themes/moon/theme.css';
import '../static/themes/jyvaskyla/theme.css';
import { Elm } from './Main.elm';
import { connectAudio, initialTheme, initiallyMuted } from './audio.js';

// A fresh seed on every page load: a reload is a new, procedurally generated map.
const seed = Math.floor(Math.random() * 2147483647);
const app = Elm.Main.init({
  node: document.getElementById('app'),
  flags: { seed, width: window.innerWidth, height: window.innerHeight, muted: initiallyMuted(), theme: initialTheme() },
});
connectAudio(app.ports.audio);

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
