---
name: "event-model-board-query"
description: "List findings, open questions, assumptions or specs on an event model board. Use for questions such as \"what findings are on the board\", \"any open questions\", \"what's still unsettled\", \"which drifts or gaps did the extraction find\", inside or outside a workshop session."
argument-hint: "[domain] [workflow] [findings | questions | assumptions | placeholders | accepted | specs]"
---

# Event model board query

Answer a question about what is noted on an event model board. Read-only: this skill never writes to the board, the repository or anywhere else.

1. **Find the board** as [`BOARD.md`](../../reference/BOARD.md) → Finding it says. With several domains on it and none named, answer for the whole board and say which region each note is in.
2. **Read only what the question needs**, with the filtered queries in `BOARD.md` → Reading the board cheaply: the notes by fill, narrowed to a region or a workflow when one was named; spec titles or the blueprint only when the question is about them. Never list the whole `elements` collection for this. On an HTML board, read the model embedded in the page instead.
3. **Group by kind** (`BOARD.md` → Notes area): problems by their type (Drift, Gap, Smell, Naming), then open questions, assumptions, `???` placeholders, accepted smells. Within a kind, by workflow and slice when the question spans several.
4. **Answer**: the counts in one line, then each note as its own text from the board, unchanged. Say when a kind has none. Leave legend samples out.

What a note means, or what to do about one, belongs to the other skills: `event-model-smells` raises and settles smells, `event-model-review` checks the drawing against the rules, and a workshop session settles open questions.
