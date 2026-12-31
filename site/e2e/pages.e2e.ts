import { expect, test, type Page } from '@playwright/test';

const SITE = 'https://lieudit.heubes.io';
const PLACE = '/places/hotel-de-la-girafe-pa99000001/';
const DISTRICT = '/districts/paris-05/';

/** French path, English path, h1 of the French page. */
const LOCALIZED_PAGES: [string, string, string][] = [
  ['/', '/en/', 'Lieu-dit'],
  [PLACE, `/en${PLACE}`, 'Hôtel de la Girafe'],
  [DISTRICT, `/en${DISTRICT}`, '5e arrondissement'],
  ['/about/', '/en/about/', 'À propos'],
  ['/legal/', '/en/legal/', 'Mentions légales'],
  ['/offline/', '/en/offline/', 'Hors ligne'],
];

const meta = (page: Page, property: string) =>
  page.locator(`meta[property="${property}"], meta[name="${property}"]`);

test('AC-SITE-02: the home, place, district and About pages exist in both languages, linked by the language selector', async ({
  page,
}) => {
  for (const [french, english] of LOCALIZED_PAGES.slice(0, 4)) {
    const response = await page.goto(french);
    expect(response?.status()).toBe(200);
    await expect(page.locator('html')).toHaveAttribute('lang', 'fr');

    await page.getByRole('link', { name: 'English' }).click();
    await expect(page).toHaveURL(english);
    await expect(page.locator('html')).toHaveAttribute('lang', 'en');

    await page.getByRole('link', { name: 'Français' }).click();
    await expect(page).toHaveURL(french);
  }
});

test('AC-SITE-03: every page except the 404 has its canonical, hreflang and Open Graph tags', async ({
  page,
  request,
}) => {
  for (const [french, english] of LOCALIZED_PAGES) {
    for (const [path, language, locale, alternate] of [
      [french, 'fr', 'fr_FR', 'en_US'],
      [english, 'en', 'en_US', 'fr_FR'],
    ] as const) {
      await page.goto(path);
      const url = `${SITE}${path}`;
      await expect(page.locator('link[rel="canonical"]')).toHaveAttribute('href', url);
      await expect(page.locator('link[hreflang="fr"]')).toHaveAttribute('href', `${SITE}${french}`);
      await expect(page.locator('link[hreflang="en"]')).toHaveAttribute('href', `${SITE}${english}`);
      await expect(page.locator('link[hreflang="x-default"]')).toHaveAttribute(
        'href',
        `${SITE}${french}`,
      );
      await expect(meta(page, 'og:type')).toHaveAttribute('content', 'website');
      await expect(meta(page, 'og:site_name')).toHaveAttribute('content', 'Lieu-dit');
      await expect(meta(page, 'og:locale')).toHaveAttribute('content', locale);
      await expect(meta(page, 'og:locale:alternate')).toHaveAttribute('content', alternate);
      await expect(meta(page, 'og:title')).toHaveAttribute('content', await page.title());
      await expect(meta(page, 'og:description')).toHaveAttribute(
        'content',
        (await meta(page, 'description').getAttribute('content')) ?? '',
      );
      await expect(meta(page, 'og:url')).toHaveAttribute('content', url);
      await expect(meta(page, 'og:image')).toHaveAttribute('content', `${SITE}/og-image.png`);
      await expect(meta(page, 'og:image:type')).toHaveAttribute('content', 'image/png');
      await expect(meta(page, 'og:image:width')).toHaveAttribute('content', '1200');
      await expect(meta(page, 'og:image:height')).toHaveAttribute('content', '630');
      await expect(meta(page, 'og:image:alt')).toHaveAttribute('content', /Lieu-dit/);
      await expect(meta(page, 'twitter:card')).toHaveAttribute('content', 'summary_large_image');
      await expect(meta(page, 'twitter:image:alt')).toHaveAttribute('content', /Lieu-dit/);
      await expect(page.locator('html')).toHaveAttribute('lang', language);
    }
  }
  expect((await request.get('/og-image.png')).headers()['content-type']).toBe('image/png');
});

