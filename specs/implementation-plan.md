# Implementation plan

Status: approved. Implements [technical-specifications.md](technical-specifications.md).

Each step lists the acceptance criteria it delivers (`Delivers`, from [functional-specifications.md](functional-specifications.md)) and its exit condition (`Done when`). A step is checked only when its exit condition holds. `scripts/check_traceability.py` reads this file: every criterion is delivered by exactly one step, and the `[test]`, `[e2e]` and `[live]` criteria of checked steps must be cited by tests.

From step 3 on, every step ships its code with its tests, and all local checks pass before it is checked. Steps 5 to 9 build the pipeline, steps 10 to 14 the site, on synthetic data. Step 15 is the first real run.

## [x] 1. Proof of concept

Throwaway scripts, outside the repository. They resolve open questions Q2 to Q8:

- download each source, record its export URL, fields, license and Paris counts (Q2);
- run the Wikidata queries with a first class allowlist and measure the volume (Q3);
- build the places and facts of the 5th district by hand-written code, and set the eligibility thresholds on them (Q4);
- display the candidate historical layers at zoom 16 to 18 in three Paris locations, choose the Plan IGN style, check the APUR plans (Q5);
- write and verify 30 places of the 5th district in both languages with agents of a conversation (ADR-0032), review them by hand, record the tokens used, the rejection rate and the error rate (Q6);
- build an Astro site of 25,000 synthetic pages, measure the time and the artifact size (Q7);
- test the autocompletion and geocoding endpoints restricted to Paris (Q8);
- measure the share of memorial plaques and of Wikidata persons without a date of death in Paris, to size the full memorial review and the living persons filter.

Delivers: none.

Done when: Q2 to Q8 are resolved and removed, and the specifications are updated with the results.

## [x] 2. Specification approval

The maintainer reviews every specification and ADR, and approves them. Q9 stays open until step 16.

Delivers: none.

Done when: no open question remains except Q9, every specification is `approved` and every ADR `accepted`.

## [x] 3. Repository scaffold

`pipeline/` (`pyproject.toml`, `.python-version`, CLI skeleton with its tests), `site/` (Astro project, tokens, fonts, icons, `BaseLayout` with header and footer, i18n, pages to views pattern), `scripts/check.sh`, `.gitignore`, `LICENSE`, `README.md`.

Delivers: none.

Done when: `uv run lieudit --help` and `npm run dev` work, and all local checks pass, coverage threshold included.

## [x] 4. Continuous integration

`ci.yml` without the `deploy` job, `dependabot.yml`, `scripts/check_traceability.py`, issue and pull request templates.

Delivers: none.

Done when: every job passes on a pull request.

## [x] 5. Sources and `fetch`

The five adapters, downloads, manifest, synthetic extracts of each source, live test harness.

Delivers: AC-PIPE-01, AC-PIPE-02, AC-LIVE-01.

Done when: the criteria are covered and all checks pass.

## [x] 6. `build`: places and facts

Normalization, templates, sentence splitting, merging, districts, eligibility, exclusions.

Delivers: AC-PIPE-03, AC-PIPE-04, AC-PIPE-06, AC-PIPE-07, AC-PIPE-08, AC-PIPE-12, AC-PIPE-13, AC-PIPE-14, AC-PIPE-15, AC-PIPE-17.

Done when: the criteria are covered, all checks pass, and `build` on the real sources reports counts consistent with the proof of concept.

## [x] 7. `write`: runs and writer batches

Prompts `writer-1`, batch files, steps of a run with resume, dry run, input hash, the agent definitions and the `write-stories` skill.

Delivers: AC-WRITE-01, AC-WRITE-02, AC-WRITE-03, AC-WRITE-04, AC-WRITE-12, AC-WRITE-17, AC-WRITE-18.

Done when: the criteria are covered and all checks pass.

## [x] 8. Verification and retries

Deterministic checks, verifier prompt `verifier-1`, retries with `retry-1`, statuses.

Delivers: AC-WRITE-05, AC-WRITE-06, AC-WRITE-07, AC-WRITE-08, AC-WRITE-09.

Done when: the criteria are covered and all checks pass.

