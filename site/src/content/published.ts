import { readdir, readFile } from 'node:fs/promises';
import { join, resolve } from 'node:path';
import { z } from 'astro/zod';
import { parse as parseYaml } from 'yaml';
import { PARIS_BOUNDS } from '../lib/geo';
import { PLACE_KINDS } from '../lib/map-data';

export const LANGUAGES = ['fr', 'en'] as const;
export { PLACE_KINDS };
export const FACT_KINDS = [
  'name',
  'former-name',
  'name-origin',
  'construction',
  'author',
  'protection',
  'event',
  'person',
  'namesake',
  'inscription',
  'history',
  'description',
  'demolition',
  'other',
] as const;
export const THEMES = [
  'architecture',
  'people',
  'arts-and-letters',
  'science',
  'politics-and-revolution',
  'war-and-resistance',
  'women',
  'religion',
  'work-and-industry',
  'streets-and-names',
  'vanished',
] as const;
export const SOURCE_IDS = [
  'merimee',
  'paris-plaques',
  'paris-streets',
  'paris-streets-former',
  'paris-districts',
  'wikidata',
] as const;

/** The accepted licenses of the photos; those of `LICENSES_WITHOUT_CREDIT` need no author (ADR-0080). */
const PHOTO_LICENSE = /^(?:CC0|Public domain|CC BY(?:-SA)? \d\.\d(?: [a-z]{2,})?)$/;
export const PUBLIC_DOMAIN = 'Public domain';
const LICENSES_WITHOUT_CREDIT = ['CC0', PUBLIC_DOMAIN];
const MAXIMUM_PHOTO_PIXELS = 960;

const MAXIMUM_TEASER_CHARACTERS = 140;
const BODY_WORDS = { minimum: 40, maximum: 160 };
const MAXIMUM_SLUG_NAME_CHARACTERS = 60;
const PLACE_ID_PREFIX = /^(mh|plaque|street)-/;
const KEBAB_CASE = /^[a-z0-9]+(-[a-z0-9]+)*$/;

const districtIdSchema = z.string().regex(/^paris-(0[1-9]|1\d|20)$/);
const placeIdSchema = z.string().regex(/^(mh|plaque|street)-[a-z0-9]+(-[a-z0-9]+)*$/);
const dateTimeSchema = z.iso.datetime({ offset: true });

export const placeSchema = z.strictObject({
  id: placeIdSchema,
  kind: z.enum(PLACE_KINDS),
  name: z.string().min(1),
  lat: z.number().min(PARIS_BOUNDS.south).max(PARIS_BOUNDS.north),
  lon: z.number().min(PARIS_BOUNDS.west).max(PARIS_BOUNDS.east),
  district: districtIdSchema,
  address: z.string().min(1).nullable(),
  themes: z.array(z.enum(THEMES)),
  sources: z.array(z.enum(SOURCE_IDS)).min(1),
  memorial: z.boolean(),
});

export const factSchema = z.strictObject({
  id: z.string().min(1),
  place_id: placeIdSchema,
  kind: z.enum(FACT_KINDS),
  text: z.string().min(1),
  date: z.string().min(1).nullable(),
  source_id: z.enum(SOURCE_IDS),
  source_record_id: z.string().min(1),
  source_url: z.url(),
  retrieved_at: dateTimeSchema,
});

export const storySchema = z.strictObject({
  place_id: placeIdSchema,
  lang: z.enum(LANGUAGES),
  teaser: z
    .string()
    .min(1)
    .refine((teaser) => [...teaser].length <= MAXIMUM_TEASER_CHARACTERS, {
      message: `More than ${MAXIMUM_TEASER_CHARACTERS} characters`,
    }),
  body: z.string().refine(
    (body) => {
      const words = countWords(body);
      return words >= BODY_WORDS.minimum && words <= BODY_WORDS.maximum;
    },
    { message: `Not ${BODY_WORDS.minimum} to ${BODY_WORDS.maximum} words` },
  ),
  sentences: z
    .array(z.strictObject({ text: z.string().min(1), fact_ids: z.array(z.string().min(1)) }))
    .min(1),
  themes: z.array(z.enum(THEMES)),
  model: z.string().min(1),
  verifier_model: z.string().min(1),
  prompt_version: z.string().regex(/^writer-\d+$/),
  verifier_prompt_version: z.string().regex(/^verifier-\d+$/),
  // Absent from the stories published before ADR-0069.
  memorial_verifier_prompt_version: z.string().regex(/^memorial-verifier-\d+$/).nullable().optional(),
  input_hash: z.string().regex(/^[0-9a-f]{64}$/),
  generated_at: dateTimeSchema,
  status: z.literal('verified'),
  attempts: z.number().int().min(1).max(3),
});

