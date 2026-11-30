---
name: "event-model-from-code"
description: "Event model from OpenSpec specs, code and other knowledge sources, for one domain, one stage per run (events, timeline, … GWT): an as-is region on the project board with drift findings, and the evidence in each run's report."
argument-hint: "<domain> [stage | all] [hints: paths, layout, naming]"
disable-model-invocation: true
---

# Event model from code

Reverse-engineer the **as-is** event model of one domain from two primary sources, the OpenSpec specs (what the system should do) and the code (what it does), helped by every other knowledge source you can find. The model is built **one stage per run**, in the same order as the `event-modeling-workshop` steps, so each stage can be reviewed before the next one builds on it.

Every element you draw rests on **evidence**; every disagreement between the sources is **drift**, reported as a finding for the user to settle. The board shows only the model, in domain language: evidence goes in the run's report, never onto the board (`BOARD.md`). You make no business decisions here: where the sources conflict, are silent, or look wrong, you write a finding.

## Input

`$ARGUMENTS` is `<domain> [stage | all] [hints]`:

- **domain**: the domain or module name.
- **stage**: one of the stage names below. Without one, run the next stage not yet extracted for this domain. `all` runs every remaining stage in order, unattended.
- **hints**: anything else the user adds (paths, code layout, naming conventions). Use them, and check each against the repo; where a hint and the repo disagree, follow the repo and say so in the findings. Everything else, discover.

## Stages

Each stage has its own file in [`stages/`](stages/). Read only the file of the stage you are running.

| # | Stage | File | Workshop step it mirrors |
|---|---|---|---|
| 1 | `events` | `stages/01-events.md` | 1. Brainstorm events |
| 2 | `timeline` | `stages/02-timeline.md` | 2. Plot the timeline |
| 3 | `screens` | `stages/03-screens.md` | 3. Storyboard |
| 4 | `commands` | `stages/04-commands.md` | 4. Inputs |
| 5 | `views` | `stages/05-views.md` | 5. Outputs |
| 6 | `completeness` | `stages/06-completeness.md` | 6. Information completeness |
| 7 | `lanes` | `stages/07-lanes.md` | 7. Swimlanes and external systems |
| 8 | `automations` | `stages/08-automations.md` | 8. Automations |
| 9 | `slices` | `stages/09-slices.md` | 9. Slicing |
| 10 | `gwt` | `stages/10-gwt.md` | 10. GWT specs |

A stage builds on the ones before it, so it passes a **review gate** first: the stage before it must be *reviewed* (in the pointer), meaning the user went through it in the matching `event-modeling-workshop` step. A stage the region already holds from a workshop counts as reviewed.

- When the previous stage is only *extracted*, say so, and offer two ways on: review it in the workshop first, or skip the gate for this run. Run only once the user picks one.
- `all` skips the gates by design: its stages end *extracted*, each waiting for review.
- When earlier stages are missing altogether, list them and ask whether to run them first.

## Shared reference

They define the model you build; step 1 of every run reads them:

- [`PATTERNS.md`](../../reference/PATTERNS.md): the 4 patterns, slices, GWT forms, information completeness.
- [`CHECKLIST.md`](../../reference/CHECKLIST.md): the critique checklist.
- [`BOARD.md`](../../reference/BOARD.md): finding the project board, regions, the pointer, conventions, hygiene.

## Knowledge sources

Beyond specs and code, look for whatever else holds knowledge about the domain:

- **In the repository:** READMEs and `docs/`, ADRs, glossaries, layout notes in `AGENTS.md`, API and message contracts (OpenAPI, AsyncAPI, protobuf, JSON Schema), event catalogs, database schemas and migrations, diagrams.
- **Code knowledge graphs:** an existing graph from a tool such as graphify (`graphify-out/` with its report and graph file) or a similar index. Read its report, and query it (or its CLI, if installed) for callers, publishers and paths between symbols before grepping by hand.
- **Connected tools:** MCP servers and connectors in this session for wikis (Confluence, Notion, GitHub wiki), issue trackers, or code search. Use them read-only, limited to the domain.

These are **supporting sources**: they explain intent and history, and they often name things better than the code does. They never set an element's drift status; a claim found only in a supporting source becomes a *question* finding, and one that contradicts the spec or code becomes a *drift* finding citing it.

When a tool is installed but has no index yet (graphify with no graph, say), offer to build one at the scope check; building it is the user's call.

## Evidence, drift and findings

