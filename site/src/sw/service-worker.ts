/// <reference lib="webworker" />
/**
 * Caching rules of technical-specifications.md, "Service worker". `__BUILD_ID__` and
 * `__PRECACHE__` are replaced by `scripts/build-sw.ts`.
 */

// A module, so that `self` can be declared with the type of a service worker.
export {};

declare const self: ServiceWorkerGlobalScope;
declare const __BUILD_ID__: string;
declare const __PRECACHE__: string[];

const CACHE_PREFIX = 'lieudit-';
/** Only the shell belongs to a build: what the reader opened outlives deployments (ADR-0058). */
const CACHES = {
  shell: `${CACHE_PREFIX}${__BUILD_ID__}-shell`,
  pages: `${CACHE_PREFIX}pages`,
  assets: `${CACHE_PREFIX}assets`,
  tiles: `${CACHE_PREFIX}tiles`,
  map: `${CACHE_PREFIX}map`,
  photos: `${CACHE_PREFIX}photos`,
};
const GEOPLATEFORME = 'https://data.geopf.fr';
const MAP_CACHE_MAX_ENTRIES = 2000;
const PHOTO_CACHE_MAX_ENTRIES = 300;
const NETWORK_TIMEOUT_MS = 3000;
/** The hashed CSS and JS that a page loads from its HTML. */
const PAGE_ASSET = /\/_astro\/[\w.-]+\.(?:css|js|mjs)/g;
/** The photo of a place page: its URL changes with it (ADR-0080). */
const PAGE_PHOTO = /\/photos\/[\w-]+\.webp/;
/** Hashed files named in a script, read as `scripts/build-sw.ts` reads them. */
const ASSET_REFERENCE = /(?:_astro\/|\.\/)([\w.-]+\.(?:css|js|mjs))/g;
/** Set on the root element of a page served from the cache, for the offline notice. */
const FROM_CACHE_ATTRIBUTE = 'data-from-cache';
/** On the data asked by a page that the refresh button loaded (`lib/refresh.ts`, ADR-0079). */
const REFRESH_HEADER = 'x-lieudit-refresh';
/** Entries are keyed by URL only: a `Vary: Origin` must not hide them from module scripts and fonts. */
const MATCH = { ignoreVary: true };

self.addEventListener('install', (event) => {
  event.waitUntil(
    (async () => {
      const cache = await caches.open(CACHES.shell);
      // From the network: the HTTP cache may still hold the files of the previous build.
      await cache.addAll(__PRECACHE__.map((path) => new Request(path, { cache: 'reload' })));
      await self.skipWaiting();
    })(),
  );
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    (async () => {
      const current = new Set(Object.values(CACHES));
      for (const name of await caches.keys()) {
        if (!name.startsWith(CACHE_PREFIX) || current.has(name)) continue;
        // Stored pages of the earlier build still load its hashed files.
        if (name.endsWith('-shell')) await keepAssets(name);
        await caches.delete(name);
      }
      await pruneAssets();
      // The first visit is cached too, without waiting for a reload.
      await self.clients.claim();
      const windows = await self.clients.matchAll({ type: 'window' });
      await Promise.all(windows.map((client) => storeOpenPage(new URL(client.url))));
    })(),
  );
});

/**
 * Stores a page opened before the worker existed, with the hashed files and the photo its HTML
 * loads: the reader may land on any page, and only the shell pages are precached.
 */
async function storeOpenPage(url: URL): Promise<void> {
  if (url.origin !== self.location.origin) return;
  const key = pageKey(url);
  if (await caches.match(key, MATCH)) return;
  try {
    // The copy the browser already holds, if any: what the reader sees, without a new download.
    const response = await fetch(key, { cache: 'force-cache' });
    if (!response.ok || !response.headers.get('content-type')?.includes('text/html')) return;
    const html = await response.clone().text();
    await store(CACHES.pages, key, response);
    const assets = new Set(html.match(PAGE_ASSET));
    await Promise.all(
      [...assets].map(async (path) => {
        if (await caches.match(path, MATCH)) return;
        const asset = await fetch(path, { cache: 'force-cache' });
        if (asset.ok) await store(CACHES.assets, path, asset);
      }),
    );
    const photo = PAGE_PHOTO.exec(html)?.[0];
    if (photo && !(await caches.match(photo, MATCH))) {
      const copy = await fetch(photo, { cache: 'force-cache' });
      if (copy.ok) await store(CACHES.photos, photo, copy, PHOTO_CACHE_MAX_ENTRIES);
    }
  } catch {
    // Offline at activation: the page is stored at its next online visit.
  }
}

async function keepAssets(shell: string): Promise<void> {
  const from = await caches.open(shell);
  const to = await caches.open(CACHES.assets);
  for (const request of await from.keys()) {
    if (!new URL(request.url).pathname.startsWith('/_astro/')) continue;
    const response = await from.match(request);
    if (response) await to.put(request, response);
  }
}

/**
 * Deletes the hashed files that no stored page loads any more, directly or through its scripts:
 * the files of earlier builds, once their pages have been stored again.
 */
async function pruneAssets(): Promise<void> {
  const assets = await caches.open(CACHES.assets);
  const pages = await caches.open(CACHES.pages);
  const pending: string[] = [];
  for (const page of await pages.keys()) {
    const html = (await (await pages.match(page))?.text()) ?? '';
    pending.push(...(html.match(PAGE_ASSET) ?? []));
  }
  const used = new Set<string>();
  for (let path = pending.pop(); path !== undefined; path = pending.pop()) {
    if (used.has(path)) continue;
    used.add(path);
    if (path.endsWith('.css')) continue;
    const script = (await (await assets.match(path))?.text()) ?? '';
    for (const [, name] of script.matchAll(ASSET_REFERENCE)) pending.push(`/_astro/${name}`);
  }
  for (const request of await assets.keys()) {
    if (!used.has(new URL(request.url).pathname)) await assets.delete(request);
  }
}

