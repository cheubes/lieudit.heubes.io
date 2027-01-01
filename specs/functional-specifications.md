# Functional specifications

Status: approved

## 1. Purpose

A text guide to the invisible heritage of Paris. Wherever the reader stands, or wherever they look on a map, the site tells the short stories of the places around them: who lived behind a facade, what a street used to be called, what a plaque commemorates, what a protected building hides. Each story is written by an LLM from open data facts only, cites them, and is checked against them before publication.

## 2. Context and constraints

- **Open data only.** Every fact comes from an open dataset listed in "Sources" (`technical-specifications.md`), with its license honored (see "Licenses and attribution" in `data-model.md`). No scraping, no copyrighted text.
- **Build-time generation.** Stories are written and verified on the maintainer's machine, by agents of a Claude Code conversation that the pipeline feeds and checks (ADR-0032), then committed to `data/published/`. The site never calls an LLM (ADR-0004).
- **Facts first.** A story says nothing its facts do not support. Free invention, hearsay and the LLM's own knowledge are excluded by construction and checked twice (ADR-0007, `writing-and-verification.md`).
- **Transparency.** Every story says it was written automatically from the sources listed under it, and every fact links to its source (ADR-0018).
- **District by district.** The site is published with the 5th district, then completed one district at a time (ADR-0033). It always says which districts it covers (FS-SITE-10).
- **First version: Paris, text only** (ADR-0003). Audio, other cities and guided walks come later, on the same data.
- **No account, no tracking.** The site works without sign-in, sets no cookies and follows no one. After launch, audience is measured only in aggregate, without cookie and within the consent exemption of the CNIL (FS-SITE-9, ADR-0073). The reader's position never leaves their device (ADR-0017).

## 3. Scope

### In scope

- A pipeline that downloads the sources, builds places and facts, writes and verifies one story per eligible place in French and in English, supports human review, and publishes the result (section 6).
- A static site, in French (default) and English:
  - a home page with a map of Paris and an "Around me" mode (`pages/home-page.md`);
  - one page per place, indexable by search engines (`pages/place-page.md`);
  - one page per district, listing its places (`pages/district-page.md`);
  - an "About" page: method, sources, licenses, credits (`pages/about-page.md`);
  - a legal notice page (`pages/legal-notice-page.md`);
  - a 404 page (`pages/not-found-page.md`).
- Historical maps (19th century, 1950s) next to today's map, on each place page.
- Installation as a PWA, and offline reading of what was already visited.
- Search monitoring from launch (Google Search Console, Bing Webmaster Tools), and aggregate audience measurement after launch (FS-SITE-9).

### Out of scope

- Audio, text-to-speech, guided walks and itineraries (ADR-0003).
- Cities other than Paris. The data model and the URLs allow them later (`data-model.md`).
- Proximity notifications and background location (ADR-0017).
- Photos of streets and plaques, and any generated illustration. Only the monuments have a photo (FS-CONTENT-8, ADR-0080).
- Filtering or browsing by theme. Themes are stored for a later filter (`data-model.md`).
- User contributions, comments, ratings, accounts.
- A back-office of our own, and any measurement that follows a reader across visits or sites (ADR-0073).
- An explicit "download the city" offline pack. Offline covers what was already visited (FS-SITE-6).
- Runtime LLM calls, chat or question answering on the site.
- Dark theme.

## 4. Users and journeys

### Users

- **Walker**: in the street, phone in hand, curious about where they are. Wants the nearest stories in a few seconds, readable standing up, sometimes with a weak connection.
- **Searcher**: arrives on a place page from a search engine ("qui a vécu au 12 rue …", "ancien nom de la rue …"). Wants the answer, its source, and what else is nearby.
- **Planner**: at home, explores a district on the map before going there, or reads about their own street.

### Journeys

1. **Around me**: home page, "Around me", the browser asks for the position, the list of the nearest places appears with distance and direction, a tap opens the place page.
2. **From a search engine**: place page, story, facts and sources, historical maps, nearby places, then the map or the district page.
3. **Explore**: home page, the map of Paris by district, zoom into a district, tap a marker, read the card, open the place page.
4. **Address**: home page, search an address, the map centers on it and lists the nearest places.
5. **Report an error**: place page, "Report an error", a prefilled issue form with the place's identifier.
6. **Change language**: language selector in the header, same page in the other language.

## 5. Content

### FS-CONTENT-1: places

A place is a point of Paris with a story: a protected building, a commemorative plaque, or a street, with its current and former names (`data-model.md`, "Place"). Wikidata adds facts to monuments and streets, among them who the persons a street is named after were (ADR-0048), and creates no place of its own (ADR-0028). Each place belongs to one district (arrondissement).

