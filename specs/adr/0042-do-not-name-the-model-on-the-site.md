---
status: accepted
date: 2026-12-14
---

# Do not name the model on the site

## Context and Problem Statement

The "About" page explains how the stories are written. Its specification asked it to name the model that writes them, with its version. The model is chosen in the pipeline's configuration (ADR-0032), and can change from one data run to the next, while the "About" page is written by hand.

## Considered Options

* Say that an AI model writes the stories, without naming it
* Name the model and its version, written by hand in the Markdown
* Name the models from `meta.json`, generated at build time

## Decision Outcome

Chosen option: "Say that an AI model writes the stories, without naming it", decided by the maintainer.

The other options were rejected for these reasons:

* A name written by hand goes stale at the first change of model, without anything to notice it.
* A generated name ties a page for readers to an identifier of the pipeline, which tells them little.

### Consequences

* Good, because the page stays true whatever the model, and still says that each story is written by a model (ADR-0018).
* Neutral, because the model of each story stays public: `data/published/stories.jsonl` records it, and `meta.json` lists the models of the published stories.
