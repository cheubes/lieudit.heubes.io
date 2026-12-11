---
status: proposed
date: 2026-12-10
---

# Measure prompt changes on an evaluation set

## Context and Problem Statement

Prompts and models will change. Without a fixed reference, each change would be judged on a new random sample, so its effect could not be told apart from the sample's.

## Considered Options

* A fixed set of 50 places, annotated once, with a command that writes, verifies and compares, and a report required for every change
* A new random sample for each change
* Judging changes on the next data run

## Decision Outcome

Chosen option: "A fixed evaluation set", because it compares versions on the same places, keeps the hard cases (memorial places, disagreeing facts, injected text) in every comparison, and costs a few dollars per run.

The other options were rejected for these reasons:

* A new sample each time mixes the effect of the change with the effect of the sample.
* Judging on a data run discovers problems after paying for the whole run.

### Consequences

* Good, because every prompt change comes with numbers.
* Bad, because the annotations must be written once by hand, and kept up to date when the rules change.
