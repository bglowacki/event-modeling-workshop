# The project board

One canvas artifact per project holds the whole event model: every domain, every workshop session, every extraction. Each domain lives in its own **region** on it. Everything either skill draws goes onto this board.

**The board shows the model, in the model's own language.** The model is the source of truth and the code is one implementation of it; they link by **name**: the code uses the names on the board. So every card and note reads as plain domain language, and carries no file paths, line numbers, symbol references or codes and numbers made up by the skills.

## Finding it

Before creating anything, find the project board, in this order:

1. **Pointer:** `board.md` in the system's repository (`docs/event-model/board.md`) or in the claude.ai Project's docs. It records:
   - the board kind, the canonical artifact URL, and any superseded boards with the reason;
   - one entry per region: the domain, its confirmed extraction scope, and each extraction stage's state (*extracted* or *reviewed*, with dates).
2. **Search:** have Artifact list artifacts matching `Event model` and the project or system name. One clear match: use it and write the pointer. Several, or an unclear one: show them to the user and ask which one is the project board.
3. **Create:** only when the first two find nothing. Title it `Event model: <project>`, choose its kind (below), draw the legend under the title, and write the pointer.

Boards made for a single domain earlier (for example `Event model: Source Control (as-is)`) are candidates to merge: offer to move their content into that domain's region and record them as superseded.

## Kind

Chosen once, when the board is created:

- **Whiteboard** when Artifact lists that type; the user can also edit it directly. Create it from the type and follow the instructions it returns.
- **HTML board** otherwise: read [`HTML-BOARD.md`](HTML-BOARD.md) before creating or editing one.

## Regions

- A region is a labelled frame for one domain. Its label is the domain's name and nothing else, written the way people say it: **Source Control**, **Widget Publishing**.
- One region per domain: the workshop and `event-model-from-code` both work in the same one.
- Work happens inside one region. Links to other domains are drawn at the region's edge, as external lanes or translations pointing to the other region.
- Add a new region beside the existing ones, and list it in the pointer.

### Layout

Every region has the same layout, top to bottom:

1. **Status strip**: one box per extraction stage in stage order (`events` … `gwt`), each showing *not started*, *extracted* or *reviewed*, followed by the counts of open problems, open questions and assumptions in the region.
2. **Timeline**: time left to right, one column per moment; lanes top to bottom: screens and automations, then commands and views, then events, then one lane per external system. Slice frames and their GWT specs sit on the timeline.
3. **Findings frame**: only the notes about no single element (see "Anchoring").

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
| Slice | frame named after what it does (**Enable repository**) | `container` titled with that name | dashed outline, title |

**The extras** (the workshop's and extraction's own marks):

| Mark | On the board | Whiteboard element | HTML board |
|---|---|---|---|
| Problem | pink note: `! <Severity>: <one sentence>`, for example `! Broken: archiving a repository doesn't withdraw its widgets` | `shape`, `kind: "rounded"`, `color: "#F783AC"`, `size: "small"`, `textAlign: "left"` | fill `#F783AC`, small text |
| Open question | yellow note: `? <the question>`, for example `? Is a suspended installation a withdrawal?` | `shape`, `kind: "rounded"`, `color: "#FFE066"`, `size: "small"`, `textAlign: "left"` | fill `#FFE066`, small text |
| Assumption | grey note: `Assumed: …` | `shape`, `kind: "rounded"`, `color: "#DEE2E6"`, `size: "small"` | fill `#DEE2E6`, small text |
| Placeholder: something missing | dashed card `???` with what should be there, in the lane and column it belongs to | `shape`, `kind: "rounded"`, `hollow: true`, `stroke: "ink"`, text starting with `??? ` | no fill, dashed black outline |
| Drift tag | small lavender pill on the card's corner: `both`, `spec-only`, `code-only` or `pending: <change>` | `shape`, `kind: "pill"`, `color: "#D0BFFF"`, `size: "small"` | fill `#D0BFFF`, small text |
| GWT spec | white card, left-aligned text, beside its slice | `shape`, `kind: "rect"`, `color: "white"`, `textAlign: "left"` | fill `#FFFFFF`, thin grey outline |
| Status strip box | small box per stage, text = stage and state | `shape`, `kind: "rect"`, `hollow: true`, `stroke: "ink"`, `size: "small"` | no fill, thin outline, small text |

No other colors appear on the board. Use a mark for what its row says and nothing else: a problem is never a question, and an event is never pink.

## Anchoring

Every problem, open question and assumption is about something, and sits on it:

- **About an element:** place the note beside that card, draw an arrow from the note to the card, and put the note, the card and the arrow in one group, so they move together. On a Whiteboard, give them a shared new id in `groups`, keeping any groups the card already has; on an HTML board, give the note the card's id as its anchor.
- **About something missing:** draw a placeholder card where the missing element belongs, and anchor the note to the placeholder.
- **About no single element** (the domain as a whole, a concept named differently everywhere): put the note in the region's Findings frame.

A note is recognized by what it's anchored to and what it says: a later session or rerun finds it there and updates it in place.

## Legend

The board carries one **legend**, directly under its title: one sample of every mark in both tables, drawn exactly as in the table, each with its name beside it, in table order. Create it with the board. When a board has no legend, or one that disagrees with these tables, add or correct it in the same batch as your other edits.

This notation is the key the user asked for, so it takes precedence over a board type's own default limits on colors or marks. A region drawn in other colors gets one offer to recolor it to this notation; recolor only once the user agrees.

## Conventions

- **Drift tags** (from `event-model-from-code`) sit on a card's corner as the notation shows.
- Names: events in the past tense, commands in the imperative, views as nouns, all matching the glossary.

## Hygiene

- Read the board before every edit, then add to it incrementally; redraw only when the user asks.
- One batch of edits per agreed step or run, inside one region, ending with the status strip updated.
- If the board is publicly shared and read-only for you, say so, start a new working board seeded from it, and update the pointer with the new canonical link and the superseded one.
- A resolved problem, question or assumption: record the decision, then remove its note (and any placeholder it alone needed).
