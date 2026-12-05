import { existsSync, readdirSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { defineConfig } from 'vite';
import elm from 'vite-plugin-elm';

// The landscape event postcards that ship, as paths relative to the site root:
// the primary "postcards/<theme>/<slug>-landscape.webp" and its alternatives
// "postcards/<theme>/<slug>-landscape-alt-<n>.webp". The game shows a card only
// when its primary file is listed, and picks at random among the primary and
// the listed alternatives (src/Theme.elm `postcardVariants`), so a card dropped
// into static/postcards/ is picked up by the next build (or dev server start).
function landscapePostcards() {
  const dir = fileURLToPath(new URL('./static/postcards', import.meta.url));
  if (!existsSync(dir)) return [];
  return readdirSync(dir, { withFileTypes: true })
    .filter((entry) => entry.isDirectory())
    .flatMap((theme) =>
      readdirSync(`${dir}/${theme.name}`)
        .filter((file) => /-landscape(-alt-[1-9]\d*)?\.webp$/.test(file))
        .map((file) => `postcards/${theme.name}/${file}`),
    )
    .sort();
}

// Relative base so the build works under https://<user>.github.io/Aarrekartta/
export default defineConfig({
  base: './',
  // static/ holds files copied verbatim to dist/ (manifest, icons, sw.js)
  publicDir: 'static',
  // No Elm debugger in dev: its message-count badge would put a number on the
  // map (the game shows no numbers).
  plugins: [elm({ debug: false })],
  define: { __LANDSCAPE_POSTCARDS__: JSON.stringify(landscapePostcards()) },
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