test('AC-SITE-03: the 404 page has no canonical, hreflang or Open Graph tag, and is not indexed', async ({
  page,
}) => {
  const response = await page.goto('/no-such-place/');

  expect(response?.status()).toBe(404);
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Ce lieu n\'existe pas (ou plus).');
  await expect(page.getByRole('link', { name: 'Back to the map' })).toHaveAttribute('href', '/en/');
  await expect(page.locator('link[rel="canonical"], link[hreflang], meta[property^="og:"]')).toHaveCount(0);
  await expect(meta(page, 'robots')).toHaveAttribute('content', 'noindex');
  await expect(page.getByRole('navigation', { name: 'Langue' })).toHaveCount(0);
});

test('AC-SITE-03: the offline pages and the districts without any place are not indexed, the others are', async ({
  page,
}) => {
  for (const path of ['/offline/', '/en/offline/', '/districts/paris-01/', '/en/districts/paris-01/']) {
    await page.goto(path);
    await expect(meta(page, 'robots')).toHaveAttribute('content', 'noindex');
  }
  for (const path of ['/', PLACE, DISTRICT, '/about/', '/legal/']) {
    await page.goto(path);
    await expect(meta(page, 'robots')).toHaveCount(0);
  }
});

test('AC-SITE-03: a place page describes its story about its place in structured data', async ({ page }) => {
  await page.goto(PLACE);
  const data: unknown = JSON.parse(
    (await page.locator('script[type="application/ld+json"]').textContent()) ?? '',
  );

  expect(data).toEqual({
    '@context': 'https://schema.org',
    '@type': 'Article',
    headline: 'Hôtel de la Girafe',
    description: 'Un marchand de plumes fit bâtir cet hôtel, dont la cour garde un puits sec.',
    url: `${SITE}${PLACE}`,
    inLanguage: 'fr',
    dateModified: '2026-01-16T09:00:00+00:00',
    about: {
      '@type': 'LandmarksOrHistoricalBuildings',
      name: 'Hôtel de la Girafe',
      address: {
        '@type': 'PostalAddress',
        streetAddress: '3 rue Imaginaire',
        addressLocality: 'Paris',
        addressCountry: 'FR',
      },
      geo: { '@type': 'GeoCoordinates', latitude: 48.84621, longitude: 2.34412 },
    },
    isBasedOn: [
      'https://pop.culture.gouv.fr/notice/merimee/PA99000001',
      'https://www.wikidata.org/wiki/Q999000001',
    ],
  });
});

