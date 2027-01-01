# Technical specifications

Status: approved. Implements [functional-specifications.md](functional-specifications.md), with the entities of [data-model.md](data-model.md) and the LLM contract of [writing-and-verification.md](writing-and-verification.md).

## 1. Stack

One repository, two parts (ADR-0005): a Python pipeline that runs on the maintainer's machine, and a static site built in CI.

### Pipeline

| Concern | Choice |
|---|---|
| Language | Python 3.14 (`requires-python = ">=3.14"`, pinned by `pipeline/.python-version`) |
| Project and environment management | uv, installed with Homebrew. uv installs Python itself |
| Build backend | `uv_build` |
| HTTP client | `httpx2` (sync) |
| Work database and spatial operations | `duckdb`, with its `spatial` extension |
| Data models | `pydantic` v2 |
| LLM | None in the pipeline: agents of a Claude Code conversation, through files (ADR-0032) |
| Exclusions file | `pyyaml` |
| Photos | `pillow`: reduction and WebP compression (ADR-0080) |
| CLI | `argparse` (standard library) |
| Tests | `pytest`, `httpx2.MockTransport`, synthetic agent outputs (`tests/fixtures/`) |
| Lint and format | `ruff` |
| Type checking | `mypy`, strict mode, with the pydantic plugin |

Runtime dependencies: `httpx2`, `duckdb`, `pydantic`, `pyyaml`, `pillow`. Development dependencies (`dev` group, PEP 735): `pytest`, `coverage`, `ruff`, `mypy`, `types-pyyaml`.

### Site

| Concern | Choice |
|---|---|
| Site generation | Astro, pure static output (`output: 'static'`), no server adapter |
| Language | TypeScript, strict mode, `noUncheckedIndexedAccess` |
| CSS | Native CSS with custom properties, tokens declared once in `src/styles/tokens.css` (`style-guide.md`). Scoped styles of Astro components. No UI framework, no Tailwind |
| Map | MapLibre GL JS (ADR-0012), loaded only on the home and place pages |
| Service worker | Hand-written in TypeScript, bundled with esbuild after `astro build` (ADR-0016) |
| Fonts | Fraunces and Public Sans, `woff2` files hosted by the site with their license (SIL OFL), `font-display: swap` (`style-guide.md`) |
| Icons | Lucide SVG files copied one by one into `src/icons/`, with their license (ISC), rendered by `Icon.astro`. No icon package |
| Markdown | `@astrojs/markdown-satteri` for the "About" pages, with a small plugin declared in `astro.config.mjs` that opens external links in a new tab (section 11, "External links") |
| Content validation | Zod schemas, imported from `astro/zod` (Zod is provided by Astro), and `yaml` for `exclusions.yml` (ADR-0040) |
| Tests | Vitest (unit), Playwright with Chromium, desktop and emulated phone (end to end) |

npm dependencies, exact versions, `package-lock.json` committed:

| Package | Type | Role |
|---|---|---|
| `astro` | dependency | Site generation |
| `@astrojs/markdown-satteri` | dependency | Markdown plugins (same version as the one `astro` requires) |
| `maplibre-gl` | dependency | Map rendering |
| `yaml` | dependency | Reading of `exclusions.yml` by the content validation (ADR-0040) |
| `typescript` | dev | Typing |
| `@astrojs/check` | dev | Type checking of `.astro` and `.ts` files |
| `esbuild` | dev | Service worker bundle |
| `vitest` | dev | Unit tests |
| `@playwright/test` | dev | End-to-end tests |
| `@types/node` | dev | Types of the build scripts, major version aligned with the minimum Node version |

Versions: the latest stable version of each package at the "Repository scaffold" step, provided they are compatible with each other. Any other dependency is discussed first, recorded in an ADR and listed here.

### Not used

- No backend, no database at runtime, no serverless function.
- No LLM call from the site (ADR-0004).
- No cookie, no advertising, no tag manager. The only external hosts at runtime are the IGN Géoplateforme (ADR-0011) and, after step 17 of the plan, the audience measurement service (section 10, ADR-0073).
- No UI framework.

## 2. Repository layout

```
.claude/
    agents/
        story-writer.md       # writer agent: model, tools Read and Write only
        story-verifier.md     # verifier agent: same limits
    skills/write-stories/SKILL.md  # loop of a data run (writing-and-verification.md, section 10)
.github/
    dependabot.yml
    ISSUE_TEMPLATE/
        story-error.yml       # "Report an error" form, prefilled from place pages
        bug-report.yml
        config.yml
    pull_request_template.md
    workflows/
        ci.yml
.gitignore                    # data/raw/, data/work/, site/dist/, node_modules/, .venv/
.gitleaks.toml                # the two exceptions of the secret scan (ADR-0038, ADR-0071)
CLAUDE.md
LICENSE                       # CC0 1.0, code and stories (ADR-0009)
README.md
scripts/
    check.sh                  # every local check, in the order of CI, plus live tests
    check_traceability.py
specs/
    functional-specifications.md
    data-model.md
    writing-and-verification.md
    technical-specifications.md
    style-guide.md
    implementation-plan.md
    pages/
    adr/
data/
    raw/                      # downloads and manifest (not committed)
    work/                     # lieudit.duckdb, runs/, reviews/, eval/ (not committed)
    published/                # committed, input of the site (data-model.md, section 3)
    eval/                     # committed, evaluation set, annotations, reviews, results and reports
pipeline/
    pyproject.toml
    uv.lock
    .python-version
    src/lieudit_pipeline/
        __init__.py
        __main__.py           # python -m lieudit_pipeline
        cli.py                # fetch, build, write, review, export, photos, stats, eval
        config.py             # paths, thresholds, models, tokens per story, prompt versions, user agent, database lock wait
        models.py             # pydantic models: Source, Place, Fact, Story, District, PlaceSummary
        db.py                 # work database schema and access
        fetch.py              # downloads and manifest
        sources/
            base.py           # adapter protocol, saving of a response
            opendatasoft.py   # shared adapter of the Ville de Paris datasets
            merimee.py
            paris_plaques.py
            paris_streets.py  # current and former names
            paris_districts.py
            wikidata.py
            wikidata.sparql
            commons.py        # image names on Wikidata, credits and images on Wikimedia Commons (ADR-0080)
        exclusions.py         # places left out (data/published/exclusions.yml)
        corrections.py        # names corrected by hand (data/published/corrections.yml)
        build/
            places.py         # the whole build, in order
            normalize.py      # source records to places and facts
            templates.py      # French templates of structured facts
            sentences.py      # sentence splitting of free text
            text.py           # normalization and comparison of texts
            resolve.py        # former names and Wikidata facts joining a place
            spatial.py        # point in polygon, point on a street, distances (DuckDB)
            memorial.py       # memorial places
            validated_persons.tsv  # persons of Mérimée accepted by the maintainer (ADR-0035)
            eligibility.py
        llm/
            run.py            # steps of a run: what to collect, what to prepare
            files.py          # batch files exchanged with the agents
            writer.py         # writer inputs, input hash and output schema
            checks.py         # deterministic checks
            verifier.py       # inputs and parsing of both verifiers
            prompts.py        # prompt loading and versions
        prompts/              # writing-and-verification.md, section 9
        review.py             # review files of the doubtful stories, verdicts
        evaluation.py         # versions of the prompts compared on data/eval/
        export.py
        photos.py             # choice, reduction and contact sheet of the photos (ADR-0080)
        stats.py
    tests/
        conftest.py
        fakes.py              # fake HTTP transport
        fixtures/             # synthetic source extracts and LLM outputs
        unit/
        live/
site/
    package.json
    package-lock.json
    astro.config.mjs
    tsconfig.json
    playwright.config.ts
    e2e/                      # *.e2e.ts
        geoplateforme.ts      # mocks of the Géoplateforme
        coverage-variants.ts  # variants of the fixtures for AC-SITE-29 (ADR-0043)
        measurement.e2e.ts    # audience measurement, on its own build (AC-SITE-23, AC-SITE-24)
        fixtures/published/, fixtures/geoplateforme/
    public/
        robots.txt
        og-image.png
        favicon.svg, favicon.ico, apple-touch-icon.png
        icons/                # PWA icons 192, 512, maskable 512
        fonts/<family>/*.woff2, OFL.txt
    scripts/
        build-sw.ts           # bundles the service worker and its precache list
    src/
        content.config.ts     # loader of data/published/
        content/
            published.ts      # Zod schemas and cross-file rules of data/published/
            content.test.ts   # content validation (AC-SITE-01)
            queries.ts        # reads of the collections shared by the views
            pages/about.fr.md, about.en.md, legal.fr.md, legal.en.md
        i18n/fr.json, en.json, index.ts, sources.ts  # sources.ts: English of the publishers and licenses of ATTRIBUTION.md
        icons/*.svg, LICENSE
        styles/tokens.css, global.css, prose.css
        layouts/BaseLayout.astro
        components/           # Header, OfflineNotice, RefreshButton, PlacePhoto, Footer, LanguageSelector, Icon, Breadcrumb, PlaceCard, FactList, KindBadge, KindFilter, ThemeBadge, AiNote, NearbyList
        views/                # HomePage, PlacePage, DistrictPage, AboutPage, LegalPage, OfflinePage
            paths.ts          # static paths and props of the place and district pages
        pages/
            index.astro, about.astro, legal.astro, offline.astro
            places/[slug].astro
            districts/[id].astro
            en/index.astro, en/about.astro, en/legal.astro, en/offline.astro
            en/places/[slug].astro
            en/districts/[id].astro
            404.astro
            data/districts.json.ts
            photos/[name].webp.ts # copies of data/published/photos/
            data/tiles/[cell].json.ts
            sitemap.xml.ts, sitemap-[number].xml.ts
            manifest.webmanifest.ts, en/manifest.webmanifest.ts
        lib/
            geo.ts            # distance, bearing, nearest (pure)
            geohash.ts        # encode, neighbors (pure)
            nearby.ts         # nearest places at build time (pure)
            map-data.ts       # tiles and districts of the map: grouping, parsing (pure)
            photos.ts         # addresses of the photos (pure)
            sitemap.ts        # sitemap paths and files (pure)
            external-links.ts # external links and their screen reader note
            web-manifest.ts   # web app manifest of a language
            map-view.ts       # view of the map to come back to (ADR-0078)
            refresh.ts        # refresh of the page and its data (ADR-0079)
            analytics.ts      # audience measurement: page views, events, opt-out (ADR-0073)
            slugs.ts
        map/
            map.ts            # MapLibre setup, style, attribution
            camera.ts         # zooms and moves of the map, without MapLibre
            markers.ts        # district and place markers
            cards.ts          # copies of PlaceCard filled by the scripts
            tiles.ts          # tile loading for the visible area
            kind-filter.ts    # kinds of places shown (ADR-0075)
            expand.ts         # map expanded to the window (ADR-0076)
            around-me.ts      # geolocation, list, follow mode
            search.ts         # address suggestions
            history.ts        # historical layers control
        sw/
            service-worker.ts
            tsconfig.json     # worker types, checked apart from the DOM types
```

