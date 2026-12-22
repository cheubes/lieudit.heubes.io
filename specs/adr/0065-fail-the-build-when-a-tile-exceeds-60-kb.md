---
status: accepted
date: 2026-12-21
---

# Fail the build when a tile exceeds 60 kB

## Context and Problem Statement

The places of the map are served in one JSON file per geohash cell of precision 6 (ADR-0015). A file stays under 60 kB uncompressed, so that "Around me", which loads nine of them, stays fast on a mobile network. The specifications said that the proof of concept would revisit the precision if a cell exceeded it. The proof of concept is closed, and nothing checks the limit: the site is published district by district (ADR-0033), and a dense district could cross it unnoticed. Projected on the build of 2026-12-17, the fullest cell of Paris would hold 120 places, about 46 kB.

## Considered Options

* The build fails and names the tile
* A warning in the build log
* No check: the projection leaves a margin

## Decision Outcome

Chosen option: "The build fails and names the tile", because the limit is then checked on every build, in CI and before each deployment, with the published data that the readers would get.

The size is that of the file the site serves, in bytes of UTF-8. A tile over the limit calls for a new decision on the precision or on what a tile holds, as ADR-0015 foresaw.

The other options were rejected for these reasons:

* Nobody reads the build log of a passing build.
* The projection rests on the stories of one district: longer teasers or a denser district change it.

### Consequences

* Good, because a district cannot be published with tiles that slow "Around me" down.
* Bad, because the build of a whole district fails for one cell, until the precision or the content of the tiles changes.
