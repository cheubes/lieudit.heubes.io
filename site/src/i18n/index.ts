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
