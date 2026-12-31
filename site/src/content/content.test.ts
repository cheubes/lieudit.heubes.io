import { fileURLToPath } from 'node:url';
import { beforeAll, describe, expect, test } from 'vitest';
import {
  PublishedDataError,
  readPublishedFiles,
  validatePublishedData,
  type PublishedFiles,
} from './published';

type Row = Record<string, unknown>;
type LineFile = 'places' | 'facts' | 'stories';

const FIXTURES = fileURLToPath(new URL('../../e2e/fixtures/published/', import.meta.url));

let fixtures: PublishedFiles;

beforeAll(async () => {
  fixtures = await readPublishedFiles(FIXTURES);
});

function parseRows(text: string): Row[] {
  return text
    .split('\n')
    .filter((line) => line !== '')
    .map((line) => JSON.parse(line) as Row);
}

function withRows(file: LineFile, change: (rows: Row[]) => Row[]): PublishedFiles {
  const rows = change(parseRows(fixtures[file]));
  return { ...fixtures, [file]: rows.map((row) => `${JSON.stringify(row)}\n`).join('') };
}

function withRow(file: LineFile, matches: (row: Row) => boolean, change: Row): PublishedFiles {
  return withRows(file, (rows) => rows.map((row) => (matches(row) ? { ...row, ...change } : row)));
}

function withSlugs(change: Record<string, string>): PublishedFiles {
  const slugs = JSON.parse(fixtures.slugs) as Record<string, string>;
  return { ...fixtures, slugs: JSON.stringify({ ...slugs, ...change }) };
}

function problemsOf(files: PublishedFiles): string[] {
  try {
    validatePublishedData(files);
  } catch (error) {
    if (error instanceof PublishedDataError) return error.problems;
    throw error;
  }
  return [];
}

const isPlace = (id: string) => (row: Row) => row.id === id;
const isStory = (placeId: string, language: string) => (row: Row) =>
  row.place_id === placeId && row.lang === language;

