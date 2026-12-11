---
status: accepted
date: 2026-12-10
---

# Split licenses between code, stories and data

## Context and Problem Statement

Facts come from datasets under ODbL (Ville de Paris), Licence Ouverte (Ministère de la Culture, IGN) and CC0 (Wikidata). A database derived from ODbL data must be shared under ODbL. The code and the stories should be as free to reuse as possible.

## Considered Options

* Code and stories under CC0; places, facts and districts under ODbL; attribution file and About page
* Everything under ODbL
* Everything under CC0

## Decision Outcome

Chosen option: "Code and stories under CC0, published data under ODbL", because ODbL binds the derived database, not the produced works: stories can be CC0, while the facts honor ODbL.

The other options were rejected for these reasons:

* ODbL for everything would bind code and stories without need.
* CC0 for everything would break the ODbL terms.

### Consequences

* Good, because each file states one license (`LICENSE-DATA.md`).
* Bad, because two licenses live in one repository and must be explained.
