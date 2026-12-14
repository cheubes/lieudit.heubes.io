import { satteri } from '@astrojs/markdown-satteri';
import { defineConfig } from 'astro/config';
import { EXTERNAL_LINK_NOTE_ID, isExternalHref } from './src/lib/external-links.ts';

/** Links to other sites open in a new tab, and say so to screen readers (technical-specifications.md, section 11). */
const externalLinks = {
  name: 'external-links',
  element: {
    filter: ['a'],
    visit(node, context) {
      const href = node.properties?.href;
      if (typeof href !== 'string' || !isExternalHref(href)) return;
      context.setProperty(node, 'target', '_blank');
      context.setProperty(node, 'rel', 'noopener');
      context.setProperty(node, 'ariaDescribedBy', EXTERNAL_LINK_NOTE_ID);
    },
  },
};

export default defineConfig({
  site: 'https://lieudit.heubes.io',
  output: 'static',
  // The end-to-end tests build variants of the fixtures, each in its own directory.
  outDir: process.env.LIEUDIT_OUT_DIR ?? './dist',
  trailingSlash: 'always',
  i18n: {
    defaultLocale: 'fr',
    locales: ['fr', 'en'],
    routing: { prefixDefaultLocale: false },
  },
  markdown: {
    // Smart punctuation would turn the straight quotation marks of the texts into curly ones.
    processor: satteri({ hastPlugins: [externalLinks], features: { smartPunctuation: false } }),
  },
});
