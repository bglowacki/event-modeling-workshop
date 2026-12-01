# The project board

One canvas artifact per project holds the whole event model: every domain, every workshop session, every extraction. Each domain lives in its own **region** on it. Everything either skill draws goes onto this board.

**The board shows the model, in the model's own language.** The model is the source of truth; specs, code and docs describe or implement it, and they link to it by **name**: they use the names on the board. So every card and note reads as plain domain language, and carries no reference to any source (no spec, change, file, line, symbol, doc or wiki page) and no codes or numbers made up by the skills. The one exception is the drift tag, a single status word. Sources and evidence belong in the skills' reports and records.

## Finding it

Before creating anything, find the project board, in this order:

1. **A link** the user gives.
2. **Search:** have Artifact list artifacts matching `Event model` and the project or system name. One clear match: use it. Several, or an unclear one: show them to the user and ask which one is the project board.
3. **Create:** only when the first two find nothing. Title it `Event model: <project>` (the project's name, never a domain's, even on the first run for one domain), choose its kind (below), and draw the header line and the legend under the title.

The board carries its own state, so nothing about it is stored anywhere else:

- **Header line**, directly under the title: the implementation language (`Implementation language: Python`), and, when the board replaces an earlier one, that board's title.
- **Status strips**: each region's extracted steps and their states.

Boards made for a single domain earlier (for example `Event model: Source Control (as-is)`) are candidates to merge: offer to move their content into that domain's region and record them as superseded. When such a board is the one being reused as the project board, rename it to `Event model: <project>`; domain names appear only on regions.

## Kind

Chosen once, when the board is created:

- **Whiteboard** when Artifact lists that type; the user can also edit it directly. Create it from the type and follow the instructions it returns.
- **HTML board** otherwise: read [`HTML-BOARD.md`](HTML-BOARD.md) before creating or editing one.

## Regions

- A region is a labelled frame for one domain. Its label is the domain's name and nothing else, written the way people say it: **Source Control**, **Widget Publishing**.
- One region per domain: the workshop and `event-model-from-code` both work in the same one.
- Work happens inside one region. Domains meet only through events: another domain's events reach this region in a lane named after the domain that owns them (see "Other domains").
- **Regions are stacked vertically,** aligned left, in the order they were added, with a gap of 400 between one region's frame and the next. Never side by side: one region alone can run to tens of thousands of units wide.
- A region's frame is the unit that moves. Adding a region places it below the last one and shifts nothing else. When a re-fit changes a region's height, every region below it shifts down (or up) by exactly that change, so the gaps stay as they were.

### Layout

The model reads like a comic strip: left to right, one moment per column. A region holds one or more **flows** (see "Flows"); each flow is one straight timeline with no branching. Swimlanes are named after **who or what** they hold, never after a kind of card. Top to bottom:

1. **Status strip**: one box per modeling step that `event-model-from-code` extracts, in step order (Brainstorming … Elaborate Scenarios), each showing *not started*, *extracted* or *reviewed* with its date, followed by the counts of open problems, open questions and assumptions in the region.
2. **People at the top**: one swimlane per user role (**Customer**, **Admin**), named after a role the glossary or specs use, never an invented one, holding its wireframes; screens never stack above one another, so one screen per column. Processors (`⚙`) sit up here too, in a lane named after the system that runs them (**Widget Service**). Outside systems have no screens and no lane up here: their facts are events in their own lanes below.
   Internal tools follow one rule: one that changes state (a management command, a backfill, a sweep) is a trigger like any screen, drawn in the lane of the role the glossary or specs say runs it; when no source names that role, the lane is a placeholder `???` with the question "Who runs …?". A tool that only reads (an internal dashboard, a monitoring view, a debugging CLI) stays off the board and is listed in the report.
3. **Commands and read models**: between the top lanes and the events, in the column of their slice. This band has no lane name.
4. **Events at the bottom**: our own events in one swimlane named after the domain until the Apply Conway's Law step, then one swimlane per autonomous part a team can own (**Publishing**, **Source Control**). From the first step on, below our lanes, each other domain on the project board whose events we react to has a lane named after that domain (**Source Control**), and below those, each outside system whose events we receive (**GitHub**).

