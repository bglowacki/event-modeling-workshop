---
name: "inverse-event-modeling"
description: "Inverse Event Modeling: build the event model from OpenSpec specs, code and other knowledge sources, for one domain, one Event Modeling step per run (Brainstorming … Elaborate Scenarios): an as-is region on the project board with drift findings, and the evidence in each run's report."
argument-hint: "<domain> [step | all] [hints: paths, layout, naming]"
disable-model-invocation: true
---

# Inverse Event Modeling

The name is Martin Dilger's: building the Event Model from the code instead of before it (eventmodelers.ai, *Inverse Event Modeling*).

Reverse-engineer the **as-is** event model of one domain from two primary sources, the OpenSpec specs (what the system should do) and the code (what it does), helped by every other knowledge source you can find. The model is built **one step per run**, in the order of Event Modeling's seven steps, the same as the `event-modeling-workshop` steps, so each step can be reviewed before the next one builds on it.

Every element you draw rests on **evidence**; every disagreement between the sources is **drift**, reported as a finding for the user to settle. The board shows only the model, in domain language: evidence goes in the run's report, never onto the board (`BOARD.md`). You make no business decisions here: where the sources conflict, are silent, or look wrong, you write a finding.

## Input

`$ARGUMENTS` is `<domain> [step | all] [hints]`:

- **domain**: the domain or module name.
- **step**: one of the step names below. Without one, run the next step not yet extracted for this domain. `all` runs every remaining step in order, unattended.
- **hints**: anything else the user adds (paths, code layout, naming conventions). Use them, and check each against the repo; where a hint and the repo disagree, follow the repo and say so in the findings. Everything else, discover.

## Steps

Each step has its own file in [`stages/`](stages/). Read only the file of the step you are running.

| # | Step | Argument | File |
|---|---|---|---|
| 1 | Brainstorming | `brainstorming` | `stages/1-brainstorming.md` |
| 2 | The Plot | `plot` | `stages/2-plot.md` |
| 3 | The Story Board | `storyboard` | `stages/3-storyboard.md` |
| 4 | Identify Inputs | `inputs` | `stages/4-inputs.md` |
| 5 | Identify Outputs | `outputs` | `stages/5-outputs.md` |
| 6 | Apply Conway's Law | `conway` | `stages/6-conway.md` |
| 7 | Elaborate Scenarios | `scenarios` | `stages/7-scenarios.md` |

These are Event Modeling's own seven steps, the same as steps 1-7 of `event-modeling-workshop`.

