---
name: "event-model-board-query"
description: "Ask an event model board without loading it: what is on it and what is going on, one slice with its specs and contracts (enough to build it), who stores or reads an event, where a field comes from, what is open (findings, questions, assumptions, people's notes), what changed. Use before planning, building or changing anything a board models, and for questions such as \"what's on the board\", \"any open questions\", \"what does this slice need\"."
argument-hint: "[domain] [slice | element | workflow] [what is open | fields | changes | people's notes]"
---

# Event model board query

Answer a question about an event model board from as little of it as possible. Read-only: this skill never writes to the board, the repository or anywhere else. Everything needed to ask a board is on this page; the other reference files are for changing one.

1. **Find the board:** the link the user gives, else the artifact whose title matches `Event model` and the project's name. Several matches, or none clear: ask.
2. **Read its index,** the artifact's file `board.md`: the domains, their slices with what is done, in progress or planned, the last change, and what crosses between domains. Often that is the whole answer. Never open the page itself (`index.html`, `page.js`): the model isn't in it. A Whiteboard has no `board.md`: its database collection `event-models` holds one model per domain; save those to disk instead (step 3), never its `elements`.
3. **Go down only as far as the question needs.** Save the domain's outline (`<domain>.md`, named in the index) and `board.md` to disk, side by side and under those names, with a read that writes files (`paths`, `out_dir` or `as_file`), so that they don't pass through the conversation, and ask [`model.py`](../../reference/model.py):

   | Question | Command | Tokens, about |
   |---|---|---|
   | what is in a domain, what is open, what changed last | `model.py brief <file>` | 800 |
   | what a slice needs to be built, or what changing it touches | `model.py show <file> "<slice>"` | 500 |
   | who stores or reads an event, command, view or screen, in this domain and in others | `model.py show <file> "<name>"` | 250 |
   | what is unsettled, by kind | `model.py notes <file> [problem \| question \| assumption \| placeholder \| accepted]` | 300 |
   | where a value comes from and goes, or which have no source | `model.py fields <file> ["<element>" or "<field>"]` | 200 |
   | what changed since an earlier copy | `model.py check <file> --was <copy>` | 100 |

   Without Python, or where no read writes files, read the outline itself (about 3,000 tokens): `##` a workflow, `###` a slice and its status, under it the command or view with its events, then its Given/When/Then; fields stand in braces once, and a spec says only what differs from them.
4. **When the question is what is open,** read what people added too, where the session has a tool for it: the comment threads on a page, the sticky notes (elements of type `note`) on a Whiteboard.
5. **Answer** with what was asked, in the board's own names, and say which domain each thing is in when there are several. For what is open: the counts in one line, then each note as its own text, unchanged, grouped by kind; say when a kind has none.

**When another agent needs it** (a subagent that builds a slice, a reviewer, a planning session), hand over the outline's path and the command, or the output of `show` for its slice; never a pasted model.

What a note means, or what to do about one, belongs to the other skills: `event-model-smells` raises and settles smells, `event-model-review` checks the model against the rules, and a workshop session settles open questions.