The pages in `src/pages/` only pass the language to the views in `src/views/`, and for the place and district pages the props that `views/paths.ts` computes from the collections.

## 3. Project configuration

### Pipeline (`pipeline/pyproject.toml`)

- `[build-system]`: `uv_build`. `[project.scripts]`: `lieudit = "lieudit_pipeline.cli:main"`. `license = "CC0-1.0"`.
- `[tool.uv]`: `required-version` set at scaffold time to the current uv minor version.
- `[tool.ruff]`: `line-length = 100`, rule sets `E`, `W`, `F`, `I`, `N`, `UP`, `B`, `SIM`, `RUF`.
- `[tool.mypy]`: `strict = true`, `plugins = ["pydantic.mypy"]`, `files` covering `src/`, `tests/` and `../scripts/`.
- `[tool.coverage]`: `source = ["lieudit_pipeline"]`, `branch = true`, `fail_under = 90`.
- `[tool.pytest.ini_options]`: `testpaths = ["tests"]`, `addopts = ["--strict-markers"]`, marker `live` declared ("calls real external services").

### Site (`site/package.json`)

Scripts: `dev`, `check` (`astro check && tsc -p src/sw`), `test` (`vitest run`), `build` (`astro build && node scripts/build-sw.ts`), `preview`, `test:e2e` (`playwright test`).

`astro.config.mjs`: `site` set to the production URL, `output: 'static'`, `trailingSlash: 'always'`, `i18n` with `defaultLocale: 'fr'`, `locales: ['fr', 'en']`, `routing.prefixDefaultLocale: false` (ADR-0010), Markdown plugins.

## 4. Sources

Every source is downloaded as a full export (FS-PIPE-1). Endpoints, fields and counts were measured by the proof of concept on 2026-12-11.

| ID | Dataset | Publisher | Access | Format | Gives |
|---|---|---|---|---|---|
| `merimee` | Immeubles protégés au titre des Monuments historiques | Ministère de la Culture | National export, `https://www.data.gouv.fr/api/1/datasets/r/3a52af4a-f9da-4dcc-8110-b07774dfb3bc` (redirects to the current file), filtered on Paris by the adapter | CSV, `\|` separator, UTF-8, 100 MB | `monument` places: reference, name, address, coordinates, century and dates, authors, protection, historical note, description. 1,894 records in Paris |
| `paris-plaques` | Plaques commémoratives (`plaques_commemoratives`) | Ville de Paris | Opendatasoft export of `opendata.paris.fr` | GeoJSON | `plaque` places: inscription, subject, address, coordinates, period and persons honored. 2,619 records |
| `paris-streets` | Dénominations des emprises des voies actuelles (`denominations-emprises-voies-actuelles`) | Ville de Paris | Opendatasoft export of `opendata.paris.fr` | GeoJSON | `street` places: identifier, name, footprint, naming date, origin of the name, history. 6,626 records |
| `paris-streets-former` | Dénominations caduques des voies (`denominations-des-voies-caduques`) | Ville de Paris | Opendatasoft export of `opendata.paris.fr` | CSV | `former-name` facts linked to current streets. 9,110 records, without geometry: vanished streets give no place |
| `paris-districts` | Arrondissements (`arrondissements`) | Ville de Paris | Opendatasoft export of `opendata.paris.fr` | GeoJSON | District polygons and names. 20 records |
| `wikidata` | Wikidata | Wikimedia | SPARQL endpoint `query.wikidata.org` (section 5, "Wikidata") | SPARQL JSON results | Facts added to monuments and to current streets, and about the persons a street is named after (ADR-0048). No place (ADR-0028) |

The photos come from one more source, read by `lieudit photos` and not by `fetch` (section 5, "Photos", ADR-0080):

| ID | Dataset | Publisher | Access | Format | Gives |
|---|---|---|---|---|---|
| `wikimedia-commons` | Wikimedia Commons | Wikimedia | API `https://commons.wikimedia.org/w/api.php` for the credits, by batches of 50 files, and `upload.wikimedia.org` for the images. The file names come from Wikidata (P18) | JSON, JPEG, PNG | The photo of `monument` places, with its author and license. 676 of the 707 published monuments on 2026-12-31 |

Opendatasoft exports are at `https://opendata.paris.fr/api/explore/v2.1/catalog/datasets/<dataset id>/exports/<geojson|csv>`.

Fields read, and what the adapters must handle:

