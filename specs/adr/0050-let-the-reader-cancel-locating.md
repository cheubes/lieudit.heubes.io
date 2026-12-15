---
status: accepted
date: 2026-12-15
---

# Let the reader cancel locating, and give up after 15 seconds

## Context and Problem Statement

While "Around me" waits for the position, the button was disabled, and `watchPosition` had no timeout. A disabled button loses the focus: keyboard and screen reader users were sent back to the top of the page, against FS-SITE-8. And the wait could last forever: indoors, the device may never get a position, and a permission prompt closed without an answer, as Firefox allows, leaves the request pending. The button then stayed disabled until the page was reloaded.

## Considered Options

* The button stays active and cancels while locating, and `watchPosition` gives up after 15 s
* `aria-disabled` instead of `disabled`, with the same timeout
* A timer of our own, started by the tap

## Decision Outcome

Chosen option: "The button stays active and cancels while locating, and `watchPosition` gives up after 15 s", because it keeps the focus where the reader acted, and leaves a way out in every case: the timeout when the device finds no position, the button when the browser never asks or never gets an answer.

The other options were rejected for these reasons:

* `aria-disabled` keeps the focus, but a prompt closed without an answer still blocks the button until a reload, since the timeout of the Geolocation API only starts once the permission is granted.
* A timer started by the tap would also count the time the reader spends reading the permission prompt, and could give up while they answer it.

### Consequences

* Good, because a position that does not come leads, after 15 s, to the message and the address search of a refused position.
* Good, because the reader can stop the wait at any time, with the same button.
* Bad, because the button has a third look, with the `x` icon, and a hidden "Annuler" / "Cancel" in its accessible name.
* Bad, because 15 s is a guess: a device that needs longer for its first position indoors is sent to the address search. The reader can start again.
