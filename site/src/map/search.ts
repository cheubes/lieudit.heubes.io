import { translate, type Language } from '../i18n';
import { isInParis, type Coordinates } from '../lib/geo';

/** Géoplateforme geocoding, addresses and points of interest of Paris (ADR-0026). */
export const SEARCH_URL = 'https://data.geopf.fr/geocodage/search';
export const SEARCH_PARAMETERS = {
  autocomplete: '1',
  index: 'address,poi',
  citycode: '75056',
  limit: '5',
};

const MINIMUM_CHARACTERS = 3;
const DEBOUNCE_IN_MILLISECONDS = 250;

export interface Suggestion {
  label: string;
  point: Coordinates;
}

export interface SearchElements {
  input: HTMLInputElement;
  listbox: HTMLElement;
  status: HTMLElement;
}

/** The suggestions of a geocoding answer, in Paris; anything malformed is left out. */
function parseSuggestions(value: unknown): Suggestion[] {
  const features: unknown = typeof value === 'object' && value !== null ? Reflect.get(value, 'features') : [];
  if (!Array.isArray(features)) return [];
  return features.flatMap((feature: unknown) => {
    if (typeof feature !== 'object' || feature === null) return [];
    const properties: unknown = Reflect.get(feature, 'properties');
    const geometry: unknown = Reflect.get(feature, 'geometry');
    if (typeof properties !== 'object' || properties === null) return [];
    if (typeof geometry !== 'object' || geometry === null) return [];
    const label: unknown = Reflect.get(properties, 'label') ?? Reflect.get(properties, 'toponym');
    const coordinates: unknown = Reflect.get(geometry, 'coordinates');
    if (typeof label !== 'string' || !Array.isArray(coordinates)) return [];
    const [lon, lat]: unknown[] = coordinates;
    if (typeof lon !== 'number' || typeof lat !== 'number') return [];
    const point = { lat, lon };
    return isInParis(point) ? [{ label, point }] : [];
  });
}

/** The address field, as an ARIA 1.2 combobox with a list of suggestions. */
export function createSearch(
  { input, listbox, status }: SearchElements,
  language: Language,
  onPick: (suggestion: Suggestion) => void,
): void {
  let suggestions: Suggestion[] = [];
  let active = -1;
  let timer: ReturnType<typeof setTimeout> | undefined;
  let controller: AbortController | undefined;

  const close = () => {
    suggestions = [];
    active = -1;
    listbox.replaceChildren();
    listbox.hidden = true;
    input.setAttribute('aria-expanded', 'false');
    input.removeAttribute('aria-activedescendant');
  };

  const setActive = (index: number) => {
    active = index;
    for (const [position, option] of [...listbox.children].entries()) {
      option.setAttribute('aria-selected', String(position === index));
    }
    const option = listbox.children[index];
    if (option) {
      input.setAttribute('aria-activedescendant', option.id);
      option.scrollIntoView({ block: 'nearest' });
    } else {
      input.removeAttribute('aria-activedescendant');
    }
  };

  const pick = (suggestion: Suggestion) => {
    input.value = suggestion.label;
    close();
    status.textContent = '';
    onPick(suggestion);
  };

  const show = (found: Suggestion[]) => {
    close();
    suggestions = found;
    status.textContent = found.length === 0 ? translate(language, 'search.no-results') : '';
    if (found.length === 0) return;
    listbox.replaceChildren(
      ...found.map((suggestion, index) => {
        const option = document.createElement('li');
        option.id = `${listbox.id}-${index}`;
        option.setAttribute('role', 'option');
        option.setAttribute('aria-selected', 'false');
        option.textContent = suggestion.label;
        // Keeps the focus in the field, so that the list is not closed before the click.
        option.addEventListener('mousedown', (event) => event.preventDefault());
        option.addEventListener('click', () => pick(suggestion));
        return option;
      }),
    );
    listbox.hidden = false;
    input.setAttribute('aria-expanded', 'true');
  };

  const query = async (text: string) => {
    controller?.abort();
    const current = new AbortController();
    controller = current;
    const url = new URL(SEARCH_URL);
    for (const [name, value] of Object.entries(SEARCH_PARAMETERS)) url.searchParams.set(name, value);
    url.searchParams.set('q', text);
    try {
      const response = await fetch(url, { signal: current.signal });
      if (!response.ok) throw new Error(`Geocoding: HTTP ${response.status}`);
      show(parseSuggestions(await response.json()));
    } catch {
      // Replaced by the next keystroke: not a failure.
      if (current.signal.aborted) return;
      close();
      status.textContent = translate(language, 'search.unavailable');
    }
  };

  input.addEventListener('input', () => {
    clearTimeout(timer);
    const text = input.value.trim();
    if (text.length < MINIMUM_CHARACTERS) {
      controller?.abort();
      close();
      status.textContent = '';
      return;
    }
    timer = setTimeout(() => void query(text), DEBOUNCE_IN_MILLISECONDS);
  });

  input.addEventListener('keydown', (event) => {
    const count = suggestions.length;
    if (event.key === 'ArrowDown' && count > 0) {
      event.preventDefault();
      setActive((active + 1) % count);
    } else if (event.key === 'ArrowUp' && count > 0) {
      event.preventDefault();
      setActive((active - 1 + count) % count);
    } else if (event.key === 'Enter') {
      const suggestion = suggestions[active];
      if (suggestion) {
        event.preventDefault();
        pick(suggestion);
      }
    } else if (event.key === 'Escape') {
      if (count > 0) close();
      else input.value = '';
    }
  });

  input.addEventListener('blur', close);
}
