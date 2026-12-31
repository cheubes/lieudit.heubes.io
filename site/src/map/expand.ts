import type { Map as MapLibreMap } from 'maplibre-gl';
import { translate, type Language } from '../i18n';

export interface ExpandElements {
  /** The block that holds the map, its panel and the "Around me" button. */
  block: HTMLElement;
  /** The button with its frame, moved among the controls of the map. */
  control: HTMLElement;
  button: HTMLButtonElement;
}

export interface Expansion {
  attachMap(map: MapLibreMap): void;
  isExpanded(): boolean;
  expand(): void;
  collapse(): void;
}

/** The elements beside `element` and beside each of its ancestors. */
function elementsAround(element: HTMLElement): HTMLElement[] {
  const around: HTMLElement[] = [];
  for (let node = element; node !== document.body && node.parentElement; node = node.parentElement) {
    for (const sibling of node.parentElement.children) {
      if (sibling !== node && sibling instanceof HTMLElement) around.push(sibling);
    }
  }
  return around;
}

/** Expands the map to the whole window (ADR-0076). */
export function createExpansion(
  { block, control, button }: ExpandElements,
  language: Language,
): Expansion {
  const rest = elementsAround(block);

  const setExpanded = (expanded: boolean) => {
    block.toggleAttribute('data-expanded', expanded);
    for (const element of rest) element.inert = expanded;
    const label = translate(language, expanded ? 'map.collapse' : 'map.expand');
    button.setAttribute('aria-label', label);
    button.title = label;
  };
  const isExpanded = () => 'expanded' in block.dataset;
  const collapse = () => {
    if (isExpanded()) setExpanded(false);
  };

  button.addEventListener('click', () => setExpanded(!isExpanded()));
  // In the capture phase, before Escape closes the open card: one press closes one thing.
  document.addEventListener(
    'keydown',
    (event) => {
      if (event.key === 'Escape' && !block.querySelector('.place-popup')) collapse();
    },
    { capture: true },
  );

  return {
    attachMap(map) {
      control.hidden = false;
      map.addControl({ onAdd: () => control, onRemove: () => control.remove() }, 'top-right');
    },
    isExpanded,
    expand: () => setExpanded(true),
    collapse,
  };
}
