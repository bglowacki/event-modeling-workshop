# event-modeling-workshop

Four Claude skills, plus a reviewer agent, for [Event Modeling](https://eventmodeling.org/) (Adam Dymitruk's method) of real systems:

| Skill | What it does |
|---|---|
| `event-modeling-workshop` | You and Claude build the model together, one step per session, on one board that grows incrementally. |
| `/inverse-event-modeling <domain> [workflow] [step \| all \| drift] [hints]` | Claude builds the as-is model of **one domain** from its OpenSpec specs and code, **workflow by workflow and one Event Modeling step per run**, records the commit it was built from, and later proposes updates from what changed since. |
| `event-model-review <domain> [report-only]` | An independent reviewer agent checks the region against Event Modeling's rules; what needs no business decision is fixed, then reviewed again, until nothing fixable remains. Runs automatically after every extraction step, and report-only at the end of each workshop session. |
| `event-model-smells <domain> [workflow] [category]` | Claude looks at a domain's model for signs of design problems (a command with several intentions, data-change events, a processor that decides…), **investigates each one before raising it**, and turns what stands into questions for the team. Runs after extraction or a workshop session, or by itself. |
| `event-model-board-query [domain] [workflow] [kind]` | Claude lists what is noted on a board: findings, open questions, assumptions, placeholders, accepted smells or specs. Read-only, and it asks the board only for those notes instead of reading every element. |

They work together, step by step: extract a step (which reviews and fixes itself), review it with the user in the matching workshop step, then extract the next.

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
- **Evidence and drift status** (`both`, `spec-only`, `code-only`, `pending`) are in each run's report; deviations show as drift notes in the findings area. The board shows only the model, in domain language, with names taken from the code until the workshop settles business names.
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

Each skill is uploaded separately as a zip under Settings → Capabilities → Skills. Build the zips (they bundle the shared `reference/` files) with:

```bash
scripts/build-claude-ai-zips.sh   # writes dist/<skill>.zip
```

## Recommended companion plugin

Both skills compose skills from [mattpocock/skills](https://github.com/mattpocock/skills): `grilling`, `domain-modeling`, `research`, `prototype` and `tdd`, plus the user-run `/to-tickets`, `/to-questionnaire` and `/handoff`. Install it alongside and keep it up to date:

```bash
claude plugins install mattpocock-skills
```

Its `domain-modeling` skill owns the glossary and ADRs (file names, format, when to write one). Without the plugin, the skills still run; Claude does the same work inline.

## Canvas

Both skills share **one project board** per project (`Event model: <project>`), found by searching your artifacts for it (or from a link you give), and created only when none exists. Each domain is its own model, in its own region named after the domain alone (e.g. **Source Control**). The board follows Event Modeling as eventmodeling.org defines it: time left to right, wireframes and processors at the top, commands and views in the middle, events at the bottom, swimlanes for people and for the parts teams own, vertical slices, Given/When/Then per command or view. `reference/PATTERNS.md` cites the source of every method rule. What the skills add (problem, question and assumption notes, `???` placeholders, the status strip) is a documented extension, kept apart from the model and listed separately in the legend. Each workflow of a domain is its own block: a blueprint (names only), its findings right under it, and its specs under the slices they specify (specification by example, with the fields). On a Whiteboard every position is computed by `reference/layout.py` from a description of the model, so runs are repeatable and reviews never argue about placement. The board kind is picked when the board is created:

- **Whiteboard artifact** wherever the Whiteboard type is available (claude.ai, the desktop app, and Claude Code): a canvas you can also edit directly.
- **HTML artifact** (fallback when no Whiteboard type is available): the model drawn as SVG on one self-contained page, published to a claude.ai URL and republished in place. A "Copy as prompt" button exports the board so your hand edits can go back into the session. Publishing any artifact from Claude Code needs a claude.ai login (`/login`) on a Pro, Max, Team or Enterprise plan; see [the Claude Code artifacts docs](https://code.claude.com/docs/en/artifacts).
- **Without artifacts**, the board stays a local HTML file you open in a browser.

## Layout

```
skills/event-modeling-workshop/SKILL.md
skills/inverse-event-modeling/SKILL.md
skills/inverse-event-modeling/stages/   one file per Event Modeling step
skills/event-model-review/SKILL.md
agents/event-model-reviewer.md         the independent, read-only reviewer
reference/      shared by all skills: PATTERNS (the method), CHECKLIST (the rulebook), SMELLS, BOARD, LAYOUT + layout.py, HTML-BOARD
examples/       a complete model of a demo project and its board
tests/          tests of the layout script
GLOSSARY.md     the skills' own vocabulary; use these terms when editing them
```

## License

MIT
