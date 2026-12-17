---
status: accepted
date: 2026-12-17
---

# Describe a place page as an article about its place

## Context and Problem Statement

The JSON-LD of a place page was a `Place`, or a `LandmarksOrHistoricalBuildings` for a monument, with `isBasedOn` pointing to the source records. In schema.org, `isBasedOn` belongs to `CreativeWork`, not to `Place`: validators report it, and search engines may ignore the link. Yet the link is the point of the site: each story rests on public records.

## Considered Options

* The page as an `Article`, the story, `about` the `Place`, and `isBasedOn` the source records
* The `Place` with `subjectOf` listing the source records as `CreativeWork`
* The `Place` alone, without a link to the sources

## Decision Outcome

Chosen option: "The page as an `Article` about the place", because it says what the page is: a story about a place, written from records, in a language, on a date.

The other options were rejected for these reasons:

* `subjectOf` is valid, but leaves the story out, and says that the records are about the place rather than the source of the page.
* Without the link, the structured data no longer tells what the story rests on.

### Consequences

* Good, because every property is valid where it stands, and the article carries `inLanguage` and the date of its story (`dateModified`).
* Good, because the place keeps its name, address and coordinates, under `about`.
* Neutral, because the article names no author: the story is written by a language model and checked against its sources, as the page says (`AiNote`).
