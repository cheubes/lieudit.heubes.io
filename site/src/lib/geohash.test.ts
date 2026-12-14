import { describe, expect, test } from 'vitest';
import { encodeGeohash, geohashBounds, geohashesCovering, geohashNeighbors } from './geohash';
import { tilesAround } from './map-data';

describe('AC-SITE-12: geohash cells', () => {
  test('encodes a coordinate at the precision asked', () => {
    expect(encodeGeohash(52.205, 0.119, 7)).toBe('u120fxw');
    expect(encodeGeohash(52.205, 0.119, 3)).toBe('u12');
  });

  test('gives the bounds that contain the coordinate', () => {
    const { south, north, west, east } = geohashBounds(encodeGeohash(48.8462, 2.3441, 6));

    expect(south).toBeLessThanOrEqual(48.8462);
    expect(north).toBeGreaterThan(48.8462);
    expect(west).toBeLessThanOrEqual(2.3441);
    expect(east).toBeGreaterThan(2.3441);
  });

  test('gives the eight neighbors, clockwise from the north', () => {
    expect(geohashNeighbors('gbsuv')).toEqual([
      'gbsvj',
      'gbsvn',
      'gbsuy',
      'gbsuw',
      'gbsut',
      'gbsus',
      'gbsuu',
      'gbsvh',
    ]);
  });

  test('gives adjacent neighbors for every cell of a parent, its corners included', () => {
    const children = [...'0123456789bcdefghjkmnpqrstuvwxyz'].map((character) => `u09tv${character}`);
    for (const cell of children) {
      const bounds = geohashBounds(cell);
      const [north, , east, , south, , west] = geohashNeighbors(cell).map(geohashBounds);

      expect(north?.south).toBeCloseTo(bounds.north, 9);
      expect(north?.west).toBeCloseTo(bounds.west, 9);
      expect(south?.north).toBeCloseTo(bounds.south, 9);
      expect(east?.west).toBeCloseTo(bounds.east, 9);
      expect(east?.south).toBeCloseTo(bounds.south, 9);
      expect(west?.east).toBeCloseTo(bounds.west, 9);
    }
  });
});

describe('AC-SITE-12: cells of an area and of a position', () => {
  test('covers an area with the cells it touches, and no other', () => {
    const area = { south: 48.845, north: 48.852, west: 2.34, east: 2.352 };
    const cells = geohashesCovering(area, 6);

    expect(new Set(cells).size).toBe(cells.length);
    for (const cell of cells) {
      const bounds = geohashBounds(cell);
      expect(bounds.south).toBeLessThan(area.north);
      expect(bounds.north).toBeGreaterThan(area.south);
      expect(bounds.west).toBeLessThan(area.east);
      expect(bounds.east).toBeGreaterThan(area.west);
    }
    for (const [lat, lon] of [
      [area.south, area.west],
      [area.north, area.east],
      [area.south, area.east],
      [area.north, area.west],
      [48.8485, 2.346],
    ] as const) {
      expect(cells).toContain(encodeGeohash(lat, lon, 6));
    }
  });

  test('covers an area inside one cell with that cell', () => {
    const { south, north, west, east } = geohashBounds('u09tvw');
    const inside = { south: south + 0.0001, north: north - 0.0001, west: west + 0.0001, east: east - 0.0001 };

    expect(geohashesCovering(inside, 6)).toEqual(['u09tvw']);
  });

  test('gives the cell of a position and its eight neighbors, at a corner of the cell too', () => {
    const { south, west } = geohashBounds('u09tvw');

    expect(tilesAround({ lat: south, lon: west })).toEqual(['u09tvw', ...geohashNeighbors('u09tvw')]);
    expect(tilesAround({ lat: south - 1e-9, lon: west - 1e-9 })[0]).toBe(geohashNeighbors('u09tvw')[5]);
  });
});
