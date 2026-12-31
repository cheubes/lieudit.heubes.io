import { describe, expect, test } from 'vitest';
import { encodeGeohash } from './geohash';
import {
  countShown,
  groupByTile,
  parseDistrictSummaries,
  TILE_MAXIMUM_BYTES,
  TILE_PRECISION,
} from './map-data';

const LATIN_QUARTER = { lat: 48.8462, lon: 2.3441 };
const MARAIS = { lat: 48.8592, lon: 2.3622 };
const TEASER = "Une plaque rappelle qu'un écrivain a vécu ici, au troisième étage, de 1890 à 1912.";

const places = (count: number, { lat, lon }: { lat: number; lon: number }, prefix = 'plaque') =>
  Array.from({ length: count }, (_, index) => ({
    id: `${prefix}-${String(index).padStart(5, '0')}`,
    slug: `${prefix}-${index}`,
    kind: 'plaque' as const,
    name: `Plaque ${index}`,
    lat,
    lon,
    themes: ['literature'],
    stories: { fr: { teaser: TEASER }, en: { teaser: TEASER } },
  }));

const bytesOf = (value: unknown) => new TextEncoder().encode(JSON.stringify(value)).length;

/** The fewest places at one position whose tile file exceeds the limit. */
const tooManyPlaces = () => {
  const [tile = []] = groupByTile(places(10, LATIN_QUARTER)).values();
  return Math.floor(TILE_MAXIMUM_BYTES / (bytesOf(tile) / tile.length)) + 1;
};

describe('AC-SITE-39: size limit of the tiles', () => {
  test('a tile under 60 kB is built', () => {
    const [tile = []] = groupByTile(places(100, LATIN_QUARTER)).values();

    expect(tile).toHaveLength(100);
    expect(bytesOf(tile)).toBeLessThan(TILE_MAXIMUM_BYTES);
  });

  test('a tile over 60 kB fails the build and names its cell', () => {
    const cell = encodeGeohash(LATIN_QUARTER.lat, LATIN_QUARTER.lon, TILE_PRECISION);

    expect(() => groupByTile(places(tooManyPlaces(), LATIN_QUARTER))).toThrow(`Tile ${cell}:`);
  });

  test('the same places split between two cells are built', () => {
    const count = tooManyPlaces();
    const half = Math.ceil(count / 2);
    const split = [...places(half, LATIN_QUARTER), ...places(count - half, MARAIS, 'street')];

    expect(groupByTile(split).size).toBe(2);
  });
});

describe('counts of a district by kind (ADR-0075)', () => {
  const district = {
    id: 'paris-05',
    number: 5,
    name_fr: '5e arrondissement',
    name_en: '5th arrondissement',
    centroid: [2.351, 48.844],
    count: 6,
  };

  test('only the kinds shown are counted', () => {
    const [parsed] = parseDistrictSummaries([
      { ...district, counts: { monument: 1, plaque: 2, street: 3 } },
    ]);

    expect(parsed && countShown(parsed, new Set(['monument', 'plaque']))).toBe(3);
  });

  test('a copy of an earlier build, without these counts, keeps its total', () => {
    const [parsed] = parseDistrictSummaries([district]);

    expect(parsed && countShown(parsed, new Set(['monument']))).toBe(6);
  });
});