### FS-CONTENT-2: facts

A fact is one atomic statement from one source record: a date, an architect, a former name, the inscription of a plaque, one sentence of a historical note. Facts keep a link to their source record and the license of their source. Facts are displayed on the place page as they are, never rewritten (FS-CONTENT-4).

### FS-CONTENT-3: stories

- Each published place has one story per language, made of a teaser (one sentence, 140 characters at most) and a story (40 to 160 words).
- The story uses only the facts of its place. Every sentence is backed by at least one fact, and every date, number and name it gives appears in those facts (`writing-and-verification.md`).
- Tone: precise, vivid, sober. No superlative, no "it is said that", no moral judgment, no address to the reader in the imperative. In French, the reader is addressed formally ("vous") when addressed at all (ADR-0041).
- A place whose facts are too thin for a story (eligibility threshold, `writing-and-verification.md`) is not published.

### FS-CONTENT-4: transparency

Every place page shows, under the story:

- a note stating that the text was written automatically from the facts below, and checked against them, with a link to the method on the "About" page (ADR-0018);
- the list of facts, each with its source name and a link to its source record;
- the date of the last update of the data.

### FS-CONTENT-5: corrections

- Each place page has a "Report an error" link to a prefilled GitHub issue form carrying the place identifier and the language.
- A confirmed error is fixed by correcting the facts (a source error is also reported to its producer), by correcting the name of the place (`data/published/corrections.yml`), by regenerating the story, or by excluding the place (`data/published/exclusions.yml`, `data-model.md`).
- A place can be excluded at any time, for any reason (error, privacy, request from a person concerned): it disappears from the site at the next deployment.

### FS-CONTENT-6: living persons

No fact, story or page says where a living person lives or lived. A person linked to a place by residence, ownership or occupation appears only if their date of death is known (ADR-0022), or, for the persons Mérimée names without any date, if the maintainer has validated them one by one (ADR-0035). Public figures honored by a plaque appear as the plaque names them, since the plaque itself is public; nothing is added about their home.

### FS-CONTENT-7: memorial places

A memorial place is a plaque or a place whose facts tell of deaths, deportation, executions, attacks or war victims (detection: `writing-and-verification.md`, "Memorial places"). All memorial places are kept, whatever the date of the events (ADR-0023). Their stories:

- follow a dedicated tone: restraint, the names and words of the inscription, no narrative effect, no hook in the teaser;
- are checked against these rules by a second verifier, dedicated to them, before publication (ADR-0069); a person reads those it doubts.

### FS-CONTENT-8: photos

- The page of a monument shows one photo of it, when Wikimedia Commons has one under an accepted license (`data-model.md`, "Photo"). Other places, and monuments without a photo, show nothing in its stead (ADR-0080).
- The photo comes with its author, its license and a link to its page on Commons. It is reduced, never cropped nor retouched.
- A photo is not a fact: no story rests on it, and the agents never receive it.
- The maintainer looks at the photos before they are published. A photo that is wrong, outdated, or shows people who can be recognized as its subject, is left out (`data/published/photo-exclusions.yml`), as is a photo whose removal is requested.

## 6. Pipeline

The pipeline is a command-line tool, `lieudit`, run by the maintainer (`technical-specifications.md`, "Pipeline").

### FS-PIPE-1: fetch

`lieudit fetch` downloads the full export of each source (or one source with `--source`) into `data/raw/`, and records the URL, the retrieval time, the SHA-256 and the license in a manifest. A failed download keeps the previous files.

### FS-PIPE-2: build

`lieudit build` turns the raw files into places and facts: normalization, merging of records that describe the same place, assignment of districts, splitting of free text into sentence facts, eligibility.

### FS-PIPE-3: write

`lieudit write` runs the writing and the verification of one district, for the eligible places whose facts, prompt or model changed since their last story. Each call checks what the agents wrote and prepares the files of the next step; the `write-stories` skill of Claude Code repeats it until the run is complete (`writing-and-verification.md`, "A data run"). `--unwritten` also takes the `unwritten` stories of the district whose facts are unchanged, written again from attempt 1 (ADR-0072). `--dry-run` reports the stories left and the estimated tokens, and writes nothing.

### FS-PIPE-4: review

`lieudit review` gives the maintainer the stories that a verifier doubts, to read with their facts and the reason of the doubt, and records the maintainer's verdict for each one (`writing-and-verification.md`, "Human review"). Human review is the exception: no sample is read (ADR-0068).

### FS-PIPE-5: export

`lieudit export` adds a district to `data/published/`, or replaces it: places, facts, verified stories, slugs, with their licenses and attribution. The other districts do not change. Two runs on the same inputs give identical files.

