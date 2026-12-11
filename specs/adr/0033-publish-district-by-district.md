---
status: accepted
date: 2026-12-11
---

# Publish district by district, starting with the 5th

## Context and Problem Statement

The first draft published the site once all of Paris was written and reviewed: 5,349 places, 10,700 stories, among them 1,780 memorial stories to review by hand. With stories written in conversations (ADR-0032), the first readers would wait for the whole of it.

## Considered Options

* One data run per district, the site published with the 5th, then completed district by district
* All of Paris before publication
* All of Paris, by kind of place: plaques, then monuments, then streets

## Decision Outcome

Chosen option: "One data run per district, starting with the 5th", because a district is a complete walk, small enough to be written and reviewed in a few sessions (253 places in the 5th, 34 of them memorial), and the first one measures what the subscription and the review really allow.

The other options were rejected for these reasons:

* Waiting for all of Paris delays every lesson from real readers.
* By kind, every street of Paris would miss most of its places for a long time.

### Consequences

* Good, because prompts and thresholds can improve between two districts.
* Bad, because the guide stays incomplete for a long time: the site has to say which districts it covers, and a reader elsewhere finds nothing.
* Bad, because the districts published first may need a new run when the prompts change.
