import { expect, test, type Page } from '@playwright/test';
import { mockGeoplateforme } from './geoplateforme';

/** A position in the 5th district, a few meters from the Hôtel de la Girafe. */
const POSITION = { latitude: 48.8462, longitude: 2.344 };
const PLACE_PAGE = '/places/hotel-de-la-girafe-pa99000001/';

interface WebManifest {
  name: string;
  start_url: string;
  scope: string;
  display: string;
  icons: { src: string; sizes: string; type: string; purpose?: string }[];
}

test.use({ serviceWorkers: 'allow', geolocation: POSITION, permissions: ['geolocation'] });

/** Opens `path` and waits until the service worker controls the page. */
async function openControlled(page: Page, path: string): Promise<void> {
  await page.goto(path);
  await page.waitForFunction(() => navigator.serviceWorker.controller !== null);
}

const offlineNotice = (page: Page) => page.getByRole('status').filter({ hasText: 'Hors ligne' });
const aroundMeList = (page: Page) => page.locator('[data-panel-list] > li');

test('AC-SITE-18: each language has a web app manifest, and the service worker controls the page after reload', async ({
  page,
  request,
}) => {
  await mockGeoplateforme(page);
  for (const [path, startUrl] of [
    ['/', '/'],
    ['/en/', '/en/'],
  ] as const) {
    await page.goto(path);
    const href = await page.locator('link[rel="manifest"]').getAttribute('href');
    const response = await request.get(href ?? '');
    expect(response.headers()['content-type']).toContain('application/manifest+json');
    const manifest = (await response.json()) as WebManifest;

    expect(manifest).toMatchObject({
      name: 'Lieu-dit',
      start_url: startUrl,
      scope: startUrl,
      display: 'standalone',
    });
    expect(manifest.icons.map(({ sizes, purpose }) => `${sizes} ${purpose ?? 'any'}`)).toEqual([
      '192x192 any',
      '512x512 any',
      '512x512 maskable',
    ]);
    for (const icon of manifest.icons) {
      const image = await request.get(icon.src);
      expect(image.ok()).toBe(true);
      expect(image.headers()['content-type']).toBe(icon.type);
    }
  }

  await page.evaluate(() => navigator.serviceWorker.ready);
  await page.reload();
  const controller = await page.evaluate(() => navigator.serviceWorker.controller?.scriptURL);
  expect(controller).toMatch(/\/sw\.js$/);
});

test('AC-SITE-17: offline, a visited place page reloads, the home page loads and "Around me" lists the places already loaded', async ({
  page,
  context,
}) => {
  await mockGeoplateforme(page);
  await openControlled(page, '/');
  await page.getByRole('button', { name: 'Autour de moi' }).click();
  await expect(aroundMeList(page)).toHaveCount(3);
  await expect(offlineNotice(page)).toBeHidden();
  await page.goto(PLACE_PAGE);
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Hôtel de la Girafe');

  await context.setOffline(true);

  await page.reload();
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Hôtel de la Girafe');
  await expect(offlineNotice(page)).toBeVisible();

  await page.goto('/');
  await page.getByRole('button', { name: 'Autour de moi' }).click();
  await expect(aroundMeList(page).getByRole('heading')).toHaveText([
    'Hôtel de la Girafe',
    'Zélie Martin',
    'Rue Imaginaire',
  ]);
  await expect(offlineNotice(page)).toBeVisible();
});

test('AC-SITE-17: offline, the place page a reader landed on first reloads with its styles', async ({
  page,
  context,
}) => {
  // The style sheet of MapLibre comes with the map, which needs the network on this first visit.
  const pageStyles = () =>
    page.evaluate(
      () => [...document.styleSheets].filter((sheet) => !sheet.href?.includes('maplibre-gl')).length,
    );
  await mockGeoplateforme(page);
  await openControlled(page, PLACE_PAGE);
  const styles = await pageStyles();
  await expect
    .poll(() => page.evaluate((path) => caches.match(path).then(Boolean), PLACE_PAGE))
    .toBe(true);

  await context.setOffline(true);

  await page.reload();
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Hôtel de la Girafe');
  await expect(offlineNotice(page)).toBeVisible();
  expect(await pageStyles()).toBe(styles);
});