export const districtSchema = z.strictObject({
  id: districtIdSchema,
  number: z.number().int().min(1).max(20),
  name_fr: z.string().min(1),
  name_en: z.string().min(1),
  centroid: z.tuple([z.number(), z.number()]),
});

const slugsSchema = z.record(placeIdSchema, z.string());

export const metaSchema = z.strictObject({
  models: z.array(z.string().min(1)),
  pipeline_version: z.string().min(1),
  places: z.number().int().min(0),
  places_by_district: z.record(districtIdSchema, z.number().int().min(0)),
  places_by_kind: z.record(z.enum(PLACE_KINDS), z.number().int().min(0)),
  prompt_versions: z.array(z.string().min(1)),
  updated_at: z.iso.date(),
});

export const sourceCreditSchema = z.strictObject({
  name: z.string().min(1),
  url: z.url(),
  publisher: z.string().min(1),
  license: z.string().min(1),
  retrieved_on: z.iso.date(),
});

const exclusionsSchema = z.array(
  z.strictObject({
    place_id: placeIdSchema,
    reason: z.string().min(1),
    date: z.iso.date(),
  }),
);

export const photoSchema = z
  .strictObject({
    place_id: placeIdSchema,
    file: z.string().min(1),
    page_url: z.url({ protocol: /^https$/ }),
    author: z.string().min(1).nullable(),
    license: z.string().regex(PHOTO_LICENSE),
    license_url: z.url({ protocol: /^https$/ }).nullable(),
    width: z.number().int().min(1).max(MAXIMUM_PHOTO_PIXELS),
    height: z.number().int().min(1).max(MAXIMUM_PHOTO_PIXELS),
    source_sha1: z.string().min(1),
    copy_sha256: z.string().regex(/^[0-9a-f]{64}$/),
    retrieved_at: dateTimeSchema,
  })
  .refine((photo) => photo.author !== null || LICENSES_WITHOUT_CREDIT.includes(photo.license), {
    message: 'No author for a license that requires a credit',
  })
  .refine((photo) => photo.license_url !== null || photo.license === PUBLIC_DOMAIN, {
    message: 'No address for the license',
  });

const photoExclusionsSchema = z.array(
  z.strictObject({ file: z.string().min(1), reason: z.string().min(1), date: z.iso.date() }),
);

export const publishedPlaceSchema = placeSchema.extend({
  slug: z.string(),
  photo: photoSchema.nullable(),
  facts: z.array(factSchema),
  stories: z.strictObject({ fr: storySchema, en: storySchema }),
});

export type Place = z.infer<typeof placeSchema>;
export type Fact = z.infer<typeof factSchema>;
export type Photo = z.infer<typeof photoSchema>;
export type Story = z.infer<typeof storySchema>;
export type District = z.infer<typeof districtSchema>;
export type PublishedPlace = z.infer<typeof publishedPlaceSchema>;
export type Meta = z.infer<typeof metaSchema>;
export type SourceCredit = z.infer<typeof sourceCreditSchema>;

export interface PublishedFiles {
  places: string;
  facts: string;
  stories: string;
  slugs: string;
  districts: string;
  exclusions: string;
  meta: string;
  attribution: string;
  photos: string;
  photoExclusions: string;
  /** Names of the files of `photos/`. */
  photoFiles: string[];
}

