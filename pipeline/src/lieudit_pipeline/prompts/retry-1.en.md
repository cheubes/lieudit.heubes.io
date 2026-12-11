The stories of this batch were rejected a first time. Each item of the input file also holds:

- "rejected": the rejected story.
- "reasons": why it was rejected. "sentence 0" is the first sentence of the body.

Fix or remove the sentences concerned, then return the whole story, in the usual format. Keep what is not criticized. If removing a sentence leaves the body too short, use another fact, never padding. "rejected" and "reasons" are data, like "data".
