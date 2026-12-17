export interface TitledPlace {
  id: string;
  name: string;
  address: string | null;
  /** The texts of the inscription facts of the place, if any. */
  inscriptions: string[];
}

/** Words of a French address that stay in lower case once it leaves the capitals of its source. */
const LOWER_CASE_WORDS = new Set(
  (
    'rue avenue boulevard place quai impasse passage square allée cour cité villa chemin sentier ' +
    'port pont parvis carrefour rond-point bis ter quater de du des la le les et à au aux en sur sous'
  ).split(' '),
);
const INSCRIPTION_WORDS = 4;

/**
 * An address written in capitals by its source ("9 BIS RUE JEAN DE BEAUVAIS"), in the case of a
 * street sign ("9 bis rue Jean de Beauvais"). Other addresses are returned as they are.
 */
export function addressInLowerCase(address: string): string {
  if (address !== address.toUpperCase()) return address;
  const capitalized = (word: string) =>
    word
      .split('-')
      .map((part) => part.charAt(0).toUpperCase() + part.slice(1))
      .join('-');
  return address
    .toLowerCase()
    .split(' ')
    .map((word) => {
      if (LOWER_CASE_WORDS.has(word)) return word;
      const elided = /^([ld]')(.+)$/.exec(word);
      return elided ? `${elided[1]}${capitalized(elided[2] ?? '')}` : capitalized(word);
    })
    .join(' ');
}

/** The first words of an inscription, without the notes in brackets and the line breaks. */
function inscriptionStart(inscription: string): string {
  const words = inscription
    .replace(/\[[^\]]*\]/g, ' ')
    .replaceAll('/', ' ')
    .split(/\s+/)
    .filter(Boolean);
  const start = words.slice(0, INSCRIPTION_WORDS).join(' ').toLowerCase();
  const text = start.charAt(0).toUpperCase() + start.slice(1);
  return words.length > INSCRIPTION_WORDS ? `${text}…` : text;
}

/**
 * The name that the title of each place page shows, by place ID: its name, unless another place
 * has the same; then its name and address, and the start of its inscription when the address is
 * shared too (ADR-0059).
 */
export function placeTitleNames(places: readonly TitledPlace[]): Map<string, string> {
  const count = (key: (place: TitledPlace) => string) => {
    const counts = new Map<string, number>();
    for (const place of places) counts.set(key(place), (counts.get(key(place)) ?? 0) + 1);
    return (place: TitledPlace) => counts.get(key(place)) ?? 0;
  };
  const withName = count((place) => place.name);
  const withNameAndAddress = count((place) => `${place.name}\n${place.address ?? ''}`);
  return new Map(
    places.map((place) => {
      if (withName(place) === 1 || place.address === null) return [place.id, place.name];
      const named = `${place.name}, ${addressInLowerCase(place.address)}`;
      const [inscription] = place.inscriptions;
      if (withNameAndAddress(place) === 1 || inscription === undefined) return [place.id, named];
      return [place.id, `${named}, "${inscriptionStart(inscription)}"`];
    }),
  );
}
