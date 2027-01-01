import type { Map as MapLibreMap } from 'maplibre-gl';
import { zoomToShow, type Coordinates } from '../lib/geo';

/** District markers up to zoom 14, place markers from zoom 15 (pages/home-page.md). */
export const PLACES_MIN_ZOOM = 15;

/** Zoom of the map around a position or an address, until its list is known, and around a place. */
export const CLOSE_ZOOM = 16;

/** Closest zoom chosen to show a list (ADR-0081). */
const LIST_MAX_ZOOM = 17;
/** Kept free around the places of a list, so that no marker is cut by the edge of the map. */
const LIST_MARGIN_IN_PIXELS = 24;

export const PARIS_VIEW: [[number, number], [number, number]] = [
  [2.224, 48.815],
  [2.47, 48.902],
];

export function prefersReducedMotion(): boolean {
  return window.matchMedia('(prefers-reduced-motion: reduce)').matches;
}

/**
 * Moves the map, without animation when the reader asks for reduced motion. `bottom`: the height
 * of the map covered from below, above which the point is centered.
 */
export function moveTo(
  map: MapLibreMap,
  { lat, lon }: Coordinates,
  zoom?: number,
  bottom = 0,
): void {
  const camera = {
    center: [lon, lat] as [number, number],
    zoom: zoom ?? map.getZoom(),
    padding: { top: 0, right: 0, left: 0, bottom },
  };
  if (prefersReducedMotion()) map.jumpTo(camera);
  else map.easeTo(camera);
}

/**
 * The zoom that shows all the places of a list around its origin, as far as the place markers stay
 * drawn (ADR-0081). `bottom`: as in `moveTo`.
 */
export function listZoom(
  map: MapLibreMap,
  origin: Coordinates,
  places: readonly Coordinates[],
  bottom = 0,
): number {
  const { clientWidth, clientHeight } = map.getContainer();
  const half = (size: number) => Math.max(1, size / 2 - LIST_MARGIN_IN_PIXELS);
  const zoom = zoomToShow(origin, places, half(clientWidth), half(clientHeight - bottom));
  return Math.min(LIST_MAX_ZOOM, Math.max(PLACES_MIN_ZOOM, zoom));
}

export function showParis(map: MapLibreMap): void {
  map.fitBounds(PARIS_VIEW, { animate: !prefersReducedMotion() });
}
