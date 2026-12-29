---
status: accepted
date: 2026-12-29
---

# Let the secret scan accept place identifiers in the published slugs

## Context and Problem Statement

`data/published/slugs.json` maps each published place identifier to its slug (`data-model.md`), such as `"plaque-14032": "incarceration-de-resistants-11-novembre-1940-14032"`. The export of the 14th district added this line, and the default rules of gitleaks took `plaque-14032` for an API key: twelve characters, all different. The `secrets` job failed although the file holds no secret. ADR-0038 accepts story identifiers in `data/eval/control.jsonl` only, and said that a new file with such identifiers needs the exception to be reviewed.

## Considered Options

* A second exception in `.gitleaks.toml`, limited to this rule, this file and the exact form of place identifiers
* Ignore the finding by its fingerprint, in `.gitleaksignore`
* Extend the exception to every file of `data/published/`

## Decision Outcome

Chosen option: "A second exception, limited to this rule, this file and this form", for the reason of ADR-0038: it accepts nothing but a place identifier, the three conditions must hold together, and any other value of the file is still scanned.

The other options were rejected for these reasons:

* A fingerprint holds the number of the commit, which changes when the pull request is squashed: the job would fail on `main`.
* A secret pasted in another published file would go unseen.

### Consequences

* Good, because the districts still to publish add slugs without failing the scan on their identifiers.
* Bad, because a place identifier in another published file, or a new form of identifier, needs the exceptions to be reviewed again.
