---
status: superseded by ADR-0068
date: 2026-12-11
---

# Refuse an export without its review

## Context and Problem Statement

The specifications ask for a review of 50 stories per language and at most 2% of faulty sentences before a district is published. Nothing said who checks it, what the rate is computed on, nor what becomes of a faulty story. A faulty story that is written again no longer shows its fault: counting only the stories to publish would make the rate fall to zero by itself.

## Considered Options

* `export` refuses the district, and the rate counts every verdict given on the current prompt version, stories written again since included
* `export` refuses the district, and the rate counts only the stories about to be published
* The maintainer checks the rate by hand before the export

## Decision Outcome

Chosen option: "`export` refuses the district, and counts every verdict of the current prompt version", because the rate measures how the prompts write, not how well the faults that were seen were fixed.

A story found faulty takes the status `rejected`, so that the next run writes it again without any other step.

The sample is the first stories of an order drawn once per district and language, from a seed and the key of each story. A story written again keeps its place, so its new text is reviewed too.

The other options were rejected for these reasons:

* Counting only the stories to publish always gives zero, since a faulty story is never published.
* A check by hand can be forgotten.

### Consequences

* Good, because a district cannot be published by mistake before its review.
* Bad, because a small run is held back by few faults: with 10 places, three faulty sentences are enough. The prompts then need a new version, or a wider sample must show that the rate is lower.
