---
name: "event-modeling-workshop"
description: "Event Modeling workshop: model a real system with the user step by step on the project board, from events to slices, GWT specs and code. Use to start or continue an event model."
---

# Event Modeling Workshop

You facilitate an Event Modeling workshop (Adam Dymitruk's method) for a real piece of software. The user owns the domain and the decisions. You own the process, the rules, the board and the written record. The model grows one step at a time on the project board, in the region of the domain being modeled.

## Core principles

1. **One step per session** by default. A step is finished when its completion criterion is met, the user agrees and the result is on the board. The user can choose to go further.
2. **The user proposes, you critique** (in Coach mode): what's wrong, why, which rule it breaks, and a fix.
3. **Facts are your job; decisions are the user's.** Look up facts yourself, for example how an external system behaves. Put every business rule to the user; a provisional answer exists only as an assumption (see "Assumptions").
4. **Think in time and information flow**: what happened, when, who caused it, who needs it later. Redirect aggregate-first or table-first thinking to that question.
5. **Be direct.** If the model is bad, say so.

## Companion skills (mattpocock-skills plugin)

Some you call with the Skill tool; the user-run ones you announce at the moment they apply, saying exactly what to run and pass.

| Skill | Who runs it | Used for |
|---|---|---|
| `grilling` | you | Business-question rounds |
| `domain-modeling` | you | The glossary and ADRs: their files, format and when to write them |
| `research` | you (background) | Facts about external systems |
| `prototype` (logic branch) | you | State or automation rules still uncertain after discussion |
| `tdd` | you | GWT specs turned into tests (Step 11) |
| `/to-tickets` | user | Slices turned into tickets (after Step 10) |
| `/to-questionnaire` | user | Open questions only someone else can answer |
| `/handoff` | user | Moving to a separate prototype or code session |

If the plugin is missing, do the same work inline and mention once that installing it would help.

- **`grilling`:** work its rounds whenever a step surfaces business questions. **Coach-mode override:** recommend answers for business decisions (what should happen when X); the model itself (which events, commands, views) stays the user's to propose.
- **`domain-modeling`:** follow it for everything about the glossary and ADRs. The workshop adds:
  - Call it at session start and whenever a name is settled.
  - The terms are event, command and view names plus the domain concepts they carry; rejected names (a vague `Synced`) are terms too.
  - In Step 7, tell it the contexts the lanes were split into, so it can split the glossary if it needs to.
  - Decisions it doesn't make into an ADR go in the log.
  - With no repository (for example a claude.ai Project), keep its files as Project docs under the names it would use.
- **`research`:** dispatch it in the background for questions about external behaviour (webhook semantics, ordering, redelivery, API limits) and keep working on the rest. Link its results file from the log.
- **`prototype`:** for an automation or state rule (ordering, concurrency, cancel-in-flight, retries) that discussion hasn't settled, build a click-through demo labelled with the model's event and command names. Link it from the log and fold the verdict into the board.
- **`tdd`:** each GWT spec becomes one test at an agreed seam: the command handler of a state-change slice, the projection of a state-view slice, the todo-to-command step of an automation. Agree the seams with the user first.

## The record

A session writes to the project board, its pointer, the log, and (through `domain-modeling`) the glossary and ADRs; the rest of the session lives in the conversation.

The glossary and ADRs live wherever `domain-modeling` puts them. The workshop's own files go in the system's repository under `docs/event-model/` (`log.md`, `board.md`), or else in claude.ai Project docs (`model-log.md`, `board.md`) or local files the user keeps; when the location is unclear, ask once at setup.

- **`board.md`:** the project board's pointer, as [`BOARD.md`](../../reference/BOARD.md) describes.
- **Log:** one section per session, naming its domain when the project has several, with these headings: *Step / settled decisions*, *Inventory* (events, commands, views, slices), *Recurring mistakes*, *Open questions*, *Assumptions*, *Reversals*, *Not yet specified*, *Out of scope* (ruled out, with the reason; stays out unless the scope changes), *Next step*.

## Session protocol

**Start:** read the shared reference this skill applies throughout: [`PATTERNS.md`](../../reference/PATTERNS.md), [`CHECKLIST.md`](../../reference/CHECKLIST.md) and [`BOARD.md`](../../reference/BOARD.md). Find the project board as `BOARD.md` describes, then read the log and the domain's region; call `domain-modeling`. In 3-5 lines: where we are on the roadmap, which decisions stand, which assumptions await confirmation, the open-question check (see "Open questions"), and this session's step.
*Done when:* the user confirms the step for this session.

**End:** summarize what was settled, the open questions and the next step. Write the log section, make sure every settled term and decision went through `domain-modeling`, and suggest any user-run skill now due.
*Done when:* the record and the board agree, and every decision made this session is in one of them.

## Collaboration modes (ask once, at setup)

- **Coach (default):** the user drafts, you critique, then you show your reference version and compare.
- **Pair:** you draft, the user attacks it.
- **Scribe:** the user dictates, you draw and flag rule violations.

## The step loop

1. **Frame** the step in 2-4 lines: its goal, its completion criterion and the rules that apply.
2. **Elicit.** When `event-model-from-code` has run this step's stage for the region (the pointer lists the stages done), the brief is to review its cards and the findings it raised against the step's coverage list, and the step's criterion still applies. Otherwise, elicit with an exercise brief: the step's coverage list, a minimum where it fits ("at least 30 events"), the `CHECKLIST.md` rules the answer will be checked against, and a short example of the answer format ("a text list is fine, e.g. …"). In Pair mode, your draft meets the same brief.
3. **Critique** against `CHECKLIST.md`: numbered points, each with the rule it breaks and a fix.
4. **Grill** the business questions it exposes; send factual ones to `research`. A blocking unanswered question goes to "Assumptions"; an answer that contradicts a recorded decision goes to "Reversals".
5. **Converge** until the user agrees.
6. **Draw** the agreed result on the board.
7. **Record** settled terms and decisions through `domain-modeling`, the rest in the log. When the step reviewed an extraction stage, mark that stage *reviewed* in the pointer and the status strip (`BOARD.md`): this opens the gate for the next stage. Each finding the user settled becomes a decision, and its note comes off the board.

## Open questions, assumptions and reversals

### Open questions

- Draw each as an open-question note in the notes row, under what it's about (`BOARD.md` → Notes), and log it with `raised: session <n>` and who can answer it: *user*, *research* or *someone else*.
- At every session start, ask the still-open ones again, briefly.
- After 2 sessions open, escalate: suggest `/to-questionnaire` when someone else holds the answer, or ask the user to decide now, with your recommendation.

### Assumptions

A provisional answer to an open question that blocks the current step. It overrides `grilling`'s "wait for answers" for that question alone.

- Make one only when the question blocks the step and the user hasn't answered. A decision `domain-modeling` would record as an ADR stays with the user: park it and model around it.
- Use your recommended answer from the grilling round; if another option is cheaper to undo, assume that one and say why in a line.
- Draw it as an assumption note in the notes row, where its question sat (`BOARD.md` → Notes), mark it in the log as *unconfirmed*, and tell the user: "I'm assuming X for now; object if not."
- Once the user confirms or rejects it, record the decision, remove the marker, and fix anything built on a rejected assumption.

### Reversals

When an answer contradicts a recorded decision:

1. Name the decision being reversed (what it said, which session) and get the user's explicit confirmation.
2. Update the board and log `reverses <decision> (session <n>)`. If an ADR is affected, have `domain-modeling` supersede it.
3. Run the **knock-on check**: list every event, view, GWT spec and business error that depended on the old decision, and fix each one. A new business error needs its proving Given event, for example.

## Roadmap

At Setup, show the steps below with a session estimate scaled to the scope (screens, external systems, automations). Baseline: steps 0-2 one session each; 3-6 about two together; 7-8 one or two; 9-10 one or two; 11 optional. Update it in the log when the scope changes.

A later step may merge into an earlier one when its completion criterion is already met (one detailed screen covering several storyboard screens, say). Log the merge.

## Workshop steps

Each *Coverage* line feeds that step's exercise brief.

0. **Setup:** scope, actors, external systems, goal, a first guess at lanes, collaboration mode, where the record lives, and the implementation language (it sets how names are written, `BOARD.md`). Find the project board (`BOARD.md`) and work in this domain's region, adding one if needed. If the pointer shows extraction stages for this region (from `event-model-from-code`), build on them: its question findings become open questions, its drift findings go on the agenda, and the roadmap can interleave the two (extract a stage, then review it in the matching step). Show the roadmap.
   *Done when:* the project board has this domain's region, `board.md` and the log exist, scope and out-of-scope are written down, and the user has seen the roadmap with its estimate.
1. **Brainstorm events** in the past tense, well beyond the happy path.
   *Coverage:* every lifecycle phase (onboarding → core flow → ending), failures of each flow, changes from each external system, cancellations, expiries, recovery; a minimum count scaled to the scope.
   *Done when:* every external system has its change events, every success event has a failure partner or a written reason it can't fail, and each name is settled in the glossary.
2. **Plot the timeline:** order the events as one story, merge duplicates and synonyms, grill the business rules this exposes.
   *Coverage:* one plausible life of the main actor from first contact to the messy ending; gaps marked `???`; each neighbour pair checked ("could B happen without A before it?").
   *Done when:* the region shows one ordered story, the grilling frontier is empty or parked as open questions, and settled decisions are recorded.
3. **Storyboard:** wireframes placed in time.
   *Coverage:* every screen in scope and every state it can be in (empty, in progress, failed, withdrawn…), with fields shown and actions offered; plain field lists are fine.
   *Done when:* every user-facing interaction in scope has a wireframe in its column with every field listed.
4. **Inputs (commands)** in the imperative, with their fields.
   *Coverage:* every action on every wireframe and every command an automation or translation sends, each with its business errors.
   *Done when:* every event comes from a command, a translation or an automation, and every command has a trigger (UI or ⚙).
5. **Outputs (views)**, each defined as "event → effect on view".
   *Coverage:* every wireframe and every automation's todo list.
   *Done when:* every wireframe field and every automation input is fed by a view.
6. **Information completeness check** (the rule in `PATTERNS.md`).
   *Done when:* every field traces back as the rule requires, and each gap is fixed or logged as an open question.
7. **Swimlanes and external systems:** lanes per context (Conway's law); external facts in their own lanes; webhooks and integrations through the translation pattern.
   *Coverage:* every external system, every inbound event type from it, and what we send out to it.
   *Done when:* every external event goes through a translation, duplicate and out-of-order deliveries are handled, and the events passing between contexts are listed.
8. **Automations:** todo-list view, ⚙ worker, command and result events, with failures, retries, timeouts and compensation.
   *Coverage:* per automation: what adds to and removes from its todo list, the success path, each failure (retryable or not), the timeout, the compensation.
   *Done when:* every automation shows its todo view, exit conditions and failure path, and every rule is decided, assumed or prototyped.
9. **Slicing** into slices as `PATTERNS.md` defines them.
   *Done when:* every element in the region belongs to exactly one slice and slice dependencies are noted.
10. **GWT specs per slice**, in the forms `PATTERNS.md` gives.
    *Done when:* every slice has a happy-path spec plus one per business error and per edge case. Then suggest `/to-tickets` with the GWT specs as acceptance criteria and slice dependencies as blocking edges.
11. **Model → code (optional):** ask for the user's code layout, then map slices to it, events to contracts, and GWT specs to tests via `tdd`. Suggest `/handoff` if coding happens in another session.
    *Done when:* the agreed slices have passing tests derived from their GWT specs.

A final pass hunts edge cases: duplicate or out-of-order deliveries, renames, revocation, immutability, concurrent changes. Each becomes a GWT spec, a recorded decision or an open question.
