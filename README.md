# event-modeling-workshop

A Claude skill that facilitates an [Event Modeling](https://eventmodeling.org/) workshop (Adam Dymitruk's method) for a real system. You and Claude build the model together, one step at a time, on a single canvas that grows incrementally:

- **You propose, Claude critiques** (Coach mode, the default), or Claude drafts and you attack it (Pair), or you dictate (Scribe).
- **One workshop step per session**, each ending on an explicit completion criterion: brainstorm events → timeline → storyboard → commands → views → information completeness → swimlanes/translations → automations → slicing → Given/When/Then specs → code.
- **A critique checklist** for typical mistakes: CRUD events, technical events, states posing as events, missing failure paths, god slices, and so on.
- **A durable record**: a board pointer, a session log, a glossary and ADRs (via `domain-modeling`), kept in the system's repo or in claude.ai Project docs.

## Install (Claude Code)

From inside a Claude Code session:

```
/plugin marketplace add bglowacki/event-modeling-workshop
/plugin install event-modeling-workshop@event-modeling-workshop
```

## Recommended companion plugin

The workshop composes skills from [mattpocock/skills](https://github.com/mattpocock/skills): `grilling`, `domain-modeling`, `research`, `prototype` and `tdd`, plus the user-run `/to-tickets`, `/to-questionnaire` and `/handoff`. Install it alongside:

```bash
claude plugins install mattpocock-skills
```

Its `domain-modeling` skill owns the glossary and ADRs (file names, format, when to write one); this skill only says when to call it. Keep that plugin up to date. Without the plugin, the workshop still runs; Claude does the same work inline.

## Canvas

The skill picks the board kind at setup:

- **Whiteboard artifact** (Claude apps: claude.ai, desktop): a canvas you can also edit directly.
- **HTML artifact** (fallback, for example Claude Code in the terminal): the model drawn as SVG on one self-contained page, published to a claude.ai URL and republished in place after each step. Its source lives in your repo at `docs/event-model/board.html`. A "Copy as prompt" button exports the board so your hand edits can go back into the session. Publishing artifacts from Claude Code needs a claude.ai login (`/login`) on a Pro, Max, Team or Enterprise plan; see [the Claude Code artifacts docs](https://code.claude.com/docs/en/artifacts).
- **Without artifacts**, the board stays a local HTML file you open in a browser.

## Usage

Ask Claude to start an Event Modeling workshop for your system, or invoke the skill by name. On the first session, it runs setup: scope, actors, external systems, collaboration mode, where the record lives, and the board.

## Editing the skill

The skill's own vocabulary (step, session, assumption, decision, reversal, knock-on check, …) is defined in [`GLOSSARY.md`](./GLOSSARY.md). Use those terms when changing `SKILL.md`.

## License

MIT
