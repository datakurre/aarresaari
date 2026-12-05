// Aarrekartta audio: Web Audio playback of static/audio/<id>.ogg, or <id>.m4a
// where Ogg cannot play (Safari before 17, so iOS before 17). The ids come
// from the active theme (src/Theme.elm) through the Elm `audio` port.
// Browsers block autoplay, so the AudioContext starts on the first tap or key;
// music requested before that starts then. Music loops gaplessly
// (AudioBufferSourceNode.loop) and crossfades; it plays quieter than effects.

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
const buffers = new Map();

function load(id) {
  if (!buffers.has(id)) {
    const p = fetch(`${BASE}${id}.${EXT}`)
      .then((r) => {
        if (!r.ok) throw new Error(`${id}: HTTP ${r.status}`);
        return r.arrayBuffer();
      })
      .then((data) => ctx.decodeAudioData(data));
    p.catch(() => buffers.delete(id)); // allow a retry later
    buffers.set(id, p);
  }
  return buffers.get(id);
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
  load(id)
    .then((buffer) => {
      if (wanted !== id || (current && current.id === id)) return;
      const now = ctx.currentTime;
      if (current) {
        const old = current;
        old.gain.gain.setValueAtTime(old.gain.gain.value, now);
        old.gain.gain.linearRampToValueAtTime(0, now + FADE);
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
  load(id)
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
