---
status: accepted
date: 2026-12-10
---

# Use one repository with a Python pipeline and an Astro site

## Context and Problem Statement

The project has a data pipeline, which does spatial work and data wrangling, and a static site hosted on GitHub Pages. Which languages and how many repositories should they use?

## Considered Options

* One repository, `pipeline/` in Python with uv and `site/` in Astro, shared `specs/`, one CI
* Two repositories, the site reading the pipeline's published data
* Everything in TypeScript

## Decision Outcome

Chosen option: "One repository with both parts", because the specifications, the data contract and the acceptance criteria cross both parts, and one pull request can change a field in both. Each part uses the tools suited to its work.

The other options were rejected for these reasons:

* Two repositories split one contract in two and need cross-repository releases.
* TypeScript has weaker tooling for spatial work and data wrangling than Python with DuckDB.

### Consequences

* Good, because one traceability check covers the whole project.
* Bad, because CI and the local checks run two toolchains.
