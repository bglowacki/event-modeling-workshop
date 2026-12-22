# event-modeling-workshop

Five Claude skills, plus a reviewer agent, for [Event Modeling](https://eventmodeling.org/) (Adam Dymitruk's method) of real systems:

| Skill | What it does |
|---|---|
| `event-modeling-workshop` | You and Claude build the model together, one step per session, on one board that grows incrementally. |
| `/inverse-event-modeling <domain> [workflow] [step \| all \| drift] [hints]` | Claude builds the as-is model of **one domain** from its OpenSpec specs and code, **workflow by workflow and one Event Modeling step per run**, records the commit it was built from, and later proposes updates from what changed since. |
| `event-model-review <domain> [report-only \| migrate]` | An independent reviewer agent checks the region against Event Modeling's rules; what needs no business decision is fixed, then reviewed again, until nothing fixable remains. Runs automatically after every extraction step, and report-only at the end of each workshop session. `migrate` brings a region drawn by an older version to the current notation. |
| `event-model-smells <domain> [workflow] [category]` | Claude looks at a domain's model for signs of design problems (a command with several intentions, data-change events, a processor that decides…), **investigates each one before raising it**, and turns what stands into questions for the team. Runs after extraction or a workshop session, or by itself. |
| `event-model-board-query [domain] [workflow] [kind]` | Claude lists what is noted on a board: findings, open questions, assumptions, placeholders, accepted smells or specs, and the sticky notes people added themselves. Read-only, and it asks the board only for those notes instead of reading every element. |

They work together, step by step: extract a step (which reviews and fixes itself), review it with the user in the matching workshop step, then extract the next.

## What is the method, and what is ours

The skills follow Event Modeling as its author describes it, and say so rule by rule: [`reference/PATTERNS.md`](reference/PATTERNS.md) holds the method, each rule with its source ([*What is it?*](https://eventmodeling.org/posts/what-is-event-modeling/), [*Traditional Systems*](https://eventmodeling.org/posts/event-modeling-traditional-systems/), the [cheat sheet](https://eventmodeling.org/posts/event-modeling-cheatsheet/)). Whatever we add is in [`reference/CHECKLIST.md`](reference/CHECKLIST.md) → Extension, with the reason we keep it, and is drawn apart from the model:

- **a region per domain** on one project board, with a **Landscape** of what crosses between them;
- **findings** (problems, open questions, assumptions) in a band of their own, and grey `???` **placeholders** for what is missing or has no name yet;
- a **workflow index** with each step's state, and a **summary card** per workflow;
- **slice status**, and the action **pills** on the wireframes;
- for models built from code: **drift** between specs and code, **watermarks**, and names and part lanes taken from the code until the workshop settles them;
- **smells**: signs of a design problem, each investigated first and then asked as a question.

## event-modeling-workshop

- **You propose, Claude critiques** (Coach mode, the default), or Claude drafts and you attack it (Pair), or you dictate (Scribe).
- **One step per session**, following Event Modeling's seven steps (Brainstorming → The Plot → The Story Board → Identify Inputs → Identify Outputs → Apply Conway's Law → Elaborate Scenarios), plus Setup and an optional Model → code, each ending on an explicit completion criterion.
- **Coaching in rounds, assumptions and reversals:** in Coach mode Claude drafts its own answer privately, then leads each step through small rounds of questions, one lens at a time (what goes right, what goes wrong, validation, what matters to the business…), with an expected range instead of a minimum count, and shows its reference at the end of the step; blocking questions can get a marked assumption; a reversed decision triggers a knock-on check.
- **A durable record**: the board, a session log, and a glossary and ADRs via `domain-modeling`, kept in the system's repo or in claude.ai Project docs.

## inverse-event-modeling

Named after Martin Dilger's *Inverse Event Modeling*: the event model built from the code, then kept true to it.

```
/inverse-event-modeling connectors                                # first run: survey the domain's workflows
/inverse-event-modeling connectors "Sync connectors from registry" # next step of that workflow
/inverse-event-modeling connectors "Sync connectors from registry" storyboard https://staging.example.com
/inverse-event-modeling connectors "Sync connectors from registry" all
/inverse-event-modeling connectors drift                           # changes since the watermarks, pick what to apply
```

- **Survey first:** the first run lists the domain's workflows for you to agree. Each later run takes **one workflow**, small enough to verify, one Event Modeling step at a time (`brainstorming` → `plot` → `storyboard` → `inputs` → `outputs` → `conway` → `scenarios`), or `all` of them unattended.
- **Review gates:** a step is extracted only once the one before it in the same workflow was *reviewed* in the workshop (or you skip the gate explicitly).
- **Watermarks:** each extracted step records the commit it was built from, in the region's status strip.
- **Drift runs:** `drift` reads what changed since the watermarks and proposes model changes in business terms; you pick which to apply. Where the workshop already agreed the model, a change is offered both ways: update the model, or flag the code.
- **Running system:** give a URL and the Story Board walks it read-only, using screenshots as wireframes.
- **Systems that store only state** are modeled too: every row that changes is something that happened in the business.
- **Evidence and drift status** (`both`, `spec-only`, `code-only`, `pending`) are in each run's report; deviations show as drift notes in the findings. The board shows only the model, in domain language, with names taken from the code until the workshop settles business names.
- **Supporting sources** it finds (docs, ADRs, API/message contracts, schemas, event catalogs, a graphify graph, connected wikis or trackers) add evidence and questions but never decide drift.
- It writes only to the project board and the chat. It makes no business decisions; those go to the workshop.

## Example and tests

[`examples/order-demo/`](examples/order-demo/) is a complete model of a well-known demo project (fraktalio's `order-demo`), with the board the layout script draws from it ([`board.html`](examples/order-demo/board.html)). `python3 tests/test_layout.py` runs the layout script's tests against it.

## Install (Claude Code)

From inside a Claude Code session:

```
/plugin marketplace add bglowacki/event-modeling-workshop
/plugin install event-modeling-workshop@event-modeling-workshop
```

To update: `/plugin marketplace update event-modeling-workshop`.

## Install (claude.ai)

Add the whole plugin: on the [Plugins page](https://claude.ai/plugins), **Add** › **Add marketplace**, enter `bglowacki/event-modeling-workshop`, then add the plugin from it. New versions sync from the repository. It then works in chat and, on the same account, in Cowork and Claude Code. Chat doesn't load a plugin's agents: there the review gives the reviewer's instructions to a general agent, or does the review itself and says so.

To add single skills instead, build a package per skill (each bundles the shared `reference/` files) and upload it with **Add** › **Upload plugin**:

```bash
scripts/build-claude-ai-zips.sh   # writes dist/<skill>.zip
```

If you uploaded a skill from this repository before, remove that copy: an uploaded skill isn't updated, and two skills of one name compete.

## Recommended companion plugin

The skills use several from [mattpocock/skills](https://github.com/mattpocock/skills): `grilling`, `domain-modeling`, `research`, `prototype` and `tdd`, plus the user-run `/to-tickets`, `/to-questionnaire` and `/handoff`. Install it alongside:

```
/plugin install mattpocock-skills@claude-plugins-official
```

Its `domain-modeling` skill owns the glossary and ADRs (file names, format, when to write one). Without the plugin, the skills still run; Claude does the same work inline.

## The board

All skills share **one project board** per project (`Event model: <project>`), found by searching your artifacts for it (or from a link you give), and created only when none exists. Each domain is its own region on it, named after the domain alone (e.g. **Source Control**).

The picture is Event Modeling's: time left to right on **one timeline**, wireframes and processors at the top, commands and views in the middle, events at the bottom, swimlanes for people and for the parts teams own, vertical slices, Given/When/Then per command or view. The region's workflows follow each other along the timeline; a separate block per workflow is drawn only when you ask for it. Cards carry names; the fields are in the specs, with example values.

Every position is computed by `reference/layout.py` from a description of the model, so runs are repeatable and reviews never argue about placement. The model itself is saved on the board, and the next run starts from it. The board kind is picked when the board is created:

- **Whiteboard artifact** wherever the Whiteboard type is available (claude.ai, the desktop app, and Claude Code): a canvas you can also edit directly. What you change by hand is found on the next run and taken into the model; your sticky notes and comments are read and left alone.
- **HTML artifact** (fallback when no Whiteboard type is available): the same drawing on one self-contained page, republished in place. It is for looking at, not for editing; its *Copy as prompt* button copies the model, to continue in another session. Publishing any artifact from Claude Code needs a claude.ai login (`/login`); see [the Claude Code artifacts docs](https://code.claude.com/docs/en/artifacts).
- **Without artifacts**, the board stays a local HTML file you open in a browser.

## Layout

```
skills/event-modeling-workshop/SKILL.md
skills/inverse-event-modeling/SKILL.md
skills/inverse-event-modeling/stages/   one file per Event Modeling step
skills/event-model-review/SKILL.md
skills/event-model-smells/SKILL.md
skills/event-model-board-query/SKILL.md
agents/event-model-reviewer.md         the independent, read-only reviewer
reference/      shared by all skills: PATTERNS (the method), CHECKLIST (the rulebook), SMELLS, BOARD, LAYOUT + layout.py, HTML-BOARD + render_html.py
examples/       a complete model of a demo project and its board
tests/          tests of the layout script
scripts/        packages single skills for claude.ai
GLOSSARY.md     the skills' own vocabulary; use these terms when editing them
```

## License

MIT