### FS-PIPE-7: evaluation

`lieudit eval` writes and verifies the stories of the evaluation set (`writing-and-verification.md`, "Evaluation set") with a given prompt version and model, and compares the results with the reference annotations and with the previous version. Every prompt or model change comes with its evaluation report.

### FS-PIPE-6: stats

`lieudit stats` reports, per district and language: places, eligible places, verified, in review, rejected and unwritten stories, rejection rate of each stage and attempt, rate of doubts of each verifier, retries, the state of the current run, and the average interest of the runs reviewed with scores before ADR-0068.

### FS-PIPE-8: photos

`lieudit photos` finds the photos of the published monuments of a district, keeps those whose license is accepted, and writes their reduced copies and their credits into `data/published/`. It changes no place, fact or story. It also writes a contact sheet, which the maintainer looks at before publishing.

## 7. Site behaviors

### FS-SITE-1: multilingual

- French at the root (`/`), English under `/en/` (ADR-0010). Every page exists in both languages, except the 404 page.
- No detection of the browser language, no automatic redirection.
- The language selector leads to the same page in the other language.
- Every interface text goes through a translation dictionary. Facts are shown in their source language (French), with an English label for their kind on English pages.

### FS-SITE-2: navigation

- Header: logo (home), language selector. Footer: About, licenses, data update date.
- Place pages link to their district page and to their five nearest places. District pages link to all their places. The home page links to the 20 district pages, so every place page is reachable without JavaScript.
- A place page has a "Back to the map" button. It brings back the map as the reader left it, with its center, its zoom, its filter and its size, also after several place pages; the back button of the browser does the same. A reader who did not come from the map gets the map on the place (ADR-0078).

### FS-SITE-3: around me

- Started only by the reader, with the "Around me" button. The browser then asks for the position.
- While active, the position is followed (foreground only) and the list shows the nearest places, up to 20, within 500 m, sorted by distance, each with its distance and a direction arrow. The map follows the reader until they move it by hand.
- The map zooms to show the places of the list around the reader, or around the address searched, as far as the place markers stay drawn. It keeps that zoom while the reader walks (ADR-0081).
- It stops when the reader stops it, leaves the page or hides the tab. When the tab is hidden, the last list stays, and says that the position is no longer followed (ADR-0057).
- Position refused or unavailable: a message, and the address search instead. Position outside Paris: a message saying the guide covers Paris only.
- When part of the places around the reader cannot be loaded, the site tries again by itself, and says that the list may be incomplete as long as it fails (ADR-0077).

### FS-SITE-4: map

- Map of Paris. At district level, one marker per district with its number of places. Closer, one marker per place, whose shape and color tell its kind (`style-guide.md`).
- A filter by kind of place, over the map: monuments, plaques and streets, all shown at first. It applies to the place markers, to the counts of the districts, and to the lists of "Around me" and of the address search. At least one kind stays shown. The choice is kept for a return to the map only (ADR-0075, ADR-0078).
- A button expands the map of the home page to the whole window, and reduces it again. "Around me", its list and the filter stay usable there (ADR-0076).
- A tap or click on a marker opens a card: name, kind, teaser, link to the place page.
- Address search: suggestions as the reader types, limited to Paris. Choosing one centers the map and lists the nearest places as in FS-SITE-3.

### FS-SITE-5: historical maps

On each place page, a small map centered on the place, with a control to switch between today's map, the aerial photographs of 1950–1965 and the État-major map (1820–1866), each labeled with its name and dates. The control works with the keyboard.

### FS-SITE-6: offline and installation

- The site can be installed on the home screen (web app manifest).
- After a first visit, the home page and the interface work offline. Place pages, with their photo, and map data already visited are readable offline, also after a new version of the site. "Around me" works offline on the areas already loaded, with an offline notice. Map backgrounds not yet loaded stay blank.
- Installed on the home screen, the site has a button in its header that refreshes the page and its data, since there is no reload button of the browser there. It brings a new version of the site if there is one, and keeps the content readable offline (ADR-0079).

### FS-SITE-7: privacy

- No cookie, no advertising, no third-party script. The audience measurement of FS-SITE-9 is sent by the site's own code.
- The position is used in the browser only: never sent, never stored, never measured (ADR-0017). The places and the map tiles of its area are requested from the site's host and from the IGN Géoplateforme, which can tell the area, not the coordinates; the "About" page says so.
- The view of the map is kept in the tab, on the device, to come back to it. When it is centered on the reader, the place opened is kept instead of the position (ADR-0078). The "About" page says so.
- The external requests are to the IGN Géoplateforme (map tiles, and the text typed in the address search), and, once FS-SITE-9 is enabled, to the audience measurement service. The "About" page says so.

