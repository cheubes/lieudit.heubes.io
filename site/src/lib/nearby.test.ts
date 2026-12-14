import { describe, expect, test } from 'vitest';
import { distanceInMeters } from './geo';
import { nearestPlaces } from './nearby';

/** Places on a line going east from the Panthéon, each `step` degrees of longitude farther. */
function placesEast(count: number, step: number) {
  return Array.from({ length: count }, (_, index) => ({
    id: `place-${index}`,
    lat: 48.8462,
    lon: 2.3464 + (index * (index + 1) * step) / 2,
  }));
}

describe('nearest places', () => {
  test('measures distances with the haversine formula', () => {
    const notreDame = { lat: 48.853, lon: 2.3499 };
    const pantheon = { lat: 48.8462, lon: 2.3464 };

    expect(distanceInMeters(notreDame, pantheon)).toBeCloseTo(802, -1);
    expect(distanceInMeters(pantheon, pantheon)).toBe(0);
  });

  test('keeps the five nearest of each place, nearest first, without the place itself', () => {
    const places = placesEast(8, 0.001);
    const nearest = nearestPlaces(places, 5);

    expect(nearest.get('place-0')?.map((neighbor) => neighbor.id)).toEqual([
      'place-1',
      'place-2',
      'place-3',
      'place-4',
      'place-5',
    ]);
    expect(nearest.get('place-4')?.map((neighbor) => neighbor.id)).toEqual([
      'place-3',
      'place-5',
      'place-2',
      'place-1',
      'place-0',
    ]);
    expect(nearest.get('place-0')?.[0]?.distance).toBeCloseTo(73, 0);
  });

  test('finds places beyond the neighboring cells when the area is sparse', () => {
    const places = placesEast(3, 0.05);
    const nearest = nearestPlaces(places, 5);

    expect(nearest.get('place-0')?.map((neighbor) => neighbor.id)).toEqual(['place-1', 'place-2']);
  });

  test('gives the same result as comparing every pair', () => {
    const places = Array.from({ length: 300 }, (_, index) => ({
      id: `place-${index}`,
      lat: 48.82 + ((index * 7919) % 997) / 997 / 15,
      lon: 2.26 + ((index * 104729) % 991) / 991 / 6,
    }));
    const nearest = nearestPlaces(places, 5);

    for (const place of places) {
      const expected = places
        .filter((other) => other.id !== place.id)
        .map((other) => ({ id: other.id, distance: distanceInMeters(place, other) }))
        .sort((a, b) => a.distance - b.distance || a.id.localeCompare(b.id))
        .slice(0, 5);
      expect(nearest.get(place.id)).toEqual(expected);
    }
  });
});
