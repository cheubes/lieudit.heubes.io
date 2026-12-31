# Data model

Status: approved. Shared by the pipeline and the site. The LLM stages are in `writing-and-verification.md`.

## 1. Entities

### Source

An open dataset the pipeline reads. The list, with endpoints and adapters, is "Sources" in `technical-specifications.md`.

| Attribute | Type | Description |
|---|---|---|
| `id` | string | Kebab-case identifier: `merimee`, `paris-plaques`, `paris-streets`, `paris-streets-former`, `paris-districts`, `wikidata`, `wikimedia-commons` (photos only, no fact) |
| `name_fr`, `name_en` | string | Display name, shown next to each fact |
| `publisher` | string | Producer, for the attribution |
| `license` | License | See "Licenses and attribution" |
| `record_url_template` | string or null | Public URL of one record, from its ID (`https://pop.culture.gouv.fr/notice/merimee/{id}`, `https://www.wikidata.org/wiki/{id}`). Null when records have no public page: the fact then links to the dataset page |
| `dataset_url` | string | Public page of the dataset |

### Place

A point of Paris with a story.

| Attribute | Type | Description |
|---|---|---|
| `id` | string | Stable, derived from the main source record (section 2) |
| `kind` | PlaceKind | See below |
| `name` | string | Name in French, from the source (for a plaque: its subject, see "Place kinds"), written as French typography does, or corrected by hand in `corrections.yml` (ADR-0061, `technical-specifications.md`, "Places") |
| `lat`, `lon` | number | WGS 84, 6 decimals. Inside the Paris bounding box and the Paris boundary |
| `district` | string | District ID (`paris-05`) |
| `address` | string or null | As given by the source |
| `themes` | list of Theme | Those of the French story, and `war-and-resistance` when only the English story has it, as for `memorial` (ADR-0063, AC-PIPE-24). Stored for a later filter, displayed as badges |
| `sources` | list of source IDs | Sources contributing at least one fact |
| `eligible` | boolean | Pipeline only. See "Eligibility" in `writing-and-verification.md` |
| `memorial` | boolean | True for a memorial place (FS-CONTENT-7), by its facts or by the theme of one of its stories. Published, so that the site can adapt the presentation later |

#### Place kinds

Closed list. Adding a kind means declaring it here first, with its labels and its marker (`style-guide.md`).

| Value | French label | English label | Main source | Name |
|---|---|---|---|---|
| `monument` | Monument historique | Historic monument | `merimee` | Editorial title of the record. When it is generic ("Immeuble", "Maison", "Boulangerie", about 800 of the 1,894 records), followed by the first address: "Immeuble, 15 rue des Saint-Pères" |
| `plaque` | Plaque commémorative | Commemorative plaque | `paris-plaques` | The person, group or event the plaque honors |
| `street` | Rue | Street | `paris-streets` | Current official name. Point: a point inside the street's footprint (`technical-specifications.md`, "Places") |

### Fact

One atomic statement from one source record.

| Attribute | Type | Description |
|---|---|---|
| `id` | string | `<place id>/<source id>/<n>`, `n` from 1 in source order, Wikidata statements sorted first (ADR-0053). Stable as long as the source record does not change |
| `place_id` | string | |
| `kind` | FactKind | See below |
| `text` | string | French. Free text as given by the source, trimmed, whitespace normalized, never rewritten. Structured values (a Wikidata statement, a date field) are turned into text by one fixed French template per property, in code (`technical-specifications.md`, "Facts") |
| `date` | string or null | ISO 8601 or EDTF level 1 (`1789`, `1650~`, `17XX`) when the fact carries a date |
| `narrative` | boolean | Pipeline only. False for a fact that tells nothing by itself and does not count for eligibility. See "Eligibility" in `writing-and-verification.md` |
| `source_id` | string | |
| `source_record_id` | string | Identifier of the record in its source |
| `source_url` | string | Record URL, or dataset URL |
| `retrieved_at` | string | UTC date-time of the download |

#### Fact kinds

Closed list, used for display order and labels on the place page, and by the writer to know what each fact is.

