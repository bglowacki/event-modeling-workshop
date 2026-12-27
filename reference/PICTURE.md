# How a board is drawn

The method's picture, and what this plugin adds to it. A page draws all of this by itself from the outlines. On a Whiteboard `layout.py` does, but for what is placed by hand (`WHITEBOARD.md` → What is placed by hand).

## One region per domain (extension)

The method draws one blueprint of a system and divides its events into swimlanes for the parts teams own (`PATTERNS.md` → Swimlanes). It has no rule for several models. **Choice made here:** in a project with several domains, each domain (bounded context) is its own **region** on the one project board, with its own timeline, labelled with the domain's name only (**Permits**). Why:

- the user asked for one board per project, with a region per domain;
- a region is small enough to verify, and to hand to the team that owns it;
- with both ends of what crosses on one board, `model.py check` can tell whether they agree.

**What stays as the method has it:** domains of ours are parts of one system, and so swimlanes of one blueprint. Another domain's events stand in a lane of their own at the bottom, feed our views, and may be a *given* of our rules like any event that happened before. Only what a third party says has to be taken in first, by a translation. Between two systems of ours that are to stay apart one can do the same, but that is a choice and no rule. A processor that calls another domain has its command there; what we ask a third party for is a command here. When one story runs through two regions, one region with a swimlane for each part serves better (`BOARD.md` → Hygiene).

Work happens in one region at a time.

## The picture

A region holds the domain's title, its workflow index, findings about the domain as a whole, and then the model, top to bottom:

1. the **blueprint**: wireframes and processors on top, commands and views in the middle, events at the bottom, along a time axis;
2. the **findings**, in a band under the events, each under the slice it concerns;
3. the **specs**, in a band under the findings, side by side under the slice they specify.

**One timeline per region**, however long [WEM: The Model That Works]: the region's workflows follow each other on one time axis, in the order the story goes, each a stretch of the timeline with its name above it and a thin line where the next one starts. A workflow that continues another's story (borrow a book, then rate it) is simply the next stretch.

A Whiteboard can also draw a block per workflow, when the user asks for it (`WHITEBOARD.md` → A block per workflow).

### Blueprint (the method)

- **Time runs left to right**, as one story without branches, along a drawn time axis. Every card has its own place in time: each event its own column, in the order it is recorded.
- **Alternative outcomes** are scenarios, and have a column only when something reads them (`BOARD.md` → Scenarios).
- **Top, above the time axis:** the wireframes, small sketches with their title, the few fields that matter to the step and their actions as cyan pills, in swimlanes for the people (or systems) using them; and the processors (`⚙`).
- **Middle:** commands and views, between their triggers and their events.
- **Bottom:** the events. Before Apply Conway's Law, in one swimlane for the domain; after it, one swimlane per autonomous part a team owns. Below them, a swimlane per other domain or outside system whose events this one reads, named after it.
- **Connections** follow the patterns (`PATTERNS.md` → The four patterns): trigger → command → event; event → view → screen or ⚙ → command. An outside event goes into a view of ours, and from there to a screen, or through ⚙ and a command into an event of ours.
- **Slices:** each pattern instance is a vertical slice, named in business terms, its name over a bar as wide as the slice: one moment for a command or a view, two or three for an automation or a translation (the outside event, the to-do list, the command with its events), whose to-do list may also have a slice of its own. A later use of the same command or view within the workflow is that slice repeated, under the same name [WEM: Flat Cost Curve].
- **Cards carry names only** on the blueprint; the fields are in the specs (`PATTERNS.md` → Fields).

### Specs (the method's Given/When/Then)

Under the slice they specify, at its first appearance, side by side across the columns the slice spans (wrapping into rows when there are more): each labelled *command side* (state change) or *query side* (state view) with its title, then:

- **command side:** *given* the events before (orange stickies, or *no events*), *when* the command (a blue sticky), *then* the events stored (orange stickies);
- **query side:** *given* the events (orange stickies), *then* the view (a green sticky);
- **automation:** *given* the to-do list view (green), *when* the command (blue), *then* the events (orange). Its to-do list has a query side of its own: an event puts a row on it, and each outcome of the command, failures included, takes the row off [CS].

Each sticky carries its name and its fields with example values, one per line; this is where the fields live and where the completeness check is read.

A *then* without events reads `refused: …`, *no events* or *unchanged* (`BOARD.md` → Scenarios).

## Landscape (extension)

What crosses from one domain to another, or to and from a system without an outline here, modeled on practitioners' *systems landscape* boards: the events, under their owner's name, with who receives them, and the calls. It follows from the outlines (an event in the lane of an outside system, a processor that `calls` one, an outside `caller`), and so does every end that has no match in the other domain (`GATE.md` → Between domains). A page of several domains opens on it, drawn, and its overview starts with it as text; on a Whiteboard it is a small region drawn by hand (`WHITEBOARD.md` → What is placed by hand). A crossing that is still a placeholder is listed too, as its `???` name: an unknown crossing is exactly what a reader needs to see.

