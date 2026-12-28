---
type: regex
target: { source: file, path: docs/event-model/permits.md }
flags: im
---

^### [^\n]+ \[planned\]\n(?:(?!### )[^\n]*\n)*?- command [^\n]*\n(?: +- [^\n]*\n)*? +- event (?:~ )?[^\n{]*\b(?:given back|gave back|returned|handed (?:back|in)|surrendered|given up|cancelled|ended)\b
