# The project board

One canvas artifact per project holds the event models of its domains. The board shows Event Modeling's picture ([`PATTERNS.md`](PATTERNS.md)) and, kept apart from it, the skills' extension marks ([`CHECKLIST.md`](CHECKLIST.md) → Extension). Everything either skill draws goes onto this board.

The model is the source of truth; specs, code and docs link to it by **name**. Cards carry names in the domain's language, with fields in the specs (`PATTERNS.md` → Fields); no references to sources (no spec, file, line, symbol, doc or wiki page) and no made-up codes. Evidence belongs in the skills' reports and records.

## Finding it

Before creating anything, find the project board, in this order:

1. **A link** the user gives.
2. **Search:** have Artifact list artifacts matching `Event model` and the project or system name. One clear match: use it. Several, or an unclear one: ask the user which one.
3. **Create:** only when the first two find nothing. Title it `Event model: <project>` and draw the header line and the legend under the title.

The board carries its own state: a **header line** under the title (the implementation language, used by extraction for names; and the title of any board it replaces), and each region's **status strip** (Extension), one row per workflow, with each extracted step's watermark. An older board made for one domain is offered for merging into that domain's region; a reused one is renamed to the project.

## Kind

Chosen once, when the board is created: a **Whiteboard** when Artifact lists that type (create it from the type and follow the instructions it returns), otherwise an **HTML board** ([`HTML-BOARD.md`](HTML-BOARD.md)).

## One model per domain

The method doesn't fit every concern into one model: a large system is several models, a model sees another's events only through a translation, and inside a model Conway's Law splits the events into swimlanes for the parts teams own (`PATTERNS.md` → Several models, Swimlanes).

**Choice made here:** each domain (bounded context) is its own model, drawn as its own **region** on the one project board, labelled with the domain's name only (**Source Control**). Why one board with regions rather than a board per model:

- the user asked for one board per project;
- a translation links two models, and both ends stay in view, so the event names can be checked to be identical;
- regions keep each model separate, which is what the method asks for; the shared canvas only hosts them.

Work happens in one region at a time. Regions don't overlap; where a new one goes is a matter of readability.

## What the board must answer at a glance

A reader who didn't build the board must be able to answer, without scrolling through a region:

1. **Which workflows does each domain have?** → the region's **workflow index** and each workflow's **summary card**.
2. **Which parts own which events?** → event swimlanes named after the owning part, and the part named in the workflow index.
3. **Which events go to, or come from, other models?** → the **landscape** region.

All three are extension (not Event Modeling), kept in step with the model by both skills at every Record and session end, and checked by the review.

### Landscape region (extension)

One small region at the top of the **project board**, above every domain region, titled **Landscape**. It exists only there: when a domain has its own board (after a split), that board's header line links to the project board's Landscape and draws none of its own, and the project board keeps the domain's lane in its Landscape. It is modeled on practitioners' *systems landscape* boards:

