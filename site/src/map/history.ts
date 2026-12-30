import type { Map as MapLibreMap, StyleSpecification } from 'maplibre-gl';
import { LANGUAGES, translate, type Language } from '../i18n';
import { countLayerChange } from '../lib/analytics';
import { PLACE_KINDS } from '../lib/map-data';
import { newMap, watchBaseMap } from './map';
import { MARKER_SIZE, markerImage } from './markers';

const WMTS_URL = 'https://data.geopf.fr/wmts';

/** The layers of technical-specifications.md, "Historical maps". */
export const HISTORICAL_LAYERS = [
  { id: 'today', layer: 'GEOGRAPHICALGRIDSYSTEMS.PLANIGNV2', format: 'image/png', lastZoom: 19 },
  {
    id: 'aerial-1950',
    layer: 'ORTHOIMAGERY.ORTHOPHOTOS.1950-1965',
    format: 'image/png',
    lastZoom: 18,
  },
  { id: 'etat-major', layer: 'GEOGRAPHICALGRIDSYSTEMS.ETATMAJOR40', format: 'image/jpeg', lastZoom: 15 },
] as const;

export type HistoricalLayerId = (typeof HISTORICAL_LAYERS)[number]['id'];

const DEFAULT_LAYER: HistoricalLayerId = 'today';
/** The last zoom of the État-major map, so that every layer is compared in the same frame (ADR-0044). */
const PLACE_ZOOM = 15;
const PLACE_SOURCE = 'place';
const SETTINGS_KEY = 'lieudit:settings';
const SETTINGS_VERSION = 1;

const isLayerId = (value: unknown): value is HistoricalLayerId =>
  HISTORICAL_LAYERS.some((each) => each.id === value);

/** Beyond its last zoom, a layer is only enlarged, and unreadable (ADR-0044). */
const lastZoomOf = (layer: HistoricalLayerId): number =>
  HISTORICAL_LAYERS.find((each) => each.id === layer)?.lastZoom ?? PLACE_ZOOM;

function tileUrl(layer: string, format: string): string {
  const parameters = new URLSearchParams({
    SERVICE: 'WMTS',
    REQUEST: 'GetTile',
    VERSION: '1.0.0',
    LAYER: layer,
    STYLE: 'normal',
    TILEMATRIXSET: 'PM',
    FORMAT: format,
  });
  // MapLibre fills the braces, which URLSearchParams would escape.
  return `${WMTS_URL}?${parameters.toString()}&TILEMATRIX={z}&TILEROW={y}&TILECOL={x}`;
}

/** The layer remembered in `lieudit:settings` (data-model.md, section 6), if any. */
function rememberedLayer(): HistoricalLayerId | null {
  try {
    const settings: unknown = JSON.parse(localStorage.getItem(SETTINGS_KEY) ?? 'null');
    if (typeof settings !== 'object' || settings === null) return null;
    if (Reflect.get(settings, 'version') !== SETTINGS_VERSION) return null;
    const data: unknown = Reflect.get(settings, 'data');
    const layer: unknown = typeof data === 'object' && data !== null && Reflect.get(data, 'historicalLayer');
    return isLayerId(layer) ? layer : null;
  } catch {
    return null;
  }
}

function rememberLayer(layer: HistoricalLayerId): void {
  try {
    localStorage.setItem(
      SETTINGS_KEY,
      JSON.stringify({ version: SETTINGS_VERSION, data: { historicalLayer: layer } }),
    );
  } catch {
    // Without storage, the site works without remembering the layer.
  }
}

function layersStyle(visible: HistoricalLayerId): StyleSpecification {
  return {
    version: 8,
    sources: Object.fromEntries(
      HISTORICAL_LAYERS.map(({ id, layer, format, lastZoom }) => [
        id,
        { type: 'raster', tiles: [tileUrl(layer, format)], tileSize: 256, maxzoom: lastZoom },
      ]),
    ),
    layers: HISTORICAL_LAYERS.map(({ id }) => ({
      id,
      type: 'raster',
      source: id,
      layout: { visibility: id === visible ? 'visible' : 'none' },
    })),
  };
}

function element<T extends Element>(parent: Element, selector: string, type: new () => T): T {
  const found = parent.querySelector(selector);
  if (!(found instanceof type)) throw new Error(`No ${selector} in the historical map`);
  return found;
}

/**
 * Shows the map of the place page in `section`, centered on the place, with the control that
 * switches its layers; or its failure message, when the browser cannot draw the map.
 */
export async function showPlaceMap(section: HTMLElement): Promise<void> {
  const language: Language = LANGUAGES.find((each) => each === document.documentElement.lang) ?? 'fr';
  const container = element(section, '[data-map]', HTMLElement);
  const failure = element(section, '[data-map-failure]', HTMLElement);
  const control = element(section, '[data-layers]', HTMLElement);
  const place = { lat: Number(section.dataset.lat), lon: Number(section.dataset.lon) };
  const kind = PLACE_KINDS.find((each) => each === section.dataset.kind) ?? 'monument';

  let visible = rememberedLayer() ?? DEFAULT_LAYER;
  for (const radio of control.querySelectorAll('input')) radio.checked = radio.value === visible;

  let map: MapLibreMap;
  try {
    map = await newMap(
      container,
      language,
      {
        style: layersStyle(visible),
        center: [place.lon, place.lat],
        zoom: PLACE_ZOOM,
        maxZoom: lastZoomOf(visible),
        // The wheel and one finger scroll the page, which the map lies in (ADR-0056).
        cooperativeGestures: true,
      },
      translate(language, 'history.label'),
    );
  } catch {
    failure.hidden = false;
    return;
  }
  map.addImage(PLACE_SOURCE, markerImage(kind, MARKER_SIZE), {
    pixelRatio: window.devicePixelRatio || 1,
  });
  map.addSource(PLACE_SOURCE, {
    type: 'geojson',
    data: { type: 'Point', coordinates: [place.lon, place.lat] },
  });
  map.addLayer({
    id: PLACE_SOURCE,
    type: 'symbol',
    source: PLACE_SOURCE,
    layout: { 'icon-image': PLACE_SOURCE, 'icon-allow-overlap': true },
  });
  watchBaseMap(map, [PLACE_SOURCE], (reachable) => (failure.hidden = reachable));

  control.addEventListener('change', (event) => {
    const layer = event.target instanceof HTMLInputElement ? event.target.value : null;
    if (!isLayerId(layer) || layer === visible) return;
    map.setLayoutProperty(layer, 'visibility', 'visible');
    map.setLayoutProperty(visible, 'visibility', 'none');
    map.setMaxZoom(lastZoomOf(layer));
    visible = layer;
    rememberLayer(layer);
    countLayerChange(layer);
  });
  control.hidden = false;
  // The end-to-end tests read the visible layer through it.
  Object.defineProperty(container, 'maplibre', { value: map });
  container.dataset.ready = '';
}
