# District page

Status: approved

## Goal

List every published place of one district, so that each place is reachable by a link, without JavaScript, by readers and search engines, and give the planner an overview of a district before walking it.

## Content and structure

1. Shared header and footer.
2. Breadcrumb: "Paris" (home) › district.
3. Title (`h1`): "{n}e arrondissement" / "{n}th arrondissement" (with the right ordinal: "1er", "1st", "2nd", "3rd").
4. Count by kind: "120 lieux : 40 monuments, 50 plaques, 30 rues" / "120 places: 40 monuments, 50 plaques, 30 streets".
5. Link "Voir sur la carte" / "See on the map", to the home page centered on the district (`/#district=paris-05`).
6. Places grouped by kind, in the order of `data-model.md`, each group with an `h2` and its places as place cards sorted by name (French collation, case and accent insensitive, `Intl.Collator`).

## States

- A district without any published place is still generated, with "Aucun lieu publié pour l'instant." / "No place published yet." The page is `noindex` and absent from the sitemap (FS-SITE-10).

## Responsive

One column on mobile, two columns of cards from 640 px, three from 1024 px.