Below the timeline, outside the swimlanes, sit the skills' own additions; they are areas, not lanes, and carry no lane names:

5. **Notes**: problems, open questions and assumptions, each in the column of the element it concerns (see "Notes").
6. **Specs**: under each slice, its GWT scenarios (one per card) and a field card per command, event and read model.

### Flows

A domain often holds several stories that don't follow from each other (editing connectors, syncing from the registry, running connectors, checking risk). Each is a **flow**: its own straight timeline, framed and named after the story (**Sync connectors from registry**).

- Flows sit side by side along the region, in the order a newcomer would meet them, sharing the region's lanes. One frame per flow, above its columns.
- Each flow starts with its own trigger: a screen, or a ⚙ reading its to-do list. A flow that builds on an earlier flow's facts does so through a read model: the earlier events feed it, and a repeat of the read model sits beside the reader in this flow. Events are never copied into a flow as context.
- An event appears again only when the fact really happens again: under a repeat of the command that records it.
- Every slice lives in the flow where its element first appears; elsewhere it's a repeat.

### Ordering

These are the only placement rules. Reviews cite them by name and never add others.

- **Forward only:** every arrow points forward in time: left to right, or straight down within a column. No arrow points back.
- **Neighbours only:** an arrow joins elements in the same column or in neighbouring columns. It never crosses another column, a lane it doesn't connect, or another arrow. When a link would break this, draw a repeat beside the element that needs it.
- **Effect after cause:** an element sits in a column after (or below, in the same column) what causes it.
- **Slice at first use:** a command's slice sits at its first trigger in the flow; a read model's slice sits at its first reader, with arrows from the feeding events right before it.
- **Repeats for later links:** a later trigger of the same command gets a **repeat** of the command, with every event it can produce, under that trigger; a later reader of a read model gets a repeat of the read model beside it; an event recorded later that feeds an existing read model gets a repeat of the read model beside it, with the arrow. Repeats are identical to their slice and belong to it (`PATTERNS.md`).
- **To-do lists:** the events that add an item point into the to-do list. The events that take an item off are listed in its scenarios and field card, never drawn as arrows back.
- An automation reads: events → to-do list → ⚙ → one command → its events, straight down one column after the list. A translation: outside event → ⚙ → one command → its events. A ⚙ has exactly one outgoing arrow.

### Placement

Positions are computed, not judged, so every step and every agent lays the region out the same way:

1. **Columns:** number the region's columns from 0: flows in order, and within a flow, its slices and repeats in timeline order, one column per moment. A step that adds an element inserts its column and renumbers the columns to its right; nothing else moves.
2. **Lanes:** a fixed order (the Layout list above): status strip, role lanes, processor lanes, the commands-and-read-models band, our event lanes, other domains' lanes, outside systems' lanes, notes area, specs area.
3. **Coordinates:** x = region left + 20 + column × 240; each card 200 wide and 80 tall; each lane 120 tall per card stacked in one column, at least one. **One column, one moment:** a column holds at most one trigger (a screen or a ⚙) and one command, or one read model; only the events of that one command stack downwards in its column, in the order they happen. Several commands never share a column, and a slice frame always spans the full height of the timeline (its column through every lane), never a box around one card.
4. **Write it from the model:** before drawing, list the region's elements with flow, column and lane, then compute the coordinates from that list. Re-layout is the same computation over the whole region, never hand-placed moves.
5. **Frames are computed too,** from the same element list, right after the cards:
   - **Lane bands:** y and height from the fixed lane order and the cards stacked in each lane (120 per stacked card, at least one); x = region left + 10, width = the region's inner width, so every band spans the whole region whatever the column count.
   - **Slice frames:** x = column x − 10, width 220; top = top of the first lane in use, bottom = bottom of the last event lane. Always the full timeline height, never a box around one card.
   - **Flow frames:** from the first to the last column of the flow; every flow frame in the region has the same y and height, with the bottom at the end of the specs area, so each holds its lanes, notes and specs.
   - **Region frame:** holds every flow frame and the deepest notes and specs area. The status strip and the legend are placed relative to it.
