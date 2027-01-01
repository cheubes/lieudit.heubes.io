import type { Map as MapLibreMap } from 'maplibre-gl';
import {
  interpolate,
  translate,
  translateCount,
  type Language,
  type TranslationKey,
} from '../i18n';
import { countAroundMe } from '../lib/analytics';
import { distanceInMeters, isInParis, nearestWithin, type Coordinates, type Nearby } from '../lib/geo';
import { PLACE_KINDS, tilesAround, type PlaceKind, type PlaceSummary } from '../lib/map-data';
import { placeCard, updateNearby } from './cards';
import { CLOSE_ZOOM, listZoom, moveTo, prefersReducedMotion, showParis } from './camera';
import type { Markers } from './markers';
import { loadTiles } from './tiles';

const RADIUS_IN_METERS = 500;
const MAXIMUM_PLACES = 20;
/** Under this distance from the reader, a point tells their position (ADR-0078). */
const NEAR_READER_IN_METERS = 100;
/** The list is drawn again when a distance changes by this much (technical-specifications.md). */
const DISTANCE_STEP_IN_METERS = 10;
const HEADING_STEP_IN_DEGREES = 5;
/**
 * Browsers count it from the permission, not from the tap: a prompt left unanswered waits for the
 * reader to cancel.
 */
const POSITION_TIMEOUT_IN_MS = 15_000;
/** Before asking again for the tiles that failed: once soon, then regularly (ADR-0077). */
const FIRST_RETRY_IN_MS = 2_000;
const NEXT_RETRIES_IN_MS = 10_000;
/** From this width, the panel is beside the map, not over it (style-guide.md, breakpoints). */
const SIDE_PANEL_QUERY = '(min-width: 1024px)';

export interface AroundMeElements {
  button: HTMLButtonElement;
  panel: HTMLElement;
  title: HTMLElement;
  message: HTMLElement;
  northNote: HTMLElement;
  summary: HTMLElement;
  list: HTMLOListElement;
  recenter: HTMLButtonElement;
  /** Stops "Around me" and closes the panel, as the button does. */
  close: HTMLButtonElement;
  search: HTMLInputElement;
  /** Brings the search field back when the expanded map hides it (ADR-0076). */
  revealSearch: () => void;
  /** The line that names the districts covered, while some are not. */
  coverage: string | null;
}

export interface AroundMe {
  attachMap(map: MapLibreMap, markers: Markers): void;
  /** The list around an address, without following any position. */
  showAround(point: Coordinates, address: string): void;
  /** Whether a point is where the reader is or was, or where the map was centered on them. */
  isNearReader(point: Coordinates): boolean;
  /** Keeps only the places of these kinds in the list (ADR-0075). */
  setKinds(kinds: ReadonlySet<PlaceKind>): void;
}

type ButtonState = 'idle' | 'locating' | 'active';

const BUTTON_LABELS = {
  idle: 'around-me.start',
  locating: 'around-me.locating',
  active: 'around-me.stop',
} as const satisfies Record<ButtonState, TranslationKey>;

type SheetHeight = 'peek' | 'half' | 'full';

const SHEET_HEIGHTS: SheetHeight[] = ['peek', 'half', 'full'];

/** The heading of the device, in degrees from north, when it gives one. */
function headingOf(event: Event): number | null {
  if (!(event instanceof DeviceOrientationEvent)) return null;
  const compass: unknown = Reflect.get(event, 'webkitCompassHeading');
  if (typeof compass === 'number') return compass;
  if (event.absolute && event.alpha !== null) return (360 - event.alpha) % 360;
  return null;
}

/** On iOS, the heading needs a permission, asked within the reader's tap. */
async function askOrientationPermission(): Promise<boolean> {
  if (typeof DeviceOrientationEvent === 'undefined') return false;
  const request: unknown = Reflect.get(DeviceOrientationEvent, 'requestPermission');
  if (typeof request !== 'function') return true;
  try {
    const result: unknown = await request.call(DeviceOrientationEvent);
    return result === 'granted';
  } catch {
    return false;
  }
}

