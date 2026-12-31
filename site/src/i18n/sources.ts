import fr from './fr.json';
import { translate, type TranslationKey } from './index';

/**
 * `ATTRIBUTION.md`, which `lieudit export` writes, gives the publishers and the licenses of the
 * sources in French: their English for the About page.
 */
const ENGLISH_TEXTS: Record<string, string> = {
  'Ministère de la Culture, Monuments historiques': 'Ministry of Culture, Monuments historiques',
  'Ville de Paris': 'City of Paris',
  Wikimedia: 'Wikimedia',
  'Licence Ouverte 2.0': 'Open Licence 2.0',
  'ODbL 1.0': 'ODbL 1.0',
  'CC0 1.0': 'CC0 1.0',
  'propre à chaque photo': 'specific to each photo',
};

/**
 * The English of a name, a publisher or a license of the sources table. A source name is the one
 * of `sources.<source id>`; a text without its English fails the build, so that a new source
 * cannot go untranslated.
 */
export function sourceTextInEnglish(text: string): string {
  const id = Object.entries(fr.sources).find(([, name]) => name === text)?.[0];
  const english = id ? translate('en', `sources.${id}` as TranslationKey) : ENGLISH_TEXTS[text];
  if (english === undefined) throw new Error(`No English text for "${text}" in src/i18n/`);
  return english;
}
