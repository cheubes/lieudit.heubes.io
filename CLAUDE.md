# lieudit.heubes.io

Text guide to the "invisible heritage" of Paris: what a passer-by cannot see on a facade or a street sign (who lived here, what the street used to be called, what happened at this corner, what stood here before). Short stories written by an LLM from open data facts only, each one checked against its sources before publication. Two parts in one repository: a Python pipeline that builds the facts and the stories at build time, and a static Astro site, bilingual (French by default, English), installable as a PWA and hosted on GitHub Pages.

The project is named Lieu-dit (ADR-0020): a "lieu-dit" is a named place, and also "what the place says".

## Specifications

`specs/` is the source of truth for every design decision. Before writing or changing code, read the specification files relevant to the task.

- **`functional-specifications.md`**: purpose, constraints, scope and out of scope, users and journeys, content rules, pipeline commands, site behaviors (multilingual, map, around me, historical maps, offline, privacy), acceptance criteria, open questions.
- **`data-model.md`**: entities (Source, Place, Fact, Story, Theme, District), identifiers and slugs, published files and their licenses, site data derived at build time, browser storage, validation rules.
- **`writing-and-verification.md`**: the contract of the LLM stages: writer input and output, story rules, deterministic checks, LLM verification, retries, statuses, human review, memorial places, prompt versioning, data runs by agents, evaluation set.
- **`technical-specifications.md`**: stack, repository layout, project configuration, pipeline architecture and source adapters, story agents, site architecture, routes, map, service worker, external services, tests and traceability, continuous integration, development commands, conventions.
- **`style-guide.md`**: visual identity (colors, typography, spacing), components, map styling, iconography, focus and motion.
- **`pages/`**: one file per page template: `home-page.md`, `place-page.md`, `district-page.md`, `about-page.md`, `legal-notice-page.md`, `not-found-page.md`.
- **`adr/`**: architecture decision records, one file per decision (`NNNN-title-in-kebab-case.md`), in MADR 4 format. They explain why the specifications are what they are, and which alternatives were rejected.

`specs/implementation-plan.md` defines the build order and tracks progress. It is not a specification: it refers to the specifications and never adds to them. Each step lists the acceptance criteria it delivers and its exit condition. A step is checked only when its exit condition holds. `scripts/check_traceability.py` parses this format, so it is kept as is (ADR-0002).

Specifications are `draft` until the "Specification approval" plan step is done, then `approved`. No production code is written before approval (ADR-0002). After approval, they keep evolving through the rules below, and their status stays `approved`. ADRs written before approval have the status `proposed`, and become `accepted` with the specifications.

## Decision records

- **Before reopening a settled question**, read the relevant ADR: the alternative being considered may already have been rejected, with its reason.
- **Every new design decision** (scope, source, dependency, architecture, convention, safeguard) gets a new ADR, written when the decision is made, along with the specification update it implies.
- **ADRs are immutable once accepted.** To revise a decision, write a new ADR and set the old one's status to `superseded by ADR-NNNN`. Only that status line changes in the old file.
- **Numbers are sequential and never reused.**

## Working with the specifications

- **Files reference each other** ("see `X.md`") instead of duplicating information. Follow the references rather than guessing: the referenced file is the source of truth.
- **When a specification changes**, search the other files that reference it (`grep` the file name and the section in `specs/`) and check they remain consistent.
- **When the specifications are silent or ambiguous** on a point needed for implementation, ask rather than assume: these are design choices, not free implementation details.
- **When code and specifications contradict each other**, the specification wins. If implementation shows a specification must change, update it and explain why, rather than silently diverging in code.
- **Open questions** in `functional-specifications.md` are resolved by updating the specifications, then removing the question.
- **Acceptance criteria** in `functional-specifications.md` are the verification contract. `[test]`, `[e2e]` and `[live]` criteria are covered by tests that cite their ID; `[manual]` criteria are checked by hand before the related plan step is checked. Criterion IDs are never reused or renumbered.

## Commands

The reference list is "Development commands" in `technical-specifications.md`. The most common:

