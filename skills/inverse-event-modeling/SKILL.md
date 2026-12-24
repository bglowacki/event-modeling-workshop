---
name: "inverse-event-modeling"
description: "Inverse Event Modeling: build the event model from OpenSpec specs, code and other knowledge sources, for one domain, workflow by workflow and one Event Modeling step per run, then keep it current with drift runs against the commit it was built from."
argument-hint: "<domain> [workflow] [step | all | drift] [hints: paths, app URL, layout, naming]"
---

# Inverse Event Modeling

The name is Martin Dilger's: building the Event Model from the code instead of before it (eventmodelers.ai, *Inverse Event Modeling*). Modeling an existing system is the method's own idea too, whether it stores events or only state (`PATTERNS.md` → Existing systems).

Reverse-engineer the **as-is** event model of one domain from two primary sources, the OpenSpec specs (what the system should do) and the code (what it does), helped by every other knowledge source you can find. The model is built **workflow by workflow**, small enough for a person to verify, and within a workflow **one step per run**, in the order of Event Modeling's seven steps (the same as the `event-modeling-workshop` steps), so each step can be reviewed before the next one builds on it. Every extracted step records the commit it was built from (its **watermark**), and a **drift** run later brings the model up to date with what changed in the code since then.

Every element you draw rests on **evidence**; every disagreement between the sources is **drift**, reported as a finding for the user to settle. The board shows only the model, in domain language: evidence goes in the run's report, never onto the board (`BOARD.md`). You make no business decisions here: where the sources conflict, are silent, or look wrong, you write a finding.

## Input

`$ARGUMENTS` is `<domain> [workflow] [step | all | drift] [hints]`:

- **domain**: the domain or module name.
- **workflow**: one of the domain's workflows, as listed in its status strip. Without one: when the domain has no workflow list yet, run the **survey** (below); otherwise continue the first workflow that has a step left.
- **step**: one of the step names below. Without one, run the next step not yet extracted for the workflow. `all` runs every remaining step of the workflow in order, unattended. `drift` runs a **drift run** (below) for the workflow, or for every workflow when none is named.
- **hints**: anything else the user adds (paths, a URL of a running instance, code layout, naming conventions). Use them, and check each against the repo; where a hint and the repo disagree, follow the repo and say so in the findings. Everything else, discover.

## Workflows

