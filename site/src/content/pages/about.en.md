## What Lieu-dit is

Lieu-dit tells the invisible history of the places of Paris: who lived behind a facade, what a street used to be called, what a plaque commemorates, what a protected building hides. Each story is written from public data, and only from it. A "lieu-dit" is a named place; read as "le lieu dit", it is also what the place says.

<!-- districts-covered -->

<h2 id="method">How the stories are written</h2>

- Each story is written by an artificial intelligence model, from the facts listed under it, and only from them.
- Each sentence cites the facts it rests on. An automatic check, then a second pass of the model, verify every sentence against its facts. A story that fails three times is not published.
- Before a district is published, a person reads a sample of 50 stories per language: if more than 2% of the sentences are not supported by their facts, the district is not published. The stories of memorial places (deportations, executions, victims of wars or attacks) are all read.
- Errors remain possible. The facts shown under each story are the reference, and the "Report an error" link of each page is the way to correct them.

## Sources

<!-- sources-table -->

The names and the centers of the districts come from the [Arrondissements de Paris](https://opendata.paris.fr/explore/dataset/arrondissements/) dataset of the Ville de Paris, under ODbL 1.0. No text from Wikipedia is used.

## Licenses

- The code of the site and the stories are in the public domain, under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/).
- The places and the facts are published under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/), because they derive from databases of the Ville de Paris published under that license.
- The IGN map layers are under the Licence Ouverte 2.0.

The code is on [GitHub](https://github.com/cheubes/lieudit.heubes.io), and the published data is in the [data/published](https://github.com/cheubes/lieudit.heubes.io/tree/main/data/published) folder.

<h2 id="privacy">Privacy</h2>

- No cookie, no advertising, no account, no tracking.
- Your position, when you use "Around me", stays on your device: its coordinates are never sent or stored. To show what is around you, the site still asks GitHub, its host, for the places of the square of about 800 m by 600 m you are in and of the eight squares around it, and the map, centered on you, asks the IGN for its layers. These requests give away the area you are in.
- The map layers and the address search come from the IGN Géoplateforme (`data.geopf.fr`), which receives the map area displayed and the text typed in the search.

## Report an error or ask for a removal

Each place page has a "Report an error" link, which opens a [form on GitHub](https://github.com/cheubes/lieudit.heubes.io/issues/new?template=story-error.yml) already filled in with the place concerned. A place can be removed at any time, for any reason: an error, privacy, a request from a person concerned. It leaves the site at the next publication.

## Legal notice

See the [legal notice](/en/legal/).

## Credits

- Fonts: Fraunces and Public Sans, under the SIL Open Font License 1.1.
- Icons: Lucide, under the ISC license.
- Map: MapLibre GL JS, under the BSD-3-Clause license.
