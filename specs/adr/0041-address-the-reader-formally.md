---
status: accepted
date: 2026-12-14
---

# Address the reader formally in French

## Context and Problem Statement

The French texts of the site sometimes speak to the reader: the privacy section of the "About" page, the legal notice, the messages of "Around me", the measurement opt-out. The functional specifications had them address the reader informally ("tu"). A public heritage guide speaks to readers it does not know, of every age, many of whom expect the formal register.

## Considered Options

* "vous", the formal register
* "tu", the informal register
* No address at all: impersonal sentences only

## Decision Outcome

Chosen option: "vous", decided by the maintainer: it is the register a reader expects from a public guide that does not know them.

The other options were rejected for these reasons:

* "tu" sounds familiar to a part of the readers, and is unusual on a site that speaks about heritage and memorial places.
* Impersonal sentences make the messages of "Around me" and of the privacy section longer and vaguer, where they must be read in a few seconds.

### Consequences

* Good, because the tone is the same for every reader, and fits the memorial places.
* Neutral, because the stories do not change: they address no one in the imperative, and the writer prompt does not set the register.
* Bad, because a story could still address the reader as "tu": no deterministic check looks for it, only the human review.