self.addEventListener('fetch', (event) => {
  const { request } = event;
  if (request.method !== 'GET') return;
  const url = new URL(request.url);

  if (url.origin === GEOPLATEFORME) {
    // Geocoding and autocompletion stay on the network, never cached.
    if (url.pathname.startsWith('/geocodage/')) return;
    event.respondWith(cacheFirst(event, CACHES.map, MAP_CACHE_MAX_ENTRIES));
    return;
  }
  if (url.origin !== self.location.origin) return;

  if (request.mode === 'navigate') {
    event.respondWith(networkFirst(event));
  } else if (url.pathname.startsWith('/_astro/')) {
    event.respondWith(cacheFirst(event, CACHES.assets));
  } else if (url.pathname.startsWith('/photos/')) {
    event.respondWith(cacheFirst(event, CACHES.photos, PHOTO_CACHE_MAX_ENTRIES));
  } else if (url.pathname.startsWith('/data/tiles/')) {
    event.respondWith(
      isRefresh(request)
        ? refreshed(event, CACHES.tiles)
        : staleWhileRevalidate(event, CACHES.tiles),
    );
  } else if (__PRECACHE__.includes(url.pathname)) {
    event.respondWith(
      isRefresh(request) ? refreshed(event, CACHES.shell) : cacheFirst(event, CACHES.shell),
    );
  }
});

/** The response of the network, stored once it has been given to the page. */
async function fetchAndStore(
  event: FetchEvent,
  cacheName: string,
  { key, maxEntries }: { key?: string; maxEntries?: number } = {},
): Promise<Response> {
  const response = await fetch(event.request);
  if (response.ok) {
    event.waitUntil(store(cacheName, key ?? event.request, response.clone(), maxEntries));
  }
  return response;
}

async function cacheFirst(
  event: FetchEvent,
  cacheName: string,
  maxEntries?: number,
): Promise<Response> {
  return (
    (await caches.match(event.request, MATCH)) ?? fetchAndStore(event, cacheName, { maxEntries })
  );
}

const isRefresh = (request: Request) => request.headers.has(REFRESH_HEADER);

function revalidate(event: FetchEvent, cacheName: string): Promise<Response> {
  const network = fetchAndStore(event, cacheName).then(async (response) => {
    // A cell left without places has no file any more: its stored copy must not outlive it.
    if (response.status === 404) await (await caches.open(cacheName)).delete(event.request);
    return response;
  });
  event.waitUntil(network.catch(() => undefined));
  return network;
}

const networkTimeout = () =>
  new Promise<'timeout'>((resolve) => setTimeout(() => resolve('timeout'), NETWORK_TIMEOUT_MS));

/** The network if it answers within the timeout, else the stored copy, else the network. */
async function refreshed(event: FetchEvent, cacheName: string): Promise<Response> {
  const network = revalidate(event, cacheName);
  const first = await Promise.race([network.catch(() => null), networkTimeout()]);
  if (first instanceof Response && (first.ok || first.status === 404)) return first;
  return (await caches.match(event.request, MATCH)) ?? network;
}

async function staleWhileRevalidate(event: FetchEvent, cacheName: string): Promise<Response> {
  const network = revalidate(event, cacheName);
  return (await caches.match(event.request, MATCH)) ?? network;
}

/**
 * The network if it answers within the timeout, else the cached page, else the network if it
 * answers late, else the offline page of the language.
 */
async function networkFirst(event: FetchEvent): Promise<Response> {
  const url = new URL(event.request.url);
  const network = fetchAndStore(event, CACHES.pages, { key: pageKey(url) });
  event.waitUntil(network.catch(() => undefined));

  try {
    const first = await Promise.race([network, networkTimeout()]);
    if (first !== 'timeout') return first;
  } catch {
    return (await cachedPage(url)) ?? (await offlinePage(url));
  }
  const cached = await cachedPage(url);
  if (cached) return cached;
  try {
    return await network;
  } catch {
    return offlinePage(url);
  }
}

function pageKey(url: URL): string {
  return `${url.origin}${url.pathname}`;
}

async function cachedPage(url: URL): Promise<Response | undefined> {
  const cached = await caches.match(pageKey(url), MATCH);
  return cached && markFromCache(cached);
}

async function offlinePage(url: URL): Promise<Response> {
  const path = url.pathname.startsWith('/en/') ? '/en/offline/' : '/offline/';
  const cached = await caches.match(path, MATCH);
  return cached ? markFromCache(cached) : Response.error();
}

async function markFromCache(response: Response): Promise<Response> {
  const html = (await response.text()).replace('<html', `<html ${FROM_CACHE_ATTRIBUTE}`);
  return new Response(html, {
    status: response.status,
    headers: { 'content-type': response.headers.get('content-type') ?? 'text/html; charset=utf-8' },
  });
}

let writes = Promise.resolve();

/** Writes one after the other, so that trimming sees every entry. A failed write is skipped. */
function store(
  cacheName: string,
  request: Request | string,
  response: Response,
  maxEntries?: number,
): Promise<void> {
  writes = writes
    .then(async () => {
      const cache = await caches.open(cacheName);
      await cache.put(request, response);
      if (maxEntries === undefined) return;
      const keys = await cache.keys();
      await Promise.all(
        keys.slice(0, Math.max(0, keys.length - maxEntries)).map((key) => cache.delete(key)),
      );
    })
    .catch(() => undefined);
  return writes;
}