On a page the script places everything, the same way every time:

- **Boxes:** one per domain, and two kinds with nothing inside to open: an empty one, *not modeled here*, for a system without an outline on the board, most often a part of our own that comes later; and a dashed one for a *third party*, a system somebody else runs. Only `third parties:` in an outline makes a box a third party: the board never guesses it (`CHECKLIST.md` → Unexplained name). A domain's box says how many of its slices aren't built yet. The boxes stand in columns, on a picture about as wide as a screen: where it can be, whoever sends or calls stands to the left of who they reach. A box that nothing crosses to or from stands underneath.
- **People,** by name on the box of each domain they work in: whoever has a screen on its timeline, or is a `caller` there and one of its `people:`. A name that stands in `people:` alone doesn't show yet. A name is dashed until one of the slices they use there is done. The same name on two boxes is taken for the same person (`CHECKLIST.md` → Between domains). People get no boxes or arrows of their own: what crosses between the systems would be lost among them.
- **Arrows:** orange for events, from the domain that records them to the one that takes them in; blue for calls, from the caller. One for each direction and kind, with a count. An event counts once, however many slices take it in; of calls, there are as many as the end that names more of them has. The count stands where the arrow starts. Arrows run between the boxes, never across one. Left and right say only who reaches whom, not when: time is on the timelines.
- **Built or not:** an arrow is dashed until the slices at both ends are done. When only some of what it carries isn't built yet, it is solid and says how many (`3 (1 ○)`). Of a system without an outline, only our end counts.
- **What doesn't match** (`GATE.md` → Between domains) gets a red `!` on its arrow. What has no arrow is a label on the box: `! Gap` on a domain that reads another's view directly, `! Naming` on one system under two names.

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
| Screen action | cyan pill inside its wireframe, labelled with the action (`Send request`) | Identify Inputs links user actions to commands [WEM: 4]; the pill is our way of showing the action, the link itself is the method's |
| Slice status | under a slice's name: `○ planned`, `◐ in progress` or `● done` | the board is also where the team sees what is built; a slice is the unit of work [CS], so its state belongs with it (practitioners put a status chip there too) |
| Problem | pink note `! <Type>: <one sentence>` in the findings (type: `Drift`, `Gap`, `Smell` or `Naming`), e.g. `! Drift: closing an account doesn't cancel its cards` | extraction must show where spec and code disagree (drift) or the sources fall short (gap), without changing the model to hide it |
| Open question | yellow note `? <question>` in the findings | business decisions stay with the user; the board shows what is undecided (practitioners' *hotspot*) |
| Assumption | lavender note `Assumed: …` in the findings | the workshop may proceed on a provisional answer only if it's visible |
| Placeholder | card `??? <name in business terms>` in the colour of its kind, on a page with a dashed line round it, on the timeline, where it happens or belongs ([`OUTLINE.md`](OUTLINE.md) says what for) | what is open needs its moment in the story to be discussed; in a colour of its own, a whole chain would look broken |
| Built without a name | card in the colour of its kind, with *not named in code* under its name on a page and `~` before it on a Whiteboard | whoever looks for the name in the code finds nothing, and should know why |
| Accepted smell | light-grey note `Accepted: <element> · <smell> · <reason>` in the findings (only when the project has no workshop log) | a smell the user called intentional must not be raised again on every run |
| Landscape | boxes with the names of their people, and arrows, on a view of their own, never on a timeline (Landscape, above) | the method draws one system; with several on one board, a reader needs to see how they talk to each other and who works where |
| Slice map | the slices of one timeline in rows, with the names of their cards, in the timeline's place and only after *Fit* (`READER.md` → What a reader gets) | a long timeline doesn't fit a screen at a size one can read; the timeline itself stays one line from left to right |
| Focus | only what is picked, in the timeline's place and only while *Focus* is pressed (`READER.md` → What a reader gets): the lanes are cut where slices are left out, with *5 slices hidden* over it, *1 of 3 cards* stands under a slice's name, and a line over the board says what is drawn. A journey through several domains is one picture, with a swimlane for each domain's events and its name over each of its parts | a journey often runs over several workflows, with a lot in between that has nothing to do with it; the marks keep anyone from taking a part for the whole. The method draws one blueprint of a system: this is the one place where several domains stand on one line of time |
| Sign of *Try it* | a small dark label, *Click here*, on what to press, only while somebody tries out what one can do on a page; the words for it stand under the board (`READER.md` → What a reader gets) | it says something of the page and nothing of the model, so it goes as soon as it is done |
| Part lane from code | event swimlane titled `<part> (from code)` | in an as-is model the code's module boundaries are evidence; showing them from step 1 makes ownership visible before Apply Conway's Law confirms it |

The workflow's status and summary are extension too (`BOARD.md` → What the board must answer), and so are reference copies, which only a Whiteboard drawn in blocks has.

**Every mark looks different from every other,** and no other marks or colors appear. Drift status is not marked on cards: it goes in the report, and a deviation the user must settle becomes a problem note.
