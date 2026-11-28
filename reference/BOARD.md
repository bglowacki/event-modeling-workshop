# The board

The single canvas artifact that holds an event model. Its **pointer** records the board kind, the canonical artifact URL and any superseded boards with the reason; the skill that owns the board says where the pointer lives.

## Kind

Chosen once, when the board is created:

- **Whiteboard** when Artifact lists that type (Claude apps; the user can also edit it directly). Create it from the type and follow the instructions it returns.
- **HTML board** otherwise: read [`HTML-BOARD.md`](HTML-BOARD.md) before creating or editing one.

## Conventions

- Time runs left to right, one column per moment.
- Rows top to bottom: UI and automations, commands and views, events, in a swimlane per system or context; external systems get their own lanes.
- Colors: event orange, command blue, view green, UI white, automation grey with ⚙, open question red/pink, assumption grey dashed (`ASSUMED (S<n>): …`).
- Names: events in the past tense, commands in the imperative, views as nouns, all matching the glossary.
- Slices are numbered frames (S01…) with their GWT specs beside them.

## Hygiene

- Read the board before every edit, then add to it incrementally; redraw only when the user asks.
- One batch of edits per agreed step or run.
- If the board is publicly shared and read-only for you, say so, start a new working board seeded from it, and update the pointer with the new canonical link and the superseded one.
- Open questions and assumptions stay visible until resolved; then record the decision and remove the marker.