### FS-SITE-8: accessibility

WCAG 2.2 AA. Everything works with the keyboard and a screen reader. The map is never the only way to reach a place: the "Around me" list, the district pages and the nearby places carry the same content as text. Information is never given by color alone.

### FS-SITE-9: usage measurement

Two levels (ADR-0073):

- **From launch, without anything on the site**: Google Search Console and Bing Webmaster Tools, verified by DNS records, with the sitemap submitted. They show the searches that lead to the site, the pages shown and clicked, and indexing errors. Together with `lieudit stats` and the error reports, they are the V1 monitoring.
- **After launch** (implementation plan, step 17): an aggregate audience measurement, without cookie or storage on the device, hosted in the EU, configured to fall within the consent exemption of the CNIL:
  - measured: page views (path only, without query string or fragment), the referring site, the country, the device type, and these events: "Around me" started, address search used (without its text), historical layer changed (its ID), "Report an error" clicked, offline fallback page shown;
  - never measured: the position, the text typed, any identifier of the reader across visits or sites;
  - retention: 25 months at most, enforced by the service;
  - the "About" page explains what is measured and why, and offers a control to stop counting one's visits on that browser.

The measurement serves two purposes only: knowing which places are read, to prioritize reviews and regenerations, and knowing how readers arrive (search, "Around me", address).

### FS-SITE-10: coverage

While some districts have no published place, the site says so (ADR-0033):

- the home page names the districts covered, and the list of districts marks the others as coming soon;
- "Around me" and the address search, when they find nothing nearby, recall the districts covered;
- the page of a district without any place says it, and is neither indexed nor listed in the sitemap.

These texts come from the published data: they change by themselves with each district, and disappear once the 20 districts are covered.

## 8. Acceptance criteria

Each criterion has a stable ID and a tag stating how it is verified:

- `[test]`: automated test without network (pytest for the pipeline, Vitest for the site).
- `[e2e]`: Playwright test on the built site, network mocked except the site itself.
- `[live]`: automated test against real external services (sources, IGN), run locally only. No automated test calls a language model (ADR-0032).
- `[manual]`: checked by hand.
- `[retired]`: no longer applies. The ID is kept and never reused; the entry states which ADR retired it.

### Pipeline