- **`merimee`**: Paris is `COG_Insee_lors_de_la_protection` from 75101 to 75120 (75056 is never used). Fields: `Reference`, `Titre_editorial_de_la_notice`, `Autre_appellation_de_l_edifice`, `Adresse_forme_editoriale`, `coordonnees_au_format_WGS84` (`lat,lon`), `Siecle_de_la_campagne_principale_de_construction`, `Siecle_de_campagne_secondaire_de_construction`, `Datation_de_l_edifice`, `Auteur_de_l_edifice`, `Personnes_liees_a_l_edifice`, `Historique`, `Description_de_l_edifice`, `Date_et_typologie_de_la_protection`, `Precision_de_la_protection`. Several values in one field are separated by `;`. Only 744 Paris records have an `Historique`.
- **`paris-plaques`**: `index_plaque`, `titre`, `retranscription` (line breaks written `/`, `|` or `│`, all rewritten ` / `, except in a date such as `15/12/41`), `adresse`, `ardt`, `personnalite`, `periode_1`, `periode_2`, `objet_1`, `objet_2`, `geo_point_2d`. `index_plaque` is not unique: one value is shared by 193 plaques (see "Place IDs" in `data-model.md`). 22 plaques have neither `titre` nor `personnalite` and are dropped with the reason.
- **`paris-streets`**: `id`, `typo_min` (name), `orig` (origin of the name), `historique`, `ouverture`, `observation`, `date_arret`, `longueur`, `largeur`. The street code fields (`cvoie`, `cdgi`) are empty: `id` is the only identifier.
- **`paris-streets-former`**: `id`, `typo_min`, `historique`, `date_voie_ancienne`. No field links a former name to a current street: the link is read from `historique` ("Actuellement …", "Dénommée … par …") and matched on the current name, accents and case ignored. What is between parentheses is left out first: "(Actuellement rue X)" is there about a neighboring street, and made false former names in the proof of concept. A name that several current streets have is not attached. In the proof of concept, 4,209 former names were linked this way, to 2,275 streets. The 754 technical codes of unnamed streets ("voie AM/19") are ignored.

Adapters (`sources/*.py`) share one protocol: `download(client, dest) -> ManifestEntry` and `records(path) -> Iterator[SourceRecord]`. A `SourceRecord` holds the source ID, the record ID, the raw fields the adapter reads, and nothing else.

Requests send a descriptive `User-Agent` (`lieudit.heubes.io/<version> (+<repository URL>)`), as Wikimedia requires. Timeout: 120 s for exports. No retry inside a run, except for Wikidata (section 5, ADR-0034, ADR-0049): a failed download fails `fetch` for that source, and the others go on (AC-PIPE-02).

A download is accepted only once its adapter has read it whole, and found at least one record and every field it needs: a truncated or changed file is a failed download. The files are written beside the previous ones and take their place at the end; a second download on the same day replaces the first.

## 5. Pipeline

### Commands

| Command | Behavior |
|---|---|
| `lieudit fetch [--source ID]` | Download (section 4) into `data/raw/<source>/<YYYY-MM-DD>/`, update `data/raw/manifest.json` (AC-PIPE-01, AC-PIPE-02) |
| `lieudit build` | Rebuild places, facts and eligibility in the work database from the latest raw files |
| `lieudit write --district ID [--lang fr\|en\|both] [--limit N] [--unwritten] [--dry-run]` | One step of a data run: collect the agents' outputs, check them, prepare the next batches (`writing-and-verification.md`, section 10). `--unwritten` also takes the `unwritten` stories of the district (ADR-0072) |
| `lieudit review --district ID` | Write the stories in `needs-review` to a Markdown file in `data/work/reviews/` |
| `lieudit review --record KEY --verdict ok\|error [--sentences LIST] [--note TEXT]` | Record one verdict of the maintainer in `data/published/reviews/`, and set the status of the story (AC-WRITE-24). `LIST`: ranks of sentences, or `teaser`, separated by commas |
| `lieudit review --eval [--writer N] [--verifier N] [--memorial-verifier N] [--lang fr\|en [--sample 50] [--seed N]] …` | The same for the stories of an evaluation: its doubts, or a sample of its stories with `--lang`; verdicts in `data/eval/reviews/` |
| `lieudit export --district ID` | Add or replace a district in `data/published/` (section 7) |
| `lieudit photos --district ID` | Add or replace the photos of a district in `data/published/`, and write their contact sheet ("Photos" below) |
| `lieudit stats` | Report of FS-PIPE-6 |
| `lieudit eval [--writer N] [--verifier N] [--memorial-verifier N] [--dry-run]` | One step of an evaluation, then its report (`writing-and-verification.md`, section 11) |

Exit status: 0 on success, 1 on failure, with a one-line message on stderr. Logs go to stderr through `logging`, level `INFO`. Full prompts are never logged.

### Work database

`data/work/lieudit.duckdb`, rebuilt from scratch by `build` except for the tables that hold the work of the agents:

| Table | Rebuilt by `build` | Content |
|---|---|---|
| `records` | yes | Normalized source records |
| `places`, `facts`, `dropped` | yes | Result of the build. `dropped` holds each discarded record with its reason (AC-PIPE-12) |
| `attempts`, `stories`, `runs` | no | Attempts of the agents, current stories with their status, data runs with their district |
| `review_seeds`, `control_judgments` | no | Seed of the review sample of the evaluation set in each language, and of the districts sampled before ADR-0068; judgments of the verifiers on the control errors of the evaluation |

DuckDB admits one process at a time: a command that finds the database held by another one waits for it, so that several districts can be written at once (ADR-0070, AC-PIPE-25).

### Facts

- Free-text fields (historical notes, descriptions, origins of names) are split into sentences (`build/sentences.py`): a split happens after `.`, `!`, `?` or `…` followed by a space and an uppercase letter, a digit or an opening quotation mark, except after a known abbreviation, whatever its case (`J.-C.`, `av.`, `apr.`, `St.`, `Ste.`, `M.`, `Mme`, `Mgr`, `cf.`, `n°`, `env.`, `vol.`, `p.`, `arr.`, `déc.`, `mun.`, …) or a single capital initial (AC-PIPE-06).
- Structured values become text through one French template per field or property (`build/templates.py`): `"Architecte : {label}"`, `"Classé monument historique le {date}"`, `"Démoli en {year}"`. Templates are code, reviewed like code, and never produced by the LLM.
- Mérimée fields holding several values (authors, centuries) give one fact per value. In the historical note and the description, `£` separates paragraphs: it is read as a space (AC-PIPE-21). Its linked persons (`Personnes_liees_a_l_edifice`, separated by `;`, `£` or several spaces) have no date of death: only those of `build/validated_persons.tsv` give a fact, the others are recorded as dropped (ADR-0035, AC-PIPE-17). A new person is added to this file by the maintainer, after checking that they are dead.
- A sentence or a value repeated in the same source gives one fact.
- Dates are parsed into ISO 8601 or EDTF when the field is a date, a year or a century (`XVe siècle` gives `14XX`).

### Places

- **Coordinates**: from the source. A record without coordinates is dropped with the reason: no geocoding (ADR-0031). Any point outside the Paris bounding box or outside every district polygon is dropped (AC-PIPE-12).
- **Names** (ADR-0061, AC-PIPE-22): the names of monuments and plaques are written as French typography does (`place_name` in `build/normalize.py`). A closed list of words takes the accent of its capital ("École", "Église", "État"…), the article that Mérimée puts last goes first ("Sorbonne (La)" gives "La Sorbonne"), and ` / ` followed by a lowercase letter, a line break of the source, is read as a space. A name of `data/published/corrections.yml` replaces the result, for the mistakes of the sources. The facts keep the text of the source:

  ```yaml
  - place_id: plaque-1234
    name: Zélie Martin
    reason: The source writes "Zélie Matrin".
    date: 2027-03-02
  ```