test('AC-SITE-05: a place page shows its story, its facts with their sources, its nearest places and the error report', async ({
  page,
}) => {
  await page.goto(PLACE);
  const main = page.getByRole('main');

  await expect(page).toHaveTitle('Hôtel de la Girafe, 5e arrondissement | Lieu-dit');
  await expect(main.getByRole('heading', { level: 1 })).toHaveText('Hôtel de la Girafe');
  await expect(main.getByText('Monument historique').first()).toBeVisible();
  await expect(main.getByText('3 rue Imaginaire')).toBeVisible();
  await expect(
    page.getByRole('navigation', { name: "Fil d'Ariane" }).getByRole('link', { name: '5e arrondissement' }),
  ).toHaveAttribute('href', DISTRICT);
  await expect(main.getByText('dont la cour garde un puits sec.')).toBeVisible();
  await expect(main.getByText('à une époque où le panache faisait la mode.')).toBeVisible();
  await expect(main.getByText('La Compagnie des plumassiers en est aujourd')).toBeVisible();
  await expect(main.getByText('Texte rédigé automatiquement à partir des faits ci-dessous')).toBeVisible();
  await expect(main.getByRole('link', { name: 'Comment ?' })).toHaveAttribute('href', '/about/#method');

  const facts = main.locator('dl > div');
  await expect(facts.locator('dt')).toHaveText([
    'Appellation',
    'Construction',
    'Auteur',
    'Protection',
    'Historique',
    'Description',
    'Autre',
  ]);
  await expect(facts.nth(1)).toContainText('Datation : 1650');
  await expect(facts.nth(1).getByRole('link', { name: 'Base Mérimée' })).toHaveAttribute(
    'href',
    'https://pop.culture.gouv.fr/notice/merimee/PA99000001',
  );
  await expect(facts.nth(6).getByRole('link', { name: 'Wikidata' })).toHaveAttribute(
    'href',
    'https://www.wikidata.org/wiki/Q999000001',
  );

  const nearby = main.getByRole('region', { name: 'À proximité' }).getByRole('listitem');
  await expect(nearby.getByRole('heading')).toHaveText(['Zélie Martin', 'Rue Imaginaire', 'Fontaine du Héron']);
  await expect(nearby.first().getByRole('link')).toHaveAttribute('href', '/places/zelie-martin-9001/');
  await expect(nearby.first()).toContainText('70 m');
  await expect(nearby.last()).toContainText('1,2 km');

  const report = new URL(
    (await main.getByRole('link', { name: 'Signaler une erreur' }).getAttribute('href')) ?? '',
  );
  expect(report.origin + report.pathname).toBe('https://github.com/cheubes/lieudit.heubes.io/issues/new');
  expect(Object.fromEntries(report.searchParams)).toEqual({
    template: 'story-error.yml',
    place: 'mh-pa99000001',
    language: 'fr',
    page: `${SITE}${PLACE}`,
  });
  await expect(main.getByText('Données mises à jour le 15 janvier 2026')).toBeVisible();
});

test('an inscription shows as its fact gives it, without added quotation marks', async ({
  page,
}) => {
  await page.goto('/places/zelie-martin-9001/');
  await expect(page.locator('.inscription')).toHaveText('ICI VÉCUT / ZÉLIE MARTIN / HORLOGÈRE');
});

test('AC-SITE-05: the English place page labels the facts in English and keeps their French text', async ({
  page,
}) => {
  await page.goto(`/en${PLACE}`);
  const main = page.getByRole('main');

  await expect(main.getByText('The Hôtel de la Girafe is dated 1650')).toBeVisible();
  await expect(main.getByText('Sources are quoted in French, as published.')).toBeVisible();
  await expect(main.locator('dl > div dt').first()).toHaveText('Name');
  await expect(main.locator('dd[lang="fr"]').nth(1)).toHaveText('Datation : 1650');
  await expect(main.getByRole('link', { name: 'Mérimée database' }).first()).toBeVisible();
  await expect(main.getByRole('link', { name: 'How?' })).toHaveAttribute('href', '/en/about/#method');

  const report = new URL(
    (await main.getByRole('link', { name: 'Report an error' }).getAttribute('href')) ?? '',
  );
  expect(report.searchParams.get('language')).toBe('en');
  expect(report.searchParams.get('page')).toBe(`${SITE}/en${PLACE}`);
});

