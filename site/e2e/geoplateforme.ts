import { readFileSync } from 'node:fs';
import type { Page, Request } from '@playwright/test';

export const GEOPLATEFORME = 'https://data.geopf.fr';

const fixture = (name: string) =>
  readFileSync(new URL(`./fixtures/geoplateforme/${name}`, import.meta.url));

const STYLE = fixture('style.json');
const SEARCH = fixture('search.json');
const BLANK_PNG = Buffer.from(
  'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8/5+hHgAHggJ/PchI7wAAAABJRU5ErkJggg==',
  'base64',
);
const CORS = { 'access-control-allow-origin': '*' };

/**
 * Answers every request to the Géoplateforme (technical-specifications.md, "Tests"): the map
 * style with a synthetic one, vector tiles and glyphs with empty files, images with a blank one,
 * and the geocoding with `search.json`, whatever the text. `failStyle` makes the style unreachable.
 * The routes are those of the context, so that they also answer the service worker.
 */
export async function mockGeoplateforme(page: Page, { failStyle = false } = {}): Promise<Request[]> {
  const searches: Request[] = [];
  await page.context().route(`${GEOPLATEFORME}/**`, (route) => {
    const url = new URL(route.request().url());
    if (url.pathname.endsWith('/gris.json')) {
      if (failStyle) return route.fulfill({ status: 503, headers: CORS });
      return route.fulfill({ body: STYLE, contentType: 'application/json', headers: CORS });
    }
    if (url.pathname === '/geocodage/search') {
      searches.push(route.request());
      return route.fulfill({ body: SEARCH, contentType: 'application/json', headers: CORS });
    }
    if (url.pathname.endsWith('.pbf')) {
      return route.fulfill({ body: Buffer.alloc(0), contentType: 'application/x-protobuf', headers: CORS });
    }
    return route.fulfill({ body: BLANK_PNG, contentType: 'image/png', headers: CORS });
  });
  return searches;
}
