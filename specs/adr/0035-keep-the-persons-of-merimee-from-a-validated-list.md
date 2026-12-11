---
status: accepted
date: 2026-12-11
---

# Keep the persons of Mérimée from a validated list

## Context and Problem Statement

ADR-0022 keeps a person only when their date of death is known. Mérimée links 153 persons to monuments of Paris (Picasso, Chanel, Voltaire, the Curies, …) without any date: the rule leaves them all out, and nine monuments lose the facts that made them eligible. These are among the facts readers look for most: who lived or worked here.

## Considered Options

* Keep the persons that the maintainer validated, listed by record in a file of the repository; leave out any other
* Leave them all out, as ADR-0022 says
* Keep them all, since Mérimée is an official public database
* Look for their dates of death in Wikidata by name

## Decision Outcome

Chosen option: "Keep the persons that the maintainer validated", because it brings these facts back without opening the door to a living person whom a later update of Mérimée would add.

The list was validated on 2026-12-11, after a check of every name: the famous ones are known to be dead, and the others are linked to buildings of 1935 at the latest, as owners or sponsors, and would be at least 109 years old.

The other options were rejected for these reasons:

* Leaving them all out protects nobody, since they are dead.
* Keeping them all would publish without review whatever name Mérimée adds.
* A search by name would attach the dates of homonyms.

ADR-0022 still holds for every other source.

### Consequences

* Good, because a person added to Mérimée stays out until the maintainer accepts them.
* Bad, because a correction of the wording of a name in Mérimée also takes the person out, until the list is updated. `build` counts them.