| Value | French label | English label | Examples |
|---|---|---|---|
| `name` | Appellation | Name | "Hôtel de Sens" |
| `former-name` | Ancien nom | Former name | "rue de la Vieille-Draperie (jusqu'en 1866)" |
| `name-origin` | Origine du nom | Origin of the name | Origin of a street name |
| `construction` | Construction | Construction | Century or date of construction, campaign |
| `author` | Auteur | Author | Architect, sculptor, master builder |
| `protection` | Protection | Protection | "Classé monument historique le 1er janvier 1862" |
| `event` | Événement | Event | A dated event at the place |
| `person` | Personne | Person | A person linked to the place, and how. Only for a person whose date of death is known or whom the maintainer validated, or as a plaque names them (FS-CONTENT-6) |
| `namesake` | Personne honorée | Namesake | One statement about a person a street is named after, beginning with their name: "Naissance de Marie Curie : 7 novembre 1867, Varsovie" (ADR-0048) |
| `inscription` | Inscription | Inscription | Verbatim text of a plaque |
| `history` | Historique | History | One sentence of a historical note |
| `description` | Description | Description | One sentence of a description |
| `demolition` | Démolition | Demolition | Date or fact of demolition |
| `other` | Autre | Other | Anything else a source states about the place |

### Story

The text of one place in one language.

| Attribute | Type | Description |
|---|---|---|
| `place_id` | string | |
| `lang` | `fr` or `en` | |
| `teaser` | string | One sentence, 140 characters at most |
| `body` | string | 40 to 160 words, plain text, paragraphs separated by a blank line |
| `sentences` | list of `{text, fact_ids}` | The body split into sentences with the facts each one cites. Not displayed: kept for audit and review |
| `themes` | list of Theme | |
| `model` | string | Writer model |
| `verifier_model` | string | |
| `prompt_version` | string | `writer-<n>` (`writing-and-verification.md`) |
| `verifier_prompt_version` | string | `verifier-<n>` |
| `memorial_verifier_prompt_version` | string or null | `memorial-verifier-<n>` for a story checked by the memorial verifier, otherwise null (ADR-0069) |
| `input_hash` | string | SHA-256 of the canonical writer input (facts, language, prompt version, model). Decides whether a story must be written again |
| `generated_at` | string | UTC date-time |
| `status` | StoryStatus | Only `verified` stories are exported |
| `attempts` | integer | 1 to 3 |

#### Story statuses

| Value | Meaning |
|---|---|
| `verified` | Passed the deterministic checks and the LLM verifications, or found right by the maintainer after a doubt |
| `needs-review` | Doubted by a verifier, rejected by none. Waits for the maintainer's verdict, and is not published (ADR-0068) |
| `rejected` | Failed an attempt, or found faulty by the maintainer. Kept in the work database with the reasons |
| `unwritten` | Rejected three times, or not written yet. The place is not published. Written again when its facts change, or on request with `write --unwritten` (ADR-0072) |

### Photo

The photo of a place, from Wikimedia Commons (ADR-0080). One at most per place, for the `monument` kind only.

| Attribute | Type | Description |
|---|---|---|
| `place_id` | string | |
| `file` | string | Name of the file on Commons, without `File:` |
| `page_url` | string | Page of the file on Commons |
| `author` | string or null | Plain text: the `Attribution` field of Commons when the author asks for a given credit, otherwise `Artist`, without its HTML. Null only when the license requires no credit |
| `license` | string | Short name given by Commons: `CC BY-SA 4.0` |
| `license_url` | string or null | Null for the public domain |
| `width`, `height` | integer | Size of the published copy, in pixels |
| `source_sha1` | string | SHA-1 of the original, given by Commons. Decides whether the photo must be downloaded again |
| `copy_sha256` | string | SHA-256 of the published copy. Its first 8 digits are in the URL of the photo on the site |
| `retrieved_at` | string | UTC date-time of the download of the photo |

Accepted licenses, a closed list: `CC0`, `Public domain`, `CC BY` and `CC BY-SA`, in any version and any national adaptation (`CC BY-SA 3.0 de`).

### Theme

Closed list. Assigned to a place by the writer among these values only.

| Value | French label | English label |
|---|---|---|
| `architecture` | Architecture | Architecture |
| `people` | Personnalités | People |
| `arts-and-letters` | Arts et lettres | Arts and letters |
| `science` | Sciences | Science |
| `politics-and-revolution` | Politique et révolutions | Politics and revolutions |
| `war-and-resistance` | Guerres et Résistance | War and Resistance |
| `women` | Femmes | Women |
| `religion` | Religion | Religion |
| `work-and-industry` | Travail et industrie | Work and industry |
| `streets-and-names` | Rues et noms | Streets and names |
| `vanished` | Disparu | Vanished |

### District

