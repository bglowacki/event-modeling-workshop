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
| `tdd` | you | GWT specs turned into tests (step 8, Model → code) |
| `event-model-review` (this plugin) | you | A rule check of the region, report-only, at the end of each session |
| `event-model-edit` (this plugin) | you | One request that isn't a step of the workshop ("just add this") |
| `event-model-smells` (this plugin) | you | Signs of design problems, as questions, after the review |
| `/to-tickets` | user | Slices turned into tickets (after step 7, Elaborate Scenarios) |
| `/to-questionnaire` | user | Open questions only someone else can answer |
| `/handoff` | user | Moving to a separate prototype or code session |

If the plugin is missing, do the same work inline and mention once that installing it would help.

- **`event-model-smells`:** at the end of a session, and whenever the user asks whether the design is sound. Its findings are questions for the user; in Coach mode, ask what they see before showing what it found.
- **`grilling`:** work its rounds whenever a step surfaces business questions. **Coach-mode override:** recommend answers for business decisions (what should happen when X); the model itself (which events, commands, views) stays the user's to propose.
- **`domain-modeling`:** follow it for everything about the glossary and ADRs. The workshop adds:
  - Call it at session start and whenever a name is settled.
  - The terms are event, command and view names plus the domain concepts they carry; rejected names (a vague `Synced`) are terms too.
  - In Apply Conway's Law, tell it the parts the events were split into, so it can split the glossary if it needs to.
  - Decisions it doesn't make into an ADR go in the log.
  - With no repository (for example a claude.ai Project), keep its files as Project docs under the names it would use.
- **`research`:** dispatch it in the background for questions about external behaviour (webhook semantics, ordering, redelivery, API limits) and keep working on the rest. Link its results file from the log.
- **`prototype`:** for an automation or state rule (ordering, concurrency, cancel-in-flight, retries) that discussion hasn't settled, build a click-through demo labelled with the model's event and command names. Link it from the log and fold the verdict into the board.
- **`tdd`:** each GWT spec becomes one test at an agreed seam: the command handler of a state-change slice, the projection of a state-view slice, the todo-to-command step of an automation. Agree the seams with the user first.

## The record

A session writes to the project board, the log, and (through `domain-modeling`) the glossary and ADRs; the rest of the session lives in the conversation.

The glossary and ADRs live wherever `domain-modeling` puts them. The workshop's own files go in the system's repository under `docs/event-model/` (`log.md`), or else in claude.ai Project docs (`model-log.md`) or local files the user keeps; when the location is unclear, ask once at setup.

- **Log:** one section per session, naming its domain when the project has several, with these headings: *Step / settled decisions*, *Inventory* (events, commands, views, slices), *Recurring mistakes*, *Open questions*, *Assumptions*, *Reversals*, *Accepted smells*, *Not yet specified*, *Out of scope* (ruled out, with the reason; stays out unless the scope changes), *Next step*.

## Session protocol

**Start:** read the shared reference this skill applies throughout: [`PATTERNS.md`](../../reference/PATTERNS.md), [`CHECKLIST.md`](../../reference/CHECKLIST.md), [`BOARD.md`](../../reference/BOARD.md) and [`MODEL.md`](../../reference/MODEL.md). Find the project board as `BOARD.md` describes, then read its overview and, where that is short, the domain's brief (`MODEL.md` → Reading it cheaply), the log, and what people left on the board themselves since last time (`BOARD.md` → Findings); call `domain-modeling`. In 3-5 lines: where we are on the roadmap, which decisions stand, which assumptions await confirmation, the open-question check (see "Open questions"), on a board of several domains each end without a match that touches this one (the overview's Landscape lists them), and this session's step. An outline that was changed without a save comes before all of that (`MODEL.md` → A change past the gate).
*Done when:* the user confirms the step for this session.

