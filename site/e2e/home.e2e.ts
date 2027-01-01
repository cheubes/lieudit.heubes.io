import { expect, test, type Locator, type Page } from '@playwright/test';
import { COVERAGE_VARIANTS } from '../playwright.config';
import { encodeGeohash, geohashNeighbors } from '../src/lib/geohash';
import { TILE_PRECISION } from '../src/lib/map-data';
import { GEOPLATEFORME, mockGeoplateforme } from './geoplateforme';

/** A position in the 5th district, a few meters from the Hôtel de la Girafe. */
const POSITION = { latitude: 48.8462, longitude: 2.344 };
const LYON = { latitude: 45.764, longitude: 4.8357 };
/** In Paris, more than 500 m from any place of the fixtures. */
const FAR_FROM_PLACES = { latitude: 48.83, longitude: 2.25 };

interface MapHandle {
  getCenter(): { lng: number; lat: number };
  getZoom(): number;
  loaded(): boolean;
  jumpTo(options: { center: [number, number]; zoom: number }): void;
  once(event: string, listener: () => void): void;
  project(point: [number, number]): { x: number; y: number };
  queryRenderedFeatures(options: { layers: string[] }): { properties: Record<string, unknown> }[];
}

type WithMap = HTMLElement & { maplibre: MapHandle };

const mapOf = (page: Page) => page.locator('[data-map][data-ready]');

async function openHome(page: Page, path = '/'): Promise<Locator> {
  await page.goto(path);
  const map = mapOf(page);
  await expect(map).toBeAttached();
  return map;
}

/** The IDs of the features of `layers` drawn on the map, once it has stopped moving. */
function renderedIds(map: Locator, layers: string[]): Promise<string[]> {
  return map.evaluate(
    (element: WithMap, names) =>
      new Promise<string[]>((resolve) => {
        const { maplibre } = element;
        const read = () =>
          resolve(
            maplibre
              .queryRenderedFeatures({ layers: names })
              .map((feature) => `${String(feature.properties.id)}:${String(feature.properties.count ?? '')}`)
              .sort(),
          );
        if (maplibre.loaded()) read();
        else maplibre.once('idle', read);
      }),
    layers,
  );
}

const centerOf = (map: Locator) =>
  map.evaluate((element: WithMap) => {
    const { lat, lng } = element.maplibre.getCenter();
    return { lat, lon: lng, zoom: element.maplibre.getZoom() };
  });

const aroundMeList = (page: Page) => page.locator('[data-panel-list] > li');

