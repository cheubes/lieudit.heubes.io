import type { APIRoute } from 'astro';
import { getDistrictSummaries } from '../../content/queries';

export const GET: APIRoute = async () => Response.json(await getDistrictSummaries());
