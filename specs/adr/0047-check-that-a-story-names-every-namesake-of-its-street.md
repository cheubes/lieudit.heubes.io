---
status: accepted
date: 2026-12-14
---

# Check that a story names every namesake of its street

## Context and Problem Statement

Some streets are named after several people: "Place Josette et Maurice Audin", "Rue Pierre et Marie Curie". The source often gives the origin of the name for one of them only. In the first data run of the 5th district, the story of the place Josette et Maurice Audin says that the place "porte le nom de Maurice Audin", and names Josette Audin only within the full name of the place, in the sentence on its renaming in 2022. The maintainer rejected this kind of output: the text contradicts the name it explains. These double names are often a late correction that adds a woman to the name of a street, and a story that leaves her out repeats the omission that the renaming corrected.

The rule must catch the case where the story gives the full name of the street, as this one does, and must not rewrite every story of a district.

## Considered Options

* A deterministic check: each capitalized word of the name of a street joining several people with "et" appears in the body, outside the full name of the street
* A rule in the writer instructions, in a new prompt version
* The same check, counting the full name of the street

## Decision Outcome

Chosen option: "A deterministic check", because it rejects the story at once with a reason the writer can act on, it applies to every later attempt, and it does not change the input hash of the stories (section 9 of `writing-and-verification.md`), so the stories already verified that pass it are not written again. The stories that fail it are marked `error` in review and written again under the check.

The other options were rejected for these reasons:

* A new writer prompt makes every story of the district stale: about 4 million tokens for the 5th district, plus two evaluations, for a fault that concerns 2 stories of 308 street stories there.
* Counting the full name of the street lets the faulty story through: its sentence on the renaming already holds every word of the name.

The check applies to streets only. A plaque or a monument named "X et Y" does not necessarily honor two people ("Mosquée de Paris et Institut musulman"), and its facts usually name both.

### Consequences

* Good, because the story names each person the street honors, even when the facts describe one of them only.
* Bad, because the check cannot make the story say who the second person is when no fact says it: a story can name Josette Audin without saying who she was. Only a source describing her would.
* Neutral, because the check relies on the capital letters of the name: a namesake written in lowercase in the name would be missed.
