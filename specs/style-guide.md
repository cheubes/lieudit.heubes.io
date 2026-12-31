# Style guide

Status: approved

## Direction

An archive reading room, in daylight. Warm paper background, ink-dark text, a serif with character for names and headings, a sober sans-serif for reading on the move, one sealing-wax red for links and actions. The map stays quiet and grey so that the markers, and the stories, carry the color. The interface must read well outdoors, in sunlight, on a phone held in one hand: generous sizes, strong contrasts, large touch targets.

Light theme only (dark theme out of scope, `functional-specifications.md`).

## Colors

Tokens declared in `site/src/styles/tokens.css`. Contrasts computed according to WCAG 2.2, on `--color-bg` unless stated otherwise.

### Surfaces

| Token | Value | Usage |
|---|---|---|
| `--color-bg` | `#F7F3EA` | Page background |
| `--color-surface` | `#FFFDF8` | Cards, popups, "Around me" panel |
| `--color-surface-sunken` | `#EDE6D6` | Facts list, search field, footer |
| `--color-border` | `#D9CFBD` | Borders and separators, decorative only |
| `--color-scrim` | `rgb(31 36 48 / 0.4)` | Behind the mobile bottom sheet when expanded, and behind the gesture message of the place page map |

### Text

| Token | Value | Contrast | Usage |
|---|---|---|---|
| `--color-text` | `#1F2430` | 14.0:1 (12.5:1 on `surface-sunken`) | Main text, headings |
| `--color-text-muted` | `#5A6070` | 5.7:1 (5.1:1 on `surface-sunken`) | Secondary text, fact kinds, sources, distances, boundaries of form fields and of the sheet handle (3:1 at least, WCAG 1.4.11) |

### Accents and states

| Token | Value | Contrast | Usage |
|---|---|---|---|
| `--color-accent` | `#9A3412` | 6.6:1 (5.9:1 on `surface-sunken`) | Links, primary action, selected layer |
| `--color-accent-hover` | `#7C2D12` | 8.5:1 | Hover and pressed state of links and actions |
| `--color-on-accent` | `#FFFDF8` | 7.2:1 on `accent` | Text on an accent background |
| `--color-focus` | `#1F5FBF` | 5.5:1 | Focus outline, distinct from the accent |
| `--color-warning` | `#7A5200` | 6.2:1 | Offline notice, position messages |
| `--color-success` | `#2F6B3F` | 5.8:1 | Confirmation |

### Place kinds

Used for markers, kind badges and the left rule of place cards. Each kind also has its own marker shape and icon, so color never carries the information alone (FS-SITE-8). Contrasts above 3:1 on `bg` and `surface` for graphical objects, and above 4.5:1 for text.

| Token | Value | Contrast | Kind | Marker shape | Icon |
|---|---|---|---|---|---|
| `--color-kind-monument` | `#2C4A6E` | 8.2:1 | `monument` | Square | `landmark` |
| `--color-kind-plaque` | `#9A3412` | 6.6:1 | `plaque` | Circle | `message-square-quote` |
| `--color-kind-street` | `#3D6B4F` | 5.6:1 | `street` | Diamond | `signpost` |

## Typography

| Role | Font | Weight | Specifics |
|---|---|---|---|
| Place names, headings, logo, teaser | Fraunces (variable, optical size axis) | 500 to 700 | `font-optical-sizing: auto`, slight negative letter spacing on large sizes (`-0.01em`) |
| Body, story, interface, facts | Public Sans (variable) | 400 to 600 | |
| Distances, dates in lists | Public Sans | 600 | `font-variant-numeric: tabular-nums` |
| Inscriptions quoted in facts | Fraunces | 400 italic | |

Files: latin and latin-ext subsets of each, `woff2`, in `public/fonts/<family>/` with `OFL.txt`. Preloaded: Public Sans regular and Fraunces 600.

Scale (`--font-size-*`): `xs` 0.8125rem, `sm` 0.875rem, `base` 1.0625rem, `lg` 1.25rem, `xl` 1.5rem, `2xl` 2rem, `3xl` 2.5rem. The base is slightly larger than 1rem for outdoor reading.

- Line height: 1.6 for text, 1.2 for headings.
- Line length of the story: 62 characters at most.
- Place name (`h1`): `2xl` on mobile, `3xl` from 640 px. Teaser: Fraunces, `lg`, `--color-text`.

## Spacing, grid and responsive

- Spacing (`--space-*`), base 4 px: `1` 4px, `2` 8px, `3` 12px, `4` 16px, `5` 24px, `6` 32px, `7` 48px, `8` 64px.
- Radii: `--radius-sm` 4px (badges), `--radius-md` 8px (buttons, fields), `--radius-lg` 14px (cards, bottom sheet).
- Breakpoints: 640 px and 1024 px. Mobile first.
- Container of text pages: 720 px at most (`--width-text-page`). District page: 1080 px at most (`--width-list-page`), for its three columns of cards. Home page: map full width.
- Touch targets: 44 × 44 CSS px at least, including list items and layer buttons.
- Safe areas respected with `env(safe-area-inset-*)`, in particular for the bottom sheet and the footer.