/**
 * "Around me" (technical-specifications.md, "Around me"). The position lives in this closure only:
 * it is never stored, put in the URL or sent (ADR-0017).
 */
export function createAroundMe(elements: AroundMeElements, language: Language): AroundMe {
  const { button, panel, title, message, northNote, summary, list, recenter, search } = elements;
  let map: MapLibreMap | null = null;
  let markers: Markers | null = null;
  let watchId: number | null = null;
  let position: Coordinates | null = null;
  let accuracy = 0;
  /** Kept until the page is left, for `isNearReader` only. */
  let lastPosition: Coordinates | null = null;
  let lastCentered: Coordinates | null = null;
  let following = false;
  let heading: number | null = null;
  let request = 0;
  /** `null` until the first list of a search or of a start is drawn. */
  let shown: Nearby<PlaceSummary>[] | null = null;
  /** More places are within the radius than the list shows. */
  let truncated = false;
  /** A tile around the origin could not be fetched. */
  let unloaded = false;
  /** Updates of the list in a row with a tile that could not be fetched. */
  let failures = 0;
  let retryTimer: number | undefined;
  /** The panel says that the list may be incomplete. */
  let warned = false;
  /** The filter by kind hides every place within the radius. */
  let masked = false;
  let kinds: ReadonlySet<PlaceKind> = new Set(PLACE_KINDS);
  /** The point the list is computed from, kept as long as the list. */
  let listOrigin: Coordinates | null = null;
  /** The list stays, but the position is no longer followed. */
  let paused = false;
  /** The zoom chosen for the list, `null` once the reader has moved or zoomed the map (ADR-0081). */
  let chosenZoom: number | null = null;
  /** The zoom has to be chosen again with the next list. */
  let framePending = false;
  let announced = '';
  const cards = new Map<string, HTMLElement>();

  const setButton = (state: ButtonState) => {
    button.dataset.state = state;
    const label = button.querySelector('[data-label]');
    if (label) label.textContent = translate(language, BUTTON_LABELS[state]);
  };

  /** The bottom sheet covers the bottom of the map: the map centers above it. */
  const coveredHeight = () =>
    !panel.hidden && !window.matchMedia(SIDE_PANEL_QUERY).matches ? panel.offsetHeight : 0;

  const center = (point: Coordinates) => {
    if (map) moveTo(map, point, chosenZoom ?? undefined, coveredHeight());
  };

  /** Shows the places listed around their origin. An empty list leaves the map as it is. */
  const frameList = () => {
    if (!map || !listOrigin || !shown || shown.length === 0) return;
    const places = shown.map(({ place }) => place);
    chosenZoom = listZoom(map, listOrigin, places, coveredHeight());
    center(listOrigin);
  };

  /** Centers the map at once, then shows the whole list when it is known. */
  const startFraming = () => {
    chosenZoom = CLOSE_ZOOM;
    framePending = true;
  };

  const showMessage = (text: string, warning = false) => {
    message.textContent = text;
    message.hidden = text === '';
    message.classList.toggle('warning', warning);
  };

  const clearList = () => {
    request += 1;
    window.clearTimeout(retryTimer);
    failures = 0;
    warned = false;
    shown = null;
    truncated = false;
    unloaded = false;
    masked = false;
    listOrigin = null;
    paused = false;
    chosenZoom = null;
    framePending = false;
    announced = '';
    cards.clear();
    list.replaceChildren();
    summary.textContent = '';
  };

  const openPanel = (text: string) => {
    title.textContent = text;
    if (!panel.hidden) return;
    setSheetHeight(panel, 'peek', language);
    panel.hidden = false;
    // On a phone, the bottom sheet lies at the bottom of the map, which may be below the fold.
    if (!window.matchMedia(SIDE_PANEL_QUERY).matches) {
      panel.scrollIntoView({ block: 'end', behavior: prefersReducedMotion() ? 'instant' : 'smooth' });
    }
  };

  /** A first failure is tried again before the reader is told, unless the device is offline. */
  const isLasting = () => failures > 1 || !navigator.onLine;

  const render = (
    nearby: Nearby<PlaceSummary>[],
    more: boolean,
    incomplete: boolean,
    hidden: boolean,
  ) => {
    shown = nearby;
    truncated = more;
    unloaded = incomplete;
    masked = hidden;
    warned = incomplete && isLasting();
    const pausedNote = paused ? translate(language, 'around-me.paused') : null;
    const items = nearby.map((entry) => {
      let card = cards.get(entry.place.id);
      if (card) updateNearby(card, language, entry, heading);
      else {
        card = placeCard(entry.place, language, entry);
        updateNearby(card, language, entry, heading);
        cards.set(entry.place.id, card);
      }
      const item = card.parentElement ?? document.createElement('li');
      item.replaceChildren(card);
      return item;
    });
    list.replaceChildren(...items);

    const [first] = nearby;
    if (first) {
      const partialNote = warned ? translate(language, 'around-me.partial') : null;
      showMessage([partialNote, pausedNote].filter(Boolean).join(' '), warned);
      // Announced only when the count or the nearest place changes, not at each step.
      const key = `${nearby.length} ${more} ${first.place.id}`;
      if (key !== announced) {
        announced = key;
        const text = translate(language, more ? 'around-me.found-more' : 'around-me.found');
        summary.textContent = interpolate(text, {
          places: translateCount(language, 'counts.places', nearby.length),
          name: first.place.name,
        });
      }
    } else if (incomplete) {
      announced = '';
      summary.textContent = '';
      showMessage(translate(language, 'around-me.not-loaded'), true);
    } else {
      announced = '';
      summary.textContent = '';
      showMessage(
        (hidden
          ? [translate(language, 'around-me.empty-filtered'), pausedNote]
          : [translate(language, 'around-me.empty'), elements.coverage, pausedNote]
        )
          .filter(Boolean)
          .join(' '),
      );
    }
  };

  const changed = (nearby: Nearby<PlaceSummary>[], before: Nearby<PlaceSummary>[] | null) =>
    before === null ||
    nearby.length !== before.length ||
    nearby.some((entry, index) => {
      const previous = before[index];
      return (
        previous?.place.id !== entry.place.id ||
        Math.abs(previous.distance - entry.distance) >= DISTANCE_STEP_IN_METERS
      );
    });

  const updateList = async (origin: Coordinates) => {
    listOrigin = origin;
    window.clearTimeout(retryTimer);
    const current = (request += 1);
    const { places, complete } = await loadTiles(tilesAround(origin));
    if (current !== request) return;
    failures = complete ? 0 : failures + 1;
    // Offline, the return of the network starts it again.
    if (!complete && !paused && navigator.onLine) {
      retryTimer = window.setTimeout(
        () => void updateList(origin),
        failures === 1 ? FIRST_RETRY_IN_MS : NEXT_RETRIES_IN_MS,
      );
    }
    // One more than shown, to know whether the list leaves places out.
    const found = nearestWithin(
      origin,
      places.filter((place) => kinds.has(place.kind)),
      RADIUS_IN_METERS,
      MAXIMUM_PLACES + 1,
    );
    const nearby = found.slice(0, MAXIMUM_PLACES);
    const more = found.length > MAXIMUM_PLACES;
    const hidden =
      found.length === 0 && nearestWithin(origin, places, RADIUS_IN_METERS, 1).length > 0;
    if (
      changed(nearby, shown) ||
      more !== truncated ||
      !complete !== unloaded ||
      (!complete && isLasting()) !== warned ||
      hidden !== masked
    ) {
      render(nearby, more, !complete, hidden);
    }
    if (framePending) {
      frameList();
      // Places still missing may be farther: the zoom is chosen again once they are there.
      framePending = !complete && navigator.onLine;
    }
  };

  const onOrientation = (event: Event) => {
    const value = headingOf(event);
    if (value === null) return;
    if (heading !== null && Math.abs(value - heading) < HEADING_STEP_IN_DEGREES) return;
    heading = value;
    northNote.hidden = true;
    for (const entry of shown ?? []) {
      const card = cards.get(entry.place.id);
      if (card) updateNearby(card, language, entry, heading);
    }
  };

  const stopOrientation = () => {
    window.removeEventListener('deviceorientationabsolute', onOrientation);
    window.removeEventListener('deviceorientation', onOrientation);
    heading = null;
  };

  const stopWatching = () => {
    if (watchId !== null) navigator.geolocation.clearWatch(watchId);
    watchId = null;
    position = null;
    following = false;
    recenter.hidden = true;
    markers?.setPosition(null);
    stopOrientation();
    setButton('idle');
  };

  const stop = () => {
    stopWatching();
    clearList();
    showMessage('');
    panel.hidden = true;
    map?.setPadding({ top: 0, right: 0, bottom: 0, left: 0 });
  };

  /**
   * Stops following the position when the page is hidden (ADR-0017), and keeps the list drawn, so
   * that the reader finds it when the screen is unlocked (ADR-0057).
   */
  const pause = () => {
    if (shown === null) {
      stop();
      return;
    }
    stopWatching();
    paused = true;
    // A list still being computed would hide the message.
    request += 1;
    window.clearTimeout(retryTimer);
    for (const entry of shown) {
      const card = cards.get(entry.place.id);
      if (card) updateNearby(card, language, entry, null);
    }
    northNote.hidden = false;
    const partialNote = warned && shown.length > 0 ? translate(language, 'around-me.partial') : null;
    showMessage(
      [partialNote, translate(language, 'around-me.paused')].filter(Boolean).join(' '),
      partialNote !== null,
    );
  };

  const onPosition = ({ coords }: GeolocationPosition) => {
    const next = { lat: coords.latitude, lon: coords.longitude };
    if (!isInParis(next)) {
      stopWatching();
      clearList();
      openPanel(translate(language, 'around-me.title'));
      northNote.hidden = true;
      showMessage(translate(language, 'around-me.outside'), true);
      if (map) showParis(map);
      return;
    }
    const first = position === null;
    position = next;
    lastPosition = next;
    accuracy = coords.accuracy;
    if (first) {
      following = true;
      setButton('active');
      openPanel(translate(language, 'around-me.title'));
      northNote.hidden = heading !== null;
    }
    markers?.setPosition(next, accuracy);
    if (following) {
      lastCentered = next;
      if (first) startFraming();
      center(next);
    }
    void updateList(next);
  };

  const showUnavailable = () => {
    stopWatching();
    clearList();
    openPanel(translate(language, 'around-me.title'));
    northNote.hidden = true;
    showMessage(translate(language, 'around-me.unavailable'), true);
    elements.revealSearch();
    search.focus();
  };

  const onError = (error: GeolocationPositionError) => {
    // A moment without a new position leaves the list as it is.
    if (position !== null && error.code !== error.PERMISSION_DENIED) return;
    showUnavailable();
  };

  const start = () => {
    void askOrientationPermission().then((granted) => {
      if (!granted || watchId === null) return;
      window.addEventListener('deviceorientationabsolute', onOrientation);
      window.addEventListener('deviceorientation', onOrientation);
    });
    clearList();
    showMessage('');
    setButton('locating');
    if (!('geolocation' in navigator)) {
      showUnavailable();
      return;
    }
    watchId = navigator.geolocation.watchPosition(onPosition, onError, {
      enableHighAccuracy: true,
      timeout: POSITION_TIMEOUT_IN_MS,
    });
  };

  setupSheet(panel, language);
  button.addEventListener('click', () => {
    if (button.dataset.state === 'idle') {
      countAroundMe();
      start();
    } else stop();
  });
  elements.close.addEventListener('click', () => {
    stop();
    // The panel and the focus with it are gone.
    button.focus();
  });
  recenter.addEventListener('click', () => {
    following = true;
    recenter.hidden = true;
    if (position) {
      lastCentered = position;
      startFraming();
      center(position);
      void updateList(position);
    }
  });
  document.addEventListener('visibilitychange', () => {
    if (document.visibilityState === 'hidden' && watchId !== null) pause();
  });
  window.addEventListener('online', () => {
    if (listOrigin && unloaded && !paused) void updateList(listOrigin);
  });
  window.addEventListener('pagehide', () => {
    if (watchId !== null) pause();
  });

  return {
    attachMap(attached, attachedMarkers) {
      map = attached;
      markers = attachedMarkers;
      // The list may be there before the map.
      if (position) {
        lastCentered = position;
        markers.setPosition(position, accuracy);
      }
      if (listOrigin) {
        center(listOrigin);
        frameList();
      }
      map.on('movestart', (event) => {
        // Only the moves of the reader have an event of the browser behind them.
        if (!event.originalEvent) return;
        chosenZoom = null;
        framePending = false;
      });
      map.on('dragstart', () => {
        if (!following) return;
        following = false;
        recenter.hidden = false;
      });
    },
    showAround(point, address) {
      stopWatching();
      clearList();
      showMessage('');
      openPanel(interpolate(translate(language, 'around-me.title-address'), { address }));
      northNote.hidden = false;
      startFraming();
      center(point);
      void updateList(point);
    },
    isNearReader: (point) =>
      [lastPosition, lastCentered].some(
        (known) => known !== null && distanceInMeters(known, point) < NEAR_READER_IN_METERS,
      ),
    setKinds(shownKinds) {
      kinds = shownKinds;
      // A map that the reader has moved stays where they put it.
      if (chosenZoom !== null) framePending = true;
      if (listOrigin) void updateList(listOrigin);
    },
  };
}

