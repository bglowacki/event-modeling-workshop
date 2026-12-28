# Event Modeling Workshop

The vocabulary of this plugin's skills: how an Event Modeling workshop is run, recorded and drawn, and how an as-is model is extracted from specs and code.

## Process

**Workshop**:
The whole collaborative effort of modeling one system, from Setup to code, spread over many sessions.
_Avoid_: project, course

**Session**:
One sitting of the workshop, normally covering one step, opened and closed by the session protocol.
_Avoid_: module, lesson

**Step**:
One step of the workshop: Setup, Event Modeling's seven steps (Brainstorming, The Plot, The Story Board, Identify Inputs, Identify Outputs, Apply Conway's Law, Elaborate Scenarios), then Model → code; finished only when its completion criterion is met.
_Avoid_: phase, module

**First pass**:
One small workflow taken through Event Modeling's seven steps in one session, so that a new domain has something whole on the board early. What it leaves out stands there as a question.
_Avoid_: draft, quick mode

**Completion criterion**:
The checkable "done when" condition that closes a step.
_Avoid_: goal, exit condition

**Roadmap**:
The ordered list of steps, with a session estimate derived from the scope, shown at Setup.
_Avoid_: curriculum, plan

**Lens**:
One angle on a step's coverage (what goes right, what goes wrong, validation, what matters to the business…), worked as one round of coaching questions with an expected range taken from the coach's private draft.
_Avoid_: exercise brief, big ask, minimum count

**Collaboration mode**:
Who drafts and who critiques: Coach, Pair or Scribe.
_Avoid_: style, role

## Decisions and questions

**Open question**:
A business question that needs the user's (or someone else's) answer, logged with the session it was raised in.
_Avoid_: hotspot, TODO

**Assumption**:
A provisional answer to a blocking open question, used to keep modeling, marked on the board and in the log until the user confirms or rejects it. Never made for an ADR-worthy decision.
_Avoid_: guess, placeholder, provisional decision

**Decision**:
An answer the user has confirmed; recorded in the log, or as an ADR when it is hard to reverse, surprising and a real trade-off.
_Avoid_: rule, agreement

**Reversal**:
A new decision that contradicts a recorded one; it must name the decision it replaces and be followed by a knock-on check.
_Avoid_: change, update

**Knock-on check**:
After a reversal, finding every event, view and GWT spec that depended on the old decision, and fixing each one.
_Avoid_: impact analysis

## Model and record

**Project board**:
The single artifact holding a project's whole event model (a page, or a Whiteboard when the user wants one), found by its title and carrying its own state; drawn from the outlines, never worked on as a picture.
_Avoid_: diagram, canvas file, per-domain board

**Swimlane**:
A band on the timeline named after who or what it holds: people (or systems) using the wireframes at the top, and, after Apply Conway's Law, the autonomous parts teams own among the events, plus other domains' and outside systems' events; never named after a kind of card.
_Avoid_: row, lane type

**Region**:
One domain's part of the project board, labelled with the domain name alone (**Permits**), with its own timeline; shared by the workshop and extraction. Splitting a project this way is our choice (extension): the method draws one blueprint of a system.
_Avoid_: section, area, sub-board

**Notation**:
The fixed look of every mark on the board, defined once in `reference/PICTURE.md` → Notation: the method's building blocks in Event Modeling's colors, and, kept apart, the extension marks.
_Avoid_: color scheme, style

**Legend**:
On a Whiteboard, the one key under its title showing every mark in the notation, method marks and extension marks under separate headings. A page draws a key of its own under each timeline (`reference/READER.md` → What a reader gets).
_Avoid_: key, caption

**Problem**:
A finding that says something is wrong or missing: a pink `!` note starting with its type: Drift, Gap, Smell or Naming.
_Avoid_: hotspot, flag, warning

**Finding**:
One note about the model that needs someone's attention: a problem, an open question or an assumption, written in the model's terms, one sentence long. An extraction's findings rest on evidence, listed in its report.
_Avoid_: issue, todo, comment

**Findings**:
The band between the blueprint and the specs where the findings sit, each under the slice it concerns; never in the blueprint.
_Avoid_: notes area, anchoring, pinning

