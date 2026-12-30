/**
 * The audience measurement of technical-specifications.md, "Audience measurement" (ADR-0073):
 * page views and fixed events sent to the GoatCounter endpoint of `PUBLIC_ANALYTICS_ENDPOINT`,
 * with the request `count.js` would make, and only the parameters listed there.
 */
import type { HistoricalLayerId } from '../map/history';

export const NOT_COUNTED_KEY = 'lieudit:not-counted';

type MeasuredEvent =
  | 'around-me'
  | 'address-search'
  | `layer-change-${HistoricalLayerId}`
  | 'report-error'
  | 'offline-page';

/** The endpoint of the build, or `null` when the site is built without measurement (AC-SITE-25). */
export function analyticsEndpoint(): string | null {
  const endpoint: unknown = import.meta.env.PUBLIC_ANALYTICS_ENDPOINT;
  return typeof endpoint === 'string' && endpoint !== '' ? endpoint : null;
}

/** False once the reader stopped the counting of their visits on this browser (AC-SITE-24). */
export function isCounted(): boolean {
  try {
    return localStorage.getItem(NOT_COUNTED_KEY) !== '1';
  } catch {
    return true;
  }
}

/** Returns false when the browser has no storage, so the choice cannot be kept. */
export function setCounted(counted: boolean): boolean {
  try {
    if (counted) localStorage.removeItem(NOT_COUNTED_KEY);
    else localStorage.setItem(NOT_COUNTED_KEY, '1');
    return true;
  } catch {
    return false;
  }
}

/** The signal of `count.js`: headless browsers are probably bots. */
function botSignal(): number {
  const marks = window as unknown as Record<string, unknown>;
  if (marks.callPhantom || marks._phantom || marks.phantom) return 150;
  if (marks.__nightmare) return 151;
  const documentMarks = document as unknown as Record<string, unknown>;
  if (
    documentMarks.__selenium_unwrapped ||
    documentMarks.__webdriver_evaluate ||
    documentMarks.__driver_evaluate
  ) {
    return 152;
  }
  if (navigator.webdriver) return 153;
  return 0;
}

/** The origin of the page the reader came from, when it is another site's. */
function referrerOrigin(): string | null {
  try {
    const origin = new URL(document.referrer).origin;
    return origin === 'null' || origin === location.origin ? null : origin;
  } catch {
    return null;
  }
}

function send(parameters: Record<string, string>): void {
  const endpoint = analyticsEndpoint();
  if (endpoint === null || !isCounted()) return;
  try {
    const url = new URL(endpoint);
    for (const [name, value] of Object.entries(parameters)) url.searchParams.set(name, value);
    url.searchParams.set('s', String(screen.width));
    url.searchParams.set('b', String(botSignal()));
    // Browsers do not always follow Cache-Control, as `count.js` notes.
    url.searchParams.set('rnd', Math.random().toString(36).slice(2, 7));
    navigator.sendBeacon(url.href);
  } catch {
    // A count that cannot be sent is lost, never retried.
  }
}

function countEvent(name: MeasuredEvent): void {
  send({ p: name, e: 'true' });
}

export function countPageView(): void {
  const referrer = referrerOrigin();
  send(referrer === null ? { p: location.pathname } : { p: location.pathname, r: referrer });
}

export const countAroundMe = () => countEvent('around-me');
export const countAddressSearch = () => countEvent('address-search');
export const countLayerChange = (layer: HistoricalLayerId) => countEvent(`layer-change-${layer}`);
export const countReportError = () => countEvent('report-error');
export const countOfflinePage = () => countEvent('offline-page');