- **Streets**: the point is `ST_PointOnSurface` of the street's footprint, so it lies on the street. Its address is the street name.
- **Districts**: `ST_Contains` of the district polygons from `paris-districts`. DuckDB downloads its `spatial` extension the first time it is used, then keeps it: it is the only network access of `build` and of the unit tests.
- **Merging** (`build/resolve.py`): a Wikidata item carrying a Mérimée reference (P380) of a Paris monument adds its facts to the `monument` place (AC-PIPE-04), and an item that is a street adds its facts to the `street` place it matches ("Wikidata" below, AC-PIPE-15). No other automatic merging: two records at the same address stay two places (a building and its plaque are two stories).

### Wikidata

Wikidata only adds facts to places the other sources created (ADR-0028). Three sets of items, whose queries are kept in `sources/wikidata.sparql` (the endpoint cannot select the streets by class in time: the adapter reads the classes of every item, and keeps the streets):

1. Items located in Paris (`wdt:P131*` Q90) carrying a Mérimée reference (P380), with the properties below.
2. Items located in Paris, with coordinates (P625) and a French label, without P380, instance of a street class: rue (Q79007), place (Q174782), avenue (Q7543083), boulevard (Q54114), voie de communication (Q83620), passage (Q13634881, Q1320830), allée (Q207934), impasse (Q12731), villa (Q3558430), cité (Q15070223), quai (Q3840711, Q828909), route (Q34442), route privée (Q703941), cour (Q17383262, Q309250), cours (Q16544740), chemin (Q5004679), sentier (Q628179), ruelle (Q1251403), rue piétonne (Q62685721), promenade (Q787113), esplanade (Q88372), parvis (Q283977), square-jardin (Q2026833), carrefour (Q285783), rond-point (Q1529), galerie (Q164419), escalier (Q12511, Q16634966), pont (Q12280), passerelle (Q1068842, Q1361100).
3. Humans (P31 Q5) that an item located in Paris names in P138, with the namesake properties below (ADR-0048). Their facts join the `street` place that this item is attached to; those of an item attached to no street are dropped (AC-PIPE-18).

An item of the second set is attached to the current street that has its name (accents, case, punctuation and a final parenthesis such as "(Paris)" ignored) and whose footprint is within 100 m of its coordinates; when several have it, to the nearest. The distance sets apart the homonyms: the vanished rue de Reims of the 5th district is not the one of the 13th. Other items are dropped with the reason. The class keeps out the metro stations, which have street names too. In the proof of concept, 6,245 items were attached, and gave 482 residents to 346 streets.

Properties read: P625 (coordinates), P571 (inception), P576 (dissolution, demolition; for streets only), P84 (architect), P149 (architectural style), P1435 (heritage designation), P138 (named after; for a street, only when `paris-streets` gives no origin of the name), P793 (significant event, with P585 point in time), P127 (owned by, with P580 and P582), and persons whose residence (P551) is the item, with the qualifiers P580 and P582, kept only when the person has a date of death (P570): a person without one is dropped with the reason recorded (FS-CONTENT-6, AC-PIPE-13). The same rule applies to owners (P127) who are persons. A resident that is not a human (P31 = Q5), an animal of the ménagerie for instance, is dropped with the reason recorded (ADR-0062, AC-PIPE-23). P576 is not read for monuments: it can be the end of an institution, not of its building (the Institut du Radium, whose building was listed in 2025, "ended" in 1978). Labels are taken in French. Each statement gives one fact through its template. The endpoint answers in any order: the adapter sorts the statements of each property on their values before they give facts, so that downloading the same statements again gives the same fact IDs (ADR-0053, AC-PIPE-20). Wikipedia article text is never read (ADR-0006).

Namesake properties, read for the humans of the third set whatever origin `paris-streets` gives, and without any date of death required (ADR-0048): P569 (birth, with the place of birth P19), P570 (death, with the place of death P20), P106 (occupation), P101 (field of work), P69 (educated at), P108 (employer), P39 (position held, with P580 and P582), P166 (award received, with P585), P463 (member of), P800 (notable work), P26 (spouse), P40 (child), P22 (father), P25 (mother), P3373 (sibling), P737 (influenced by) and P802 (student). Each statement gives one narrative fact of kind `namesake`, sourced to the person's item, whose template names the person: "Naissance de Marie Curie : 7 novembre 1867, Varsovie", "Activité de Marie Curie : physicienne", "Élève de Pierre Curie : Paul Langevin". The values of P106 and P39 take the French female form (P2521) of their label when the person is a woman (P21 is Q6581072 or Q1052281), and its French male form (P3321) when the person is a man (P21 is Q6581097 or Q2449503), when the value has one: "physicienne" for Marie Curie, "physicien" for Pierre Curie, where the label is "physicien ou physicienne". These forms are read with the labels. Otherwise the French label is kept (AC-PIPE-19).

Constraints of the endpoint, met during the proof of concept:

- A query has 60 s to run, and one query reading every property exceeds it. Each property is read by its own query, one at a time.
- A query that runs out of time can answer HTTP 200 with a truncated JSON document, and the endpoint also cuts short, for a moment, queries that run in a few seconds: a response that does not parse is a failed attempt.
- Looking up the labels of the values inside a property query makes it too slow: they are read last, by batches of 1,000 values.
- Too many queries in a row get HTTP 429: the adapter waits 2 s between two of them. A full download takes about 9 minutes, labels included (8 min 20 s on 2026-12-15).
- The endpoint refuses about one query in 35 for a moment, even a tiny one, with HTTP 502, and now and then resets the connection. A query that gets HTTP 429, 502, 503 or 504, a truncated answer or a broken connection is sent again after 15 s, twice at most (ADR-0034, ADR-0049). Any other HTTP error fails at once, and so does the third failed attempt (AC-PIPE-02).
- Some labels exist only in the `mul` language: it is read when the French label is missing.

### Eligibility and exclusions

`build/eligibility.py` applies "Eligibility" in `writing-and-verification.md`. `data/published/exclusions.yml` is read by `build`, `write` and `export` (AC-PIPE-08):

```yaml
- place_id: plaque-1234
  reason: "Request from a person concerned"
  date: 2027-03-02
```

### Photos

`lieudit photos --district <id>` (ADR-0080) reads the published monuments of the district in `data/published/places.jsonl`. It uses neither the work database nor `data/raw/`:

1. **Files**: one Wikidata query gives the images (P18) of the items located in Paris that carry a Mérimée reference (P380), statements of the best rank only. When a monument has several, the first one by item ID, then by file name, is kept: the choice is stable. The files of `data/published/photo-exclusions.yml` are left out first:

   ```yaml
   - file: Example of a facade.jpg
     reason: "The building was restored since"
     date: 2027-03-02
   ```

2. **Credits**: the `imageinfo` property of the Commons API gives the address, the size, the type, the SHA-1, the author and the license of each file. A file that no longer exists, or that fails a rule of AC-PIPE-27, gives no photo: the reason is printed.
3. **Copies**: a photo whose `source_sha1` is the published one keeps its copy; only its credits are read again. For the others, the reduced image of 1,280 px that Commons serves (the original when it is smaller) is downloaded, turned upright by its EXIF orientation, reduced to fit in 960 × 960 px without ever being enlarged, and written as WebP at quality 70, without metadata.
4. **Writing**: once every photo of the district is ready, the command replaces its files and lines, and leaves the other districts as they are. It writes `ATTRIBUTION.md` and `LICENSE-DATA.md` as `export` does.
5. **Contact sheet**: `data/work/photos/<district id>.html`, a local page with each photo, the name and address of its place, its credit and its file name, to copy into `photo-exclusions.yml`, then the places without a photo and why.

