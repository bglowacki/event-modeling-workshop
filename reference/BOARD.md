# The project board

One canvas artifact per project holds the event models of its domains. The board shows Event Modeling's picture ([`PATTERNS.md`](PATTERNS.md)) and, kept apart from it, the skills' extension marks ([`CHECKLIST.md`](CHECKLIST.md) → Extension). Everything either skill draws goes onto this board, or, once a domain was split off for size (Hygiene → Element budget), onto that domain's own board.

The model is the source of truth; specs, code and docs link to it by **name**. Cards carry names in the domain's language, with fields in the specs (`PATTERNS.md` → Fields); no references to sources (no spec, file, line, symbol, doc or wiki page) and no made-up codes. Evidence belongs in the skills' reports and records.

## Finding it

Before creating anything, find the project board, in this order:

1. **A link** the user gives.
2. **Search:** have Artifact list artifacts matching `Event model` and the project or system name. One clear match: use it. Several, or an unclear one: ask the user which one.
3. **Create:** only when the first two find nothing. Title it `Event model: <project>` and draw the header line and the legend under the title.

The board carries its own state: a **header line** under the title (the implementation language, used by extraction for names; and the title of any board it replaces), and each region's **status strip** (Extension), one row per workflow, with each extracted step's watermark. An older board made for one domain is offered for merging into that domain's region; a reused one is renamed to the project.

## Kind

