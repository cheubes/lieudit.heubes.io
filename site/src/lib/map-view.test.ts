import { beforeEach, expect, test, vi } from 'vitest';
import { keepMapView, readMapView, type MapView } from './map-view';

const VIEW: MapView = {
  lat: 48.8462,
  lon: 2.3441,
  zoom: 16.5,
  kinds: ['monument', 'plaque'],
  expanded: true,
};
let stored: Map<string, string>;

beforeEach(() => {
  stored = new Map();
  vi.stubGlobal('sessionStorage', {
    getItem: (key: string) => stored.get(key) ?? null,
    setItem: (key: string, value: string) => stored.set(key, value),
    removeItem: (key: string) => stored.delete(key),
  });
});

test('the view kept is read back, then forgotten', () => {
  keepMapView(VIEW);
  expect(readMapView()).toEqual(VIEW);

  keepMapView(null);
  expect(readMapView()).toBeNull();
});

test.each(['not JSON', '{}', JSON.stringify({ ...VIEW, lat: 'x' }), JSON.stringify({ ...VIEW, kinds: ['x'] })])(
  'a malformed view is left out: %s',
  (value) => {
    stored.set('lieudit:map-view', value);

    expect(readMapView()).toBeNull();
  },
);

test('without storage, there is no view and no error', () => {
  vi.stubGlobal('sessionStorage', undefined);

  expect(() => keepMapView(VIEW)).not.toThrow();
  expect(readMapView()).toBeNull();
});