describe('AC-SITE-01: content validation', () => {
  test('accepts the e2e fixtures and joins each place with its slug, facts and stories', () => {
    const { places, districts } = validatePublishedData(fixtures);

    expect(places.map((place) => place.id)).toEqual([
      'mh-pa99000001',
      'mh-pa99000002',
      'plaque-9001',
      'street-90001',
    ]);
    expect(districts).toHaveLength(20);
    const plaque = places.find((place) => place.id === 'plaque-9001');
    expect(plaque?.slug).toBe('zelie-martin-9001');
    expect(plaque?.facts.map((fact) => fact.kind)).toEqual(['name', 'inscription', 'person']);
    expect(plaque?.stories.fr.lang).toBe('fr');
    expect(plaque?.stories.en.lang).toBe('en');
  });

  test('fails when a place lacks a language', () => {
    const files = withRows('stories', (rows) => rows.filter((row) => !isStory('plaque-9001', 'en')(row)));

    expect(problemsOf(files)).toEqual(['plaque-9001: no en story']);
  });

  test('fails when a slug is duplicated', () => {
    const files = withSlugs({ 'plaque-9002': 'zelie-martin-9001' });

    expect(problemsOf(files)).toEqual(['slugs.json: duplicated slug zelie-martin-9001']);
  });

  test('fails when a place kind is unknown', () => {
    const files = withRow('places', isPlace('plaque-9001'), { kind: 'fountain' });

    expect(problemsOf(files)).toContainEqual(expect.stringMatching(/^places\.jsonl line 3: kind: /));
  });

  test('fails when a district is invalid', () => {
    const outOfList = withRow('places', isPlace('plaque-9001'), { district: 'paris-21' });
    const districts = JSON.parse(fixtures.districts) as Row[];
    const missing = {
      ...fixtures,
      districts: JSON.stringify(districts.filter((district) => district.id !== 'paris-04')),
    };

    expect(problemsOf(outOfList)).toContainEqual(
      expect.stringMatching(/^places\.jsonl line 3: district: /),
    );
    expect(problemsOf(missing)).toEqual(['mh-pa99000002: unknown district paris-04']);
  });

  test.each<{ rule: string; files: () => PublishedFiles; problem: string | RegExp }>([
    {
      rule: 'a story is not verified',
      files: () => withRow('stories', isStory('street-90001', 'fr'), { status: 'rejected' }),
      problem: /^stories\.jsonl line 8: status: /,
    },
    {
      rule: 'a place has only its name as fact',
      files: () =>
        withRows('facts', (rows) =>
          rows.filter((row) => row.place_id !== 'plaque-9001' || row.kind === 'name'),
        ),
      problem: 'plaque-9001: no fact other than its name',
    },
    {
      rule: 'a fact belongs to no published place',
      files: () => withRow('facts', (row) => row.id === 'plaque-9001/paris-plaques/3', { place_id: 'plaque-9002' }),
      problem: 'facts.jsonl: plaque-9001/paris-plaques/3: belongs to no published place',
    },
    {
      rule: 'a fact kind is unknown',
      files: () => withRow('facts', (row) => row.id === 'plaque-9001/paris-plaques/3', { kind: 'gossip' }),
      problem: /^facts\.jsonl line \d+: kind: /,
    },
    {
      rule: 'a theme is unknown',
      files: () => withRow('places', isPlace('street-90001'), { themes: ['gastronomy'] }),
      problem: /^places\.jsonl line 4: themes\.0: /,
    },
    {
      rule: 'a place is outside the Paris bounding box',
      files: () => withRow('places', isPlace('street-90001'), { lat: 48.95 }),
      problem: /^places\.jsonl line 4: lat: /,
    },
    {
      rule: 'a place has no slug',
      files: () => ({ ...fixtures, slugs: '{}' }),
      problem: 'street-90001: no slug in slugs.json',
    },
    {
      rule: 'a slug does not end with the place ID',
      files: () => withSlugs({ 'street-90001': 'rue-imaginaire' }),
      problem: 'street-90001: slug rue-imaginaire does not match its format',
    },
    {
      rule: 'a slug is not in kebab-case',
      files: () => withSlugs({ 'street-90001': 'Rue_Imaginaire-90001' }),
      problem: 'street-90001: slug Rue_Imaginaire-90001 does not match its format',
    },
    {
      rule: 'a slug name is longer than 60 characters',
      files: () => withSlugs({ 'street-90001': `${'rue-'.repeat(16)}imaginaire-90001` }),
      problem: /^street-90001: slug rue-rue-.* does not match its format$/,
    },
    {
      rule: 'a teaser is longer than 140 characters',
      files: () => withRow('stories', isStory('street-90001', 'en'), { teaser: 'A'.repeat(141) }),
      problem: 'stories.jsonl line 7: teaser: More than 140 characters',
    },
    {
      rule: 'a body has fewer than 40 words',
      files: () => withRow('stories', isStory('street-90001', 'en'), { body: 'Too short.' }),
      problem: 'stories.jsonl line 7: body: Not 40 to 160 words',
    },
    {
      rule: 'a sentence cites a fact of another place',
      files: () =>
        withRow('stories', isStory('street-90001', 'en'), {
          sentences: [{ text: 'A sentence.', fact_ids: ['plaque-9001/paris-plaques/2'] }],
        }),
      problem: 'street-90001: en story cites unknown fact plaque-9001/paris-plaques/2',
    },
    {
      rule: 'a place is excluded',
      files: () => ({
        ...fixtures,
        exclusions: '- place_id: street-90001\n  reason: Synthetic\n  date: 2026-01-15\n',
      }),
      problem: 'street-90001: excluded in exclusions.yml',
    },
    {
      rule: 'a pipeline-only field is published',
      files: () => withRow('places', isPlace('street-90001'), { eligible: true }),
      problem: /^places\.jsonl line 4: Unrecognized key: "eligible"/,
    },
    {
      rule: 'a line is not JSON',
      files: () => ({ ...fixtures, places: `${fixtures.places}{"id": \n` }),
      problem: /^places\.jsonl line 5: /,
    },
  ])('fails when $rule', ({ files, problem }) => {
    const expected = typeof problem === 'string' ? problem : expect.stringMatching(problem);

    expect(problemsOf(files())).toContainEqual(expected);
  });

  test('reads an empty exclusions file as no exclusion', () => {
    expect(problemsOf({ ...fixtures, exclusions: '' })).toEqual([]);
    expect(problemsOf({ ...fixtures, exclusions: '[]\n' })).toEqual([]);
  });
});

