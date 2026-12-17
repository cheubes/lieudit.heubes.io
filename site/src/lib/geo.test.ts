import { describe, expect, test } from 'vitest';
import {
  bearingInDegrees,
  cardinalDirection,
  circleRing,
  distanceInMeters,
  isInParis,
  nearestTurn,
  nearestWithin,
} from './geo';
import { encodeGeohash, geohashBounds } from './geohash';
import { tilesAround, TILE_PRECISION } from './map-data';

const PANTHEON = { lat: 48.8462, lon: 2.3464 };
const NOTRE_DAME = { lat: 48.853, lon: 2.3499 };

describe('AC-SITE-11: distance, direction and nearest places', () => {
  test('measures distances on reference cases', () => {
    expect(distanceInMeters(PANTHEON, NOTRE_DAME)).toBeCloseTo(802, -1);
    expect(distanceInMeters({ lat: 48.8584, lon: 2.2945 }, { lat: 48.8606, lon: 2.3376 })).toBeCloseTo(
      3166,
      -1,
    );
  });

  test('turns the arrow the short way, through north when it is shorter', () => {
    expect(nearestTurn(Number.NaN, 120)).toBe(120);
    expect(nearestTurn(355, 5)).toBe(365);
    expect(nearestTurn(5, 355)).toBe(-5);
    expect(nearestTurn(365, 350)).toBe(350);
    expect(nearestTurn(-5, 10)).toBe(10);
    expect(nearestTurn(0, 170)).toBe(170);
  });

  test('gives the initial bearing, clockwise from north', () => {
    expect(bearingInDegrees(PANTHEON, { lat: 48.86, lon: 2.3464 })).toBeCloseTo(0, 5);
    expect(bearingInDegrees(PANTHEON, { lat: 48.8462, lon: 2.36 })).toBeCloseTo(90, 0);
    expect(bearingInDegrees(PANTHEON, { lat: 48.83, lon: 2.3464 })).toBeCloseTo(180, 5);
    expect(bearingInDegrees(PANTHEON, { lat: 48.8462, lon: 2.33 })).toBeCloseTo(270, 0);
    expect(bearingInDegrees(PANTHEON, NOTRE_DAME)).toBeCloseTo(18.7, 1);
  });

  test('names the cardinal direction of a bearing', () => {
    expect(cardinalDirection(0)).toBe('n');
    expect(cardinalDirection(22.4)).toBe('n');
    expect(cardinalDirection(22.6)).toBe('ne');
    expect(cardinalDirection(135)).toBe('se');
    expect(cardinalDirection(250)).toBe('w');
    expect(cardinalDirection(337.6)).toBe('n');
    expect(cardinalDirection(359.9)).toBe('n');
    expect(cardinalDirection(-90)).toBe('w');
  });

  test('keeps the places within the radius, nearest first, at most the limit', () => {
    const places = Array.from({ length: 30 }, (_, index) => ({
      id: `place-${String(index).padStart(2, '0')}`,
      lat: PANTHEON.lat + index * 0.0002,
      lon: PANTHEON.lon,
    }));

    const nearest = nearestWithin(PANTHEON, [...places].reverse(), 500, 20);

    expect(nearest.map(({ place }) => place.id)).toEqual(places.slice(0, 20).map(({ id }) => id));
    expect(nearest.every(({ distance }) => distance <= 500)).toBe(true);
    expect(nearestWithin(PANTHEON, places, 100, 20)).toHaveLength(5);
  });

  test('finds places on both sides of the Seine, with their direction', () => {
    const position = { lat: 48.8512, lon: 2.3475 };
    const rightBank = { id: 'hotel-de-ville', lat: 48.8565, lon: 2.3524 };
    const leftBank = { id: 'saint-severin', lat: 48.8521, lon: 2.3451 };
    const island = { id: 'notre-dame', ...NOTRE_DAME };

    const nearest = nearestWithin(position, [rightBank, island, leftBank], 1000, 20);

    expect(nearest.map(({ place }) => place.id)).toEqual(['saint-severin', 'notre-dame', 'hotel-de-ville']);
    expect(nearest.map(({ bearing }) => cardinalDirection(bearing))).toEqual(['nw', 'ne', 'ne']);
    expect(nearestWithin(position, [rightBank], 500, 20)).toEqual([]);
  });

  test('finds a place across the edge of a tile, in the tiles loaded around the position', () => {
    const cell = encodeGeohash(PANTHEON.lat, PANTHEON.lon, TILE_PRECISION);
    const { north, east } = geohashBounds(cell);
    const position = { lat: north - 0.00001, lon: east - 0.00001 };
    const across = { id: 'across', lat: north + 0.003, lon: east + 0.003 };
    const loaded = tilesAround(position);

    expect(encodeGeohash(across.lat, across.lon, TILE_PRECISION)).not.toBe(cell);
    expect(loaded).toContain(encodeGeohash(across.lat, across.lon, TILE_PRECISION));
    expect(nearestWithin(position, [across], 500, 20).map(({ place }) => place.id)).toEqual(['across']);
  });

  test('tells whether a position is in the bounding box of Paris', () => {
    expect(isInParis(PANTHEON)).toBe(true);
    expect(isInParis({ lat: 48.8049, lon: 2.1204 })).toBe(false);
    expect(isInParis({ lat: 45.764, lon: 4.8357 })).toBe(false);
  });

  test('draws a closed ring at the radius around a point', () => {
    const ring = circleRing(PANTHEON, 50, 12);

    expect(ring).toHaveLength(13);
    expect(ring[0]).toEqual(ring[12]);
    for (const [lon, lat] of ring) {
      expect(distanceInMeters(PANTHEON, { lat, lon })).toBeCloseTo(50, 0);
    }
  });
});
