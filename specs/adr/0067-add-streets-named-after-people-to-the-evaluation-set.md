---
status: accepted
date: 2026-12-21
---

# Add streets named after people to the evaluation set

## Context and Problem Statement

The evaluation set measures each prompt or model change on 50 places (ADR-0024), whose facts were frozen on 2026-12-11. Since then, the streets gained the facts that Wikidata gives on the people they are named after (ADR-0048), and a story must name each person of a double name (ADR-0047). No street of the set has these facts: the next prompt change (step 19 of the implementation plan) would be measured on streets that no longer look like those of a data run. Most eligible places are streets: 4,788 of 6,441 in the build of 2026-12-17.

## Considered Options

* Add six streets named after people, with facts frozen now
* Freeze the facts of the 50 places again
* Leave the set as it is

## Decision Outcome

Chosen option: "Add six streets", because the set covers the new facts and the new rule, and its 50 places, their annotations and their control errors stay as they were.

The six streets lie in six districts: two named after two people (rue Alice Domon et Léonie Duquet, rue Nungesser et Coli), two after a woman, whose occupations have a female form (place Cheikha Remitti, esplanade Renée Lebas), and two whose narrative facts all come from Wikidata (villa Charles Bénard, impasse Saint-Pierre). Their facts are frozen on 2026-12-21, and Claude Code annotates them from the facts alone, before any story of them exists (ADR-0039).

The set is added to before the reference measure of `writer-1`, so that `writer-1` and `writer-2` are measured on the same 56 places.

The other options were rejected for these reasons:

* Freezing the 50 places again would change the input of every street, and the annotations would all have to be checked again.
* Without these streets, the facts that most streets now hold and the rule of ADR-0047 are not measured.

### Consequences

* Good, because the measure of a prompt change covers the facts that most places of a data run hold.
* Bad, because an evaluation run grows from 100 to 112 stories.
* Neutral, because the 50 other places keep their facts of 2026-12-11: their streets still lack the facts of ADR-0048.