function setSheetHeight(panel: HTMLElement, height: SheetHeight, language: Language): void {
  panel.dataset.sheet = height;
  const handle = panel.querySelector('[data-sheet-handle]');
  if (!handle) return;
  handle.setAttribute('aria-expanded', String(height !== 'peek'));
  const label = handle.querySelector('[data-label]');
  if (label) {
    label.textContent = translate(language, height === 'full' ? 'around-me.collapse' : 'around-me.expand');
  }
}

/**
 * The bottom sheet of the mobile layout: its handle goes through the three heights when pressed,
 * and drags the sheet to the nearest of them (style-guide.md, "Around me" button and panel).
 */
function setupSheet(panel: HTMLElement, language: Language): void {
  const handle = panel.querySelector('[data-sheet-handle]');
  const scrim = document.querySelector('[data-sheet-scrim]');
  if (!(handle instanceof HTMLElement)) return;
  let drag: { startY: number; startHeight: number; moved: boolean } | null = null;

  const next = () => {
    const index = Math.max(0, SHEET_HEIGHTS.findIndex((height) => height === panel.dataset.sheet));
    setSheetHeight(panel, SHEET_HEIGHTS[(index + 1) % SHEET_HEIGHTS.length] ?? 'peek', language);
  };

  handle.addEventListener('click', () => {
    if (drag?.moved) return;
    next();
  });
  scrim?.addEventListener('click', () => setSheetHeight(panel, 'peek', language));
  handle.addEventListener('pointerdown', (event) => {
    drag = { startY: event.clientY, startHeight: panel.getBoundingClientRect().height, moved: false };
    handle.setPointerCapture(event.pointerId);
  });
  handle.addEventListener('pointermove', (event) => {
    if (!drag) return;
    const offset = drag.startY - event.clientY;
    if (Math.abs(offset) < 6 && !drag.moved) return;
    drag.moved = true;
    panel.dataset.dragging = '';
    panel.style.height = `${Math.max(0, drag.startHeight + offset)}px`;
  });
  handle.addEventListener('pointerup', () => {
    if (!drag?.moved) {
      drag = null;
      return;
    }
    const height = panel.getBoundingClientRect().height;
    panel.style.height = '';
    delete panel.dataset.dragging;
    // The heights each state gives, measured by setting it for a moment.
    const nearest = SHEET_HEIGHTS.map((state) => {
      panel.dataset.sheet = state;
      return { state, distance: Math.abs(panel.getBoundingClientRect().height - height) };
    }).sort((a, b) => a.distance - b.distance)[0];
    setSheetHeight(panel, nearest?.state ?? 'peek', language);
    // The click that follows the drag must not move the sheet again.
    setTimeout(() => (drag = null));
  });
}
