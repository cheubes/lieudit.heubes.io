---
status: accepted
date: 2026-12-10
---

# Locate the reader in the foreground only, never store or send the position

## Context and Problem Statement

"Around me" needs the reader's position. Proximity alerts would need background location, which a website cannot get and which raises privacy concerns.

## Considered Options

* Geolocation only after the button, foreground only, position kept in memory, never stored or sent
* Background location through a native app
* Approximate location from the IP address

## Decision Outcome

Chosen option: "Foreground only, in memory", because it gives the main journey with the strongest privacy, and needs no app.

The other options were rejected for these reasons:

* Background location needs a native app, out of scope (ADR-0003).
* IP location is too imprecise for a street and sends data to a third party.

### Consequences

* Good, because the privacy statement is simple and verifiable (AC-SITE-16).
* Bad, because there are no proximity alerts.
