# The project board

One artifact per project holds the event models of its domains. The board shows Event Modeling's picture ([`PATTERNS.md`](PATTERNS.md)) and, kept apart from it, the skills' extension marks ([`CHECKLIST.md`](CHECKLIST.md) → Extension).

**The model is the source of truth; the board is its picture.** Each domain's model is an outline ([`MODEL.md`](MODEL.md)): read and change the outline, never the picture. Specs, code and docs link to the model by **name**. Cards carry names in the domain's language, with fields in the specs (`PATTERNS.md` → Fields); no references to sources (no spec, file, line, symbol, doc or wiki page) and no made-up codes. Evidence belongs in the skills' reports and records.

## Finding it

Before creating anything, find the project board, in this order:

1. **A link** the user gives, or one the project keeps: in the repository's `CLAUDE.md` or `AGENTS.md`, or in the docs of a claude.ai Project (search them for `event model`). Where those notes say which of several boards counts, that one counts.
2. **Search:** have Artifact list the artifacts whose title or description holds `event model`, and those that hold the name of the domain, the project or the system. One clear match: use it. Several, or an unclear one: ask the user which one.
3. **Ask before creating:** when there are event model boards and none of them has this domain, ask whether it joins one. One board holds the models of many systems, from many repositories, so a repository that is new to it is no reason for a second board.
4. **Create:** only when there is none, or the user wants a separate one. Title it `Event model: <project>`. Then offer the user two things that let other agents find it: a line for the repository's `CLAUDE.md` or `AGENTS.md`, or for a doc of the claude.ai Project (`Event model: <link>. Before changing something it models, ask it with event-model-board-query.`), and the names of its domains and workflows in the artifact's description (`change_details`, 280 characters): a search among artifacts looks through titles and descriptions, not into pages, so without it nobody finds the board by a word such as "refund". A domain that joins later gets its name there too.

**One project, one board.** Update the one there is, shared with others or not; a second copy beside it splits the model. Where a page has taken over from a Whiteboard (`replaces:` in its outline), the page is the board.

The board carries its own state: the implementation language (used by extraction for names), the title of any board it replaces, and each workflow's **status** (the *status strip*) with every extracted step's watermark. An older board made for one domain is offered for merging into the project's; a reused one is renamed to the project.

## Kind

Chosen once, when the board is created. Read only the file of the kind in hand:

- **A page** ([`PAGE.md`](PAGE.md)), by default: the outlines, with a page that draws them and lights a card's, a spec's or a field's journey when someone points at it.
- **A Whiteboard** ([`WHITEBOARD.md`](WHITEBOARD.md)), when the user asks for one, to sketch and move cards together with others: `layout.py` draws the same model there. A board that already is a Whiteboard stays one until the user agrees to move it (`PAGE.md` → From a Whiteboard).

## One region per domain (extension)

The method draws one blueprint of a system and divides its events into swimlanes for the parts teams own (`PATTERNS.md` → Swimlanes). It has no rule for several models. **Choice made here:** in a project with several domains, each domain (bounded context) is its own **region** on the one project board, with its own timeline, labelled with the domain's name only (**Source Control**). Why:

- the user asked for one board per project, with a region per domain;
- a region is small enough to verify, and to hand to the team that owns it;
- another domain's events are treated as an outside system's are, so they reach this one through a translation, and with both ends on one board, `model.py check` can tell whether they agree.

**Where one story runs through two domains,** the method's own form serves better: one region with a swimlane for each part (Hygiene → Merging domains). Offer it when a region's story makes no sense without the other's.

Work happens in one region at a time.

## What the board must answer at a glance

A reader who didn't build the board, person or agent, must be able to answer without going through a region:

1. **Which workflows does each domain have?** → the **workflow index** and each workflow's **summary**.
2. **Which parts own which events?** → event swimlanes named after the owning part, and the part named in the workflow index.
3. **What goes to, or comes from, other domains, and do both ends agree?** → the **Landscape**.

