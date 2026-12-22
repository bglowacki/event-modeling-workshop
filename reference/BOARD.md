# The project board

One canvas artifact per project holds the event models of its domains. The board shows Event Modeling's picture ([`PATTERNS.md`](PATTERNS.md)) and, kept apart from it, the skills' extension marks ([`CHECKLIST.md`](CHECKLIST.md) → Extension). Everything the skills draw goes onto this board, or, once a domain was split off for size (Hygiene → Element budget), onto that domain's own board.

The model is the source of truth; specs, code and docs link to it by **name**. Cards carry names in the domain's language, with fields in the specs (`PATTERNS.md` → Fields); no references to sources (no spec, file, line, symbol, doc or wiki page) and no made-up codes. Evidence belongs in the skills' reports and records.

## Finding it

Before creating anything, find the project board, in this order:

1. **A link** the user gives.
2. **Search:** have Artifact list artifacts matching `Event model` and the project or system name. One clear match: use it. Several, or an unclear one: ask the user which one.
3. **Create:** only when the first two find nothing. Title it `Event model: <project>` and draw the header line and the legend under the title.

The board carries its own state: a **header line** under the title (the implementation language, used by extraction for names; and the title of any board it replaces), and each region's **status strip** (Extension), one row per workflow, with each extracted step's watermark. An older board made for one domain is offered for merging into that domain's region; a reused one is renamed to the project.

## Kind

Chosen once, when the board is created: a **Whiteboard** when Artifact lists that type (create it from the type and follow the instructions it returns), otherwise an **HTML board** ([`HTML-BOARD.md`](HTML-BOARD.md)). Both are drawn by the same script from the same model, so they look alike.

## One region per domain (extension)

The method draws one blueprint of a system and divides its events into swimlanes for the parts teams own (`PATTERNS.md` → Swimlanes). It has no rule for several models. **Choice made here:** in a project with several domains, each domain (bounded context) is its own **region** on the one project board, with its own timeline, labelled with the domain's name only (**Source Control**). Why:

- the user asked for one board per project, with a region per domain;
- a region is small enough to verify, and to hand to the team that owns it;
- another domain's events are treated as an outside system's are, so they reach this one through a translation, and with both ends in view their names can be checked to be identical.

**Where one story runs through two domains,** the method's own form serves better: one region with a swimlane for each part (Hygiene → Merging regions). Offer it when a region's story makes no sense without the other's.

Work happens in one region at a time. Regions don't overlap (`layout.py` warns when one would cover something); where a new one goes is a matter of readability.

## What the board must answer at a glance

A reader who didn't build the board must be able to answer, without scrolling through a region:

1. **Which workflows does each domain have?** → the region's **workflow index** and each workflow's **summary card**.
2. **Which parts own which events?** → event swimlanes named after the owning part, and the part named in the workflow index.
3. **Which events go to, or come from, other domains?** → the **Landscape** region.

All three are extension, kept in step with the model by both modeling skills at every Record and session end, and checked by the review.

### Landscape region

One small region at the top of the **project board**, above every domain region, titled **Landscape**. It exists only there: when a domain has its own board (after a split), that board's header line links to the project board's Landscape and draws none of its own, and the project board keeps the domain's lane in its Landscape. It is modeled on practitioners' *systems landscape* boards:

