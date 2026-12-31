import { getCollection, getEntry } from 'astro:content';
import { analyticsEndpoint } from '../lib/analytics';
import { countByKind, groupByTile, type DistrictSummary, type PlaceSummary } from '../lib/map-data';
import { nearestPlaces, type Neighbor } from '../lib/nearby';
import { sitemapLastModified, sitemapPaths } from '../lib/sitemap';
import type { Language } from '../i18n';
import type { District, Meta, PublishedPlace, SourceCredit } from './published';

const NEARBY_COUNT = 5;
const MEASUREMENT_BLOCK = /<!-- measurement -->([\s\S]*?)<!-- \/measurement -->/g;

export async function getPlaces(): Promise<PublishedPlace[]> {
  return (await getCollection('places')).map((entry) => entry.data);
}

export async function getDistricts(): Promise<District[]> {
  const districts = (await getCollection('districts')).map((entry) => entry.data);
  return districts.sort((a, b) => a.number - b.number);
}

export async function getMeta(): Promise<Meta> {
  const entry = await getEntry('meta', 'meta');
  if (!entry) throw new Error('No meta.json in the published data');
  return entry.data;
}

export async function getSources(): Promise<SourceCredit[]> {
  const entries = await getCollection('sources');
  return entries.sort((a, b) => a.id.localeCompare(b.id)).map((entry) => entry.data);
}

/** Districts with at least one published place, by number. */
export async function getCoveredDistricts(): Promise<District[]> {
  const covered = new Set((await getPlaces()).map((place) => place.district));
  return (await getDistricts()).filter((district) => covered.has(district.id));
}

/** Every district, with its counts of published places, by number. */
export async function getDistrictSummaries(): Promise<DistrictSummary[]> {
  const places = await getPlaces();
  return (await getDistricts()).map((district) => {
    const own = places.filter((place) => place.district === district.id);
    return { ...district, count: own.length, counts: countByKind(own) };
  });
}

/** The places of each non-empty geohash cell (ADR-0015). */
export async function getTiles(): Promise<Map<string, PlaceSummary[]>> {
  return groupByTile(await getPlaces());
}

let nearby: Promise<Map<string, Neighbor[]>> | undefined;

export function getNearby(): Promise<Map<string, Neighbor[]>> {
  nearby ??= getPlaces().then((places) => nearestPlaces(places, NEARBY_COUNT));
  return nearby;
}

/**
 * HTML of a page of `src/content/pages/`, such as `about.fr.md`. What it says between
 * `<!-- measurement -->` and `<!-- /measurement -->` is kept only in a build with audience
 * measurement (FS-SITE-9).
 */
export async function getPageHtml(name: string, language: Language): Promise<string> {
  const html = (await getEntry('pages', `${name}.${language}`))?.rendered?.html;
  if (html === undefined) throw new Error(`No page ${name}.${language}.md`);
  const measured = analyticsEndpoint() !== null;
  return html.replace(MEASUREMENT_BLOCK, (_, inside: string) => (measured ? inside : ''));
}

export async function getIndexablePaths(): Promise<string[]> {
  return sitemapPaths(await getPlaces());
}

/** The date each place and district page last changed, by path (`lib/sitemap.ts`). */
export async function getLastModified(): Promise<Map<string, string>> {
  return sitemapLastModified(await getPlaces());
}
