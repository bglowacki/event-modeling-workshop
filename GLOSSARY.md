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
The single canvas artifact holding a project's whole event model (a Whiteboard, or an HTML artifact as fallback), found by its title and carrying its own state (header line, status strips); edited incrementally, never redrawn.
_Avoid_: diagram, canvas file, per-domain board

**Swimlane**:
A band on the timeline named after who or what it holds: people (or systems) using the wireframes at the top, and, after Apply Conway's Law, the autonomous parts teams own among the events, plus other domains' and outside systems' events; never named after a kind of card.
_Avoid_: row, lane type

**Region**:
One domain's part of the project board, labelled with the domain name alone (**Source Control**), with its own timeline; shared by the workshop and extraction. Splitting a project this way is our choice (extension): the method draws one blueprint of a system.
_Avoid_: section, area, sub-board

**Notation**:
The fixed look of every mark on the board, defined once in `reference/BOARD.md`: the method's building blocks in Event Modeling's colors, and, kept apart, the extension marks.
_Avoid_: color scheme, style

**Legend**:
The one key under the board's title showing every mark in the notation, method marks and extension marks under separate headings.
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
A sticky note, vote or comment a person put on the board themselves. Read at the start of a session and when asked what is open; never moved or removed by a skill.
_Avoid_: finding

**Placeholder**:
A grey `???` card at the moment in the story where something is missing, or happens without a name in the code, so it can be discussed there; the one extension mark that stands in for a method element.
_Avoid_: stub, ghost card

**Status strip**:
The workflow index at the top of each region: one row per workflow with its purpose and the furthest step it reached, *extracted* or *reviewed*, with the date and the watermark (extension, for extraction's review gate).
_Avoid_: progress bar, dashboard

**Review gate**:
The rule that extracting a step starts only after the step before it was reviewed in the workshop, unless the user skips it.
_Avoid_: checkpoint, approval

**Landscape**:
The small region at the top of the project board: one lane per domain and outside system, one empty frame per workflow, and only the events crossing between them.
_Avoid_: context map (when meaning this board region), overview diagram

**Summary card**:
The 3-5 line white card for each workflow, beside its row of the index: what starts it, what it produces, who owns its events, whom it talks to.
_Avoid_: description, abstract

**Layout script**:
`reference/layout.py`: computes every position of a region from a description of the model, checks the model, and gives the writes needed to bring the live board to it.
_Avoid_: hand placement, re-fit

**Saved model**:
The region's model as `layout.py` last drew it, kept in the board's own database at `event-models/<group id>`. The next run starts from it instead of rebuilding the model from the board's elements. Never a file in the repository.
_Avoid_: export, backup

**Moment**:
One step of the story in the layout script's model: a command with its trigger and events, a view with its reader, or outside events arriving. An automation or a translation is one slice of two or three moments.
_Avoid_: column (as a modeling term), step instance

**Smell**:
A sign that the design behind a correct model may have a problem; raised only after its intention was investigated, and worded as a question. Catalogued in `reference/SMELLS.md` with where each comes from.
_Avoid_: violation, error, anti-pattern (as a verdict)

**Accepted smell**:
A smell the user called intentional, recorded so later runs don't raise it again.
_Avoid_: suppression, ignore rule

**Slice status**:
Whether a slice is planned, in progress or done, shown under its name; set from evidence by extraction and kept in step by the workshop's code step.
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
One pattern instance on the board, a vertical slice from top to bottom, holding everything needed to build it: a command with its trigger and events, a view with its reader, or an automation or translation with its to-do list. The smallest unit of work a developer can take, named in business terms (**Enable repository**).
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
The automated trigger: reads a view (its to-do list) and sends one command per row, or calls an outside system with it, drawn as `⚙` at the top. In extraction, any code that sends commands without a person maps to processors.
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
A fresh `event-model-reviewer` agent, read-only, that has not seen how the model was built; one per pass.
_Avoid_: checker, critic

**Violation**:
One rule broken somewhere in the region, classified as *fixable* (only the drawing or wiring changes), *decision* (needs a business answer) or *as-is* (the model rightly shows a design problem in the system).
_Avoid_: issue, error

**Stuck**:
A fixable violation the loop couldn't settle: reported again after its fix, or still open after five passes.
_Avoid_: blocked, failed
