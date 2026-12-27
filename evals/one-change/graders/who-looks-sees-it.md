---
type: regex
target: { source: file, path: docs/event-model/permits.md }
flags: i
---

- from [^\n]*\b(?:given back|gave back|returned|handed (?:back|in)|surrendered|given up|cancelled|ended)\b
