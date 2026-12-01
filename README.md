# event-modeling-workshop

Three Claude skills, plus a reviewer agent, for [Event Modeling](https://eventmodeling.org/) (Adam Dymitruk's method) of real systems:

| Skill | What it does |
|---|---|
| `event-modeling-workshop` | You and Claude build the model together, one step per session, on one board that grows incrementally. |
| `/event-model-from-code <domain> [step \| all] [hints]` | Claude reverse-engineers the as-is model of **one domain** from its OpenSpec specs and its code, **one Event Modeling step per run** (Brainstorming … Elaborate Scenarios), with drift findings where spec and code disagree and the evidence in each run's report. |
| `event-model-review <domain> [report-only]` | An independent reviewer agent checks the region against Event Modeling's rules; what needs no business decision is fixed, then reviewed again, until nothing fixable remains. Runs automatically after every extraction step, and report-only at the end of each workshop session. |

They work together, step by step: extract a step (which reviews and fixes itself), review it with the user in the matching workshop step, then extract the next.

## event-modeling-workshop

- **You propose, Claude critiques** (Coach mode, the default), or Claude drafts and you attack it (Pair), or you dictate (Scribe).
- **One step per session**, following Event Modeling's seven steps (Brainstorming → The Plot → The Story Board → Identify Inputs → Identify Outputs → Apply Conway's Law → Elaborate Scenarios), plus Setup and an optional Model → code, each ending on an explicit completion criterion.
- **Exercise briefs, assumptions and reversals:** each step comes with a concrete brief; blocking questions can get a marked assumption; a reversed decision triggers a knock-on check.
- **A durable record**: the board, a session log, and a glossary and ADRs via `domain-modeling`, kept in the system's repo or in claude.ai Project docs.

## event-model-from-code

```
/event-model-from-code source-control                # next step not extracted yet
/event-model-from-code source-control brainstorming  # a specific step
/event-model-from-code source-control all            # every remaining step, unattended
/event-model-from-code source-control inputs contexts live in src/contexts/<ctx>
```

- The first word is the domain or module; then an optional step (or `all`); anything after it is a hint (paths, layout, naming). Hints are checked against the repo, and the repo wins.
- **Review gates:** a step is extracted only once the one before it was *reviewed* in the matching workshop step (or you skip the gate explicitly). `all` runs unattended and leaves every step *extracted*, waiting for review.
- **Findings without a quota:** every finding needs evidence from both sides, a step with no findings is a valid result, and a rerun updates existing findings in place instead of restating them.
- **Steps** are Event Modeling's own seven, as in the founder's article: `brainstorming` → `plot` → `storyboard` → `inputs` → `outputs` → `conway` → `scenarios`. Each run does one step and stops, so mistakes are caught before later steps build on them.
- It also uses **supporting sources** it finds: docs, ADRs, API/message contracts, schemas, event catalogs, an existing code knowledge graph (e.g. graphify's `graphify-out/`), and connected wiki or tracker tools. They add evidence and questions but never decide drift.
- Every element rests on **evidence** (code locations, OpenSpec requirements/scenarios) and gets a **drift status**: `both`, `spec-only`, `code-only`, or `pending` (in an active OpenSpec change). Cards that deviate show their drift status as a one-word tag (no tag means spec and code agree); the evidence behind it is listed in each run's report. The board itself shows only the model, in domain language, with no reference to specs, code or docs, which link to it by name.
- Output goes onto the **project board**, in the domain's region (named after the domain, e.g. **Source Control**): cards with drift tags, GWT specs, and a Findings frame (drift, gaps, smells, questions, candidate terms). Only when artifacts can't be published does it propose a local HTML board instead. It makes no business decisions; those go to the workshop.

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

Both skills share **one project board** per project (`Event model: <project>`), found by searching your artifacts for it (or from a link you give), and created only when none exists. Each domain gets one region on it, named after the domain alone (e.g. **Source Control**), shared by both skills. Every mark has one fixed look, set in `reference/BOARD.md`: the method's own colors (orange events, blue commands, green views, wireframe screens, ⚙ automations) plus fixed styles for the extras (pink `!` problems, yellow `?` open questions, grey assumptions, dashed `???` placeholders for something missing, lavender drift tags, white GWT cards). Each board carries a legend of all of them under its title. Every region has the same layout, read left to right like a comic strip: a status strip, then swimlanes named after who or what they hold (user roles and outside systems at the top, autonomous parts and outside systems among the events), with notes and specs below the timeline, with each slice as a vertical column, one flow per story, short forward arrows between neighbours only, repeats where a link would otherwise be long, and positions computed from the model rather than placed by hand. Cards carry names only; fields, errors and specs go on spec cards under their slice. Each domain has its own region; another domain's events appear in a lane named after the domain that owns them, under the same names, and reach this domain only through a translation. A slice is one state change, named after it, whatever triggers it. Problems and questions sit in the notes area under the element they concern, in plain domain language, never pointing at specs, code or docs. The board kind is picked when the board is created:

- **Whiteboard artifact** wherever the Whiteboard type is available (claude.ai, the desktop app, and Claude Code): a canvas you can also edit directly.
- **HTML artifact** (fallback when no Whiteboard type is available): the model drawn as SVG on one self-contained page, published to a claude.ai URL and republished in place. A "Copy as prompt" button exports the board so your hand edits can go back into the session. Publishing any artifact from Claude Code needs a claude.ai login (`/login`) on a Pro, Max, Team or Enterprise plan; see [the Claude Code artifacts docs](https://code.claude.com/docs/en/artifacts).
- **Without artifacts**, the board stays a local HTML file you open in a browser.

## Layout

```
skills/event-modeling-workshop/SKILL.md
skills/event-model-from-code/SKILL.md
skills/event-model-from-code/stages/   one file per Event Modeling step
skills/event-model-review/SKILL.md
agents/event-model-reviewer.md         the independent, read-only reviewer
reference/      shared by all skills: PATTERNS, CHECKLIST (the rulebook), BOARD, HTML-BOARD
GLOSSARY.md     the skills' own vocabulary; use these terms when editing them
```

## License

MIT