- **AC-PIPE-01** [test] Given a source export, when `fetch` runs, then the file is stored under `data/raw/<source>/<date>/` and the manifest records its URL, retrieval time, SHA-256 and license.
- **AC-PIPE-02** [test] Given a download that fails, when `fetch` runs, then it exits with a non-zero status and the previous files and manifest entry of that source are kept.
- **AC-PIPE-03** [test] Given synthetic raw files of every source, when `build` runs, then every place has an ID, a kind, a name, coordinates and a district, and every fact has a source record, as defined in `data-model.md`.
- **AC-PIPE-04** [test] Given a Mérimée record and a Wikidata item carrying the same Mérimée reference, when `build` runs, then they form one place holding the facts of both.
- **AC-PIPE-05** [retired] Geocoding of the records without coordinates. Retired by ADR-0031.
- **AC-PIPE-06** [test] Given a free-text field of several sentences, when `build` runs, then each sentence becomes one fact keeping the source record ID, and abbreviations such as "J.-C." or "St." do not split a sentence.
- **AC-PIPE-07** [test] Given a place whose narrative facts are under the eligibility threshold, even with other facts that bring its total above it, then it is marked ineligible and `write` sends nothing for it.
- **AC-PIPE-08** [test] Given a place listed in `exclusions.yml`, then it is neither written nor exported.
- **AC-PIPE-09** [test] Given the same inputs, when `export` runs twice, then the files of `data/published/` are byte-identical, sorted by ID.
- **AC-PIPE-10** [test] Given a published place whose name changes, when `export` runs, then its slug does not change.
- **AC-PIPE-11** [test] `export` writes the license and attribution files of `data/published/`, and the attribution lists every source used by a published fact.
- **AC-PIPE-12** [test] Given a record without coordinates, or whose coordinates fall outside Paris, then it is dropped and the reason recorded.
- **AC-PIPE-13** [test] Given a Wikidata person linked to a place by residence, ownership or occupation, without a date of death, then no fact about that person is created, and the reason is recorded.
- **AC-PIPE-14** [test] Given a plaque whose period or honored persons are in the memorial values, or a place of any kind with a fact that contains an expression of the memorial list, or with the theme `war-and-resistance`, then the place is flagged as memorial; given a place with none of them, such as a plaque that only says where a person died, then it is not.
- **AC-PIPE-15** [test] Given a Wikidata item that is a street, with the name of a current street and coordinates within 100 m of its footprint, when `build` runs, then its facts join that `street` place; given the same name farther away, another class or no matching name, then the item is dropped with the reason and no place is created.
- **AC-PIPE-16** [test] Given published districts, when `export` runs for another district, then the places, facts and stories of the others are unchanged, and no story of an unexported district is written.
- **AC-PIPE-17** [test] Given a person that Mérimée links to a monument, when `build` runs, then a fact names them only if the list of validated persons holds that person for that record; otherwise no fact is created and the reason is recorded.
- **AC-PIPE-18** [test] Given a Wikidata street item attached to a `street` place, naming in P138 a human and a non-human, when `build` runs, then each statement of the human among the namesake properties gives one narrative `namesake` fact of the street, beginning with the person's name and sourced to the person's item, whether or not `paris-streets` gives an origin of the name; the non-human gives none; given an item that is not attached to a street, then its namesakes give no fact.
- **AC-PIPE-19** [test] Given a namesake who is a woman, or a man, and an occupation or position that has a French female form, or male form, then the fact uses the form of the namesake's gender; given a value without that form, or a namesake whose gender is neither, then the fact uses the French label.
- **AC-PIPE-20** [test] Given two Wikidata downloads holding the same statements in a different order, when `build` runs on each, then the facts and their IDs are the same.
- **AC-PIPE-21** [test] Given a Mérimée historical note or description with `£` between two paragraphs or at its end, when `build` runs, then no fact holds `£`.
- **AC-PIPE-22** [test] Given a monument or a plaque whose source name has a bare capital ("Ecole"), its article in parentheses at the end or a line break, when `build` runs, then its place has the name that French typography gives; given a place listed in `corrections.yml`, then it has the name of this file.
- **AC-PIPE-23** [test] Given a Wikidata resident of a place that is not a human, when `build` runs, then no fact about it is created, and the reason is recorded.
- **AC-PIPE-24** [test] Given a place whose English story alone has the theme `war-and-resistance`, when `export` runs, then the place has the themes of its French story and this one; the other themes of the English story are left out.
- **AC-PIPE-25** [test] Given the work database held by another `lieudit` command, when a command opens it, then it waits until the other one releases it; given a database still held after `DATABASE_LOCK_WAIT_SECONDS`, then the command fails with a one-line message.
- **AC-PIPE-26** [test] Given a published monument whose Wikidata item has an image under an accepted license, when `photos` runs for its district, then `data/published/` holds its reduced copy, which fits in 960 × 960 px with the proportions of the original, and its record with its author, its license and its page on Commons; the places, facts and stories are unchanged.
- **AC-PIPE-27** [test] Given an image whose license is not accepted, that requires a credit and names no author, that is neither a JPEG nor a PNG file, or that is under 600 px on its longest side, when `photos` runs, then the place has no photo, and the reason is printed.
- **AC-PIPE-28** [test] Given a photo listed in `photo-exclusions.yml`, when `photos` runs, then its copy and its record leave `data/published/`.
- **AC-PIPE-29** [test] Given photos unchanged on Commons, when `photos` runs again, then it downloads none of them and the published files are byte-identical; given a request that fails, then it exits with a non-zero status and the published files are unchanged.
- **AC-PIPE-30** [test] Given a place with a photo that is no longer published, when `export` runs, then its photo and its record leave with it, and those of the other places are kept.
- **AC-PIPE-31** [test] Given an author written in HTML by Commons, when `photos` runs, then the record holds its text only.

### Writing and verification

