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
const CACHES = {
  shell: `${CACHE_PREFIX}${__BUILD_ID__}-shell`,
  pages: `${CACHE_PREFIX}${__BUILD_ID__}-pages`,
  assets: `${CACHE_PREFIX}${__BUILD_ID__}-assets`,
  tiles: `${CACHE_PREFIX}${__BUILD_ID__}-tiles`,
  map: `${CACHE_PREFIX}${__BUILD_ID__}-map`,
};
const GEOPLATEFORME = 'https://data.geopf.fr';
const MAP_CACHE_MAX_ENTRIES = 2000;
const NETWORK_TIMEOUT_MS = 3000;
/** Set on the root element of a page served from the cache, for the offline notice. */
const FROM_CACHE_ATTRIBUTE = 'data-from-cache';
/** Entries are keyed by URL only: a `Vary: Origin` must not hide them from module scripts and fonts. */
const MATCH = { ignoreVary: true };

self.addEventListener('install', (event) => {
  event.waitUntil(
    (async () => {
      const cache = await caches.open(CACHES.shell);
      await cache.addAll(__PRECACHE__);
      await self.skipWaiting();
    })(),
  );
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    (async () => {
      const current = new Set(Object.values(CACHES));
      for (const name of await caches.keys()) {
        if (name.startsWith(CACHE_PREFIX) && !current.has(name)) await caches.delete(name);
      }
      // The first visit is cached too, without waiting for a reload.
      await self.clients.claim();
    })(),
  );
});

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
  } else if (url.pathname.startsWith('/data/tiles/')) {
    event.respondWith(staleWhileRevalidate(event, CACHES.tiles));
  } else if (__PRECACHE__.includes(url.pathname)) {
    event.respondWith(cacheFirst(event, CACHES.shell));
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

async function staleWhileRevalidate(event: FetchEvent, cacheName: string): Promise<Response> {
  const network = fetchAndStore(event, cacheName);
  event.waitUntil(network.catch(() => undefined));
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

  const timeout = new Promise<'timeout'>((resolve) =>
    setTimeout(() => resolve('timeout'), NETWORK_TIMEOUT_MS),
  );
  try {
    const first = await Promise.race([network, timeout]);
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