All three are extension, kept in step with the model by both modeling skills at every Record and session end, and checked by the review. They are lines of the outline, so an agent reads them in the page's overview and in `model.py brief`; the page shows the same.

### Landscape

What crosses from one domain to another, or to and from a system without an outline here, modeled on practitioners' *systems landscape* boards: the events, under their owner's name, with who receives them, and the calls. It follows from the outlines (an event in the lane of an outside system, a processor that `calls` one, an outside `caller`), and so does every end that has no match in the other domain (`CHECKLIST.md` → Between domains). A page of several domains opens on it, drawn, and its overview starts with it as text; on a Whiteboard it is a small region drawn by hand (`WHITEBOARD.md` → What is placed by hand). A crossing that is still a placeholder is listed too, as its `???` name: an unknown crossing is exactly what a reader needs to see.

On a page the script places everything, the same way every time:

- **Boxes:** one per domain, and two kinds with nothing inside to open: an empty one, *not modeled here*, for a system without an outline on the board, most often a part of our own that comes later; and a dashed one for a *third party*, a system somebody else runs. Only `third parties:` in an outline makes a box a third party: the board never guesses it (`CHECKLIST.md` → Unexplained name). A domain's box says how many of its slices aren't built yet. The boxes stand in columns, on a picture about as wide as a screen: where it can be, whoever sends or calls stands to the left of who they reach. A box that nothing crosses to or from stands underneath.
- **People,** by name on the box of each domain they work in: whoever has a screen on its timeline, or is a `caller` there and one of its `people:`. A name that stands in `people:` alone doesn't show yet. A name is dashed until one of the slices they use there is done. The same name on two boxes is taken for the same person (`CHECKLIST.md` → Between domains). People get no boxes or arrows of their own: what crosses between the systems would be lost among them.
- **Arrows:** orange for events, from the domain that records them to the one that takes them in; blue for calls, from the caller. One for each direction and kind, with a count. An event counts once, however many slices take it in; of calls, there are as many as the end that names more of them has. The count stands where the arrow starts. Arrows run between the boxes, never across one. Left and right say only who reaches whom, not when: time is on the timelines.
- **Built or not:** an arrow is dashed until the slices at both ends are done. When only some of what it carries isn't built yet, it is solid and says how many (`3 (1 ○)`). Of a system without an outline, only our end counts.
- **What doesn't match** (`CHECKLIST.md` → Between domains) gets a red `!` on its arrow. What has no arrow is a label on the box: `! Gap` on a domain that reads another's view directly, `! Naming` on one system under two names.

### Workflow index and summaries

- **Workflow index:** for each workflow its name, one sentence on what it achieves and its owning parts, and its `status`: the furthest step reached, its state, date and watermark (`5 Identify Outputs · reviewed · 2026-12-07 · 41dfb47`). The state is one of three: *extracted* (built from specs and code, and nobody has gone through it yet), *reviewed* (extracted, and the user went through it in the workshop) or *agreed* (made with the user in the workshop; it has a watermark only when code was read for it). The step's number comes first: the checks read it to know which rules apply yet. When some steps differ from the furthest one, add them after it (`; 3 The Story Board · extracted`).
- **Summary** (the *summary card*): three to five lines: what starts the workflow, what it produces, which parts own its events, and which domains or outside systems it hands off to or hears from. Writing it is the check that the workflow was understood: a workflow whose summary can't be written in those lines isn't finished.

## The picture

A region holds the domain's title, its workflow index, findings about the domain as a whole, and then the model, top to bottom:

1. the **blueprint**: wireframes and processors on top, commands and views in the middle, events at the bottom, along a time axis;
2. the **findings**, in a band under the events, each under the slice it concerns;
3. the **specs**, in a band under the findings, side by side under the slice they specify.

**One timeline per region**, however long [WEM: The Model That Works]: the region's workflows follow each other on one time axis, in the order the story goes, each a stretch of the timeline with its name above it and a thin line where the next one starts. A workflow that continues another's story (build a widget, then rate it) is simply the next stretch.

A Whiteboard can also draw a block per workflow, when the user asks for it (`WHITEBOARD.md` → A block per workflow).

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