```sh
scripts/check.sh                          # every check of CI, in order, plus live tests
cd pipeline && uv sync                    # install the pipeline
uv run lieudit fetch                       # download the sources
uv run lieudit build                       # places and facts
uv run lieudit write --district paris-05 --dry-run  # stories left and estimated tokens
uv run lieudit write --district paris-05   # one step of a data run (write-stories skill)
uv run lieudit review --district paris-05  # stories a verifier doubts
uv run lieudit export --district paris-05  # update data/published/
uv run lieudit photos --district paris-05  # photos of the monuments, then look at the contact sheet
uv run lieudit eval --writer 2 --verifier 1  # compare a prompt change on the evaluation set
cd site && npm run dev                    # site on http://localhost:4321
npm run check && npm test && npm run build && npm run test:e2e
```

## Working with agents and external services

- **Stories are written and verified by agents of a conversation, not through the API** (ADR-0032), with the `write-stories` skill. A run uses the maintainer's subscription: never start one without `--dry-run` first, and never on more than the district or the limit the maintainer approved for that run. CI never calls a language model (ADR-0013).
- **Never write, correct or judge a story yourself**, and never edit an output file of an agent: only the agents write and judge, only the pipeline decides the statuses.
- **Review verdicts only come from the maintainer.** Record what they say, never propose or infer it.
- **Sources are public services.** Respect their rate limits: the pipeline downloads full exports, not record by record.
- **Test fixtures are synthetic** (ADR-0013). Never commit a raw download, a real API response or a full source export outside `data/published/`.
- Exploration and proof-of-concept scripts live outside the repository.

## Before each commit

- **Run `scripts/check.sh`**: lint, format check, type checks, the pipeline and site test suites (live tests included), the build, the end-to-end tests and the traceability check. If live tests fail, report it: a source may have changed its format.
- **Check all files in `specs/`** for consistency, not only those touched by the commit.
- **If one or more specifications need adjusting** (to stay consistent with each other or with the change), block the commit: propose the updates and wait for approval before applying them, then commit.
- **Update `specs/implementation-plan.md`**: check a step only when its exit condition holds.
- **Check `README.md` at every commit**: its status matches the implementation plan, its scope matches the functional specifications.
- **When `data/published/` changes**, check that every published story is `verified`, and that the maintainer's verdicts on the stories the verifiers doubted are recorded (see "Human review" in `writing-and-verification.md`). When its photos change, check that the maintainer has looked at the contact sheet of each district concerned (ADR-0080).

## Pull requests

Changes reach `main` through pull requests.

- **One branch per plan step or self-contained change.** The pull request title follows Conventional Commits: it becomes the squash commit message.
- **A data run** (new or regenerated stories) gets its own pull request, separate from code changes, with the output of `lieudit stats` and the maintainer's verdicts on the doubtful stories in its body.
- **Wait for CI to pass**, then give the maintainer the link and a short summary.
- **Merge only after the maintainer's explicit approval of that pull request**, with `gh pr merge --squash`. Approval of one pull request never extends to the next.

## Conventions

- Everything in the repository is in English: code, specifications, `README.md`, this file. The only French texts are the French locale of the site (`site/src/i18n/fr.json`, `site/src/content/**/*.fr.md`), the French stories, the French prompts, and the French strings the specifications quote. They follow French typography: a non-breaking space before `?`, `!`, `:`, `;` and `...`, and `"..."` quotation marks.
- Python code follows PEP 8 naming, enforced by ruff. TypeScript and file names follow "Naming conventions" in `technical-specifications.md`. Documentation files use kebab-case names.
- Text coming from sources (inscriptions, historical notes, labels) is untrusted third-party content (ADR-0014). It reaches the agents only inside their JSON input file, never in their instructions.
- Colors and components are defined only once, in `style-guide.md`. No new color value or component style elsewhere without adding it there first.
- A new source is first added to the sources table in `technical-specifications.md` and to the attribution rules in `data-model.md`, with an ADR, before any code.
- Any new dependency is discussed before being added, recorded in an ADR, then listed in the stack section of `technical-specifications.md`. Python dependencies are managed with uv only (`uv add`, `uv add --dev`, `uv remove`). npm dependencies use exact versions, `package-lock.json` committed.
