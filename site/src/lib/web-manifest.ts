import { localizePath, translate, type Language } from '../i18n';

/** `--color-bg` of `style-guide.md`. */
const BACKGROUND_COLOR = '#f7f3ea';

/** The web app manifest of a language (technical-specifications.md, "Web app manifest"). */
export function webManifest(language: Language): Response {
  const start = localizePath(language, '/');
  const manifest = {
    name: translate(language, 'site.name'),
    short_name: translate(language, 'site.name'),
    description: translate(language, 'home.introduction'),
    lang: language,
    start_url: start,
    scope: start,
    display: 'standalone',
    background_color: BACKGROUND_COLOR,
    theme_color: BACKGROUND_COLOR,
    icons: [
      { src: '/icons/icon-192.png', sizes: '192x192', type: 'image/png' },
      { src: '/icons/icon-512.png', sizes: '512x512', type: 'image/png' },
      {
        src: '/icons/icon-maskable-512.png',
        sizes: '512x512',
        type: 'image/png',
        purpose: 'maskable',
      },
    ],
  };
  return new Response(JSON.stringify(manifest), {
    headers: { 'content-type': 'application/manifest+json' },
  });
}
