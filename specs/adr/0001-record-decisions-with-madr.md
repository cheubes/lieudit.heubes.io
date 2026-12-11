---
status: accepted
date: 2026-12-10
---

# Record decisions with MADR

## Context and Problem Statement

Design decisions and the alternatives they rejected need a written record, or settled questions get reopened between sessions.

## Considered Options

* One Markdown file per decision, following MADR 4, in `specs/adr/`
* A single append-only decisions log
* A "Why" line next to each choice in the specifications

## Decision Outcome

Chosen option: "One Markdown file per decision, following MADR 4", because it is the standard format and gives each decision its own history.

The other options were rejected for these reasons:

* A single log mixes decisions and makes superseding one harder to follow.
* A "Why" line has no room for the rejected options.

### Consequences

* Good, because every decision states its context, the options considered and why they were rejected.
* Bad, because it means many small files.
