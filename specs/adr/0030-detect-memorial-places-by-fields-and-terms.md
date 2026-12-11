---
status: proposed
date: 2026-12-11
---

# Detect memorial places by dataset fields and terms, whatever their kind

## Context and Problem Statement

Every memorial story gets a restrained tone and a full human review (ADR-0023), so a memorial place that is not detected before writing is published without either. The first draft searched a list of words in the inscriptions of the plaques, and relied on the theme chosen by the writer for the other kinds. The proof of concept found three gaps: the classification of the plaques dataset (period, persons honored) finds 367 plaques that the words of the draft miss; streets named after people shot or deported, and monuments such as the Mémorial de la Shoah or the Bataclan, are not detected before writing; and the word "mort" alone flags 245 plaques, most of which only say where a person died.

## Considered Options

* The fields of the plaques dataset, and a list of expressions searched in the facts of every place
* The fields and a list of single words, for plaques only
* The list only, or the fields only

## Decision Outcome

Chosen option: "The fields of the plaques dataset, and a list of expressions searched in the facts of every place", because a story about a person who was shot needs the same care on a street as on a plaque, and expressions ("mort pour", "mort en déportation") keep the ordinary deaths out.

The other options were rejected for these reasons:

* Plaques only would let the place Marc Bloch be published without anyone having read its story.
* The fields only exist for the plaques, and 43% of the records have no period; the list alone misses plaques that the fields find.

### Consequences

* Good, because 249 streets and 18 monuments join the 625 plaques that are reviewed, and an ordinary death no longer calls for a memorial tone.
* Bad, because about 1,780 stories have to be reviewed by hand before the first publication.
* Bad, because the list of expressions has to be maintained: a wording it does not know goes through, unless the writer gives the place the theme `war-and-resistance`.