A step builds on the ones before it, so it passes a **review gate** first: the step before it must be *reviewed* (in the region's status strip), meaning the user went through it in the matching `event-modeling-workshop` step. A step the region already holds from a workshop counts as reviewed.

- When the previous step is only *extracted*, say so, and offer two ways on: review it in the workshop first, or skip the gate for this run. Run only once the user picks one.
- `all` skips the gates by design: its steps end *extracted*, each waiting for review.
- When earlier steps are missing altogether, list them and ask whether to run them first.

## Shared reference

They define the model you build; every run reads them first (Locate):

- [`PATTERNS.md`](../../reference/PATTERNS.md): the 4 patterns, slices, GWT forms, information completeness.
- [`CHECKLIST.md`](../../reference/CHECKLIST.md): the critique checklist.
- [`BOARD.md`](../../reference/BOARD.md): finding the project board, its own state, regions, layout, notation, hygiene.

## Knowledge sources

Beyond specs and code, look for whatever else holds knowledge about the domain:

- **In the repository:** READMEs and `docs/`, ADRs, glossaries, layout notes in `AGENTS.md`, API and message contracts (OpenAPI, AsyncAPI, protobuf, JSON Schema), event catalogs, database schemas and migrations, diagrams.
- **Code knowledge graphs:** an existing graph from a tool such as graphify (`graphify-out/` with its report and graph file) or a similar index. Read its report, and query it (or its CLI, if installed) for callers, publishers and paths between symbols before grepping by hand.
- **Connected tools:** MCP servers and connectors in this session for wikis (Confluence, Notion, GitHub wiki), issue trackers, or code search. Use them read-only, limited to the domain.

These are **supporting sources**: they explain intent and history, and they often name things better than the code does. They never set an element's drift status; a claim found only in a supporting source becomes a *question* finding, and one that contradicts the spec or code becomes a *drift* finding citing it.

When a tool is installed but has no index yet (graphify with no graph, say), offer to build one at the scope check; building it is the user's call.

## Evidence, drift and findings

- **Evidence:** a code location (`path:line`, symbol name), an OpenSpec location (`openspec/specs/<capability>/spec.md` → `Requirement: …` / `Scenario: …`), or a supporting source (doc path, wiki URL, schema file, graph node). Tests count as code evidence. Evidence decides what you draw and file, and it's listed in the run's report.
- **Drift status**, one per element, kept in the report (Extension, `CHECKLIST.md`), never marked on the card. An element that deviates (anything but *both*) also gets a drift note in the notes area, saying what differs in business terms:
  - Facts are matched by meaning, not by name: an element whose spec and code use different names for the same fact (`ConnectorsSynced` in the spec, `ConnectorsRegistrySynced` in the code) has its status from what both say, and the name difference alone is a naming finding.
  - **both**: in a spec and in the code;
  - **spec-only**: specified, not found in the code;
  - **code-only**: in the code, not in any spec;
  - **pending**: in an active OpenSpec change (`openspec/changes/<change>/`, not archived), not yet in the specs. This wins over the other three; note whether the code already has it.
- **Findings** are drawn as problem or question notes, written in the model's terms with no reference to where they were found, and placed where they belong (`BOARD.md` → "Notes"). A drift reads as two behaviours that can't both hold ("! Drift: archiving a repository both does and doesn't withdraw its widgets"); a naming finding gives both names ("! Naming: also called *RepositoryUpdated*"). Types:
  - problems: *drift* (spec and code disagree, or only one has it), *gap* (an information completeness failure, or something missing), *smell* (a method rule from `CHECKLIST.md` the as-is code breaks);
  - questions: *question* (a business rule neither source settles), *term* (a candidate glossary term with its competing names; the glossary itself is settled with the user in the workshop).
- **Severity**, for every problem: *broken* (behavior lost or wrong: specified behavior absent from the code, a screen field nothing feeds), *drift* (the sources disagree but the behavior works), *naming* (a smell in names alone).

### What makes a finding

- **Evidence on each side.** Cite what each source says, or name what you searched and didn't find ("no handler for `repository.archived` in `src/**`"). File a finding only with that evidence in hand.
- **Draw first.** A finding never stands in for an element or arrow the evidence supports: when the evidence names a trigger, consumer or link, draw it. A gap is filed only when the search for it found nothing.
- **No quota.** File every finding the evidence supports, and only those. A step with no findings is a good result; report it as one.
- **Stable.** On a rerun, match each finding to the existing note about the same element saying the same thing, and keep its wording unless the evidence changed. A finding whose evidence is gone (fixed in the code or spec) is resolved: remove its note and list it in the report.

## A run

A run produces exactly two things: edits to the project board, and the report in chat. It writes nothing to the repository or anywhere else: harvest results, evidence and drafts stay in the conversation.

1. **Locate.** Note the plugin version (from its `plugin.json`); the run keeps the rules it started with. If the plugin is updated while the run is going, finish the run by the rules already read, report both versions, and leave the new rules to the next run. Read the shared reference. Find the project board as `BOARD.md` describes, and read this domain's region; its status strip gives the step states.
   *Done when:* you know the board, the region (or that it's new), the step to run, and that its review gate is passed or the user chose to skip it.
2. **Scope check**, on every run (the scope isn't stored, so each run resolves it again):
   - Resolve the domain to its OpenSpec capability folders under `openspec/specs/`, the active changes under `openspec/changes/` that touch it, and its code paths (application code, handlers, projections, subscribers, UI, tests). Use the `openspec` CLI if it is installed (check `openspec --help`); otherwise read the files. When the domain matches several candidates or none, list what you found and ask which one.
   - Survey the knowledge sources for the domain, and note the implementation language for the board's header line (`BOARD.md`).
   - Show the user the scope (spec files, changes, code paths, supporting sources, what sits just outside the boundary), any index worth building, the board and region the output goes to, and the step (or steps, for `all`) about to run. Ask them to confirm. When the region already has extracted steps, show the scope in one line instead, and ask only if it changed.
   *Done when:* the scope is confirmed. From here on, the run is unattended.
3. **Extract.** Read the step's file and do what it says. For its harvest, dispatch read-only Explore subagents in parallel (one per source: specs, code, supporting sources), each told the scope, the step's targets and the evidence format; if subagents are unavailable, do the passes yourself. Then reconcile, draw into the region (following `BOARD.md`), and file the findings the step raises, each in its place. Where the region already holds work for this step (a workshop model or an earlier run):
   - add drift notes for the matching elements, and add the missing elements;
   - keep findings the user already answered;
   - file each conflict with a workshop decision as a *drift* finding;
   - mark what changed since the last run.
   *Done when:* the step file's completion criterion is met.
4. **Record.** Mark the step *extracted* in the region's status strip, with the date.
   *Done when:* the status strip shows the step as *extracted*.
5. **Review.** Run the `event-model-review` skill for this domain (with the Skill tool). It reviews the region with an independent reviewer, fixes what needs no business decision, and reviews again until nothing fixable remains; its questions and as-is problems join this step's findings.
   *Done when:* the review's loop has ended, clean or with its stuck violations listed.

For `all`, repeat Extract, Record and Review for each remaining step in order, each meeting its own criterion before the next begins. Identify Inputs re-checks The Plot (its *Re-plot*), and the review after it covers The Plot again.

Every step ends with the **connectivity check** before Record: every element connected as its pattern requires (`CHECKLIST.md` → Broken chain, Information completeness). A break the evidence can close is drawn now, not filed.

## Report

End each run with, in this order:

1. the link to the project board, and the plugin version the run used (from its `plugin.json`), as the report's header;
2. what the step added: its elements, with counts per drift status, and the elements that deviate with their status;
3. findings: every new one, problems first (broken, then drift, then naming), then questions, each as its one line from the board plus its evidence on each side; the unchanged ones as a count; the resolved ones by their line. When there are no new findings, say so in one line;
4. the review: passes run, fixes applied per rule, and anything stuck;
5. what's next: review this step in the matching `event-modeling-workshop` step, which opens the gate for extracting the next one.
