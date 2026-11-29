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

## Notation

The colors are Event Modeling's own, and only the method's building blocks carry one. Use these exact values on both board kinds:

| Element | On the board | Whiteboard element | HTML board |
|---|---|---|---|
| Event | orange note | `shape`, `kind: "rounded"`, `color: "#FFA94D"` | fill `#FFA94D` |
| Command | blue note | `shape`, `kind: "rounded"`, `color: "#74C0FC"` | fill `#74C0FC` |
| View (read model) | green note | `shape`, `kind: "rounded"`, `color: "#8CE99A"` | fill `#8CE99A` |
| Screen | black-and-white wireframe | `shape`, `kind: "rect"`, `hollow: true`, `stroke: "ink"` | no fill, black outline |
| Automation, translation | `⚙` and its name | `shape`, `kind: "rect"`, `hollow: true`, `stroke: "ink"`, text starting with `⚙` | no fill, black outline, `⚙` |
| External system | its own swimlane | `container` titled with the system's name | labelled lane band |

Everything else on the board is plain text, with no fill and no color of its own: open questions, assumptions (`ASSUMED (session <n>): …`), drift tags, findings and legends. Color means "this is an element of the model", nothing more.

Put a one-line legend at the top of each region: orange event · blue command · green view · wireframe screen · ⚙ automation.

This notation is the key the user asked for, so it takes precedence over a board type's own default limits on colors or marks. A region drawn in other colors gets one offer to recolor it to this notation; recolor only once the user agrees.

## Conventions

- Time runs left to right, one column per moment.
- Rows top to bottom: UI and automations, commands and views, events, in a swimlane per system or context; external systems get their own lanes.
- **Drift tags** (from `event-model-from-code`): a plain-text corner tag on a card with its status, `both`, `spec-only`, `code-only` or `pending: <change>`, and its evidence in the card's text or note.
- **Findings frame**: one frame per region, one plain-text item per finding with its type, evidence and question.
- Names: events in the past tense, commands in the imperative, views as nouns, all matching the glossary.
- Slices are numbered frames with their GWT specs beside them.

## Hygiene

- Read the board before every edit, then add to it incrementally; redraw only when the user asks.
- One batch of edits per agreed step or run, inside one region.
- If the board is publicly shared and read-only for you, say so, start a new working board seeded from it, and update the pointer with the new canonical link and the superseded one.
- Open questions and assumptions stay visible until resolved; then record the decision and remove the marker.