Requests go one at a time, 1 s apart, with the `User-Agent` of section 4, and are sent again as those of Wikidata are, after the delay of `Retry-After` when there is one. A request that still fails, or an image that cannot be read, stops the command, and nothing is written (AC-PIPE-29). `export` removes the photos of the places that are no longer published (AC-PIPE-30).

The authors and file names come from Commons, which anyone can edit: they are untrusted text (ADR-0014), kept without HTML, and escaped wherever they are shown, contact sheet included.

## 6. Story agents

The pipeline calls no language model (ADR-0032). The steps and files of a run are in `writing-and-verification.md`, section 10; this section says how they are built.

- **`llm/run.py`** holds the step logic: from the statuses in the work database and the files of `data/work/runs/<run id>/`, it decides what to collect and what to prepare. It keeps nothing in memory between two steps, so it can run again at any time (AC-WRITE-17).
- **Parsing**: output files are read with pydantic models, strictly. An unexpected key or a wrong type makes the story invalid; it never stops the run.
- **Agent definitions**: `.claude/agents/story-writer.md` and `story-verifier.md` set `model` (full identifier, `claude-sonnet-5-5` for both, ADR-0032) and `tools: Read, Write` (AC-WRITE-18).
- **Skill**: `.claude/skills/write-stories/SKILL.md` describes the loop to the conversation: run `lieudit write` or `lieudit eval`, start one agent per batch printed, wait for them, run it again. It is started by the maintainer only, with a district or `eval`.
- No key is needed, and none is stored.

## 7. Export

`lieudit export --district <id>` adds one district to the files of `data-model.md`, section 3, or replaces it, and leaves the others as they are (AC-PIPE-16):

- reads the published places of the previous export and `slugs.json`, to keep slugs frozen (ADR-0019, AC-PIPE-10);
- keeps only places that are eligible, not excluded, with a `verified` story in both languages, written from the current facts (AC-WRITE-10): a story in `needs-review` holds back its place only (AC-WRITE-22). It prints how many places are left out, by reason, stories waiting for a verdict included. An excluded place leaves at the next export, whatever its district;
- writes each file sorted, with sorted keys and a final newline (AC-PIPE-09);
- writes `ATTRIBUTION.md` from the sources and the retrieval dates of the published facts, and `LICENSE-DATA.md` (AC-PIPE-11);
- writes `meta.json` with the update date: the date of the most recent `retrieved_at` among published facts, so that an export without new data gives the same file.

Every file is computed before the first one is replaced. `exclusions.yml` is only created, empty, when it is missing.

## 8. Site

### Content loading

- `src/content.config.ts` defines a `places` collection with a custom loader that reads `../data/published/places.jsonl`, `facts.jsonl` and `stories.jsonl` (or the directory named by `LIEUDIT_DATA_DIR`), joins them by place ID, and validates each entry with a Zod schema mirroring `data-model.md` (AC-SITE-01). A `districts` collection reads `districts.json`, a `meta` collection `meta.json` (the update date), and a `sources` collection the rows of the sources table of `ATTRIBUTION.md`, in their order, for the "About" page. A `pages` collection reads the Markdown pages of `src/content/pages/`.
- The loader also joins each place with its photo, from `photos.jsonl`, checked against `photos/` and `photo-exclusions.yml` (AC-SITE-52). A directory without `photos.jsonl` has no photo.
- The names of the sources shown next to the facts are those of `data-model.md` ("Source"), kept in `src/i18n/` (`sources.<source id>`), since the published files do not hold them. The English About page uses them too (`pages/about-page.md`).
- Markdown is rendered without smart punctuation, so that the straight quotation marks of the texts stay as written.
- `src/content/published.ts` holds the schemas and the rules of `data-model.md`, section 7, that a schema cannot express: unique IDs and slugs, slugs matching `slugs.json`, facts and stories belonging to a published place, no excluded place. The loader applies both, so that invalid data fails the build. `src/content/content.test.ts` covers them on synthetic data. The identical keys of `fr.json` and `en.json` are checked by `src/i18n/index.test.ts`.
- The five nearest places of each place are computed once per build (`lib/nearby.ts`), with places bucketed by geohash cell so that only the cell and its neighbors are compared.

### Routes

| Page | French | English |
|---|---|---|
| Home | `/` | `/en/` |
| Place | `/places/<slug>/` | `/en/places/<slug>/` |
| District | `/districts/<district id>/` | `/en/districts/<district id>/` |
| About | `/about/` | `/en/about/` |
| Legal notice | `/legal/` | `/en/legal/` |
| Offline fallback | `/offline/` | `/en/offline/` |
| 404 | Any unknown URL (`404.html`), in French | |
| Districts data | `/data/districts.json` | |
| Tiles | `/data/tiles/<geohash6>.json` | |
| Photos | `/photos/<place id>-<hash>.webp` | |
| Manifest | `/manifest.webmanifest` | `/en/manifest.webmanifest` |
| Sitemap | `/sitemap.xml` (index), `/sitemap-<n>.xml` | |

Path segments are in English in both languages. URLs end with a slash. The offline pages, and the pages of the districts without any published place, are `noindex` and absent from the sitemap.

### JavaScript per page

- Place, district, About and 404 pages are complete without JavaScript (AC-SITE-21). The place page loads the map script and the style sheet of MapLibre only when its historical map comes into view (`IntersectionObserver`, without margin).
- The home page loads the modules of "Around me" and of the address search with the page, and MapLibre, with the `src/map/` modules that need it, through a dynamic import: "Around me" and the search work before the map is ready (AC-SITE-31). The style sheet of MapLibre is linked when a map is created, not in the head of the page. The list of districts is plain HTML under the map.
- Every page registers the service worker.

### Map

- **Base map**: Plan IGN vector tiles of the Géoplateforme, in the `gris` style (`https://data.geopf.fr/annexes/ressources/vectorTiles/styles/PLAN.IGN/gris.json`, ADR-0025), its glyphs and sprites from the same host. The style is loaded as is, then a few paint properties are overridden from the tokens (`style-guide.md`, "Map").
- **Markers**: MapLibre layers fed by GeoJSON sources, not DOM markers, so that thousands of points stay fluid. Below zoom 15, the `districts` source (one circle per district with its count). From zoom 15, the `places` source, filled from the tiles of the visible area.
- **Tiles** (ADR-0015): `map/tiles.ts` computes the geohash cells of precision 6 covering the visible area (`lib/geohash.ts`), fetches the missing ones, keeps them in memory for the visit, and rebuilds the `places` source. Empty cells have no file: a 404 counts as an empty cell. A cell that cannot be fetched, offline for instance, does not: it is left out and asked again at the next load.
- **Filter by kind** (ADR-0075): `map/kind-filter.ts` holds the kinds shown, kept with the view of the map only (ADR-0078). The `places` layer is filtered by MapLibre, and the `districts` source is rebuilt from the `counts` of `/data/districts.json`. A copy of this file without `counts`, served by the worker of an earlier build, keeps its total counts. The filter works before the map is ready, for the lists.
- **Expanded map** (ADR-0076): `map/expand.ts` adds the button under the zoom buttons, as a MapLibre control, and sets `data-expanded` on the home page block, which CSS then fixes over the window. The Fullscreen API is not used. The rest of the page is `inert` meanwhile. MapLibre follows the size of its container, and keeps its center and zoom.
- **View to come back to** (ADR-0078): on `pagehide`, the home page keeps the view of the map in `sessionStorage` (`lib/map-view.ts`). It reads it when the navigation is of type `back_forward`, or when the URL has the `#map` fragment, set by the place pages and removed at once, or after the refresh button (ADR-0079), and never on a reload of the browser. When the browser restores the page from its back/forward cache, nothing is read: the page is as it was. The last positions stay in the closure of "Around me" until the page is left, to tell whether the center is the reader's.
- **Cards**: a click or a tap on a place marker opens a popup with `PlaceCard` content. Keyboard access to places goes through the "Around me" list, not the map (FS-SITE-8).
- **Attribution**: IGN attribution always visible, in the language of the page.
- **Readiness and failure**: the markers are added as soon as the style is loaded, without waiting for the tiles, so that a tile that never answers does not hold them back. The map failure of `pages/home-page.md` is shown when the style cannot be reached, when the browser cannot draw the map, or when tiles of the base map fail before any has loaded; it is hidden again as soon as one loads.

