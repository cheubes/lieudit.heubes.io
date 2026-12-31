import { readFile } from 'node:fs/promises';
import { basename, join } from 'node:path';
import type { APIRoute, GetStaticPaths } from 'astro';
import { publishedDirectory } from '../../content/published';
import { getPlaces } from '../../content/queries';
import { photoPath } from '../../lib/photos';

export const getStaticPaths: GetStaticPaths = async () =>
  (await getPlaces()).flatMap(({ photo }) =>
    photo
      ? [{ params: { name: basename(photoPath(photo), '.webp') }, props: { placeId: photo.place_id } }]
      : [],
  );

export const GET: APIRoute = async ({ props }) => {
  const copy = await readFile(join(publishedDirectory(), 'photos', `${props.placeId}.webp`));
  return new Response(new Uint8Array(copy), { headers: { 'content-type': 'image/webp' } });
};
