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

export function sitemapXml(site: string, paths: readonly string[]): string {
  const entries = paths.map((path) => `<url><loc>${escapeXml(new URL(path, site).href)}</loc></url>`);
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
