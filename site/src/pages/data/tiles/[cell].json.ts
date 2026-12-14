import type { APIRoute, GetStaticPaths } from 'astro';
import { getTiles } from '../../../content/queries';
import type { PlaceSummary } from '../../../lib/map-data';

export const getStaticPaths = (async () =>
  [...(await getTiles())].map(([cell, places]) => ({
    params: { cell },
    props: { places },
  }))) satisfies GetStaticPaths;

export const GET: APIRoute<{ places: PlaceSummary[] }> = ({ props }) => Response.json(props.places);
