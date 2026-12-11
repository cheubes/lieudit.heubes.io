# 404 page

Status: approved

GitHub Pages serves one `404.html` for every unknown URL, whatever its language. The page is therefore in French only, with one English line.

## Content

1. Shared header (without language selector) and footer.
2. Title: "Ce lieu n'existe pas (ou plus)." Text: "L'adresse demandée ne mène à aucune page. Les lieux de Paris restent à portée de carte." Link "Retour à la carte" to `/`.
3. English line: "This page does not exist. Back to the map" linking to `/en/`.

## Rules

- `noindex`, no canonical, no `hreflang`, no Open Graph, absent from the sitemap.
- No JavaScript besides the service worker registration.
