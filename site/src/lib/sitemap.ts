export const SITEMAP_MAXIMUM_URLS = 10_000;

const LANGUAGE_PREFIXES = ['', '/en'];
const STATIC_PATHS = ['/', '/about/', '/legal/'];

/**
 * Paths of every indexable page, in both languages: the districts without any published place
 * are not indexed, nor the offline and 404 pages.
 */
export function sitemapPaths(places: readonly { slug: string; district: string }[]): string[] {
  const districtIds = [...new Set(places.map((place) => place.district))].sort();
  const frenchPaths = [
    ...STATIC_PATHS,
    ...districtIds.map((id) => `/districts/${id}/`),
    ...places.map((place) => `/places/${place.slug}/`),
  ];
  return LANGUAGE_PREFIXES.flatMap((prefix) => frenchPaths.map((path) => `${prefix}${path}`));
}

/** A place, with the date of its story in each language. */
export interface DatedPlace {
  slug: string;
  district: string;
  stories: { fr: { generated_at: string }; en: { generated_at: string } };
}

/**
 * The date each place and district page last changed, by path: the day its story was written in
 * the language of the page, the latest of its places for a district. Other pages have none.
 */
export function sitemapLastModified(places: readonly DatedPlace[]): Map<string, string> {
  const dates = new Map<string, string>();
  for (const place of places) {
    for (const [prefix, language] of [['', 'fr'], ['/en', 'en']] as const) {
      const date = place.stories[language].generated_at.slice(0, 10);
      dates.set(`${prefix}/places/${place.slug}/`, date);
      const district = `${prefix}/districts/${place.district}/`;
      if (date > (dates.get(district) ?? '')) dates.set(district, date);
    }
  }
  return dates;
}

export function sitemapFileCount(pathCount: number): number {
  return Math.max(1, Math.ceil(pathCount / SITEMAP_MAXIMUM_URLS));
}

/** Paths of the sitemap file `number`, counted from 1. */
export function sitemapFilePaths(paths: readonly string[], number: number): string[] {
  return paths.slice((number - 1) * SITEMAP_MAXIMUM_URLS, number * SITEMAP_MAXIMUM_URLS);
}

export function sitemapIndexXml(site: string, fileCount: number): string {
  const entries = Array.from(
    { length: fileCount },
    (_, index) => `<sitemap><loc>${escapeXml(new URL(`/sitemap-${index + 1}.xml`, site).href)}</loc></sitemap>`,
  );
  return xmlDocument('sitemapindex', entries);
}

export function sitemapXml(
  site: string,
  paths: readonly string[],
  lastModified: ReadonlyMap<string, string> = new Map(),
): string {
  const entries = paths.map((path) => {
    const date = lastModified.get(path);
    const lastmod = date ? `<lastmod>${date}</lastmod>` : '';
    return `<url><loc>${escapeXml(new URL(path, site).href)}</loc>${lastmod}</url>`;
  });
  return xmlDocument('urlset', entries);
}

function xmlDocument(root: string, entries: string[]): string {
  return [
    '<?xml version="1.0" encoding="UTF-8"?>',
    `<${root} xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">`,
    ...entries,
    `</${root}>`,
    '',
  ].join('\n');
}

function escapeXml(text: string): string {
  return text
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;')
    .replaceAll("'", '&apos;');
}
