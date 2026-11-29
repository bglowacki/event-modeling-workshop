# The project board

One canvas artifact per project holds the whole event model: every domain, every workshop session, every extraction. Each domain lives in its own **region** on it. Everything either skill draws goes onto this board.

## Finding it

Before creating anything, find the project board, in this order:

1. **Pointer:** `board.md` in the system's repository (`docs/event-model/board.md`) or in the claude.ai Project's docs. It records the board kind, the canonical artifact URL, any superseded boards with the reason, and one entry per region: the domain, its confirmed extraction scope, and the extraction stages done, with dates.
2. **Search:** have Artifact list artifacts matching `Event model` and the project or system name. One clear match: use it and write the pointer. Several, or an unclear one: show them to the user and ask which one is the project board.
3. **Create:** only when the first two find nothing. Title it `Event model: <project>`, choose its kind (below), draw the legend under the title, and write the pointer.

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

Every mark on the board has exactly one look, the same on every board, region and run. Use these exact values on both board kinds.

**The method's building blocks** (Event Modeling's own colors):

| Element | On the board | Whiteboard element | HTML board |
|---|---|---|---|
| Event | orange note | `shape`, `kind: "rounded"`, `color: "#FFA94D"` | fill `#FFA94D` |
| Command | blue note | `shape`, `kind: "rounded"`, `color: "#74C0FC"` | fill `#74C0FC` |
| View (read model) | green note | `shape`, `kind: "rounded"`, `color: "#8CE99A"` | fill `#8CE99A` |
| Screen | black-and-white wireframe | `shape`, `kind: "rect"`, `hollow: true`, `stroke: "ink"` | no fill, black outline |
| Automation, translation | `⚙` and its name | `shape`, `kind: "rect"`, `hollow: true`, `stroke: "ink"`, text starting with `⚙` | no fill, black outline, `⚙` |
| External system | its own swimlane | `container` titled with the system's name | labelled lane band |
| Slice | numbered frame | `container` titled `PUB-S01 …` | dashed outline, title |

**The extras** (the workshop's and extraction's own marks):

| Mark | On the board | Whiteboard element | HTML board |
|---|---|---|---|
| Hotspot: a problem that needs attention | pink note with `!`, beside the card it concerns, with an arrow to it | `shape`, `kind: "rounded"`, `color: "#F783AC"`, text starting with `! ` | fill `#F783AC`, `!` |
| Open question | yellow note with `?` | `shape`, `kind: "rounded"`, `color: "#FFE066"`, text starting with `? ` | fill `#FFE066`, `?` |
| Assumption | grey note, `ASSUMED (session <n>): …` | `shape`, `kind: "rounded"`, `color: "#DEE2E6"` | fill `#DEE2E6` |
| Drift tag | small lavender pill on the card's corner, text `both`, `spec-only`, `code-only` or `pending: <change>` | `shape`, `kind: "pill"`, `color: "#D0BFFF"`, `size: "small"` | fill `#D0BFFF`, small text |
| GWT spec | white card, left-aligned text, beside its slice | `shape`, `kind: "rect"`, `color: "white"`, `textAlign: "left"` | fill `#FFFFFF`, thin grey outline |
| Finding (in the Findings frame) | plain text, starting with its type: `drift:`, `gap:`, `smell:`, `question:`, `term:` | `text`, `size: "small"` | plain text |

No other colors appear on the board. Use a mark for what its row says and nothing else: a hotspot is never a question, and an event is never pink.

## Legend

The board carries one **legend**, directly under its title: one sample of every mark in both tables, drawn exactly as in the table, each with its name beside it, in table order. Create it with the board. When a board has no legend, or one that disagrees with these tables, add or correct it in the same batch as your other edits.

This notation is the key the user asked for, so it takes precedence over a board type's own default limits on colors or marks. A region drawn in other colors gets one offer to recolor it to this notation; recolor only once the user agrees.

## Conventions

- Time runs left to right, one column per moment.
- Rows top to bottom: UI and automations, commands and views, events, in a swimlane per system or context; external systems get their own lanes.
- **Drift tags** (from `event-model-from-code`) sit on a card's corner as the notation shows; the card's evidence goes in its text.
- **Findings frame**: one frame per region, holding its findings in the notation's finding style, each with its evidence and question.
- Names: events in the past tense, commands in the imperative, views as nouns, all matching the glossary.

## Hygiene

- Read the board before every edit, then add to it incrementally; redraw only when the user asks.
- One batch of edits per agreed step or run, inside one region.
- If the board is publicly shared and read-only for you, say so, start a new working board seeded from it, and update the pointer with the new canonical link and the superseded one.
- Open questions and assumptions stay visible until resolved; then record the decision and remove the marker.
