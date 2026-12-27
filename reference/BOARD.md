# The project board

One artifact per project holds the event models of its domains. The board shows Event Modeling's picture ([`PATTERNS.md`](PATTERNS.md)) and, kept apart from it, the skills' extension marks ([`CHECKLIST.md`](CHECKLIST.md) → Extension). How it is drawn, and what each mark means, is in [`PICTURE.md`](PICTURE.md).

**The model is the source of truth; the board is its picture.** Each domain's model is an outline ([`MODEL.md`](MODEL.md)): read and change the outline, never the picture. Specs, code and docs link to the model by **name**. Cards carry names in the domain's language, with fields in the specs (`PATTERNS.md` → Fields); no references to sources (no spec, file, line, symbol, doc or wiki page) and no made-up codes. Evidence belongs in the skills' reports and records.

## Finding it

Before creating anything, find the project board, in this order:

1. **A link** the user gives, or one the project keeps: in the repository's `CLAUDE.md` or `AGENTS.md`, or in the docs of a claude.ai Project (search them for `event model`). Where those notes say which of several boards counts, that one counts.
2. **Search:** have Artifact list the artifacts whose title or description holds `event model`, and those that hold the name of the domain, the project or the system. One clear match: use it. Several, or an unclear one: ask the user which one.
3. **Ask before creating:** when there are event model boards and none of them has this domain, ask whether it joins one. One board holds the models of many systems, from many repositories, so a repository that is new to it is no reason for a second board.
4. **Create:** only when there is none, or the user wants a separate one. `PAGE.md` → Making it says how, and what else there is to do then.

**One project, one board.** Update the one there is, shared with others or not; a second copy beside it splits the model. Where a page has taken over from a Whiteboard (`replaces:` in its outline), the page is the board.

The board carries its own state: the implementation language (used by extraction for names), the title of any board it replaces, and each workflow's **status** (the *status strip*) with every extracted step's watermark. An older board made for one domain is offered for merging into the project's; a reused one is renamed to the project.

## Kind

Chosen once, when the board is created. A page needs its file only to be made or brought up to date, a Whiteboard for every change:

- **A page** ([`PAGE.md`](PAGE.md)), by default: the outlines, with a page that draws them and lights a card's, a spec's or a field's journey when someone points at it.
- **A Whiteboard** ([`WHITEBOARD.md`](WHITEBOARD.md)), when the user asks for one, to sketch and move cards together with others: `layout.py` draws the same model there. A board that already is a Whiteboard stays one until the user agrees to move it (`PAGE.md` → From a Whiteboard).

## What the board must answer at a glance

A reader who didn't build the board, person or agent, must be able to answer without going through a region:

1. **Which workflows does each domain have?** → the **workflow index** and each workflow's **summary**.
2. **Which parts own which events?** → event swimlanes named after the owning part, and the part named in the workflow index.
3. **What goes to, or comes from, other domains, and do both ends agree?** → the **Landscape**.

All three are extension, kept in step with the model by both modeling skills at every Record and session end, and checked by the review. They are lines of the outline, so an agent reads them in the page's overview and in `model.py brief`; the page shows the same.

### Workflow index and summaries

- **Workflow index:** for each workflow its name, one sentence on what it achieves and its owning parts, and its `status`: the furthest step reached, its state, date and watermark (`5 Identify Outputs · reviewed · 2026-12-07 · 41dfb47`). The state is one of three: *extracted* (built from specs and code, and nobody has gone through it yet), *reviewed* (extracted, and the user went through it in the workshop) or *agreed* (made with the user in the workshop; it has a watermark only when code was read for it). The step's number comes first: the checks read it to know which rules apply yet. When some steps differ from the furthest one, add them after it (`; 3 The Story Board · extracted`).
- **Summary** (the *summary card*): three to five lines: what starts the workflow, what it produces, which parts own its events, and which domains or outside systems it hands off to or hears from. Writing it is the check that the workflow was understood: a workflow whose summary can't be written in those lines isn't finished.

## What a workflow is

A **distinct process with its own outcome**, named in business terms; not an entry point, a screen or a trigger. Every skill cuts a domain the same way:

- triggers that converge on the same command are inputs of one slice in one workflow;
- the success and failure outcomes of one process belong to its workflow; a failure path that continues is told after the main story, in the same workflow;
- a candidate that is no process of its own beside another (`CHECKLIST.md` → Split workflow) is part of that one.