- **AC-WRITE-01** [test] Given an eligible place, when `write` prepares its batch, then its item holds the facts of that place only, with its key and language, and the instructions file is the one of the current prompt version.
- **AC-WRITE-02** [test] Given `--dry-run`, when `write` runs, then it reports the number of stories and batches left and the estimated tokens, and writes no file.
- **AC-WRITE-03** [test] Given a place whose facts, prompt version and model are unchanged since its verified story, and whose story passes the current checks, when `write` runs, then no batch holds it and its story is kept.
- **AC-WRITE-04** [test] Given a place whose facts changed, when `write` runs, then its story is written again.
- **AC-WRITE-05** [test] Given a writer output with a sentence citing no fact or an unknown fact ID, then the deterministic checks reject it.
- **AC-WRITE-06** [test] Given a sentence giving a number or a year absent from its cited facts, then the deterministic checks reject it.
- **AC-WRITE-07** [test] Given a teaser over 140 characters or a story outside 40 to 160 words, then the deterministic checks reject it.
- **AC-WRITE-08** [test] Given a verifier answer marking any sentence as not supported, then the story is rejected with the verifier's reasons.
- **AC-WRITE-09** [test] Given a rejected story, then `write` retries at most twice with the rejection reasons, then marks the place `unwritten` for that language.
- **AC-WRITE-10** [test] Given a place with a verified story in one language only, when `export` runs, then the place is not published.
- **AC-WRITE-11** [test] Every exported story records its model, prompt version, generation date and verification result.
- **AC-WRITE-12** [test] Given a fact whose text looks like an instruction, when `write` prepares the batch, then the text is only a JSON string of the input file, and the instructions file is unchanged.
- **AC-WRITE-13** [retired] Retired by ADR-0068: no sample is reviewed.
- **AC-WRITE-14** [retired] Retired by ADR-0068: no interest score is recorded. Replaced by AC-WRITE-24.
- **AC-WRITE-15** [retired] Retired by ADR-0069: memorial stories are checked by the memorial verifier. Replaced by AC-WRITE-23.
- **AC-WRITE-16** [test] Given the evaluation set, two prompt versions and synthetic agent outputs, when `eval` runs, then the report gives, for each version, the rejection rate, the agreement with the reference annotations, the control errors missed, and the places whose result changed.
- **AC-WRITE-17** [test] Given a run stopped at any step, with output files missing, unreadable or incomplete, when `write` runs again, then it keeps the valid results, counts no attempt for the missing ones, and prepares again only what is left.
- **AC-WRITE-18** [test] The models of the agent definitions are those of `config.py`, and the only tools of these agents are `Read` and `Write`.
- **AC-WRITE-19** [test] Given a street whose name joins several people with "et", and a story whose body names one of them only, or names them only within the full name of the street, then the deterministic checks reject it.
- **AC-WRITE-20** [test] Given a teaser or a sentence of the body that holds two sentences, or a sentence of the body that does not end with `.`, `!`, `?` or `…`, then the deterministic checks reject the story; given a full stop after an abbreviation, initials or capitals, inside a quote or inside the translation in parentheses that follows it, then they do not.
- **AC-WRITE-21** [test] Given a verified story whose facts are unchanged and that fails a deterministic check, when `write` runs, then the story is written again; given a verified story that passes them, then it is not.
- **AC-WRITE-22** [test] Given a verifier answer with an `uncertain` verdict and no `partly-supported` or `not-supported` one, then the story takes the status `needs-review`, costs no attempt, is not written again by `write`, and is not exported, while the other places of the district are; given an answer with both an `uncertain` and a `not-supported` verdict, then the story is rejected.
- **AC-WRITE-23** [test] Given a story of a memorial place that the verifier does not reject, then `write` prepares its memorial verification, and the story is `verified` only when every memorial judgment is `compliant`: a `not-compliant` judgment rejects it with its reasons, an `uncertain` one puts it in `needs-review`. Given a place memorial only through the theme `war-and-resistance`, then no memorial verification is prepared.
- **AC-WRITE-24** [test] Given a story in `needs-review`, when the maintainer's verdict is recorded, then it is written in `data/published/reviews/` with the place ID, the language, the verdict, the sentences and the note, and the story becomes `verified` for `ok` and `rejected` for `error`.
- **AC-WRITE-25** [test] Given an `unwritten` story whose facts are unchanged, when `write --unwritten` starts a run of its district, then the story is written again from attempt 1, with neither the rejected stories nor their reasons in the writer input; when `write` starts a run without the option, then it is not.

### Site