**People's note**:
A comment, or on a Whiteboard a sticky note or a vote, that a person put on the board themselves. Read at the start of a session and when asked what is open; never moved or removed by a skill.
_Avoid_: finding

**Placeholder**:
A `???` card at the moment in the story where nobody knows yet what belongs there, so it can be discussed. Its colour says what it is, as every card's does; the `???` and a dashed line say that it isn't settled.
_Avoid_: stub, ghost card

**Unnamed card**:
A card with a `~` before its name: the code does it, and has no such name for it. Nothing about it is open.
_Avoid_: placeholder

**Status strip**:
The workflow index: for each workflow its purpose and its `status`, the furthest step it reached, *extracted*, *reviewed* or *agreed*, with the date and the watermark (extension, for extraction's review gate). A line of the outline; a Whiteboard draws it above the region.
_Avoid_: progress bar, dashboard

**Review gate**:
The rule that extracting a step starts only after the step before it was reviewed, or made, in the workshop, unless the user skips it.
_Avoid_: checkpoint, approval

**Save gate**:
What a changed outline has to get through before `model.py save` writes anything: every line comes through, every name leads somewhere and means one thing, every slice it brings holds what its pattern needs, and whatever is gone was named (`reference/GATE.md` → The save gate). The outline from before and the changed one are compared, so only what the change did counts. In Claude Code and Cowork a hook asks before every publish whether an outline has been through it.
_Avoid_: validation, lint, gate alone (the review gate is another one)

**Opened folder**:
Where one edit of a board is made: its files as they came from the artifact, under their own names, with a copy of how they were and the version they came with. `model.py open` makes it, `model.py save <folder>` takes all that changed there or nothing, and when the board has changed meanwhile, opening its newer files into the same folder puts the edit on them (`reference/MODEL.md` → Changing it).
_Avoid_: workspace, checkout, working copy, transaction

**Template**:
What a slice of one pattern holds, with a `<<blank>>` for each thing to fill in (`reference/TEMPLATES.md`). `model.py template <pattern>` prints it, and the save gate stops for a blank that is left.
_Avoid_: contract (what a slice shares with its neighbours), schema, form

**Fingerprint**:
A short code worked out from an outline's text, which every save leaves in the page's overview. An outline with another one was changed without a save, so nothing has checked that change; the page calls it *unchecked* (`reference/GATE.md` → A change past the gate). It says that something changed, not what or by whom.
_Avoid_: checksum, hash, signature, version

**Address**:
What stands after the `#` in the URL of a page: where on the board to go. It is made of names (the domain, what the thing is and its own name, the slice it stands in), so it goes on leading there while the board changes around it (`reference/READER.md` → Addresses).
_Avoid_: anchor, permalink, deep link, id

**Former name**:
What something on the board was called before. `rename` and `save` keep it in the outline's Log, so that an old link, and whoever still uses that name, gets to the thing as it is called now.
_Avoid_: alias, synonym

**Landscape**:
What crosses between domains, and to and from systems without an outline on the board: the events, under their owner's name, the calls, and every end without a match. It follows from the outlines. A page of several domains opens on it, drawn as a box for each domain, with its people, each system that is *not modeled here* and each third party, with arrows between them, and the page's overview starts with it as text; on a Whiteboard it is a small region at the top.
_Avoid_: context map (when meaning this), overview diagram

**Third party**:
A system somebody else runs (GitHub, a mail provider), named as such in an outline's `third parties:`. We know only what crosses to it and from it. A part of our own system is never one, modeled or not.
_Avoid_: external system, outside system (that is any system but the domain in hand, our own ones too)

**Not modeled here**:
What the Landscape says of a name that is no domain on the board, no part of one and no third party: most often a part of our own system that has no outline yet. Once a domain of that name joins the board, the name means that domain.
_Avoid_: unknown system, missing domain

**Arrow** (on the Landscape):
All the events, or all the calls, that go from one box to another, with their count. An event goes from the domain that records it to the one that takes it in; a call from the one that makes it.
_Avoid_: edge, link, relationship, dependency

**Person** (on the Landscape):
Whoever has a screen on a domain's timeline, by the name of their swimlane, or is a `caller` there and one of its `people:`, such as an operator with a script. The same name in several domains means the same person.
_Avoid_: actor, persona, user

**Slice map**:
What *Fit* shows on a page when a timeline is too long to be read as a whole: its slices in rows, each with the names of its cards, what isn't built and what is open. Ours, like the Landscape: the timeline is the model.
_Avoid_: overview (that is the text for agents), storyboard, board

**Focus**:
A switch on a page. While it is on, only what is picked is drawn, a journey for example, without the slices, lanes and cards that have nothing to do with it, and with marks that say what is left out. A journey through several domains is one picture then, with all of these domains on it. Ours, like the slice map: the timeline is the model.
_Avoid_: filter, zoom, highlight (without Focus, what is picked is lit and the rest fades), the keyboard's focus

**Journey**:
What led to a card and what follows from it, up to the screens where people see the outcome or decide. A page lights it when someone points at the card, and walks through it with `←` and `→`, on into every domain that an arrow of the Landscape leads to. The Contents name each one once, after the slice it starts with: a person acting on a screen, or something that nothing on the board led to, such as an outside event.
_Avoid_: flow, path, trace

**Contents**:
The list beside a page's board: its workflows with their slices, its journeys by who starts them, and its specs by slice, for every domain. A row leads to its place on the timeline.
_Avoid_: index, outline, menu, navigation

**Try it**:
The list of what one can do on a page, a tab of the Contents: each thing with an example that the page picks from the outlines of the board one has open. One does it oneself, as the words under the board say, or lets the page do all of it (*Play all*).
_Avoid_: tour (that is one somebody has written, but for the address `#tour`), tutorial, onboarding, help

**Tour**:
A few stops about one system, written for its board: each an address, and what to say there. It is no part of the model. The page keeps it and shows it above *Try it*; in the folder of an edit it stands in `tours.md` (`reference/PAGE.md` → A tour).
_Avoid_: walk (that goes along a journey), presentation, walkthrough, demo

**End without a match**:
One end of something that crosses, which the outline at the other end doesn't confirm: an event nobody sends, a call nobody takes, a view read directly (`reference/GATE.md` → Between domains). Either one outline is wrong, or the systems really don't fit.
_Avoid_: broken link, mismatch, dangling reference

**Summary card**:
The summary of a workflow in 3-5 lines: what starts it, what it produces, who owns its events, whom it talks to. A Whiteboard shows it as a white card beside its row of the index.
_Avoid_: description, abstract

**Outline**:
The Markdown file that is one domain's model (`reference/OUTLINE.md`): what agents read and change, and what every kind of board is drawn from.
_Avoid_: export, model.json, notes

**Brief**:
What `model.py brief` says about a domain in about a page: each slice in a line with its status, what crosses the edge, what is open, what changed last.
_Avoid_: summary (a workflow's three to five lines), report

**Overview**:
What a page tells agents, as text hidden from people at the top of its `index.html`: the Landscape, then every domain, each slice in a line with its status, what crosses its edge, what is open and what changed last, and the fingerprint of its outline. Made from the outlines at every save.
_Avoid_: index, board.md, README, metadata

**Layout script**:
`reference/layout.py`: computes every position of a region on a Whiteboard from its outline, checks the model, and gives the writes needed to bring the live board to it.
_Avoid_: hand placement, re-fit

**Saved model**:
On a Whiteboard, the region's model as `layout.py` last drew it, kept in the board's own database at `event-models/<group id>`; `model.py` turns it into the outline. Never a file in the repository. A region without one is **read back**: its model is worked out from what is drawn.
_Avoid_: export, backup

**Hand edit**:
What a person changed on a Whiteboard since the script last drew it: a card renamed, added or gone, a line, a status. Moving a card a little is none. `model.py convert` and the layout script's report name them, so that they reach the outline.
_Avoid_: drift (that is between code and model), manual change

**Moment**:
One step of the story, a line at the margin of the outline: a command with its trigger and events, a view with its reader, or an outside event arriving. An automation or a translation is one slice of two or three moments, or its to-do list has a slice of its own.
_Avoid_: column (as a modeling term), step instance

**Smell**:
A sign that the design behind a correct model may have a problem; raised only after its intention was investigated, and worded as a question. Catalogued in `reference/SMELLS.md` with where each comes from.
_Avoid_: violation, error, anti-pattern (as a verdict)

**Accepted smell**:
A smell the user called intentional, recorded so later runs don't raise it again.
_Avoid_: suppression, ignore rule

**Slice status**:
Whether a slice is planned, in progress or done, shown under its name; set from evidence by extraction and kept in step by whoever builds it, with `model.py mark`.
_Avoid_: ticket state, progress bar

**Reference copy**:
Only on a region drawn as a block per workflow: an event recorded in another workflow, shown in outline where a view of this workflow is fed by it; generated by the layout script, never drawn by hand.
_Avoid_: duplicate event, context copy

**Workflow**:
One story the system supports within a domain (**Register owner and pets**), drawn as a stretch of the region's timeline, or, when the user asks, as a block of its own; the unit `inverse-event-modeling` extracts and the workshop reviews, small enough for a person to verify.
_Avoid_: chapter (practitioners' word for the same thing), flow frame, use case, epic

**Watermark**:
The commit an extracted step was built from, kept in the status strip; a drift run compares the code since then.
_Avoid_: baseline tag, version

**Drift run**:
A run of `inverse-event-modeling` that reads the code changes since the watermarks, proposes model changes, and applies only those the user picks.
_Avoid_: resync, refresh

**Slice**:
One pattern instance on the board, a vertical slice from top to bottom, holding everything needed to build it: a command with its trigger and events, a view with its reader, or an automation or translation with its to-do list (which may also be a slice of its own). The smallest unit of work a developer can take, named in business terms (**Enable repository**).
_Avoid_: feature, story, ticket

**Repeat**:
A later moment that uses the same command or view as an earlier one; it is that slice repeated, under the same name, not a new one.
_Avoid_: duplicate, copy slice

**Alternative outcome**:
An event a command stores only under some condition. It is the *then* of its own scenario in the command's specs, and gets a column on the timeline only when something reads it.
_Avoid_: branch, error path

**Refusal**:
A scenario in which the command can't succeed: its *then* says *refused* and why, in business terms, and stores no event.
_Avoid_: error event, validation (as a scenario title)

**Processor**:
The automated trigger: reads a view (its to-do list) and sends one command per row, to a third party too, or calls another domain, where the command stands; drawn as `⚙` at the top. In extraction, any code that sends commands without a person maps to processors.
_Avoid_: saga, service, handler (as card names)

**Log**:
The per-session written record: decisions, inventory, recurring mistakes, open questions, accepted smells, not yet specified, out of scope, next step.
_Avoid_: progress log, notes

**Record**:
The project board, the workshop log, the glossary and the ADRs together.
_Avoid_: docs, state

## Extraction (inverse-event-modeling)

**As-is model**:
The event model of one domain as its specs and code describe it today, extracted without business decisions.
_Avoid_: current state, reverse model

**Evidence**:
Where an element or finding was found: a code location, an OpenSpec requirement or scenario, or a supporting source; listed in the run's report, never on the board.
_Avoid_: source, proof

**Supporting source**:
Any knowledge source other than specs and code (docs, ADRs, contracts, schemas, code knowledge graphs, wikis, trackers); it adds evidence and questions but never sets drift status.
_Avoid_: secondary source, context

**Drift**:
Disagreement between specs and code about an element; each element has one drift status (both, spec-only, code-only or pending), kept in the extraction's report, with a drift note in the findings when it deviates; never marked on the card.
_Avoid_: mismatch, inconsistency

## Review (event-model-review)

**Review**:
Checking a region against Event Modeling's rules with an independent reviewer, then fixing and re-reviewing until no fixable violation remains.
_Avoid_: audit, lint

**Reviewer**:
A fresh `event-model-reviewer` agent that has not seen how the model was built; one per pass. It works on a copy of the board's files, and none of its tools reaches the board.
_Avoid_: checker, critic

**Violation**:
One rule broken somewhere in the region, classified as *fixable* (only the drawing or wiring changes), *decision* (needs a business answer) or *as-is* (the model rightly shows a design problem in the system).
_Avoid_: issue, error

**Stuck**:
A fixable violation the loop couldn't settle: reported again after its fix, or still open after five passes.
_Avoid_: blocked, failed
