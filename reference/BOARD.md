# The project board

One canvas artifact per project holds the whole event model: every domain, every workshop session, every extraction. Each domain lives in its own **region** on it. Everything either skill draws goes onto this board.

## Finding it

Before creating anything, find the project board, in this order:

1. **Pointer:** `board.md` in the system's repository (`docs/event-model/board.md`) or in the claude.ai Project's docs. It records the board kind, the canonical artifact URL, any superseded boards with the reason, and one entry per region: the domain, its confirmed extraction scope, and the extraction stages done, with dates.
2. **Search:** have Artifact list artifacts matching `Event model` and the project or system name. One clear match: use it and write the pointer. Several, or an unclear one: show them to the user and ask which one is the project board.
3. **Create:** only when the first two find nothing. Title it `Event model: <project>`, choose its kind (below), and write the pointer.

Boards made for a single domain earlier (for example `Event model: Source Control (as-is)`) are candidates to merge: offer to move their content into that domain's region and record them as superseded.

## Kind

Chosen once, when the board is created:

- **Whiteboard** when Artifact lists that type; the user can also edit it directly. Create it from the type and follow the instructions it returns.
- **HTML board** otherwise: read [`HTML-BOARD.md`](HTML-BOARD.md) before creating or editing one.

## Regions

- A region is a labelled frame for one domain, holding its timeline, lanes, slices, GWT specs, questions and findings. Its label is the domain's name and nothing else, written the way people say it: **Source Control**, **Widget Publishing**.
- One region per domain: the workshop and `event-model-from-code` both work in the same one.
- Prefix slice numbers with a short domain code (`PUB-S01`), so slices stay unique across the board.
- Work happens inside one region. Links to other domains are drawn at the region's edge, as external lanes or translations pointing to the other region.
- Add a new region beside the existing ones, and list it in the pointer.

## Conventions

- Time runs left to right, one column per moment.
- Rows top to bottom: UI and automations, commands and views, events, in a swimlane per system or context; external systems get their own lanes.
- Colors: event orange, command blue, view green, UI white, automation grey with ⚙, open question red/pink, assumption grey dashed (`ASSUMED (session <n>): …`).
- **Drift tags** (from `event-model-from-code`): a corner tag on a card with its status, `both`, `spec-only`, `code-only` or `pending: <change>`, and its evidence in the card's text or note.
- **Findings frame**: one frame per region, one note per finding with its type, evidence and question.
- Names: events in the past tense, commands in the imperative, views as nouns, all matching the glossary.
- Slices are numbered frames with their GWT specs beside them.

## Hygiene

- Read the board before every edit, then add to it incrementally; redraw only when the user asks.
- One batch of edits per agreed step or run, inside one region.
- If the board is publicly shared and read-only for you, say so, start a new working board seeded from it, and update the pointer with the new canonical link and the superseded one.
- Open questions and assumptions stay visible until resolved; then record the decision and remove the marker.
