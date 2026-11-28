---
name: "event-model-from-code"
description: "Event model from OpenSpec specs and code, for one domain: an as-is board with evidence per element, plus drift findings."
argument-hint: "<domain or module> [hints: paths, layout, naming]"
disable-model-invocation: true
---

# Event model from code

Reverse-engineer the **as-is** event model of one domain from two sources: the OpenSpec specs (what the system should do) and the code (what it does). Every element you draw carries **evidence**; every disagreement between the sources is **drift**, reported as a finding for the user to settle, typically in an `event-modeling-workshop` session.

You make no business decisions here. Where the sources conflict, are silent, or look wrong, you write a finding.

## Input

`$ARGUMENTS` holds the domain or module name, optionally followed by hints from the user: paths, the code layout, naming conventions, anything else about the repo. Use the hints, and check each against the repo; where a hint and the repo disagree, follow the repo and say so in the findings. Also read any layout notes in `AGENTS.md` / `CLAUDE.md`. Everything else, discover.

## Shared reference

Read these before Step 1; they define the model you build:

- [`PATTERNS.md`](../../reference/PATTERNS.md): the 4 patterns, slices, GWT forms, information completeness.
- [`CHECKLIST.md`](../../reference/CHECKLIST.md): the critique checklist.
- [`BOARD.md`](../../reference/BOARD.md): board kind, conventions, hygiene.

## Evidence and drift

- **Evidence:** a code location (`path:line`, symbol name) or an OpenSpec location (`openspec/specs/<capability>/spec.md` → `Requirement: …` / `Scenario: …`). Tests count as code evidence.
- **Drift status**, one per element:
  - **both**: in a spec and in the code;
  - **spec-only**: specified, not found in the code;
  - **code-only**: in the code, not in any spec;
  - **pending**: in an active OpenSpec change (`openspec/changes/<change>/`, not archived), not yet in the specs.
- On the board, mark each card's status with a corner tag (`both`, `spec-only`, `code-only`, `pending: <change>`) next to the colors from `BOARD.md`.

## Output

Two artifacts, so the model lives where the user can view, share and comment on it:

- **Board**, titled `Event model: <domain> (as-is)`, as `BOARD.md` describes.
- **Model document**, titled `Event model: <domain>, inventory and findings`: a Docs artifact when Artifact lists that type, otherwise a Markdown page published as an artifact. Its header is the board's pointer (`BOARD.md`). Two sections:
  - *Inventory*: events, commands, views, automations, translations and slices, each with fields, drift status and evidence.
  - *Findings*: one entry per finding, with a type, the evidence on each side, and a question for the user where one is needed. Types: *drift* (spec and code disagree, or only one has it), *gap* (an information completeness failure), *smell* (a `CHECKLIST.md` item), *question* (a business rule neither source settles), *term* (a candidate glossary term with its competing names; the glossary itself is settled with the user in the workshop).

To find them again on a rerun, have Artifact list artifacts matching those titles.

When the session can't publish artifacts, say so at the scope check and propose the same content as files under `docs/event-model/<domain>/` (the board as a local HTML file per `BOARD.md`, `model.md`, `findings.md`). Use files once the user agrees.

## Steps

0. **Scope.** Resolve the domain to its OpenSpec capability folders under `openspec/specs/`, the active changes under `openspec/changes/` that touch it, and its code paths (application code, handlers, projections, subscribers, tests). Use the `openspec` CLI if it is installed (check `openspec --help`); otherwise read the files. When the argument matches several domains or none, list the candidates you found and ask which one.
   Check that Artifact can publish here (list its types: is there a Whiteboard, a Docs type?). Show the user the scope (spec files, changes, code paths, what sits just outside the boundary) and where the output will go, and ask them to confirm. From here on, run unattended.
   *Done when:* the user has confirmed the scope.
1. **Harvest.** Dispatch two read-only Explore subagents in parallel, each told the scope and the evidence format, each returning an inventory:
   - **Specs:** every Requirement and Scenario in scope; the commands implied by WHEN clauses, the facts implied by THEN clauses, the views implied by what users see; ADDED / MODIFIED / REMOVED requirements from active changes, tagged with the change.
   - **Code:** event types and everything that publishes or persists them; command handlers, endpoints and CLI entry points; read models, projections and queries; subscribers, process managers, schedulers and webhook handlers; tests that exercise them.
   If subagents are unavailable, do both passes yourself, one after the other.
   *Done when:* every handler, publisher, subscriber, projection and spec scenario in scope appears in an inventory with evidence.
2. **Reconcile.** Match spec elements to code elements by meaning, not by name alone, and give each element its drift status. Name elements by the critique checklist's rules; when the code's name breaks one (`RepositoryUpdated`), keep the code name as evidence, propose a better name, and file a *smell*.
   *Done when:* every element has exactly one drift status, and every mismatch is a *drift* finding.
3. **Assemble.** Place the elements on a timeline, in lanes, and in slices per `PATTERNS.md`. Anything outside the domain appears only at the boundary, as an external lane or a translation.
   *Done when:* every element sits in a column, a lane and exactly one slice.
4. **GWT.** For each slice, write GWT from its OpenSpec scenarios (WHEN → When, THEN → Then, preconditions → Given events) and from its tests.
   *Done when:* every slice has GWT from a scenario or a test, or a *gap* finding saying it has none.
5. **Check.** Run the information completeness rule and the critique checklist over the whole model.
   *Done when:* every untraced field is a *gap*, and every checklist hit is a *smell*.
6. **Publish.** Create or update the board (following `BOARD.md`) and the model document. On a rerun for the same domain, update both in place, keep findings the user already answered, and mark what changed since the last run.
   *Done when:* both are published, every board card has a drift tag and evidence in the inventory, and every finding has a type and evidence.

## Report

End with a short summary and the links to both artifacts: the counts per drift status, the number of findings per type, the 3-5 findings that matter most, and the next step. Suggest running `event-modeling-workshop` on this domain to settle the findings.
