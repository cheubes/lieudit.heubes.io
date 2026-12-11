---
status: proposed
date: 2026-12-10
---

# Serve French at the root and English under /en/

## Context and Problem Statement

The site is bilingual, and one language is served at the root. Sources, names and the first audience are French, and most searches about Paris places are in French.

## Considered Options

* French at the root, English under `/en/`
* English at the root, French under `/fr/`
* French only

## Decision Outcome

Chosen option: "French at the root", because it matches the content and its main audience, while path segments stay in English in both languages.

The other options were rejected for these reasons:

* English at the root would put the secondary language first.
* French only would leave out visitors, who are many in Paris.

### Consequences

* Good, because French URLs are the short ones.
* Bad, because English URLs carry a prefix.
