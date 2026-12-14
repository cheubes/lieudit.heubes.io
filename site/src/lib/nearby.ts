import { distanceInMeters, type Coordinates } from './geo';
import { encodeGeohash, geohashBounds, geohashNeighbors } from './geohash';

export interface Neighbor {
  id: string;
  distance: number;
}

const FINEST_PRECISION = 6;

/**
 * The `count` nearest places of each place, nearest first. Places are bucketed by geohash cell:
 * a place is compared with those of its cell and of the eight around it, then of coarser cells
 * until the nearest ones are certain.
 */
export function nearestPlaces<T extends Coordinates & { id: string }>(
  places: readonly T[],
  count: number,
): Map<string, Neighbor[]> {
  const hashes = new Map(
    places.map((place) => [place.id, encodeGeohash(place.lat, place.lon, FINEST_PRECISION)]),
  );
  const buckets = new Map<string, T[]>();
  for (const place of places) {
    const hash = hashes.get(place.id) ?? '';
    for (let precision = 1; precision <= FINEST_PRECISION; precision += 1) {
      const cell = hash.slice(0, precision);
      const bucket = buckets.get(cell);
      if (bucket) bucket.push(place);
      else buckets.set(cell, [place]);
    }
  }

  const byDistance = (a: Neighbor, b: Neighbor) => a.distance - b.distance || a.id.localeCompare(b.id);
  const measure = (place: T, others: Iterable<T>) =>
    [...others]
      .filter((other) => other.id !== place.id)
      .map((other) => ({ id: other.id, distance: distanceInMeters(place, other) }))
      .sort(byDistance);

  const result = new Map<string, Neighbor[]>();
  for (const place of places) {
    const hash = hashes.get(place.id) ?? '';
    let neighbors: Neighbor[] | undefined;
    for (let precision = FINEST_PRECISION; precision >= 1 && !neighbors; precision -= 1) {
      const cell = hash.slice(0, precision);
      const cells = [cell, ...geohashNeighbors(cell)];
      const candidates = measure(place, new Set(cells.flatMap((each) => buckets.get(each) ?? [])));
      const last = candidates[count - 1];
      if (last && last.distance <= certainRadius(cell)) neighbors = candidates.slice(0, count);
    }
    result.set(place.id, neighbors ?? measure(place, places).slice(0, count));
  }
  return result;
}

/** No place outside a cell and its eight neighbors is closer than one cell side to a point of it. */
function certainRadius(cell: string): number {
  const { south, north, west, east } = geohashBounds(cell);
  return Math.min(
    distanceInMeters({ lat: south, lon: west }, { lat: north, lon: west }),
    distanceInMeters({ lat: south, lon: west }, { lat: south, lon: east }),
    distanceInMeters({ lat: north, lon: west }, { lat: north, lon: east }),
  );
}
