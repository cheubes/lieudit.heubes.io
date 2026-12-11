---
status: accepted
date: 2026-12-10
---

# Freeze slugs at first publication

## Context and Problem Statement

Place URLs are shared and indexed. Names can change in the sources, and GitHub Pages has no server-side redirects.

## Considered Options

* A registry of slugs, `slugs.json`, never changed once a slug is published
* Slugs recomputed from the current name, with redirect pages
* IDs only in URLs

## Decision Outcome

Chosen option: "Frozen slugs", because URLs never break, without redirect machinery, and keep a readable name.

The other options were rejected for these reasons:

* Recomputed slugs need generated redirect pages and still lose some links.
* IDs alone make poor URLs for readers and search engines.

### Consequences

* Good, because links stay stable forever.
* Bad, because a renamed place keeps its old name in its URL.
