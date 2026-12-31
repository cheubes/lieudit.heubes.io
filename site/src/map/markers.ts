import {
  Popup,
  type ExpressionSpecification,
  type GeoJSONSource,
  type Map as MapLibreMap,
} from 'maplibre-gl';
import type { Language } from '../i18n';
import { circleRing, type Coordinates } from '../lib/geo';
import {
  countShown,
  PLACE_KINDS,
  type DistrictSummary,
  type PlaceKind,
  type PlaceSummary,
} from '../lib/map-data';
import { placeCard } from './cards';
import { moveTo, PLACES_MIN_ZOOM } from './camera';
import { LABEL_FONT } from './map';

export const MARKER_SIZE = 18;
const SELECTED_MARKER_SIZE = 22;
const MARKER_STROKE = 1.5;

/** The sources of the markers, beside those of the base map. */
export const MARKER_SOURCES = ['districts', 'places', 'position'];

const DISTRICT_LAYERS = ['district-circles', 'district-counts'];
const PLACE_LAYER = 'places';

const token = (name: string) =>
  getComputedStyle(document.documentElement).getPropertyValue(`--${name}`).trim();

/** The marker of a kind: a square, a circle or a diamond (style-guide.md, "Place kinds"). */
export function markerImage(kind: PlaceKind, size: number): ImageData {
  const ratio = window.devicePixelRatio || 1;
  const side = Math.ceil((size + MARKER_STROKE * 2) * ratio);
  const canvas = document.createElement('canvas');
  canvas.width = side;
  canvas.height = side;
  const context = canvas.getContext('2d');
  if (!context) throw new Error('No 2D canvas');
  context.scale(ratio, ratio);
  const center = side / ratio / 2;
  const half = size / 2;
  context.beginPath();
  if (kind === 'plaque') {
    context.arc(center, center, half, 0, 2 * Math.PI);
  } else if (kind === 'monument') {
    const inset = half * 0.85;
    context.rect(center - inset, center - inset, inset * 2, inset * 2);
  } else {
    context.moveTo(center, center - half);
    context.lineTo(center + half, center);
    context.lineTo(center, center + half);
    context.lineTo(center - half, center);
    context.closePath();
  }
  context.fillStyle = token(`color-kind-${kind}`);
  context.fill();
  context.lineWidth = MARKER_STROKE;
  context.strokeStyle = token('color-surface');
  context.stroke();
  return context.getImageData(0, 0, side, side);
}

const markerImageName = (kind: PlaceKind, selected: boolean) =>
  `place-${kind}${selected ? '-selected' : ''}`;

function placeIcon(selectedId: string | null): ExpressionSpecification {
  const name: ExpressionSpecification = ['concat', 'place-', ['get', 'kind']];
  if (selectedId === null) return name;
  return ['case', ['==', ['get', 'id'], selectedId], ['concat', name, '-selected'], name];
}

export interface Markers {
  setPlaces(places: readonly PlaceSummary[]): void;
  /** Hides the places of the other kinds, and leaves them out of the counts of the districts. */
  setKinds(kinds: ReadonlySet<PlaceKind>): void;
  /** The reader's position, with the radius of its accuracy; `null` hides it. */
  setPosition(position: Coordinates | null, accuracy?: number): void;
}

