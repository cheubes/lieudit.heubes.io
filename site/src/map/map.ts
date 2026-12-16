import 'maplibre-gl/dist/maplibre-gl.css';
import workerUrl from 'maplibre-gl/dist/maplibre-gl-worker.mjs?url';
import {
  AttributionControl,
  type ErrorEvent,
  Map as MapLibreMap,
  NavigationControl,
  setWorkerUrl,
  type LayerSpecification,
  type MapOptions,
  type StyleSpecification,
} from 'maplibre-gl';
import { translate, type Language } from '../i18n';
import type { Coordinates } from '../lib/geo';

export const STYLE_URL =
  'https://data.geopf.fr/annexes/ressources/vectorTiles/styles/PLAN.IGN/gris.json';

/** The font of the district counts, served with the glyphs of the style. */
export const LABEL_FONT = 'Source Sans Pro Bold';

/** District markers up to zoom 14, place markers from zoom 15 (pages/home-page.md). */
export const PLACES_MIN_ZOOM = 15;

/** Zoom of the map around a position, an address or a district. */
export const CLOSE_ZOOM = 16;

const PARIS_VIEW: [[number, number], [number, number]] = [
  [2.224, 48.815],
  [2.47, 48.902],
];

/** The only colors outside the tokens (style-guide.md, "Map"). */
const BASE_MAP_COLORS = {
  water: '#D6DEE3',
  parks: '#E3E6D3',
  buildings: '#E8E2D4',
  labels: '#5A6070',
};

const FILL_COLORS: Record<string, string> = {
  hydro_surf: BASE_MAP_COLORS.water,
  ocs_vegetation_surf: BASE_MAP_COLORS.parks,
  bati_surf: BASE_MAP_COLORS.buildings,
};

setWorkerUrl(workerUrl);

/** The `gris` style of Plan IGN, with the paint overrides of the style guide. */
function overrideColors(style: StyleSpecification): StyleSpecification {
  const layers = style.layers.map((layer): LayerSpecification => {
    const sourceLayer = 'source-layer' in layer ? layer['source-layer'] : undefined;
    if (sourceLayer === undefined) return layer;
    const fill = FILL_COLORS[sourceLayer];
    if (layer.type === 'fill' && fill && layer.paint?.['fill-color'] !== undefined) {
      return { ...layer, paint: { ...layer.paint, 'fill-color': fill } };
    }
    if (layer.type === 'symbol' && sourceLayer.startsWith('toponyme_')) {
      return { ...layer, paint: { ...layer.paint, 'text-color': BASE_MAP_COLORS.labels } };
    }
    return layer;
  });
  return { ...style, layers };
}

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

/**
 * A map with the controls of the site, resolved once its style is loaded, without waiting for its
 * tiles: a tile that never answers must not hold back the markers. Rejected when the browser
 * cannot draw the map.
 */
export function newMap(
  container: HTMLElement,
  language: Language,
  options: Pick<MapOptions, 'style' | 'bounds' | 'center' | 'zoom' | 'maxZoom'>,
  title = translate(language, 'map.label'),
): Promise<MapLibreMap> {
  const map = new MapLibreMap({
    container,
    ...options,
    attributionControl: false,
    dragRotate: false,
    pitchWithRotate: false,
    touchPitch: false,
    locale: {
      'Map.Title': title,
      'NavigationControl.ZoomIn': translate(language, 'map.zoom-in'),
      'NavigationControl.ZoomOut': translate(language, 'map.zoom-out'),
      'Popup.Close': translate(language, 'map.close'),
    },
  });
  map.touchZoomRotate.disableRotation();
  map.keyboard.disableRotation();
  map.addControl(
    new AttributionControl({ compact: false, customAttribution: translate(language, 'map.attribution') }),
  );
  map.addControl(new NavigationControl({ showCompass: false }), 'top-right');

  if (map.isStyleLoaded()) return Promise.resolve(map);
  return new Promise((resolve, reject) => {
    const failBeforeLoad = (event: ErrorEvent) => {
      map.remove();
      reject(new Error(event.error.message));
    };
    map.once('error', failBeforeLoad);
    map.once('style.load', () => {
      map.off('error', failBeforeLoad);
      resolve(map);
    });
  });
}

/**
 * The map of the home page, started on `start` at `zoom`, or on all of Paris. Rejected when the
 * style cannot be reached or when the browser cannot draw the map.
 */
export async function createMap(
  container: HTMLElement,
  language: Language,
  start?: Coordinates,
  zoom = PLACES_MIN_ZOOM,
): Promise<MapLibreMap> {
  const response = await fetch(STYLE_URL);
  if (!response.ok) throw new Error(`Map style: HTTP ${response.status}`);
  const style = overrideColors((await response.json()) as StyleSpecification);
  return newMap(
    container,
    language,
    start ? { style, center: [start.lon, start.lat], zoom } : { style, bounds: PARIS_VIEW },
  );
}

/**
 * Tells whether the tiles of the base map can be reached: `false` when a tile fails before any
 * has loaded, `true` as soon as one loads. Other errors, such as a tile that fails offline, leave
 * the rest of the map usable and are not shown.
 */
export function watchBaseMap(
  map: MapLibreMap,
  ownSources: readonly string[],
  onReachable: (reachable: boolean) => void,
): void {
  let reachable = false;
  const isBaseTile = (event: object) => {
    const sourceId: unknown = Reflect.get(event, 'sourceId');
    return typeof sourceId === 'string' && !ownSources.includes(sourceId) && 'tile' in event;
  };
  map.on('error', (event) => {
    if (!reachable && isBaseTile(event)) onReachable(false);
  });
  map.on('sourcedata', (event) => {
    if (reachable || !isBaseTile(event) || Reflect.get(event, 'tile') === undefined) return;
    reachable = true;
    onReachable(true);
  });
}
