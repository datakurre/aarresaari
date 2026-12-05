import { defineConfig } from 'vite';
import elm from 'vite-plugin-elm';

// Relative base so the build works under https://<user>.github.io/Aarrekartta/
export default defineConfig({
  base: './',
  // static/ holds files copied verbatim to dist/ (manifest, icons, sw.js)
  publicDir: 'static',
  // No Elm debugger in dev: its message-count badge would put a number on the
  // map (the game shows no numbers).
  plugins: [elm({ debug: false })],
  server: {
    port: 8000,
    strictPort: true,
    // listen on the LAN too, so a phone on the same network can test touch controls
    host: true,
  },
  build: {
    outDir: 'dist',
    emptyOutDir: true,
    // Old iPads run Safari 15: keep CSS fallbacks it needs (the 100vh line
    // before 100dvh, which Safari only has from 15.4).
    cssTarget: ['chrome111', 'edge111', 'firefox114', 'safari15'],
  },
});
