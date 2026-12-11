---
status: proposed
date: 2026-12-10
---

# Approve specifications before code

## Context and Problem Statement

Several points depend on facts only a proof of concept can establish: source fields and licenses, model quality and cost, map layers, build size. When may production code be written, and how is progress traced?

## Considered Options

* Specifications move from `draft` to `approved` after the proof of concept and the maintainer's review; no production code before. Progress is traced by `implementation-plan.md` and `scripts/check_traceability.py`, in the format of qobuz-mcp
* Code starts in parallel with the proof of concept
* No formal status, a free-form build plan as in play.heubes.io

## Decision Outcome

Chosen option: "Approve specifications before code, with the qobuz-mcp traceability", because code written against unvalidated assumptions, such as the source formats or the verification thresholds, would likely be rewritten, and the traceability check keeps every acceptance criterion tied to a step and a test.

The other options were rejected for these reasons:

* Coding in parallel risks building on assumptions the proof of concept overturns.
* A free-form plan with prompts suits a site of independent games, but not a pipeline whose criteria cut across steps; the plan keeps one line per step and the prompts are not needed.

### Consequences

* Good, because code starts from validated specifications, and each criterion is verified by construction.
* Bad, because nothing usable exists before steps 1 and 2 are done.
