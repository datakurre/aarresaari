// Checks the shipped event postcards (elm-test cannot read files, so `test`
// runs this before the Elm suites):
//   - static/postcards/ holds only README.md and <theme>/<slug>-landscape.webp
//     for a theme and a slug the game knows (no portrait copies, no typos that
//     would leave a card silently unused);
//   - no postcard is in the static/sw.js precache: cards are cached the first
//     time they are shown, so adding one never needs a precache change.
//
// The slugs are the string literals of `slug` in src/Postcard.elm; the theme
// folders are the `postcards = "..."` fields in src/Theme.elm.
import { existsSync, readdirSync, readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');
const read = (path) => readFileSync(join(root, path), 'utf8');

const postcard = read('src/Postcard.elm');
const slugBody = postcard.split(/^slug event =$/m)[1]?.split(/^\{-\|/m)[0] ?? '';
const slugs = [...slugBody.matchAll(/^\s+"([a-z-]+)"$/gm)].map((m) => m[1]);
const folders = [...read('src/Theme.elm').matchAll(/postcards = "([^"]+)"/g)].map((m) => m[1]);

const problems = [];
if (slugs.length !== 19) problems.push(`expected 19 postcard slugs in src/Postcard.elm, found ${slugs.length}`);
if (folders.length !== 3) problems.push(`expected 3 theme postcard folders in src/Theme.elm, found ${folders.length}`);

const known = new Set(folders.flatMap((folder) => slugs.map((slug) => `${folder}${slug}-landscape.webp`)));
const dir = join(root, 'static', 'postcards');
const shipped = [];
if (existsSync(dir)) {
  for (const entry of readdirSync(dir, { withFileTypes: true })) {
    if (!entry.isDirectory()) {
      if (entry.name !== 'README.md') problems.push(`unexpected file static/postcards/${entry.name}`);
      continue;
    }
    for (const file of readdirSync(join(dir, entry.name))) {
      const path = `postcards/${entry.name}/${file}`;
      if (known.has(path)) shipped.push(path);
      else problems.push(`static/${path} is not <theme>/<slug>-landscape.webp for a known theme and slug`);
    }
  }
}
if (/'postcards\//.test(read('static/sw.js'))) problems.push('static/sw.js must not precache postcards (they cache on first show)');

if (problems.length > 0) {
  console.error(problems.join('\n'));
  process.exit(1);
}
console.log(`postcards: ${shipped.length} of ${known.size} landscape cards shipped, none precached`);
