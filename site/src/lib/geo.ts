export interface Coordinates {
  lat: number;
  lon: number;
}

/** Bounding box of Paris (data-model.md, section 7). */
export const PARIS_BOUNDS = { south: 48.8, north: 48.91, west: 2.22, east: 2.47 };

export const CARDINAL_DIRECTIONS = ['n', 'ne', 'e', 'se', 's', 'sw', 'w', 'nw'] as const;

export type CardinalDirection = (typeof CARDINAL_DIRECTIONS)[number];

const EARTH_RADIUS_IN_METERS = 6_371_008.8;

const toRadians = (degrees: number) => (degrees * Math.PI) / 180;
const toDegrees = (radians: number) => (radians * 180) / Math.PI;

/** Great-circle distance (haversine). */
export function distanceInMeters(from: Coordinates, to: Coordinates): number {
  const latitudeDelta = toRadians(to.lat - from.lat);
  const longitudeDelta = toRadians(to.lon - from.lon);
  const a =
    Math.sin(latitudeDelta / 2) ** 2 +
    Math.cos(toRadians(from.lat)) * Math.cos(toRadians(to.lat)) * Math.sin(longitudeDelta / 2) ** 2;
  return 2 * EARTH_RADIUS_IN_METERS * Math.asin(Math.min(1, Math.sqrt(a)));
}

/** Initial bearing of the great circle from `from` to `to`, in degrees clockwise from north, 0 to 360. */
export function bearingInDegrees(from: Coordinates, to: Coordinates): number {
  const fromLatitude = toRadians(from.lat);
  const toLatitude = toRadians(to.lat);
  const longitudeDelta = toRadians(to.lon - from.lon);
  const y = Math.sin(longitudeDelta) * Math.cos(toLatitude);
  const x =
    Math.cos(fromLatitude) * Math.sin(toLatitude) -
    Math.sin(fromLatitude) * Math.cos(toLatitude) * Math.cos(longitudeDelta);
  return (toDegrees(Math.atan2(y, x)) + 360) % 360;
}

export function cardinalDirection(bearing: number): CardinalDirection {
  const index = Math.round((((bearing % 360) + 360) % 360) / 45) % CARDINAL_DIRECTIONS.length;
  return CARDINAL_DIRECTIONS[index] ?? 'n';
}

/**
 * The angle equal to `target` modulo 360 that is nearest to `previous`, so that the arrow turns the
 * short way: from 355° to 5°, through north, not back around.
 */
export function nearestTurn(previous: number, target: number): number {
  if (!Number.isFinite(previous)) return target;
  return previous + ((((target - previous) % 360) + 540) % 360) - 180;
}

export function isInParis({ lat, lon }: Coordinates): boolean {
  return (
    lat >= PARIS_BOUNDS.south &&
    lat <= PARIS_BOUNDS.north &&
    lon >= PARIS_BOUNDS.west &&
    lon <= PARIS_BOUNDS.east
  );
}

export interface Nearby<T> {
  place: T;
  distance: number;
  bearing: number;
}

/** The places within `radius` meters of `origin`, nearest first, at most `limit`. */
export function nearestWithin<T extends Coordinates & { id: string }>(
  origin: Coordinates,
  places: Iterable<T>,
  radius: number,
  limit: number,
): Nearby<T>[] {
  const found: Nearby<T>[] = [];
  for (const place of places) {
    const distance = distanceInMeters(origin, place);
    if (distance <= radius) found.push({ place, distance, bearing: bearingInDegrees(origin, place) });
  }
  found.sort((a, b) => a.distance - b.distance || a.place.id.localeCompare(b.place.id));
  return found.slice(0, limit);
}

/** The vertical position of a latitude on a web Mercator map, from 0 to 1. */
const mercatorY = (lat: number) =>
  0.5 - Math.log(Math.tan(Math.PI / 4 + toRadians(lat) / 2)) / (2 * Math.PI);

/** The side of the whole world at zoom 0, in pixels, as MapLibre counts zooms. */
const WORLD_SIZE_IN_PIXELS = 512;

/**
 * The closest zoom at which a map centered on `center` shows every point, in a frame that extends
 * `halfWidth` and `halfHeight` pixels on each side of the center. Infinite without any other point.
 */
export function zoomToShow(
  center: Coordinates,
  points: readonly Coordinates[],
  halfWidth: number,
  halfHeight: number,
): number {
  const pixelsAtZoom0 = points.map((point) => ({
    x: (Math.abs(point.lon - center.lon) / 360) * WORLD_SIZE_IN_PIXELS,
    y: Math.abs(mercatorY(point.lat) - mercatorY(center.lat)) * WORLD_SIZE_IN_PIXELS,
  }));
  return Math.min(
    ...pixelsAtZoom0.map(({ x, y }) => Math.log2(Math.min(halfWidth / x, halfHeight / y))),
  );
}

/** A ring of `steps` points around `center`, as [lon, lat] pairs, closed. */
export function circleRing(center: Coordinates, radius: number, steps = 48): [number, number][] {
  const latitudeRadius = toDegrees(radius / EARTH_RADIUS_IN_METERS);
  const longitudeRadius = latitudeRadius / Math.cos(toRadians(center.lat));
  const ring: [number, number][] = [];
  for (let step = 0; step <= steps; step += 1) {
    const angle = (2 * Math.PI * (step % steps)) / steps;
    ring.push([
      center.lon + longitudeRadius * Math.sin(angle),
      center.lat + latitudeRadius * Math.cos(angle),
    ]);
  }
  return ring;
}
