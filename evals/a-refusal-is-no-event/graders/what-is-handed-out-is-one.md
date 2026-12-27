---
type: regex
target: { source: file, path: docs/event-model/photos.md }
flags: im
---

^ *- event (?:~ |\"~ )[^\n]*(?:link|shared)