- one swimlane per model (domain) and per outside system, named after it;
- inside each model's lane, one frame per workflow, named after it, with no content inside;
- between the lanes, only the events that cross from one model or outside system to another (orange cards under their owning model's name), each with an arrow from the sending lane to the workflow that receives it through its translation. A crossing that is still a placeholder in its region is drawn too, as its `???` card: an unknown crossing is exactly what a reader needs to see.
- A domain that crosses to nothing still gets its lane and frames, and says so in one line in its lane (`No crossings found`).

No commands, screens, views or specs. Whenever a workflow is extracted or a session settles its translations, its frames and crossing events are added or updated here. The landscape stays small: a few elements per workflow.

### Workflow index and summary cards (extension)

- **Workflow index:** the status strip carries it, one compact row per workflow: one pill with the workflow's name, one sentence on what it achieves and its owning parts; then one pill with the furthest step reached, its state, date and watermark (`5 Identify Outputs · reviewed · 2026-12-07 · 41dfb47`). Separate pills per step appear only for steps whose state, date or watermark differs from that.
- **Summary card:** above each workflow's part of the blueprint, next to its heading, a white card of three to five lines: what starts the workflow, what it produces, which parts own its events, and which models it hands off to or hears from. Writing it is the check that the workflow was understood: a workflow whose summary can't be written in those lines isn't finished.

## The picture

Each region has three areas: the **blueprint**; the **specs**, to the blueprint's right; and the **findings**, under the specs. Each area is framed and carries a large title (**Blueprint**, **Specs**, **Findings**), with a wide gap between areas, so that zoomed out the spec columns can't be read as more timeline.

### Blueprint (the method)

- **Time runs left to right**, as one story without branches, along a drawn time axis (`time →`); an alternative workflow appears only when it is core or important.
- **Top, above the time axis:** the wireframes, small sketches with their title, the few fields that matter to the step and their actions as cyan pills (never an "Actions:" text line), in swimlanes for the people (or systems) using them, labelled at the left; and the processors (`⚙`).
- **Middle:** commands and views, between their triggers and their events.
- **Bottom:** the events. Before Apply Conway's Law, in one swimlane for the domain; after it, one swimlane per autonomous part a team owns. Below them, a swimlane per other model or outside system whose events this model reads, named after it.
- **Connections** follow the patterns: trigger → command → event; event → view → screen or ⚙; source events → view → ⚙ → command for a translation.
- **Workflows** sit one after another along the timeline, each with its name as a plain heading above its part of the blueprint.
- **Slices:** each pattern instance is a vertical slice, named in business terms. Its name sits above its column as a heading; a frame around it is optional drawing, not a requirement. A later use of the same command or view is that slice repeated, under the same name.
- **Cards carry names only** on the blueprint: the box's name comes first, and its detail (fields) is elaborated in the specs (`PATTERNS.md` → Fields).

### Specs (the method's Given/When/Then)

To the blueprint's right, one framed column per slice, in the blueprint's left-to-right order (wrapping into further rows when long), labelled *command side* (state change) or *query side* (state view) and named after the slice. Inside, stacked top to bottom:

- **command side:** *given* the events before (orange stickies, or *no events*), *when* the command (a blue sticky), *then* the events stored (orange stickies);
- **query side:** *given* the events (orange stickies), *then* the view (a green sticky);
- **automation:** *given* the to-do list view (green), *when* the command (blue), *then* the events (orange).
- **nothing happens:** a scenario where the system deliberately does nothing uses the form of the slice it belongs to, with *then* reading *no events* (command side, automation) or the view unchanged (query side). An automation whose to-do list holds no matching item is written on the command side of its command: *given* the events that leave nothing to do, *then* *no events*.

Each sticky in a spec carries its name and its fields with example values, one per line; this is where the fields live and where the completeness check is read. A slice with several scenarios gets one column per scenario, side by side under its name.

### Findings (extension)

Under the specs, one area for the extension's notes, grouped under the name of the slice they concern (domain-wide ones first). Nothing from it is drawn on the blueprint except `???` placeholders.

### Readability guidance (from practitioners' boards, not the method)

- **Alternate in the middle row:** command, view, command, view, one card per column. Each event goes directly under its command, and each view directly after the event that feeds it.
- **No arrow points back in time** (time runs left to right [WEM]). A later use of the same command or view is that step repeated, drawn forward [WEM]; a retry is drawn forward only when the story needs to show it, otherwise it is a spec of the command.
- **A step appears once per story beat, not per variant:** a variant of the same step (a retry, a larger input, a reopen with different history: a different *given*) is a spec column, never another moment on the timeline. A step is drawn again only when the story genuinely comes back to it after something else the reader must see has happened.
- **Repeat only when reaching far:** when a view is fed or read again more than three slices away, draw it again there (the method's repeated step) instead of an arrow across the board. Within three slices, keep one card with arrows. At most one copy per workflow, unless a single copy would need such reaching arrows.
- **Precedence:** time order wins. A view, and every copy of it, comes after the events that feed it; when that needs a copy the repeat cap would forbid, the copy stays. Between equally valid placements, the one already on the board stays.
- **Lanes as tall as their contents;** an empty lane is left out.
- **Growth:** the blueprint grows only to the right, one workflow after another on the same timeline, never into a second row of workflows. Lanes and frames grow with it, drawn as segments past 6,400 (`Hygiene` → Wide containers). The specs and findings areas move right to stay beside the blueprint's right edge. When specs or findings need more room, they wrap into further rows downwards inside their own areas; findings stay under the specs.
- Where exactly things sit beyond this is the drawing agent's judgment, made for readability.

## Notation

**The method's building blocks:**

| Element | On the board | Whiteboard element | HTML board | Source |
|---|---|---|---|---|
| Trigger: screen | small white wireframe sketch with its title, or a screenshot of the running system at wireframe size | `shape`, `kind: "rect"`, `hollow: true`, `stroke: "ink"` | no fill, black outline | [CS] |
| Screen action | cyan pill inside its wireframe, labelled with the action (`Create connector`); one per button or control | `shape`, `kind: "pill"`, `color: "#99E9F2"`, `size: "small"`, placed inside the wireframe and grouped with it | fill `#99E9F2`, rounded ends, small text | [WEM step 4] |
| Command | blue note with its name (fields only in specs) | `shape`, `kind: "rounded"`, `color: "#74C0FC"` | fill `#74C0FC` | [CS], [WEM] |
| Event | orange note with its name (fields only in specs) | `shape`, `kind: "rounded"`, `color: "#FFA94D"` | fill `#FFA94D` | [CS] |
| View | green note with its name (fields only in specs) | `shape`, `kind: "rounded"`, `color: "#8CE99A"` | fill `#8CE99A` | [CS] |
| Processor | `⚙` and its name | `shape`, `kind: "rect"`, `hollow: true`, `stroke: "ink"`, text starting with `⚙` | no fill, black outline, `⚙` | [WEM], [CS] |
| Swimlane | band named after the people, system or part it holds | `container` titled with that name | labelled band | [WEM] |
| Slice | its name as a heading above its column; optionally a frame | `text` heading (optional `container` titled with that name) | title, optional dashed outline | [CS], [WEM] |
| Spec column | outlined frame per slice labelled *command side* or *query side*, with *given* / *when* / *then* labels beside the stickies | `container` titled with the slice name, `text` labels for given/when/then | rounded outline, small labels | [WEM] |

**Extension marks** (not Event Modeling; each kept for the reason given, and kept off the method's elements):

| Mark | On the board | Whiteboard element | HTML board | Kept because |
|---|---|---|---|---|
| Problem | pink note `! <Severity>: <one sentence>` in the notes area, e.g. `! Drift: archiving a repository doesn't withdraw its widgets` | `shape`, `kind: "rounded"`, `color: "#F783AC"`, `size: "small"`, `textAlign: "left"` | fill `#F783AC`, small text | extraction must show where spec and code disagree (drift) or the sources fall short (gap), without changing the model to hide it |
| Open question | yellow note `? <question>` in the notes area | `shape`, `kind: "rounded"`, `color: "#FFE066"`, `size: "small"`, `textAlign: "left"` | fill `#FFE066`, small text | business decisions stay with the user; the board shows what is undecided |
| Assumption | lavender note `Assumed: …` in the notes area | `shape`, `kind: "rounded"`, `color: "#D0BFFF"`, `size: "small"`, `textAlign: "left"` | fill `#D0BFFF`, small text | the workshop may proceed on a provisional answer only if it's visible |
| Placeholder | grey card `??? <what is missing>` on the timeline, where the missing element belongs | `shape`, `kind: "rounded"`, `color: "#ADB5BD"`, text starting with `??? ` | fill `#ADB5BD`, dashed outline | a missing event or command needs its moment in the story to be discussed; it's the one extension mark allowed on the timeline, and it's never drawn like a method element |
| Status strip | light-grey pills above the region, one compact row per workflow (the workflow index): a name pill (name, purpose, owning parts) and a pill with the furthest step reached, its state, date and watermark; per-step pills only where steps differ | `shape`, `kind: "pill"`, `color: "#DEE2E6"`, `size: "small"` | fill `#DEE2E6`, rounded ends, small text | extraction's review gate needs each step's state on the board itself |
| Summary card | white filled card of 3-5 lines beside a workflow's heading | `shape`, `kind: "rect"`, `color: "#FFFFFF"`, `size: "small"`, `textAlign: "left"` | fill `#FFFFFF`, small text | a reader must see what each workflow does and whom it talks to without reading every slice; writing it checks the workflow was understood |
| Part lane from code | event swimlane titled `<part> (from code)` | `container` titled with that name | labelled band | in an as-is model the code's module boundaries are evidence; showing them from step 1 makes ownership visible before Apply Conway's Law confirms it |

**Every mark looks different from every other.** A plain outlined box with no fill belongs only to the method's screens and processors (a processor's name starts with `⚙`); every extension mark is filled, in a color no method element uses. No other marks or colors appear. Drift status is not marked on cards: it goes in the report, and a deviation the user must settle becomes a problem note.

## Notes area

Problems, open questions and assumptions sit in the **findings** area under the specs, never on the blueprint, grouped under the name of the slice they concern; one about the domain as a whole comes first. Each note is one sentence of at most 15 words, in business terms, about the business decision or the discrepancy, never about the mechanism. Related notes on one element become one. A note is moved or changed by its element id from the live board.

## Legend

One small legend under the board's title, two rows:

- **Event Modeling:** the loop UI → Command → Event → View, with an arrow from View back to UI (the UI sample carrying one action pill), plus `⚙` processor. Four stickies and a gear, drawn exactly as in the notation.
- **Extension (not Event Modeling):** one sample each of problem, open question, assumption, `???` placeholder and status-strip pill, side by side, each with its name underneath.

The second row sits below the first, never beside or on it; the legend's frame holds both with a margin. Add or correct it whenever it's missing or disagrees.

## Hygiene (tooling)

- Read the live board before every edit, never a copy read earlier; add to it incrementally, and redraw only when the user asks.
- After every edit, containers hold their contents and nothing overlaps.
- **Element budget:** a Whiteboard holds at most 800 elements. When a board passes 640, the next run proposes a split: a region onto its own board, `Event model: <project> · <domain>`, linked from the project board's header line, or one region per workflow. The split is made only with the user's agreement.
- **Wide containers:** the Whiteboard page draws a container at most about 8,000 wide, whatever its stored width, so a wider lane or frame looks cut short while the cards stand at their true positions. Draw any container wider than 6,400 as contiguous segments of at most 6,400, edge to edge with no gap, the first carrying the title.
- **Coordinates:** a Whiteboard stores the `x`, `y` of shapes, containers and text as their **top-left corner** (centre = `x + w/2`, `y + h/2`); only arrow bends are measured from element centres. Compute every position as top-left.
- **Containment check** after every write, on the live board: every card lies inside its lane band and its slice or area frame, and every container's top-left and size match what was computed. A mismatch is fixed before the step is recorded.
- One batch of edits per step or run, inside one region.
- Unattended runs without a claim id skip the board's claim step and say so once in the report.
- A publicly shared, read-only board: say so, start a new working board seeded from it, and name the replaced board in the header line.
- A resolved note comes off the board once its decision is recorded, with any placeholder it alone needed.
- **Snapshot before any rebuild or migration:** export the region's elements (ids, kinds, text, positions, connections) to a JSON file in a fresh directory and send it to the user before changing anything, since the board has no undo.
- A region drawn under older rules is brought up to date by a **migration** (`event-model-review <domain> migrate`): snapshot first, then change only what the current notation requires, element by element, keeping ids and anything a person added by hand. A full rebuild is offered only when the user asks.
