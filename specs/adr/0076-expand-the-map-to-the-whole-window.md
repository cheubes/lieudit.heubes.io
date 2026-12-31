---
status: accepted
date: 2026-12-31
---

# Expand the map to the whole window

## Context and Problem Statement

On a phone, the map of the home page is 60% of the screen high, under the introduction, the "Around me" button and the search field. It takes the whole height only while the "Around me" panel is open (ADR-0051), with the sheet over it. The maintainer asks for a full screen map, on phones above all.

The Fullscreen API hides the bars of the browser, but Safari on iPhone gives it to videos only.

## Considered Options

* Expand the map to the whole window of the browser, with CSS, on every device
* The Fullscreen API where it exists, and the window elsewhere
* The full screen control of MapLibre
* Expand the map as soon as the reader touches it

## Decision Outcome

Chosen option: "Expand the map to the whole window", because it behaves the same on every device. Installed on the home screen, the site has no browser bar, and the map then takes the whole screen.

- A button under the zoom buttons expands and reduces the map. `Esc` reduces it.
- The kind filter and the panel stay, and the "Around me" button moves over the map, so that a walker starts it without leaving the expanded map.
- The address search stays on the page: the map is reduced when the position is refused, since the message sends the reader to the search.
- The mode is not remembered, and its use is not measured.
- The maps of the place pages do not change.

The other options were rejected for these reasons:

* The Fullscreen API gains the height of the bars on Android, but gives two behaviors to design and to test. It can come later, over this one.
* The control of MapLibre expands the map alone by default: the filter and the panel are outside of it.
* A map that expands at the first touch surprises the reader who only scrolls the page.

### Consequences

* Good, because the map can be explored on a phone without the page around it.
* Bad, because the bars of the browser stay, unless the site is installed.
* Bad, because the back button of Android leaves the page instead of reducing the map.
* Bad, because the offline notice of the header is hidden while the map is expanded.
