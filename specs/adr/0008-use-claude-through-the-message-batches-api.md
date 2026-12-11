---
status: superseded by ADR-0032
date: 2026-12-10
---

# Use Claude through the Message Batches API

## Context and Problem Statement

The pipeline writes and verifies thousands of stories, offline, with structured outputs. Latency does not matter; cost does.

## Considered Options

* Anthropic API, Message Batches, JSON outputs
* Anthropic API, one synchronous request per story
* Another provider, or a local open model

## Decision Outcome

Chosen option: "Message Batches with JSON outputs", because batches cost half the price of standard calls and fit an offline pipeline; JSON outputs guarantee parseable results; the official SDK handles both.

The other options were rejected for these reasons:

* Synchronous calls cost twice as much for no benefit here.
* A local model would need a GPU and reach a lower quality on French micro-history; another provider would mean a second integration to maintain.

### Consequences

* Good, because the cost of a full run is halved.
* Bad, because a run takes up to hours instead of minutes, and needs resume support.
