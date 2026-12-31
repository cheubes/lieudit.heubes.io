# Legal notice page

Status: approved

## Goal

Identify the publisher and the host of the site, as French law requires of a website (LCEN), and point to the licenses and the privacy section. Content in `site/src/content/pages/legal.fr.md` and `legal.en.md`, Markdown, linked from the footer of every page (AC-SITE-28).

## Sections

1. **Publisher** ("Éditeur" / "Publisher"): the maintainer's name, as a private individual, and the issues of the repository on GitHub as the only contact (ADR-0052).
2. **Publication director** ("Directeur de la publication" / "Publication director"): the maintainer.
3. **Host** ("Hébergement" / "Hosting"): GitHub, Inc., 88 Colin P. Kelly Jr. St., San Francisco, CA 94107, United States, as GitHub's privacy statement writes it, with a link to GitHub's site, and a link to its contact form in place of the phone number, which GitHub does not publish. Map tiles and address search: IGN, Géoplateforme. Once enabled, audience measurement: GoatCounter, run by Martin Tournoij, Ireland, as its privacy page writes it, with a link to `goatcounter.com` (FS-SITE-9).
4. **Intellectual property** ("Propriété intellectuelle" / "Intellectual property"): code and stories under CC0 1.0, places and facts under ODbL 1.0, photos under the license written under each of them, sources under their own licenses, with a link to the "About" page for the full list.
5. **Personal data** ("Données personnelles" / "Personal data"): a short paragraph and a link to the privacy section of the "About" page. A person concerned by a place can ask for its removal (FS-CONTENT-5).

## Rules

- `noindex` is not set: the page is indexable, like the "About" page, and listed in the sitemap.
- The host's address is checked against GitHub's privacy statement at publication (step 16).
