---
status: accepted
date: 2026-12-21
---

# Run the touch scenarios on an emulated phone

## Context and Problem Statement

Most readers hold a phone (ADR-0056), but the end-to-end scenarios run in desktop Chromium. The scenarios "on a phone" only shrink the screen: the browser has no touch screen, and the gestures that differ on a phone are never played. The map of a place page lets one finger scroll the page and takes two fingers (ADR-0056): only the scroll wheel half of it is tested (AC-SITE-32).

## Considered Options

* A Playwright project that emulates a phone and runs the scenarios tagged `@mobile` only
* Every scenario on both the desktop and the emulated phone
* Screen sizes only, touch gestures checked by hand

## Decision Outcome

Chosen option: "A project for the scenarios tagged `@mobile`", because it plays the gestures of a phone where they differ from a desktop, and adds a few seconds to the suite.

The project emulates a Pixel 7 in Chromium, which the suite already installs: touch screen, phone screen, mobile viewport. The scenarios tagged `@mobile` run only there: the scenarios "on a phone" and the touch scenarios (AC-SITE-40). The desktop project runs the others.

The other options were rejected for these reasons:

* Running every scenario twice doubles the length of the suite, and the scenarios of the desktop (scroll wheel, hover, keyboard) would each need an exclusion.
* A gesture checked by hand is checked once, not at each change.

### Consequences

* Good, because the cooperative gestures and the taps on the map are tested as a phone plays them.
* Neutral, because the emulation is Chromium's: Safari on iOS, which many readers use, is still checked by hand (AC-SITE-19, AC-SITE-20).
