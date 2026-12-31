import { encodeGeohash, geohashNeighbors } from './geohash';
import type { Coordinates } from './geo';

/** Precision of the cells of `/data/tiles/` (ADR-0015). */
export const TILE_PRECISION = 6;

/** Largest tile file, uncompressed (ADR-0065). */
export const TILE_MAXIMUM_BYTES = 60_000;

export const PLACE_KINDS = ['monument', 'plaque', 'street'] as const;

export type PlaceKind = (typeof PLACE_KINDS)[number];

const isPlaceKind = (value: unknown): value is PlaceKind => PLACE_KINDS.some((kind) => kind === value);

/** A place in a tile file (data-model.md, section 5). */
export interface PlaceSummary {
  id: string;
  slug: string;
  kind: PlaceKind;
  name: string;
  lat: number;
  lon: number;
  teaser_fr: string;
  teaser_en: string;
  themes: string[];
}

/** A district in `/data/districts.json`. */
export interface DistrictSummary {
  id: string;
  number: number;
  name_fr: string;
  name_en: string;
  centroid: [number, number];
  count: number;
  /** Missing from a copy that the service worker of an earlier build serves (ADR-0075). */
  counts?: Record<PlaceKind, number>;
}

interface SummarizedPlace extends Coordinates {
  id: string;
  slug: string;
  kind: PlaceKind;
  name: string;
  themes: string[];
  stories: { fr: { teaser: string }; en: { teaser: string } };
}

const roundCoordinate = (value: number) => Math.round(value * 100_000) / 100_000;

export function summarizePlace(place: SummarizedPlace): PlaceSummary {
  return {
    id: place.id,
    slug: place.slug,
    kind: place.kind,
    name: place.name,
    lat: roundCoordinate(place.lat),
    lon: roundCoordinate(place.lon),
    teaser_fr: place.stories.fr.teaser,
    teaser_en: place.stories.en.teaser,
    themes: place.themes,
  };
}

/** The places of each non-empty cell, sorted by ID; a tile over its size limit fails the build. */
export function groupByTile(places: readonly SummarizedPlace[]): Map<string, PlaceSummary[]> {
  const tiles = new Map<string, PlaceSummary[]>();
  const sorted = [...places].sort((a, b) => a.id.localeCompare(b.id));
  for (const place of sorted) {
    const cell = encodeGeohash(place.lat, place.lon, TILE_PRECISION);
    const tile = tiles.get(cell);
    if (tile) tile.push(summarizePlace(place));
    else tiles.set(cell, [summarizePlace(place)]);
  }
  const encoder = new TextEncoder();
  for (const [cell, tile] of tiles) {
    const size = encoder.encode(JSON.stringify(tile)).length;
    if (size > TILE_MAXIMUM_BYTES) {
      throw new Error(`Tile ${cell}: ${size} bytes, over the limit of ${TILE_MAXIMUM_BYTES} (ADR-0065)`);
    }
  }
  return tiles;
}

/** The cell of a position and its eight neighbors: every place within 500 m lies in them. */
export function tilesAround({ lat, lon }: Coordinates): string[] {
  const cell = encodeGeohash(lat, lon, TILE_PRECISION);
  return [cell, ...geohashNeighbors(cell)];
}

const isRecord = (value: unknown): value is Record<string, unknown> =>
  typeof value === 'object' && value !== null;
const isString = (value: unknown): value is string => typeof value === 'string';
const isNumber = (value: unknown): value is number =>
  typeof value === 'number' && Number.isFinite(value);

/** The places of a tile file; anything malformed is left out. */
export function parsePlaceSummaries(value: unknown): PlaceSummary[] {
  if (!Array.isArray(value)) return [];
  return value.flatMap((item: unknown) => {
    if (!isRecord(item)) return [];
    const { id, slug, kind, name, lat, lon, teaser_fr, teaser_en, themes } = item;
    if (
      !isString(id) ||
      !isString(slug) ||
      !isPlaceKind(kind) ||
      !isString(name) ||
      !isNumber(lat) ||
      !isNumber(lon) ||
      !isString(teaser_fr) ||
      !isString(teaser_en) ||
      !Array.isArray(themes) ||
      !themes.every(isString)
    ) {
      return [];
    }
    return [{ id, slug, kind, name, lat, lon, teaser_fr, teaser_en, themes }];
  });
}

export function countByKind(places: readonly { kind: PlaceKind }[]): Record<PlaceKind, number> {
  const counts = { monument: 0, plaque: 0, street: 0 };
  for (const place of places) counts[place.kind] += 1;
  return counts;
}

/** The count of places of the kinds shown, or of all of them without the counts by kind. */
export function countShown(
  { count, counts }: Pick<DistrictSummary, 'count' | 'counts'>,
  kinds: ReadonlySet<PlaceKind>,
): number {
  if (!counts) return count;
  return PLACE_KINDS.reduce((sum, kind) => sum + (kinds.has(kind) ? counts[kind] : 0), 0);
}

function parseCounts(value: unknown): Record<PlaceKind, number> | undefined {
  if (!isRecord(value)) return undefined;
  const { monument, plaque, street } = value;
  if (!isNumber(monument) || !isNumber(plaque) || !isNumber(street)) return undefined;
  return { monument, plaque, street };
}

/** The districts of `/data/districts.json`; anything malformed is left out. */
export function parseDistrictSummaries(value: unknown): DistrictSummary[] {
  if (!Array.isArray(value)) return [];
  return value.flatMap((item: unknown) => {
    if (!isRecord(item)) return [];
    const { id, number, name_fr, name_en, centroid, count } = item;
    if (
      !isString(id) ||
      !isNumber(number) ||
      !isString(name_fr) ||
      !isString(name_en) ||
      !Array.isArray(centroid) ||
      !isNumber(count)
    ) {
      return [];
    }
    const [lon, lat]: unknown[] = centroid;
    if (centroid.length !== 2 || !isNumber(lon) || !isNumber(lat)) return [];
    const counts = parseCounts(item.counts);
    return [
      { id, number, name_fr, name_en, centroid: [lon, lat], count, ...(counts && { counts }) },
    ];
  });
}