export interface PublishedData {
  places: PublishedPlace[];
  districts: District[];
  meta: Meta;
  sources: SourceCredit[];
}

export class PublishedDataError extends Error {
  readonly problems: string[];

  constructor(problems: string[]) {
    super(`Invalid published data:\n${problems.map((problem) => `- ${problem}`).join('\n')}`);
    this.name = 'PublishedDataError';
    this.problems = problems;
  }
}

/** The directory of the published data, from the directory of the site. */
export function publishedDirectory(site = '.'): string {
  return resolve(site, process.env.LIEUDIT_DATA_DIR ?? '../data/published');
}

export async function readPublishedFiles(directory: string): Promise<PublishedFiles> {
  const read = (name: string) => readFile(join(directory, name), 'utf-8');
  const [places, facts, stories, slugs, districts, exclusions, meta, attribution] =
    await Promise.all([
      read('places.jsonl'),
      read('facts.jsonl'),
      read('stories.jsonl'),
      read('slugs.json'),
      read('districts.json'),
      read('exclusions.yml'),
      read('meta.json'),
      read('ATTRIBUTION.md'),
    ]);
  // Absent from data published without any photo.
  const [photos, photoExclusions, photoFiles] = await Promise.all([
    read('photos.jsonl').catch(emptyWhenMissing('')),
    read('photo-exclusions.yml').catch(emptyWhenMissing('')),
    readdir(join(directory, 'photos')).catch(emptyWhenMissing<string[]>([])),
  ]);
  return {
    places,
    facts,
    stories,
    slugs,
    districts,
    exclusions,
    meta,
    attribution,
    photos,
    photoExclusions,
    photoFiles,
  };
}

function emptyWhenMissing<T>(empty: T): (error: NodeJS.ErrnoException) => T {
  return (error) => {
    if (error.code === 'ENOENT') return empty;
    throw error;
  };
}