6. **Frame check,** on the live board, listing every container, before a step is recorded and in every review:
   - every lane band has the same x and width, spans the region's inner width, overlaps no other band, and follows the fixed lane order;
   - every slice frame runs from the top lane to the last event lane, inside the region;
   - flow frames share y and height, and neither overlap nor leave gaps;
   - every card and note lies inside its region and its flow frame;
   - the region frame holds every flow frame and the deepest notes and specs area.
   A failure is fixed on the spot by a re-fit, never filed as a finding.

### Other domains

Each domain is modeled in its own region, and domains talk only through events:

- **A lane per other domain:** when this domain reacts to another domain's events, those events sit in a lane named after the domain that owns them (**Source Control**), never after a tool, provider or technology (**GitHub Provider**). Lanes for outside systems (real third parties) come below.
- **Same name in both regions:** the owning domain's region is the only place an event is modeled, specified and drift-tagged; another region shows it under exactly the same name and adds nothing to it: no drift tag, no field card, no scenario, no note. A drift tag or finding about it belongs on the card in the owning region.
- **Through a translation:** another domain's event reaches this domain only as event → ⚙ → our command, or event → todo list → ⚙ → our command when several such events lead to the same work. It is never wired straight into a command or a read model of ours.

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
| Swimlane | a band named after a user role, an outside system or an autonomous part (**Admin**, **GitHub**, **Publishing**) | `container` titled with that name | labelled lane band |
| Slice | frame named after what it does (**Enable repository**) | `container` titled with that name | dashed outline, title |

**The extras** (the workshop's and extraction's own marks):

| Mark | On the board | Whiteboard element | HTML board |
|---|---|---|---|
| Problem | pink note: `! <Severity>: <one sentence>`, for example `! Broken: archiving a repository doesn't withdraw its widgets` | `shape`, `kind: "rounded"`, `color: "#F783AC"`, `size: "small"`, `textAlign: "left"` | fill `#F783AC`, small text |
| Open question | yellow note: `? <the question>`, for example `? Is a suspended installation a withdrawal?` | `shape`, `kind: "rounded"`, `color: "#FFE066"`, `size: "small"`, `textAlign: "left"` | fill `#FFE066`, small text |
| Assumption | grey note: `Assumed: …` | `shape`, `kind: "rounded"`, `color: "#DEE2E6"`, `size: "small"` | fill `#DEE2E6`, small text |
| Drift tag | small lavender pill on the card's corner, one word, only when the card deviates: `spec-only`, `code-only` or `pending` (no tag means spec and code agree) | `shape`, `kind: "pill"`, `color: "#D0BFFF"`, `size: "small"` | fill `#D0BFFF`, small text |
| Placeholder: something missing | dashed card `???` with what should be there, in the lane and column it belongs to | `shape`, `kind: "rounded"`, `hollow: true`, `stroke: "ink"`, text starting with `??? ` | no fill, dashed black outline |
| GWT scenario | white card, left-aligned text, in the specs area under its slice: one scenario, as `Given …` / `When …` / `Then …` lines | `shape`, `kind: "rect"`, `color: "white"`, `textAlign: "left"` | fill `#FFFFFF`, thin grey outline |
| Field card | outlined card in the specs area, `Fields of <Name>:` then one field per line | `shape`, `kind: "rect"`, `hollow: true`, `stroke: "ink"`, `size: "small"`, `textAlign: "left"` | no fill, thin outline, small text |
| Status strip box | small box per step, text = step and state | `shape`, `kind: "rect"`, `hollow: true`, `stroke: "ink"`, `size: "small"` | no fill, thin outline, small text |

No other colors appear on the board. Use a mark for what its row says and nothing else: a problem is never a question, and an event is never pink.

## Notes

Every problem, open question and assumption is about something, and its place says what:

