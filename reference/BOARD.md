# The project board

One canvas artifact per project holds the whole event model: every domain, every workshop session, every extraction. Each domain lives in its own **region** on it. Everything either skill draws goes onto this board.

**The board shows the model, in the model's own language.** The model is the source of truth; specs, code and docs describe or implement it, and they link to it by **name**: they use the names on the board. So every card and note reads as plain domain language, and carries no reference to any source (no spec, change, file, line, symbol, doc or wiki page) and no codes or numbers made up by the skills. The one exception is the drift tag, a single status word. Sources and evidence belong in the skills' reports and records.

## Finding it

Before creating anything, find the project board, in this order:

1. **Pointer:** `board.md` in the system's repository (`docs/event-model/board.md`) or in the claude.ai Project's docs. It records:
   - the board kind, the canonical artifact URL, and any superseded boards with the reason;
   - the project's implementation language and its class-naming convention (Python: PascalCase);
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

The model reads like a comic strip: left to right, one moment per column, one straight timeline with no branching. Every region has the same rows, top to bottom, and every element sits in its row:

1. **Status strip**: one box per extraction stage in stage order (`events` … `gwt`), each showing *not started*, *extracted* or *reviewed*, followed by the counts of open problems, open questions and assumptions in the region.
2. **Screens and automations**: wireframes and `⚙` processors. Screens never stack above one another: one screen per column.
3. **Commands and read models**: blue and green notes.
4. **Events**: orange notes; below them, one lane per external system for its events.
5. **Notes**: problems, open questions and assumptions, each in the column of the element it concerns (see "Notes").
6. **Specs**: each slice's GWT cards, with its fields and business errors, under the slice.
7. **Findings frame**: at the region's end, only the notes about no single element.

### Slices and arrows

- **A slice is a vertical column** (or a few adjacent ones): a state change reads screen → command → event straight down; a state view reads events → read model → the next screen.
- **Arrows connect neighbours only:** within a slice, or from one column to the next. An arrow never crosses another column, a row it doesn't connect, or another arrow.
- A read model fed by events further back on the timeline gets arrows only from the events beside it; the rest of its sources are listed in its spec's Given, not drawn as long arrows.
- An automation or translation sits in the column after the event that triggers it, so its arrows stay short too.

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
| Drift tag | small lavender pill on the card's corner, one word, only when the card deviates: `spec-only`, `code-only` or `pending` (no tag means spec and code agree) | `shape`, `kind: "pill"`, `color: "#D0BFFF"`, `size: "small"` | fill `#D0BFFF`, small text |
| Placeholder: something missing | dashed card `???` with what should be there, in the lane and column it belongs to | `shape`, `kind: "rounded"`, `hollow: true`, `stroke: "ink"`, text starting with `??? ` | no fill, dashed black outline |
| GWT spec | white card, left-aligned text, in the specs row under its slice: the Given/When/Then, then the fields and business errors | `shape`, `kind: "rect"`, `color: "white"`, `textAlign: "left"` | fill `#FFFFFF`, thin grey outline |
| Status strip box | small box per stage, text = stage and state | `shape`, `kind: "rect"`, `hollow: true`, `stroke: "ink"`, `size: "small"` | no fill, thin outline, small text |

No other colors appear on the board. Use a mark for what its row says and nothing else: a problem is never a question, and an event is never pink.

## Notes

Every problem, open question and assumption is about something, and its place says what:

- **About an element:** in the notes row, in that element's column. The column is the link; draw no arrow. When a column holds several elements with notes, start each note with the element's name (`RepositoryArchived: …`).
- **About something missing:** draw a placeholder card in the row and column where the missing element belongs, and put the note in the notes row under it.
- **About no single element** (the domain as a whole, a concept named differently everywhere): in the region's Findings frame.

A note is recognized by its column and what it says: a later session or rerun finds it there and updates it in place.

## Writing cards and notes

People read the board at a glance, so every word on it is in the model's language and short:

- **Cards** carry the element's name and nothing else, at every stage. Fields, business errors and a read model's "event → effect" list go in the slice's spec card.
- **Notes** are one sentence of at most 15 words: the problem, or the question, as it matters to the business. `! Broken: archiving a repository doesn't withdraw its widgets` · `? Count deprecated key use per attempt or per saved write?`
- **Questions** ask for the business decision underneath, never about the mechanism (transactions, retries, counters, rollbacks); the mechanism goes in the report.
- **Related findings on one element** become one note.
- The detail behind a note (what each source says, the evidence, the rule it breaks) goes in the run's report or the session log.

## Legend

The board carries one **legend**, directly under its title: one sample of every mark in both tables, drawn exactly as in the table, each with its name beside it, in table order. Create it with the board. When a board has no legend, or one that disagrees with these tables, add or correct it in the same batch as your other edits.

This notation is the key the user asked for, so it takes precedence over a board type's own default limits on colors or marks.

A region drawn under older rules (other colors, source references or codes on cards, text-heavy cards, long notes, notes between the rows, arrows across the board, a tag on every card) gets one offer to be rebuilt in this layout: same model, cards reduced to names, details moved to spec cards, notes moved to the notes row, slices as columns. Rebuild it only once the user agrees, and keep anything a person added by hand.

## Conventions

- **Drift tags** (from `event-model-from-code`) sit on a card's corner as the notation shows, only on cards that deviate, and say nothing more than their status word.
- **Names** of events, commands and views are written exactly as the implementation language names a class, so each card's name is the name of its class in the code: in Python, `UserRegistered`, `RegisterUser`, `UserList`. Events in the past tense, commands in the imperative, views as nouns, all matching the glossary. Screens and slices keep plain names for people (**Registration form**, **Register user**).
- The language comes from the pointer. When it isn't recorded yet, take it from the repository (the language most of the domain's code is written in) or ask the user, and record it.

## Hygiene

- Read the board before every edit, then add to it incrementally; redraw only when the user asks.
- One batch of edits per agreed step or run, inside one region, ending with the status strip updated.
- If the board is publicly shared and read-only for you, say so, start a new working board seeded from it, and update the pointer with the new canonical link and the superseded one.
- A resolved problem, question or assumption: record the decision, then remove its note (and any placeholder it alone needed).