/** Validates the published files, rules of data-model.md section 7, and joins them by place. */
export function validatePublishedData(files: PublishedFiles): PublishedData {
  const problems: string[] = [];
  const places = parseLines('places.jsonl', files.places, placeSchema, problems);
  const facts = parseLines('facts.jsonl', files.facts, factSchema, problems);
  const stories = parseLines('stories.jsonl', files.stories, storySchema, problems);
  const slugs = parseDocument('slugs.json', files.slugs, JSON.parse, slugsSchema, problems) ?? {};
  const districts =
    parseDocument('districts.json', files.districts, JSON.parse, z.array(districtSchema), problems) ??
    [];
  const exclusions =
    parseDocument(
      'exclusions.yml',
      files.exclusions,
      (text) => parseYaml(text) ?? [],
      exclusionsSchema,
      problems,
    ) ?? [];
  const meta = parseDocument('meta.json', files.meta, JSON.parse, metaSchema, problems);
  const sources = parseAttribution(files.attribution, problems);

  const photos = parseLines('photos.jsonl', files.photos, photoSchema, problems);
  const photoExclusions =
    parseDocument(
      'photo-exclusions.yml',
      files.photoExclusions,
      (text) => parseYaml(text) ?? [],
      photoExclusionsSchema,
      problems,
    ) ?? [];

  const report = (problem: string) => problems.push(problem);
  reportDuplicates('places.jsonl', 'place', places.map((place) => place.id), report);
  reportDuplicates('facts.jsonl', 'fact', facts.map((fact) => fact.id), report);
  reportDuplicates('stories.jsonl', 'story', stories.map((story) => `${story.place_id} ${story.lang}`), report);
  reportDuplicates('districts.json', 'district', districts.map((district) => district.id), report);
  reportDuplicates('slugs.json', 'slug', Object.values(slugs), report);

  // A place already reported as invalid does not make its facts and stories orphans as well.
  const placeIds = listedIds(files.places);
  const districtIds = new Set(districts.map((district) => district.id));
  const excludedIds = new Set(exclusions.map((exclusion) => exclusion.place_id));
  const factsByPlace = groupBy(facts, (fact) => fact.place_id);
  const storiesByPlace = groupBy(stories, (story) => story.place_id);

  for (const fact of facts) {
    if (!placeIds.has(fact.place_id)) report(`facts.jsonl: ${fact.id}: belongs to no published place`);
  }
  for (const story of stories) {
    if (!placeIds.has(story.place_id)) {
      report(`stories.jsonl: ${story.place_id} ${story.lang}: belongs to no published place`);
    }
  }

  reportDuplicates('photos.jsonl', 'photo', photos.map((photo) => photo.place_id), report);
  const photosByPlace = new Map(photos.map((photo) => [photo.place_id, photo]));
  const photoFiles = new Set(files.photoFiles);
  const monumentIds = new Set(
    places.filter((place) => place.kind === 'monument').map((place) => place.id),
  );
  // Commons takes an underscore for a space.
  const excludedPhotos = new Set(photoExclusions.map(({ file }) => file.replaceAll('_', ' ').trim()));
  for (const { place_id: placeId, file } of photos) {
    const reportPhoto = (problem: string) => report(`photos.jsonl: ${placeId}: ${problem}`);
    if (!monumentIds.has(placeId)) reportPhoto('belongs to no published monument');
    if (!photoFiles.has(`${placeId}.webp`)) reportPhoto('no file in photos/');
    if (excludedPhotos.has(file)) reportPhoto('excluded in photo-exclusions.yml');
  }
  // A photo already reported as invalid has its record.
  const photoIds = listedIds(files.photos, 'place_id');
  for (const name of files.photoFiles) {
    if (!photoIds.has(name.replace(/\.webp$/, ''))) report(`photos/${name}: no record in photos.jsonl`);
  }

  const publishedPlaces: PublishedPlace[] = [];
  for (const place of places) {
    const placeProblems: string[] = [];
    const reportPlace = (problem: string) => placeProblems.push(`${place.id}: ${problem}`);
    if (!districtIds.has(place.district)) reportPlace(`unknown district ${place.district}`);
    if (excludedIds.has(place.id)) reportPlace('excluded in exclusions.yml');

    const slug = slugs[place.id];
    if (slug === undefined) reportPlace('no slug in slugs.json');
    else if (!isSlugOf(slug, place.id)) reportPlace(`slug ${slug} does not match its format`);

    const placeFacts = factsByPlace.get(place.id) ?? [];
    if (!placeFacts.some((fact) => fact.kind !== 'name')) reportPlace('no fact other than its name');
    const factIds = new Set(placeFacts.map((fact) => fact.id));

    const placeStories = storiesByPlace.get(place.id) ?? [];
    const french = placeStories.find((story) => story.lang === 'fr');
    const english = placeStories.find((story) => story.lang === 'en');
    for (const language of LANGUAGES) {
      if (!placeStories.some((story) => story.lang === language)) reportPlace(`no ${language} story`);
    }
    for (const story of placeStories) {
      for (const factId of story.sentences.flatMap((sentence) => sentence.fact_ids)) {
        if (!factIds.has(factId)) reportPlace(`${story.lang} story cites unknown fact ${factId}`);
      }
    }

    problems.push(...placeProblems);
    if (placeProblems.length === 0 && slug !== undefined && french && english) {
      publishedPlaces.push({
        ...place,
        address: place.address && withFrenchSpaces(place.address),
        slug,
        photo: photosByPlace.get(place.id) ?? null,
        facts: placeFacts.map((fact) => ({ ...fact, text: withFrenchSpaces(fact.text) })),
        stories: { fr: withFrenchStorySpaces(french), en: english },
      });
    }
  }

  if (problems.length > 0 || meta === undefined) throw new PublishedDataError(problems);
  return { places: publishedPlaces, districts, meta, sources };
}

/**
 * A no-break space instead of the space before ":", ";", "!" and "?", which the addresses, the
 * facts and the French stories leave out (ADR-0054). Addresses and facts are in French in both
 * languages.
 */
export function withFrenchSpaces(text: string): string {
  return text.replace(/ (?=[:;!?])/g, '\u00a0');
}