### Specs (the method's Given/When/Then)

Under the slice they specify, at its first appearance, side by side across the columns the slice spans (wrapping into rows when there are more): each labelled *command side* (state change) or *query side* (state view) with its title, then:

- **command side:** *given* the events before (orange stickies, or *no events*), *when* the command (a blue sticky), *then* the events stored (orange stickies);
- **query side:** *given* the events (orange stickies), *then* the view (a green sticky);
- **automation:** *given* the to-do list view (green), *when* the command (blue), *then* the events (orange). Its to-do list has a query side of its own: an event puts a row on it, and each outcome of the command, failures included, takes the row off [CS].

Each sticky carries its name and its fields with example values, one per line; this is where the fields live and where the completeness check is read.

Two ways of writing a *then* without events are ours (the method says a scenario can show that a command can't succeed, not how to write it; a named error in *then* is practitioners' habit):

- **refused:** the command can't succeed: *then* reads `refused: <why, in business terms>`, and the *given* holds the event that makes it so;
- **nothing happens:** the system deliberately does nothing: *then* reads *no events* (command side, automation) or *unchanged* (query side). A row that an event takes off a view is a change: *then* holds the view, with *none* for its fields (`{only none}`).

### What stays a modeling choice

Where a card sits is worked out from the model, on every kind of board; nobody places one by hand, and placement is not something a review judges. What stays yours:

- **Workflows:** which workflows the domain has, and which slices belong to each.
- **One moment per story beat.** A step appears on the timeline once, and again only when the story genuinely returns to it after something else the reader must see. A variant of a step (a retry, a larger input, a reopen with other history: a different *given*) is a spec, never another moment. A retry is a moment only when the story continues differently after it.
- **Time order.** Every element comes after what it depends on, so no arrow can point back in time [WEM: 2].
- **Lanes:** which people, parts and outside systems exist, in what order.

## Notation

**The method's building blocks:**

| Element | On the board | Color | Source |
|---|---|---|---|
| Trigger: screen | small white wireframe with its title, or a screenshot of the running system at wireframe size | black outline | [CS] |
| Trigger: outside caller | white box with the caller's name and the route it calls, in a swimlane of its own | - | [CS] |
| Command | note with its name | blue `#74C0FC` | [CS], [WEM: 4] |
| Event | note with its name | orange `#FFA94D` | [CS] |
| View | note with its name | green `#8CE99A` | [CS] |
| Processor | `⚙` and its name; `calls <system>` under it when its command goes to an outside system | black outline | [WEM: Wireframes, Automation], [CS] |
| Swimlane | band named after the people, system or part it holds | - | [WEM: 3.1, 6] |
| Slice | its name over a bar as wide as its columns | - | [CS], [WEM: 3.1] |
| Spec | under its slice: *command side* or *query side* and a title, then *given* / *when* / *then* labels with their stickies | - | [WEM: 7] |

