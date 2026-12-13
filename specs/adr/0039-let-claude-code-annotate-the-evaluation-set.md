---
status: accepted
date: 2026-12-13
---

# Let Claude Code annotate the evaluation set

## Context and Problem Statement

The evaluation set (ADR-0024) needs, for each of its 50 places, the facts that a good story uses and the words that it must not hold. ADR-0024 expected the maintainer to write them by hand. The maintainer asked Claude Code to write them.

## Considered Options

* Claude Code writes the annotations from the facts alone, before any story of the set exists
* The maintainer writes them by hand
* No annotations: the evaluation measures the rejection rates, the control errors and the review only

## Decision Outcome

Chosen option: "Claude Code writes the annotations from the facts alone", because the maintainer asked for it, and the annotations only describe the facts: they judge no story.

Two safeguards keep them apart from the stories:

* They are written before any story of the evaluation set, from the frozen facts of `data/eval/places.jsonl`.
* No trap appears in the name, the address or the facts of its own place, so that a story that follows its facts never falls into one.

The verdicts and the interest scores stay the maintainer's (ADR-0036).

The other options were rejected for these reasons:

* Writing 50 annotations by hand is the work the maintainer chose not to do.
* Without annotations, nothing would measure the facts left out and the famous details added without a source.

### Consequences

* Good, because the evaluation set is complete, and its annotations can be reviewed at any time.
* Bad, because Claude Code belongs to the same family of models as the agents: the traps it did not think of are likely those the agents fall into too. The reference review of each version, by the maintainer, is the check on that.
