# event-modeling-workshop

A plugin for Claude and Antigravity that makes an event model of your system: together with you, step by step, or out of the code you have. Such a model shows by example, on one timeline, what a system does: what people ask of it, what happens then, and what they get to see. You get a board that the whole team can read, and under it a text that the agent checks, keeps up to date and builds from. The method is Adam Dymitruk's [Event Modeling](https://eventmodeling.org/).

**[See how a model is made](https://bglowacki.github.io/event-modeling-workshop/)**, step by step, and what one does with it afterwards.

## Start

Add the plugin ([Claude Code](#install-claude-code), [claude.ai](#install-claudeai), or [Antigravity](#install-antigravity)), then begin with what you have:

- **Something new, or something you want to change.** Say what it is:

  > Let's model how our town gives out parking permits.

  Claude asks, you decide, and your board grows with every step: what happens, in which order, on which screens, by which rules. The first session can take one small part of it through all the steps, so that you have a model that is whole. After that it's one step a session.

- **A system that exists.** Name a part of it, in its repository:

  > `/inverse-event-modeling permits`

  Claude works out from the code what that part does, and from its OpenSpec specs, where there are any. It shows you the workflows it has found, and then models them one at a time, for you to go through.

Once there is a model, say what you want of it:

- *Residents can give a permit back now.* Claude puts it on the board, with its rules, and with what only you can decide as a question.
- *What is still open?* The questions, the gaps and what was taken for granted, each with its place on the board.
- *What do I need to build the refusal?* That one step, with its rules and all it needs from others, as text for whoever builds it.

**To see first what comes of it,** [open a finished board](https://bglowacki.github.io/event-modeling-workshop/examples/order-demo/board.html#tour) in your browser, with nothing to install: a food delivery, worked out from the code of three real systems. The list beside it has a short tour of that system, and nine things to try; *Play all* shows those one after another. `/event-modeling-workshop:demo` (or `/demo` in Antigravity) makes you a private copy of it in a chat, with five requests to try on it.

## Install (Claude Code)

From inside a Claude Code session:

```
/plugin marketplace add bglowacki/event-modeling-workshop
/plugin install event-modeling-workshop@event-modeling-workshop
```

To update: `/plugin marketplace update event-modeling-workshop`. To have that done for you, turn on auto-update for it under `/plugin` › **Marketplaces**; [for a marketplace you add yourself it is off](https://code.claude.com/docs/en/plugins/install#keep-plugins-updated).

The plugin has one hook. Before Claude publishes an artifact, Claude Code and Cowork run `hooks/before_publish.py` with the `python3` on that computer. It reads the files that are about to be published, and what the conversation has shown of the artifact. It sends nothing anywhere, writes nothing, and stays silent about anything that isn't an event model board. When your plugin is older than the board, it tells you so itself.

**What it asks you.** Each skill asks once whether Claude may use it. Until your next message, it then reads the plugin's own files and runs the plugin's own script, `reference/model.py`, without asking again. *Don't ask again* keeps that for the project, and allows this one skill and nothing else. Started with a `/`, a skill doesn't ask at all. The script writes a board where Claude tells it to, and stops before it would write over a file that isn't a board's. About any other command, any other change to your files and what is published, Claude goes on asking.

A workshop goes on over many messages, so there Claude asks about the script again. Don't answer that with *don't ask again for `python3`*, which lets any Python run. These three lines in `~/.claude/settings.json` allow the plugin's own skills, files and scripts, and nothing else. Put your home folder in place of `/Users/you`. The `*` in the path stands for the version. (A plugin added on claude.ai lies in `plugins/synced/` instead.)

```json
{
  "permissions": {
    "allow": [
      "Skill(event-modeling-workshop:*)",
      "Read(~/.claude/plugins/cache/event-modeling-workshop/**)",
      "Bash(python3 \"/Users/you/.claude/plugins/cache/event-modeling-workshop/event-modeling-workshop/*/reference/model.py\" *)"
    ]
  }
}
```

Where nobody can answer, as with `claude -p`, a skill needs the first of these lines to start.

## Install (claude.ai)

Add the whole plugin: on the [Plugins page](https://claude.ai/plugins), **Add** › **Add marketplace**, enter `bglowacki/event-modeling-workshop`, then add the plugin from it. New versions sync from the repository, [by themselves with **Sync automatically**, and at once with **Check for updates**](https://claude.com/docs/plugins/overview#manage-installed-plugins). It then works in chat and, on the same account, in Cowork and Claude Code. [Chat doesn't load a plugin's agents and hooks](https://claude.com/docs/plugins/platform-support): there the review gives the reviewer's instructions to a general agent, or does the review itself and says so, and nothing looks at a publish beforehand.

To add single skills instead, build a package per skill (each bundles the shared `reference/` files) and upload it with **Add** › **Upload plugin**:

```bash
scripts/build-claude-ai-zips.sh   # writes dist/<skill>.zip
```

If you uploaded a skill from this repository before, remove that copy: an uploaded skill isn't updated, two skills of one name compete, and one from before 0.41 drops what a newer one has put on a board. In Claude Code, a plugin you installed there goes before the same one from claude.ai, even when it is older: keep one of the two.

## Install (Antigravity)

From a terminal with the [Antigravity CLI](https://antigravity.google/docs/plugins):

```bash
agy plugin install https://github.com/bglowacki/event-modeling-workshop
```

This installs the plugin globally into `~/.gemini/config/plugins/event-modeling-workshop` (from a local checkout, pass its directory path instead; for a project-scoped copy in the Antigravity App or IDE, place it under `.agents/plugins/`). To update, run the same install command again; to inspect or remove it, use `agy plugin list` and `agy plugin uninstall event-modeling-workshop`, or `/plugin` inside an interactive session.

In Antigravity, invoke skills without a plugin prefix — `/demo`, `/inverse-event-modeling <domain>`, `/event-modeling-workshop`, `/event-model-review`, `/event-model-smells`, `/event-model-edit`, `/event-model-board-query` — or just describe what you want in plain language.

What differs from Claude Code:

- **Local boards instead of artifacts:** Antigravity has no claude.ai artifacts or Whiteboards, so boards are written as a local HTML file (`board.html`) or folder to open in your browser. All interactive features (Landscape, Fit, Focus, Try it, Tours) work the same there, without claude.ai sharing, comments or concurrent-edit locking.
- **No publish hook:** `hooks/before_publish.py` only guards claude.ai artifact publishing and does not run in Antigravity. `model.py save` still checks every edit locally.
- **Native reviewer:** `agents/event-model-reviewer.md` runs in Antigravity as a read-only subagent (`read_file` and `run_command`, no MCP tools), reading the same `reference/REVIEWER.md` rules as Claude Code.

## Recommended companion plugin

The skills use several from [mattpocock/skills](https://github.com/mattpocock/skills): `grilling`, `domain-modeling`, `research`, `prototype` and `tdd`, plus the user-run `/to-tickets`, `/to-questionnaire` and `/handoff`.

In Claude Code, install it alongside:

```
/plugin install mattpocock-skills@claude-plugins-official
```

In Antigravity, you can install skills from [mattpocock/skills](https://github.com/mattpocock/skills) into `~/.gemini/config/skills/` (or `.agents/skills/`), or skip them.

Its `domain-modeling` skill owns the glossary and ADRs (file names, format, when to write one). Without the companion skills, everything still runs inline.

## The skills

Seven, plus a reviewer agent:

| Skill | What it does |
|---|---|
| `event-modeling-workshop` | You and Claude build the model together, on one board that grows: a first pass over one small workflow, then one step per session. |
| `/inverse-event-modeling <domain> [workflow] [step \| all \| drift] [hints]` | Claude builds the as-is model of **one domain** from its OpenSpec specs and code, **workflow by workflow and one Event Modeling step per run**, records the commit it was built from, and later proposes updates from what changed since. |
| `event-model-review <domain> [report-only \| migrate]` | An independent reviewer agent checks the region against Event Modeling's rules; what needs no business decision is fixed, then reviewed again, until nothing fixable remains. Runs automatically after an extraction step (with `all`, after the third, the fifth and the seventh), and report-only at the end of each workshop session. `migrate` brings a board up to date: the page of a newer version, a Whiteboard moved onto a page, domains merged or taken off. |
| `event-model-smells <domain> [workflow] [category]` | Claude looks at a domain's model for signs of design problems (a command with several intentions, data-change events, a processor that decides…), **investigates each one before raising it**, and turns what stands into questions for the team. Runs after extraction or a workshop session, or by itself. |
| `event-model-edit <what to add, change or take off>` | Claude brings one request onto the board: a feature, a rule, a field, a new name, what is built by now, or a tour for a new colleague. It reads one short skill and a template, asks the script for the slices that the request touches, and the script stops what breaks the method's rules. |
| `event-model-board-query [domain] [slice \| element \| workflow] [question]` | Any agent asks the board without loading it: what is on it and what is going on, one slice with its specs and contracts (enough to build it), who stores or reads an event, where a field comes from, what is open, what changed. Read-only. |
| `/event-modeling-workshop:demo` | Shows what the others do. Claude makes a private board from the example, and you ask five things of it: what doesn't match between two systems, a new feature in one sentence, a careless deletion, whether the design smells, and what somebody needs to build that feature. Then the board can go. Only you can start it, so it takes no room in other sessions. |

They work together, step by step: extract a step (which reviews and fixes itself), review it with the user in the matching workshop step, then extract the next.

## What is the method, and what is ours

The skills follow Event Modeling as its author describes it, and say so rule by rule: [`reference/PATTERNS.md`](reference/PATTERNS.md) holds the method, each rule with its source ([*What is it?*](https://eventmodeling.org/posts/what-is-event-modeling/), [*Traditional Systems*](https://eventmodeling.org/posts/event-modeling-traditional-systems/), the [cheat sheet](https://eventmodeling.org/posts/event-modeling-cheatsheet/)). Whatever we add is in [`reference/CHECKLIST.md`](reference/CHECKLIST.md) → Extension, with the reason we keep it, and is drawn apart from the model:

- **a region per domain** on one project board, with a **Landscape** that draws what crosses between them and who works in each, and a check that both ends agree;
- **findings** (problems, open questions, assumptions) in a band of their own, and `???` **placeholders**, in the colour of what they are, for what nobody knows yet; what the code does without a name for it says *not named in code*;
- a **workflow index** with each step's state, and a **summary card** per workflow;
- **slice status**, and the action **pills** on the wireframes;
- for models built from code: **drift** between specs and code, **watermarks**, and names and part lanes taken from the code until the workshop settles them;
- **smells**: signs of a design problem, each investigated first and then asked as a question.

## event-modeling-workshop

- **You propose, Claude critiques** (Coach mode, the default), or Claude drafts and you attack it (Pair), or you dictate (Scribe).
- **A first pass** takes one small workflow through all seven steps in one session, with a question or two for each. What it leaves out stands on the board as a question.
- **Then one step per session**, following Event Modeling's seven steps (Brainstorming → The Plot → The Story Board → Identify Inputs → Identify Outputs → Apply Conway's Law → Elaborate Scenarios), plus Setup and an optional Model → code, each ending on an explicit completion criterion.
- **Coaching in rounds, assumptions and reversals:** in Coach mode Claude drafts its own answer privately, then leads each step through small rounds of questions, one lens at a time (what goes right, what goes wrong, what gets turned down, what matters to the business…), with an expected range instead of a minimum count, and shows its reference at the end of the step; blocking questions can get a marked assumption; a reversed decision triggers a knock-on check.
- **A durable record**: the board, a session log, and a glossary and ADRs via `domain-modeling`, kept in the system's repo or in claude.ai Project docs.

## inverse-event-modeling

Named after Martin Dilger's *Inverse Event Modeling*: the event model built from the code, then kept true to it.

```
/inverse-event-modeling permits                    # first run: survey the domain's workflows
/inverse-event-modeling permits "Get a permit"     # next step of that workflow
/inverse-event-modeling permits "Get a permit" storyboard https://staging.example.com
/inverse-event-modeling permits "Get a permit" all
/inverse-event-modeling permits drift              # changes since the watermarks, pick what to apply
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

## The board

All skills share **one project board** per project (`Event model: <project>`), found by searching your artifacts for it (or from a link you give), and created only when none exists. Each domain is its own region on it, named after the domain alone (e.g. **Permits**).

The picture is Event Modeling's: time left to right on **one timeline**, wireframes and processors at the top, commands and views in the middle, events at the bottom, swimlanes for people and for the parts teams own, vertical slices, Given/When/Then per command or view. The region's workflows follow each other along the timeline; a separate block per workflow is drawn only when you ask for it. Cards carry names; the fields are in the specs, with example values.

**The model is a text file; the board is its picture.** Each domain's model is one Markdown outline ([`reference/OUTLINE.md`](reference/OUTLINE.md)): workflows as headings, slices with their status, under each its command or view, its events and its Given/When/Then. Fields are written once, with example values, and a spec says only what differs. You can read it, diff it and edit it; nothing on the board is placed by hand.

**Agents read it cheaply.** `reference/model.py` answers from the outline, so no agent has to load a board to know what is on it. For a domain of 3 workflows, 9 slices and 32 specs:

| An agent reads | Tokens, about |
|---|---|
| the board's link: the page carries an overview for agents, hidden from people, with every slice in a line, what is done or planned, who uses it, what crosses to other domains, what is open and what changed last | 1,600 |
| one slice, with everything needed to build it | 500 |
| every place a word stands: a field, a reason, a name | 50 to 500 |
| the whole model | 3,000 |
| *the same model as JSON (up to 0.33.0)* | *11,000* |
| *the same model as a Whiteboard's elements* | *41,000* |

**Both ends of what crosses are checked.** One board can hold the models of many systems, from many repositories. Where one takes in another's event or calls it, two outlines have to agree, so `model.py check` with all of them names each event nobody sends, each field its sender doesn't have, each call nobody takes, and each view read directly from another system. On the example's three systems it finds two, and both are really in the code: Order waits for an event that Courier declares and never raises, and Order's page reads Restaurant's menus directly.

**A careless change doesn't get through a save.** A model is a web of names: a view's events, a scenario's command, the event another system takes in. `model.py save` compares that web before and after a change, and writes nothing when a name leads nowhere since, when a line would get lost, when a new slice lacks a part of its pattern, or when a slice, a scenario or a note is gone and the agent didn't say so. It names each case. What is meant has to be said: `--remove` for what goes, `--open` for a name that stays open for now. A second list names what may be right and may be a slip, such as a scenario that tells another story than the arrows, or a field that is gone from a screen. In Claude Code and Cowork the plugin also looks at every publish before it happens, and stops one whose outline hasn't been through a save. Nobody can keep everyone from changing an outline on the board directly, past this gate. But then the board says so: a line over it names the domain, and its box is marked *Unchecked*, until a save has looked at the change.

**Two edits at the same time both stay.** claude.ai refuses files that say an older version than the board has, but it compares only the number: with the newest one, old files go through and wipe out what somebody else did. So an agent opens the board's files in a folder that keeps how they came and which version they were, changes them there, and saves the folder: every outline it changed, or none. When somebody else was first, it opens the newer files into the same folder, and its edit is put on them, part by part. Where both changed the same line, the board's words stand and the edit's are under them, and no save gets past that until it is settled.

**An older plugin keeps off a newer board.** People who share a board don't all update on the same day, and an older version would drop what a newer one has put there. So a board names the version that wrote it last. An older plugin still answers questions about it, but its script changes nothing there, and says how to update. In Claude Code and Cowork it also stops a publish that goes past the script, and tells you so itself.

**Zoomed out, a board of several systems shows how they talk to each other.** It opens on its Landscape: a box for each domain, an empty one for each part of your system that isn't modeled here yet, a dashed one for each third party, orange arrows for events and blue ones for calls, dashed until both ends are built, with a red `!` where the two ends don't match. A box says how many of its slices aren't built yet. Tap it to read what the domain does, what is open and what crosses, with the slice at either end, then open its timeline. Each domain's box also names the people who work there: tap one to see every system they work in, and what they do on which screen. The picture is worked out from the outlines and laid out for a wide screen. A card's journey runs through all of them: in the example, from the kitchen that has prepared an order, through Order, to the screen where a manager gives the shipment to a courier.

The kind of board is picked when it is created:

- **A page** (the default, wherever Claude can publish artifacts): the outlines with a page that draws them. Point at a card and its journey lights up; point at a spec and its story is walked on the timeline; follow a field back to where its value starts. An event says who stores it and who reads it; a slice says what is open on it, what it needs from others and who uses it. Pick a workflow, a journey or a spec from the list beside the board, or search all domains at once, and the board moves there. *Fit* shows a long timeline as a whole: its slices in rows, with their cards by name, what isn't built and what is open. *Focus* draws only what you have picked, such as a journey over several workflows, and says what it leaves out; one through several domains comes on one picture. *Try it*, a tab of that list, has all that one can do on a board, each with an example from the board you have open; you do it yourself, or let the page show it to a meeting. `<link>#tour` opens a board with it. Above it stand the tours of your own system, a few stops with what to say there, which Claude writes when you ask for one. To change or build something, tell Claude, comment on a card, or copy a card or a whole slice into a chat with *Copy for Claude*. Publishing any artifact from Claude Code needs a claude.ai login (`/login`); see [the Claude Code artifacts docs](https://code.claude.com/docs/en/artifacts).
- **A Whiteboard**, when you ask for one: a canvas you and others can edit directly, drawn by `reference/layout.py` from the same outline. What you change by hand is found on the next run and taken into the model; your sticky notes and comments are read and left alone.
- **Without artifacts**, the same page as one local HTML file.

## Example and tests

[`examples/order-demo/`](examples/order-demo/) is a complete model of a well-known demo project of three systems in three repositories (fraktalio's `order-demo`, `restaurant-demo` and `courier-demo`): an outline each ([`order.md`](examples/order-demo/order.md), [`restaurant.md`](examples/order-demo/restaurant.md), [`courier.md`](examples/order-demo/courier.md)) and their board as one page, `board.html`. GitHub Pages serves it from `main`, so [the link](https://bglowacki.github.io/event-modeling-workshop/examples/order-demo/board.html) always leads to the newest one. `python3 tests/test_model.py` runs the tests of the outline and the page's reader, which it compares with the script's when Node is installed; `test_gate.py`, `test_links.py`, `test_publish.py` and `test_layout.py` run the same way. So does `test_texts.py`: it fails when a pointer in these texts leads nowhere, when a rule stands in two files, or when a skill makes an agent read more than its limit, and prints how much each does today. `test_demo.py` goes through the demo's five requests with the script, so that what the demo promises does happen. `test_tours.py` takes written tours through an edit, and compares where their stops lead with where the page goes. `test_page.py` opens the example and a made-up board in a browser: it fails when something is cut off, when a row of the Contents doesn't lead to its card, when the board moves further than it has to, when the page says something else of a slice or an event than `model.py`, when what *Try it* offers can't be done just as its words say, or when one of the numbers it prints gets worse, such as the smallest text or the contrast of the arrows. It needs Playwright, and says at its top how to get it. `test_site.py` opens the start page the same way: it compares the board, the figures and the commands on it with the repository, and does what the page offers. `python3 tests/made_up_board.py <folder>` writes a made-up board of 15 boxes, with everything the Landscape can show and a call that could lead to two commands.

**What a model makes of it,** the tests can't say. [`evals/`](evals/) has six tasks for `claude plugin eval`, which gives them to Claude with the plugin and without it, and says how well each went and what it cost. `test_evals.py` holds that they can be run and that they judge rightly.

**A release** raises the second number of the version only when a board holds something new: older copies of the plugin stop there. Any other raises the third. `test_model.py` says which of the two it is.

## Layout

```
skills/event-modeling-workshop/SKILL.md
skills/event-modeling-workshop/steps/   one file per step of the workshop
skills/inverse-event-modeling/SKILL.md
skills/inverse-event-modeling/stages/   one file per Event Modeling step, and one each for the survey and a drift run
skills/event-model-review/SKILL.md
skills/event-model-smells/SKILL.md
skills/event-model-board-query/SKILL.md
skills/event-model-edit/SKILL.md
skills/demo/SKILL.md                    five requests on a board made from the example
agents/event-model-reviewer.md         the Antigravity reviewer agent wrapper (Claude Code's wrapper is in .claude-plugin/agents/; both read reference/REVIEWER.md)
hooks/          looks at a publish before it happens (Claude Code and Cowork)
reference/      shared by all skills, and cut by who needs what: each skill says at its start which of these to read first, and which only when they are needed
  PATTERNS      the method, each rule with its source
  OUTLINE       how a model is written; TEMPLATES has what a slice of each pattern holds
  MODEL         how a model is read, changed and checked, with model.py; edit.py and merge.py keep one edit in a folder of its own, and put it on a board that has changed
  GATE          what to do when something is stopped, with gate.py, which stops it
  BOARD         how a board is found, and what it has to say
  CHECKLIST     the rulebook; EXTRACTION has the rules for a model from code, SMELLS the signs of a design problem
  REVIEWER      the independent reviewer's instructions, shared by both agent wrappers and the fallback
  PAGE          the board as a page: making it, bringing it up to date and writing a tour of it, with page/, which draws it, tours.py, and signs.py for what an old `???` becomes; READER has what people can do on it
  WHITEBOARD    the board as a Whiteboard, with layout.py, which draws it, and read_back.py, which gets a model out of a drawing
  PICTURE       how a board is drawn, and what each mark means
examples/       a complete model of a demo project and its board
evals/          six tasks for `claude plugin eval`: what the plugin adds, whether the method is kept, what it costs
tests/          tests of the outline, the save gate, one edit and two at a time, the hook, the page's reader, the page in a browser, the layout script, the texts, the demo, written tours, the evals and the start page
scripts/        packages single skills for claude.ai, and writes what the start page shows: a small model, and what the plugin's own script says of it
index.html      the start page, with its parts in site/
GLOSSARY.md     the skills' own vocabulary; use these terms when editing them
PRODUCT.md      what the plugin is for and who uses it, what people come to ask a board, and what a change to its page leaves alone
DESIGN.md       how that page looks: its colours, type and spacing
```

## License

MIT
