# Lieu-dit

The hidden stories of the places of Paris, told from public sources: who lived behind a facade, what a street used to be called, what a plaque commemorates. Each story is written by an AI model from open data facts only, cites them sentence by sentence, and is checked against them before publication.

A "lieu-dit" is a named place, and also, read as two words, "what the place says".

## Project status

In development. The specifications in `specs/` are approved, and the pipeline goes from the sources to the publication of a verified district, and the 6,441 places of the 20 districts are verified and published. The site loads and validates the published data, builds the place, district, About and legal notice pages with their SEO tags and sitemap, its home page has the map of Paris, "Around me" and the address search, its place pages have their historical maps, and a photo for 612 of the 707 monuments, and it installs as a PWA that reads offline what was already visited. The site is live on [lieudit.heubes.io](https://lieudit.heubes.io/). Its audience is measured in aggregate, without cookie (step 17 of the [implementation plan](specs/implementation-plan.md)).

## How it works

- **Pipeline** (`pipeline/`, Python): downloads open datasets (historic monuments, commemorative plaques, current and former street names of Paris, Wikidata), builds places and facts, has one story per place written in French and English by Claude agents, from a Claude Code conversation, has every sentence checked against its facts by code and by a second agent, and the tone of memorial stories by a third, and publishes the result to `data/published/`, one district at a time, once the maintainer has settled the stories an agent doubts.
- **Site** (`site/`, Astro): a static, bilingual site built from `data/published/`, with a map of Paris, an "Around me" mode, one page per place with its sources and historical maps, installable as a PWA and readable offline.

The site never calls an AI model: everything it shows was written and verified beforehand, and is versioned in this repository.

## Repository layout

- `specs/`: design specifications, the source of truth for every implementation decision, and the architecture decision records (`specs/adr/`).
- `specs/implementation-plan.md`: build order and progress.
- `pipeline/`, `site/`: the two parts.
- `scripts/check.sh`: every check of the continuous integration, run locally.
- `data/published/`: published places, facts and stories. `data/eval/`: the places used to compare the versions of the prompts.
- `CLAUDE.md`: working rules for AI-assisted development. `.claude/`: the agents that write and verify the stories, and the skill that runs them.

## Development

Requires [uv](https://docs.astral.sh/uv/) 0.13 and Node.js 24 or later. uv installs Python itself. The checks also use `lychee` and `gitleaks` when they are installed.

```sh
scripts/check.sh                              # every check
cd pipeline && uv run lieudit fetch           # download the sources (130 MB, about 5 minutes)
uv run lieudit build                          # build the places and the facts (a few seconds)
cd site && npm ci && npm run dev              # site on http://localhost:4321
```

## Audience measurement

The site counts its page views and a few events with [GoatCounter](https://www.goatcounter.com/), without loading its script (ADR-0073). The deployed build takes the endpoint, `https://<code>.goatcounter.com/count`, from the repository variable `ANALYTICS_ENDPOINT`: without it, nothing is measured. The settings of the GoatCounter site (AC-SITE-27):

- Data retention: 760 days.
- Dashboard: private, no shared access, no other site, no import.
- Data collected: referrer, screen size, country, sessions. Not collected: User-Agent (browser and system), region, language.

## Licenses

- Code and stories: [CC0 1.0 Universal](LICENSE).
- Places, facts and districts in `data/published/`: ODbL 1.0, since they derive from datasets of the Ville de Paris under ODbL. See `data/published/LICENSE-DATA.md` and `data/published/ATTRIBUTION.md`.
- Photos of the monuments: Wikimedia Commons, each under its own license, with its author, in `data/published/photos.jsonl`.
- Map layers: IGN, under their own license, credited on the map.
- Fonts: Fraunces and Public Sans, SIL Open Font License 1.1 (`site/public/fonts/`). Icons: Lucide, ISC License (`site/src/icons/LICENSE`).