## Components

### Header

Logo "Lieu-dit" in Fraunces 700 on the left (link to the home page of the language), language selector on the right (`FR` / `EN`, the current one marked with `aria-current`). When the site is installed and online, a refresh button before the selector (ADR-0079): `refresh-cw` icon in `--color-text`, 44 × 44 px, without border, "Actualiser" / "Refresh" for screen readers and as a tooltip. While it works, the icon turns, except with reduced motion, in `--color-text-muted`, and the name is "Actualisation …" / "Refreshing…". Offline notice under the header when offline: `--color-warning` text with the `wifi-off` icon, "Hors ligne : contenus déjà consultés uniquement" / "Offline: only content you already opened".

### Footer

On `--color-surface-sunken`: links to "About" and "Mentions légales" / "Legal notice", data update date ("Données mises à jour le …" / "Data updated on …"), licenses (code and stories CC0, data ODbL).

### Breadcrumb

Above the title of place and district pages: links in `sm`, separated by `›` in `--color-text-muted`; on the district page, the district is the current page, as text with `aria-current="page"`. Each item is 44 px tall.

### Place card

Used in map popups and in lists. Left rule of 4 px in the kind color. Kind badge (icon and label in the kind color), name in Fraunces `lg`, teaser in `sm`, then the distance and direction in "Around me" lists. The whole card is a link to the place page.

### Kind badge and theme badge

Kind badge: icon and label, kind color text on `--color-surface`. Theme badge: `--color-text-muted` text on `--color-surface-sunken`, `--radius-sm`, not a link in V1.

### Place photo (`PlacePhoto`)

Under the teaser: a `<figure>` as wide as the column. The photo is whole, never cropped nor enlarged, 480 px tall at most, centered on `--color-surface-sunken`, `--radius-lg`. Its place is reserved from its size, so that the text under it does not move. Credit under it, in `xs`, `--color-text-muted`: "Photo : {author}, {license}, via Wikimedia Commons (réduite)" / "Photo: {author}, {license}, via Wikimedia Commons (reduced)", where the license links to its text and "Wikimedia Commons" to the page of the file. Without an author, the credit starts at the license; the public domain reads "domaine public" / "public domain", without a link.

### Automatic writing note (`AiNote`)

Under the story, before the facts: `sparkles` icon in `--color-text-muted`, `sm` text: "Texte rédigé automatiquement à partir des faits ci-dessous, puis vérifié phrase par phrase. Comment ?" / "Text written automatically from the facts below, then checked sentence by sentence. How?" The last word links to the method section of the "About" page.

### Facts list (`FactList`)

On `--color-surface-sunken`, `--radius-lg`, compact: `--space-3` between facts and around them. A `<dl>`: fact kind label in `xs` uppercase spaced `--color-text-muted`, then the fact text in `sm`, followed on the same line, when it fits, by the source name as a link in `xs` with the `external-link` icon (14 px). The link keeps a 44 px touch target through vertical padding offset by a negative margin, so that it does not add height to the list. Inscriptions in Fraunces italic, without added quotation marks: an inscription may hold its own, and its kind label already announces it.

### "Around me" button and panel

- Button: primary action, `--color-accent` background, `--color-on-accent` text, `locate` icon, "Autour de moi" / "Around me". While waiting for the position: `x` icon, "Localisation …" / "Locating…", and the button cancels. When active: `locate-fixed` icon, "Arrêter" / "Stop".
- Panel: on mobile, a bottom sheet over the map with three heights (peek showing the count and first result, half, full), draggable and operable with a button, with a handle bar in `--color-text-muted`; while it is open, the map fills the height of the screen (ADR-0051); from 1024 px, a side panel on the left of the map.
- Panel header: the title and a close button (`x` icon, 44 px, "Fermer" / "Close" for screen readers).
- List items: place card with the distance ("120 m") and an arrow icon (`navigation-2`) rotated by the bearing, plus the cardinal direction in text.

### Kind filter (`KindFilter`)

Over the top left of the home page map: three toggle buttons (`aria-pressed`) in a labeled group, "Monuments", "Plaques", "Rues" / "Monuments", "Plaques", "Streets", 44 px tall, `sm`, `--radius-md`, 1 px border, each with the shape of its marker (14 px) in the kind color. They are also the legend of the map. Shown: `--color-surface` background, `--color-text` text, `--color-text-muted` border, filled shape, 600. Hidden: `--color-surface-sunken` background, `--color-text-muted` text and border, hollow shape, 400. The last kind shown is `aria-disabled`. The buttons wrap on narrow screens. The "Recenter" button and the map failure message come under them.

