import type { Map as MapLibreMap } from 'maplibre-gl';
import type { Coordinates } from '../lib/geo';

/** District markers up to zoom 14, place markers from zoom 15 (pages/home-page.md). */
export const PLACES_MIN_ZOOM = 15;

/** Zoom of the map around a position, an address or a district. */
export const CLOSE_ZOOM = 16;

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

export function showParis(map: MapLibreMap): void {
  map.fitBounds(PARIS_VIEW, { animate: !prefersReducedMotion() });
}
