import { defineConfig } from 'astro/config';

export default defineConfig({
  site: 'https://lieudit.heubes.io',
  output: 'static',
  trailingSlash: 'always',
  i18n: {
    defaultLocale: 'fr',
    locales: ['fr', 'en'],
    routing: { prefixDefaultLocale: false },
  },
});