Chosen once, when the board is created: a **Whiteboard** when Artifact lists that type (create it from the type and follow the instructions it returns), otherwise an **HTML board** ([`HTML-BOARD.md`](HTML-BOARD.md)). Both are drawn by the same script from the same model, so they look alike.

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
- inside each model's lane, one empty frame per workflow, named after it;
- between the lanes, only the events that cross from one model or outside system to another (orange cards under their owning model's name), each with an arrow from the sending lane to the workflow that receives it through its translation. A crossing that is still a placeholder in its region is drawn too, as its `???` card: an unknown crossing is exactly what a reader needs to see.
- A domain that crosses to nothing still gets its lane and frames, and says so in one line in its lane (`No crossings found`).

No commands, screens, views or specs. Whenever a workflow is extracted or a session settles its translations, its frames and crossing events are added or updated here. The landscape stays small: a few elements per workflow.

### Workflow index and summary cards (extension)

- **Workflow index:** the status strip carries it, one compact row per workflow: one pill with the workflow's name, one sentence on what it achieves and its owning parts; then one pill with the furthest step reached, its state, date and watermark (`5 Identify Outputs · reviewed · 2026-12-07 · 41dfb47`). Separate pills per step appear only for steps whose state, date or watermark differs from that.
- **Summary card:** a white card of three to five lines: what starts the workflow, what it produces, which parts own its events, and which models it hands off to or hears from. On one timeline it sits beside the workflow's row of the index; on a board of blocks, above the workflow's block next to its heading. Writing it is the check that the workflow was understood: a workflow whose summary can't be written in those lines isn't finished.

## The picture

A region holds the domain's title, its workflow index, and then the model, top to bottom:

1. the **blueprint**: wireframes and processors on top, commands and views in the middle, events at the bottom, along a time axis;
2. the **findings**, in a band under the events, each under the slice it concerns;
3. the **specs**, in a band under the findings, side by side under the slice they specify.

**One timeline per region is the default** [WEM]: the region's workflows follow each other on one time axis, in the order the story goes, each a stretch of the timeline with its name above it and a thin line where the next one starts; their summary cards sit beside their rows of the workflow index. A workflow that continues another's story (build a widget, then rate it) is simply the next stretch.

**A block per workflow** (extension) is for a region too long to read as one line: each workflow gets its own block with its own time axis, heading, summary card, findings and specs, stacked. `layout.py` draws one timeline up to 24 columns and blocks past that, and its report says which; the model's `timeline` field (`one` or `blocks`) overrides it when the user asks. Tell the user when a run changed from one to the other.

Findings about the domain as a whole sit under the workflow index.

### What a workflow is

A **distinct process with its own outcome**, named in business terms; not an entry point, a screen or a trigger. Both skills cut a domain the same way:

- triggers that converge on the same command are inputs of one slice in one workflow;
- the success and failure outcomes of one process belong to its workflow; a failure path that continues is told after the main story, in the same workflow;
- two candidates that share more than half their slices, or where one starts from the other's command or holds only its failures, are one workflow.

**The canon has no rule for separate workflow blocks.** It tells one story on one timeline and adds an alternative workflow only when it matters [WEM]. A block per workflow is practitioners' practice for large models (EM-Studio calls a workflow a chapter and gives each its own group), which is why it is the fallback here and not the default.

### Blueprint (the method)

- **Time runs left to right**, as one story without branches, along a drawn time axis. Every card has its own place in time: each event its own column, in the order it is recorded.
- **Alternative outcomes are scenarios, not columns** [WEM]. The timeline shows one telling of the story: the events that telling records. An outcome a command has only under some condition (`WidgetFeedbackSkipped`, a refusal, a failure) is the *then* of its own scenario in that command's specs, beside the other scenarios of the slice; it is never a stacked row or an extra timeline column. It gets a column only when the story continues differently after it, which shows as something reading it: a view, a processor or another model. Until the slice has specs (before Elaborate Scenarios), such an event stays in its command's row after the main path's events, so nothing found is lost; when the specs are written it moves into its scenario. On an as-is board a `???` outcome follows the same rule: a `???` sticky in its scenario's *then*, with its `! Gap:` note.
- **Top, above the time axis:** the wireframes, small sketches with their title, the few fields that matter to the step and their actions as cyan pills, in swimlanes for the people (or systems) using them; and the processors (`⚙`).
- **Middle:** commands and views, between their triggers and their events.
- **Bottom:** the events. Before Apply Conway's Law, in one swimlane for the domain; after it, one swimlane per autonomous part a team owns. Below them, a swimlane per other model or outside system whose events this model reads, named after it.
- **Connections** follow the patterns: trigger → command → event; event → view → screen or ⚙; source events → view → ⚙ → command for a translation.
- **Slices:** each pattern instance is a vertical slice, named in business terms, its name above its column. A later use of the same command or view within the workflow is that slice repeated, under the same name [WEM].
- **Cards carry names only** on the blueprint; the fields are in the specs (`PATTERNS.md` → Fields).

### Facts from another workflow (extension)

Only on a board drawn as a block per workflow; on one timeline the event is simply earlier on the same axis. An event is recorded in one place: the slice whose command stores it (ideally one slice only; see `SMELLS.md` → One fact, several sources). When a view in another workflow is fed by it, that workflow shows a **reference copy**: the event's name in an orange outline with no fill, with `from <workflow>` under it, in its owner's lane, feeding the view. Reference copies are generated from the model by `layout.py`, so they can never differ from the event they point to; never draw or edit one by hand.

### Specs (the method's Given/When/Then)

Under the slice they specify, at its first appearance in the workflow, side by side across the columns the slice spans (wrapping into rows when there are more): each labelled *command side* (state change) or *query side* (state view) with its title, then:

- **command side:** *given* the events before (orange stickies, or *no events*), *when* the command (a blue sticky), *then* the events stored (orange stickies);
- **query side:** *given* the events (orange stickies), *then* the view (a green sticky);
- **automation:** *given* the to-do list view (green), *when* the command (blue), *then* the events (orange).
- **nothing happens:** a scenario where the system deliberately does nothing uses the form of the slice it belongs to, with *then* reading *no events* (command side, automation) or *unchanged* (query side). An automation whose to-do list holds no matching item is written on the command side of its command: *given* the events that leave nothing to do, *then* *no events*.

Each sticky in a spec carries its name and its fields with example values, one per line; this is where the fields live and where the completeness check is read.

### Findings (extension)

Between the blueprint and the specs, each note under the slice it concerns, so a reader meets them before the detail. Nothing from the extension is drawn in the blueprint except `???` placeholders, action pills, reference copies and `(from code)` on a lane's name.

### Layout (tooling, not the method)

On a Whiteboard, positions are computed by [`layout.py`](layout.py) from a description of the model ([`LAYOUT.md`](LAYOUT.md)): you say what the model holds, the script decides where it sits, and reruns change only what the model changed. Nobody places or moves the script's elements by hand, and placement is not something a review judges. What stays a modeling choice, and so yours:

- **Workflows:** which workflows the domain has, and which slices belong to each.
- **One moment per story beat.** A step appears on the timeline once, and again only when the story genuinely returns to it after something else the reader must see (the method's repeated step [WEM]). A variant of a step (a retry, a larger input, a reopen with other history: a different *given*) is a spec, never another moment. A retry is a moment only when the story continues differently after it.
- **Time order.** Every element comes after what it depends on, so no arrow can point back in time [WEM].
- **Lanes:** which people, parts and outside systems exist, in what order.

The title, header line, legend and Landscape are placed by hand, once, clear of the regions.

## Notation

**The method's building blocks:**

| Element | On the board | Whiteboard element | HTML board | Source |
|---|---|---|---|---|
| Trigger: screen | small white wireframe sketch with its title, or a screenshot of the running system at wireframe size | `shape`, `kind: "rect"`, `hollow: true`, `stroke: "ink"` | no fill, black outline | [CS] |
| Command | blue note with its name (fields only in specs) | `shape`, `kind: "rounded"`, `color: "#74C0FC"` | fill `#74C0FC` | [CS], [WEM] |
| Event | orange note with its name (fields only in specs) | `shape`, `kind: "rounded"`, `color: "#FFA94D"` | fill `#FFA94D` | [CS] |
| View | green note with its name (fields only in specs) | `shape`, `kind: "rounded"`, `color: "#8CE99A"` | fill `#8CE99A` | [CS] |
| Processor | `⚙` and its name | `shape`, `kind: "rect"`, `hollow: true`, `stroke: "ink"`, text starting with `⚙` | no fill, black outline, `⚙` | [WEM], [CS] |
| Swimlane | band named after the people, system or part it holds | `container` titled with that name | labelled band | [WEM] |
| Slice | its name as a heading above its column; optionally a frame | `text` heading (optional `container` titled with that name) | title, optional dashed outline | [CS], [WEM] |
| Spec | under its slice: *command side* or *query side* and a title, then *given* / *when* / *then* labels with their stickies | `text` labels, stickies as the building blocks above with `size: "small"` | small labels | [WEM] |

**Extension marks** (not Event Modeling; each kept for the reason given, and kept off the method's elements):

| Mark | On the board | Whiteboard element | HTML board | Kept because |
|---|---|---|---|---|
| Screen action | cyan pill inside its wireframe, labelled with the action (`Create connector`); at most three per wireframe | `shape`, `kind: "pill"`, `color: "#99E9F2"`, `size: "small"` | fill `#99E9F2`, rounded ends, small text | Identify Inputs links user actions to commands [WEM step 4]; the pill is our way of showing the action, the link itself is the method's |
| Slice status | under a slice's name: `○ planned`, `◐ in progress` or `● done` | part of the slice's heading `text` | same | the board is also where the team sees what is built; a slice is the unit of work [CS], so its state belongs with it |
| Reference copy | an event recorded in another workflow, shown where a view here is fed by it: orange outline, no fill, `Name` and `from <workflow>` | `shape`, `kind: "rounded"`, `hollow: true`, `stroke: "#FFA94D"`, `size: "small"` | orange outline, no fill | with a block per workflow, a view's source must be visible where the view is; generated, so it can't go out of step |
| Problem | pink note `! <Type>: <one sentence>` in the findings area (type: `Drift`, `Gap`, `Smell` or `Naming`), e.g. `! Drift: archiving a repository doesn't withdraw its widgets` | `shape`, `kind: "rounded"`, `color: "#F783AC"`, `size: "small"`, `textAlign: "left"` | fill `#F783AC`, small text | extraction must show where spec and code disagree (drift) or the sources fall short (gap), without changing the model to hide it |
| Open question | yellow note `? <question>` in the notes area | `shape`, `kind: "rounded"`, `color: "#FFE066"`, `size: "small"`, `textAlign: "left"` | fill `#FFE066`, small text | business decisions stay with the user; the board shows what is undecided |
| Assumption | lavender note `Assumed: …` in the notes area | `shape`, `kind: "rounded"`, `color: "#D0BFFF"`, `size: "small"`, `textAlign: "left"` | fill `#D0BFFF`, small text | the workshop may proceed on a provisional answer only if it's visible |
| Placeholder | grey card `??? <name in business terms>` on the timeline, where it happens or belongs: something that happens in the code with no event class (recorded or not), a fact a source asks for and the code lacks, a view the code keeps with no name of its own, or a trigger nobody is known to pull | `shape`, `kind: "rounded"`, `color: "#ADB5BD"`, text starting with `??? ` | fill `#ADB5BD`, dashed outline | such a fact needs its moment in the story to be discussed; it's never drawn like a method element |
| Accepted smell | light-grey note `Accepted: <element> · <smell> · <reason>` in the findings area (only when the project has no workshop log) | `shape`, `kind: "rounded"`, `color: "#DEE2E6"`, `size: "small"`, `textAlign: "left"` | fill `#DEE2E6`, small text | a smell the user called intentional must not be raised again on every run |
| Status strip | light-grey pills above the region, one compact row per workflow (the workflow index): a name pill (name, purpose, owning parts) and a pill with the furthest step reached, its state, date and watermark; per-step pills only where steps differ | `shape`, `kind: "pill"`, `color: "#DEE2E6"`, `size: "small"` | fill `#DEE2E6`, rounded ends, small text | extraction's review gate needs each step's state on the board itself |
| Summary card | white filled card of 3-5 lines beside a workflow's heading | `shape`, `kind: "rect"`, `color: "#FFFFFF"`, `size: "small"`, `textAlign: "left"` | fill `#FFFFFF`, small text | a reader must see what each workflow does and whom it talks to without reading every slice; writing it checks the workflow was understood |
| Part lane from code | event swimlane titled `<part> (from code)` | `container` titled with that name | labelled band | in an as-is model the code's module boundaries are evidence; showing them from step 1 makes ownership visible before Apply Conway's Law confirms it |

**Every mark looks different from every other.** A box outlined in ink with no fill belongs only to the method's screens and processors (a processor's name starts with `⚙`); an orange outline is a reference copy; every other extension mark is filled, in a color no method element uses. No other marks or colors appear. Drift status is not marked on cards: it goes in the report, and a deviation the user must settle becomes a problem note.

## Notes area

Problems, open questions and assumptions sit in their workflow's **findings** band, right under the blueprint, under the slice they concern, never in the blueprint; one about the domain as a whole sits under the workflow index. Each note is one sentence of at most 15 words, in business terms, about the business decision or the discrepancy, never about the mechanism. Related notes on one element become one. On a Whiteboard a note is added, changed or removed in the region's model and redrawn by `layout.py`; only a note a person placed by hand is changed by its element id.

On a Whiteboard each kind of note has a fill of its own, the same as its sample in the legend, and a fixed start to its text:

| Note | Fill | Text starts with |
|---|---|---|
| Problem | `#F783AC` | `! Drift:`, `! Gap:`, `! Smell:` or `! Naming:` |
| Open question | `#FFE066` | `? ` |
| Assumption | `#D0BFFF` | `Assumed:` |
| Accepted smell | `#DEE2E6` | `Accepted:` (the status strip and the workflow index share this fill, so go by the text) |

A `???` placeholder (`#ADB5BD`) is a card in the blueprint, not a note; it is listed here because a reader looking for what is unsettled wants it too.

## Reading the board cheaply (tooling)

A region can hold several hundred elements, most of them spec cards. Listing the whole `elements` collection to answer a question about two dozen notes costs ten times what the answer needs. Ask the board for what you need with `db_query` on `elements`; filters name the element's own fields (`color`, `type`, `text`, `y`, `groups`), with no `data.` prefix, and several filters in one query must all match.

- **Notes.** `where = [{"field":"color","op":"in","value":["#F783AC","#FFE066"]}]` returns every problem and open-question note on the board. Add `#D0BFFF` for assumptions, `#DEE2E6` for accepted smells (then keep only texts starting `Accepted:`), `#ADB5BD` for placeholders.
- **One region.** Every element the layout script drew carries its region's id in `groups`; `python3 layout.py --group "<region name>"` prints it. Add `{"field":"groups","op":"array-contains","value":"<id>"}` to the query. If that returns nothing while the colour filter alone returns notes, drop it and keep the documents whose `groups` holds the id yourself. A note with no group is a legend sample or was placed by hand; leave legend samples out.
- **The saved model.** For anything about structure (which events a command stores, what feeds a view, which slices a workflow has, the specs), read the one document `event-models/<group id>` with `db_get` (below → The saved model): it holds the whole model in a fraction of the elements' size. Notes are still read from the board, where a person may have added one by hand.
- **One workflow.** The group is the region's, not the workflow's. The workflow headings are the `text` elements of `size` `large`. On one timeline a workflow is a range of `x`, from its heading to the next one's; on a board of blocks it is a range of `y`: query `type == container` with `text` `Findings` or `Specs` in the region to get each block's bands. Keep the notes that lie inside the range of the workflow asked for.
- **The blueprint without its specs.** Everything of a workflow above its `Specs` band: add `{"field":"y","op":"<","value":<y of the Specs band>}` (and, on a board of blocks, `>=` the block's top when the region has several workflows). This is what a check of events, commands, views and their arrows needs.
- **Specs.** Their titles are `text` elements inside the `Specs` band; their cards share the fills of blueprint cards, so select them by `y` at or below the band's top, never by colour alone.

**A full listing is still required** whenever the region's model is built or rewritten for `layout.py` (every draw, every fix, every `migrate`) and whenever layout itself is checked (overlaps, containment, the element budget): the script and those checks need every element. Any filtered read is for answering and judging, never the basis for a write.

## Legend

One small legend under the board's title, two rows:

- **Event Modeling:** the loop UI → Command → Event → View, with an arrow from View back to UI, plus `⚙` processor. Four stickies and a gear, drawn exactly as in the notation.
- **Extension (not Event Modeling):** one sample each of problem, open question, assumption, `???` placeholder, reference copy, action pill and status-strip pill, side by side, each with its name underneath.

The second row sits below the first, never beside or on it; the legend's frame holds both with a margin. Add or correct it whenever it's missing or disagrees.

## Hygiene (tooling)

- Read the live board before every edit, never a copy read earlier; add to it incrementally, and redraw only when the user asks.
- **The saved model.** Every `layout.py` run returns `model_doc`: the region's model, to be written to the board's own database at `event-models/<group id>` with one `db_write` right after the ops. Nothing goes to the repository. The next run starts from it (`db_get`) instead of rebuilding the model from the elements. Before changing it, run it unchanged against the live listing: a report with nothing added, changed or removed means the board is as the model left it; anything else is a hand edit to fold into the model first. A region with no saved model (drawn before 0.32.0) is rebuilt from the elements once, and saved from then on. If the board refuses the document, carry on and say so in the report.
- **Merging regions.** `layout.py --merge a.json b.json [--region NAME]` makes one model of several (the first gives the place and the name, lanes are joined, workflows follow each other); draw it with `--retire "<old region name>"` for each region that went into it, which removes that region's drawing, and delete its saved model.
- After every edit to hand-placed elements, containers hold their contents and nothing overlaps.
- **Element budget:** a Whiteboard holds at most 800 elements. When a board passes 640, the next run proposes a split: a region onto its own board, `Event model: <project> · <domain>`, linked from the project board's header line; for a domain too big even for that, a board per workflow. The split is made only with the user's agreement.
- **Format facts** (the script handles them; they matter only for what you place by hand): `x`, `y` are an element's top-left corner; the page draws a container at most about 8,000 wide, so wider frames are cut into segments of at most 6,400; a container's title stands 28 above its box.
- **Many marks, on purpose:** the Whiteboard's own guidance asks for at most four marks per board; an event model needs the notation below, which the user asked for, so the notation wins.
- One batch of edits per step or run, inside one region.
- Unattended runs without a claim id skip the board's claim step and say so once in the report.
- A publicly shared, read-only board: say so, start a new working board seeded from it, and name the replaced board in the header line.
- A resolved note comes off the board once its decision is recorded, with any placeholder it alone needed.
- **Snapshot before any rebuild or migration:** export the region's elements (ids, kinds, text, positions, connections) to a JSON file in a fresh directory and send it to the user before changing anything, since the board has no undo.
- A region drawn under older rules is brought up to date by a **migration** (`event-model-review <domain> migrate`): snapshot first, then change only what the current notation requires, element by element, keeping ids and anything a person added by hand. A full rebuild is offered only when the user asks.
