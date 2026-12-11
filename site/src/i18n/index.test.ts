import { describe, expect, test } from 'vitest';
import en from './en.json';
import fr from './fr.json';
import { localizePath, translate, type TranslationKey } from './index';

function leafKeys(node: object, prefix = ''): string[] {
  return Object.entries(node).flatMap(([key, value]) =>
    typeof value === 'string' ? [`${prefix}${key}`] : leafKeys(value, `${prefix}${key}.`),
  );
}

describe('dictionaries', () => {
  test('have exactly the same keys', () => {
    expect(leafKeys(en).sort()).toEqual(leafKeys(fr).sort());
  });

  test('have no empty text', () => {
    const keys = leafKeys(fr) as TranslationKey[];
    const texts = keys.flatMap((key) => [translate('fr', key), translate('en', key)]);
    expect(texts.filter((text) => text.trim() === '')).toEqual([]);
  });

  test('use non-breaking spaces before double punctuation in French', () => {
    const texts = (leafKeys(fr) as TranslationKey[]).map((key) => translate('fr', key));
    expect(texts.filter((text) => / [?!:;…]|[^\s \d][?!;]/.test(text))).toEqual([]);
  });
});

describe('translate', () => {
  test('reads a nested key in the language asked', () => {
    expect(translate('fr', 'footer.legal')).toBe('Mentions légales');
    expect(translate('en', 'footer.legal')).toBe('Legal notice');
  });

  test('fails on a missing key instead of falling back', () => {
    expect(() => translate('en', 'footer.unknown' as TranslationKey)).toThrow('footer.unknown');
    expect(() => translate('en', 'footer' as TranslationKey)).toThrow('footer');
  });
});

describe('localizePath', () => {
  test('keeps French at the root and prefixes English', () => {
    expect(localizePath('fr', '/')).toBe('/');
    expect(localizePath('en', '/')).toBe('/en/');
    expect(localizePath('fr', '/about/')).toBe('/about/');
    expect(localizePath('en', '/about/')).toBe('/en/about/');
  });
});
