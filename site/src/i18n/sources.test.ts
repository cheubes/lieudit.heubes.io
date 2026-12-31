import { expect, test } from 'vitest';
import { sourceTextInEnglish } from './sources';

test('gives the English of the source of the photos', () => {
  expect(sourceTextInEnglish('Wikimedia Commons')).toBe('Wikimedia Commons');
  expect(sourceTextInEnglish('propre à chaque photo')).toBe('specific to each photo');
});
