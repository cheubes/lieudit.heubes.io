# Implementation plan

Status: draft. Implements [technical-specifications.md](technical-specifications.md).

Each step lists the acceptance criteria it delivers (`Delivers`, from [functional-specifications.md](functional-specifications.md)) and its exit condition (`Done when`). A step is checked only when its exit condition holds. `scripts/check_traceability.py` reads this file: every criterion is delivered by exactly one step, and the `[test]`, `[e2e]` and `[live]` criteria of checked steps must be cited by tests.

From step 3 on, every step ships its code with its tests, and all local checks pass before it is checked. Steps 5 to 9 build the pipeline, steps 10 to 14 the site, on synthetic data. Step 15 is the first real run.

- [ ] **1. Proof of concept**
  Throwaway scripts, outside the repository. They resolve open questions Q2 to Q8:
  - download each source, record its export URL, fields, license and Paris counts (Q2);
  - run the Wikidata queries with a first class allowlist and measure the volume (Q3);
  - build the places and facts of the 5th district by hand-written code, and set the eligibility thresholds on them (Q4);
  - display the candidate historical layers at zoom 16 to 18 in three Paris locations, choose the Plan IGN style, check the APUR plans (Q5);
  - write and verify 30 places of the 5th district in both languages with two candidate model pairs, review them by hand, record cost, rejection rate and error rate (Q6);
  - build an Astro site of 25,000 synthetic pages, measure the time and the artifact size (Q7);
  - test the autocompletion and geocoding endpoints restricted to Paris (Q8);
  - measure the share of memorial plaques and of Wikidata persons without a date of death in Paris, to size the full memorial review and the living persons filter;
  - give an interest score to the 30 stories of the 5th district, and have 10 of them read on a phone, in the street, by five people, recording what they found worth reading.

  Delivers: none.
  Done when: Q2 to Q8 are resolved and removed, and the specifications are updated with the results.
- [ ] **2. Specification approval**
  The maintainer reviews every specification and ADR, and approves them. Q9 stays open until step 16.
  Delivers: none.
  Done when: no open question remains except Q9, every specification is `approved` and every ADR `accepted`.
- [ ] **3. Repository scaffold**
  `pipeline/` (`pyproject.toml`, `.python-version`, CLI skeleton with its tests), `site/` (Astro project, tokens, fonts, icons, `BaseLayout` with header and footer, i18n, pages to views pattern), `scripts/check.sh`, `.gitignore`, `LICENSE`, `README.md`.
  Delivers: none.
  Done when: `uv run lieudit --help` and `npm run dev` work, and all local checks pass, coverage threshold included.
- [ ] **4. Continuous integration**
  `ci.yml` without the `deploy` job, `dependabot.yml`, `scripts/check_traceability.py`, issue and pull request templates.
  Delivers: none.
  Done when: every job passes on a pull request.
- [ ] **5. Sources and `fetch`**
  The five adapters, downloads, manifest, synthetic extracts of each source, live test harness.
  Delivers: AC-PIPE-01, AC-PIPE-02, AC-LIVE-01.
  Done when: the criteria are covered and all checks pass.
- [ ] **6. `build`: places and facts**
  Normalization, templates, sentence splitting, geocoding with its cache, merging, districts, eligibility, exclusions.
  Delivers: AC-PIPE-03, AC-PIPE-04, AC-PIPE-05, AC-PIPE-06, AC-PIPE-07, AC-PIPE-08, AC-PIPE-12, AC-PIPE-13, AC-PIPE-14, AC-LIVE-03.
  Done when: the criteria are covered, all checks pass, and `build` on the real sources reports counts consistent with the proof of concept.
- [ ] **7. `write`: writer and batches**
  Prompts `writer-1`, request building, dry run, input hash, batch client with resume, the fake Anthropic client.
  Delivers: AC-WRITE-01, AC-WRITE-02, AC-WRITE-03, AC-WRITE-04, AC-WRITE-12, AC-LIVE-04.
  Done when: the criteria are covered and all checks pass.
- [ ] **8. Verification and retries**
  Deterministic checks, verifier prompt `verifier-1`, retries with `retry-1`, statuses.
  Delivers: AC-WRITE-05, AC-WRITE-06, AC-WRITE-07, AC-WRITE-08, AC-WRITE-09.
  Done when: the criteria are covered and all checks pass.
- [ ] **9. `review`, `export`, `stats` and `eval`**
  Review in the terminal with interest scores and the memorial review, published files, slugs, attribution, statistics, evaluation command, and the evaluation set built from the 5th district.
  Delivers: AC-PIPE-09, AC-PIPE-10, AC-PIPE-11, AC-WRITE-10, AC-WRITE-11, AC-WRITE-14, AC-WRITE-15, AC-WRITE-16.
  Done when: the criteria are covered, all checks pass, and the 5th district goes through `write`, `review` and `export` on the maintainer's machine, its data run merged.
- [ ] **10. Site content loading and validation**
  Content loader of `data/published/`, Zod schemas, `content.test.ts`, e2e fixtures (`site/e2e/fixtures/published/`), `LIEUDIT_DATA_DIR`.
  Delivers: AC-SITE-01.
  Done when: the criterion is covered and all checks pass.
- [ ] **11. Static pages and SEO**
  Place, district, About, legal notice, offline and 404 pages, nearby places, `AiNote`, `FactList`, sitemap, SEO tags, structured data.
  Delivers: AC-SITE-02, AC-SITE-03, AC-SITE-04, AC-SITE-05, AC-SITE-06, AC-SITE-21, AC-SITE-28.
  Done when: the criteria are covered and all checks pass.
- [ ] **12. Home page: map, "Around me", search**
  MapLibre setup, districts and tiles endpoints, markers, cards, geolocation, list, address search, Playwright mocks of the Géoplateforme.
  Delivers: AC-SITE-07, AC-SITE-08, AC-SITE-09, AC-SITE-10, AC-SITE-11, AC-SITE-12, AC-SITE-13, AC-SITE-15, AC-SITE-16.
  Done when: the criteria are covered and all checks pass.
- [ ] **13. Historical maps**
  Place page map, layers, layer control, remembered choice.
  Delivers: AC-SITE-14, AC-LIVE-02.
  Done when: the criteria are covered and all checks pass.
- [ ] **14. PWA and offline**
  Manifests, PWA icons, service worker and its build script, offline pages and notice.
  Delivers: AC-SITE-17, AC-SITE-18.
  Done when: the criteria are covered and all checks pass.
- [ ] **15. First full run of Paris**
  `write --all` after a dry run approved by the maintainer, review of 50 stories per language, full review of the memorial places, fixes, export, data run pull request.
  Delivers: AC-WRITE-13.
  Done when: the review meets the publication gate and the data run is merged.
- [ ] **16. Publication**
  Q9 settled, legal notice completed, `deploy` job, custom domain, repository settings, README status, manual checks on the deployed site.
  Delivers: AC-SITE-19, AC-SITE-20, AC-SITE-22, AC-SITE-26.
  Done when: the site is live on its domain and the four manual criteria have been checked on it.
- [ ] **17. Audience measurement**
  Some weeks after launch, once the maintainer confirms the need. Service account, `analytics.ts`, events, opt-out control on the "About" page, updated privacy section, e2e scenarios with the host mocked.
  Delivers: AC-SITE-23, AC-SITE-24, AC-SITE-25, AC-SITE-27.
  Done when: the criteria are covered, all checks pass, and AC-SITE-27 has been checked on the service's settings.
