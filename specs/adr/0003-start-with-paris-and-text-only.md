---
status: proposed
date: 2026-12-10
---

# Start with Paris and text only

## Context and Problem Statement

The idea was an audio guide to the invisible heritage. Audio adds speech synthesis, a pronunciation lexicon for names, audio storage and background playback, which needs a native app. Its value is unproven.

## Considered Options

* Paris, text only, static site and PWA; audio later from the same stories
* Paris, audio from the start, native app
* France from the start, text only

## Decision Outcome

Chosen option: "Paris, text only", because it validates the core value, reliable micro-history, at the lowest cost, and gives search engine traffic from day one. Audio stays a later step: the stories exist, only their reading would be added.

The other options were rejected for these reasons:

* Audio from the start doubles the work before knowing whether readers care, and forces a native app for background playback.
* France from the start multiplies source formats; Paris has the richest open data (plaques, street names).

### Consequences

* Good, because the first version is a static site, cheap to host and to build.
* Good, because each place page can be indexed.
* Bad, because reading while walking is less comfortable than listening.
* Bad, because the other cities wait for their own sources.
