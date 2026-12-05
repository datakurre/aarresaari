// Aarrekartta audio: Web Audio playback of static/audio/<id>.ogg, or <id>.m4a
// where Ogg cannot play (Safari before 17, so iOS before 17). The ids come
// from the active theme (src/Theme.elm) through the Elm `audio` port.
// Browsers block autoplay, so the AudioContext starts on the first tap or key;
// music requested before that starts then. Music loops gaplessly
// (AudioBufferSourceNode.loop) and crossfades; it plays quieter than effects.
//
// Memory: a decoded track is float32 PCM (about 0.35 MB per second of stereo
// at 44.1 kHz, so 20-25 MB for a one-minute loop). Only the sound effects stay
// decoded; a music buffer is dropped once its track has faded out, and is
// fetched (from the service worker cache) and decoded again when it is next
// needed. So two tracks are in memory only while the next one decodes and
// fades in; otherwise just one.

const BASE = `${import.meta.env.BASE_URL}audio/`;
// Ogg where the browser plays it, AAC (.m4a) otherwise. Both copies ship.
const EXT = (() => {
  try {
    return document.createElement('audio').canPlayType('audio/ogg; codecs="vorbis"') ? 'ogg' : 'm4a';
  } catch (_) {
    return 'm4a';
  }
})();
const MUSIC_VOLUME = 0.35;
const SFX_VOLUME = 0.8;
const FADE = 0.8;

let ctx = null;
let master = null;
let musicBus = null;
let sfxBus = null;
let muted = false;
let wanted = null; // music id requested by the game
let current = null; // { id, source, gain }
let musicLoad = null; // { id, promise }: the track being loaded or playing
const sfxBuffers = new Map(); // id -> Promise<AudioBuffer>; effects are small

function fetchBuffer(id) {
  return fetch(`${BASE}${id}.${EXT}`)
    .then((r) => {
      if (!r.ok) throw new Error(`${id}: HTTP ${r.status}`);
      return r.arrayBuffer();
    })
    .then((data) => ctx.decodeAudioData(data));
}

function loadSfx(id) {
  if (!sfxBuffers.has(id)) {
    const p = fetchBuffer(id);
    p.catch(() => sfxBuffers.delete(id)); // allow a retry later
    sfxBuffers.set(id, p);
  }
  return sfxBuffers.get(id);
}

// One music request at a time; repeated calls for the same id share it.
function loadMusic(id) {
  if (!musicLoad || musicLoad.id !== id) {
    const promise = fetchBuffer(id);
    musicLoad = { id, promise };
    promise.catch(() => {
      if (musicLoad && musicLoad.promise === promise) musicLoad = null; // allow a retry
    });
  }
  return musicLoad.promise;
}

function unlock() {
  if (!ctx) {
    const AC = window.AudioContext || window.webkitAudioContext;
    if (!AC) return;
    ctx = new AC();
    master = ctx.createGain();
    master.gain.value = muted ? 0 : 1;
    master.connect(ctx.destination);
    musicBus = ctx.createGain();
    musicBus.gain.value = MUSIC_VOLUME;
    musicBus.connect(master);
    sfxBus = ctx.createGain();
    sfxBus.gain.value = SFX_VOLUME;
    sfxBus.connect(master);
  }
  if (ctx.state === 'suspended') ctx.resume();
  if (wanted) startMusic(wanted);
}

function startMusic(id) {
  if (current && current.id === id) return;
  loadMusic(id)
    .then((buffer) => {
      if (wanted !== id) {
        // No longer wanted: do not keep its decoded buffer around.
        if (musicLoad && musicLoad.id === id) musicLoad = null;
        return;
      }
      if (current && current.id === id) {
        // Already playing from an earlier load: drop this second copy.
        if (current.source.buffer !== buffer && musicLoad && musicLoad.id === id) musicLoad = null;
        return;
      }
      const now = ctx.currentTime;
      if (current) {
        const old = current;
        old.gain.gain.setValueAtTime(old.gain.gain.value, now);
        old.gain.gain.linearRampToValueAtTime(0, now + FADE);
        // After the fade, drop the nodes so the old buffer can be freed.
        old.source.onended = () => {
          old.source.disconnect();
          old.gain.disconnect();
        };
        old.source.stop(now + FADE + 0.05);
      }
      const source = ctx.createBufferSource();
      source.buffer = buffer;
      source.loop = true;
      const gain = ctx.createGain();
      gain.gain.setValueAtTime(0, now);
      gain.gain.linearRampToValueAtTime(1, now + FADE);
      source.connect(gain).connect(musicBus);
      source.start(now);
      current = { id, source, gain };
    })
    .catch((err) => console.warn('Musiikkia ei voitu soittaa', err));
}

function playSfx(id) {
  if (!ctx || muted) return;
  loadSfx(id)
    .then((buffer) => {
      const source = ctx.createBufferSource();
      source.buffer = buffer;
      source.connect(sfxBus);
      source.start();
    })
    .catch((err) => console.warn('Ääntä ei voitu soittaa', err));
}

function setMuted(on) {
  muted = on;
  try {
    localStorage.setItem('aarrekartta-muted', on ? '1' : '0');
  } catch (_) {
    // storage unavailable: the setting just isn't remembered
  }
  if (master) master.gain.setTargetAtTime(on ? 0 : 1, ctx.currentTime, 0.05);
}

/** Was the sound muted on an earlier visit? */
export function initiallyMuted() {
  try {
    return localStorage.getItem('aarrekartta-muted') === '1';
  } catch (_) {
    return false;
  }
}

/** The theme chosen on an earlier visit ("pirate" when none). */
export function initialTheme() {
  try {
    return localStorage.getItem('aarrekartta-theme') || 'pirate';
  } catch (_) {
    return 'pirate';
  }
}

/** Connect the Elm `audio` port (sounds, mute, and remembering the theme). */
export function connectAudio(port) {
  muted = initiallyMuted();
  document.addEventListener('pointerdown', unlock, true);
  document.addEventListener('keydown', unlock, true);
  port.subscribe(({ kind, id }) => {
    if (kind === 'music') {
      wanted = id;
      if (ctx) startMusic(id);
    } else if (kind === 'sfx') {
      playSfx(id);
    } else if (kind === 'mute') {
      setMuted(id === 'on');
    } else if (kind === 'theme') {
      try {
        localStorage.setItem('aarrekartta-theme', id);
      } catch (_) {
        // storage unavailable: the choice just isn't remembered
      }
    }
  });
}