/** District markers, place markers with their cards, and the reader's position. */
export function addMarkers(
  map: MapLibreMap,
  language: Language,
  districts: readonly DistrictSummary[],
): Markers {
  const ratio = window.devicePixelRatio || 1;
  for (const kind of PLACE_KINDS) {
    map.addImage(markerImageName(kind, false), markerImage(kind, MARKER_SIZE), { pixelRatio: ratio });
    map.addImage(markerImageName(kind, true), markerImage(kind, SELECTED_MARKER_SIZE), {
      pixelRatio: ratio,
    });
  }

  const districtFeatures = (
    kinds: ReadonlySet<PlaceKind>,
  ): Parameters<GeoJSONSource['setData']>[0] => ({
    type: 'FeatureCollection',
    features: districts
      .map((district) => ({ district, count: countShown(district, kinds) }))
      .filter(({ count }) => count > 0)
      .map(({ district, count }) => ({
        type: 'Feature',
        geometry: { type: 'Point', coordinates: district.centroid },
        properties: { id: district.id, count },
      })),
  });
  map.addSource('districts', { type: 'geojson', data: districtFeatures(new Set(PLACE_KINDS)) });
  map.addLayer({
    id: 'district-circles',
    type: 'circle',
    source: 'districts',
    maxzoom: PLACES_MIN_ZOOM,
    paint: {
      'circle-radius': ['interpolate', ['linear'], ['get', 'count'], 1, 16, 1000, 30],
      'circle-color': token('color-surface'),
      'circle-stroke-color': token('color-text'),
      'circle-stroke-width': 2,
    },
  });
  map.addLayer({
    id: 'district-counts',
    type: 'symbol',
    source: 'districts',
    maxzoom: PLACES_MIN_ZOOM,
    layout: {
      'text-field': ['to-string', ['get', 'count']],
      'text-font': [LABEL_FONT],
      'text-size': 14,
      'text-allow-overlap': true,
      'text-ignore-placement': true,
    },
    paint: { 'text-color': token('color-text') },
  });

  map.addSource('position', { type: 'geojson', data: { type: 'FeatureCollection', features: [] } });
  map.addLayer({
    id: 'position-accuracy',
    type: 'fill',
    source: 'position',
    filter: ['==', ['geometry-type'], 'Polygon'],
    paint: { 'fill-color': token('color-focus'), 'fill-opacity': 0.12 },
  });

  map.addSource('places', { type: 'geojson', data: { type: 'FeatureCollection', features: [] } });
  map.addLayer({
    id: PLACE_LAYER,
    type: 'symbol',
    source: 'places',
    minzoom: PLACES_MIN_ZOOM,
    layout: {
      'icon-image': placeIcon(null),
      'icon-allow-overlap': true,
      'icon-ignore-placement': true,
    },
  });

  map.addLayer({
    id: 'position',
    type: 'circle',
    source: 'position',
    filter: ['==', ['geometry-type'], 'Point'],
    paint: {
      'circle-radius': 7,
      'circle-color': token('color-focus'),
      'circle-stroke-color': token('color-surface'),
      'circle-stroke-width': 2,
    },
  });

  const placesById = new Map<string, PlaceSummary>();
  const districtsById = new Map(districts.map((district) => [district.id, district]));
  const popup = new Popup({ closeOnClick: false, maxWidth: '20rem', className: 'place-popup', offset: 14 });

  const select = (id: string | null) =>
    map.setLayoutProperty(PLACE_LAYER, 'icon-image', placeIcon(id));
  let opened: PlaceSummary | null = null;
  popup.on('close', () => {
    opened = null;
    select(null);
  });
  document.addEventListener('keydown', (event) => {
    if (event.key === 'Escape' && popup.isOpen()) popup.remove();
  });

  map.on('click', (event) => {
    const [feature] = map.queryRenderedFeatures(event.point, {
      layers: [PLACE_LAYER, ...DISTRICT_LAYERS],
    });
    const id: unknown = feature?.properties.id;
    const place = typeof id === 'string' ? placesById.get(id) : undefined;
    const district = typeof id === 'string' ? districtsById.get(id) : undefined;
    if (place) {
      select(place.id);
      popup
        .setLngLat([place.lon, place.lat])
        .setDOMContent(placeCard(place, language))
        .addTo(map);
      // After `addTo`, which closes the card already open.
      opened = place;
    } else {
      popup.remove();
      if (district) {
        moveTo(map, { lon: district.centroid[0], lat: district.centroid[1] }, PLACES_MIN_ZOOM);
      }
    }
  });
  for (const layer of [PLACE_LAYER, 'district-circles']) {
    map.on('mouseenter', layer, () => (map.getCanvas().style.cursor = 'pointer'));
    map.on('mouseleave', layer, () => (map.getCanvas().style.cursor = ''));
  }

  return {
    setPlaces(places) {
      placesById.clear();
      for (const place of places) placesById.set(place.id, place);
      map.getSource<GeoJSONSource>('places')?.setData({
        type: 'FeatureCollection',
        features: places.map((place) => ({
          type: 'Feature',
          geometry: { type: 'Point', coordinates: [place.lon, place.lat] },
          properties: { id: place.id, kind: place.kind },
        })),
      });
    },
    setKinds(kinds) {
      map.setFilter(PLACE_LAYER, ['in', ['get', 'kind'], ['literal', [...kinds]]]);
      map.getSource<GeoJSONSource>('districts')?.setData(districtFeatures(kinds));
      if (opened && !kinds.has(opened.kind)) popup.remove();
    },
    setPosition(position, accuracy = 0) {
      map.getSource<GeoJSONSource>('position')?.setData({
        type: 'FeatureCollection',
        features: position
          ? [
              {
                type: 'Feature',
                geometry: { type: 'Polygon', coordinates: [circleRing(position, accuracy)] },
                properties: {},
              },
              {
                type: 'Feature',
                geometry: { type: 'Point', coordinates: [position.lon, position.lat] },
                properties: {},
              },
            ]
          : [],
      });
    },
  };
}
