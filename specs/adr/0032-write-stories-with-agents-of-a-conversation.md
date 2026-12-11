---
status: accepted
date: 2026-12-11
---

# Write and verify the stories with agents of a conversation

## Context and Problem Statement

ADR-0008 planned to call Claude through the Message Batches API, with a key and a bill per use. The maintainer does not want to depend on the API, and already works with Claude Code. Can the stories be written and verified there, without losing the guarantees of ADR-0007?

A pilot wrote and verified 60 stories (30 places of the 5th district, two languages) with agents of a conversation. All were accepted, 58 of them at the first attempt, and the verifier found the 12 errors planted in a control batch.

## Considered Options

* Agents of a Claude Code conversation: one to write a batch of stories, another to verify it, with files prepared and checked by the pipeline
* The Message Batches API (ADR-0008)
* A single conversation that writes and verifies everything itself

## Decision Outcome

Chosen option: "Agents of a Claude Code conversation", the maintainer's choice: no key to manage, no bill per use, and the review takes place where the stories are written. The guarantees hold, because they never came from the API: the checks, the statuses and the count of attempts stay in code, and the verifier is a separate agent that sees nothing of the writing.

Sonnet 5.5 writes and verifies, as in the pilot: the maintainer read its 60 stories and found them good. No other model was compared. A later change of model goes through the evaluation set (ADR-0024).

The other options were rejected for these reasons:

* The API needs an account, a key and about 260 dollars for all of Paris (rough estimate), for a job the pilot did without it.
* A single conversation would judge its own writing, and would fill its context long before the end of a district.

### Consequences

* Good, because the pipeline has no LLM client, no key and one dependency less.
* Good, because a run can stop and go on later, its state being on disk.
* Bad, because the usage limits of the subscription decide how long a run takes. The pilot used 15,000 tokens per story: about 160 million for all of Paris at that rate.
* Bad, because a run needs an open conversation: it is not a command that works alone.
* Bad, because the format of the outputs is no longer guaranteed, and the agents hold tools: they are limited to reading and writing files, and the pipeline validates everything they write.
* Bad, because no automated test covers the agents themselves: the evaluation set (ADR-0024) and its control errors do.
