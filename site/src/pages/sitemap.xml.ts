import type { APIRoute } from 'astro';
import { getIndexablePaths } from '../content/queries';
import { sitemapFileCount, sitemapIndexXml } from '../lib/sitemap';

export const GET: APIRoute = async ({ site }) => {
  const paths = await getIndexablePaths();
  return new Response(sitemapIndexXml(String(site), sitemapFileCount(paths.length)), {
    headers: { 'Content-Type': 'application/xml' },
  });
};
