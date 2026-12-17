import { describe, expect, test } from 'vitest';
import { addressInLowerCase, placeTitleNames, type TitledPlace } from './place-titles';

const place = (id: string, name: string, address: string | null, inscriptions: string[] = []) =>
  ({ id, name, address, inscriptions }) satisfies TitledPlace;

describe('AC-SITE-36: titles of places that share a name', () => {
  test('a name shared by no other place stays alone', () => {
    const names = placeTitleNames([place('a', 'Hôtel de la Girafe', '3 rue Imaginaire')]);
    expect(names.get('a')).toBe('Hôtel de la Girafe');
  });

  test('a shared name takes the address of each place', () => {
    const names = placeTitleNames([
      place('a', 'École', '30 RUE SAINT-JACQUES'),
      place('b', 'École', '250 BIS RUE SAINT-JACQUES'),
      place('c', 'Collège', '2 rue Imaginaire'),
    ]);
    expect([...names.values()]).toEqual([
      'École, 30 rue Saint-Jacques',
      'École, 250 bis rue Saint-Jacques',
      'Collège',
    ]);
  });

  test('a shared address too takes the start of the inscription', () => {
    const names = placeTitleNames([
      place('a', 'Zélie Martin', '9 BIS RUE IMAGINAIRE', ['[GAUCHE] HOMMAGE A / ZELIE MARTIN / 1850-1920']),
      place('b', 'Zélie Martin', '9 BIS RUE IMAGINAIRE', ['ICI VECUT ZELIE']),
    ]);
    expect(names.get('a')).toBe('Zélie Martin, 9 bis rue Imaginaire, "Hommage a zelie martin…"');
    expect(names.get('b')).toBe('Zélie Martin, 9 bis rue Imaginaire, "Ici vecut zelie"');
  });

  test('an address in capitals is put in lower case as on a street sign', () => {
    expect(addressInLowerCase("9 BIS RUE DE L'ECOLE DE MEDECINE")).toBe("9 bis rue de l'Ecole de Medecine");
    expect(addressInLowerCase('10 - 12 RUE GEOFFROY SAINT-HILAIRE')).toBe('10 - 12 rue Geoffroy Saint-Hilaire');
    expect(addressInLowerCase('17 PLACE DU PANTHEON')).toBe('17 place du Pantheon');
    expect(addressInLowerCase('23 rue Clovis')).toBe('23 rue Clovis');
  });
});
