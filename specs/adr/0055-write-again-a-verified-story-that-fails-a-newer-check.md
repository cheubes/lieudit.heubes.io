---
status: accepted
date: 2026-12-16
---

# Write again a verified story that fails a newer check

## Context and Problem Statement

A teaser is one sentence, and each item of the body is one sentence that cites its facts (`writing-and-verification.md`, section 4). No deterministic check looked at it, and four published English stories break the rule: the teaser of `street-13932` holds two sentences, one item of `street-8915` and one of `street-9587` hold two each, and `plaque-5099` cuts one sentence into two items, each verified on its own. Adding the checks only stops the stories written from now on. A verified story is written again only when its input hash changes, so the four stories, and any story that a future check would catch, would stay published as they are.

## Considered Options

* At each `write`, check the verified stories again, and write again those that fail
* Keep the verified stories, and apply new checks only to new stories
* Leave out of the site the places whose story fails a new check

## Decision Outcome

Chosen option: "At each `write`, check the verified stories again, and write again those that fail", because it applies the rules of the moment to every published story, and goes through the same writing, verification and review as any other story. A verified story whose facts are unchanged, and which fails a deterministic check of today, is taken by the next `write` of its district as a new story: attempt 1, and a new verdict if it is in the sample.

The other options were rejected for these reasons:

* Keeping them publishes stories against a rule of the specifications, with no end date.
* Leaving the places out removes from the site a whole place, in both languages, for a fault of form in one story.

### Consequences

* Good, because a check added later reaches the published stories at the next data run of each district.
* Good, because the dry run of `write` counts these stories, so the maintainer sees them before any run.
* Bad, because a new check can bring many stories back to the agents at once: a new check is first run on the stories of the work database, to count its rejections and look for wrong ones.
* Bad, because a story written again can end as `unwritten`, and its place then leaves the site at the next export, as a place whose facts changed would.
