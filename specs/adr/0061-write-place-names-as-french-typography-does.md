---
status: accepted
date: 2026-12-18
---

# Write place names as French typography does, and correct the mistakes of the sources

## Context and Problem Statement

The name of a place was the one its source gives. Eighteen of the 282 published names show it: fifteen start with "Ecole" or "Eglise" without the accent of their capital, Mérimée writes "Sorbonne (La)", a plaque is called "Institut National / des Jeunes Sourds de Paris" after a line break of its source, and another "Laurent Shwartz", for the mathematician Laurent Schwartz. The name is the title of the page, the label on the map, and part of the slug, which is frozen once published (ADR-0019). Over the whole of Paris, the rules below change 278 of the 4,485 names of monuments and plaques.

## Considered Options

* Rules in the pipeline for what typography settles, and a file of corrections by hand for the mistakes of the sources
* The rules alone
* The file alone

## Decision Outcome

Chosen option: "Rules and a file of corrections", because the rules cost nothing for the districts to come, and no rule can know that a person's name is misspelled.

The rules apply to the names of monuments and plaques, and not to streets, whose official names are already right:

* a closed list of words takes the accent of its capital ("École", "Église", "État", "Étienne"…);
* the article that Mérimée puts in parentheses at the end goes first ("La Sorbonne");
* ` / ` followed by a lowercase letter is a line break, read as a space. Followed by a capital, it separates two names and stays ("Sergent-chef Meresse / Caporal Poret").

The corrections are in `data/published/corrections.yml`, on the model of `exclusions.yml`: a place ID, a name, a reason and a date. Each one needs the approval of the maintainer.

The other options were rejected for these reasons:

* The rules alone leave misspelled names, although the source can take months to correct them.
* The file alone asks for an entry per school, in each district.

### Consequences

* Good, because names are written the same way whatever their source.
* Good, because the corrections are public, with their reason.
* Neutral, because the facts keep the text of the source: the name fact of a plaque still reads "Laurent Shwartz", since it quotes its record.
* Bad, because the name is in the input of the writer: the stories of a renamed place become stale and are written again.
* Bad, because a word missing from the list keeps its bare capital until it is added.