### Search field

Full width on mobile, `--color-surface-sunken`, 1 px `--color-text-muted` border, `search` icon, placeholder "Une adresse à Paris" / "An address in Paris". Suggestions in a listbox under the field, on `--color-surface`.

### Historical layer control

Under the place page map: a row of radio buttons styled as a segmented control, each with the layer name and dates on two lines: "Carte actuelle" over "Aujourd'hui", "Photos aériennes" over "1950–1965", "Carte d'état-major" over "1820–1866" ("Today's map", "Today"; "Aerial photographs"; "État-major map"). The selected one has `--color-accent` background and `--color-on-accent` text.

### Measurement opt-out switch

On the "About" page only: a switch (`role="switch"`, `aria-checked`) with its label on the left, 44 px tall, track in `--color-text-muted` when off and `--color-accent` when on, thumb in `--color-surface`. Its label states the current state in text ("Vos visites ne sont pas comptées sur ce navigateur." / "Your visits are not counted on this browser.").

### Buttons and links

- Primary: `--color-accent` background, `--color-on-accent` text, `--radius-md`, Public Sans 600.
- Secondary: `--color-surface` background, `--color-text` text, 1 px `--color-border` border. The "Back to the map" link of the place page takes this style, in `sm`, with the `arrow-left` icon.
- Links: `--color-accent`, underlined, `text-underline-offset: 0.2em`.

## Map

- Base map: `gris` style of Plan IGN (ADR-0025), with paint overrides: water `#D6DEE3`, parks `#E3E6D3`, buildings `#E8E2D4`, labels `#5A6070`. These are the only color values outside the token list, declared in `src/map/map.ts` and listed here.
- District markers: circle with the count, `--color-surface` fill, `--color-text` count, 2 px `--color-text` stroke. Size grows with the count.
- Place markers: shape and color of the kind, white 1.5 px stroke, 18 px, 22 px when selected.
- Reader's position: `--color-focus` dot with a pale halo of the accuracy radius.
- Popups: place card on `--color-surface`, `--radius-lg`, soft shadow.
- Expand button of the home page map (ADR-0076): under the zoom buttons, in their style, 44 × 44 px, `maximize` icon, "Agrandir la carte" / "Expand the map" for screen readers and as a tooltip; `minimize` icon, "Réduire la carte" / "Reduce the map" when expanded. The "Around me" button then floats at the bottom of the map, centered, above the attribution, and hides while the panel is open.
- Zoom buttons (MapLibre navigation control): 44 × 44 px, with the focus outline of the site instead of MapLibre's glow.
- Historical layers: displayed at full opacity, attribution in the language of the page.
- Gesture message of the place page map (ADR-0056): MapLibre's overlay on `--color-scrim`, the message in a card on `--color-surface`, `--color-text`, Public Sans 600 `base`, `--radius-md`.

## Iconography

Lucide icons, copied into `src/icons/`: `landmark`, `message-square-quote`, `signpost`, `locate`, `locate-fixed`, `navigation-2`, `search`, `x`, `chevron-up`, `chevron-down`, `external-link`, `sparkles`, `flag` (report an error), `wifi-off`, `info`, `languages`, `layers`, `maximize`, `minimize`, `arrow-left`, `refresh-cw`. Default size 20 px, stroke 2, `currentColor`.

## Focus

`outline: 3px solid var(--color-focus)`, `outline-offset: 2px`, on every focusable element, `:focus-visible` only. Never removed.

## Motion

| Token | Value | Usage |
|---|---|---|
| `--duration-fast` | 120 ms | Hovers, state changes |
| `--duration-base` | 220 ms | Bottom sheet, popups |
| `--ease-out` | `cubic-bezier(0.2, 0.8, 0.2, 1)` | Appearances |

With `prefers-reduced-motion: reduce`: no map fly animations (jumps instead), bottom sheet without transition, arrow rotation without transition.

## Favicon and PWA icons

A capital "L" in Fraunces 700, `--color-accent` on `--color-bg`, with a small red-wax dot. `favicon.svg` is the source. The other files are generated from it: `favicon.ico` (16 and 32 px), `apple-touch-icon.png` (180 px, full square, without rounded corners or transparency, as iOS applies its own mask) and the PWA icons. The maskable icon keeps the letter inside the safe zone.

## Share image

`public/og-image.png`, 1200 × 630 px, used by the Open Graph tags of every page (`technical-specifications.md`, "SEO"): "Lieu-dit" in Fraunces 700 with the red-wax dot of the favicon, the French line "Les histoires cachées des lieux de Paris" in Fraunces 500 and the English line in Public Sans `--color-text-muted`, on `--color-bg`, with a rule of `--color-accent` on the left edge.
