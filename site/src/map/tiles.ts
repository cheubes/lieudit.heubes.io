import type { Map as MapLibreMap } from 'maplibre-gl';
import { geohashesCovering } from '../lib/geohash';
import { parsePlaceSummaries, TILE_PRECISION, type PlaceSummary } from '../lib/map-data';
import { dataRequest } from '../lib/refresh';
import { PLACES_MIN_ZOOM } from './camera';

const tiles = new Map<string, Promise<PlaceSummary[]>>();
const places = new Map<string, PlaceSummary>();
const listeners = new Set<(places: PlaceSummary[]) => void>();

async function fetchTile(cell: string): Promise<PlaceSummary[]> {
  const response = await fetch(`/data/tiles/${cell}.json`, dataRequest);
  // Empty cells have no file (technical-specifications.md, "Map").
  if (response.status === 404) return [];
  if (!response.ok) throw new Error(`Tile ${cell}: HTTP ${response.status}`);
  return parsePlaceSummaries(await response.json());
}

export interface LoadedTiles {
  places: PlaceSummary[];
  /** False when a cell could not be fetched, offline for instance. */
  complete: boolean;
}

/**
 * The places of `cells`, each cell fetched once per visit. A cell that cannot be fetched is left
 * out this time and asked again next time.
 */
export async function loadTiles(cells: readonly string[]): Promise<LoadedTiles> {
  const before = places.size;
  const results = await Promise.all(
    cells.map((cell) => {
      let tile = tiles.get(cell);
      if (!tile) {
        tile = fetchTile(cell);
        tiles.set(cell, tile);
        tile.catch(() => tiles.delete(cell));
      }
      return tile.catch(() => null);
    }),
  );
  const loaded = results.flatMap((result) => result ?? []);
  for (const place of loaded) places.set(place.id, place);
  if (places.size !== before) {
    for (const listener of listeners) listener([...places.values()]);
  }
  return { places: loaded, complete: !results.includes(null) };
}

/** Called with every place loaded so far, each time new places arrive. */
export function onPlacesLoaded(listener: (places: PlaceSummary[]) => void): void {
  listeners.add(listener);
}

/** Loads the tiles of the visible area each time the map stops moving close enough. */
export function loadVisibleTiles(map: MapLibreMap): void {
  const load = () => {
    if (map.getZoom() < PLACES_MIN_ZOOM) return;
    const bounds = map.getBounds();
    const area = {
      south: bounds.getSouth(),
      north: bounds.getNorth(),
      west: bounds.getWest(),
      east: bounds.getEast(),
    };
    void loadTiles(geohashesCovering(area, TILE_PRECISION));
  };
  map.on('moveend', load);
  load();
}