## [x] 9. `review`, `export`, `stats` and `eval`

Review files and recording of the verdicts, with interest scores and the memorial review, published files by district, slugs, attribution, statistics, evaluation command, and the evaluation set with its control errors.

Delivers: AC-PIPE-09, AC-PIPE-10, AC-PIPE-11, AC-PIPE-16, AC-WRITE-10, AC-WRITE-11, AC-WRITE-16.

Done when: the criteria are covered, all checks pass, the evaluation set is annotated, and a trial of 10 places of the 5th district goes through `write`, `review` and `export` on the maintainer's machine.

## [x] 10. Site content loading and validation

Content loader of `data/published/`, Zod schemas, `content.test.ts`, e2e fixtures (`site/e2e/fixtures/published/`), `LIEUDIT_DATA_DIR`.

Delivers: AC-SITE-01.

Done when: the criterion is covered and all checks pass.

## [x] 11. Static pages and SEO

Place, district, About, legal notice, offline and 404 pages, nearby places, `AiNote`, `FactList`, sitemap, SEO tags, structured data.

Delivers: AC-SITE-02, AC-SITE-03, AC-SITE-04, AC-SITE-05, AC-SITE-06, AC-SITE-21, AC-SITE-28.

Done when: the criteria are covered and all checks pass.

## [x] 12. Home page: map, "Around me", search

MapLibre setup, districts and tiles endpoints, markers, cards, geolocation, list, address search, coverage texts, Playwright mocks of the Géoplateforme.

Delivers: AC-SITE-07, AC-SITE-08, AC-SITE-09, AC-SITE-10, AC-SITE-11, AC-SITE-12, AC-SITE-13, AC-SITE-15, AC-SITE-16, AC-SITE-29, AC-LIVE-05.

Done when: the criteria are covered and all checks pass.

## [x] 13. Historical maps

Place page map, layers, layer control, remembered choice.

Delivers: AC-SITE-14, AC-LIVE-02.

Done when: the criteria are covered and all checks pass.

## [x] 14. PWA and offline

Manifests, PWA icons, service worker and its build script, offline pages and notice.

Delivers: AC-SITE-17, AC-SITE-18.

Done when: the criteria are covered and all checks pass.

## [x] 15. First data run: the 5th district

Before the run, on stories written with the current prompts:

- the maintainer gives an interest score to the stories of 30 places of the 5th district;
- five people read 10 of them on a phone, in the street, and say what they found worth reading;
- the prompts and the eligibility threshold are changed if these readings call for it, with an evaluation report.

The facts on the namesakes of streets (ADR-0048) are built before the data run, which writes again the stories whose facts they change.

Then, the data run itself, after a dry run approved by the maintainer, review of 50 stories per language, full review of its memorial places, fixes, export, data run pull request. The time and tokens it took are written in the pull request: they set the pace of step 18.

Delivers: AC-PIPE-18, AC-PIPE-19, AC-WRITE-19.

Done when: the scores and the readings in the street are recorded, the review meets the publication gate, and the data run is merged.

Recorded: the interest scores are in `data/published/reviews/`. The maintainer reported on 2026-12-15 that the readings in the street by five people were done and their results satisfactory, with no change to the prompts or the eligibility threshold. The data run was merged in #22.

## [x] 16. Publication

Q9 settled, legal notice completed, `deploy` job, custom domain, repository settings, README status, manual checks on the deployed site.

The fixes of the audit of 2026-12-16 come first: Wikidata fact IDs that do not depend on the order of the answer (ADR-0053), French no-break spaces (ADR-0054), checks that a teaser and a sentence are one sentence, which also apply to the verified stories (ADR-0055), and the data run that writes again the stories of the 5th district they make stale, with its review. Then the improvements of the site: MapLibre loaded apart from the controls of the home page and from the first paint of the place page; a place page that scrolls over its map (ADR-0056); an "Around me" list that survives a lock of the screen (ADR-0057), and arrows that turn the short way; a home page that says what needs JavaScript instead of showing inert controls; offline content that outlives the deployments (ADR-0058), before step 18 deploys one district at a time. Then SEO and displayed content: titles told apart when places share a name (ADR-0059); place pages described as articles about their place (ADR-0060), and dated sitemap entries; the sources of the English About page in English, in a table that scrolls with the keyboard. Then the data: place names written as French typography does, and corrected when a source is wrong (ADR-0061), with two slugs recomputed before the site goes live (ADR-0064); no animal among the residents of a place (ADR-0062); themes that agree with the memorial status (ADR-0063). Then evaluation and scale: a build that fails on a tile over its size limit (ADR-0065); touch scenarios on an emulated phone (ADR-0066); six streets named after people in the evaluation set (ADR-0067).

