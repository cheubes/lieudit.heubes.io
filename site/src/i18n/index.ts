import en from './en.json';
import fr from './fr.json';

export const LANGUAGES = ['fr', 'en'] as const;
export const DEFAULT_LANGUAGE = 'fr';

export type Language = (typeof LANGUAGES)[number];

type KeysOf<Node> = {
  [Key in keyof Node & string]: Node[Key] extends string ? Key : `${Key}.${KeysOf<Node[Key]>}`;
}[keyof Node & string];

export type TranslationKey = KeysOf<typeof fr>;

const DICTIONARIES: Record<Language, typeof fr> = { fr, en };

export function translate(language: Language, key: TranslationKey): string {
  let node: unknown = DICTIONARIES[language];
  for (const part of key.split('.')) {
    node = typeof node === 'object' && node !== null ? Reflect.get(node, part) : undefined;
  }
  if (typeof node !== 'string') {
    throw new Error(`Missing translation: ${language}, ${key}`);
  }
  return node;
}

/** `path` is the French one: it starts and ends with a slash. */
export function localizePath(language: Language, path: string): string {
  return language === DEFAULT_LANGUAGE ? path : `/${language}${path}`;
}

export function interpolate(text: string, values: Record<string, string>): string {
  return text.replace(/\{([a-z-]+)\}/g, (placeholder, name: string) => {
    const value = values[name];
    if (value === undefined) throw new Error(`Missing value for ${placeholder} in "${text}"`);
    return value;
  });
}

type CountKey = 'counts.places' | 'counts.monument' | 'counts.plaque' | 'counts.street';

export function translateCount(language: Language, key: CountKey, count: number): string {
  const form = new Intl.PluralRules(language).select(count) === 'one' ? 'one' : 'other';
  return interpolate(translate(language, `${key}.${form}`), {
    count: new Intl.NumberFormat(language).format(count),
  });
}

export function formatDate(language: Language, isoDate: string): string {
  return new Intl.DateTimeFormat(language, { dateStyle: 'long', timeZone: 'UTC' }).format(
    new Date(`${isoDate.slice(0, 10)}T00:00:00Z`),
  );
}

/** Below 1 km, rounded to 10 m; above, to 100 m. */
export function formatDistance(language: Language, meters: number): string {
  if (meters < 995) {
    const distance = new Intl.NumberFormat(language).format(Math.round(meters / 10) * 10);
    return interpolate(translate(language, 'distance.meters'), { distance });
  }
  const distance = new Intl.NumberFormat(language, { maximumFractionDigits: 1 }).format(
    Math.round(meters / 100) / 10,
  );
  return interpolate(translate(language, 'distance.kilometers'), { distance });
}

/** "1er", "5e" / "1st", "5th". */
export function districtOrdinal(language: Language, number: number): string {
  if (language === 'fr') return number === 1 ? '1er' : `${number}e`;
  const suffixes = { one: 'st', two: 'nd', few: 'rd', other: 'th', zero: 'th', many: 'th' };
  return `${number}${suffixes[new Intl.PluralRules('en', { type: 'ordinal' }).select(number)]}`;
}

export function formatList(language: Language, items: string[]): string {
  return new Intl.ListFormat(language, { type: 'conjunction' }).format(items);
}
