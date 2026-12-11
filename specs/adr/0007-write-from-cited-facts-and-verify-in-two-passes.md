---
status: proposed
date: 2026-12-10
---

# Write from cited facts only and verify in two passes

## Context and Problem Statement

An LLM writes fluent text that may include plausible but unsourced details. A guide that invents loses its value. How to make stories say only what their facts say?

## Considered Options

* The writer cites fact IDs per sentence; deterministic checks on numbers, names, quotes and lengths; then a separate verifier judges each sentence against its cited facts; retries; human sampling before publication
* A single writing pass with strong instructions
* Extraction then templated sentences, without free writing

## Decision Outcome

Chosen option: "Cited facts, deterministic checks, LLM verification, human sampling", because each layer catches what the previous one misses: the checks catch invented numbers and names cheaply, the verifier catches unsupported claims, the sampling measures the residual error rate.

The other options were rejected for these reasons:

* Instructions alone do not prevent additions.
* Templated sentences are reliable but read like a database dump.

### Consequences

* Good, because every published sentence is traceable to its facts.
* Bad, because verification roughly doubles the LLM cost, and rejections leave some places unpublished.
