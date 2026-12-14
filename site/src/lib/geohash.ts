const BASE32 = '0123456789bcdefghjkmnpqrstuvwxyz';

export interface Bounds {
  south: number;
  north: number;
  west: number;
  east: number;
}

export function encodeGeohash(lat: number, lon: number, precision: number): string {
  const latitude = { low: -90, high: 90 };
  const longitude = { low: -180, high: 180 };
  let hash = '';
  let bits = 0;
  let value = 0;
  let evenBit = true;
  while (hash.length < precision) {
    const range = evenBit ? longitude : latitude;
    const coordinate = evenBit ? lon : lat;
    const middle = (range.low + range.high) / 2;
    value <<= 1;
    if (coordinate >= middle) {
      value |= 1;
      range.low = middle;
    } else {
      range.high = middle;
    }
    evenBit = !evenBit;
    bits += 1;
    if (bits === 5) {
      hash += BASE32[value];
      bits = 0;
      value = 0;
    }
  }
  return hash;
}

export function geohashBounds(hash: string): Bounds {
  const latitude = { low: -90, high: 90 };
  const longitude = { low: -180, high: 180 };
  let evenBit = true;
  for (const character of hash) {
    const value = BASE32.indexOf(character);
    if (value === -1) throw new Error(`Invalid geohash: ${hash}`);
    for (let bit = 4; bit >= 0; bit -= 1) {
      const range = evenBit ? longitude : latitude;
      const middle = (range.low + range.high) / 2;
      if ((value >> bit) & 1) range.low = middle;
      else range.high = middle;
      evenBit = !evenBit;
    }
  }
  return { south: latitude.low, north: latitude.high, west: longitude.low, east: longitude.high };
}

/** The cells of `precision` that cover `area`, row by row from the south-west. */
export function geohashesCovering(area: Bounds, precision: number): string[] {
  const corner = geohashBounds(encodeGeohash(area.south, area.west, precision));
  const height = corner.north - corner.south;
  const width = corner.east - corner.west;
  const hashes: string[] = [];
  // Cells are walked by their centers, so that rounding never lands on a shared edge.
  for (let lat = corner.south + height / 2; lat - height / 2 < area.north; lat += height) {
    for (let lon = corner.west + width / 2; lon - width / 2 < area.east; lon += width) {
      hashes.push(encodeGeohash(lat, lon, precision));
    }
  }
  return hashes;
}

/** The eight cells around `hash`, of the same precision, clockwise from the north. */
export function geohashNeighbors(hash: string): string[] {
  const { south, north, west, east } = geohashBounds(hash);
  const height = north - south;
  const width = east - west;
  const centerLat = (south + north) / 2;
  const centerLon = (west + east) / 2;
  const offsets: [number, number][] = [
    [1, 0],
    [1, 1],
    [0, 1],
    [-1, 1],
    [-1, 0],
    [-1, -1],
    [0, -1],
    [1, -1],
  ];
  return offsets.map(([latitudeStep, longitudeStep]) => {
    const lat = Math.max(-90, Math.min(90, centerLat + latitudeStep * height));
    const lon = ((((centerLon + longitudeStep * width + 180) % 360) + 360) % 360) - 180;
    return encodeGeohash(lat, lon, hash.length);
  });
}