test('offline, a page never opened gives the offline page of its language', async ({
  page,
  context,
}) => {
  await openControlled(page, '/about/');
  await context.setOffline(true);

  await page.goto('/legal/');
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Hors ligne');
  await expect(offlineNotice(page)).toBeVisible();

  await page.goto('/en/legal/');
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Offline');
  await expect(
    page.getByRole('status').filter({ hasText: 'Offline: only content you already opened' }),
  ).toBeVisible();
});

test('the offline notice also shows when a page comes from the cache while the network fails', async ({
  page,
  context,
}) => {
  await openControlled(page, '/about/');
  await page.reload();
  await context.route('**/about/', (route) => route.abort('internetdisconnected'));

  await page.reload();
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('À propos');
  await expect(offlineNotice(page)).toBeVisible();
});

test('AC-SITE-35: a new build of the worker keeps the pages, their files and the map tiles', async ({
  page,
}) => {
  await mockGeoplateforme(page);
  await openControlled(page, PLACE_PAGE);
  await expect
    .poll(() => page.evaluate((path) => caches.match(path).then(Boolean), PLACE_PAGE))
    .toBe(true);
  const state = await page.evaluate(async () => {
    // What an earlier build left: its shell, a page that loads one of its files, a map tile.
    const earlierShell = await caches.open('lieudit-0123456789ab-shell');
    await earlierShell.put('/_astro/earlier.AAAA.js', new Response('import("./earlier-chunk.BBBB.js")'));
    await earlierShell.put('/_astro/earlier-chunk.BBBB.js', new Response(''));
    await earlierShell.put('/', new Response('earlier home'));
    await (await caches.open('lieudit-pages')).put(
      '/earlier/',
      new Response('<script type="module" src="/_astro/earlier.AAAA.js"></script>'),
    );
    await (await caches.open('lieudit-assets')).put('/_astro/unused.CCCC.js', new Response(''));
    await (await caches.open('lieudit-map')).put('https://data.geopf.fr/tile', new Response(''));

    // Another script URL makes the browser install and activate the worker again.
    const registration = await navigator.serviceWorker.register('/sw.js?build=next');
    await new Promise<void>((resolve) => {
      const check = () => {
        const worker = registration.active;
        if (worker?.scriptURL.endsWith('build=next') && worker.state === 'activated') resolve();
        else setTimeout(check, 50);
      };
      check();
    });
    const assets = await caches.open('lieudit-assets');
    return {
      caches: await caches.keys(),
      assets: (await assets.keys()).map((request) => new URL(request.url).pathname),
      stored: await Promise.all(
        ['/places/hotel-de-la-girafe-pa99000001/', '/earlier/', 'https://data.geopf.fr/tile'].map(
          (url) => caches.match(url).then(Boolean),
        ),
      ),
    };
  });
  expect(state.caches).not.toContain('lieudit-0123456789ab-shell');
  expect(state.assets).toEqual(
    expect.arrayContaining(['/_astro/earlier.AAAA.js', '/_astro/earlier-chunk.BBBB.js']),
  );
  expect(state.assets).not.toContain('/_astro/unused.CCCC.js');
  expect(state.stored).toEqual([true, true, true]);
});

test('AC-SITE-35: a tile of places that answers 404 leaves the cache', async ({ page }) => {
  await openControlled(page, '/about/');
  const stored = await page.evaluate(async () => {
    // No cell of the fixtures has this name: the site answers 404.
    const url = '/data/tiles/zzzzzz.json';
    await (await caches.open('lieudit-tiles')).put(url, new Response('[]'));
    await fetch(url);
    for (let attempt = 0; attempt < 40 && (await caches.match(url)); attempt += 1) {
      await new Promise((resolve) => setTimeout(resolve, 50));
    }
    return Boolean(await caches.match(url));
  });
  expect(stored).toBe(false);
});
