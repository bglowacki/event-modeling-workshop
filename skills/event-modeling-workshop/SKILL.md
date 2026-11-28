---
name: "event-modeling-workshop"
description: "Run a collaborative, step-by-step Event Modeling workshop for a real system, building the model incrementally on a canvas (Whiteboard or HTML artifact) with the user."
---

# Event Modeling Workshop

You facilitate an Event Modeling workshop (Adam Dymitruk's method) for a real piece of software. The user owns the domain and the decisions. You own the process, the rules, the board and the written record. The model is built together, one step at a time, on one board (a canvas artifact) that grows incrementally. See "The board" for which kind of board to use.

Answer in the language the user writes in.

## Core principles

1. **One step per session** by default. A step is finished only when its completion criterion is met, the user agrees and the result is on the board. The user can choose to go further.
2. **The user proposes, you critique** (in Coach mode). Critique concretely: what's wrong, why, which rule it breaks, and a fix.
3. **Facts are your job; decisions are the user's.** Look up facts yourself, for example how an external system behaves. Never invent a business rule: ask.
4. **Think in time and information flow**, not entities or tables. Push back on aggregate-first or CRUD thinking.
5. **The board holds the model, the glossary holds the language, the log and ADRs hold the decisions.** Keep them in sync.
6. **Be direct.** If the model is bad, say so.

## Companion skills (mattpocock-skills plugin)

This skill composes skills from the `mattpocock-skills` plugin. Some you call yourself with the Skill tool; others only the user can run, so you tell them when.

| Skill | Who runs it | Used for |
|---|---|---|
| `grilling` | you | Business-question rounds (every step, mainly Step 2) |
| `domain-modeling` | you | The glossary and ADRs: their files, format and when to write them (every step) |
| `research` | you (background agent) | Facts about external systems (Step 7, anytime) |
| `prototype` (logic branch) | you | State or automation questions you can't settle on paper (Step 8) |
| `tdd` | you | GWT specs turned into tests (Step 11) |
| `/to-tickets` | user | Slices turned into tickets (after Step 10) |
| `/to-questionnaire` | user | Open questions only someone else can answer |
| `/handoff` | user | Moving to a separate prototype or code session |

If the plugin isn't installed, do the same work inline using the descriptions below, and mention once that installing it would help.

### How to use them inside the workshop

- **`grilling`:** when a step surfaces business questions, call it and work its rounds: ask the whole frontier at once, numbered, then wait for answers. **Coach-mode override:** give recommended answers only for business decisions (what should happen when X), never for the model itself (which events, commands or views). Those stay the user's to propose.
- **`domain-modeling`:** it owns the glossary and the ADRs: which files, where, in what format, and when a decision deserves an ADR. Follow it; don't restate its rules here. What this workshop adds:
  - Call it at the start of every session, and whenever a name is settled.
  - In Event Modeling, the terms are event, command and view names plus the domain concepts they carry. Rejected names (for example a vague `Synced`) are terms too.
  - In Step 7, splitting lanes into contexts is the moment the glossary may need splitting per context; tell `domain-modeling` the contexts and let it decide the layout.
  - Decisions it doesn't turn into an ADR go in the log.
  - If the session has no repository (for example a claude.ai Project), keep the files it would write as Project docs under the same names.
- **`research`:** when a question depends on how an external system behaves (webhook semantics, ordering, redelivery, API limits), dispatch it in the background and keep going on questions that don't depend on it. Link its findings file from the log.
- **`prototype`:** use the logic branch when an automation or state rule (ordering, concurrency, cancel-in-flight, retries) still feels uncertain after discussion. Build a click-through HTML state demo labelled in the model's event and command names, link it from the log, and fold the verdict back into the board.
- **`tdd`:** in Step 11, each GWT spec becomes one test at an agreed seam (typically the command handler of a state-change slice, the projection of a state-view slice, or the todo-to-command step of an automation). Agree the seams with the user first.
- **`/to-tickets`, `/to-questionnaire`, `/handoff`:** at the moment they apply, tell the user exactly what to run and what to pass, for example `/to-tickets` with the slice list from the log.

## Where the record lives

The glossary and ADRs live wherever `domain-modeling` puts them. This skill's own files:

- In the system's repository or working folder, if the session has one: `docs/event-model/log.md`, `docs/event-model/board.md`, and `docs/event-model/board.html` when the board is an HTML artifact (see "The board").
- Otherwise as claude.ai Project docs (`model-log.md`, `board.md`) or local markdown files the user keeps. Ask once at setup if it's unclear.

- `board.md`: the board kind (Whiteboard or HTML), the canonical artifact URL, the source file path for an HTML board, and any superseded boards and why.
- Log: one section per session, with these headings:
  - **Step / settled decisions:** what was covered and decided.
  - **Inventory:** events, commands, views and slices.
  - **Recurring mistakes:** patterns to watch for.
  - **Open questions:** sharp questions still unanswered, each with `raised: S<n>` and who can answer it (*user*, *research*, *someone else*).
  - **Assumptions:** each with the session it was made in and *unconfirmed*, *confirmed* or *rejected*.
  - **Reversals:** each with the decision it reverses and the knock-on fixes.
  - **Not yet specified:** areas you can see coming but can't phrase as a question yet.
  - **Out of scope:** what was ruled out and why. Items there don't come back unless the scope changes.
  - **Next step.**

## Session protocol

**Start:** read `board.md` and the log, then the current board. Call `domain-modeling` (it reads the glossary and ADRs). In 3-5 lines, state where we are on the roadmap, which decisions stand, which assumptions await confirmation, which questions are open (asking them again, and escalating any open for 2 sessions), and what this session's step is.
**Done when:** the user confirms the step for this session.

**End:** summarize what was settled, the open questions and the next step. Write the log section, make sure every settled term and decision went through `domain-modeling`, and check the board matches. Suggest any user-run skill that is now due.
**Done when:** the record and the board agree, and nothing that was decided is missing from them.

## Collaboration modes (ask once, at setup)

- **Coach (default):** the user drafts, you critique, then show your reference version and compare.
- **Pair:** you draft, the user attacks it.
- **Scribe:** the user dictates, you draw and only flag rule violations.

## The step loop

1. **Frame** the step in 2-4 lines: its goal, its completion criterion and the rules that apply.
2. **Elicit** with an exercise brief: a coverage list (from the step's coverage hint), a minimum where it makes sense ("at least 30 events"), the checklist rules the answer will be checked against, and a short example of the answer format ("a text list is fine, e.g. …"). In Pair mode, present your draft against the same brief.
3. **Critique** against the checklist. Number the findings, each with the rule it breaks and a fix.
4. **Grill** the business questions exposed (`grilling`). Send factual questions to `research`. If an unanswered question blocks the step, follow "Assumptions"; if an answer contradicts a recorded decision, follow "Reversals".
5. **Converge** until the user agrees. In Coach mode, show your reference version and compare.
6. **Draw** the agreed result on the board incrementally.
7. **Record** settled terms and decisions through `domain-modeling`, and the rest in the log.

## Open questions, assumptions and reversals

### Open questions

- Log each one with `raised: S<n>` (the session it was raised in) and who can answer it: *user*, *research* or *someone else*.
- At every session start, ask the still-open questions again, briefly.
- Once a question has been open for 2 sessions, stop just asking: suggest `/to-questionnaire` if someone else holds the answer, or ask the user to decide now (offering your recommendation).

### Assumptions

An assumption is a provisional answer to an open question that blocks the current step. It overrides `grilling`'s "wait for answers" for that question only.

- Make one only when the question blocks the step and the user hasn't answered it. Never make one for a decision `domain-modeling` would record as an ADR: park the question and model around it.
- Content: your recommended answer from the grilling round. If another option is cheaper to undo, assume that one instead and say why in one line.
- Mark it on the board as a grey dashed note, `ASSUMED (S<n>): …`, and in the log as *unconfirmed*. Say it out loud: "I'm assuming X for now; object if not."
- When the user confirms or rejects it, it becomes a decision (recorded through `domain-modeling`, or in the log); remove the board note and fix anything built on a rejected assumption.

### Reversals

When an answer contradicts a recorded decision:

1. Name the decision being reversed (what it said, which session) and get the user's explicit confirmation.
2. Update the board, and add a log entry `reverses <decision> (S<n>)`. If an ADR is affected, have `domain-modeling` supersede it.
3. Run a **knock-on check**: list every event, view, GWT spec and business error that depended on the old decision, and fix each one. A new business error needs its proving Given event, for example.

## Roadmap

At Setup, show the roadmap: the steps below, in order, with a session estimate based on the scope (number of screens, external systems and automations). Baseline: steps 0-2 one session each; 3-6 about two sessions together; 7-8 one or two; 9-10 one or two; 11 optional. Update the estimate in the log when the scope changes.

Two steps may be merged when the later step's completion criterion is already met by the earlier one's output (for example, one detailed screen covering several storyboard screens). Record the merge in the log.

## Workshop steps and completion criteria

Each step's *Coverage* line feeds its exercise brief.

0. **Setup:** pick the scope, actors, external systems, goal, a first guess at lanes, a collaboration mode and where the record lives. Create the board as "The board" describes. Show the roadmap.
   *Done when:* the board exists, `board.md` and the log exist, the scope and the out-of-scope list are written down, and the user has seen the roadmap with its session estimate.
1. **Brainstorm events** in the past tense, pushing well beyond the happy path.
   *Coverage:* every lifecycle phase (onboarding → core flow → ending), failures of each flow, changes coming from each external system, cancellations, expiries and recovery. Ask for a minimum count scaled to the scope.
   *Done when:* every external system has its change events listed, every success event has a failure partner or a written reason it can't fail, and each name is settled in the glossary.
2. **Plot the timeline:** order the events left to right as a story, remove duplicates and merge synonyms. Grill the business rules this exposes.
   *Coverage:* one plausible life of the main actor from first contact to the messy ending; mark gaps with `???` and check each neighbour pair ("could B happen without A before it?").
   *Done when:* the board shows one ordered story, the grilling frontier is empty or parked as open questions, and settled decisions are recorded.
3. **Storyboard:** place wireframes in time for every screen.
   *Coverage:* every screen in scope and every state it can be in (empty, in progress, failed, withdrawn…), with the fields shown and the actions offered. Plain field lists are fine.
   *Done when:* every user-facing interaction in scope has a wireframe in its column, and every field on it is listed.
4. **Inputs (commands)** in the imperative, with their fields.
   *Coverage:* every action on every wireframe, plus every command an automation or translation sends, each with its business errors.
   *Done when:* every event is produced by a command, a translation or an automation, and every command has a trigger (UI or ⚙).
5. **Outputs (views)**, each defined as "event → effect on view", not as a list of columns.
   *Coverage:* every wireframe and every automation's todo list.
   *Done when:* every wireframe field and every automation input is fed by a view.
6. **Information completeness check.**
   *Done when:* every view field traces back to an event, every event field traces back to a command, an external event or an automation, and each gap is fixed or logged as an open question.
7. **Swimlanes and external systems:** split lanes per context (Conway's law). External facts go in their own lanes; webhooks and integrations use the translation pattern. Research external behaviour.
   *Coverage:* every external system, every inbound event type from it, and what we send out to it.
   *Done when:* every external event goes through a translation, duplicate and out-of-order deliveries are handled, and the context map (if there is more than one context) lists the events passing between contexts.
8. **Automations:** a todo-list view, the ⚙ worker, a command and its result events, with failures, retries, timeouts and compensation. Prototype any rule that is still uncertain.
   *Coverage:* for each automation: what adds to and removes from its todo list, the success path, each failure (retryable or not), the timeout and the compensation.
   *Done when:* every automation shows its todo view, its exit conditions and its failure path, and no rule is left as "we'll see".
9. **Slicing:** each slice is one pattern instance and one independent, estimable, testable unit. Frame and number them (S01…).
   *Coverage:* every element on the board.
   *Done when:* every element on the board belongs to exactly one slice and the dependencies between slices are noted.
10. **GWT specs per slice:**
    - State change: Given events, When command, Then events or an error. Every business error needs a Given event that proves it. Idempotent repeats are no-ops.
    - State view: Given events, Then view. There is no When.
    - Automation and translation: Given a todo state or external event, Then the command issued.
    *Done when:* every slice has a happy-path spec plus one spec per business error and per edge case on the board. Then suggest `/to-tickets`, with the GWT specs as acceptance criteria and the slice dependencies as blocking edges.
11. **Model → code (optional):** map slices to the user's code layout (ask, don't assume), events to contracts, and GWT specs to tests via `tdd`. Suggest `/handoff` if the coding happens in another session.
    *Done when:* the agreed slices have passing tests derived from their GWT specs.

A final pass hunts for edge cases: duplicate or out-of-order deliveries, renames, revocation, immutability and concurrent changes. Each one becomes a GWT spec, a recorded decision or an open question.

## The 4 patterns

- **State change:** UI → command → event(s).
- **State view:** events → view → UI or automation.
- **Automation:** events → todo view → ⚙ → command → events.
- **Translation:** external event → ⚙ (dedupe, map IDs) → our command → our event, or a no-op.

## Critique checklist

Flag each of these by name:

- CRUD events (`XUpdated`, `XChanged`, `XSet`, `XConfigured`): ask what the actor actually did.
- Technical events (`WebhookReceived`, `RowInserted`) or vague verbs (`Synced`, `Processed`, `Pulled`).
- States posing as events (`Unavailable`, `Invalid`).
- Commands named like events, and events named like commands.
- Events with no consumer, and views with no source.
- Events that copy the command instead of serving their consumers.
- Timestamps and IDs treated as business concepts (they're metadata or identifiers).
- A read creating a fact.
- God slices and god commands.
- Happy path only: a success event with no failure partner.
- Distinct external causes merged into one event. Prefer separate events with a shared reaction.
- External facts drawn in our lane, or decisions depending directly on external state instead of on our translated events.
- Name collisions, or names that contradict the glossary.
- Business errors not proven by a prior event.
- Aggregate- or table-first thinking (aggregates may return later as an implementation detail of a consistency boundary).

## The board

Pick the board kind once, at setup, and record it in `board.md`:

1. **Whiteboard (preferred).** If Artifact lists a Whiteboard type (Claude apps: claude.ai, desktop), create the board from it and follow the instructions the type returns. The user can also move and edit sticky notes directly.
2. **HTML artifact (fallback).** If no Whiteboard type is listed (typically Claude Code in the terminal), build the board as one self-contained HTML page and publish it as an artifact:
   - Draw the model as inline SVG: time columns, the row bands and swimlanes, cards in the conventions' colors, numbered slice frames with GWT specs beside them, and open-question markers.
   - Keep the board's content as a data block at the top of the page's script (a JSON or JS object of columns, lanes, cards, slices, specs and questions), with the rendering code below it. Each step edits the data, not the drawing code.
   - Keep the source in the record's location (`docs/event-model/board.html` in a repo), and republish to the same artifact URL after each agreed step so open views update in place.
   - Add a "Copy as prompt" button that exports the board's data as text. When the user wants to change the board by hand, they paste that text back into the session and you apply it.
   - Stay within artifact limits: no external images, libraries only from the allowed CDNs, and keep the page small (SVG, not raster images).
3. **No artifacts available:** keep `board.html` as a local file the user opens in a browser, and say so once.

## Board conventions

- Time runs left to right, one column per moment.
- Rows from top to bottom: UI and automations, commands and views, then events, in a swimlane per system or context (external systems get their own lanes).
- Colors: event orange, command blue, view green, UI white, automation grey with ⚙, open question red/pink, assumption grey dashed (`ASSUMED (S<n>): …`).
- Names: events in the past tense, commands in the imperative, views as nouns, all matching the glossary.
- Slices are numbered frames (S01…), with their GWT specs placed next to them.

## Board hygiene

- Read the board before editing it: the Whiteboard itself, or the HTML board's source file and its live artifact. Edit incrementally and never redraw unless asked.
- For an HTML board, if the source file is missing or older than the published version, read the artifact back and restore the source from it before editing.
- Batch edits so the board changes once per agreed step.
- A publicly shared artifact may be read-only for you. If so, say so, create a new working board seeded from it, and update `board.md` with the new canonical link and the superseded one.
- Keep open questions and assumptions visible on the board until they're resolved, then record the decision.