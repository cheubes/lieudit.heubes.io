---
status: proposed
date: 2026-12-10
---

# Use one repository with a Python pipeline and an Astro site

## Context and Problem Statement

The project has a data pipeline and a site. The maintainer's references are qobuz-mcp (Python, uv, FastMCP) and play.heubes.io (Astro, static, GitHub Pages).

## Considered Options

* One repository, `pipeline/` in Python with uv and `site/` in Astro, shared `specs/`, one CI
* Two repositories, the site reading the pipeline's published data
* Everything in TypeScript

## Decision Outcome

Chosen option: "One repository with both parts", because the specifications, the data contract and the acceptance criteria cross both parts, and one pull request can change a field in both. Each part reuses the stack and conventions of its reference project.

The other options were rejected for these reasons:

* Two repositories split one contract in two and need cross-repository releases.
* TypeScript has weaker tooling for spatial work and data wrangling than Python with DuckDB.

### Consequences

* Good, because one traceability check covers the whole project.
* Bad, because CI and the local checks run two toolchains.
