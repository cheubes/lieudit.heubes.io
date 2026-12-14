/**
 * Bundles `src/sw/service-worker.ts` into `<outDir>/sw.js`, after `astro build`, with the precache
 * list and the build ID of the build (technical-specifications.md, "Service worker").
 */
import { createHash } from 'node:crypto';
import { existsSync, readFileSync, readdirSync, writeFileSync } from 'node:fs';
import { join, relative, sep } from 'node:path';
import { build } from 'esbuild';

const SHELL_PAGES = ['/', '/en/', '/offline/', '/en/offline/'];
const SHELL_FILES = [
  '/data/districts.json',
  '/manifest.webmanifest',
  '/en/manifest.webmanifest',
  '/favicon.svg',
  '/favicon.ico',
  '/apple-touch-icon.png',
];
const SHELL_DIRECTORIES = [
  { path: '/fonts/', extension: '.woff2' },
  { path: '/icons/', extension: '.png' },
];
/** Hashed files named in an HTML page or a script, with or without a leading `/` or `./`. */
const ASSET_REFERENCE = /(?:_astro\/|\.\/)([\w.-]+\.(?:css|js|mjs))/g;

const outDir = process.env.LIEUDIT_OUT_DIR ?? 'dist';

const fileOf = (path: string) => join(outDir, path.endsWith('/') ? `${path}index.html` : path);

function filesIn(path: string, extension: string): string[] {
  return readdirSync(join(outDir, path), { recursive: true, encoding: 'utf8' })
    .filter((name) => name.endsWith(extension))
    .map((name) => `${path}${name.split(sep).join('/')}`);
}

/** The hashed CSS and JS of the shell pages, and of the scripts they load, at any depth. */
function shellAssets(): string[] {
  const assets = new Set<string>();
  const pending = SHELL_PAGES.map(fileOf);
  for (let file = pending.pop(); file !== undefined; file = pending.pop()) {
    for (const [, name] of readFileSync(file, 'utf8').matchAll(ASSET_REFERENCE)) {
      const asset = `/_astro/${name}`;
      // A minified library can hold strings that look like a reference.
      if (assets.has(asset) || !existsSync(fileOf(asset))) continue;
      assets.add(asset);
      if (!asset.endsWith('.css')) pending.push(fileOf(asset));
    }
  }
  return [...assets].sort();
}

const precache = [
  ...SHELL_PAGES,
  ...SHELL_FILES,
  ...SHELL_DIRECTORIES.flatMap(({ path, extension }) => filesIn(path, extension)).sort(),
  ...shellAssets(),
];

const { outputFiles } = await build({
  entryPoints: ['src/sw/service-worker.ts'],
  bundle: true,
  format: 'iife',
  minify: true,
  target: 'es2022',
  write: false,
  define: { __PRECACHE__: JSON.stringify(precache), __BUILD_ID__: '"%BUILD_ID%"' },
});
const [bundle] = outputFiles;
if (!bundle) throw new Error('esbuild gave no output');

// The ID changes with the worker and with any precached file, and only then.
const hash = createHash('sha256').update(bundle.text);
for (const path of precache) hash.update(path).update(readFileSync(fileOf(path)));
const buildId = hash.digest('hex').slice(0, 12);

const output = join(outDir, 'sw.js');
writeFileSync(output, bundle.text.replaceAll('%BUILD_ID%', buildId));
console.log(`${relative('.', output)}: build ${buildId}, ${precache.length} precached files`);
