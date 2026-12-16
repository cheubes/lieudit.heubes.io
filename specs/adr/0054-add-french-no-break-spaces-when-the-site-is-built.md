---
status: accepted
date: 2026-12-16
---

# Add the French no-break spaces when the site is built

## Context and Problem Statement

French typography puts a no-break space before `:`, `;`, `!` and `?`, so that the sign never starts a line. The published files mostly put an ordinary space there: 4,211 times in the facts, whose templates write "Protection : …" and whose sources write the same, 115 times in 84 French stories, whose writer prompt asks for the no-break space but is not always followed, and 47 times in the Mérimée addresses that list several streets ("1 rue Champollion ; 51 rue des Écoles"). No deterministic check looks at it. The stories are written by the agents only, and a change of fact text makes the stories of the place stale.

## Considered Options

* Replace the space when the site reads the published files
* Replace it when `lieudit export` writes the published files
* Fix it at the source: the templates of the facts, and the writer prompt

## Decision Outcome

Chosen option: "Replace the space when the site reads the published files", because it fixes every page, tile and structured data at once, at the next build, and changes neither a story nor a fact. The site replaces an ordinary space before these four signs with a no-break space in the addresses and the facts, which are in French on the pages of both languages, and in the French stories. The English stories are left as they are.

The other options were rejected for these reasons:

* At the export, the fix would also reach the reusers of the open data, but it would wait for the next export of the 5th district, and the published texts would no longer be those the agents wrote and verified, nor those of the sources.
* At the source, almost every fact would change: the stories of the 282 published places would all be stale, to be written and reviewed again for spaces.

### Consequences

* Good, because the reader sees French typography on every page, with no data run.
* Good, because the published files stay what the sources and the agents gave.
* Bad, because the reusers of `data/published/` get the ordinary spaces.
* Bad, because a sign without any space before it is left as it is: in the data, these are web addresses, times and inscriptions, which must not change.
