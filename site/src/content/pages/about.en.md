## What Lieu-dit is

Lieu-dit tells the invisible history of the places of Paris: who lived behind a facade, what a street used to be called, what a plaque commemorates, what a protected building hides. Each story is written from public data, and only from it. A "lieu-dit" is a named place; read as "le lieu dit", it is also what the place says.

<!-- districts-covered -->

<h2 id="method">How the stories are written</h2>

- Each story is written by an artificial intelligence model, from the facts listed under it, and only from them.
- Each sentence cites the facts it rests on. An automatic check, then a second pass of the model, verify every sentence against its facts. A story that fails three times is not published.
- The stories of memorial places (deportations, executions, victims of wars or attacks) go through a third pass of the model, which checks the restraint of their tone. A person reads, before they are published, the stories that the model is unsure about.
- Errors remain possible. The facts shown under each story are the reference, and the "Report an error" link of each page is the way to correct them.

## Sources

<!-- sources-table -->

The names of the districts come from the [Arrondissements de Paris](https://opendata.paris.fr/explore/dataset/arrondissements/) dataset of the Ville de Paris, under ODbL 1.0. No text from Wikipedia is used.

## Licenses

- The code of the site and the stories are in the public domain, under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/).
- The places and the facts are published under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/), because they derive from databases of the Ville de Paris published under that license.
- The IGN map layers are under the Licence Ouverte 2.0.
- The photos of the monuments come from [Wikimedia Commons](https://commons.wikimedia.org/). Each keeps its own license, written under it with the name of its author. They are reduced copies, neither cropped nor retouched.

The code is on [GitHub](https://github.com/cheubes/lieudit.heubes.io), and the published data is in the [data/published](https://github.com/cheubes/lieudit.heubes.io/tree/main/data/published) folder.

<h2 id="privacy">Privacy</h2>

- No cookie, no advertising, no account, no tracking.
- Your position, when you use "Around me", stays on your device: its coordinates are never sent or stored. To show what is around you, the site still asks GitHub, its host, for the places of the square of about 800 m by 600 m you are in and of the eight squares around it, and the map, centered on you, asks the IGN for its layers. These requests give away the area you are in.
- When you leave the map, its center, its zoom and its settings are kept on your device, until the tab is closed, so that you find it again on your return. If the map is centered on you, the place you opened is kept instead, never your position.
- The map layers and the address search come from the IGN Géoplateforme (`data.geopf.fr`), which receives the map area displayed and the text typed in the search.

<!-- measurement -->

### Audience measurement

The site counts its visits, without cookie and without storing anything on your device, for two reasons only: knowing which places are read, to choose the stories to review first, and knowing how readers arrive, from a search engine, "Around me" or the address search.

- What is counted: the pages viewed, by their path only; the site you come from; the country; the screen width; and these actions: starting "Around me", choosing an address in the search, without its text, changing the historical map, saying which, clicking "Report an error", showing the offline page.
- What never is: your position, the text you type, any identifier that would follow you from one visit or site to another.
- The service is [GoatCounter](https://www.goatcounter.com/), whose servers are in the European Union. The site sends this information itself, without loading any script of the service. GoatCounter also receives your IP address and the name of your browser, which it uses to count the visits and find the country, without keeping them.
- The data is deleted after 25 months.

<!-- measurement-control -->

<!-- /measurement -->

## Report an error or ask for a removal

Each place page has a "Report an error" link, which opens a [form on GitHub](https://github.com/cheubes/lieudit.heubes.io/issues/new?template=story-error.yml) already filled in with the place concerned. A place can be removed at any time, for any reason: an error, privacy, a request from a person concerned. So can a photo, without its place. The removal takes effect at the next publication.

## Legal notice

See the [legal notice](/en/legal/).

## Credits

- Fonts: Fraunces and Public Sans, under the SIL Open Font License 1.1.
- Icons: Lucide, under the ISC license.
- Map: MapLibre GL JS, under the BSD-3-Clause license.
