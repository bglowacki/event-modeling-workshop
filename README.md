# event-modeling-workshop

A Claude skill that facilitates an [Event Modeling](https://eventmodeling.org/) workshop (Adam Dymitruk's method) for a real system. You and Claude build the model together, one step at a time, on a single canvas that grows incrementally:

- **You propose, Claude critiques** (Coach mode, the default), or Claude drafts and you attack it (Pair), or you dictate (Scribe).
- **One workshop step per session**, each ending on an explicit completion criterion: brainstorm events → timeline → storyboard → commands → views → information completeness → swimlanes/translations → automations → slicing → Given/When/Then specs → code.
- **A critique checklist** for typical mistakes: CRUD events, technical events, states posing as events, missing failure paths, god slices, and so on.
- **A durable record**: a board pointer, a session log, a glossary (`CONTEXT.md`) and ADRs, kept in the system's repo or in claude.ai Project docs.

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

Without it, the workshop still runs; Claude does the same work inline.

## Canvas

The skill draws the model on a **Whiteboard** artifact, which is available in the Claude apps (claude.ai / desktop). Where no Whiteboard is available, ask Claude to keep the board in another format, such as a Mermaid or HTML page, or a Miro/FigJam connector if you have one.

## Usage

Ask Claude to start an Event Modeling workshop for your system, or invoke the skill by name. On the first session, it runs setup: scope, actors, external systems, collaboration mode, where the record lives, and the board.

## License

MIT
