import { describe, expect, test } from 'vitest';
import { encodeGeohash, geohashBounds, geohashNeighbors } from './geohash';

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