- **AC-SITE-01** [test] Given published data where a place lacks a language, a slug is duplicated, a kind is unknown or a district is invalid, then the content validation fails the build.
- **AC-SITE-02** [e2e] The home, place, district and About pages exist at their French URL and their English URL under `/en/`, and the language selector leads to the same page in the other language.
- **AC-SITE-03** [e2e] Every page except the 404 has a canonical link, `hreflang` links for `fr`, `en` and `x-default`, and Open Graph tags as defined in "SEO" (`technical-specifications.md`).
- **AC-SITE-04** [test] The sitemap lists every place page and the page of every district with a published place in both languages, the home and About pages, and not the 404 page.
- **AC-SITE-05** [e2e] A place page shows the name, kind, district, teaser, story, the automatic writing note, every fact with its source link, the five nearest places and the "Report an error" link prefilled with the place ID and language.
- **AC-SITE-06** [e2e] A district page lists every published place of the district, each linking to its page.
- **AC-SITE-07** [e2e] On the home page, the map shows district markers with their counts when zoomed out, and place markers from the tiles of the visible area when zoomed in past the threshold of `pages/home-page.md`.
- **AC-SITE-08** [e2e] Given a mocked position in Paris, when the reader starts "Around me", then the list shows the nearest places within 500 m, at most 20, sorted by distance, each with its distance and direction, and the map centers on the position.
- **AC-SITE-09** [e2e] Given the position is refused, when the reader starts "Around me", then a message explains it and the address search gets the focus, without any error in the console.
- **AC-SITE-10** [e2e] Given a mocked position outside Paris, then a message says the guide covers Paris only, and the map shows Paris.
- **AC-SITE-11** [test] Distance, direction and the selection of the nearest places are correct on reference cases, including both sides of the Seine and the edge of a tile.
- **AC-SITE-12** [test] The tile of a coordinate and its eight neighbors are computed correctly, including at tile corners.
- **AC-SITE-13** [e2e] Given mocked geocoding answers, when the reader types an address and picks a suggestion, then the map centers on it and the list shows the nearest places.
- **AC-SITE-14** [e2e] On a place page, the historical map control switches between its layers, shows each layer's name and dates, and works with the keyboard.
- **AC-SITE-15** [e2e] During the end-to-end scenarios, the site sends requests only to its own origin, to the IGN Géoplateforme hosts listed in `technical-specifications.md` and, in the scenarios where audience measurement is enabled, to its host.
- **AC-SITE-16** [e2e] After "Around me" ran, neither the browser storage nor the service worker caches hold the position, and no request carries it.
- **AC-SITE-17** [e2e] Given a visit of the home page and a place page, then offline: the place page reloads, the home page loads, "Around me" lists the places of the tiles already loaded with the offline notice.
- **AC-SITE-18** [e2e] The web app manifest has a name, icons, a start URL and a display mode, and the service worker is registered and controls the page after reload.
- **AC-SITE-19** [manual] The home, place and district pages pass a keyboard and screen reader check (VoiceOver on iOS and macOS) and score at least 95 in Lighthouse accessibility, on mobile and desktop.
- **AC-SITE-20** [manual] On a phone in Paris, with real GPS over a mobile network, "Around me" lists the places within 200 m in under 3 seconds after the position is granted.
- **AC-SITE-21** [e2e] With JavaScript disabled, place, district and About pages show their full content: story, facts, sources, links.
- **AC-SITE-22** [manual] The place page reaches a Largest Contentful Paint under 2.5 s in Lighthouse mobile.
- **AC-SITE-23** [e2e] Given audience measurement enabled, then the site sends only the page views and events listed in FS-SITE-9, and no request to the measurement host carries a coordinate, the text typed in the search, or the query string or fragment of the page.
- **AC-SITE-24** [e2e] Given a reader who used the control of the "About" page to stop counting their visits, then no request reaches the measurement host on any page, after reload too.
- **AC-SITE-25** [test] Given a build without the measurement configuration, then no page holds the measurement endpoint.
- **AC-SITE-26** [manual] The site is verified in Google Search Console and Bing Webmaster Tools, and its sitemap is submitted and read without error.
- **AC-SITE-27** [manual] The measurement service is configured with a data retention of 760 days, a private dashboard, no import and no shared access, and collects only the referrer, the screen size, the country and the visits, as written in the "About" page.
- **AC-SITE-28** [e2e] The legal notice page exists in French and in English, and the footer of every page links to it.
- **AC-SITE-29** [e2e] Given published places in one district only, then the home page names that district, marks the 19 others as coming soon, and "Around me" without any place within 500 m recalls the district covered; given places in the 20 districts, then none of these texts appears.
- **AC-SITE-30** [test] Given an address, a fact or a French story with an ordinary space before `:`, `;`, `!` or `?`, then the site shows a no-break space there; given an English story, or one of these signs without a space before it, then the text is unchanged.
- **AC-SITE-31** [e2e] While MapLibre has not loaded, "Around me" lists the nearest places and the address search gives suggestions on the home page; a place page links no style sheet of MapLibre before its map comes into view.
- **AC-SITE-32** [e2e] On a place page, the scroll wheel over the map scrolls the page and leaves the zoom of the map unchanged, and the map says which gesture moves it.
- **AC-SITE-33** [e2e] Given "Around me" following a mocked position, when the page is hidden, then the position is no longer followed, the list stays with a message saying so, and the "Around me" button starts it again.
- **AC-SITE-34** [e2e] With JavaScript disabled, the home page shows neither the "Around me" button, nor the search field, nor the map, but a text saying that they need JavaScript, with a link to the list of districts.
- **AC-SITE-35** [e2e] Given a page and map tiles stored by the service worker, when a new build of the worker activates, then they are still stored, with the hashed files of the earlier build that the page loads, and the hashed files that no stored page loads are deleted; a tile of places that answers 404 leaves the cache.
- **AC-SITE-36** [test] Given two published places with the same name, then their pages have different titles: with their addresses, and the start of their inscriptions when the address is shared too; an address in capitals is put in lower case as on a street sign.
- **AC-SITE-37** [test] In the sitemap, a place page has as `lastmod` the day its story was written in the language of the page, a district page the latest of its places, and the other pages have none.
- **AC-SITE-38** [e2e] On the English About page, the sources table gives the English names of the sources with their French titles, and the publishers and licenses in English; on a phone, the table can be reached and scrolled with the keyboard.
- **AC-SITE-39** [test] Given the places of a tile whose file would exceed 60 kB, then the build fails and names the tile.
- **AC-SITE-40** [e2e] On a phone with a touch screen, one finger over the map of a place page scrolls the page, leaves the map where it was and shows the two-finger message; on the home page, a tap on a place marker opens its card.
- **AC-SITE-41** [e2e] On the home page, given a kind turned off in the filter, then the map shows neither its places nor its share of the district counts, a district left without any place has no marker, the open card of a hidden place closes, the last kind shown cannot be turned off, and every kind is shown again after reload.
- **AC-SITE-42** [e2e] Given a kind turned off in the filter, then the lists of "Around me" and of the address search hold the nearest places of the other kinds, up to 20, also after the position is no longer followed; when the filter hides every place within 500 m, a message says so.
- **AC-SITE-43** [e2e] On the home page, on a phone and on a desktop, the button of the map expands it to the whole window and `Esc` or the same button reduces it, with the same center and zoom; while it is expanded, the kind filter and "Around me" work, and the rest of the page cannot take the focus; given a refused position, the map is reduced and the address search gets the focus.
- **AC-SITE-44** [e2e] Given a tile around the position that fails once, then "Around me" adds its places to the list without any action of the reader; given a tile that keeps failing, then the list shows the places of the others with a message saying that it may be incomplete, and the message leaves once the tile loads.
- **AC-SITE-45** [e2e] Given a map moved, zoomed, filtered and expanded, when the reader opens a place then comes back, with the browser or with the "Back to the map" button after a second place, then the map has the same center, zoom, filter and size; after a reload or from the logo, it starts again on Paris.
- **AC-SITE-46** [e2e] Given a reader who lands on a place page, then its "Back to the map" button opens the map centered on the place, and its link does so without JavaScript.
- **AC-SITE-47** [e2e] Given a map centered on the reader by "Around me", also once it is stopped, when they open a place, then no storage holds their position, and the map they come back to is centered on that place.
- **AC-SITE-48** [e2e] Given the site installed on the home screen, then the header has a refresh button, which shows the places as they are online instead of the copies of the device, and keeps the center, the zoom and the filter of the map; in a browser tab, or offline, there is no such button.
- **AC-SITE-49** [e2e] Given a refresh during which the data cannot be reached, then the places already loaded are still listed.
- **AC-SITE-50** [e2e] Given a monument with a photo, then its page shows it with an alternative text, its author, its license and a link to its page on Commons, also without JavaScript, from the site's own origin; given a place without a photo, then its page has neither a photo nor an empty frame.
- **AC-SITE-51** [e2e] Given a visit of a place page with a photo, even the first page visited, then offline the page reloads with its photo.
- **AC-SITE-52** [test] Given a photo record without its file, a file without its record, a record of an unknown place, of an excluded photo or with a license out of the list, then the content validation fails the build.
- **AC-SITE-53** [e2e] On a phone and on a desktop, given places around a mocked position, when the reader starts "Around me" or picks an address, then the map stays centered on that point, between zoom 15 and 17, and shows every place of the list that this range allows, outside the panel; a change of the filter chooses the zoom again, unless the reader has moved or zoomed the map; a new position keeps the zoom, and "Recenter" chooses it again.

### Live

- **AC-LIVE-01** [live] Each source export answers, and its header or first records hold the fields the source adapter reads.
- **AC-LIVE-02** [live] Each map layer of the place page answers a tile request for central Paris.
- **AC-LIVE-03** [retired] Geocoding batch endpoint. Retired by ADR-0031.
- **AC-LIVE-04** [retired] Writing and verifying two synthetic places through the API. Retired by ADR-0032.
- **AC-LIVE-05** [live] The address search endpoint, called with the parameters of the site, answers the beginning of a known Paris address with that address first, its text and its coordinates in Paris, and allows requests from any origin.
- **AC-LIVE-06** [live] Wikidata gives the image of a known monument of Paris, and Wikimedia Commons gives its address, size, author and license.

## 9. Open questions

The proof of concept (implementation plan, step 1) resolved Q2 to Q8, and ADR-0052 settled Q9. No question is open.