### Around me

- `navigator.geolocation.watchPosition` with `enableHighAccuracy: true` and `timeout: 15000`, started only by the button (ADR-0017). `clearWatch` on stop, on `visibilitychange` to hidden and on `pagehide`. The last two keep the list drawn, with its arrows relative to north (ADR-0057).
- While the position is awaited, the button keeps the focus and cancels (ADR-0050). A timeout before the first position counts as an unavailable position; after it, a timeout leaves the list as it is.
- On each position: load the cell of the position and its 8 neighbors, compute distances and initial bearings (`lib/geo.ts`, haversine), keep the places of the kinds shown (ADR-0075) within 500 m, sort, keep 20. The list re-renders only when its content or a distance changes by 10 m or more.
- Zoom of the list (ADR-0081): the closest zoom that shows every place of the list, with the map centered on the position or the address, in the part of the map that the bottom sheet leaves free, less 24 px on each side, kept between 15 and 17 (`zoomToShow` in `lib/geo.ts`, `listZoom` in `map/camera.ts`). The map is centered at zoom 16 until the list is known, and stays there when it is empty. The zoom is chosen on start, on "Recenter", when the filter by kind changes, and when the tiles that were missing arrive. A new position only moves the center. A pan or a zoom by the reader, seen from the `originalEvent` of `movestart`, ends it until "Recenter" or the next start.
- A tile that fails is asked again 2 s later, then every 10 s, and at each new position, as long as the list is open and its position followed, or its address shown. Offline, the retries wait for the `online` event. The panel says that the list may be incomplete from the second failure in a row, or at once when the device is offline (ADR-0077).
- Direction: an arrow rotated by the bearing, with the cardinal direction in text ("nord-est", "north-east"). When the device gives a heading (`DeviceOrientationEvent`, after permission on iOS), the arrow is relative to it; otherwise it is relative to north, and says so. From one direction to the next, the arrow turns the short way, through north when it is shorter (`lib/geo.ts`).
- Outside the Paris bounding box: message and Paris view (FS-SITE-3).
- The position lives in a module variable only. The point the list was computed from stays there as long as the list, so that the filter by kind can compute it again after the position is no longer followed. It is never written to storage, to the URL, or to a request (AC-SITE-16).

### Address search

- `map/search.ts` queries the Géoplateforme geocoding endpoint (ADR-0026), `https://data.geopf.fr/geocodage/search?autocomplete=1&index=address,poi&citycode=75056&limit=5&q=<text>`, after 3 characters, with a 250 ms debounce, as an accessible combobox (ARIA 1.2 pattern). An address has its text in `properties.label`, a point of interest in `properties.toponym`. The service allows 50 requests per second and answers with `Access-Control-Allow-Origin: *`.
- Picking a suggestion runs the "Around me" list from that point, without geolocation.

### Historical maps

- `map/history.ts` adds, on the place page map, one raster source per layer, from the Géoplateforme WMTS (`https://data.geopf.fr/wmts`) in the `PM` tile matrix set (ADR-0025). The source's `maxzoom` is the last zoom level the service has, so that MapLibre enlarges its tiles beyond it:

| Layer | ID | Identifier | Format | Last zoom |
|---|---|---|---|---|
| Today | `today` | `GEOGRAPHICALGRIDSYSTEMS.PLANIGNV2` | `image/png` | 19 |
| Aerial photographs, 1950–1965 | `aerial-1950` | `ORTHOIMAGERY.ORTHOPHOTOS.1950-1965` | `image/png` | 18 |
| État-major map, 1820–1866 | `etat-major` | `GEOGRAPHICALGRIDSYSTEMS.ETATMAJOR40` | `image/jpeg` | 15 |

- The ID of a layer is the value remembered in `lieudit:settings` (`data-model.md`, section 6) and the end of the name of its `layer-change-<id>` event (FS-SITE-9).
- The control is a group of radio buttons (one per layer, with its name and dates), not a slider: it is operable with arrow keys and readable by screen readers (AC-SITE-14). It appears with the map. The layer shown first is the one remembered in `lieudit:settings`, or `today`; the chosen layer is remembered there.
- The map of the place page is static-looking: zoom 15 for every layer, the last level of the État-major map (ADR-0044), centered on the place, one marker, zoom buttons, no rotation. Its gestures are cooperative (ADR-0056): the scroll wheel and one finger scroll the page, Ctrl or ⌘ with the wheel, or two fingers, move and zoom the map, and a message says so at the first gesture ("Utilisez Ctrl et la molette pour zoomer sur la carte", "Utilisez ⌘ et la molette pour zoomer sur la carte", "Utilisez deux doigts pour déplacer la carte" / "Use Ctrl and the scroll wheel to zoom the map", "Use ⌘ and the scroll wheel to zoom the map", "Use two fingers to move the map"). Its maximum zoom is the last zoom of the visible layer: switching to a layer whose last zoom is under the current zoom zooms out to it.

### Service worker

`src/sw/service-worker.ts`, bundled by `scripts/build-sw.ts` into `dist/sw.js` with the precache list of the build (ADR-0016). The build ID is a hash of the worker and of the precached files: it changes when the shell changes, and only then. Only the shell cache carries the build ID: the caches of pages, hashed assets, tiles and map tiles are shared by the builds, so that what a reader opened outlives the deployments (ADR-0058). At activation, the worker moves the hashed assets of the shells of other builds to the cache of hashed assets, deletes the caches of other builds, then deletes the hashed assets that no stored page loads, directly or through its scripts. The worker activates at once and takes control of the open pages (ADR-0045). At activation, the worker also stores the pages open in a window, with the hashed CSS and JS their HTML loads, from the browser's HTTP cache when it holds them, so that the page a reader lands on is readable offline (ADR-0045). `BaseLayout` registers it on `load`, in production builds only.

| Requests | Strategy |
|---|---|
| Precache: `/`, `/en/`, `/offline/`, `/en/offline/`, hashed CSS and JS of the shell (those of these four pages and of the scripts they load), fonts, favicons and PWA icons, `/data/districts.json`, manifests | Cache at install, from the network (`cache: 'reload'`): the HTTP cache of the browser may still hold the files of the previous build |
| Hashed assets (`/_astro/*`) | Cache first |
| Photos (`/photos/*`) | Cache first, in a separate cache shared by the builds and trimmed to its 300 latest entries on each write. At activation, the worker also stores the photo of the pages open in a window, as it does for their CSS and JS (AC-SITE-51) |
| HTML pages | Network first with a 3 s timeout, then cache, then the offline page of the language |
| `/data/tiles/*` | Stale while revalidate. A 404, a cell left without places, deletes the stored copy |
| `/data/*` with the `x-lieudit-refresh` header, after the refresh button (ADR-0079) | Network first with a 3 s timeout, then the stored copy |
| Géoplateforme map tiles, styles, glyphs, sprites | Cache first, in a separate cache trimmed to its 2,000 oldest entries on each write |
| Géoplateforme geocoding and autocompletion | Never cached, never handled: network only |

The refresh button (`RefreshButton`, `lib/refresh.ts`, ADR-0079) is shown when the display mode is `standalone` and the device is online. It asks for a new version of the worker and waits for its activation, 5 s at most, then reloads the page, which asks for its data with `cache: 'reload'` and the `x-lieudit-refresh` header. No cache is emptied.