| Attribute | Type | Description |
|---|---|---|
| `id` | string | `paris-01` to `paris-20` |
| `number` | integer | 1 to 20 |
| `name_fr`, `name_en` | string | "1er arrondissement", "1st arrondissement" |
| `geometry` | polygon | From `paris-districts`. Pipeline only |
| `centroid` | `[lon, lat]` | Center of the district on the map: its marker, and the view of a click on it or of a link to the district. Median longitude and median latitude of its published places, or the centroid of `geometry` when it has none (ADR-0074). Computed again at each export |

## 2. Identifiers and slugs

### Place IDs

| Kind | ID | Example |
|---|---|---|
| `monument` | `mh-` + Mérimée reference, lowercase | `mh-pa00086275` |
| `plaque` | `plaque-` + `index_plaque` of `paris-plaques` when only one record has it; otherwise `plaque-` + `index_plaque` + `-` + the first 8 hexadecimal digits of the SHA-256 of the raw inscription, a line feed and the raw address (ADR-0027) | `plaque-5016`, `plaque-1-3fa94c07` |
| `street` | `street-` + `id` of `paris-streets` | `street-11848` |

A Wikidata item carrying a Mérimée reference (property P380) of a place in Paris is merged into the `monument` place (AC-PIPE-04), and an item describing a current street into the `street` place (AC-PIPE-15), with the facts of the persons it is named after (AC-PIPE-18). Wikidata never creates a place (ADR-0028).

### Slugs

- Format: kebab-case of the French name, without accents, 60 characters at most, cut at a word boundary, then `-` and the place ID without its prefix: `hotel-de-sens-pa00086275`.
- The slug is the same in both languages.
- **Frozen at first publication** (ADR-0019): `data/published/slugs.json` maps each place ID to its slug. `export` reuses it, and only adds slugs for new places. A renamed place keeps its slug (AC-PIPE-10). A slug is never reused for another place.

## 3. Published files

`data/published/` is committed. It is the only input of the site build (ADR-0004).

| File | Content | License |
|---|---|---|
| `places.jsonl` | One Place per line, without `eligible`, only places with a verified story in both languages | ODbL 1.0 (see section 4) |
| `facts.jsonl` | One Fact per line, without `narrative`, facts of the published places | ODbL 1.0 |
| `stories.jsonl` | One Story per line, `verified` only, with its model, prompt versions, generation date, status and attempts (AC-WRITE-11) | CC0 1.0 |
| `slugs.json` | `{place_id: slug}`, every slug ever published | CC0 1.0 |
| `districts.json` | Districts without geometry | ODbL 1.0 |
| `exclusions.yml` | Excluded place IDs, each with a reason and a date | CC0 1.0 |
| `corrections.yml` | Names corrected by hand, by place ID, each with a reason and a date (ADR-0061) | CC0 1.0 |
| `photos.jsonl` | One Photo per line | CC0 1.0 |
| `photos/<place id>.webp` | Reduced copy of each photo | The one of the photo, in `photos.jsonl` |
| `photo-exclusions.yml` | Photos left out, by file name on Commons, each with a reason and a date (ADR-0080) | CC0 1.0 |
| `reviews/<run id>.jsonl` | The maintainer's verdicts on the stories that a verifier doubted (`writing-and-verification.md`, section 8) | CC0 1.0 |
| `meta.json` | Update date, pipeline version, counts per kind and district, prompt versions, models | CC0 1.0 |
| `LICENSE-DATA.md` | Which file falls under which license | |
| `ATTRIBUTION.md` | Every source used by a published fact, and Wikimedia Commons when a photo is published: name, publisher, license, dataset URL, retrieval date (AC-PIPE-11) | |

Rules:

- One JSON object per line, UTF-8, keys sorted, lines sorted by ID (by `place_id` then `lang` for stories, by `place_id` for photos), final newline. Two exports of the same data are byte-identical (AC-PIPE-09).
- The work files (`data/raw/`, `data/work/`) are not committed (`technical-specifications.md`, "Repository layout").

## 4. Licenses and attribution

| Source | License | Obligation |
|---|---|---|
| `merimee` | Licence Ouverte / Open Licence 2.0 | Attribution: source and date. Each record also carries a `Copyright` field ("© Monuments historiques, <year>"): the attribution names "Monuments historiques" |
| `paris-plaques`, `paris-streets`, `paris-streets-former`, `paris-districts` | ODbL 1.0 | Attribution, and a derived database shared under ODbL |
| `wikidata` | CC0 1.0 | None |
| `wikimedia-commons` (photos) | The one of each file: CC BY, CC BY-SA, CC0 or public domain | For CC BY and CC BY-SA: the author, the license with its link, the link to the file, and the mention that the photo was reduced, next to it. A reduced copy of a CC BY-SA photo stays under the same license. The same credit is shown for the others, with the author when known |
| Map layers (IGN) | Licence Ouverte 2.0 | Attribution on the map |

