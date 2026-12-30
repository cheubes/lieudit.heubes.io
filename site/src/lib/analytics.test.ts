import { afterEach, beforeEach, describe, expect, test, vi } from 'vitest';
import {
  countAddressSearch,
  countAroundMe,
  countLayerChange,
  countOfflinePage,
  countPageView,
  countReportError,
  isCounted,
  NOT_COUNTED_KEY,
  setCounted,
} from './analytics';

const ENDPOINT = 'https://lieudit-test.goatcounter.com/count';

let sendBeacon: ReturnType<typeof vi.fn>;
let storage: Map<string, string>;

/** A browser on `url`, come from `referrer`. */
function browseTo(url: string, referrer = '') {
  const { origin, pathname } = new URL(url);
  vi.stubGlobal('location', { origin, pathname });
  vi.stubGlobal('document', { referrer });
}

const sent = () => sendBeacon.mock.calls.map(([url]) => new URL(String(url)).searchParams);

beforeEach(() => {
  sendBeacon = vi.fn(() => true);
  storage = new Map();
  vi.stubGlobal('navigator', { sendBeacon, webdriver: false });
  vi.stubGlobal('window', {});
  vi.stubGlobal('screen', { width: 390 });
  vi.stubGlobal('localStorage', {
    getItem: (key: string) => storage.get(key) ?? null,
    setItem: (key: string, value: string) => storage.set(key, value),
    removeItem: (key: string) => storage.delete(key),
  });
  browseTo('https://lieudit.heubes.io/places/hotel-de-la-girafe-pa99000001/?utm_source=x#top');
});

afterEach(() => {
  vi.unstubAllGlobals();
  vi.unstubAllEnvs();
});

test('AC-SITE-25: without the measurement configuration, nothing is sent', () => {
  vi.stubEnv('PUBLIC_ANALYTICS_ENDPOINT', '');

  countPageView();
  countAroundMe();
  countAddressSearch();
  countLayerChange('etat-major');
  countReportError();
  countOfflinePage();

  expect(sendBeacon).not.toHaveBeenCalled();
});

describe('with the measurement configuration', () => {
  beforeEach(() => {
    vi.stubEnv('PUBLIC_ANALYTICS_ENDPOINT', ENDPOINT);
  });

  test('a page view sends its path only, with the screen width and the bot signal', () => {
    countPageView();

    expect(sendBeacon).toHaveBeenCalledOnce();
    expect(String(sendBeacon.mock.calls[0]?.[0])).toMatch(/^https:\/\/lieudit-test\.goatcounter\.com\/count\?/);
    const [parameters] = sent();
    expect([...(parameters?.keys() ?? [])].sort()).toEqual(['b', 'p', 'rnd', 's']);
    expect(parameters?.get('p')).toBe('/places/hotel-de-la-girafe-pa99000001/');
    expect(parameters?.get('s')).toBe('390');
    expect(parameters?.get('b')).toBe('0');
  });

  test('a page view sends the origin of a referrer from another site only', () => {
    browseTo('https://lieudit.heubes.io/', 'https://www.example.org/search?q=lieu-dit');
    countPageView();
    browseTo('https://lieudit.heubes.io/about/', 'https://lieudit.heubes.io/');
    countPageView();

    expect(sent().map((parameters) => parameters.get('r'))).toEqual(['https://www.example.org', null]);
  });

  test('events send their fixed name, marked as events, one name per layer', () => {
    countAroundMe();
    countAddressSearch();
    countLayerChange('today');
    countLayerChange('aerial-1950');
    countReportError();
    countOfflinePage();

    expect(sent().map((parameters) => parameters.get('p'))).toEqual([
      'around-me',
      'address-search',
      'layer-change-today',
      'layer-change-aerial-1950',
      'report-error',
      'offline-page',
    ]);
    expect(sent().every((parameters) => parameters.get('e') === 'true' && !parameters.has('r'))).toBe(true);
  });

  test('a headless browser is marked as a probable bot', () => {
    vi.stubGlobal('navigator', { sendBeacon, webdriver: true });
    countPageView();

    expect(sent()[0]?.get('b')).toBe('153');
  });

  test('once the reader stops the counting, nothing is sent until they allow it again', () => {
    expect(setCounted(false)).toBe(true);
    expect(storage.get(NOT_COUNTED_KEY)).toBe('1');
    expect(isCounted()).toBe(false);
    countPageView();
    countAroundMe();
    expect(sendBeacon).not.toHaveBeenCalled();

    setCounted(true);
    expect(storage.has(NOT_COUNTED_KEY)).toBe(false);
    countPageView();
    expect(sendBeacon).toHaveBeenCalledOnce();
  });

  test('without storage, visits are counted and the choice cannot be kept', () => {
    vi.stubGlobal('localStorage', {
      getItem: () => {
        throw new Error('SecurityError');
      },
      setItem: () => {
        throw new Error('SecurityError');
      },
      removeItem: () => {
        throw new Error('SecurityError');
      },
    });

    expect(isCounted()).toBe(true);
    expect(setCounted(false)).toBe(false);
  });
});
