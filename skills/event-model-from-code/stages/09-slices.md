# Stage 9: slices

The region cut into slices (`PATTERNS.md`), numbered with the domain prefix (`BOARD.md`).

**Do**
- One slice per pattern instance. Use the code's own seams as a guide: a handler, a projection, a subscriber is usually one slice.
- Note dependencies between slices (which events a slice needs from another).
- A code unit that spans several slices is a *smell* (a god slice); an element no slice can hold is a *gap*.

**Done when:** every element in the region belongs to exactly one slice, and slice dependencies are noted.