Delivers: AC-PIPE-20, AC-PIPE-21, AC-PIPE-22, AC-PIPE-23, AC-PIPE-24, AC-WRITE-20, AC-WRITE-21, AC-SITE-19, AC-SITE-20, AC-SITE-22, AC-SITE-26, AC-SITE-30, AC-SITE-31, AC-SITE-32, AC-SITE-33, AC-SITE-34, AC-SITE-35, AC-SITE-36, AC-SITE-37, AC-SITE-38, AC-SITE-39, AC-SITE-40.

Done when: the site is live on its domain and the four manual criteria have been checked on it.

Recorded: the site is live on `lieudit.heubes.io` since 2026-12-23, deployed by the `deploy` job (#59). The host's address in the legal notice matches GitHub's privacy statement in force since 2026-04-27. Lighthouse 13.9.1 on the deployed site gives 100 in accessibility to the home, place and district pages, on mobile and desktop (AC-SITE-19), and a Largest Contentful Paint of 0.9 s to the place page on mobile (AC-SITE-22). The maintainer reported on 2026-12-23 that the keyboard and VoiceOver check on iOS and macOS (AC-SITE-19) and "Around me" on a phone in Paris (AC-SITE-20) are satisfactory, and that the site is verified in Google Search Console and Bing Webmaster Tools with its sitemap submitted (AC-SITE-26).

## [x] 17. Audience measurement

Some weeks after launch, once the maintainer confirms the need. The maintainer confirmed it on 2026-12-30, with a free service (ADR-0073). GoatCounter account, `analytics.ts`, events, opt-out control on the "About" page, updated privacy section, e2e scenarios with the host mocked.

Delivers: AC-SITE-23, AC-SITE-24, AC-SITE-25, AC-SITE-27.

Done when: the criteria are covered, all checks pass, and AC-SITE-27 has been checked on the service's settings.

Recorded: the GoatCounter site `christopheio` measures the deployed site, its endpoint in the repository variable `ANALYTICS_ENDPOINT`. The maintainer reported on 2026-12-30 that its settings are those of AC-SITE-27: data retention of 760 days, private dashboard, referrer, screen size, country and sessions collected, User-Agent, region and language not collected.

## [x] 18. The other districts

One data run and one pull request per district, each with its dry run, the maintainer's verdicts on its doubtful stories, and its export. The maintainer chooses the order. It can start as soon as steps 16, 19 and 20 are done, before step 17. The districts are written in waves of three at once, each in its own conversation, then published one at a time (ADR-0070): a `lieudit` command first waits while another one holds the work database.

Delivers: AC-PIPE-25.

Done when: the 20 districts are published.

## [x] 19. Second version of the writer prompts

Before step 18, so that the other districts are written once. `writer-2` in both languages, for what the audit of 2026-12-16 found in the stories of the 5th district:

- centuries in Roman numerals in the French stories (`writing-and-verification.md`, section 4): `writer-1` asks for dates exactly as in the facts, and 32 centuries out of 109 are written "17e siècle";
- no sentence that speaks of its own sources ("Les faits…", "the facts…"), which the reader does not see as such;
- no French term left without its translation in the English stories, apart from names and quoted inscriptions.

The change follows section 9 of `writing-and-verification.md`: the evaluation set is run with `writer-1`, which has no reference measure yet, then with `writer-2`, and the two reports are compared. Then one data run writes the 5th district again, with its dry run, the maintainer's verdicts on its doubtful stories, and its export. Step 20 comes first, so that `writer-2` is measured and run with the verifiers of the other districts.

Delivers: none.

Done when: the evaluation report is accepted by the maintainer, and the 5th district is published with `writer-2`.

## [x] 20. Review by exception

Before the evaluation of step 19. The maintainer no longer reviews a sample: only the stories that a verifier doubts (ADR-0068), and the tone of memorial stories is checked by a dedicated verifier (ADR-0069).

- `verifier-2`, with the verdict `uncertain`, and `memorial-verifier-1`; the stage `m` of a run and the status `needs-review`;
- `review` that lists the stories in `needs-review`, and records verdicts without an interest score; `export` without publication gate nor memorial verdicts; `stats` with the rates of doubts;
- the field `memorial_verifier_prompt_version` of a published story, in the pipeline and in the site schema;
- the six control errors of tone of the evaluation set;
- the `write-stories` skill, `CLAUDE.md`, and the "About" page in both languages.

The change follows section 9 of `writing-and-verification.md`: the evaluation set is run with `verifier-1`, then with `verifier-2` and `memorial-verifier-1`, with `writer-1` for both, and the two reports are compared.

Delivers: AC-WRITE-22, AC-WRITE-23, AC-WRITE-24.

Done when: the criteria are covered, all checks pass, and the evaluation report is accepted by the maintainer.

## [x] 21. Write again the unwritten stories

After step 18, 11 eligible places are left out, each with one story `unwritten` after three attempts (ADR-0072). The option `--unwritten` of `write`, then one data run for each district concerned, written as a wave (ADR-0070), and one data pull request for their exports, with the output of `lieudit stats` and the maintainer's verdicts on the doubtful stories.

Delivers: AC-WRITE-25.

Done when: the criterion is covered, all checks pass, and the data pull request of these runs is merged.

## [x] 22. Filter by kind of place

After the publication of the 20 districts, where streets are three places out of four (ADR-0075). The filter over the map of the home page, for the markers, the counts of the districts and the lists, and the counts by kind in `/data/districts.json`.

Delivers: AC-SITE-41, AC-SITE-42.

Done when: the criteria are covered, and all checks pass.

## [x] 23. Expanded map

The button that expands the map of the home page to the whole window, on phones above all (ADR-0076).

Delivers: AC-SITE-43.

Done when: the criterion is covered, and all checks pass.

## [x] 24. Partial lists around the reader

The tiles that fail are asked again, and the "Around me" panel says when its list may be incomplete (ADR-0077).

Delivers: AC-SITE-44.

Done when: the criterion is covered, and all checks pass.

## [x] 25. Return to the map

The "Back to the map" button of the place pages, and the view of the map kept in the tab for this button and for the back button of the browser (ADR-0078).

Delivers: AC-SITE-45, AC-SITE-46, AC-SITE-47.

Done when: the criteria are covered, and all checks pass.

## [x] 26. Refresh button of the installed site

The button in the header of the installed site that refreshes the page and its data (ADR-0079).

Delivers: AC-SITE-48, AC-SITE-49.

Done when: the criteria are covered, and all checks pass.

## [x] 27. Photos of the monuments: code

The `lieudit photos` command, the photo and its credit on the place pages, its offline copy, and the mentions of the About and legal notice pages (ADR-0080), on synthetic data. `README.md` and the commands of `CLAUDE.md` follow.

Delivers: AC-PIPE-26, AC-PIPE-27, AC-PIPE-28, AC-PIPE-29, AC-PIPE-30, AC-PIPE-31, AC-SITE-50, AC-SITE-51, AC-SITE-52, AC-LIVE-06.

Done when: the criteria are covered, and all checks pass.

## [x] 28. Photos of the monuments: data

The photos of the 5th district first, in a pull request of their own. Then those of the other districts, once the maintainer has judged the result on the site.

Delivers: none.

Done when: the maintainer has looked at the contact sheet of each district, the 20 districts are published, the total weight is compared with the estimate of ADR-0080, and AC-SITE-22 is checked again on a place page with a photo.

## [x] 29. Zoom of the "Around me" list

The map zooms to show the places listed around the reader or an address (ADR-0081).

Delivers: AC-SITE-53.

Done when: the criterion is covered, and all checks pass.
