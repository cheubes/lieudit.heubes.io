import type { Coordinates } from './geo';
import { PLACE_KINDS, type PlaceKind } from './map-data';

const MAP_VIEW_KEY = 'lieudit:map-view';

/** The fragment of the links that bring back the view kept (ADR-0078). */
export const MAP_VIEW_HASH = '#map';

/** What the home page map comes back to (data-model.md, section 6). */
export interface MapView extends Coordinates {
  zoom: number;
  kinds: PlaceKind[];
  expanded: boolean;
}

const isNumberWithin = (value: unknown, minimum: number, maximum: number): value is number =>
  typeof value === 'number' && value >= minimum && value <= maximum;

function parseMapView(value: unknown): MapView | null {
  if (typeof value !== 'object' || value === null) return null;
  const { lat, lon, zoom, kinds, expanded }: Record<string, unknown> = { ...value };
  if (
    !isNumberWithin(lat, -90, 90) ||
    !isNumberWithin(lon, -180, 180) ||
    !isNumberWithin(zoom, 0, 24) ||
    !Array.isArray(kinds)
  ) {
    return null;
  }
  const known = PLACE_KINDS.filter((kind) => kinds.includes(kind));
  if (known.length === 0) return null;
  return { lat, lon, zoom, kinds: known, expanded: expanded === true };
}

export function readMapView(): MapView | null {
  try {
    return parseMapView(JSON.parse(sessionStorage.getItem(MAP_VIEW_KEY) ?? 'null'));
  } catch {
    return null;
  }
}

/** Keeps the view until the tab is closed; `null` forgets it. */
export function keepMapView(view: MapView | null): void {
  try {
    if (view) sessionStorage.setItem(MAP_VIEW_KEY, JSON.stringify(view));
    else sessionStorage.removeItem(MAP_VIEW_KEY);
  } catch {
    // Without storage, the map starts on Paris again.
  }
}