Only successful responses are cached. Entries are keyed by URL, pages without their query string, and matched without regard to `Vary`. Writes happen after the response is given to the page.

An offline notice (`OfflineNotice`) appears in the header when `navigator.onLine` is false or a page comes from the cache fallback (AC-SITE-17): the worker marks the pages it serves from its cache with a `data-from-cache` attribute on the root element. The 404 page, only shown online, has no notice.

### Web app manifest

One per language: `name`, `short_name`, `description`, `lang`, `start_url` (`/` or `/en/`), `scope`, `display: "standalone"`, `background_color` and `theme_color` set to `--color-bg`, icons 192 and 512 px, and a maskable 512 px icon (AC-SITE-18).

### Audience measurement

After step 17 of the implementation plan (FS-SITE-9, ADR-0073):

- **Service**: GoatCounter, hosted offer (`goatcounter.com`), servers in the EU, without cookie or storage on the device. The site loads no script of the service: a small module, `src/lib/analytics.ts`, sends each count itself with `navigator.sendBeacon` to the `/count` endpoint of the site's code, `https://<code>.goatcounter.com/count`, as `count.js` does. The endpoint is the build variable `PUBLIC_ANALYTICS_ENDPOINT`: without it, `analytics.ts` sends nothing and no page holds the endpoint (AC-SITE-25). CI builds for e2e tests leave it unset, except in the dedicated scenarios, which mock the host.
- **Parameters**: each request carries only `p`, the path of the page (`location.pathname`, never its query string or fragment) or the name of the event; `e=true` for an event; `r`, for a page view, the origin of `document.referrer` when it is another site's, and nothing otherwise; `s`, the screen width, from which the service derives the device type; `b`, the bot signal `count.js` computes from `navigator.webdriver` and the marks of headless browsers; `rnd`, a random value against caches. Never `q`, `t` or any other parameter (AC-SITE-23).
- **Page views**: one per page loaded, sent by `BaseLayout`, except on the offline fallback page, which sends only its event.
- **Events**: `analytics.ts` exposes one function per event of FS-SITE-9, each with a fixed name: `around-me`, `address-search`, `layer-change-<id>` (`layer-change-today`, `layer-change-aerial-1950`, `layer-change-etat-major`, one per layer of "Historical maps", whose function takes only the type of the layer IDs), `report-error`, `offline-page`. Events carry no property, and no function accepts a free value (AC-SITE-23).
- **Opt-out**: the control of the "About" page sets the key `lieudit:not-counted` in `localStorage` (`data-model.md`, section 6), which `analytics.ts` reads before each request (AC-SITE-24). Without storage, the control is disabled and visits are counted.
- **Service worker**: requests to the measurement host are never cached and never retried; offline events are lost.
- **Configuration of the service** (AC-SITE-27): data retention set to 760 days; dashboard private; collected data limited to the referrer, the screen size, the country and the visits, without the browser and system, the region and the language; no import, no other site, no shared access. The settings are recorded in `README.md`.

### Search monitoring

Google Search Console and Bing Webmaster Tools are verified by DNS `TXT` records on the domain, not by a tag in the pages. The sitemap index is submitted to both (AC-SITE-26).

## 9. SEO

- `<title>`: `<place name>, <district> | Lieu-dit` on place pages; `<page title> | Lieu-dit` elsewhere. When another published place has the same name, the address replaces the district, in lower case when its source writes it in capitals ("9 bis rue Jean de Beauvais"), followed by the start of the inscription, in quotes, when the address is shared too (ADR-0059, AC-SITE-36).
- Meta description: the teaser on place pages, a dedicated text elsewhere (`src/i18n/`).
- `<link rel="canonical">`, `<link rel="alternate" hreflang>` for `fr`, `en` and `x-default` (French) (AC-SITE-03).
- Open Graph tags: `og:type` (`website`), `og:site_name`, `og:locale` and `og:locale:alternate`, `og:title`, `og:description`, `og:url` (the canonical URL), `og:image` with its type, width, height and alternative text. Twitter Card tags: `twitter:card` (`summary_large_image`) and `twitter:image:alt`. The generic share image (`og-image.png`) is used on every page, also when the place has a photo: a share card has no room for its credit (ADR-0080).
- Structured data on place pages (ADR-0060): JSON-LD `Article` for the story, with `headline` (the place name), `description` (the teaser), `url`, `inLanguage`, `dateModified` (the `generated_at` of the story), `about` a `Place` (or `LandmarksOrHistoricalBuildings` for monuments) with name, address and geo coordinates, and `isBasedOn` pointing to the source records.
- `sitemap.xml` generated by an endpoint, split into a sitemap index (`/sitemap.xml`) and files of 10,000 URLs at most (`/sitemap-1.xml`, `/sitemap-2.xml`, …), referenced by `robots.txt` (AC-SITE-04). A place page has a `lastmod`, the day its story was written in the language of the page; a district page, the latest of its places; other pages have none (AC-SITE-37).
- 404 and offline pages: `noindex`.

## 10. External services at runtime

| Host | Used for | Data sent |
|---|---|---|
| `data.geopf.fr` | Vector and raster map tiles, map style, glyphs, sprites, address suggestions | Tile coordinates of the visible area; the text typed in the search field |
| `<code>.goatcounter.com` | Audience measurement, after step 17 (FS-SITE-9) | The parameters of "Audience measurement" (section 8): page path or event name, origin of the referrer, screen width, bot signal; the user agent and IP address, which the service uses to count visits and find the country without storing them |

No other host (AC-SITE-15). The paths are in "Map", "Address search" and "Historical maps" (section 8). The "About" page lists this host and what it receives (FS-SITE-7).

## 11. Accessibility

- WCAG 2.2 AA (FS-SITE-8). Keyboard navigation everywhere, visible focus (`style-guide.md`), skip link, correct `lang`.
- The map container has an accessible name and a description pointing to the "Around me" list and the district list, which carry the same content.
- The "Around me" panel has a summary line, in an `aria-live="polite"` region, with the count and the nearest place ("3 lieux à moins de 500 m. Le plus proche : …", or, when the list leaves out places within 500 m, "Plus de 20 lieux à moins de 500 m. Le plus proche : …"). It changes only when they change, so that distance updates are not announced. The list itself is an ordered list outside that region.
- Facts lists are description lists (`<dl>`): kind, then text and source.
- **External links**: any link to another site opens in a new tab, in templates and in Markdown content, and says so to screen readers: `aria-describedby` points to a hidden text, present once per page in `BaseLayout` and translated in `src/i18n/`.

## 12. Performance

- Place page: no JavaScript and no style sheet of MapLibre before the map comes into view, fonts preloaded (two files), LCP under 2.5 s on Lighthouse mobile (AC-SITE-22), also with a photo: its size is in the HTML, so that the text does not move, and it is loaded at once with a high priority, since it is often the largest element of the first screen.
- Photos: about 100 kB each on average, about 70 MB for the 676 monuments (sample of 12 on 2026-12-31, ADR-0080).
- Home page: MapLibre loaded with the page, but the district list, the "Around me" button and the address search are usable before the map is ready (AC-SITE-31).
- A tile file stays under 60 kB uncompressed (ADR-0015): the build fails and names the tile otherwise (ADR-0065, AC-SITE-39).
- Scale of Paris, projected from the 5th district and the build of 2026-12-17 (6,441 eligible places): the fullest tile would hold 120 places, about 46 kB; the page of the 16th district, the largest with 604 places, about 630 kB of HTML, 50 kB once compressed; `facts.jsonl` about 39 MB and `stories.jsonl` about 22 MB, under the limit of 100 MB per file of GitHub. A published file that nears 50 MB, where GitHub starts to warn, is revisited.
- Build: the limits of GitHub Pages must hold with a margin: 30% for the 1 GB of the published site, so 700 MB at most (ADR-0080), and 50% for the 10 minutes of a deployment. On 2026-12-31, the site weighs 443 MB with the photos of the 5th district, 434 MB of them HTML, and would weigh about 515 MB with those of every monument. The proof of concept built 25,041 synthetic pages with Astro 7.5 in 10 s on the maintainer's machine, with a peak of 1.6 GB of memory: 220 MB of files, 29 MB once compressed.