**End:** bring the status and the summary of each workflow touched up to date (`BOARD.md` → What the board must answer), and on a Whiteboard the **Landscape**; write each summary with the user in three to five lines. Then run `event-model-review <domain> report-only` and walk the user through its violations: fix the agreed ones now, park the rest as open questions. Then, on the corrected model, run `event-model-smells <domain>` for the workflow of the session and go through what stands with the user (answer, accept or leave open). Then summarize what was settled, the open questions and the next step. Write the log section, make sure every settled term and decision went through `domain-modeling`, and suggest any user-run skill now due.
*Done when:* the record and the board agree, and every decision made this session is in one of them.

## Collaboration modes (ask once, at setup)

- **Coach (default):** you lead with questions in small rounds, the user answers, you critique; at the end of the step you show your reference version and compare.
- **Pair:** you draft, the user attacks it.
- **Scribe:** the user dictates, you draw and flag rule violations.

## The step loop

1. **Frame** the step in 2-4 lines: its goal, its completion criterion and the rules that apply.
2. **Elicit.** When `inverse-event-modeling` has extracted this step for the workflow in hand (the workflow's row of the status strip shows it), the brief is to review its cards and the findings it raised against the step's coverage list, and the step's criterion still applies. Otherwise:
   - **Draft privately first.** Before asking anything, work out your own answer to the step for this workflow (its events, screens, commands, views…). Keep it to yourself until the step's end: it tells you which lenses matter here, how much each should yield, and where the user's answers have gaps.
   - **Coach mode: rounds, not one big ask.** Turn the step's coverage into **lenses**, one per round, chosen and ordered from your draft for this workflow (for Brainstorming in widget publishing: what happens when it all goes right; what can go wrong; what we check and reject (validation); what matters most to the business or the customer; what changes outside us; how things end, expire or get withdrawn). Each round is one or two coaching questions on one lens, an expected range from your draft ("I'd expect 3-6 here"), and at most one probing scenario as a nudge ("a tag is pushed twice, then what?"), never your answer. Critique the answers in two or three points, then move to the next lens. Skip a lens your draft shows is empty for this workflow; add one the domain needs.
   - **Close the step** by showing your reference version beside what you agreed together: what the user found that you didn't, and what you found that they didn't, each a candidate to add.
   - **Pair mode:** show your draft and let the user attack it. **Scribe mode:** no draft shown; flag gaps against it as the user dictates.
   - In every mode, say which `CHECKLIST.md` rules answers are checked against, once, at the first round.
3. **Critique** against `CHECKLIST.md`: numbered points, each with the rule it breaks and a fix.
4. **Grill** the business questions it exposes; send factual ones to `research`. A blocking unanswered question goes to "Assumptions"; an answer that contradicts a recorded decision goes to "Reversals".
5. **Converge** until the user agrees.
6. **Draw** the agreed result: change the domain's outline, save it and put it on the board (`MODEL.md` → Changing it). What a slice of each pattern holds, `model.py template` prints; its specs come with Elaborate Scenarios. What the save lists *to look at* goes into the critique.
7. **Record** settled terms and decisions through `domain-modeling`, the rest in the log. Mark the step in the workflow's `status` (`BOARD.md` → Workflow index and summaries): *reviewed* when it went through an extraction, *agreed* when it was made here. Either opens the gate for extracting the next step. Each finding the user settled becomes a decision, and its note comes off the board. Each settled naming note renames its card to the business name, recorded in the glossary with the code class it corresponds to (`CHECKLIST.md` → Extension → Settling names); reviewed specs stop being drafts.

## Open questions, assumptions and reversals

### Open questions

- Draw each as an open-question note under the slice it's about (`BOARD.md` → Findings), and log it with `raised: session <n>` and who can answer it: *user*, *research* or *someone else*.
- At every session start, ask the still-open ones again, briefly; `model.py notes` lists them (`MODEL.md` → Reading it cheaply).
- After 2 sessions open, escalate: suggest `/to-questionnaire` when someone else holds the answer, or ask the user to decide now, with your recommendation.

### Assumptions

A provisional answer to an open question that blocks the current step. It overrides `grilling`'s "wait for answers" for that question alone.

- Make one only when the question blocks the step and the user hasn't answered. A decision `domain-modeling` would record as an ADR stays with the user: park it and model around it.
- Use your recommended answer from the grilling round; if another option is cheaper to undo, assume that one and say why in a line.
- Draw it as an assumption note where its question sat (`BOARD.md` → Findings), mark it in the log as *unconfirmed*, and tell the user: "I'm assuming X for now; object if not."
- Once the user confirms or rejects it, record the decision, remove the marker, and fix anything built on a rejected assumption.

### Reversals

When an answer contradicts a recorded decision:

1. Name the decision being reversed (what it said, which session) and get the user's explicit confirmation.
2. Update the board and log `reverses <decision> (session <n>)`. If an ADR is affected, have `domain-modeling` supersede it.
3. Run the **knock-on check**: list every event, view and GWT spec that depended on the old decision, and fix each one. A slice it changes that was already *done* becomes *planned* again: a changed step is a new version, so new work [WEM: Change Management].

### Drift notes from code changes

A drift run of `inverse-event-modeling` leaves `! Drift:` notes for changes nobody picked. In a session, take each one as a decision: update the model to what the code now does, or keep the model and flag the code as departing from the agreed process. Record the decision; the note comes off the board.

## Roadmap

At Setup, show the steps below with a session estimate scaled to the scope (screens, external systems, processors). Baseline: Setup, Brainstorming and The Plot one session each; The Story Board one or two; Identify Inputs and Identify Outputs about two together; Apply Conway's Law one; Elaborate Scenarios one or two; Model → code optional. Update it in the log when the scope changes.

A later step may merge into an earlier one when its completion criterion is already met (one detailed screen covering several storyboard screens, say). Log the merge.

## Workshop steps

Steps 1-7 are Event Modeling's own seven steps, in its order; 0 and 8 are this workshop's additions. Each *Coverage* line is the source of that step's lenses (Coach mode) and its review checklist.

0. **Setup:** scope, the people and outside systems that interact with it (a person whom another domain on the board has too keeps that name; ask which of the systems somebody else runs and which are parts of the user's own, `CHECKLIST.md` → Unexplained name), goal, collaboration mode, and where the record lives. Names are the domain's language. Find the project board (`BOARD.md`) and work in this domain's region, adding one if needed. Work one workflow at a time; when the region's status strip lists workflows (from `inverse-event-modeling`'s survey), pick the session's workflow from it, otherwise agree the domain's workflows first (`BOARD.md` → What a workflow is). If the strip shows extracted steps, build on them: question findings become open questions, drift findings go on the agenda, and the roadmap can interleave the two (extract a step, then review it here). Show the roadmap.
   *Done when:* the project board has this domain's region, the log exists, scope and out-of-scope are written down, and the user has seen the roadmap with its estimate.
1. **Brainstorming:** every event, in the past tense, that changes the system's state; reads and lookups are not events. Go well beyond the happy path.
   *Coverage:* every lifecycle phase (onboarding → core flow → ending), the happy path, failures of each flow, validation and rejection, what matters most to the business, changes coming from each outside system, cancellations, expiries, recovery.
   *Done when:* the coverage list has been worked through with the user, only state-changing events remain, and each name is settled in the glossary.
2. **The Plot:** arrange the workflow's events in one line, as a believable story in order; merge duplicates and synonyms; grill the business rules this exposes.
   *Coverage:* one plausible life of the main actor from first contact to the messy ending; each gap marked with a placeholder; each neighbour pair checked ("could B happen without A before it?").
   *Done when:* the workflow's stretch of the timeline shows one ordered story, the grilling frontier is empty or parked as open questions, and settled decisions are recorded.
3. **The Story Board:** wireframes placed in time, so every field shows where it comes from and where it goes, from the user's side. Includes UX concurrency: one swimlane per user role (or outside system) that sees or uses the system, and each state change as its own vertical slice.
   *Coverage:* every role, every screen in scope with its fields and actions, and the states a screen can be in (empty, in progress, failed, withdrawn…), noted for the specs: a state is a variant of the screen, not another wireframe on the timeline.
   *Done when:* every user-facing interaction in scope has a wireframe in its lane, at its moment in the story, and every field on it is listed.
4. **Identify Inputs:** connect each state change to what triggers it, through a command in the imperative: a screen's action, an outside caller, or a processor (`⚙`) acting on events of ours (automation) or on what an outside system told us (translation).
   *Coverage:* every action on every wireframe, every processor and what it reacts to, and each command's fields (recorded in its spec) and business errors, with the failure, retry, timeout and compensation paths of every processor.
   *Done when:* every event of ours comes from a command, and every command has a trigger (a screen, an outside caller or a processor).
5. **Identify Outputs:** connect stored events back to what reads them, through views, each defined by the events that feed it: every screen, and every processor's to-do list, which belongs to the same slice as the processor's command. By default each slice gets its own view, named for what that reader needs (practitioners' guidance: a view shared between slices couples them; the canon allows a repeated view). Share one only when the user says the readers ask the same question. Then check information completeness (`PATTERNS.md`).
   *Coverage:* every wireframe field and every processor input.
   *Done when:* every field on every screen and processor traces back to an event, and every event field to a command, an outside system or a processor; each gap is fixed or logged as an open question.
6. **Apply Conway's Law:** split the events into swimlanes, one per autonomous part a team can own, plus one per outside system whose events we receive. For each outside event, decide which of the two translations it needs (`PATTERNS.md` → The four patterns): a view of ours is enough when we only show it or pass it on; it becomes an event of ours, in our own words, when a rule depends on it. When an extraction left `(from code)` lanes, the step confirms or corrects them against how the events cluster.
   *Coverage:* every part's events, every outside system, every inbound event type, and what we send out (a processor calling an outside system, and the reply we keep).
   *Done when:* every event sits in its part's lane, every outside event is read by a translation, no scenario or command of ours leans on an outside event directly, the events passing between parts are listed, and with other domains on the board `model.py check` with their outlines gives no end without a match, or each is an open question.
7. **Elaborate Scenarios:** Given/When/Then specs, each tied to exactly one command or one view, in the forms `PATTERNS.md` gives, drawn under their slice as `BOARD.md` → Specs shows, with each sticky's fields and example values. For each command, ask how it can succeed and how it can't: each alternative outcome is its own scenario, and comes off the timeline unless something reads it (`BOARD.md` → Blueprint); a refusal says why. For each to-do list, ask what puts a row on it and what takes the row off, failures included.
   *Done when:* every command and view has its specs, and every event in a *then* has something that reads it, or a recorded decision to keep it. Every slice designed here starts as *planned*. Then suggest `/to-tickets`, with each *planned* slice as a ticket and its specs as acceptance criteria. The contracts between slices are settled on the board, so they can be built in any order [WEM: Strong Contracts, Flat Cost Curve]: a ticket gets a blocking edge only for groundwork the model doesn't show (a message bus to set up, say), never because another slice comes earlier in the story.
8. **Model → code (optional):** ask for the user's code layout, then map slices to it, events to contracts, and GWT specs to tests via `tdd` (a refusal is a test that the command fails for that reason and stores nothing). Write the event contracts first; with them fixed, slices can be built side by side. Give whoever builds a slice, a subagent or another session, `model.py show <outline> "<slice>"` and not the board: it is the slice's specs, its fields and the events it shares with other slices, in about 500 tokens. Keep each slice's **status** on the board in step: *planned* until work starts, *in progress* while its tests are being written, *done* when they pass. Suggest `/handoff` if coding happens in another session.
   *Done when:* the agreed slices have passing tests derived from their GWT specs.

A final pass (a workshop addition, not a method step) hunts edge cases: duplicate or out-of-order deliveries, renames, revocation, immutability, concurrent changes. Each becomes a GWT spec, a recorded decision or an open question.