function withFrenchStorySpaces(story: Story): Story {
  return {
    ...story,
    teaser: withFrenchSpaces(story.teaser),
    body: withFrenchSpaces(story.body),
    sentences: story.sentences.map((sentence) => ({
      ...sentence,
      text: withFrenchSpaces(sentence.text),
    })),
  };
}

const ATTRIBUTION_ROW = /^\| \[(.+)\]\((\S+)\) \| (.+) \| (.+) \| (\S+) \|$/;

/** The rows of the sources table of `ATTRIBUTION.md`, as `lieudit export` writes it. */
function parseAttribution(text: string, problems: string[]): SourceCredit[] {
  const sources: SourceCredit[] = [];
  for (const [index, line] of text.split('\n').entries()) {
    const match = ATTRIBUTION_ROW.exec(line);
    if (!match) continue;
    const [, name, url, publisher, license, retrieved_on] = match;
    const result = sourceCreditSchema.safeParse({ name, url, publisher, license, retrieved_on });
    if (result.success) sources.push(result.data);
    for (const issue of result.error?.issues ?? []) {
      problems.push(`ATTRIBUTION.md line ${index + 1}: ${issue.path.join('.')}: ${issue.message}`);
    }
  }
  if (sources.length === 0) problems.push('ATTRIBUTION.md: no source in its table');
  return sources;
}

/** Counted like the pipeline's checks: whitespace-separated tokens holding a letter or a digit. */
export function countWords(text: string): number {
  return text.split(/\s+/).filter((word) => /[\p{L}\p{N}]/u.test(word)).length;
}

function isSlugOf(slug: string, placeId: string): boolean {
  const identifier = placeId.replace(PLACE_ID_PREFIX, '');
  if (!KEBAB_CASE.test(slug)) return false;
  if (slug === identifier) return true;
  const name = slug.slice(0, -identifier.length - 1);
  return slug.endsWith(`-${identifier}`) && name.length <= MAXIMUM_SLUG_NAME_CHARACTERS;
}

function parseLines<T>(
  fileName: string,
  text: string,
  schema: z.ZodType<T>,
  problems: string[],
): T[] {
  const rows: T[] = [];
  text.split('\n').forEach((line, index) => {
    if (line.trim() === '') return;
    const row = parseDocument(`${fileName} line ${index + 1}`, line, JSON.parse, schema, problems);
    if (row !== undefined) rows.push(row);
  });
  return rows;
}

function parseDocument<T>(
  location: string,
  text: string,
  parse: (text: string) => unknown,
  schema: z.ZodType<T>,
  problems: string[],
): T | undefined {
  let value: unknown;
  try {
    value = parse(text);
  } catch (error) {
    problems.push(`${location}: ${error instanceof Error ? error.message : String(error)}`);
    return undefined;
  }
  const result = schema.safeParse(value);
  if (result.success) return result.data;
  for (const issue of result.error.issues) {
    const path = issue.path.length > 0 ? `${issue.path.join('.')}: ` : '';
    problems.push(`${location}: ${path}${issue.message}`);
  }
  return undefined;
}

function reportDuplicates(
  fileName: string,
  label: string,
  values: string[],
  report: (problem: string) => void,
): void {
  const seen = new Set<string>();
  for (const value of values) {
    if (seen.has(value)) report(`${fileName}: duplicated ${label} ${value}`);
    seen.add(value);
  }
}

function listedIds(text: string, field = 'id'): Set<string> {
  const ids = new Set<string>();
  for (const line of text.split('\n')) {
    try {
      const row: unknown = JSON.parse(line);
      const id: unknown = typeof row === 'object' && row !== null ? Reflect.get(row, field) : undefined;
      if (typeof id === 'string') ids.add(id);
    } catch {
      continue;
    }
  }
  return ids;
}

function groupBy<T>(items: T[], key: (item: T) => string): Map<string, T[]> {
  const groups = new Map<string, T[]>();
  for (const item of items) {
    const group = groups.get(key(item));
    if (group) group.push(item);
    else groups.set(key(item), [item]);
  }
  return groups;
}
