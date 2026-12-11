---
status: accepted
date: 2026-12-11
---

# Show three map layers from the Geoplateforme

## Context and Problem Statement

The place page compares today's map with older ones, at street zoom. The proof of concept displayed seven layers of the Géoplateforme at zoom 16 to 18 in three places (Mouffetard, Temple, Belleville), compared four styles of Plan IGN, and looked at the historical plans of the APUR.

## Considered Options

* Plan IGN, aerial photographs 1950–1965 and État-major map 1820–1866, with the `gris` style for the base map
* The same, plus other layers of the Géoplateforme: Paris 1949, État-major 1818–1824, surroundings of Paris 1906, Cassini
* The same, plus the plans of the APUR: Vasserot 1810–1836, Lefèvre 1855

## Decision Outcome

Chosen option: "Plan IGN, aerial photographs 1950–1965 and État-major map 1820–1866, with the `gris` style for the base map", because the three layers cover all of Paris, stay readable at the zoom of the place page and are under Licence Ouverte; the `gris` style is the only one that keeps dark labels without colors that compete with the markers.

The other options were rejected for these reasons:

* The État-major map of 1818–1824 is blank inside Paris. Cassini (last zoom 14) and the 1906 map (last zoom 15) are unreadable at street zoom. The 1949 photographs show the same city as those of 1950–1965, with more scratches.
* The plans of the APUR are the most precise and several are under ODbL, but Vasserot has no tile service, the map server answered with errors during the proof of concept, and it would add a second host to the privacy section (ADR-0011). They can come back as tiles of our own in a later version.

### Consequences

* Good, because the site keeps one map host, and each layer tells something different.
* Bad, because the État-major map has no tile beyond zoom 15: it is enlarged four times on the place page, and looks soft.