**Extension marks** (not Event Modeling; each kept for the reason given, and kept off the method's elements). Where practitioners have the same thing, it's from Martin Dilger's cheat sheet (`SMELLS.md` → Sources):

| Mark | On the board | Kept because |
|---|---|---|
| Screen action | cyan pill inside its wireframe, labelled with the action (`Create connector`) | Identify Inputs links user actions to commands [WEM: 4]; the pill is our way of showing the action, the link itself is the method's |
| Slice status | under a slice's name: `○ planned`, `◐ in progress` or `● done` | the board is also where the team sees what is built; a slice is the unit of work [CS], so its state belongs with it (practitioners put a status chip there too) |
| Problem | pink note `! <Type>: <one sentence>` in the findings (type: `Drift`, `Gap`, `Smell` or `Naming`), e.g. `! Drift: archiving a repository doesn't withdraw its widgets` | extraction must show where spec and code disagree (drift) or the sources fall short (gap), without changing the model to hide it |
| Open question | yellow note `? <question>` in the findings | business decisions stay with the user; the board shows what is undecided (practitioners' *hotspot*) |
| Assumption | lavender note `Assumed: …` in the findings | the workshop may proceed on a provisional answer only if it's visible |
| Placeholder | grey card `??? <name in business terms>` on the timeline, where it happens or belongs: something that happens in the code with no event class (`CHECKLIST.md` → As-is fact without a class), a fact a source asks for and the code lacks, a view the code keeps with no name of its own, or a trigger nobody is known to pull | such a fact needs its moment in the story to be discussed; it's never drawn like a method element |
| Accepted smell | light-grey note `Accepted: <element> · <smell> · <reason>` in the findings (only when the project has no workshop log) | a smell the user called intentional must not be raised again on every run |
| Landscape | boxes with the names of their people, and arrows, on a view of their own, never on a timeline (Landscape, above) | the method draws one system; with several on one board, a reader needs to see how they talk to each other and who works where |
| Slice map | the slices of one timeline in rows, with the names of their cards, in the timeline's place and only after *Fit* (`PAGE.md` → What a reader gets) | a long timeline doesn't fit a screen at a size one can read; the timeline itself stays one line from left to right |
| Focus | only what is picked, in the timeline's place and only while *Focus* is pressed (`PAGE.md` → What a reader gets): the lanes are cut where slices are left out, with *5 slices hidden* over it, *1 of 3 cards* stands under a slice's name, and a line over the board says what is drawn | a journey often runs over several workflows, with a lot in between that has nothing to do with it; the marks keep anyone from taking a part for the whole |
| Part lane from code | event swimlane titled `<part> (from code)` | in an as-is model the code's module boundaries are evidence; showing them from step 1 makes ownership visible before Apply Conway's Law confirms it |

The workflow's status and summary are extension too (What the board must answer), and so are reference copies, which only a Whiteboard drawn in blocks has.

**Every mark looks different from every other,** and no other marks or colors appear. Drift status is not marked on cards: it goes in the report, and a deviation the user must settle becomes a problem note.

## Findings

Problems, open questions and assumptions sit in the **findings** band, right under the blueprint, under the slice they concern (before slices exist, under the event or screen), never in the blueprint; one about the domain as a whole sits under the workflow index. Each note is one sentence of at most 15 words, in business terms, about the business decision or the discrepancy, never about the mechanism. Related notes on one element become one.

Each kind has a fill of its own and a fixed start to its text:

| Note | Fill | Text starts with |
|---|---|---|
| Problem | `#F783AC` | `! Drift:`, `! Gap:`, `! Smell:` or `! Naming:` |
| Open question | `#FFE066` | `? ` |
| Assumption | `#D0BFFF` | `Assumed:` |
| Accepted smell | `#DEE2E6` | `Accepted:` |

A `???` placeholder (`#ADB5BD`) is a card in the blueprint, not a note; it is listed here because a reader looking for what is unsettled wants it too.

**What people add themselves** is theirs: comments on a page, sticky notes and votes on a Whiteboard. Read them when a session starts and when asked what is open, and carry what they settle or ask into the model as a decision or an open question. Leave the originals for the person to remove.

## Hygiene

- Read the live board before every edit, never a copy read earlier; add to it incrementally, and redraw only when the user asks. A write over something changed since is refused: read again, and make the change on that.
- One batch of changes per step or run, inside one region.
- The model is kept with the board (a page's files, a Whiteboard's own database). Nothing goes to the repository unless the user asks for a copy there.
- A resolved note comes off the board once its decision is recorded, with any placeholder it alone needed: the save takes `--remove` for each (`MODEL.md` → The save gate).
- **Merging domains:** `layout.py --merge a.md b.md [--region NAME]` prints one model of several (lanes are joined, workflows follow each other); `model.py convert` turns it into an outline. On a page, the merged domains then come off (`PAGE.md` → Taking a domain off).
- A publicly shared, read-only board: say so, start a new working board seeded from it, and name the replaced board in the new one.
- **Before a migration,** send the user a copy of the board as it was: the outlines, and on a Whiteboard its listing (`WHITEBOARD.md` → Hygiene).
