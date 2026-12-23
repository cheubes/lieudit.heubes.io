---
status: accepted
date: 2026-12-23
---

# Write several districts at once

## Context and Problem Statement

Step 18 publishes the 19 other districts: the dry runs of 2026-12-23 count 12,316 stories, about 185 million tokens, 22 times the run of the 5th district. A data run covers one district (ADR-0033), and the `write-stories` skill starts six agents at a time at most. When a run retries a few stories, fewer than six agents work, and the subscription that the agents use (ADR-0032) is partly idle.

Three things prevent several runs at once in the same working copy:

- DuckDB admits one process at a time on the work database: a `lieudit write` that starts while another one runs fails on the lock.
- After each step, the skill stops if `git status` changed: an export or a change of branch made for one district stops the conversations of the others.
- Each export rewrites the shared files of `data/published/` (`places.jsonl`, `facts.jsonl`, `slugs.json`, `meta.json`): two data run pull requests open at once conflict.

## Considered Options

* Waves of districts written at once, each in its own conversation, then published one after the other
* One district at a time
* More than six agents in one conversation
* One working copy per district, with its own work database

## Decision Outcome

Chosen option: "Waves of districts written at once", because the agents then use the subscription up to its limit, while each district keeps its own run, dry run, approval and pull request.

- A wave is a few districts, three to start with, each written in its own Claude Code conversation with the `write-stories` skill, after the maintainer approves its dry run.
- A `lieudit` command that finds the work database held by another one waits for it, up to `DATABASE_LOCK_WAIT_SECONDS` of `config.py` (600 seconds), then fails with a one-line message (AC-PIPE-25). A step of a run holds it for seconds; only a long `build` could exceed it, and none runs during a wave.
- Nothing changes the working copy while the wave runs: no export, no change of branch, no `build`. When every run of the wave is complete, the districts are exported and their pull requests opened one at a time, each from `main` after the merge of the previous one.
- The six agents at most stay a limit of each conversation.

The other options were rejected for these reasons:

* One district at a time leaves the subscription partly idle while a run retries a few stories.
* More agents in one conversation reach the usage limit sooner in the same way, and leave a conversation with one district idle as often.
* The work database is not committed: one per working copy means a configurable path, copies of the build and of the attempts to keep in step, for a small gain.

### Consequences

* Good, because three districts move forward while one of them waits for its retries.
* Good, because a command that collides with another waits instead of stopping the run.
* Bad, because the usage limit is reached sooner: a wave lasts as long as the subscription allows, and resumes with the same command in each conversation.
* Bad, because the districts of a wave are published only when the whole wave is written.
