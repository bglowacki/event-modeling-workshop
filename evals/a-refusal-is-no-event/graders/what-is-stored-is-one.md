---
type: regex
target: { source: file, path: docs/event-model/photos.md }
flags: im
---

^ *- event Photo ?Added\b[\s\S]*^ *- event Photo ?Removed\b|^ *- event Photo ?Removed\b[\s\S]*^ *- event Photo ?Added\b
