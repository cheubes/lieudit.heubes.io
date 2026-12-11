---
status: accepted
date: 2026-12-10
---

# Treat source content as untrusted

## Context and Problem Statement

Inscriptions, notes and Wikidata labels are written by third parties. Wikidata can be edited by anyone. Text in them could look like instructions to the LLM.

## Considered Options

* Source text only inside a delimited, escaped data block; static system prompts; verification by a separate model that never follows data
* No special handling

## Decision Outcome

Chosen option: "Delimited data, static prompts, separate verification", because the writer is told the block is data, nothing from the data reaches the instructions, and the verifier and the human review catch any output that departs from the facts.

The other options were rejected for these reasons:

* Without handling, an edited Wikidata label could steer the writer.

### Consequences

* Good, because injected text cannot change the rules of writing.
* Bad, because escaping adds a step to request building.
