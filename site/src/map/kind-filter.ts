import { PLACE_KINDS, type PlaceKind } from '../lib/map-data';

/**
 * The toggle buttons of the kinds of places (ADR-0075). `onChange` gets the kinds shown, of which
 * there is always one at least.
 */
export function createKindFilter(
  group: HTMLElement,
  initial: ReadonlySet<PlaceKind>,
  onChange: (kinds: ReadonlySet<PlaceKind>) => void,
): void {
  const shown = new Set(initial);
  const buttons = PLACE_KINDS.flatMap((kind) => {
    const button = group.querySelector(`[data-kind="${kind}"]`);
    return button instanceof HTMLButtonElement ? [{ kind, button }] : [];
  });

  const update = () => {
    for (const { kind, button } of buttons) {
      button.setAttribute('aria-pressed', String(shown.has(kind)));
      button.setAttribute('aria-disabled', String(shown.has(kind) && shown.size === 1));
    }
  };

  update();
  for (const { kind, button } of buttons) {
    button.addEventListener('click', () => {
      if (!shown.has(kind)) shown.add(kind);
      else if (shown.size > 1) shown.delete(kind);
      else return;
      update();
      onChange(new Set(shown));
    });
  }
}
