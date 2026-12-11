---
status: proposed
date: 2026-12-10
---

# Serve French at the root and English under /en/

## Context and Problem Statement

play.heubes.io serves English at the root and French under `/fr/`. Here, sources, names and the first audience are French, and most searches about Paris places are in French.

## Considered Options

* French at the root, English under `/en/`
* English at the root, as in play.heubes.io
* French only

## Decision Outcome

Chosen option: "French at the root", because it matches the content and its main audience, while path segments stay in English as in play.heubes.io.

The other options were rejected for these reasons:

* English at the root would put the secondary language first.
* French only would leave out visitors, who are many in Paris.

### Consequences

* Good, because French URLs are the short ones.
* Bad, because the convention differs from play.heubes.io.