## 13. Tests

| Suite | Location | Scope | Runs in CI |
|---|---|---|---|
| Pipeline unit | `pipeline/tests/unit/` | Adapters on synthetic extracts, build steps, templates, sentence splitting, steps of a run on synthetic agent outputs, deterministic checks, retries, resume, agent definitions, review recording, export | yes |
| Pipeline live | `pipeline/tests/live/`, marker `live` | `[live]` criteria: sources, photos, IGN layers, address search. Any other test that reaches the network fails | no (ADR-0013) |
| Site unit | `site/src/**/*.test.ts` | `lib/` pure functions, content validation | yes |
| End to end | `site/e2e/*.e2e.ts` | `[e2e]` criteria on the built site (`astro preview`), Chromium on a desktop screen, and on an emulated phone (Pixel 7: touch screen, phone screen) for the scenarios tagged `@mobile` only (ADR-0066), with routes of the browser context mocking `data.geopf.fr` (a synthetic style, tiles answered by empty files or a blank image, geocoding by a fixture; ADR-0043) and Playwright's geolocation and offline emulation. Service workers are blocked, since `page.route` does not see their requests, except in the scenarios about them (AC-SITE-16, AC-SITE-17, AC-SITE-18) | yes |

- **Fixtures are synthetic** (ADR-0013): small hand-written extracts with the structure of each source, fake identifiers and invented texts; fake LLM outputs. The e2e build uses a synthetic `data/published/` from `site/e2e/fixtures/published/`, selected by the `LIEUDIT_DATA_DIR` environment variable, so that tests do not depend on the real data.
- **Coverage variants** (ADR-0043): for AC-SITE-29, Playwright builds two more sites from the fixtures, written by `e2e/coverage-variants.ts`: the places of the 5th district only, and a place in each of the 20 districts. Each goes to its own directory, named by the `LIEUDIT_OUT_DIR` environment variable, and is served on its own port.
- **Measured build** (ADR-0073): for AC-SITE-23 and AC-SITE-24, Playwright builds one more site from the fixtures, with `PUBLIC_ANALYTICS_ENDPOINT` set to a fake GoatCounter endpoint, which the scenarios answer with `page.route`. The other builds leave the variable unset.
- **No other host** (ADR-0043): Chromium resolves no host but `localhost`. The Géoplateforme is answered by `e2e/geoplateforme.ts` (`page.route`): a synthetic style from `e2e/fixtures/geoplateforme/`, empty vector tiles and glyphs, a blank image, and a geocoding fixture. Any other request fails.
- **Map in e2e tests**: the home page and the place page put their MapLibre map on the map container, as the `maplibre` property, so that the tests can read the markers drawn on the canvas and the visible layer.
- **Traceability**: each test cites the acceptance criteria it covers: pytest in the docstring of the module, class or function; Vitest and Playwright at the start of the test title (`test('AC-SITE-08: lists the nearest places', ...)`).
- `scripts/check_traceability.py` (standard library only) reads the criteria and their tags from `functional-specifications.md`, the steps of `implementation-plan.md` with their checkbox and `Delivers` list, and the citations of `pipeline/tests/`, `site/src/` and `site/e2e/`. It fails when a criterion is delivered by no step or by several, a step delivers an unknown ID, a `[test]`, `[e2e]` or `[live]` criterion of a checked step is not cited, a test cites an unknown ID, or a `[retired]` criterion is delivered or cited.
- Live tests are skipped, with the reason, when the network is unavailable. The agents have no automated test: the evaluation set measures them (`writing-and-verification.md`, section 11).

## 14. Continuous integration and deployment

GitHub Actions, `.github/workflows/ci.yml`. Triggers: push to `main`, pull requests, manual dispatch. Permissions `contents: read` by default. A concurrency group cancels superseded runs of the same branch.

| Job | Steps |
|---|---|
| `pipeline-lint` | `uv lock --check`, `ruff check`, `ruff format --check` |
| `pipeline-types` | `mypy` |
| `pipeline-test` | `coverage run -m pytest -m "not live"`, `coverage report` |
| `site` | `npm ci`, `npm run check`, `npm test`, `npm run build` on the real `data/published/`, with `PUBLIC_ANALYTICS_ENDPOINT` from the repository variable `ANALYTICS_ENDPOINT` ("Audience measurement", section 8), which on push to `main` only is uploaded as the Pages artifact (`actions/upload-pages-artifact`), then `npm run build` on the e2e fixtures and `npm run test:e2e` |
| `traceability` | `python scripts/check_traceability.py` |
| `links` | lychee offline on Markdown files |
| `secrets` | gitleaks on the full history, with its default rules and two exceptions, for the story identifiers of `data/eval/control.jsonl` (ADR-0038) and the place identifiers of `data/published/slugs.json` (ADR-0071), in `.gitleaks.toml` |
| `workflows` | zizmor on `.github/` |
| `deploy` | On push to `main` only, after every other job: deploy the artifact of the `site` job to GitHub Pages (`actions/deploy-pages`), so that the published build is the one the checks passed on, with `pages: write` and `id-token: write` on this job only |

Supply chain: third-party actions pinned by commit SHA, `persist-credentials: false`, Dependabot weekly for `github-actions`, `uv` (`/pipeline`) and `npm` (`/site`), grouped, with a 7-day cooldown.

Hosting: GitHub Pages, custom domain `lieudit.heubes.io` declared in the repository's Pages settings, HTTPS enforced.

## 15. Development commands

| Command | Purpose |
|---|---|
| `scripts/check.sh` | Every CI check in the same order, plus the live tests. Stops at the first failure |
| `cd pipeline && uv sync` | Install the pipeline |
| `uv run lieudit <command>` | Run the pipeline (section 5) |
| `uv run pytest -m "not live"` | Pipeline tests without network |
| `uv run pytest -m live` | Live tests (network) |
| `uv run ruff check . && uv run ruff format --check . && uv run mypy` | Pipeline lint, format, types |
| `cd site && npm ci` | Install the site |
| `npm run dev` | Development server |
| `npm run check`, `npm test` | Types, unit tests |
| `npm run build && npm run test:e2e` | Build and end-to-end tests (`LIEUDIT_DATA_DIR=e2e/fixtures/published` for the fixtures) |
| `python3 scripts/check_traceability.py` | Traceability |

## 16. Conventions

- Python: PEP 8 naming, enforced by ruff. No `print` outside the CLI's user-facing output; diagnostics through `logging` to stderr.
- TypeScript: strict, no `any`, `unknown` then narrowing for external data (tiles, geocoding answers, storage). ES modules, named exports. Files in kebab-case, Astro components in PascalCase, types in PascalCase, functions and variables in camelCase, constants in SCREAMING_SNAKE_CASE.
- `lib/` holds pure functions only: no DOM, no network, no time. They are the unit-tested core of the client code.
- CSS: colors, sizes and durations from tokens only, mobile first, `prefers-reduced-motion` handled in every stylesheet that animates.
- Translation keys in kebab-case, hierarchical (`around-me.empty`), identical in `fr.json` and `en.json`. A missing key is a validation error, never a silent fallback.
- Slugs, data files, CSS classes: kebab-case. Place, district and fact IDs follow `data-model.md`.
