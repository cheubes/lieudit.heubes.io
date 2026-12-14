/**
 * Writes a variant of the e2e fixtures for the coverage scenarios (AC-SITE-29), in
 * `e2e/.variants/<variant>/published/`:
 *
 * - `one-district`: only the places of the 5th district;
 * - `all-districts`: the fixtures, plus a copy of the Hôtel de la Girafe at the centroid of every
 *   district that has no place.
 *
 * Usage: node e2e/coverage-variants.ts one-district|all-districts
 */
import { cpSync, mkdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

interface Row {
  [key: string]: unknown;
}

const FIXTURES = fileURLToPath(new URL('./fixtures/published/', import.meta.url));
const MODEL_PLACE = 'mh-pa99000001';
const MODEL_SLUG = 'hotel-de-la-girafe-pa99000001';

const variant = process.argv[2];
if (variant !== 'one-district' && variant !== 'all-districts') {
  throw new Error('Usage: node e2e/coverage-variants.ts one-district|all-districts');
}
const target = fileURLToPath(new URL(`./.variants/${variant}/published/`, import.meta.url));

const readLines = (name: string): Row[] =>
  readFileSync(`${FIXTURES}${name}`, 'utf-8')
    .split('\n')
    .filter((line) => line.trim() !== '')
    .map((line) => JSON.parse(line) as Row);
const writeLines = (name: string, rows: Row[]) =>
  writeFileSync(`${target}${name}`, rows.map((row) => `${JSON.stringify(row)}\n`).join(''));

rmSync(target, { recursive: true, force: true });
mkdirSync(target, { recursive: true });
cpSync(FIXTURES, target, { recursive: true });

let places = readLines('places.jsonl');
let facts = readLines('facts.jsonl');
let stories = readLines('stories.jsonl');
const slugs = JSON.parse(readFileSync(`${FIXTURES}slugs.json`, 'utf-8')) as Record<string, string>;

if (variant === 'one-district') {
  places = places.filter((place) => place.district === 'paris-05');
  const kept = new Set(places.map((place) => place.id));
  facts = facts.filter((fact) => kept.has(fact.place_id));
  stories = stories.filter((story) => kept.has(story.place_id));
} else {
  const districts = JSON.parse(readFileSync(`${FIXTURES}districts.json`, 'utf-8')) as {
    id: string;
    number: number;
    centroid: [number, number];
  }[];
  const covered = new Set(places.map((place) => place.district));
  const model = places.find((place) => place.id === MODEL_PLACE);
  const modelFacts = facts.filter((fact) => fact.place_id === MODEL_PLACE);
  const modelStories = stories.filter((story) => story.place_id === MODEL_PLACE);
  for (const district of districts.filter((each) => !covered.has(each.id))) {
    const suffix = `pa990001${String(district.number).padStart(2, '0')}`;
    const id = `mh-${suffix}`;
    const renameFact = (factId: string) => factId.replace(`${MODEL_PLACE}/`, `${id}/`);
    places.push({
      ...model,
      id,
      district: district.id,
      lon: district.centroid[0],
      lat: district.centroid[1],
    });
    facts.push(...modelFacts.map((fact) => ({ ...fact, id: renameFact(String(fact.id)), place_id: id })));
    stories.push(
      ...modelStories.map((story) => ({
        ...story,
        place_id: id,
        sentences: (story.sentences as { text: string; fact_ids: string[] }[]).map((sentence) => ({
          ...sentence,
          fact_ids: sentence.fact_ids.map(renameFact),
        })),
      })),
    );
    slugs[id] = MODEL_SLUG.replace('pa99000001', suffix);
  }
}

writeLines('places.jsonl', places);
writeLines('facts.jsonl', facts);
writeLines('stories.jsonl', stories);
writeFileSync(`${target}slugs.json`, `${JSON.stringify(slugs, null, 2)}\n`);
