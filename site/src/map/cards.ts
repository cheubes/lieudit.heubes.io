import { formatDistance, localizePath, translate, type Language } from '../i18n';
import { cardinalDirection } from '../lib/geo';
import type { PlaceSummary } from '../lib/map-data';

export interface Bearing {
  distance: number;
  /** In degrees clockwise from north. */
  bearing: number;
}

function part(card: Element, name: string): HTMLElement {
  const element = card.querySelector(`[data-card-${name}]`);
  if (!(element instanceof HTMLElement)) throw new Error(`No data-card-${name} in the place card`);
  return element;
}

/**
 * A copy of the `PlaceCard` of the place's kind, rendered by the page in a template, filled with
 * the place. With `nearby`, it shows the distance and the direction, as in the "Around me" list.
 */
export function placeCard(place: PlaceSummary, language: Language, nearby?: Bearing): HTMLElement {
  const template = document.querySelector(`template[data-card-template="${place.kind}"]`);
  const card =
    template instanceof HTMLTemplateElement
      ? template.content.firstElementChild?.cloneNode(true)
      : undefined;
  if (!(card instanceof HTMLElement)) throw new Error(`No card template for ${place.kind}`);

  const link = part(card, 'link');
  link.textContent = place.name;
  link.setAttribute('href', localizePath(language, `/places/${place.slug}/`));
  part(card, 'teaser').textContent = language === 'fr' ? place.teaser_fr : place.teaser_en;
  if (nearby) updateNearby(card, language, nearby, null);
  else part(card, 'nearby').remove();
  return card;
}

/** `heading`: the direction the device faces, in degrees from north, when it gives one. */
export function updateNearby(
  card: HTMLElement,
  language: Language,
  { distance, bearing }: Bearing,
  heading: number | null,
): void {
  part(card, 'distance').textContent = formatDistance(language, distance);
  const arrow = part(card, 'arrow');
  const rotation = nearestTurn(Number(arrow.dataset.rotation ?? NaN), bearing - (heading ?? 0));
  arrow.dataset.rotation = String(rotation);
  arrow.style.setProperty('--rotation', `${rotation}deg`);
  part(card, 'direction').textContent = translate(
    language,
    `directions.${cardinalDirection(bearing)}`,
  );
}

/**
 * The angle equal to `target` modulo 360 that is nearest to `previous`, so that the arrow turns the
 * short way: from 355° to 5°, through north, not back around.
 */
export function nearestTurn(previous: number, target: number): number {
  if (!Number.isFinite(previous)) return target;
  return previous + ((((target - previous) % 360) + 540) % 360) - 180;
}
