# Lieu-dit

The hidden stories of the places of Paris, told from public sources: who lived behind a facade, what a street used to be called, what a plaque commemorates. Each story is written by an AI model from open data facts only, cites them sentence by sentence, and is checked against them before publication.

A "lieu-dit" is a named place, and also, read as two words, "what the place says".

## Project status

Specified, not built yet. The design is in `specs/`, as drafts awaiting the proof of concept and approval (step 1 and 2 of the [implementation plan](specs/implementation-plan.md)).

## How it works

- **Pipeline** (`pipeline/`, Python): downloads open datasets (historic monuments, commemorative plaques, current and former street names of Paris, Wikidata), builds places and facts, writes one story per place in French and English with Claude, checks every sentence against its facts, and publishes the result to `data/published/` after a human review of a sample.
- **Site** (`site/`, Astro): a static, bilingual site built from `data/published/`, with a map of Paris, an "Around me" mode, one page per place with its sources and historical maps, installable as a PWA and readable offline.

The site never calls an AI model: everything it shows was written and verified beforehand, and is versioned in this repository.

## Repository layout

- `specs/`: design specifications, the source of truth for every implementation decision, and the architecture decision records (`specs/adr/`).
- `specs/implementation-plan.md`: build order and progress.
- `pipeline/`, `site/`: the two parts (not created yet).
- `data/published/`: published places, facts and stories.
- `CLAUDE.md`: working rules for AI-assisted development.

## Licenses

- Code and stories: [CC0 1.0 Universal](LICENSE).
- Places, facts and districts in `data/published/`: ODbL 1.0, since they derive from datasets of the Ville de Paris under ODbL. See `data/published/LICENSE-DATA.md` and `data/published/ATTRIBUTION.md`.
- Map layers: IGN, under their own license, credited on the map.
