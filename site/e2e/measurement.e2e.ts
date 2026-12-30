import { expect, test, type Page } from '@playwright/test';
import { MEASURED } from '../playwright.config';
import { mockGeoplateforme } from './geoplateforme';

const HOST = new URL(MEASURED.endpoint).origin;
const PLACE = '/places/hotel-de-la-girafe-pa99000001/';
const POSITION = { latitude: 48.8462, longitude: 2.344 };
const SEARCH_TEXT = '3 rue Imag';
const PARAMETERS = ['p', 'e', 'r', 's', 'b', 'rnd'];

/** Answers the measurement host, and returns the parameters of each request it received. */
async function mockMeasurement(page: Page): Promise<URLSearchParams[]> {
  const counts: URLSearchParams[] = [];
  await page.context().route(`${HOST}/**`, (route) => {
    counts.push(new URL(route.request().url()).searchParams);
    return route.fulfill({ status: 204 });
  });
  return counts;
}

const countedPaths = (counts: URLSearchParams[]) =>
  counts.map((parameters) => `${parameters.get('e') === 'true' ? 'event ' : ''}${parameters.get('p')}`);

test.describe('audience measurement', () => {
  test.use({ baseURL: MEASURED.url, geolocation: POSITION, permissions: ['geolocation'] });

  test.beforeEach(async ({ page }) => {
    await mockGeoplateforme(page);
  });

  test('AC-SITE-23: the site sends only the page views and events of FS-SITE-9, without coordinate, search text, query string or fragment', async ({
    page,
  }) => {
    const counts = await mockMeasurement(page);

    await page.goto('/?from=newsletter#district=paris-05', {
      referer: 'https://www.example.org/search?q=lieu-dit',
    });
    await page.getByRole('button', { name: 'Autour de moi' }).click();
    await page.getByRole('combobox', { name: 'Chercher une adresse' }).fill(SEARCH_TEXT);
    await page.getByRole('option').first().click();

    await page.goto(PLACE);
    await page.getByRole('heading', { name: "Hier et aujourd'hui" }).scrollIntoViewIfNeeded();
    await page.getByRole('group', { name: 'Fond de carte' }).getByText("Carte d'état-major").click();
    const popup = page.waitForEvent('popup');
    await page.getByRole('link', { name: 'Signaler une erreur' }).click();
    await (await popup).close();

    await page.goto('/offline/');

    await expect
      .poll(() => countedPaths(counts))
      .toEqual([
        '/',
        'event around-me',
        'event address-search',
        PLACE,
        'event layer-change-etat-major',
        'event report-error',
        'event offline-page',
      ]);
    for (const parameters of counts) {
      expect([...parameters.keys()].every((name) => PARAMETERS.includes(name))).toBe(true);
      const values = [...parameters.values()].join(' ');
      expect(values).not.toMatch(/48\.8|2\.34|Imag|from=|newsletter|district|lieu-dit/);
    }
    expect(counts[0]?.get('r')).toBe('https://www.example.org');
    expect(counts.slice(1).every((parameters) => !parameters.has('r'))).toBe(true);
  });

  test('AC-SITE-24: once the reader stops the counting on the "About" page, no request reaches the measurement host, after reload too', async ({
    page,
  }) => {
    const counts = await mockMeasurement(page);
    await page.goto('/about/');
    const control = page.getByRole('switch', { name: 'Ne pas compter mes visites sur ce navigateur' });
    await expect(control).toHaveAttribute('aria-checked', 'false');
    await expect(page.getByText('Vos visites sont comptées sur ce navigateur.')).toBeVisible();
    await expect.poll(() => counts.length).toBe(1);

    await control.click();
    await expect(control).toHaveAttribute('aria-checked', 'true');
    await expect(page.getByText('Vos visites ne sont pas comptées sur ce navigateur.')).toBeVisible();
    counts.length = 0;

    await page.reload();
    await expect(control).toHaveAttribute('aria-checked', 'true');
    await page.goto('/en/');
    await page.getByRole('button', { name: 'Around me' }).click();
    await page.goto(PLACE);
    await page.goto('/offline/');
    await page.goto('/en/about/');
    await expect(
      page.getByRole('switch', { name: "Don't count my visits on this browser" }),
    ).toHaveAttribute('aria-checked', 'true');
    expect(counts).toEqual([]);

    await page.getByRole('switch', { name: "Don't count my visits on this browser" }).click();
    await expect(page.getByText('Your visits are counted on this browser.')).toBeVisible();
    await page.reload();
    await expect.poll(() => counts.length).toBe(1);
  });

  test('the "About" page and the legal notice name the service of a build that measures', async ({
    page,
  }) => {
    await mockMeasurement(page);
    await page.goto('/about/');
    await expect(page.getByRole('heading', { name: "Mesure d'audience" })).toBeVisible();
    await page.goto('/en/legal/');
    await expect(page.getByText('Audience measurement: GoatCounter')).toBeVisible();
  });
});

test('a build without measurement says nothing of it and has no control', async ({ page }) => {
  await page.goto('/about/');
  await expect(page.getByText('GoatCounter')).toHaveCount(0);
  await expect(page.getByRole('switch')).toHaveCount(0);
  await page.goto('/legal/');
  await expect(page.getByText('GoatCounter')).toHaveCount(0);
});
