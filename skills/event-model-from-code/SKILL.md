---
name: "event-model-from-code"
description: "Event model from OpenSpec specs, code and other knowledge sources, for one domain: an as-is board with evidence per element, plus drift findings."
argument-hint: "<domain or module> [hints: paths, layout, naming]"
disable-model-invocation: true
---

# Event model from code

Reverse-engineer the **as-is** event model of one domain from two primary sources, the OpenSpec specs (what the system should do) and the code (what it does), helped by every other knowledge source you can find. Every element you draw carries **evidence**; every disagreement between the sources is **drift**, reported as a finding for the user to settle, typically in an `event-modeling-workshop` session.

You make no business decisions here. Where the sources conflict, are silent, or look wrong, you write a finding.

## Input

`$ARGUMENTS` holds the domain or module name, optionally followed by hints from the user: paths, the code layout, naming conventions, anything else about the repo. Use the hints, and check each against the repo; where a hint and the repo disagree, follow the repo and say so in the findings. Everything else, discover.

## Shared reference

Read these first; they define the model you build:

- [`PATTERNS.md`](../../reference/PATTERNS.md): the 4 patterns, slices, GWT forms, information completeness.
- [`CHECKLIST.md`](../../reference/CHECKLIST.md): the critique checklist.
- [`BOARD.md`](../../reference/BOARD.md): board kind, conventions, hygiene.

## Knowledge sources

Beyond specs and code, look for whatever else holds knowledge about the domain, and use what you find:

- **In the repository:** READMEs and `docs/`, ADRs, glossaries, layout notes in `AGENTS.md`, API and message contracts (OpenAPI, AsyncAPI, protobuf, JSON Schema), event catalogs, database schemas and migrations, diagrams.
- **Code knowledge graphs:** an existing graph from a tool such as graphify (`graphify-out/` with its report and graph file) or a similar index. Read its report, and query it (or its CLI, if installed) for callers, publishers and paths between symbols before grepping by hand.
- **Connected tools:** MCP servers and connectors in this session for wikis (Confluence, Notion, GitHub wiki), issue trackers, or code search. Use them read-only, limited to the domain.

These are **supporting sources**: they explain intent and history, and they often name things better than the code does. They never set an element's drift status; a claim found only in a supporting source becomes a *question* finding, and one that contradicts the spec or code becomes a *drift* finding citing it.

When a tool is installed but has no index yet (graphify with no graph, say), offer to build one at the scope check; building it is the user's call.

## Evidence and drift

- **Evidence:** a code location (`path:line`, symbol name), an OpenSpec location (`openspec/specs/<capability>/spec.md` → `Requirement: …` / `Scenario: …`), or a supporting source (doc path, wiki URL, schema file, graph node). Tests count as code evidence.
- **Drift status**, one per element:
  - **both**: in a spec and in the code;
  - **spec-only**: specified, not found in the code;
  - **code-only**: in the code, not in any spec;
  - **pending**: in an active OpenSpec change (`openspec/changes/<change>/`, not archived), not yet in the specs. This wins over the other three; note whether the code already has it.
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

0. **Scope.** Resolve the domain to its OpenSpec capability folders under `openspec/specs/`, the active changes under `openspec/changes/` that touch it, and its code paths (application code, handlers, projections, subscribers, tests). Use the `openspec` CLI if it is installed (check `openspec --help`); otherwise read the files. When the argument matches several domains or none, list the candidates you found and ask which one. Then survey the knowledge sources (see above) for the domain.
   Check that Artifact can publish here (list its types: is there a Whiteboard, a Docs type?). Show the user the scope (spec files, changes, code paths, the supporting sources found, what sits just outside the boundary), any index worth building, and where the output will go, and ask them to confirm. From here on, run unattended.
   *Done when:* the user has confirmed the scope.
1. **Harvest.** Dispatch read-only Explore subagents in parallel, each told the scope and the evidence format, each returning an inventory:
   - **Specs:** every Requirement and Scenario in scope; the commands implied by WHEN clauses, the facts implied by THEN clauses, the views implied by what users see; ADDED / MODIFIED / REMOVED requirements from active changes, tagged with the change.
   - **Code:** event types and everything that publishes or persists them; command handlers, endpoints and CLI entry points; read models, projections and queries; subscribers, process managers, schedulers and webhook handlers; tests that exercise them.
   - **Supporting sources:** the confirmed docs, contracts, schemas, graph and connected tools: named concepts, events and messages, flows, past decisions.
   If subagents are unavailable, do the passes yourself, one after the other.
   *Done when:* every handler, publisher, subscriber, projection and spec scenario in scope appears in an inventory with evidence, and every confirmed supporting source has been read.
2. **Reconcile.** Match spec elements to code elements by meaning, not by name alone, and give each element its drift status. Attach supporting-source evidence where it matches, and file the *question* and *drift* findings it raises. Name elements by the critique checklist's rules; when the code's name breaks one (`RepositoryUpdated`), keep the code name as evidence, propose a better name, and file a *smell*.
   *Done when:* every element has exactly one drift status, and every mismatch is a *drift* finding.
3. **Assemble.** Place the elements on a timeline, in lanes, and in slices per `PATTERNS.md`. Anything outside the domain appears only at the boundary, as an external lane or a translation.
   *Done when:* every element sits in a column, a lane and exactly one slice.
4. **GWT.** For each slice, write GWT from its OpenSpec scenarios (WHEN → When, THEN → Then, preconditions → Given events) and from its tests.
   *Done when:* every slice has GWT from a scenario or a test, or a *gap* finding saying it has none.
5. **Check.** Run the information completeness rule and the critique checklist over the assembled model.
   *Done when:* every untraced field is a *gap*, and every checklist hit is a *smell* (one per hit, merged with the naming smells from Step 2).
6. **Publish.** Create or update the board (following `BOARD.md`) and the model document. On a rerun for the same domain, update both in place, keep findings the user already answered, and mark what changed since the last run.
   *Done when:* both are published, every board card has a drift tag and evidence in the inventory, and every finding has a type and evidence.

## Report

End with a short summary and the links to both artifacts: the counts per drift status, the number of findings per type, the 3-5 findings that matter most, and the next step. Suggest running `event-modeling-workshop` on this domain to settle the findings.
