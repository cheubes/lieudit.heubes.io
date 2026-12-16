---
status: accepted
date: 2026-12-16
---

# Take error reports and requests through GitHub only

## Context and Problem Statement

Readers must be able to report an error in a story, to ask for the removal of a place (FS-CONTENT-5), and to reach the publisher named in the legal notice. Each place page links to an issue form of the repository, prefilled with the place and the language. Question Q9 asked whether to add an e-mail address, for readers without a GitHub account.

## Considered Options

* GitHub issues only
* GitHub issues, and an e-mail address

## Decision Outcome

Chosen option: "GitHub issues only", because it keeps a single channel to follow, every report stays public and tied to its place by the prefilled form and to the change that fixes it, and no personal address is published and exposed to spam.

The other option was rejected for this reason:

* An e-mail address adds a second channel to follow, whose reports are neither public nor linked to their place and their fix, and publishes an address that attracts spam.

### Consequences

* Good, because each report is public, traceable, and closed by the change that answers it.
* Bad, because a reader without a GitHub account can neither report an error nor ask for a removal.
* Bad, because every request is public, a request for the removal of a place for privacy reasons included: GitHub has no private issues, and the form warns not to include personal information.
