---
status: accepted
date: 2026-12-11
---

# Keep each evaluated version apart

## Context and Problem Statement

An evaluation (ADR-0024) writes the stories of 50 places with prompts that may never be adopted. They must not mix with the stories to publish, and the result must stay comparable months later, when the work files are gone.

## Considered Options

* One work database per version, filled with the frozen places, going through the same code as a data run; a result file per version, committed
* The same work database, with a column telling the evaluations apart
* A separate program for evaluations

## Decision Outcome

Chosen option: "One work database per version", because the steps, the checks and the agents are exactly those of a data run, without any condition on evaluations in the queries that feed the publication.

A version is the writer prompt, the verifier prompt and the model of each. Its result (`data/eval/results/`) holds the numbers and the outcome of each story, not the stories, so a later version is compared without the work files.

The control errors keep their real place identifiers, which the evaluation set leaves out: nothing in their key tells them from the stories to verify.

The other options were rejected for these reasons:

* A column in the same database means one forgotten condition is enough to publish a test story.
* A separate program would measure something other than what a data run does.

### Consequences

* Good, because an evaluation cannot change the state of a district.
* Bad, because an evaluation costs about 1,500,000 tokens or more each time, the stories of one version being of no use to another.