for (const javaScriptEnabled of [true, false]) {
  test.describe(`photo, ${javaScriptEnabled ? 'with' : 'without'} JavaScript`, () => {
    test.use({ javaScriptEnabled });

    test('AC-SITE-50: a monument shows its photo with its credit, and the others have no frame', async ({
      page,
      baseURL,
    }) => {
      await page.goto(PLACE);
      const figure = page.getByRole('main').getByRole('figure');
      const photo = figure.getByRole('img', { name: 'Vue de : Hôtel de la Girafe' });
      await expect(photo).toBeVisible();
      await expect(photo).toHaveJSProperty('naturalWidth', 960);
      expect(new URL((await photo.getAttribute('src')) ?? '', baseURL).origin).toBe(baseURL);
      await expect(figure).toContainText(
        'Photo : Ada Exemple, CC BY-SA 4.0, via Wikimedia Commons (réduite)',
      );
      await expect(figure.getByRole('link', { name: 'CC BY-SA 4.0' })).toHaveAttribute(
        'href',
        'https://creativecommons.org/licenses/by-sa/4.0',
      );
      await expect(figure.getByRole('link', { name: 'Wikimedia Commons' })).toHaveAttribute(
        'href',
        'https://commons.wikimedia.org/wiki/File:H%C3%B4tel_de_la_Girafe.jpg',
      );

      await page.goto(`/en${PLACE}`);
      await expect(figure.getByRole('img', { name: 'View of: Hôtel de la Girafe' })).toBeVisible();
      await expect(figure).toContainText(
        'Photo: Ada Exemple, CC BY-SA 4.0, via Wikimedia Commons (reduced)',
      );

      for (const path of ['/places/fontaine-du-heron-pa99000002/', '/places/zelie-martin-9001/']) {
        await page.goto(path);
        await expect(page.getByRole('heading', { level: 1 })).toBeVisible();
        await expect(figure).toHaveCount(0);
      }
    });
  });
}

test('AC-SITE-06: a district page lists every published place of the district, each linking to its page', async ({
  page,
}) => {
  await page.goto(DISTRICT);
  const main = page.getByRole('main');

  await expect(main.getByText('3 lieux : 1 monument, 1 plaque et 1 rue')).toBeVisible();
  await expect(main.getByRole('link', { name: 'Voir sur la carte' })).toHaveAttribute(
    'href',
    '/#district=paris-05',
  );
  await expect(main.getByRole('heading', { level: 2 })).toHaveText([
    'Monuments historiques',
    'Plaques commémoratives',
    'Rues',
  ]);
  const places = main.getByRole('region').getByRole('listitem').getByRole('link');
  await expect(places).toHaveText(['Hôtel de la Girafe', 'Zélie Martin', 'Rue Imaginaire']);
  await expect(places.nth(0)).toHaveAttribute('href', '/places/hotel-de-la-girafe-pa99000001/');
  await expect(places.nth(1)).toHaveAttribute('href', '/places/zelie-martin-9001/');
  await expect(places.nth(2)).toHaveAttribute('href', '/places/rue-imaginaire-90001/');

  await page.goto(`/en${DISTRICT}`);
  await expect(page.getByText('3 places: 1 monument, 1 plaque, and 1 street')).toBeVisible();
  await expect(page.getByRole('main').getByRole('link', { name: 'Zélie Martin' })).toHaveAttribute(
    'href',
    '/en/places/zelie-martin-9001/',
  );

  await page.goto('/districts/paris-01/');
  await expect(page.getByText("Aucun lieu publié pour l'instant.")).toBeVisible();
  await expect(page.getByRole('main').getByRole('region')).toHaveCount(0);
});

