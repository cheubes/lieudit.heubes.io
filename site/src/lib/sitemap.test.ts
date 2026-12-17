import { describe, expect, test } from 'vitest';
import {
  SITEMAP_MAXIMUM_URLS,
  sitemapFileCount,
  sitemapFilePaths,
  sitemapIndexXml,
  sitemapLastModified,
  sitemapPaths,
  sitemapXml,
} from './sitemap';

const SITE = 'https://lieudit.heubes.io';

describe('AC-SITE-04: sitemap', () => {
  test('lists the home, About, legal, place and covered district pages in both languages', () => {
    const paths = sitemapPaths([
      { slug: 'hotel-de-la-girafe-pa99000001', district: 'paris-05' },
      { slug: 'fontaine-du-heron-pa99000002', district: 'paris-04' },
      { slug: 'zelie-martin-9001', district: 'paris-05' },
    ]);

    expect(paths).toEqual([
      '/',
      '/about/',
      '/legal/',
      '/districts/paris-04/',
      '/districts/paris-05/',
      '/places/hotel-de-la-girafe-pa99000001/',
      '/places/fontaine-du-heron-pa99000002/',
      '/places/zelie-martin-9001/',
      '/en/',
      '/en/about/',
      '/en/legal/',
      '/en/districts/paris-04/',
      '/en/districts/paris-05/',
      '/en/places/hotel-de-la-girafe-pa99000001/',
      '/en/places/fontaine-du-heron-pa99000002/',
      '/en/places/zelie-martin-9001/',
    ]);
  });

  test('leaves out the districts without any place, the offline pages and the 404 page', () => {
    const paths = sitemapPaths([{ slug: 'zelie-martin-9001', district: 'paris-05' }]);

    expect(paths.filter((path) => path.includes('/districts/'))).toEqual([
      '/districts/paris-05/',
      '/en/districts/paris-05/',
    ]);
    expect(paths.filter((path) => /offline|404/.test(path))).toEqual([]);
  });

  test('splits the URLs into files of 10,000 at most, listed by the index', () => {
    const paths = Array.from({ length: 2 * SITEMAP_MAXIMUM_URLS + 1 }, (_, index) => `/p${index}/`);

    expect(sitemapFileCount(paths.length)).toBe(3);
    expect(sitemapFileCount(0)).toBe(1);
    expect(sitemapFilePaths(paths, 1)).toHaveLength(SITEMAP_MAXIMUM_URLS);
    expect(sitemapFilePaths(paths, 3)).toEqual([`/p${2 * SITEMAP_MAXIMUM_URLS}/`]);
    expect(sitemapIndexXml(SITE, 2)).toContain(
      '<sitemap><loc>https://lieudit.heubes.io/sitemap-2.xml</loc></sitemap>',
    );
  });

  test('writes absolute URLs, escaped', () => {
    const xml = sitemapXml(SITE, ['/', '/places/a&b/']);

    expect(xml).toContain('<url><loc>https://lieudit.heubes.io/</loc></url>');
    expect(xml).toContain('<loc>https://lieudit.heubes.io/places/a&amp;b/</loc>');
    expect(xml.startsWith('<?xml version="1.0" encoding="UTF-8"?>\n<urlset')).toBe(true);
  });
});

describe('AC-SITE-37: dates of the sitemap', () => {
  const dated = (slug: string, district: string, fr: string, en: string) => ({
    slug,
    district,
    stories: { fr: { generated_at: fr }, en: { generated_at: en } },
  });

  test('dates a place page by its story in its language, a district page by its latest place', () => {
    const dates = sitemapLastModified([
      dated('hotel-de-la-girafe-pa99000001', 'paris-05', '2026-01-16T09:00:00+00:00', '2026-02-03T10:00:00+00:00'),
      dated('zelie-martin-9001', 'paris-05', '2026-03-01T08:00:00+00:00', '2026-01-20T08:00:00+00:00'),
    ]);

    expect(Object.fromEntries(dates)).toEqual({
      '/places/hotel-de-la-girafe-pa99000001/': '2026-01-16',
      '/en/places/hotel-de-la-girafe-pa99000001/': '2026-02-03',
      '/places/zelie-martin-9001/': '2026-03-01',
      '/en/places/zelie-martin-9001/': '2026-01-20',
      '/districts/paris-05/': '2026-03-01',
      '/en/districts/paris-05/': '2026-02-03',
    });
  });

  test('writes the date of the pages that have one, and none for the others', () => {
    const xml = sitemapXml(SITE, ['/', '/places/zelie-martin-9001/'], new Map([['/places/zelie-martin-9001/', '2026-03-01']]));

    expect(xml).toContain(`<url><loc>${SITE}/</loc></url>`);
    expect(xml).toContain(`<url><loc>${SITE}/places/zelie-martin-9001/</loc><lastmod>2026-03-01</lastmod></url>`);
  });
});