- one swimlane per domain and per outside system, named after it;
- inside each domain's lane, one empty frame per workflow, named after it;
- between the lanes, only the events that cross from one domain or outside system to another (orange cards under their owner's name), each with an arrow from the sending lane to the workflow that receives it through its translation. A crossing that is still a placeholder in its region is drawn too, as its `???` card: an unknown crossing is exactly what a reader needs to see.
- A domain that crosses to nothing still gets its lane and frames, and says so in one line in its lane (`No crossings found`).

No commands, screens, views or specs. Whenever a workflow is extracted or a session settles its translations, its frames and crossing events are added or updated here. The Landscape stays small: a few elements per workflow.

### Workflow index and summary cards

- **Workflow index:** the status strip carries it, one compact row per workflow: one pill with the workflow's name, one sentence on what it achieves and its owning parts; then one pill with the furthest step reached, its state, date and watermark (`5 Identify Outputs · reviewed · 2026-12-07 · 41dfb47`). The step's number comes first: `layout.py` reads it to know which checks apply yet. Separate pills per step appear only for steps whose state, date or watermark differs from that.
- **Summary card:** a white card of three to five lines: what starts the workflow, what it produces, which parts own its events, and which domains or outside systems it hands off to or hears from. It sits beside the workflow's row of the index, or, on a region of one workflow or of blocks, under the workflow's heading. Writing it is the check that the workflow was understood: a workflow whose summary can't be written in those lines isn't finished.

## The picture

A region holds the domain's title, its workflow index, findings about the domain as a whole, and then the model, top to bottom:

1. the **blueprint**: wireframes and processors on top, commands and views in the middle, events at the bottom, along a time axis;
2. the **findings**, in a band under the events, each under the slice it concerns;
3. the **specs**, in a band under the findings, side by side under the slice they specify.

**One timeline per region**, however long [WEM: The Model That Works]: the region's workflows follow each other on one time axis, in the order the story goes, each a stretch of the timeline with its name above it and a thin line where the next one starts. A workflow that continues another's story (build a widget, then rate it) is simply the next stretch.

**A block per workflow** (extension, after EM-Studio boards that give each chapter its own group) only when the user asks for it (`"timeline": "blocks"` in the model): each workflow gets its own block with its own time axis, heading, summary card, findings and specs, stacked. Offer it when a region has become hard to read as one line. A region already drawn as blocks stays so until the user asks for one timeline; the script's report says which was drawn.

### What a workflow is

A **distinct process with its own outcome**, named in business terms; not an entry point, a screen or a trigger. Every skill cuts a domain the same way:

- triggers that converge on the same command are inputs of one slice in one workflow;
- the success and failure outcomes of one process belong to its workflow; a failure path that continues is told after the main story, in the same workflow;
- two candidates that share more than half their slices, or where one starts from the other's command or holds only its failures, are one workflow.

The method speaks of workflows and adds an alternative one when it matters [WEM: 3.1]; naming each stretch of the timeline is ours, and the same thing as practitioners' *chapters*.

### Blueprint (the method)

- **Time runs left to right**, as one story without branches, along a drawn time axis. Every card has its own place in time: each event its own column, in the order it is recorded.
- **Alternative outcomes are scenarios, not columns** [WEM: The Model That Works, Commands]. The timeline shows one telling of the story: the events that telling records. An outcome a command has only under some condition (`WidgetFeedbackSkipped`, a failure) is the *then* of its own scenario in that command's specs, beside the other scenarios of the slice; it is never a stacked row or an extra timeline column. It gets a column only when the story continues differently after it, which shows as something reading it: a view, a processor or another domain. Until the slice has specs (before Elaborate Scenarios), such an event stays in its command's row after the main path's events, so nothing found is lost; when the specs are written it moves into its scenario. On an as-is board a `???` outcome follows the same rule: a `???` sticky in its scenario's *then*, with its `! Gap:` note. Leaving the timeline doesn't answer who needs the fact: one that nothing reads is still **No destination**.
- **Top, above the time axis:** the wireframes, small sketches with their title, the few fields that matter to the step and their actions as cyan pills, in swimlanes for the people (or systems) using them; and the processors (`⚙`).
- **Middle:** commands and views, between their triggers and their events.
- **Bottom:** the events. Before Apply Conway's Law, in one swimlane for the domain; after it, one swimlane per autonomous part a team owns. Below them, a swimlane per other domain or outside system whose events this one reads, named after it.
- **Connections** follow the patterns (`PATTERNS.md` → The four patterns): trigger → command → event; event → view → screen or ⚙ → command. An outside event goes into a view of ours, and from there to a screen, or through ⚙ and a command into an event of ours.
- **Slices:** each pattern instance is a vertical slice, named in business terms, its name over a bar as wide as the slice: one moment for a command or a view, two or three for an automation or a translation (the outside event, the to-do list, the command with its events). A later use of the same command or view within the workflow is that slice repeated, under the same name [WEM: Flat Cost Curve].
- **Cards carry names only** on the blueprint; the fields are in the specs (`PATTERNS.md` → Fields).

### Facts from another workflow (extension)

Only on a region drawn as a block per workflow; on one timeline the event is simply earlier on the same axis. An event is recorded in one place: the slice whose command stores it (ideally one slice only; see `SMELLS.md` → One fact, several sources). When a view in another workflow is fed by it, that workflow shows a **reference copy**: the event's name in an orange outline with no fill, with `from <workflow>` under it, in its owner's lane, feeding the view. Reference copies are generated from the model by `layout.py`, so they can never differ from the event they point to; never draw or edit one by hand.

### Specs (the method's Given/When/Then)

Under the slice they specify, at its first appearance, side by side across the columns the slice spans (wrapping into rows when there are more): each labelled *command side* (state change) or *query side* (state view) with its title, then:

- **command side:** *given* the events before (orange stickies, or *no events*), *when* the command (a blue sticky), *then* the events stored (orange stickies);
- **query side:** *given* the events (orange stickies), *then* the view (a green sticky);
- **automation:** *given* the to-do list view (green), *when* the command (blue), *then* the events (orange). Its to-do list has a query side of its own: an event puts a row on it, and each outcome of the command, failures included, takes the row off [CS].

Each sticky carries its name and its fields with example values, one per line; this is where the fields live and where the completeness check is read.

Two ways of writing a *then* without events are ours (the method says a scenario can show that a command can't succeed, not how to write it; a named error in *then* is practitioners' habit):

- **refused:** the command can't succeed: *then* reads `refused: <why, in business terms>`, and the *given* holds the event that makes it so;
- **nothing happens:** the system deliberately does nothing: *then* reads *no events* (command side, automation) or *unchanged* (query side).

### Layout (tooling)

On a Whiteboard, positions are computed by [`layout.py`](layout.py) from a description of the model ([`LAYOUT.md`](LAYOUT.md)): you say what the model holds, the script decides where it sits, and reruns change only what the model changed. Nobody places or moves the script's elements by hand, and placement is not something a review judges. What stays a modeling choice, and so yours:

- **Workflows:** which workflows the domain has, and which slices belong to each.
- **One moment per story beat.** A step appears on the timeline once, and again only when the story genuinely returns to it after something else the reader must see. A variant of a step (a retry, a larger input, a reopen with other history: a different *given*) is a spec, never another moment. A retry is a moment only when the story continues differently after it.
- **Time order.** Every element comes after what it depends on, so no arrow can point back in time [WEM: 2].
- **Lanes:** which people, parts and outside systems exist, in what order.

The title, header line, legend and Landscape are placed by hand, once, clear of the regions.

## Notation

**The method's building blocks:**

| Element | On the board | Whiteboard element | HTML board | Source |
|---|---|---|---|---|
| Trigger: screen | small white wireframe with its title, or a screenshot of the running system at wireframe size | `shape`, `kind: "rect"`, `hollow: true`, `stroke: "ink"` | no fill, black outline | [CS] |
| Trigger: outside caller | white box with the caller's name and the route it calls, in a swimlane of its own | same | same | [CS] |
| Command | blue note with its name | `shape`, `kind: "rounded"`, `color: "#74C0FC"` | fill `#74C0FC` | [CS], [WEM: 4] |
| Event | orange note with its name | `shape`, `kind: "rounded"`, `color: "#FFA94D"` | fill `#FFA94D` | [CS] |
| View | green note with its name | `shape`, `kind: "rounded"`, `color: "#8CE99A"` | fill `#8CE99A` | [CS] |
| Processor | `⚙` and its name; `calls <system>` under it when its command goes to an outside system | `shape`, `kind: "rect"`, `hollow: true`, `stroke: "ink"`, text starting with `⚙` | no fill, black outline, `⚙` | [WEM: Wireframes, Automation], [CS] |
| Swimlane | band named after the people, system or part it holds | `container` titled with that name | labelled band | [WEM: 3.1, 6] |
| Slice | its name over a bar as wide as its columns | `text` heading and a grey `stroke` | the same | [CS], [WEM: 3.1] |
| Spec | under its slice: *command side* or *query side* and a title, then *given* / *when* / *then* labels with their stickies | `text` labels, stickies as the building blocks above with `size: "small"` | small labels | [WEM: 7] |

**Extension marks** (not Event Modeling; each kept for the reason given, and kept off the method's elements). Where practitioners have the same thing, it's from Martin Dilger's cheat sheet (`SMELLS.md` → Sources):

| Mark | On the board | Whiteboard element | HTML board | Kept because |
|---|---|---|---|---|
| Screen action | cyan pill inside its wireframe, labelled with the action (`Create connector`) | `shape`, `kind: "pill"`, `color: "#99E9F2"`, `size: "small"` | fill `#99E9F2`, rounded ends, small text | Identify Inputs links user actions to commands [WEM: 4]; the pill is our way of showing the action, the link itself is the method's |
| Slice status | under a slice's name: `○ planned`, `◐ in progress` or `● done` | part of the slice's heading `text` | same | the board is also where the team sees what is built; a slice is the unit of work [CS], so its state belongs with it (practitioners put a status chip there too) |
| Reference copy | an event recorded in another workflow, shown where a view here is fed by it: orange outline, no fill, `Name` and `from <workflow>` | `shape`, `kind: "rounded"`, `hollow: true`, `stroke: "#FFA94D"`, `size: "small"` | orange outline, no fill | with a block per workflow, a view's source must be visible where the view is; generated, so it can't go out of step |
| Problem | pink note `! <Type>: <one sentence>` in the findings (type: `Drift`, `Gap`, `Smell` or `Naming`), e.g. `! Drift: archiving a repository doesn't withdraw its widgets` | `shape`, `kind: "rounded"`, `color: "#F783AC"`, `size: "small"`, `textAlign: "left"` | fill `#F783AC`, small text | extraction must show where spec and code disagree (drift) or the sources fall short (gap), without changing the model to hide it |
| Open question | yellow note `? <question>` in the findings | `shape`, `kind: "rounded"`, `color: "#FFE066"`, `size: "small"`, `textAlign: "left"` | fill `#FFE066`, small text | business decisions stay with the user; the board shows what is undecided (practitioners' *hotspot*) |
| Assumption | lavender note `Assumed: …` in the findings | `shape`, `kind: "rounded"`, `color: "#D0BFFF"`, `size: "small"`, `textAlign: "left"` | fill `#D0BFFF`, small text | the workshop may proceed on a provisional answer only if it's visible |
| Placeholder | grey card `??? <name in business terms>` on the timeline, where it happens or belongs: something that happens in the code with no event class (`CHECKLIST.md` → As-is fact without a class), a fact a source asks for and the code lacks, a view the code keeps with no name of its own, or a trigger nobody is known to pull | `shape`, `kind: "rounded"`, `color: "#ADB5BD"`, text starting with `??? ` | fill `#ADB5BD`, dashed outline | such a fact needs its moment in the story to be discussed; it's never drawn like a method element |
| Accepted smell | light-grey note `Accepted: <element> · <smell> · <reason>` in the findings (only when the project has no workshop log) | `shape`, `kind: "rounded"`, `color: "#DEE2E6"`, `size: "small"`, `textAlign: "left"` | fill `#DEE2E6`, small text | a smell the user called intentional must not be raised again on every run |
| Status strip | light-grey row per workflow above the region (the workflow index): name, purpose and owning parts, then a pill with the furthest step reached, its state, date and watermark; per-step pills only where steps differ | `shape`, `color: "#DEE2E6"`, `size: "small"` | fill `#DEE2E6`, small text | extraction's review gate needs each step's state on the board itself |
| Summary card | white filled card of 3-5 lines for each workflow | `shape`, `kind: "rect"`, `color: "#FFFFFF"`, `size: "small"`, `textAlign: "left"` | fill `#FFFFFF`, small text | a reader must see what each workflow does and whom it talks to without reading every slice; writing it checks the workflow was understood |
| Part lane from code | event swimlane titled `<part> (from code)` | `container` titled with that name | labelled band | in an as-is model the code's module boundaries are evidence; showing them from step 1 makes ownership visible before Apply Conway's Law confirms it |

**Every mark looks different from every other.** A box outlined in ink with no fill belongs only to the method's triggers (a processor's name starts with `⚙`); an orange outline is a reference copy; every other extension mark is filled, in a color no method element uses. No other marks or colors appear. Drift status is not marked on cards: it goes in the report, and a deviation the user must settle becomes a problem note.

## Findings

Problems, open questions and assumptions sit in the **findings** band, right under the blueprint, under the slice they concern (before slices exist, under the event or screen), never in the blueprint; one about the domain as a whole sits under the workflow index. Each note is one sentence of at most 15 words, in business terms, about the business decision or the discrepancy, never about the mechanism. Related notes on one element become one. On a Whiteboard a note is added, changed or removed in the region's model and redrawn by `layout.py`.

Each kind has a fill of its own, the same as its sample in the legend, and a fixed start to its text:

| Note | Fill | Text starts with |
|---|---|---|
| Problem | `#F783AC` | `! Drift:`, `! Gap:`, `! Smell:` or `! Naming:` |
| Open question | `#FFE066` | `? ` |
| Assumption | `#D0BFFF` | `Assumed:` |
| Accepted smell | `#DEE2E6` | `Accepted:` (the status strip shares this fill, so go by the text) |

A `???` placeholder (`#ADB5BD`) is a card in the blueprint, not a note; it is listed here because a reader looking for what is unsettled wants it too.

**What people add themselves** is theirs: sticky notes (elements of type `note`), votes (a person's face as a sticker) and comments. Read them when a session starts and when asked what is open, and carry what they settle or ask into the model as a decision or an open question. Leave the originals for the person to remove.

## Reading the board cheaply (tooling)

A region can hold several hundred elements, most of them spec cards. Putting them all into the conversation to answer a question about two dozen notes costs many times what the answer needs. Two ways around it:

- **A file.** Where the session's tools can save a read to a file (`as_file`, `out_dir`), list `elements` into one and look through it with a script: nothing passes through the conversation. This is also the listing `layout.py` takes.
- **A query.** Ask the board for what you need with `db_query` on `elements`. Filters name the element's own fields (`color`, `type`, `text`, `y`, `groups`), with no `data.` prefix, and several filters in one query must all match:
  - **Notes.** `where = [{"field":"color","op":"in","value":["#F783AC","#FFE066"]}]` returns every problem and open-question note on the board. Add `#D0BFFF` for assumptions, `#DEE2E6` for accepted smells (then keep only texts starting `Accepted:`), `#ADB5BD` for placeholders. People's own sticky notes: `{"field":"type","op":"==","value":"note"}`.
  - **One region.** Every element the script drew carries its region's id in `groups`; `python3 layout.py --group "<region name>"` prints it. Add `{"field":"groups","op":"array-contains","value":"<id>"}`. A note with no group is a legend sample or was placed by hand; leave legend samples out.
  - **One workflow.** The group is the region's, not the workflow's. The workflow headings are the `text` elements of `size` `large`. On one timeline a workflow is a range of `x`, from its heading to the next one's; on a region of blocks it is a range of `y`.
  - **The blueprint without its specs.** Everything above the region's `Specs` band (`type == container`, `text == Specs`): add `{"field":"y","op":"<","value":<y of the band>}`.
- **The saved model** answers anything about structure (which events a command stores, what feeds a view, which slices a workflow has, the specs): read the one document `event-models/<group id>`. It holds the whole model in a fraction of the elements' size. Notes are still read from the board, where a person may have added one by hand.

`layout.py` and any check of the layout itself (overlaps, containment, the element budget) need every element: give them the full listing as a file. A filtered read is for answering and judging, never the basis for a write.

## Legend

One small legend under the board's title, two rows:

- **Event Modeling:** the loop UI → Command → Event → View, with an arrow from View back to UI, plus `⚙` processor. Four stickies and a gear, drawn exactly as in the notation.
- **Extension (not Event Modeling):** one sample each of problem, open question, assumption, `???` placeholder, action pill and status strip (and reference copy, on a board that has any), side by side, each with its name underneath.

The second row sits below the first, never beside or on it; the legend's frame holds both with a margin. Add or correct it whenever it's missing or disagrees.

## Hygiene (tooling)

- Read the live board before every edit, never a copy read earlier; add to it incrementally, and redraw only when the user asks. A board asks for each document's version on every update and delete, so a write over something a person changed since is refused: read again, and run the script again.
- **The saved model.** Every `layout.py` run also writes the region's model to the board's own database, at `event-models/<group id>`. Nothing goes to the repository. The next run starts from it instead of rebuilding the model from the elements. Before changing it, run it unchanged against the live listing: a report with nothing added, changed or removed means the board is as the model left it; anything else is a hand edit to fold into the model first. A region with no saved model (drawn before 0.32.0) is rebuilt from the elements once, and saved from then on. If the board refuses the document, carry on and say so in the report.
- **Merging regions.** `layout.py --merge a.json b.json [--region NAME]` makes one model of several (the first gives the place and the name, lanes are joined, workflows follow each other); draw it with `--retire "<old region name>"` for each region that went into it, which removes that region's drawing, and delete its saved model.
- After every edit to hand-placed elements, containers hold their contents and nothing overlaps.
- **Element budget:** a Whiteboard holds at most 3,000 elements, over all its pages. When a board passes 2,400, the next run proposes a split: a region onto its own board, `Event model: <project> · <domain>`, linked from the project board's header line.
- **Pages:** a big page is slow to move around long before the budget is reached. A region can move to a page of its own and stay on the one project board: make the page as the Whiteboard's instructions say, name it after the domain, and put its id in the model's `page`. A region a person moved to a page stays there. Splits and pages are made only with the user's agreement.
- **Format facts** (the script handles them; they matter only for what you place by hand): `x`, `y` are an element's top-left corner; the page draws a container at most about 8,000 wide, so wider frames are cut into segments of at most 6,400; a container's title stands 28 above its box; a card shows only the lines that fit in 88% of its height, at 18.9 a line in the small size, and cuts off the rest.
- **Many marks, on purpose:** the Whiteboard's own guidance asks for at most four marks per board; an event model needs the notation above, which the user asked for, so the notation wins.
- One batch of edits per step or run, inside one region.
- Unattended runs without a claim id skip the board's claim step and say so once in the report.
- A publicly shared, read-only board: say so, start a new working board seeded from it, and name the replaced board in the header line.
- A resolved note comes off the board once its decision is recorded, with any placeholder it alone needed.
- **Snapshot before any rebuild or migration:** a board keeps no earlier versions, and a person's undo doesn't reach your edits. Save the full listing of `elements` and `board/meta` to a file and send it to the user before changing anything; they can also keep a copy with *Duplicate* in the menu on the board's title.
- A region drawn under older rules is brought up to date by a **migration** (`event-model-review <domain> migrate`): snapshot first, then change only what the current notation requires, keeping ids and anything a person added by hand. A full rebuild is offered only when the user asks.