describe('AC-SITE-30: French no-break spaces', () => {
  const ofPlaque = (row: Row) => row.id === 'plaque-9001' || row.place_id === 'plaque-9001';

  function withPunctuation(): PublishedFiles {
    return {
      ...fixtures,
      places: withRow('places', ofPlaque, { address: '1 rue A ; 2 rue B' }).places,
      facts: withRow('facts', ofPlaque, { text: 'Protection : inscrit, voir http://exemple.fr' })
        .facts,
      stories: withRow('stories', ofPlaque, { teaser: 'Qui vécut ici ? Une horlogère !' }).stories,
    };
  }

  test('replaces the space before a colon, a semicolon, "!" and "?" in French texts', () => {
    const plaque = validatePublishedData(withPunctuation()).places.find(ofPlaque);

    expect(plaque?.address).toBe('1 rue A\u00a0; 2 rue B');
    expect(plaque?.facts[0]?.text).toBe('Protection\u00a0: inscrit, voir http://exemple.fr');
    expect(plaque?.stories.fr.teaser).toBe('Qui vécut ici\u00a0? Une horlogère\u00a0!');
  });

  test('leaves the English stories as they are', () => {
    const plaque = validatePublishedData(withPunctuation()).places.find(ofPlaque);

    expect(plaque?.stories.en.teaser).toBe('Qui vécut ici ? Une horlogère !');
  });
});

describe('AC-SITE-52: validation of the photos', () => {
  const withPhoto = (change: Row): PublishedFiles => {
    const [photo] = parseRows(fixtures.photos);
    return { ...fixtures, photos: `${JSON.stringify({ ...photo, ...change })}\n` };
  };

  test('joins each photo with its place', () => {
    const { places } = validatePublishedData(fixtures);

    expect(places.map((place) => place.photo?.author ?? null)).toEqual(['Ada Exemple', null, null, null]);
  });

  test('accepts data without any photo', () => {
    const files = { ...fixtures, photos: '', photoExclusions: '', photoFiles: [] };

    expect(problemsOf(files)).toEqual([]);
  });

  test('accepts the public domain without an author nor an address', () => {
    const change = { license: 'Public domain', license_url: null, author: null };

    expect(problemsOf(withPhoto(change))).toEqual([]);
  });

  test.each<{ rule: string; files: () => PublishedFiles; problems: (string | RegExp)[] }>([
    {
      rule: 'a record has no file',
      files: () => ({ ...fixtures, photoFiles: [] }),
      problems: ['photos.jsonl: mh-pa99000001: no file in photos/'],
    },
    {
      rule: 'a file has no record',
      files: () => ({ ...fixtures, photoFiles: [...fixtures.photoFiles, 'mh-pa99000002.webp'] }),
      problems: ['photos/mh-pa99000002.webp: no record in photos.jsonl'],
    },
    {
      rule: 'a record belongs to an unknown place',
      files: () => ({ ...withPhoto({ place_id: 'mh-pa1' }), photoFiles: ['mh-pa1.webp'] }),
      problems: ['photos.jsonl: mh-pa1: belongs to no published monument'],
    },
    {
      rule: 'a record belongs to a plaque',
      files: () => ({ ...withPhoto({ place_id: 'plaque-9001' }), photoFiles: ['plaque-9001.webp'] }),
      problems: ['photos.jsonl: plaque-9001: belongs to no published monument'],
    },
    {
      rule: 'a photo is excluded',
      files: () => ({
        ...fixtures,
        photoExclusions: '- file: Hôtel_de_la_Girafe.jpg\n  reason: outdated\n  date: 2026-01-15\n',
      }),
      problems: ['photos.jsonl: mh-pa99000001: excluded in photo-exclusions.yml'],
    },
    {
      rule: 'a license is out of the list',
      files: () => withPhoto({ license: 'CC BY-NC 4.0' }),
      problems: [/^photos\.jsonl line 1: license: /],
    },
    {
      rule: 'an author is missing',
      files: () => withPhoto({ author: null }),
      problems: ['photos.jsonl line 1: No author for a license that requires a credit'],
    },
    {
      rule: 'the address of a license is missing',
      files: () => withPhoto({ license_url: null }),
      problems: ['photos.jsonl line 1: No address for the license'],
    },
  ])('fails when $rule', ({ files, problems }) => {
    expect(problemsOf(files())).toEqual(
      problems.map((problem) =>
        typeof problem === 'string' ? problem : expect.stringMatching(problem),
      ),
    );
  });
});