test.describe('without JavaScript', () => {
  test.use({ javaScriptEnabled: false });

  test('AC-SITE-34: the home page says what needs JavaScript and leads to the list of districts', async ({
    page,
  }) => {
    for (const [path, text, link] of [
      ['/', 'La carte, "Autour de moi" et la recherche d\'adresse ont besoin de JavaScript.', 'Aller à la liste des arrondissements'],
      ['/en/', 'The map, "Around me" and the address search need JavaScript.', 'Go to the list of districts'],
    ] as const) {
      await page.goto(path);
      await expect(page.getByText(text)).toBeVisible();
      await expect(page.locator('[data-around-me]')).toBeHidden();
      await expect(page.getByRole('combobox')).toBeHidden();
      await expect(page.locator('[data-map]')).toBeHidden();
      await page.getByRole('link', { name: link }).click();
      await expect(page).toHaveURL(/#districts$/);
    }
  });

  test('AC-SITE-21: place, district and About pages show their full content', async ({ page }) => {
    await page.goto(PLACE);
    const place = page.getByRole('main');
    await expect(place.getByText('La cour abrite un puits sec.')).toBeVisible();
    await expect(place.getByText('Sa cour abrite encore un puits')).toBeVisible();
    await expect(place.getByRole('link', { name: 'Base Mérimée' })).toHaveCount(6);
    await expect(place.getByRole('link', { name: 'Rue Imaginaire' })).toBeVisible();

    await page.goto(DISTRICT);
    await expect(page.getByRole('main').getByRole('link', { name: 'Zélie Martin' })).toBeVisible();

    await page.goto('/en/about/');
    const about = page.getByRole('main');
    await expect(about.getByRole('heading', { name: 'How the stories are written' })).toBeVisible();
    await expect(about.getByRole('row')).toHaveCount(7);
    await expect(about.getByRole('rowheader').first()).toHaveText('Mérimée database (Base Mérimée)');
    await expect(about.getByRole('cell', { name: 'January 15, 2026' }).first()).toBeVisible();
    await expect(about.getByText('Districts covered so far: 4th and 5th.')).toBeVisible();
  });
});

test('AC-SITE-38: the English About page gives its sources in English, with their French titles', async ({
  page,
}) => {
  await page.goto('/en/about/');
  const table = page.getByRole('region', { name: 'Table of the sources' });
  await expect(table.getByRole('rowheader')).toHaveText([
    'Mérimée database (Base Mérimée)',
    'Commemorative plaques (Plaques commémoratives)',
    'Current street names (Dénominations des voies actuelles)',
    'Former street names (Dénominations caduques des voies)',
    'Wikidata',
    'Map layers',
  ]);
  await expect(table.locator('[lang="fr"]').first()).toHaveText('Base Mérimée');
  await expect(table.getByRole('row').nth(1).getByRole('cell')).toHaveText([
    'Ministry of Culture, Monuments historiques',
    'Open Licence 2.0',
    'January 15, 2026',
  ]);
});

test.describe('on a phone', { tag: '@mobile' }, () => {
  test.use({ viewport: { width: 375, height: 700 } });

  test('AC-SITE-38: the sources table can be reached and scrolled with the keyboard', async ({
    page,
  }) => {
    await page.goto('/about/');
    const table = page.getByRole('region', { name: 'Tableau des sources' });
    expect(await table.evaluate((element) => element.scrollWidth > element.clientWidth)).toBe(true);
    await table.focus();
    await expect(table).toBeFocused();
    await page.keyboard.press('ArrowRight');
    await expect.poll(() => table.evaluate((element) => element.scrollLeft)).toBeGreaterThan(0);
  });
});

test('links to other sites open in a new tab and say so to screen readers', async ({ page }) => {
  for (const path of [PLACE, '/about/', '/en/legal/']) {
    await page.goto(path);
    const external = page.locator('main a[href^="http"]');
    expect(await external.count()).toBeGreaterThan(0);
    for (const link of await external.all()) {
      await expect(link).toHaveAttribute('target', '_blank');
      await expect(link).toHaveAccessibleDescription(/nouvel onglet|new tab/);
    }
  }
});

test('AC-SITE-28: the legal notice exists in both languages, and every page links to it', async ({
  page,
}) => {
  await page.goto('/legal/');
  await expect(page.getByRole('heading', { name: 'Directeur de la publication' })).toBeVisible();
  await expect(page.getByText('Christophe Heubès').first()).toBeVisible();
  await page.goto('/en/legal/');
  await expect(page.getByRole('heading', { name: 'Publication director' })).toBeVisible();

  for (const [french, english] of LOCALIZED_PAGES) {
    await page.goto(french);
    await expect(page.getByRole('contentinfo').getByRole('link', { name: 'Mentions légales' })).toHaveAttribute(
      'href',
      '/legal/',
    );
    await page.goto(english);
    await expect(page.getByRole('contentinfo').getByRole('link', { name: 'Legal notice' })).toHaveAttribute(
      'href',
      '/en/legal/',
    );
  }
  await page.goto('/no-such-place/');
  await expect(page.getByRole('contentinfo').getByRole('link', { name: 'Mentions légales' })).toBeVisible();
});
