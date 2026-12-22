import { expect, test, type Locator, type Page } from '@playwright/test';
import { GEOPLATEFORME, mockGeoplateforme } from './geoplateforme';

const PLACE = '/places/hotel-de-la-girafe-pa99000001/';
const LAYERS = ['today', 'aerial-1950', 'etat-major'];

interface MapHandle {
  getCenter(): { lng: number; lat: number };
  getZoom(): number;
  getMaxZoom(): number;
  jumpTo(options: { zoom: number }): void;
  getLayoutProperty(layer: string, property: string): unknown;
}

type WithMap = HTMLElement & { maplibre: MapHandle };

/** The WMTS layers whose tiles the page requested. */
function watchTileLayers(page: Page): Set<string> {
  const layers = new Set<string>();
  page.on('request', (request) => {
    const url = new URL(request.url());
    if (url.origin === GEOPLATEFORME && url.pathname === '/wmts') {
      layers.add(url.searchParams.get('LAYER') ?? '');
    }
  });
  return layers;
}

async function openPlaceMap(page: Page, path = PLACE): Promise<Locator> {
  await page.goto(path);
  await page.getByRole('heading', { name: /Hier et aujourd'hui|Then and now/ }).scrollIntoViewIfNeeded();
  const map = page.locator('[data-history] [data-map][data-ready]');
  await expect(map).toBeAttached();
  return map;
}

const visibleLayers = (map: Locator) =>
  map.evaluate(
    (element: WithMap, ids) =>
      ids.filter((id) => element.maplibre.getLayoutProperty(id, 'visibility') !== 'none'),
    LAYERS,
  );

test.describe('place page map', () => {
  test.beforeEach(async ({ page }) => {
    await mockGeoplateforme(page);
  });

  test('the map is announced as the map around the place, not as the map of Paris', async ({
    page,
  }) => {
    await openPlaceMap(page);
    await expect(page.locator('[data-history] canvas')).toHaveAttribute(
      'aria-label',
      'Carte autour du lieu',
    );
  });

  test('the zoom buttons are 44 px and take the focus outline of the site', async ({ page }) => {
    await openPlaceMap(page);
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

  test('AC-SITE-14: the control switches between the layers, shows their names and dates, and works with the keyboard', async ({
    page,
  }) => {
    const tiles = watchTileLayers(page);
    const map = await openPlaceMap(page);
    const { lat, lon, zoom } = await map.evaluate((element: WithMap) => {
      const center = element.maplibre.getCenter();
      return { lat: center.lat, lon: center.lng, zoom: element.maplibre.getZoom() };
    });
    expect(lat).toBeCloseTo(48.84621, 5);
    expect(lon).toBeCloseTo(2.34412, 5);
    expect(zoom).toBe(15);

    const control = page.getByRole('group', { name: 'Fond de carte' });
    const radios = control.getByRole('radio');
    await expect(radios).toHaveCount(3);
    await expect(control.locator('label')).toHaveText([
      /Carte actuelle\s*Aujourd'hui/,
      /Photos aériennes\s*1950–1965/,
      /Carte d'état-major\s*1820–1866/,
    ]);
    await expect(control.getByRole('radio', { name: "Carte actuelle Aujourd'hui" })).toBeChecked();
    expect(await visibleLayers(map)).toEqual(['today']);
    await expect.poll(() => [...tiles]).toEqual(['GEOGRAPHICALGRIDSYSTEMS.PLANIGNV2']);

    await control.getByText('Photos aériennes').click();
    await expect(control.getByRole('radio', { name: 'Photos aériennes 1950–1965' })).toBeChecked();
    expect(await visibleLayers(map)).toEqual(['aerial-1950']);
    await expect.poll(() => tiles.has('ORTHOIMAGERY.ORTHOPHOTOS.1950-1965')).toBe(true);

    await expect(control.getByRole('radio', { name: 'Photos aériennes 1950–1965' })).toBeFocused();
    await page.keyboard.press('ArrowRight');
    await expect(control.getByRole('radio', { name: "Carte d'état-major 1820–1866" })).toBeChecked();
    expect(await visibleLayers(map)).toEqual(['etat-major']);
    await expect.poll(() => tiles.has('GEOGRAPHICALGRIDSYSTEMS.ETATMAJOR40')).toBe(true);

    await page.keyboard.press('ArrowLeft');
    await page.keyboard.press('ArrowLeft');
    await expect(control.getByRole('radio', { name: "Carte actuelle Aujourd'hui" })).toBeChecked();
    expect(await visibleLayers(map)).toEqual(['today']);
  });

  test('the map cannot zoom beyond the last zoom of the visible layer', async ({ page }) => {
    const map = await openPlaceMap(page);
    const zoom = () => map.evaluate((element: WithMap) => element.maplibre.getZoom());
    const maxZoom = () => map.evaluate((element: WithMap) => element.maplibre.getMaxZoom());
    expect(await maxZoom()).toBe(19);
    await map.evaluate((element: WithMap) => element.maplibre.jumpTo({ zoom: 18 }));

    await page.getByText("Carte d'état-major").click();
    expect(await maxZoom()).toBe(15);
    expect(await zoom()).toBe(15);

    await page.getByText('Photos aériennes').click();
    expect(await maxZoom()).toBe(18);
    expect(await zoom()).toBe(15);
  });

  test('the chosen layer is remembered for the next place pages, in both languages', async ({
    page,
  }) => {
    await openPlaceMap(page);
    await page.getByText("Carte d'état-major").click();
    expect(await page.evaluate(() => localStorage.getItem('lieudit:settings'))).toBe(
      '{"version":1,"data":{"historicalLayer":"etat-major"}}',
    );

    const map = await openPlaceMap(page, `/en${PLACE}`);
    await expect(page.getByRole('radio', { name: 'État-major map 1820–1866' })).toBeChecked();
    expect(await visibleLayers(map)).toEqual(['etat-major']);
  });

  test('an unknown remembered layer falls back to today', async ({ page }) => {
    await page.addInitScript(() =>
      localStorage.setItem('lieudit:settings', '{"version":1,"data":{"historicalLayer":"cassini"}}'),
    );
    const map = await openPlaceMap(page);
    await expect(page.getByRole('radio', { name: "Carte actuelle Aujourd'hui" })).toBeChecked();
    expect(await visibleLayers(map)).toEqual(['today']);
  });

  test('the map is loaded only when it comes into view', async ({ page }) => {
    await page.setViewportSize({ width: 390, height: 500 });
    const requests: string[] = [];
    page.on('request', (request) => {
      if (request.url().startsWith(GEOPLATEFORME) || request.url().includes('maplibre')) {
        requests.push(request.url());
      }
    });
    await page.goto(PLACE);
    await page.waitForLoadState('networkidle');
    expect(requests).toEqual([]);
    await expect(page.getByRole('group', { name: 'Fond de carte' })).toBeHidden();

    await openPlaceMap(page);
    expect(requests.length).toBeGreaterThan(0);
    await expect(page.getByRole('group', { name: 'Fond de carte' })).toBeVisible();
  });

  test('AC-SITE-31: the place page links no style sheet of MapLibre before the map comes into view', async ({
    page,
  }) => {
    await page.setViewportSize({ width: 390, height: 500 });
    const mapLibreSheet = page.locator('link[rel="stylesheet"][href*="maplibre-gl"]');
    await page.goto(PLACE);
    await page.waitForLoadState('networkidle');
    await expect(mapLibreSheet).toHaveCount(0);

    await openPlaceMap(page);
    await expect(mapLibreSheet).toHaveCount(1);
  });

  test('AC-SITE-32: the scroll wheel over the map scrolls the page and leaves the map as it is', async ({
    page,
  }) => {
    await page.setViewportSize({ width: 800, height: 600 });
    const map = await openPlaceMap(page);
    const zoom = () => map.evaluate((element: WithMap) => element.maplibre.getZoom());
    const before = await zoom();
    const scrolled = await page.evaluate(() => window.scrollY);
    const box = await map.boundingBox();
    if (!box) throw new Error('The map has no box');
    await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2);

    await page.mouse.wheel(0, 300);

    await expect.poll(() => page.evaluate(() => window.scrollY)).toBeGreaterThan(scrolled);
    expect(await zoom()).toBe(before);
    await expect(map.locator('.maplibregl-desktop-message')).toHaveText(
      /^Utilisez (Ctrl|⌘) et la molette pour zoomer sur la carte$/,
    );
  });

  test('when the map tiles are unreachable, the section says the map cannot be displayed', async ({
    page,
  }) => {
    await page.route(`${GEOPLATEFORME}/wmts**`, (route) => route.fulfill({ status: 503 }));
    await page.goto(PLACE);
    await page.getByRole('heading', { name: "Hier et aujourd'hui" }).scrollIntoViewIfNeeded();

    await expect(page.getByText("La carte ne peut pas s'afficher.")).toBeVisible();
    await expect(page.getByRole('heading', { name: 'À proximité' })).toBeVisible();
  });
});

test.describe('place page map, on a phone', { tag: '@mobile' }, () => {
  test('AC-SITE-40: one finger over the map scrolls the page, leaves the map where it was and shows the two-finger message', async ({
    page,
  }) => {
    await mockGeoplateforme(page);
    const map = await openPlaceMap(page);
    await map.scrollIntoViewIfNeeded();
    const center = () => map.evaluate((element: WithMap) => element.maplibre.getCenter());
    const before = await center();
    const scrolled = await page.evaluate(() => window.scrollY);
    const box = await map.boundingBox();
    if (!box) throw new Error('The map has no box');

    // Playwright has no touch drag: the DevTools protocol sends its touches one by one.
    const session = await page.context().newCDPSession(page);
    const x = box.x + box.width / 2;
    const y = box.y + box.height / 2;
    await session.send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [{ x, y }] });
    for (let step = 1; step <= 10; step++) {
      await session.send('Input.dispatchTouchEvent', {
        type: 'touchMove',
        touchPoints: [{ x, y: y - step * 20 }],
      });
    }
    await session.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] });

    await expect.poll(() => page.evaluate(() => window.scrollY)).toBeGreaterThan(scrolled);
    expect(await center()).toEqual(before);
    await expect(map.locator('.maplibregl-mobile-message')).toHaveText(
      'Utilisez deux doigts pour déplacer la carte',
    );
  });
});

test('a #place fragment starts the home page map on the place', async ({ page }) => {
  await mockGeoplateforme(page);
  await page.goto('/en/#place=48.84621,2.34412');
  const map = page.locator('[data-map][data-ready]');
  await expect(map).toBeAttached();
  const { lat, lon, zoom } = await map.evaluate((element: WithMap) => {
    const center = element.maplibre.getCenter();
    return { lat: center.lat, lon: center.lng, zoom: element.maplibre.getZoom() };
  });
  expect(lat).toBeCloseTo(48.84621, 5);
  expect(lon).toBeCloseTo(2.34412, 5);
  expect(zoom).toBe(16);
});

test.describe('without JavaScript', () => {
  test.use({ javaScriptEnabled: false });

  test('the place page says the map needs JavaScript and links to the place on the home page map', async ({
    page,
  }) => {
    await page.goto(`/en${PLACE}`);
    const section = page.getByRole('region', { name: 'Then and now' });
    await expect(section.getByText('The map needs JavaScript.')).toBeVisible();
    await expect(
      section.getByRole('link', { name: 'See the place on the map of Paris' }),
    ).toHaveAttribute('href', '/en/#place=48.84621,2.34412');
    await expect(section.getByRole('group')).toBeHidden();
  });
});