A domain holds several workflows (in the canon's sense: the stories the system supports), and a whole domain at once is too much to verify. So:

- **Survey,** the first run in a domain: find the domain's high-level workflows from the code and the specs, each named in business terms (**Register owner and pets**, **Sync connectors from registry**). Cut them as `BOARD.md` → What a workflow is says, and:
  - triggers from several source systems that converge on one command each come in through their own translation view, all leading to that same command;
  - **merge check:** list each candidate's slices and apply the merging rule there before showing the list, and show its result.

  Show the list to the user with a line on what each covers and which candidates were merged, and agree it. In an unattended run, don't accept the list silently: merge conservatively (when in doubt, one workflow), draw only the status strip, and stop for the user to confirm the list before any workflow is extracted. Draw nothing but the region, its status strip as the workflow index (`BOARD.md` → What the board must answer), and, on a Whiteboard, the domain's lane and workflow frames in the **Landscape**.
- **Code boundaries,** also part of the survey: record the parts the code splits the domain into (packages, modules, ownership files such as CODEOWNERS, message topics), each named in business terms where the code allows. They are a hypothesis until Apply Conway's Law, shown from step 1 as event lanes titled `<part> (from code)`.
- **Each later run works on one workflow:** its events, screens, commands, views and specs only. Each workflow is a stretch of the region's timeline (`BOARD.md` → The picture), in the order a newcomer would meet them. An event belongs to the workflow whose command stores it; a view in another workflow that is fed by it names it (`from <event>`), and the board connects them. A workflow never redraws another's slices.
- A workflow found later is added to the list with the user's agreement.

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

A step builds on the ones before it, so it passes a **review gate** first: the step before it, in the same workflow, must be *reviewed* or *agreed* (in the region's status strip), meaning the user went through it, or made it, in the matching `event-modeling-workshop` step.

- When the previous step is only *extracted*, say so, and offer two ways on: review it in the workshop first, or skip the gate for this run. Run only once the user picks one.
- `all` skips the gates by design: its steps end *extracted*, each waiting for review.
- When earlier steps are missing altogether, list them and ask whether to run them first.

## Drift runs

`drift` keeps an extracted model current with the code, as a pick-and-choose review, never a silent rewrite.

1. **Baseline:** read the watermark of each extracted step of the workflow from the status strip. Without one, there is nothing to compare: run the extraction instead.
2. **Changes:** list what changed between the oldest watermark and `HEAD` in the workflow's scope: `git log` and `git diff` over its code paths, specs and active OpenSpec changes. Uncommitted changes are left out and mentioned in the report.
3. **Proposals:** map each change to the model, in business terms: an element to add, change or remove, a field gained or lost, a spec that no longer holds, a drift between spec and code. A change to a slice is a new version of it [WEM: Change Management]: name the slice, and what its *given*, its event or its view now holds. Where a step was *reviewed* or *agreed* in the workshop, the model is the agreed process: a change that departs from it is proposed both ways, *update the model* or *flag the code*, because the code may be the one that's wrong.
4. **Choose:** show the proposals as one numbered list, each one line, and let the user pick which to apply (AskUserQuestion with multiple choice when available, otherwise in plain text). Apply nothing unasked. In an unattended run, apply nothing: draw each proposal as a `! Drift:` note in the findings and list them in the report.
5. **Apply** the picked ones in one batch, run the connectivity check, and move the watermark of every step touched to `HEAD`. Proposals not picked stay as drift notes.
6. **Review:** run `event-model-review` for the domain, as after any extraction.

## Shared reference

They define the model you build; every run reads them first (Locate):

- [`PATTERNS.md`](../../reference/PATTERNS.md): the 4 patterns, slices, GWT forms, information completeness, existing systems.
- [`CHECKLIST.md`](../../reference/CHECKLIST.md): the critique checklist.
- [`BOARD.md`](../../reference/BOARD.md): finding the project board, its own state, regions, notation, hygiene.
- [`MODEL.md`](../../reference/MODEL.md) and `model.py` beside it: the outline a domain's model is kept in, and how to read it cheaply, change it and check it.

## Knowledge sources

Beyond specs and code, look for whatever else holds knowledge about the domain:

- **In the repository:** READMEs and `docs/`, ADRs, glossaries, layout notes in `AGENTS.md`, API and message contracts (OpenAPI, AsyncAPI, protobuf, JSON Schema), event catalogs, database schemas and migrations, diagrams.
- **Code knowledge graphs:** an existing graph from a tool such as graphify (`graphify-out/` with its report and graph file) or a similar index. Read its report, and query it (or its CLI, if installed) for callers, publishers and paths between symbols before grepping by hand.
- **Connected tools:** MCP servers and connectors in this session for wikis (Confluence, Notion, GitHub wiki), issue trackers, or code search. Use them read-only, limited to the domain.

These are **supporting sources**: they explain intent and history, and they often name things better than the code does. They never set an element's drift status; a claim found only in a supporting source becomes a *question* finding, and one that contradicts the spec or code becomes a *drift* finding citing it.

When a tool is installed but has no index yet (graphify with no graph, say), offer to build one at the scope check; building it is the user's call.

## Evidence, drift and findings

### Evidence

A code location (`path:line`, symbol name), an OpenSpec location (`openspec/specs/<capability>/spec.md` → `Requirement: …` / `Scenario: …`), or a supporting source (doc path, wiki URL, schema file, graph node). Tests count as code evidence. Evidence decides what you draw and file, and it's listed in the run's report.

### Drift status

One per element, kept in the report (`CHECKLIST.md` → Extension), never marked on the card. An element that deviates (anything but *both*) also gets a drift note in the findings, saying what differs in business terms.

- **both**: in a spec and in the code;
- **spec-only**: specified, not found in the code;
- **code-only**: in the code, not in any spec;
- **pending**: in an active OpenSpec change (`openspec/changes/<change>/`, not archived), not yet in the specs. This wins over the other three; note whether the code already has it.

Facts are matched by meaning, not by name: an element whose spec and code use different names for the same fact (`ConnectorsSynced` in the spec, `ConnectorsRegistrySynced` in the code) has its status from what both say, and the name difference alone is a naming finding. When a domain has no specs at all, everything is *code-only*: say so once, in a note about the whole domain, instead of a drift note per element.

### Findings

Findings are drawn as problem or question notes, written in the model's terms with no reference to where they were found, and placed where they belong (`BOARD.md` → Findings).

- **Problems,** each note starting with its type:
  - `! Drift:` spec and code disagree, or only one has it. It reads as two behaviours that can't both hold ("! Drift: archiving a repository both does and doesn't withdraw its widgets").
  - `! Gap:` an information completeness failure, or something a source asks for that is missing.
  - `! Naming:` a name that isn't business language, or two names for one thing; it gives both ("! Naming: also called *RepositoryUpdated*").
  - `! Smell:` a sign of a design problem, raised by `event-model-smells` after it investigated; this skill files none itself.
- **Questions:** a business rule neither source settles, or a candidate glossary term with its competing names (the glossary itself is settled with the user in the workshop).

What makes a finding:

- **Evidence on each side.** Cite what each source says, or name what you searched and didn't find ("no handler for `repository.archived` in `src/**`"). File a finding only with that evidence in hand.
- **Draw first.** A finding never stands in for an element or arrow the evidence supports: when the evidence names a trigger, consumer or link, draw it. A gap is filed only when the search for it found nothing.
- **No quota.** File every finding the evidence supports, and only those. A step with no findings is a good result; report it as one.
- **Stable.** On a rerun, match each finding to the existing note about the same element saying the same thing, and keep its wording unless the evidence changed. A finding whose evidence is gone (fixed in the code or spec) is resolved: remove its note and list it in the report.

## A run

A run produces exactly two things: edits to the project board, and the report in chat. It writes nothing to the repository or anywhere else: harvest results, evidence and drafts stay in the conversation.

1. **Locate.** Fix the run's **date** (today, once) and read `HEAD` once: every step this run records uses that date, and its own watermark from `HEAD` at its Record. Note the plugin version (from its `plugin.json`); the run keeps the rules it started with. If the plugin is updated while the run is going, finish the run by the rules already read, report both versions, and leave the new rules to the next run. Read the shared reference. Find the project board as `BOARD.md` describes, and read its overview and, where that is short, this domain's brief (`MODEL.md` → Reading it cheaply); each workflow's status gives the step states.
   *Done when:* you know the board, the region (or that it's new), the step to run, and that its review gate is passed or the user chose to skip it.
2. **Scope check**, on every run (the scope isn't stored, so each run resolves it again):
   - Resolve the domain to its OpenSpec capability folders under `openspec/specs/`, the active changes under `openspec/changes/` that touch it, and its code paths (application code, handlers, projections, subscribers, UI, tests). Use the `openspec` CLI if it is installed (check `openspec --help`); otherwise read the files. When the domain matches several candidates or none, list what you found and ask which one.
   - Survey the knowledge sources for the domain, and note the implementation language (`language:` in the outline).
   - Ask once for the frontend: its repository path when it lives outside this repo (a monorepo path when inside), and whether a running instance can be explored (a URL, and whether the user will sign in); the Story Board uses it (`stages/3-storyboard.md`). A URL given as a hint answers this.
   - Show the user the scope (spec files, changes, code paths, supporting sources, what sits just outside the boundary), any index worth building, the board and region the output goes to, the workflow, and the step (or steps, for `all`) about to run. Ask them to confirm. When the region already has extracted steps, show the scope in one line instead, and ask only if it changed.
   *Done when:* the scope is confirmed. From here on, the run is unattended.
3. **Extract.** Read the step's file and do what it says. For its harvest, dispatch read-only Explore subagents in parallel (one per source: specs, code, supporting sources), each told the scope, the step's targets and the evidence format; if subagents are unavailable, do the passes yourself. One that needs to know what the model holds gets the outline's path and the `model.py` command for its part, never a pasted model. Then reconcile, and draw as `MODEL.md` → Changing it says: add this step's results to the domain's outline, save it, fix its warnings, put it on the board. When the save gate stops it, go by the evidence, since there is nobody to ask: `--remove` only what the sources show is gone, `--open` only what they leave unsettled, each with its finding. A part of a slice that the code really lacks (a command nobody sends) is a `???` with its gap note. File the findings the step raises as notes under what they are about. Where the region already holds work for this step (a workshop model or an earlier run):
   - add drift notes for the matching elements, and add the missing elements;
   - keep findings the user already answered;
   - file each conflict with a workshop decision as a *drift* finding;
   - mark what changed since the last run.
   *Done when:* the step file's completion criterion is met.
4. **Record.** Set each slice's **status** in the model from its evidence: *done* when the code has it (drift status both or code-only), *planned* when only a spec or an agreed model has it, *in progress* when an active OpenSpec change adds it or the code has only part of it (a command nothing sends, a page that says TODO). An outside event has none: it's no work of ours. Mark the step *extracted* in the workflow's `status`, with the date and the **watermark**: the short commit hash of `HEAD` the run read (`git rev-parse --short HEAD`), followed by `+` when the working tree had uncommitted changes in scope.
   Then bring the workflow's purpose and **summary** up to date with what this step found, and on a Whiteboard the **Landscape** (crossing events from Identify Inputs on); a summary that can't be written in three to five lines is a sign the step isn't understood, reported as such.
   On a Whiteboard, then the **budget check:** when `layout.py`'s `budget` isn't `ok`, say so in the report and propose the split `WHITEBOARD.md` → Hygiene describes before the next run; when it says the write would pass what a Whiteboard holds, don't write: stop, report the count, and ask.
   *Done when:* the workflow's status shows the step as *extracted* with its date and watermark, and on a Whiteboard the budget is checked.
5. **Review.** Run the `event-model-review` skill for this domain (with the Skill tool). It reviews the region with an independent reviewer, fixes what needs no business decision, and reviews again until nothing fixable remains; its questions and as-is problems join this step's findings.
   Then run the `event-model-smells` skill for this domain and workflow: it looks for signs of design problems in what the step drew, investigates each before raising it, and adds what stands as questions.
   *Done when:* the review's loop has ended, clean or with its stuck violations listed, and the smells run has reported.

For `all`, repeat Extract, Record and Review for each remaining step in order, each meeting its own criterion before the next begins. Identify Inputs re-checks The Plot (its *Re-plot*), and the review after it covers The Plot again.

Every step ends with the **connectivity check** before Record: `model.py check --observe` gives no warnings (it knows from the workflow's status which connections the step should already have), and its observations have been looked at: each is explained by the evidence, closed by drawing what was missed, or filed. A break the evidence can close is drawn now, not filed. On a board with other domains, `check` with their outlines beside this one also gives no **end without a match** (`CHECKLIST.md` → Between domains) that comes from a mistake in this outline; one that the code of both really has is filed as a `! Gap:` at the end where it shows.

## Report

End each run with, in this order:

1. the link to the project board, the workflow, the watermark, and the plugin version the run used (from its `plugin.json`), as the report's header;
2. what the step added: its elements, with counts per drift status, and the elements that deviate with their status; the slices per status (planned, in progress, done); by name, what a save took out (`--remove`) or left open (`--open`);
3. findings: every new one, problems first (gap, drift, smell, naming), then questions, each as its one line from the board plus its evidence on each side; the unchanged ones as a count; the resolved ones by their line. When there are no new findings, say so in one line;
4. the review: passes run, fixes applied per rule, and anything stuck; then the smells: what stands and what was cleared;
5. what's next: review this step in the matching `event-modeling-workshop` step, which opens the gate for extracting the next one; after a survey, the workflow to start with.

A drift run reports instead: the baseline and `HEAD`, the proposals with which were applied, which became drift notes, and the review.