test.describe('home page map', () => {
  test.beforeEach(async ({ page }) => {
    await mockGeoplateforme(page);
  });

  test('AC-SITE-07: shows district markers with their counts, then the places of the visible tiles', async ({
    page,
  }) => {
    const tiles: string[] = [];
    page.on('request', (request) => {
      if (request.url().includes('/data/tiles/')) tiles.push(new URL(request.url()).pathname);
    });
    const map = await openHome(page);

    expect(await renderedIds(map, ['district-circles'])).toEqual(['paris-04:1', 'paris-05:3']);
    expect(await renderedIds(map, ['places'])).toEqual([]);
    expect(tiles).toEqual([]);

    await map.evaluate((element: WithMap) =>
      element.maplibre.jumpTo({ center: [2.3445, 48.8462], zoom: 17 }),
    );
    await expect.poll(() => renderedIds(map, ['places'])).toEqual([
      'mh-pa99000001:',
      'plaque-9001:',
      'street-90001:',
    ]);
    expect(await renderedIds(map, ['district-circles'])).toEqual([]);
    expect(tiles).toContain('/data/tiles/u09tvk.json');
    expect(tiles).not.toContain('/data/tiles/u09tvt.json');
  });

  test('a place marker opens its card, which Escape closes', async ({ page }) => {
    const map = await openHome(page);
    await map.evaluate((element: WithMap) =>
      element.maplibre.jumpTo({ center: [2.3445, 48.8462], zoom: 17 }),
    );
    await expect.poll(() => renderedIds(map, ['places'])).toHaveLength(3);

    const point = await map.evaluate((element: WithMap) =>
      element.maplibre.project([2.34412, 48.84621]),
    );
    const box = await map.boundingBox();
    await page.mouse.click((box?.x ?? 0) + point.x, (box?.y ?? 0) + point.y);
    const popup = page.locator('.place-popup');
    await expect(popup.getByRole('link', { name: 'Hôtel de la Girafe' })).toHaveAttribute(
      'href',
      '/places/hotel-de-la-girafe-pa99000001/',
    );
    await expect(popup).toContainText('Un marchand de plumes');

    await page.keyboard.press('Escape');
    await expect(popup).toHaveCount(0);
  });

  test('a click on a district marker zooms to the district, and #district starts on it', async ({
    page,
  }) => {
    const map = await openHome(page);
    // The map is ready before its markers are drawn: a click before them would miss.
    await expect.poll(() => renderedIds(map, ['district-circles'])).toContain('paris-05:3');
    const point = await map.evaluate((element: WithMap) =>
      element.maplibre.project([2.351, 48.844]),
    );
    const box = await map.boundingBox();
    await page.mouse.click((box?.x ?? 0) + point.x, (box?.y ?? 0) + point.y);
    await expect.poll(async () => (await centerOf(map)).zoom).toBeGreaterThanOrEqual(15);

    const started = await openHome(page, '/en/#district=paris-05');
    const { lat, lon, zoom } = await centerOf(started);
    expect(lat).toBeCloseTo(48.844, 3);
    expect(lon).toBeCloseTo(2.351, 3);
    expect(zoom).toBe(15);
  });

  test('when the map style is unreachable, a message leads to the list of districts', async ({
    page,
  }) => {
    await page.unrouteAll();
    await mockGeoplateforme(page, { failStyle: true });
    await page.goto('/');

    await expect(page.getByText("La carte ne peut pas s'afficher.")).toBeVisible();
    await page.getByRole('link', { name: 'Aller à la liste des arrondissements' }).click();
    await expect(page).toHaveURL(/#districts$/);
  });
});

test.describe('around me, with a position in Paris', () => {
  test.use({ geolocation: POSITION, permissions: ['geolocation'] });

  test('AC-SITE-08: lists the nearest places within 500 m, with distance and direction, and centers the map', async ({
    page,
  }) => {
    await mockGeoplateforme(page);
    const map = await openHome(page);

    await page.getByRole('button', { name: 'Autour de moi' }).click();

    const items = aroundMeList(page);
    await expect(items.getByRole('heading')).toHaveText([
      'Hôtel de la Girafe',
      'Zélie Martin',
      'Rue Imaginaire',
    ]);
    await expect(items.locator('[data-card-distance]')).toHaveText(['10 m', '80 m', '90 m']);
    await expect(items.locator('[data-card-direction]')).toHaveText(['est', 'nord-est', 'est']);
    await expect(page.getByText('Les flèches sont orientées par rapport au nord.')).toBeVisible();
    await expect(page.getByRole('button', { name: 'Arrêter' })).toBeVisible();
    await expect
      .poll(async () => {
        const { lat, lon } = await centerOf(map);
        return Math.abs(lat - POSITION.latitude) + Math.abs(lon - POSITION.longitude);
      })
      .toBeLessThan(0.0001);

    await page.getByRole('button', { name: 'Arrêter' }).click();
    await expect(page.locator('[data-panel]')).toBeHidden();
    await expect(page.getByRole('button', { name: 'Autour de moi' })).toBeVisible();
  });
});

for (const { device, tag } of [
  { device: 'a desktop', tag: [] },
  { device: 'a phone', tag: ['@mobile'] },
]) {
  test.describe(`zoom of the list, on ${device}`, { tag }, () => {
    /** About 250 m from the places of the 5th district. */
    const READER = { latitude: 48.8441, longitude: 2.3429 };
    test.use({ geolocation: READER, permissions: ['geolocation'] });

    /** The places of the fixtures around the reader, as [lon, lat]. */
    const GIRAFE: [number, number] = [2.34412, 48.84621];
    const ZELIE: [number, number] = [2.3449, 48.8466];
    const RUE: [number, number] = [2.3452, 48.8459];

    const zoomOf = async (map: Locator) => (await centerOf(map)).zoom;

    /** Waits for the end of a move: two readings of the zoom in a row are the same. */
    async function settledZoom(map: Locator): Promise<number> {
      let last = Number.NaN;
      await expect
        .poll(
          async () => {
            const zoom = await zoomOf(map);
            const settled = zoom === last;
            last = zoom;
            return settled;
          },
          { intervals: [400] },
        )
        .toBe(true);
      return last;
    }

    /** Whether the points are on the part of the map that the panel does not cover. */
    async function expectInSight(page: Page, map: Locator, points: [number, number][]) {
      const box = await map.boundingBox();
      const panel = await page.locator('[data-panel]').boundingBox();
      if (!box || !panel) throw new Error('The map and the panel must be visible');
      const bottom = panel.x <= box.x && panel.width >= box.width ? panel.y : box.y + box.height;
      for (const point of points) {
        const { x, y } = await map.evaluate(
          (element: WithMap, at) => element.maplibre.project(at),
          point,
        );
        expect(x).toBeGreaterThan(0);
        expect(x).toBeLessThan(box.width);
        expect(y).toBeGreaterThan(0);
        expect(box.y + y).toBeLessThan(bottom);
      }
    }

    test('AC-SITE-53: the map shows every place of the list, and follows the filter until the reader zooms', async ({
      page,
    }) => {
      await mockGeoplateforme(page);
      const map = await openHome(page);
      await page.getByRole('button', { name: 'Autour de moi' }).click();
      await expect(aroundMeList(page)).toHaveCount(3);

      const zoom = await settledZoom(map);
      expect(zoom).toBeGreaterThanOrEqual(15);
      expect(zoom).toBeLessThan(17);
      await expectInSight(page, map, [GIRAFE, ZELIE, RUE]);
      const { lat, lon } = await centerOf(map);
      expect(lat).toBeCloseTo(READER.latitude, 5);
      expect(lon).toBeCloseTo(READER.longitude, 5);

      // Only the nearest place is left: the map comes closer.
      await page.getByRole('button', { name: 'Plaques' }).click();
      await page.getByRole('button', { name: 'Rues' }).click();
      await expect(aroundMeList(page)).toHaveCount(1);
      const closer = await settledZoom(map);
      expect(closer).toBeGreaterThan(zoom);
      await expectInSight(page, map, [GIRAFE]);

      await page.getByRole('button', { name: 'Zoom avant' }).click();
      await expect.poll(() => zoomOf(map)).toBeGreaterThan(closer + 0.5);
      const chosen = await settledZoom(map);
      await page.getByRole('button', { name: 'Rues' }).click();
      await expect(aroundMeList(page)).toHaveCount(2);
      expect(await settledZoom(map)).toBe(chosen);
    });

    test('AC-SITE-53: a walk keeps the zoom, and "Recentrer" chooses it again', async ({
      page,
      context,
    }) => {
      await mockGeoplateforme(page);
      const map = await openHome(page);
      await page.getByRole('button', { name: 'Autour de moi' }).click();
      await expect(aroundMeList(page)).toHaveCount(3);
      const zoom = await settledZoom(map);

      await context.setGeolocation(POSITION);
      await expect.poll(async () => (await centerOf(map)).lat).toBeCloseTo(POSITION.latitude, 5);
      expect(await settledZoom(map)).toBe(zoom);

      const box = await map.boundingBox();
      const x = (box?.x ?? 0) + (box?.width ?? 0) / 2;
      const y = (box?.y ?? 0) + 150;
      await page.mouse.move(x, y);
      await page.mouse.down();
      await page.mouse.move(x + 60, y + 40, { steps: 5 });
      await page.mouse.up();
      await page.getByRole('button', { name: 'Recentrer' }).click();
      await expect.poll(async () => (await centerOf(map)).lat).toBeCloseTo(POSITION.latitude, 5);
      expect(await settledZoom(map)).toBeGreaterThan(zoom);
      await expectInSight(page, map, [GIRAFE, ZELIE, RUE]);
    });
  });
}

test.describe('around me, before the map has loaded', () => {
  test.use({ geolocation: POSITION, permissions: ['geolocation'] });

  test('AC-SITE-31: "Around me" and the address search work while MapLibre is still loading', async ({
    page,
  }) => {
    await mockGeoplateforme(page);
    // The chunk of MapLibre never answers: the map stays empty.
    await page.route(/\/_astro\/map\.[\w-]+\.js$/, () => undefined);
    await page.goto('/');

    await page.getByRole('button', { name: 'Autour de moi' }).click();
    await expect(aroundMeList(page).getByRole('heading')).toHaveText([
      'Hôtel de la Girafe',
      'Zélie Martin',
      'Rue Imaginaire',
    ]);
    await page.getByRole('button', { name: 'Arrêter' }).click();

    await page.getByRole('combobox', { name: 'Chercher une adresse' }).fill('3 rue Imag');
    await expect(page.getByRole('option')).toHaveText(['3 Rue Imaginaire 75005 Paris', 'Fontaine Inventée']);
    await expect(page.locator('[data-map][data-ready]')).toHaveCount(0);
  });
});

test.describe('a list opened before the map has loaded', () => {
  test.use({ geolocation: POSITION, permissions: ['geolocation'] });

  /** Holds the chunk of MapLibre until the function returned is called. */
  async function holdMap(page: Page): Promise<() => void> {
    let release = () => {};
    const released = new Promise<void>((resolve) => (release = resolve));
    await page.route(/\/_astro\/map\.[\w-]+\.js$/, async (route) => {
      await released;
      await route.continue();
    });
    return release;
  }

  async function expectPlacesAround(page: Page, lat: number, lon: number): Promise<void> {
    const map = mapOf(page);
    await expect(map).toBeAttached();
    await expect
      .poll(async () => {
        const center = await centerOf(map);
        return Math.abs(center.lat - lat) + Math.abs(center.lon - lon);
      })
      .toBeLessThan(0.0001);
    // The places are near enough for the closest zoom of a list (ADR-0081).
    await expect.poll(async () => (await centerOf(map)).zoom).toBe(17);
    await expect
      .poll(() => renderedIds(map, ['places']))
      .toEqual(['mh-pa99000001:', 'plaque-9001:', 'street-90001:']);
  }

  test('AC-SITE-07, AC-SITE-08: the map starts on the reader, with their position and the places', async ({
    page,
  }) => {
    await mockGeoplateforme(page);
    const release = await holdMap(page);
    await page.goto('/');
    await page.getByRole('button', { name: 'Autour de moi' }).click();
    await expect(aroundMeList(page)).toHaveCount(3);

    release();
    await expectPlacesAround(page, POSITION.latitude, POSITION.longitude);
    expect(await renderedIds(mapOf(page), ['position'])).toHaveLength(1);
  });

  test('AC-SITE-07, AC-SITE-13: the map starts on the address, with the places', async ({ page }) => {
    await mockGeoplateforme(page);
    const release = await holdMap(page);
    await page.goto('/');
    await page.getByRole('combobox', { name: 'Chercher une adresse' }).fill('3 rue Imag');
    await page.getByRole('option').first().click();
    await expect(aroundMeList(page)).toHaveCount(3);

    release();
    await expectPlacesAround(page, 48.8462, 2.3442);
  });
});

test.describe('around me, when the page is hidden', () => {
  test.use({ geolocation: POSITION, permissions: ['geolocation'] });

  const setVisibility = (page: Page, state: 'hidden' | 'visible') =>
    page.evaluate((value) => {
      Object.defineProperty(document, 'visibilityState', { get: () => value, configurable: true });
      document.dispatchEvent(new Event('visibilitychange'));
    }, state);

  test('AC-SITE-33: the list stays, says that the position is no longer followed, and starts again', async ({
    page,
  }) => {
    await mockGeoplateforme(page);
    await openHome(page);
    await page.getByRole('button', { name: 'Autour de moi' }).click();
    const items = aroundMeList(page);
    await expect(items).toHaveCount(3);
    const message = page.getByText(
      'Votre position n\'est plus suivie. Appuyez sur "Autour de moi" pour la suivre à nouveau.',
    );

    await setVisibility(page, 'hidden');
    await expect(items).toHaveCount(3);
    await expect(message).toBeVisible();
    await expect(page.getByText('Les flèches sont orientées par rapport au nord.')).toBeVisible();
    await expect(page.getByRole('button', { name: 'Autour de moi' })).toBeVisible();

    await setVisibility(page, 'visible');
    await page.getByRole('button', { name: 'Autour de moi' }).click();
    await expect(page.getByRole('button', { name: 'Arrêter' })).toBeVisible();
    await expect(items).toHaveCount(3);
    await expect(message).toBeHidden();
  });
});

test.describe('around me, with more places within 500 m than the list shows', () => {
  test.use({ geolocation: POSITION, permissions: ['geolocation'] });

  /** 21 streets due north of the position, 22 m apart: all within 500 m. */
  const CROWDED_TILE = Array.from({ length: 21 }, (_, index) => ({
    id: `street-${99001 + index}`,
    slug: `rue-fictive-${index + 1}-${99001 + index}`,
    kind: 'street',
    name: `Rue fictive ${index + 1}`,
    lat: POSITION.latitude + (index + 1) * 0.0002,
    lon: POSITION.longitude,
    teaser_fr: 'Une rue fictive.',
    teaser_en: 'A fictional street.',
    themes: [],
  }));

  test('the summary says that the list leaves places out', async ({ page }) => {
    await mockGeoplateforme(page);
    const cell = encodeGeohash(POSITION.latitude, POSITION.longitude, TILE_PRECISION);
    await page.route('**/data/tiles/*.json', (route) =>
      new URL(route.request().url()).pathname === `/data/tiles/${cell}.json`
        ? route.fulfill({ json: CROWDED_TILE })
        : route.fulfill({ status: 404 }),
    );
    await openHome(page);

    await page.getByRole('button', { name: 'Autour de moi' }).click();

    await expect(aroundMeList(page)).toHaveCount(20);
    await expect(aroundMeList(page).last().getByRole('heading')).toHaveText('Rue fictive 20');
    await expect(page.locator('[data-panel-summary]')).toHaveText(
      'Plus de 20 lieux à moins de 500 m. Le plus proche : Rue fictive 1.',
    );
  });
});

test.describe('around me, when the tiles around the position cannot be fetched', () => {
  test.use({ geolocation: POSITION, permissions: ['geolocation'] });

  test('the panel says that the places could not be loaded, not that there are none', async ({
    page,
  }) => {
    await mockGeoplateforme(page);
    await page.route('**/data/tiles/*.json', (route) => route.abort('internetdisconnected'));
    await openHome(page);

    await page.getByRole('button', { name: 'Autour de moi' }).click();

    await expect(page.getByText("Les lieux de cette zone n'ont pas pu être chargés.")).toBeVisible();
    await expect(page.getByText('Aucun lieu à moins de 500 m', { exact: false })).toHaveCount(0);
    await expect(aroundMeList(page)).toHaveCount(0);
  });
});

test.describe('around me, when one tile around the position fails', () => {
  test.use({ geolocation: POSITION, permissions: ['geolocation'] });

  const PARTIAL = /^La liste est peut-être incomplète/;
  const [NEIGHBOR = ''] = geohashNeighbors(
    encodeGeohash(POSITION.latitude, POSITION.longitude, TILE_PRECISION),
  );
  const NEIGHBOR_PLACE = {
    id: 'street-99001',
    slug: 'rue-voisine-99001',
    kind: 'street',
    name: 'Rue voisine',
    lat: POSITION.latitude,
    lon: POSITION.longitude,
    teaser_fr: 'Une rue fictive.',
    teaser_en: 'A fictional street.',
    themes: [],
  };

  /** Serves the tile of the neighbor cell while `fails` is false for its nth request. */
  async function serveNeighbor(page: Page, fails: (request: number) => boolean): Promise<void> {
    let requests = 0;
    await page.route(`**/data/tiles/${NEIGHBOR}.json`, (route) => {
      requests += 1;
      return fails(requests) ? route.abort() : route.fulfill({ json: [NEIGHBOR_PLACE] });
    });
  }

  test('AC-SITE-44: a tile that fails once is asked again, without a message', async ({ page }) => {
    await mockGeoplateforme(page);
    await serveNeighbor(page, (request) => request === 1);
    // Without the map, which asks for the tiles too.
    await page.route(/\/_astro\/map\.[\w-]+\.js$/, () => undefined);
    await page.goto('/');

    await page.getByRole('button', { name: 'Autour de moi' }).click();
    await expect(aroundMeList(page)).toHaveCount(3);
    await expect(page.locator('[data-panel-message]')).toBeHidden();

    await expect(aroundMeList(page)).toHaveCount(4);
    await expect(aroundMeList(page).first().getByRole('heading')).toHaveText('Rue voisine');
    await expect(page.locator('[data-panel-message]')).toBeHidden();
  });

  test('AC-SITE-44: while a tile keeps failing, the panel says that the list may be incomplete', async ({
    page,
  }) => {
    let down = true;
    await mockGeoplateforme(page);
    await serveNeighbor(page, () => down);
    await openHome(page);

    await page.getByRole('button', { name: 'Autour de moi' }).click();
    await expect(page.getByText(PARTIAL)).toBeVisible();
    await expect(aroundMeList(page)).toHaveCount(3);

    down = false;
    await page.evaluate(() => window.dispatchEvent(new Event('online')));
    await expect(aroundMeList(page)).toHaveCount(4);
    await expect(page.locator('[data-panel-message]')).toBeHidden();
  });
});

test.describe('around me, on a phone', { tag: '@mobile' }, () => {
  const SCREEN = { width: 390, height: 844 };
  test.use({ viewport: SCREEN, geolocation: POSITION, permissions: ['geolocation'] });

  test('the map fills the screen, the sheet shows the first card, and its close button stops', async ({
    page,
  }) => {
    await mockGeoplateforme(page);
    await openHome(page);

    await page.getByRole('button', { name: 'Autour de moi' }).click();

    await expect(aroundMeList(page).first()).toBeInViewport({ ratio: 1 });
    expect(
      await page.locator('[data-map]').evaluate((map) => map.getBoundingClientRect().height),
    ).toBe(SCREEN.height);

    await page.getByRole('button', { name: 'Fermer' }).click();
    await expect(page.locator('[data-panel]')).toBeHidden();
    await expect(page.getByRole('button', { name: 'Autour de moi' })).toBeFocused();
  });
});

test.describe('home page map, on a phone', { tag: '@mobile' }, () => {
  test('AC-SITE-40: a tap on a place marker opens its card', async ({ page }) => {
    await mockGeoplateforme(page);
    const map = await openHome(page);
    await map.evaluate((element: WithMap) =>
      element.maplibre.jumpTo({ center: [2.3445, 48.8462], zoom: 17 }),
    );
    await expect.poll(() => renderedIds(map, ['places'])).toHaveLength(3);
    const point = await map.evaluate((element: WithMap) =>
      element.maplibre.project([2.34412, 48.84621]),
    );
    const box = await map.boundingBox();

    await page.touchscreen.tap((box?.x ?? 0) + point.x, (box?.y ?? 0) + point.y);

    await expect(
      page.locator('.place-popup').getByRole('link', { name: 'Hôtel de la Girafe' }),
    ).toHaveAttribute('href', '/places/hotel-de-la-girafe-pa99000001/');
  });
});

test.describe('filter by kind', () => {
  test.use({ geolocation: POSITION, permissions: ['geolocation'] });

  const kindButton = (page: Page, name: string) =>
    page.getByRole('group', { name: 'Types de lieux affichés' }).getByRole('button', { name });

  test('AC-SITE-41: a kind turned off leaves the map and the counts of the districts', async ({
    page,
  }) => {
    await mockGeoplateforme(page);
    const map = await openHome(page);
    await expect
      .poll(() => renderedIds(map, ['district-circles']))
      .toEqual(['paris-04:1', 'paris-05:3']);

    await kindButton(page, 'Monuments').click();
    await expect.poll(() => renderedIds(map, ['district-circles'])).toEqual(['paris-05:2']);
    await kindButton(page, 'Rues').click();
    await expect(kindButton(page, 'Plaques')).toHaveAttribute('aria-disabled', 'true');
    // Forced: Playwright waits for an `aria-disabled` button to be enabled.
    await kindButton(page, 'Plaques').click({ force: true });
    await expect(kindButton(page, 'Plaques')).toHaveAttribute('aria-pressed', 'true');

    await map.evaluate((element: WithMap) =>
      element.maplibre.jumpTo({ center: [2.3445, 48.8462], zoom: 17 }),
    );
    await expect.poll(() => renderedIds(map, ['places'])).toEqual(['plaque-9001:']);

    await kindButton(page, 'Monuments').click();
    await expect.poll(() => renderedIds(map, ['places'])).toEqual(['mh-pa99000001:', 'plaque-9001:']);
    const point = await map.evaluate((element: WithMap) =>
      element.maplibre.project([2.34412, 48.84621]),
    );
    const box = await map.boundingBox();
    await page.mouse.click((box?.x ?? 0) + point.x, (box?.y ?? 0) + point.y);
    await expect(page.locator('.place-popup')).toContainText('Hôtel de la Girafe');
    await kindButton(page, 'Monuments').click();
    await expect(page.locator('.place-popup')).toHaveCount(0);

    await page.reload();
    for (const name of ['Monuments', 'Plaques', 'Rues']) {
      await expect(kindButton(page, name)).toHaveAttribute('aria-pressed', 'true');
    }
  });

  test('AC-SITE-42: the lists hold the nearest places of the kinds shown', async ({ page }) => {
    await mockGeoplateforme(page);
    await openHome(page);
    await kindButton(page, 'Monuments').click();

    await page.getByRole('button', { name: 'Autour de moi' }).click();
    const names = aroundMeList(page).getByRole('heading');
    await expect(names).toHaveText(['Zélie Martin', 'Rue Imaginaire']);
    await kindButton(page, 'Rues').click();
    await expect(names).toHaveText(['Zélie Martin']);

    await page.evaluate(() => {
      Object.defineProperty(document, 'visibilityState', { get: () => 'hidden' });
      document.dispatchEvent(new Event('visibilitychange'));
    });
    await kindButton(page, 'Rues').click();
    await expect(names).toHaveText(['Zélie Martin', 'Rue Imaginaire']);
    await expect(page.locator('[data-panel-message]')).toContainText(
      "Votre position n'est plus suivie.",
    );

    const field = page.getByRole('combobox', { name: 'Chercher une adresse' });
    await field.fill('3 rue Imag');
    await page.getByRole('option').first().click();
    await expect(names).toHaveText(['Zélie Martin', 'Rue Imaginaire']);
  });

  test('AC-SITE-42: the filter comes before the limit of 20, and says when it hides everything', async ({
    page,
  }) => {
    await mockGeoplateforme(page);
    const cell = encodeGeohash(POSITION.latitude, POSITION.longitude, TILE_PRECISION);
    const place = (kind: string, index: number) => ({
      id: `${kind}-${index}`,
      slug: `${kind}-${index}`,
      kind,
      name: `${kind} ${index}`,
      lat: POSITION.latitude + index * 0.0001,
      lon: POSITION.longitude,
      teaser_fr: 'Un lieu fictif.',
      teaser_en: 'A fictional place.',
      themes: [],
    });
    const places = [
      ...Array.from({ length: 21 }, (_, index) => place('street', index + 1)),
      place('plaque', 30),
    ];
    await page.route('**/data/tiles/*.json', (route) =>
      new URL(route.request().url()).pathname === `/data/tiles/${cell}.json`
        ? route.fulfill({ json: places })
        : route.fulfill({ status: 404 }),
    );
    await openHome(page);
    await page.getByRole('button', { name: 'Autour de moi' }).click();
    await expect(aroundMeList(page)).toHaveCount(20);

    await kindButton(page, 'Rues').click();
    await expect(aroundMeList(page).getByRole('heading')).toHaveText(['plaque 30']);
    await kindButton(page, 'Plaques').click();
    await expect(aroundMeList(page)).toHaveCount(0);
    await expect(page.locator('[data-panel-message]')).toHaveText(
      "Aucun lieu des types choisis à moins de 500 m. Le filtre de la carte en masque d'autres.",
    );
  });
});

for (const { device, tag } of [
  { device: 'a desktop', tag: [] },
  { device: 'a phone', tag: '@mobile' },
]) {
  test.describe(`expanded map, on ${device}`, { tag }, () => {
    const expand = (page: Page) => page.getByRole('button', { name: 'Agrandir la carte' });
    const reduce = (page: Page) => page.getByRole('button', { name: 'Réduire la carte' });

    test.describe('with a position in Paris', () => {
      test.use({ geolocation: POSITION, permissions: ['geolocation'] });

      test('AC-SITE-43: the map takes the whole window, then comes back where it was', async ({
        page,
      }) => {
        await mockGeoplateforme(page);
        const map = await openHome(page);
        await map.evaluate((element: WithMap) =>
          element.maplibre.jumpTo({ center: [2.3445, 48.8462], zoom: 17 }),
        );
        const before = await centerOf(map);

        await expand(page).click();
        const { width, height } = page.viewportSize() ?? { width: 0, height: 0 };
        await expect.poll(() => map.boundingBox()).toEqual({ x: 0, y: 0, width, height });
        await expect(page.getByRole('combobox')).toHaveCount(0);
        await page.locator('header .logo').evaluate((link: HTMLElement) => link.focus());
        await expect(reduce(page)).toBeFocused();

        await page.keyboard.press('Escape');
        await expect(expand(page)).toBeVisible();
        await expect(page.getByRole('combobox')).toBeVisible();
        const after = await centerOf(map);
        expect(after.lat).toBeCloseTo(before.lat, 5);
        expect(after.lon).toBeCloseTo(before.lon, 5);
        expect(after.zoom).toBe(before.zoom);
      });

      test('AC-SITE-43: the filter and "Around me" work, and Escape closes the card first', async ({
        page,
      }) => {
        await mockGeoplateforme(page);
        const map = await openHome(page);
        await expand(page).click();

        await page.getByRole('button', { name: 'Rues' }).click();
        await page.getByRole('button', { name: 'Autour de moi' }).click();
        await expect(aroundMeList(page).getByRole('heading')).toHaveText([
          'Hôtel de la Girafe',
          'Zélie Martin',
        ]);
        await expect(aroundMeList(page).first()).toBeInViewport({ ratio: 1 });
        await page.getByRole('button', { name: 'Fermer' }).click();
        await expect(page.getByRole('button', { name: 'Autour de moi' })).toBeFocused();

        await map.evaluate((element: WithMap) =>
          element.maplibre.jumpTo({ center: [2.3445, 48.8462], zoom: 17 }),
        );
        await expect.poll(() => renderedIds(map, ['places'])).toHaveLength(2);
        const point = await map.evaluate((element: WithMap) =>
          element.maplibre.project([2.34412, 48.84621]),
        );
        await page.mouse.click(point.x, point.y);
        await expect(page.locator('.place-popup')).toBeVisible();
        await page.keyboard.press('Escape');
        await expect(page.locator('.place-popup')).toHaveCount(0);
        await expect(reduce(page)).toBeVisible();
        await reduce(page).click();
        await expect(expand(page)).toBeVisible();
      });
    });

    test('AC-SITE-43: a refused position reduces the map and leads to the address search', async ({
      page,
    }) => {
      await mockGeoplateforme(page);
      await openHome(page);
      await expand(page).click();

      await page.getByRole('button', { name: 'Autour de moi' }).click();

      await expect(expand(page)).toBeAttached();
      await expect(page.getByRole('combobox', { name: 'Chercher une adresse' })).toBeFocused();
    });
  });
}

test.describe('return to the map', () => {
  const GIRAFE = '/places/hotel-de-la-girafe-pa99000001/';
  const backToMap = (page: Page) => page.getByRole('link', { name: 'Retour à la carte' });

  test('AC-SITE-45: the map comes back as it was left, not after a reload', async ({ page }) => {
    await mockGeoplateforme(page);
    const map = await openHome(page);
    await page.getByRole('button', { name: 'Rues' }).click();
    await page.getByRole('button', { name: 'Agrandir la carte' }).click();
    await map.evaluate((element: WithMap) =>
      element.maplibre.jumpTo({ center: [2.3447, 48.8464], zoom: 16.4 }),
    );
    await expect.poll(() => renderedIds(map, ['places'])).toHaveLength(2);

    const expectSameMap = async () => {
      await expect(map).toBeAttached();
      const { lat, lon, zoom } = await centerOf(map);
      expect(lat).toBeCloseTo(48.8464, 5);
      expect(lon).toBeCloseTo(2.3447, 5);
      expect(zoom).toBeCloseTo(16.4, 5);
      await expect(page.getByRole('button', { name: 'Rues' })).toHaveAttribute('aria-pressed', 'false');
      await expect(page.getByRole('button', { name: 'Réduire la carte' })).toBeVisible();
      await expect.poll(() => renderedIds(map, ['places'])).toHaveLength(2);
    };
    const openPlace = async () => {
      const point = await map.evaluate((element: WithMap) =>
        element.maplibre.project([2.34412, 48.84621]),
      );
      await page.mouse.click(point.x, point.y);
      await page.locator('.place-popup').getByRole('link', { name: 'Hôtel de la Girafe' }).click();
      await expect(page).toHaveURL(GIRAFE);
    };

    await openPlace();
    await page.goBack();
    await expectSameMap();

    await openPlace();
    await page.getByRole('link', { name: 'Zélie Martin' }).click();
    await expect(page.getByRole('heading', { level: 1 })).toHaveText('Zélie Martin');
    await backToMap(page).click();
    await expectSameMap();
    await expect(page).toHaveURL('/');

    await page.reload();
    await expect(map).toBeAttached();
    expect((await centerOf(map)).zoom).toBeLessThan(13);
    await expect(page.getByRole('button', { name: 'Rues' })).toHaveAttribute('aria-pressed', 'true');
    await expect(page.getByRole('button', { name: 'Agrandir la carte' })).toBeVisible();
  });

  test('AC-SITE-46: from a place page opened first, the button opens the map on the place', async ({
    page,
  }) => {
    await mockGeoplateforme(page);
    await page.goto(GIRAFE);
    // The link of the page itself, which works without JavaScript.
    await expect(backToMap(page)).toHaveAttribute('href', '/#place=48.84621,2.34412');

    await backToMap(page).click();
    const map = mapOf(page);
    await expect(map).toBeAttached();
    const { lat, lon, zoom } = await centerOf(map);
    expect(lat).toBeCloseTo(48.84621, 5);
    expect(lon).toBeCloseTo(2.34412, 5);
    expect(zoom).toBe(16);
  });

  test.describe('with the map centered on the reader', () => {
    /** About 250 m from the Hôtel de la Girafe, with digits that its coordinates do not have. */
    const READER = { latitude: 48.8441, longitude: 2.3429 };
    test.use({ geolocation: READER, permissions: ['geolocation'] });

    for (const stopped of [false, true]) {
      test(`AC-SITE-47: the position is not stored, ${stopped ? 'once stopped' : 'while followed'}`, async ({
        page,
      }) => {
        await mockGeoplateforme(page);
        const map = await openHome(page);
        await page.getByRole('button', { name: 'Autour de moi' }).click();
        await expect(aroundMeList(page)).toHaveCount(3);
        await expect.poll(async () => (await centerOf(map)).lat).toBeCloseTo(READER.latitude, 5);
        if (stopped) {
          await page.getByRole('button', { name: 'Arrêter' }).click();
          await expect.poll(() => renderedIds(map, ['places'])).toContain('mh-pa99000001:');
          const point = await map.evaluate((element: WithMap) =>
            element.maplibre.project([2.34412, 48.84621]),
          );
          const box = await map.boundingBox();
          await page.mouse.click((box?.x ?? 0) + point.x, (box?.y ?? 0) + point.y);
        }
        await page.getByRole('link', { name: 'Hôtel de la Girafe' }).click();
        await expect(page).toHaveURL(GIRAFE);

        const stored = await page.evaluate(() =>
          JSON.stringify([{ ...localStorage }, { ...sessionStorage }]),
        );
        expect(stored).toContain('48.84621');
        expect(stored).not.toContain('48.844');
        expect(stored).not.toContain('2.3429');

        await page.goBack();
        await expect(map).toBeAttached();
        const { lat, lon } = await centerOf(map);
        expect(lat).toBeCloseTo(48.84621, 5);
        expect(lon).toBeCloseTo(2.34412, 5);
      });
    }
  });
});

/** The relative luminance of a computed `rgb()` color (WCAG 2.2). */
function luminance(color: string): number {
  const [red = 0, green = 0, blue = 0] = (color.match(/[\d.]+/g) ?? []).slice(0, 3).map((value) => {
    const channel = Number(value) / 255;
    return channel <= 0.03928 ? channel / 12.92 : ((channel + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * red + 0.7152 * green + 0.0722 * blue;
}

/** The contrast between a color of an element and the background of another (WCAG 2.2). */
async function contrastBetween(
  element: Locator,
  property: 'borderTopColor' | 'backgroundColor',
  background: Locator,
): Promise<number> {
  const color = await element.evaluate((node, name) => getComputedStyle(node)[name], property);
  const behind = await background.evaluate((node) => getComputedStyle(node).backgroundColor);
  const [lighter = 0, darker = 0] = [luminance(color), luminance(behind)].sort((a, b) => b - a);
  return (lighter + 0.05) / (darker + 0.05);
}

test.describe('non-text contrast', () => {
  test.use({ geolocation: POSITION, permissions: ['geolocation'] });

  test('the search field and the sheet handle stand out at 3:1 at least', async ({ page }) => {
    await mockGeoplateforme(page);
    await openHome(page);
    const search = page.getByRole('combobox', { name: 'Chercher une adresse' });
    expect(
      await contrastBetween(search, 'borderTopColor', page.locator('body')),
    ).toBeGreaterThanOrEqual(3);

    await page.getByRole('button', { name: 'Autour de moi' }).click();
    const handleBar = page.locator('[data-sheet-handle] .handle-bar');
    expect(
      await contrastBetween(handleBar, 'backgroundColor', page.locator('[data-panel]')),
    ).toBeGreaterThanOrEqual(3);
  });

  test('the zoom buttons of the map are 44 px and take the focus outline of the site', async ({
    page,
  }) => {
    await mockGeoplateforme(page);
    await openHome(page);
    const zoomIn = page.getByRole('button', { name: 'Zoom avant' });

    // Back from the next button, so that the focus comes from the keyboard.
    await zoomIn.focus();
    await page.keyboard.press('Tab');
    await page.keyboard.press('Shift+Tab');

    await expect(zoomIn).toBeFocused();
    expect(await zoomIn.boundingBox()).toMatchObject({ width: 44, height: 44 });
    await expect(zoomIn).toHaveCSS('outline-style', 'solid');
    await expect(zoomIn).toHaveCSS('outline-width', '3px');
    await expect(zoomIn).toHaveCSS('box-shadow', 'none');
  });
});

test.describe('around me, while the position is awaited', () => {
  /** Playwright's emulation always answers: a stub stands for a position that never comes. */
  async function stubGeolocation(page: Page, answer: 'never' | 'timeout'): Promise<void> {
    await page.addInitScript((answer) => {
      navigator.geolocation.watchPosition = (_success, error, options) => {
        // At once rather than after the timeout asked, which only has to be there.
        if (answer === 'timeout' && options?.timeout !== undefined) {
          setTimeout(() => error?.({ code: 3, PERMISSION_DENIED: 1, TIMEOUT: 3 } as never), 0);
        }
        Reflect.set(window, 'timeout', options?.timeout);
        return 1;
      };
      navigator.geolocation.clearWatch = () => Reflect.set(window, 'cleared', true);
    }, answer);
  }

  test('the button keeps the focus and cancels the request', async ({ page }) => {
    await mockGeoplateforme(page);
    await stubGeolocation(page, 'never');
    await openHome(page);

    await page.getByRole('button', { name: 'Autour de moi' }).focus();
    await page.keyboard.press('Enter');
    const locating = page.getByRole('button', { name: 'Localisation … Annuler' });
    await expect(locating).toBeFocused();
    expect(await page.evaluate(() => Reflect.get(window, 'timeout'))).toBe(15_000);

    await page.keyboard.press('Enter');
    await expect(page.getByRole('button', { name: 'Autour de moi' })).toBeFocused();
    expect(await page.evaluate(() => Reflect.get(window, 'cleared'))).toBe(true);
    await expect(page.locator('[data-panel]')).toBeHidden();
  });

  test('a position that does not come in time gives the message of an unavailable position', async ({
    page,
  }) => {
    await mockGeoplateforme(page);
    await stubGeolocation(page, 'timeout');
    await openHome(page);

    await page.getByRole('button', { name: 'Autour de moi' }).click();

    await expect(
      page.getByText("Votre position n'est pas disponible. Cherchez une adresse à la place."),
    ).toBeVisible();
    await expect(page.getByRole('combobox', { name: 'Chercher une adresse' })).toBeFocused();
    await expect(page.getByRole('button', { name: 'Autour de moi' })).toBeVisible();
  });
});

test.describe('around me, with a position in Paris and the service worker', () => {
  test.use({ geolocation: POSITION, permissions: ['geolocation'], serviceWorkers: 'allow' });

  test('AC-SITE-16: the position is neither stored, nor in the URL, nor in any request', async ({
    page,
  }) => {
    const requests: string[] = [];
    page.on('request', (request) => requests.push(`${request.url()} ${request.postData() ?? ''}`));
    await mockGeoplateforme(page);
    await openHome(page);
    // The caches of the service worker are filled only once it controls the page.
    await page.waitForFunction(() => navigator.serviceWorker.controller !== null);

    await page.getByRole('button', { name: 'Autour de moi' }).click();
    await expect(aroundMeList(page)).toHaveCount(3);

    const traces = ['48.846', '2.344', '48,846', '2,344'];
    const stored = await page.evaluate(async () => {
      const cached: string[] = [];
      for (const name of await caches.keys()) {
        const cache = await caches.open(name);
        cached.push(name, ...(await cache.keys()).map((request) => request.url));
      }
      const databases = (await indexedDB.databases()).map((database) => database.name ?? '');
      return [
        JSON.stringify({ ...localStorage }),
        JSON.stringify({ ...sessionStorage }),
        document.cookie,
        window.location.href,
        ...databases,
        ...cached,
      ].join('\n');
    });
    for (const trace of traces) {
      expect(stored).not.toContain(trace);
      expect(requests.filter((request) => request.includes(trace))).toEqual([]);
    }
  });
});

test.describe('around me, without a position in Paris', () => {
  test('AC-SITE-09: a refused position gives a message and moves the focus to the address search', async ({
    page,
  }) => {
    const errors: string[] = [];
    page.on('console', (message) => {
      if (message.type() === 'error') errors.push(message.text());
    });
    page.on('pageerror', (error) => errors.push(error.message));
    await mockGeoplateforme(page);
    await openHome(page);

    await page.getByRole('button', { name: 'Autour de moi' }).click();

    await expect(
      page.getByText("Votre position n'est pas disponible. Cherchez une adresse à la place."),
    ).toBeVisible();
    await expect(page.getByRole('combobox', { name: 'Chercher une adresse' })).toBeFocused();
    await expect(page.getByRole('button', { name: 'Autour de moi' })).toBeEnabled();
    expect(errors).toEqual([]);
  });

  test.describe('outside Paris', () => {
    test.use({ geolocation: LYON, permissions: ['geolocation'] });

    test('AC-SITE-10: a position outside Paris gives a message, and the map shows Paris', async ({
      page,
    }) => {
      await mockGeoplateforme(page);
      const map = await openHome(page);
      await map.evaluate((element: WithMap) =>
        element.maplibre.jumpTo({ center: [2.3445, 48.8462], zoom: 17 }),
      );

      await page.getByRole('button', { name: 'Autour de moi' }).click();

      await expect(page.getByText("Lieu-dit ne couvre que Paris pour l'instant.")).toBeVisible();
      await expect.poll(async () => (await centerOf(map)).zoom).toBeLessThan(13);
      const { lat, lon } = await centerOf(map);
      expect(lat).toBeGreaterThan(48.8);
      expect(lat).toBeLessThan(48.91);
      expect(lon).toBeGreaterThan(2.22);
      expect(lon).toBeLessThan(2.47);
    });
  });
});

test('when the address search cannot be reached, its status says so', async ({ page }) => {
  await mockGeoplateforme(page);
  await page.route(`${GEOPLATEFORME}/geocodage/search**`, (route) =>
    route.fulfill({ status: 503, headers: { 'access-control-allow-origin': '*' } }),
  );
  await openHome(page);

  await page.getByRole('combobox', { name: 'Chercher une adresse' }).fill('3 rue Imag');

  await expect(page.locator('[data-search-status]')).toHaveText(
    "La recherche d'adresse ne répond pas pour l'instant.",
  );
  await expect(page.getByRole('option')).toHaveCount(0);
});

test('AC-SITE-13: picking an address centers the map on it and lists the nearest places', async ({
  page,
}) => {
  const searches = await mockGeoplateforme(page);
  const map = await openHome(page);
  const field = page.getByRole('combobox', { name: 'Chercher une adresse' });

  await field.fill('3 rue Imag');
  const options = page.getByRole('option');
  await expect(options).toHaveText(['3 Rue Imaginaire 75005 Paris', 'Fontaine Inventée']);
  await field.press('ArrowDown');
  await expect(options.first()).toHaveAttribute('aria-selected', 'true');
  await field.press('Enter');

  await expect(field).toHaveValue('3 Rue Imaginaire 75005 Paris');
  await expect(page.getByRole('heading', { name: 'Autour de 3 Rue Imaginaire 75005 Paris' })).toBeVisible();
  const items = aroundMeList(page);
  await expect(items.getByRole('heading')).toHaveText([
    'Hôtel de la Girafe',
    'Zélie Martin',
    'Rue Imaginaire',
  ]);
  await expect(items.locator('[data-card-distance]')).toHaveText(['10 m', '70 m', '80 m']);
  await expect
    .poll(async () => {
      const { lat, lon } = await centerOf(map);
      return Math.abs(lat - 48.8462) + Math.abs(lon - 2.3442);
    })
    .toBeLessThan(0.0001);

  const url = new URL(searches.at(-1)?.url() ?? '');
  expect(`${url.origin}${url.pathname}`).toBe(`${GEOPLATEFORME}/geocodage/search`);
  expect(Object.fromEntries(url.searchParams)).toEqual({
    autocomplete: '1',
    index: 'address,poi',
    citycode: '75056',
    limit: '5',
    q: '3 rue Imag',
  });
});

test.describe('hosts', () => {
  test.use({ geolocation: POSITION, permissions: ['geolocation'] });

  test('AC-SITE-15: the home page reaches only its own origin and the Géoplateforme', async ({
    page,
    baseURL,
  }) => {
    const hosts = new Set<string>();
    page.on('request', (request) => hosts.add(new URL(request.url()).origin));
    await mockGeoplateforme(page);
    const map = await openHome(page);

    await map.evaluate((element: WithMap) =>
      element.maplibre.jumpTo({ center: [2.3445, 48.8462], zoom: 17 }),
    );
    await expect.poll(() => renderedIds(map, ['places'])).toHaveLength(3);
    await page.getByRole('button', { name: 'Autour de moi' }).click();
    await expect(aroundMeList(page)).toHaveCount(3);
    await page.getByRole('combobox', { name: 'Chercher une adresse' }).fill('3 rue Imag');
    await expect(page.getByRole('option')).toHaveCount(2);
    await page.goto('/places/hotel-de-la-girafe-pa99000001/');

    expect([...hosts].sort()).toEqual([baseURL, GEOPLATEFORME].sort());
  });
});

test.describe('coverage', () => {
  test.use({ geolocation: FAR_FROM_PLACES, permissions: ['geolocation'] });

  test('AC-SITE-29: with places in one district, the home page and "Around me" name it', async ({
    page,
  }) => {
    await mockGeoplateforme(page);
    await page.goto(`${COVERAGE_VARIANTS['one-district']}/`);

    await expect(page.getByText("Arrondissements couverts pour l'instant : 5e.")).toBeVisible();
    const districts = page.locator('#districts li');
    await expect(districts).toHaveCount(20);
    await expect(districts.filter({ hasText: 'Bientôt' })).toHaveCount(19);
    await expect(
      districts.filter({ has: page.getByRole('link', { name: '5e arrondissement', exact: true }) }),
    ).toContainText('3 lieux');

    await page.getByRole('button', { name: 'Autour de moi' }).click();
    await expect(page.locator('[data-panel-message]')).toHaveText(
      "Aucun lieu à moins de 500 m. Déplacez la carte pour explorer. Arrondissements couverts pour l'instant : 5e.",
    );

    await page.goto(`${COVERAGE_VARIANTS['one-district']}/en/`);
    await expect(page.getByText('Districts covered so far: 5th.')).toBeVisible();
    await expect(page.locator('#districts li').filter({ hasText: 'Coming soon' })).toHaveCount(19);
  });

  test('AC-SITE-29: with places in the 20 districts, no coverage text appears', async ({ page }) => {
    await mockGeoplateforme(page);
    await page.goto(`${COVERAGE_VARIANTS['all-districts']}/`);

    await expect(page.locator('#districts li')).toHaveCount(20);
    await expect(page.getByText('Bientôt')).toHaveCount(0);
    await expect(page.getByText('Arrondissements couverts')).toHaveCount(0);

    await page.getByRole('button', { name: 'Autour de moi' }).click();
    await expect(page.locator('[data-panel-message]')).toHaveText(
      'Aucun lieu à moins de 500 m. Déplacez la carte pour explorer.',
    );
  });
});
