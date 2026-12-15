---
status: accepted
date: 2026-12-14
---

# Read the namesakes of streets on Wikidata

## Context and Problem Statement

Most streets of Paris are named after a person. The city gives one line about each of them in the origin of the name (`orig`): name, dates, occupation. A story can say little more about who the person was. The language model's own knowledge is excluded (ADR-0007), and so is the text of Wikipedia (ADR-0006). The pipeline already read the namesake of a street on Wikidata (P138), but only its label, and only when the city gives no origin. ADR-0047 left a gap open: a story can name Josette Audin without saying who she was.

A measurement on the 5th district, on 2026-12-14, linked its streets to their Wikidata items and read the items of their namesakes. Of 154 eligible streets, 67 are named after at least one person who has an item. The properties listed below give a median of 19 statements per man, from 2 to 67, and of 32 for the 4 women. Both streets of the district whose name joins two people have both of them in P138: Josette Audin has 10 statements, Marie Curie 55. 31 streets that are not eligible are named after a person who has an item, among them the rue Pascal.

## Considered Options

* For each human that the item of a street names in P138, read a closed list of properties, as narrative facts of the street
* The same, with facts that are not narrative, so that eligibility does not change
* The same, for monuments too
* Keep the origin given by the city only

## Decision Outcome

Chosen option: "For each human that the item of a street names in P138, read a closed list of properties, as narrative facts of the street", because it says who the person was from a CC0 source, statement by statement, checked like any other fact, and gives each person of a double name facts of their own.

The other options were rejected for these reasons:

* With facts that are not narrative, a street whose only material is the person it honors keeps no page, although the person is what there is to tell: the rue Pascal would still have no story.
* Monuments were not measured, and the need came from the streets.
* The city's origin only leaves the gap of ADR-0047 open.

The properties read are the dates and places of birth and death, occupation, field of work, education, employers, positions, awards, memberships, notable works, spouse, children, parents, siblings, influences and students (`technical-specifications.md`, "Wikidata"). The number of statements per property is not limited: the writer chooses what to tell, within 160 words.

French labels of occupations and positions are either masculine ("professeur") or double ("physicien ou physicienne"). When the person is a woman, their French female form (P2521) is used when the value has one: "physicien" for Marie Curie would repeat in the facts the omission that the double names of streets correct. When the person is a man, their French male form (P3321) is used the same way: "physicien ou physicienne" for Pierre Curie reads as if the source did not know him.

No date of death is required. A street of Paris honors a dead person, and nothing is read about where anyone lives (FS-CONTENT-6).

### Consequences

* Good, because a story of a street can say who its namesakes were, each of them.
* Good, because the stories gain material without any change to the prompts.
* Bad, because Wikidata gives a résumé, not anecdotes: those stay in the text of Wikipedia (ADR-0006).
* Bad, because in the 5th district, about 134 verified stories get new facts and are written again, and 31 streets become eligible: 62 new stories.
* Bad, because the list of facts of a place page gets long for a well-documented person: 67 facts for Laplace.
* Neutral, because a relative or a student named in a fact may be alive: only their name is given, never where they live (FS-CONTENT-6).