The method speaks of workflows and adds an alternative one when it matters [WEM: 3.1]; naming each stretch of the timeline is ours, and the same thing as practitioners' *chapters*.

## What stays a modeling choice

Where a card sits is worked out from the model, on every kind of board; nobody places one by hand, and placement is not something a review judges. What stays yours:

- **Workflows:** which workflows the domain has, and which slices belong to each.
- **One moment per story beat.** A step appears on the timeline once, and again only when the story genuinely returns to it after something else the reader must see. A variant of a step (a retry, a larger input, a reopen with other history: a different *given*) is a spec, never another moment. A retry is a moment only when the story continues differently after it.
- **Time order.** Every element comes after what it depends on, so no arrow can point back in time [WEM: 2].
- **Lanes:** which people, parts and outside systems exist, in what order.

## Scenarios

**Alternative outcomes are scenarios, not columns** [WEM: The Model That Works, Commands]. The timeline shows one telling of the story: the events that telling records. An outcome a command has only under some condition (`ReminderSkipped`, a failure) is the *then* of its own scenario in that command's specs, beside the other scenarios of the slice; it is never a stacked row or an extra timeline column. It gets a column only when the story continues differently after it, which shows as something reading it: a view, a processor or another domain. Until the slice has specs (before Elaborate Scenarios), such an event stays in its command's row after the main path's events, so nothing found is lost; when the specs are written it moves into its scenario. On an as-is board an outcome with a `~` follows the same rule: it stands in its scenario's *then*, with its `! Gap:` note. Leaving the timeline doesn't answer who needs the fact: one that nothing reads is still **No destination**.

Two ways of writing a *then* without events are ours (the method says a scenario can show that a command can't succeed, not how to write it; a named error in *then* is practitioners' habit):

- **refused:** the command can't succeed: *then* reads `refused: <why, in business terms>`, and the *given* holds the event that makes it so;
- **nothing happens:** the system deliberately does nothing: *then* reads *no events* (command side, automation) or *unchanged* (query side). A row that an event takes off a view is a change: *then* holds the view, with *none* for its fields (`{only none}`).

## Findings

Problems, open questions and assumptions sit in the **findings** band, right under the blueprint, under the slice they concern (before slices exist, under the event or screen), never in the blueprint; one about the domain as a whole sits under the workflow index. Each note is one sentence of at most 15 words, in business terms, about the business decision or the discrepancy, never about the mechanism. Related notes on one element become one.

Each kind has a fill of its own and a fixed start to its text:

| Note | Fill | Text starts with |
|---|---|---|
| Problem | `#F783AC` | `! Drift:`, `! Gap:`, `! Smell:` or `! Naming:` |
| Open question | `#FFE066` | `? ` |
| Assumption | `#D0BFFF` | `Assumed:` |
| Accepted smell | `#DEE2E6` | `Accepted:` |

A `???` placeholder is a card in the blueprint, in the colour of its kind, not a note; it is listed here because a reader looking for what is unsettled wants it too.

**What people add themselves** is theirs: comments on a page, sticky notes and votes on a Whiteboard. Read them when a session starts and when asked what is open, and carry what they settle or ask into the model as a decision or an open question. Leave the originals for the person to remove. Reply in a thread or resolve it only when the user asks.

## Hygiene

- Read the live board before every edit, never a copy read earlier; add to it incrementally, and redraw only when the user asks. A write over something changed since is refused: read again, and make the change on that.
- One batch of changes per step or run, inside one region.
- The model is kept with the board (a page's files, a Whiteboard's own database). Nothing goes to the repository unless the user asks for a copy there.
- A resolved note comes off the board once its decision is recorded, with any placeholder it alone needed: the save takes `--remove` for each (`GATE.md` → The save gate).
- **Where one story runs through two domains,** the method's own form serves better: one region with a swimlane for each part (`PAGE.md` → Merging domains). Offer it when a region's story makes no sense without the other's, or its rules keep resting on the other's events.
- A publicly shared, read-only board: say so, start a new working board seeded from it, and name the replaced board in the new one.
- **Before a migration,** send the user a copy of the board as it was: the outlines, and on a Whiteboard its listing (`WHITEBOARD.md` → Hygiene).
