import { resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { defineCollection } from 'astro:content';
import { glob, type Loader } from 'astro/loaders';
import {
  districtSchema,
  metaSchema,
  publishedPlaceSchema,
  sourceCreditSchema,
  readPublishedFiles,
  validatePublishedData,
  type PublishedData,
} from './content/published';

const DEFAULT_DATA_DIRECTORY = '../data/published';

let publishedData: Promise<PublishedData> | undefined;

function loadPublishedData(root: URL): Promise<PublishedData> {
  const directory = resolve(
    fileURLToPath(root),
    process.env.LIEUDIT_DATA_DIR ?? DEFAULT_DATA_DIRECTORY,
  );
  publishedData ??= readPublishedFiles(directory).then(validatePublishedData);
  return publishedData;
}

function publishedLoader(
  name: string,
  entries: (data: PublishedData) => { id: string; data: Record<string, unknown> }[],
): Loader {
  return {
    name,
    load: async ({ config, store, parseData }) => {
      const data = await loadPublishedData(config.root);
      store.clear();
      for (const entry of entries(data)) {
        store.set({ id: entry.id, data: await parseData(entry) });
      }
    },
  };
}

const places = defineCollection({
  loader: publishedLoader('published-places', (data) =>
    data.places.map((place) => ({ id: place.id, data: place })),
  ),
  schema: publishedPlaceSchema,
});

const districts = defineCollection({
  loader: publishedLoader('published-districts', (data) =>
    data.districts.map((district) => ({ id: district.id, data: district })),
  ),
  schema: districtSchema,
});

const meta = defineCollection({
  loader: publishedLoader('published-meta', (data) => [{ id: 'meta', data: data.meta }]),
  schema: metaSchema,
});

const sources = defineCollection({
  loader: publishedLoader('published-sources', (data) =>
    // The ID keeps the order of the table of ATTRIBUTION.md.
    data.sources.map((source, index) => ({ id: String(index).padStart(3, '0'), data: source })),
  ),
  schema: sourceCreditSchema,
});

const pages = defineCollection({
  loader: glob({
    pattern: '*.md',
    base: './src/content/pages',
    generateId: ({ entry }) => entry.replace(/\.md$/, ''),
  }),
});

export const collections = { places, districts, meta, sources, pages };
