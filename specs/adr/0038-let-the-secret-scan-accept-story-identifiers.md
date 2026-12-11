---
status: accepted
date: 2026-12-11
---

# Let the secret scan accept story identifiers

## Context and Problem Statement

The control errors of the evaluation set (`data/eval/control.jsonl`) give the identifier of each story in a field named `key`, such as `plaque-5016--fr`. The default rules of gitleaks take some of them for API keys, and the `secrets` job fails although the file holds no secret.

## Considered Options

* An exception in `.gitleaks.toml`, limited to this rule, this file and the exact form of these identifiers
* Rename the field
* Ignore each finding by its fingerprint, in `.gitleaksignore`
* Leave the whole file, or `data/`, out of the scan

## Decision Outcome

Chosen option: "An exception limited to this rule, this file and this form", because it accepts nothing but a story identifier: the three conditions must hold together, and any other value in the file is still scanned.

The other options were rejected for these reasons:

* The scan reads the full history, so the commit that added the file would still fail after a new name, unless a pushed commit is rewritten.
* A fingerprint holds the number of the commit, which changes when the pull request is squashed: the job would fail on `main`.
* A secret pasted in a file left out would go unseen.

### Consequences

* Good, because the default rules still apply to everything else.
* Bad, because a new form of identifier, or a new file with such a field, needs the exception to be reviewed.
