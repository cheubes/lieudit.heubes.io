# Home page

Status: approved

## Goal

Answer "what is there to know around here?" in a few seconds, on a phone in the street, and let readers at home explore Paris by district. The page must say at a glance what the site is: the hidden stories of the places of Paris, told from public sources.

## Content and structure

1. Shared header and footer (`style-guide.md`).
2. Introduction, short, above the map on mobile and in the side panel from 1024 px (texts in `src/i18n/`):
   - French: "Lieu-dit" / "Les histoires cachées des lieux de Paris, racontées à partir des sources publiques."
   - English: "Lieu-dit" / "The hidden stories of the places of Paris, told from public sources."
   - While some districts have no published place, a line under it names those covered (FS-SITE-10): "Arrondissements couverts pour l'instant : 5e." / "Districts covered so far: 5th."
3. "Around me" button (primary action) and the address search field.
4. Map of Paris (`technical-specifications.md`, "Map"), at least 60% of the viewport height on mobile, with the filter by kind of place over it (`style-guide.md`, "Kind filter").
5. "Around me" panel: bottom sheet on mobile, side panel from 1024 px (`style-guide.md`).
6. Under the map: the list of the 20 districts, each with its count of places, or "Bientôt" / "Coming soon" when it has none, linking to its district page. It is the path to every place without JavaScript and for search engines.

## Map behavior

- Initial view: all of Paris. District markers with their counts up to zoom 14, for the districts that have published places. A click or tap on a district marker zooms to the district.
- From zoom 15: place markers of the visible area, loaded by tiles (AC-SITE-07).
- A click or tap on a place marker opens its card in a popup. A second marker replaces it. `Esc` or a click on the map closes it.
- Filter by kind (ADR-0075): the three kinds are shown at first. Turning one off hides its markers, removes its places from the counts of the districts and from the list of the panel, and closes the card of a place it hides. A district without any place of the kinds shown has no marker. The list of districts under the map keeps its total counts. The last kind shown cannot be turned off. Only a return to the map keeps it (ADR-0078): a reload shows every kind.
- Expanded map (ADR-0076): a button under the zoom buttons expands the map to the whole window. The kind filter, the zoom buttons and the panel stay, and the "Around me" button moves to the bottom of the map. The header, the introduction, the address search, the list of districts and the footer are hidden and out of reach of the keyboard. The same button or `Esc` reduces the map, which keeps its center and zoom; when a card is open, `Esc` closes the card first. When the position is refused or unavailable, and when the reader follows the link of the map failure, the map is reduced by itself, since the address search and the list of districts are outside. Only a return to the map keeps it (ADR-0078): a reload shows the page.
- Return to the map (ADR-0078): the back button of the browser and the `#map` fragment, as set by the place pages, bring back the center, the zoom, the filter by kind and the expanded map, before any other fragment. The panel is not brought back, unless the browser kept the whole page. The refresh button of the installed site does the same (ADR-0079), and starts on Paris when the map is centered on the reader. A reload of the browser, or a link without fragment, starts again on Paris.
- A `#district=<district id>` fragment in the URL, as set by the district pages, starts the map on that district.
- A `#place=<lat>,<lon>` fragment, as set by the place pages without JavaScript, starts the map at zoom 16 on that point, when it is in Paris.

## "Around me"

Behavior of FS-SITE-3 and "Around me" in `technical-specifications.md`.

| State | Display |
|---|---|
| Idle | Button "Autour de moi" / "Around me" |
| Waiting for the position | Button "Localisation …" / "Locating…" with the `x` icon. It keeps the focus, and activating it cancels the request and returns to Idle (ADR-0050). No position after 15 s: as "Refused or unavailable" |
| Active, places found | List of up to 20 places within 500 m, nearest first; the map zooms to show them (ADR-0081) and follows the position until the reader pans it, then a "Recentrer" / "Recenter" button appears |
| Active, places found, but a tile around the position could not be loaded, after a second try or offline (ADR-0077) | The list, with "La liste est peut-être incomplète : une partie de la zone n'a pas pu être chargée." / "The list may be incomplete: part of the area could not be loaded." The message leaves once the tile loads |
| Active, nothing within 500 m | "Aucun lieu à moins de 500 m. Déplacez la carte pour explorer." / "No place within 500 m. Move the map to explore." While some districts are not covered, followed by the line that names those covered |
| Active, every place within 500 m hidden by the filter | "Aucun lieu des types choisis à moins de 500 m. Le filtre de la carte en masque d'autres." / "No place of the chosen kinds within 500 m. The map filter hides others." |
| Page hidden while active | The position is no longer followed (ADR-0017), and the list stays (ADR-0057): "Votre position n'est plus suivie. Appuyez sur "Autour de moi" pour la suivre à nouveau." / "Your position is no longer followed. Press "Around me" to follow it again." The arrows are relative to north, with the note that says so, and the button is back to Idle (AC-SITE-33) |
| Refused or unavailable | "Votre position n'est pas disponible. Cherchez une adresse à la place." / "Your position is not available. Search for an address instead." Focus moves to the search field (AC-SITE-09) |
| Outside Paris | "Lieu-dit ne couvre que Paris pour l'instant." / "Lieu-dit only covers Paris for now." Map on Paris (AC-SITE-10) |
| Offline | The list uses the tiles already loaded, with the offline notice (AC-SITE-17). When no place is found and a tile around the position could not be loaded: "Les lieux de cette zone n'ont pas pu être chargés." / "The places of this area could not be loaded.", instead of the message of an empty area |

The close button of the panel stops "Around me", as the button does, or closes the list of an address, and moves the focus to the "Around me" button.

## Address search

As in "Address search" (`technical-specifications.md`). Choosing a suggestion fills the same panel as "Around me", titled "Autour de {address}" / "Around {address}", without following any position, and the map zooms in the same way. When the search cannot be reached (offline, error of the service): "La recherche d'adresse ne répond pas pour l'instant." / "The address search is not responding right now."

## States

- **Loading**: the introduction, the buttons and the district list are static HTML, usable before the map loads. The map area shows `--color-surface-sunken` until the style is ready.
- **Without JavaScript**: the "Around me" button, the search field and the map are hidden. In their place, "La carte, "Autour de moi" et la recherche d'adresse ont besoin de JavaScript." / "The map, "Around me" and the address search need JavaScript.", with the link to the district list of the map failure (AC-SITE-34).
- **Map failure** (style or tiles unreachable): message in the map area, "La carte ne peut pas s'afficher. La liste des arrondissements reste disponible." / "The map cannot be displayed. The list of districts is still available.", with a link to it. "Around me" still works as a list.

## Responsive

- Mobile: introduction, buttons, map, bottom sheet over the map, district list below. While the panel is open, the map fills the height of the screen and the page scrolls to it (ADR-0051).
- From 1024 px: side panel of 380 px on the left (introduction, buttons, search, list), map on the rest of the width, district list below.
