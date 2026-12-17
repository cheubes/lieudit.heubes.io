import type { APIRoute, GetStaticPaths } from 'astro';
import { getIndexablePaths, getLastModified } from '../content/queries';
import { sitemapFileCount, sitemapFilePaths, sitemapXml } from '../lib/sitemap';

export const getStaticPaths = (async () => {
  const count = sitemapFileCount((await getIndexablePaths()).length);
  return Array.from({ length: count }, (_, index) => ({ params: { number: String(index + 1) } }));
}) satisfies GetStaticPaths;

export const GET: APIRoute = async ({ params, site }) => {
  const paths = sitemapFilePaths(await getIndexablePaths(), Number(params.number));
  return new Response(sitemapXml(String(site), paths, await getLastModified()), {
    headers: { 'Content-Type': 'application/xml' },
  });
};
