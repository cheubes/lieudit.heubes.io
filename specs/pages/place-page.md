# Place page

Status: approved

## Goal

Tell the story of one place, show exactly what it rests on, and lead to the next place. It is the page most readers land on from a search engine: complete without JavaScript (AC-SITE-21), fast (AC-SITE-22), with one clear answer above the fold.

## Content and structure

1. Shared header and footer.
2. Breadcrumb: "Paris" (home) › district (district page). On the same line when there is room, under it otherwise, "Retour à la carte" / "Back to the map" (ADR-0078): to the view the reader left (`/#map`), or, without one or without JavaScript, to the map on the place (`/#place=<lat>,<lon>`).
3. Kind badge, then the place name (`h1`), then the address.
4. Teaser, in Fraunces (`style-guide.md`).
5. Photo of the place with its credit (`PlacePhoto`), for a monument that has one (FS-CONTENT-8, AC-SITE-50). Otherwise the story follows the teaser, without any frame or message.
6. Story body.
7. Theme badges, if any.
8. Automatic writing note (`AiNote`, FS-CONTENT-4).
9. "Hier et aujourd'hui" / "Then and now" (`h2`): the map centered on the place with the historical layer control (FS-SITE-5). The page scrolls over it: the map takes Ctrl or ⌘ with the wheel, or two fingers (ADR-0056, AC-SITE-32). Loaded when it comes into view; without JavaScript, a text says the map needs JavaScript ("La carte a besoin de JavaScript." / "The map needs JavaScript.") and links to the place on the home page map (`/#place=<lat>,<lon>`, `pages/home-page.md`).
10. "À proximité" / "Nearby" (`h2`): the five nearest places, as place cards with their distance.
11. "Sources" (`h2`): the facts list (`FactList`), ordered by fact kind in the order of `data-model.md`, then by source order. Each fact shows its kind, its text and its source link. It comes after the nearby places, as a compact reference: the story and the next places come first.
12. "Signaler une erreur" / "Report an error" link (`flag` icon), to the GitHub issue form `story-error.yml` prefilled with the place ID, the language and the page URL (FS-CONTENT-5).
13. "Données mises à jour le {date}" / "Data updated on {date}", from `meta.json`.

## Rules

- The facts are displayed as published, in French on both language versions; on English pages, the fact kind labels are in English and a line under the "Sources" heading says "Sources are quoted in French, as published." 
- The story is rendered as plain paragraphs: no Markdown, no HTML from the data.
- The alternative text of the photo is "Vue de : {name}" / "View of: {name}": nothing describes what each photo shows.
- Source links open in a new tab and say so to screen readers (see "Accessibility" in `technical-specifications.md`).

## States

- **Map unreachable**: the "Then and now" section shows "La carte ne peut pas s'afficher." / "The map cannot be displayed." The rest of the page is unaffected.
- **Offline, page cached**: full page from the cache, with its photo unless 300 others were seen since, offline notice in the header; the map shows the tiles already cached.

## Responsive

One column, 720 px at most. From 1024 px, the map of "Then and now" spans the column width at a 3:2 ratio; on mobile, 4:3.