- **About an element:** in the notes area, in that element's column. The column is the link; draw no arrow. When a column holds several elements with notes, start each note with the element's name (`RepositoryArchived: …`).
- **About something missing:** draw a placeholder card in the lane and column where the missing element belongs, and put the note in the notes area under it.
- **About no single element** (the domain as a whole, a concept named differently everywhere): in the notes area, in the region's first column.

A note is recognized by its column and what it says: a later session or rerun finds it there and updates it in place. An edit that moves or changes a note names it by its element id (read from the live board), never by position or by its neighbours; the review then checks that note, by id, in its new column.

## Writing cards and notes

People read the board at a glance, so every word on it is in the model's language and short:

- **Cards** carry the element's name and nothing else, at every step. Fields go on the element's field card; business errors and a read model's "event → effect" are scenarios.
- **Notes** are one sentence of at most 15 words: the problem, or the question, as it matters to the business. `! Broken: archiving a repository doesn't withdraw its widgets` · `? Count deprecated key use per attempt or per saved write?`
- **Questions** ask for the business decision underneath, never about the mechanism (transactions, retries, counters, rollbacks); the mechanism goes in the report.
- **Related findings on one element** become one note.
- The detail behind a note (what each source says, the evidence, the rule it breaks) goes in the run's report or the session log.

## Legend

The board carries one **legend**, directly under its title: one sample of every mark in both tables, drawn exactly as in the table, each with its name beside it, in table order. Create it with the board. When a board has no legend, or one that disagrees with these tables, add or correct it in the same batch as your other edits.

This notation is the key the user asked for, so it takes precedence over a board type's own default limits on colors or marks.

A region drawn under older rules (lanes named after kinds of card, outside systems drawn as screens, bundled spec cards, other colors, source references or codes on cards, text-heavy cards, long notes, notes between the rows, arrows across the board, a tag on every card) gets one offer to be rebuilt in this layout: same model, lanes named after roles, systems and parts, cards reduced to names, details moved to scenario and field cards, outside systems' screens replaced by translations, notes moved to the notes area, slices as columns. Rebuild it only once the user agrees, and keep anything a person added by hand.

## Conventions

- **Drift tags** (from `event-model-from-code`) sit on a card's corner as the notation shows, only on cards that deviate, and say nothing more than their status word.
- **Names** of events, commands and views are written exactly as the implementation language names a class, so each card's name is the name of its class in the code: in Python, `UserRegistered`, `RegisterUser`, `UserList`. Events in the past tense, commands in the imperative, views as nouns, all matching the glossary. A read model is named after what it holds even when the code keeps that state inside a saga, process manager or service (`SourcesAwaitingConnectorSync`, not `SourceChangeSyncSaga`); the class's name goes into a naming note (`! Naming: kept in *SourceChangeSyncSaga*`). Screens, processors and slices keep plain names for people, saying what they are or do (**Registration form**, **⚙ Sync connectors from registry**, **Register user**), never a class name. A slice is named after the state change it makes or the view it shows (**Create connector**), never after what triggered it ("Create on push").
- The language comes from the board's header line. When it isn't there yet, take it from the repository (the language most of the domain's code is written in) or ask the user, and add it.

## Hygiene

- Read the live board before every edit, never a copy read earlier, then add to it incrementally; redraw only when the user asks.
- One batch of edits per agreed step or run, inside one region, ending with the status strip updated.
- **Claims, unattended:** when the board type asks an editor to claim elements before changing them and the run has no claim id (an unattended or scheduled run), skip the claim and say so once in the run's report. That is the expected behaviour for such runs, not a deviation.
- **Re-fit on every structural edit:** an edit that adds or removes a column, a lane or a card in a lane ends with a re-fit in the same batch: recompute every container of the region from the full element list (Placement, step 5) and write every container whose x, y, width or height changed, then shift the regions below by the region's height change. Never resize only the frame being worked on.
- If the board is publicly shared and read-only for you, say so, start a new working board seeded from it, and name the board it replaces in the new board's header line.
- A resolved problem, question or assumption: record the decision, then remove its note (and any placeholder it alone needed).
