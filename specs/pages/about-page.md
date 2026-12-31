# "About" page

Status: approved

## Goal

Explain how the stories are made, what they rest on and what they do not do, credit every source, and state what the site does with the reader's data. Content in `site/src/content/pages/about.fr.md` and `about.en.md`, Markdown.

## Sections

1. **What Lieu-dit is**: the stories of places of Paris, written from public data, and the meaning of the name: a "lieu-dit" is a named place, and "le lieu dit" is what the place says. One paragraph. Then the districts covered, from the published data, while some are missing (FS-SITE-10).
2. **How the stories are written** (anchor `#method`, target of the `AiNote` link):
   - each story is written by an AI model from the facts listed under it, and only from them; the model is not named (ADR-0042);
   - each sentence cites its facts; an automatic check, then a second model, verify every sentence against them; a story that fails three times is not published;
   - the stories of memorial places are also checked by a third model, against the rules of their tone; a person reads only the stories that a model doubts, before they are published;
   - errors remain possible: the facts under each story are the reference, and "Report an error" is the way to fix them.
3. **Sources**: the table of `ATTRIBUTION.md` (name, publisher, license, link, retrieval date), generated at build time from `data/published/ATTRIBUTION.md`, plus the IGN map layers. It includes Wikimedia Commons for the photos, whose license is "propre à chaque photo" / "specific to each photo". `ATTRIBUTION.md` is in French: the English page gives the English name of each source (`sources.<source id>` in `src/i18n/`) followed by its official French title in parentheses, marked `lang="fr"`, and the publishers and licenses in English (`src/i18n/sources.ts`); a text without its English fails the build. The table is a region named "Tableau des sources" / "Table of the sources", reachable with the keyboard, which scrolls sideways when the screen is narrower than the table (AC-SITE-38).
4. **Licenses**: code and stories under CC0 1.0, places and facts under ODbL 1.0 (with the reason), map layers under their IGN license, each photo under its own, written under it with its author (ADR-0080). Link to the repository and to `data/published/`.
5. **Privacy**: no cookie, no advertising; the position stays on the device; the view of the map is kept in the tab, without the position (ADR-0078); the address search and the map tiles go to the IGN Géoplateforme (`data.geopf.fr`), which receives the text typed and the map area displayed (FS-SITE-7); the places around the reader are loaded from the site's host by squares of about 800 × 600 m (ADR-0015), and the map centered on them from the IGN: these requests tell the area the reader is in, not their coordinates. Once audience measurement is enabled: what is measured and what is not, why, the service (GoatCounter, servers in the EU) and its host, sent by the site's own code without any script of the service, the retention of 25 months, and the control "Ne pas compter mes visites sur ce navigateur" / "Don't count my visits on this browser", a switch showing its current state (FS-SITE-9).
6. **Report an error or ask for a removal**: the issue form, and the removal policy of FS-CONTENT-5, photos included (FS-CONTENT-8). GitHub is the only contact (ADR-0052).
7. **Legal notice**: a link to the legal notice page.
8. **Credits**: fonts (Fraunces, Public Sans, SIL OFL), icons (Lucide, ISC), map library (MapLibre GL JS, BSD-3-Clause).

## Rules

- The Markdown files are written by hand, in both languages, with the same sections. The line of the districts covered (section 1) and the sources table (section 3) are the only generated parts: the Markdown marks their place with the comments `<!-- districts-covered -->` and `<!-- sources-table -->`.
- External links open in a new tab, announced to screen readers.