Consequences (ADR-0009):

- `places.jsonl`, `facts.jsonl` and `districts.json` hold data derived from ODbL sources: they are published under ODbL 1.0.
- Stories are produced works, published under CC0 1.0, like the code. Each place page still credits the sources of its facts.
- Wikipedia text is never used as input: its CC BY-SA license would bind the stories (ADR-0006). Wikipedia articles may be linked from a fact's source.
- A photo is shown next to the story, without being mixed with it: its license binds neither the story nor the data (ADR-0080).
- The "About" page and `ATTRIBUTION.md` list every source. The map shows the IGN attribution.

## 5. Site data derived at build time

The site build reads `data/published/` and generates, as static files (`technical-specifications.md`, "Site"):

| Output | Content |
|---|---|
| Place pages | One per place and language |
| District pages | One per district and language |
| `/photos/<place id>-<hash>.webp` | Copy of each photo, `hash` being the first 8 digits of `copy_sha256`: a photo that changes has a new URL |
| `/data/districts.json` | ID, number, names, centroid, count of places, `counts` of places by kind (ADR-0075) |
| `/data/tiles/<geohash>.json` | Places of one geohash cell of precision 6 (about 1.2 × 0.6 km), as `PlaceSummary` (ADR-0015) |
| `sitemap.xml` | All indexable pages (AC-SITE-04) |

`PlaceSummary`: `id`, `slug`, `kind`, `name`, `lat`, `lon`, `teaser_fr`, `teaser_en`, `themes`. Coordinates rounded to 5 decimals. A tile holds both languages, so a tile cached in one language serves the other offline.

In the addresses, the facts and the French stories, the site writes a no-break space instead of an ordinary space before `:`, `;`, `!` and `?`. The published files keep the texts as the sources and the agents gave them (ADR-0054, AC-SITE-30).

## 6. Browser storage

- `localStorage`, key `lieudit:settings`: `{ "version": 1, "data": { "historicalLayer": "<layer id>" } }`, the last historical layer chosen.
- `localStorage`, key `lieudit:not-counted`: `"1"`, set only when the reader stops the counting of their visits on this browser, removed when they allow it again (FS-SITE-9, ADR-0073). A key apart from `lieudit:settings`, which is written whole when the layer changes.
- `sessionStorage`, key `lieudit:map-view`: `{ "lat", "lon", "zoom", "kinds", "expanded" }`, the view of the home page map when the page was last left, until the tab is closed. `kinds` lists the kinds shown. Its center is never within 100 m of a position of the reader: the place opened stands for it, or the view is forgotten when no place was opened (ADR-0078). A malformed value is ignored.
- Service worker caches (`technical-specifications.md`, "Service worker"): pages, assets, tiles, map tiles.
- `sessionStorage`, key `lieudit:refresh`: `"1"`, set by the refresh button just before it reloads the page, and removed as soon as the page is loaded again (ADR-0079).
- The position is never stored, in any storage (AC-SITE-16).
- Unavailable storage: the site works without remembering the layer nor the view of the map.

## 7. Constraints and validation rules

Checked by the pipeline tests on export, and again by the site's content validation, which fails the build (AC-SITE-01):

- every published place has a story in `fr` and in `en`, both `verified`;
- every place has at least one fact other than its `name` (eligibility itself is checked by the pipeline only), and every fact belongs to a published place;
- `kind`, fact `kind`, `themes` and `district` belong to their closed lists;
- coordinates are inside the Paris bounding box (`lat` 48.80 to 48.91, `lon` 2.22 to 2.47) and the place's district polygon (the polygon is checked by the pipeline only: the published districts have no geometry);
- slugs are unique, match the format of section 2, and match `slugs.json`;
- teaser and body lengths respect "Story";
- every `fact_ids` entry of a story's sentences exists among the place's facts;
- no excluded place ID appears in `places.jsonl`;
- every photo belongs to a published monument, has an accepted license, an author unless its license requires no credit, and its file in `photos/`; every file of `photos/` has its record; no excluded photo appears in `photos.jsonl` (AC-SITE-52);
- `src/i18n/fr.json` and `en.json` have exactly the same keys.