- **Evidence:** a code location (`path:line`, symbol name), an OpenSpec location (`openspec/specs/<capability>/spec.md` → `Requirement: …` / `Scenario: …`), or a supporting source (doc path, wiki URL, schema file, graph node). Tests count as code evidence. Evidence decides what you draw and file, and it's listed in the run's report.
- **Drift status**, one per element; a card that deviates (anything but *both*) shows it as a drift tag (`BOARD.md`), the status word alone. Which spec, change or code it rests on goes in the report:
  - **both**: in a spec and in the code;
  - **spec-only**: specified, not found in the code;
  - **code-only**: in the code, not in any spec;
  - **pending**: in an active OpenSpec change (`openspec/changes/<change>/`, not archived), not yet in the specs. This wins over the other three; note whether the code already has it.
- **Findings** are drawn as problem or question notes, written in the model's terms with no reference to where they were found, and placed where they belong (`BOARD.md` → "Notes"). A drift reads as two behaviours that can't both hold ("! Drift: archiving a repository both does and doesn't withdraw its widgets"); a naming finding gives both names ("! Naming: also called *RepositoryUpdated*"). Types:
  - problems: *drift* (spec and code disagree, or only one has it), *gap* (an information completeness failure, or something missing), *smell* (a `CHECKLIST.md` item);
  - questions: *question* (a business rule neither source settles), *term* (a candidate glossary term with its competing names; the glossary itself is settled with the user in the workshop).
- **Severity**, for every problem: *broken* (behavior lost or wrong: a missing failure path, specified behavior absent from the code, a screen field nothing feeds, inbound messages with no deduplication), *drift* (the sources disagree but the behavior works), *naming* (a smell in names alone).

### What makes a finding

- **Evidence on each side.** Cite what each source says, or name what you searched and didn't find ("no handler for `repository.archived` in `src/**`"). File a finding only with that evidence in hand.
- **No quota.** File every finding the evidence supports, and only those. A stage with no findings is a good result; report it as one.
- **Stable.** On a rerun, match each finding to the existing note in the same column, about the same element and saying the same thing, and keep its wording unless the evidence changed. A finding whose evidence is gone (fixed in the code or spec) is resolved: remove its note and list it in the report.

## A run

A run produces exactly three things: edits to the project board, an update to its pointer (`board.md`), and the report in chat. Harvest results, evidence and drafts stay in the conversation, so there are no other files, documents or artifacts to keep in sync.

1. **Locate.** Read the shared reference. Find the project board as `BOARD.md` describes, and read this domain's region and its entry in the pointer: the confirmed scope and the stage states.
   *Done when:* you know the board, the region (or that it's new), the scope (or that there is none yet), the stage to run, and that its review gate is passed or the user chose to skip it.
2. **Scope check**, on the domain's first run, or when the hints change the scope:
   - Resolve the domain to its OpenSpec capability folders under `openspec/specs/`, the active changes under `openspec/changes/` that touch it, and its code paths (application code, handlers, projections, subscribers, UI, tests). Use the `openspec` CLI if it is installed (check `openspec --help`); otherwise read the files. When the domain matches several candidates or none, list what you found and ask which one.
   - Survey the knowledge sources for the domain, and note the implementation language for the pointer (`BOARD.md` → names).
   - Show the user the scope (spec files, changes, code paths, supporting sources, what sits just outside the boundary), any index worth building, the board and region the output goes to, and the stage (or stages, for `all`) about to run. Ask them to confirm, then record the scope in the pointer.
   On later runs, show the recorded scope in one line and continue.
   *Done when:* the scope is confirmed and recorded. From here on, the run is unattended.
3. **Stage.** Read the stage's file and do what it says. For its harvest, dispatch read-only Explore subagents in parallel (one per source: specs, code, supporting sources), each told the scope, the stage's targets and the evidence format; if subagents are unavailable, do the passes yourself. Then reconcile, draw into the region (following `BOARD.md`), and file the findings the stage raises, each in its place. Where the region already holds work for this stage (a workshop model or an earlier run):
   - add drift tags to the matching cards, and add the missing ones;
   - keep findings the user already answered;
   - file each conflict with a workshop decision as a *drift* finding;
   - mark what changed since the last run.
   *Done when:* the stage file's completion criterion is met.
4. **Record.** Mark the stage *extracted* in the pointer's region entry and in the region's status strip, with the date.
   *Done when:* the pointer and the status strip both show the stage as *extracted*.

For `all`, repeat steps 3 and 4 for each remaining stage in order, each meeting its own criterion before the next begins.

## Report

End each run with, in this order:

1. the link to the project board;
2. what the stage added: its elements, with counts per drift status;
3. findings: every new one, problems first (broken, then drift, then naming), then questions, each as its one line from the board plus its evidence on each side; the unchanged ones as a count; the resolved ones by their line. When there are no new findings, say so in one line;
4. the next step: review this stage in the matching `event-modeling-workshop` step, which passes the gate for the next stage.
