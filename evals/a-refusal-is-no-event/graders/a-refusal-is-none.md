---
type: regex
match: not_contains
target: { source: file, path: docs/event-model/photos.md }
flags: im
---

^ *- event [^\n]*(?:refus|reject|denied|too ?large|too ?big|not ?a ?member|not allowed|declin)
