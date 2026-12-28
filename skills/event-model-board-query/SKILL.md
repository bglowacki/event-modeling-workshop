---
name: "event-model-board-query"
description: "Ask or search an event model board without loading it: what is on it and what is going on, how its domains talk to each other and who works in them, one slice with its specs and contracts (enough to build it), who stores or reads an event, where a field comes from, what is open (findings, questions, assumptions, people's notes), what changed. Use before planning, building or changing anything a board models, and for questions such as \"what's on the board\", \"any open questions\", \"what does this slice need\"."
allowed-tools: Read(/${CLAUDE_PLUGIN_ROOT}/**) Bash(python3 "${CLAUDE_PLUGIN_ROOT}/reference/model.py" *)
argument-hint: "[domain] [slice | element | workflow] [what is open | fields | changes | people's notes]"
---

# Event model board query

Answer a question about an event model board from as little of it as possible. Read-only: this skill never writes to the board, the repository or anywhere else. Everything needed to ask a page is here; the other reference files are for changing one.

**In Claude Code,** spell each call of the script out: `python3 "${CLAUDE_PLUGIN_ROOT}/reference/model.py"` and what follows. Any other spelling asks the user again.

1. **Find the board:** the link or local path the user gives, or the one the project keeps (the repository's `CLAUDE.md` or `AGENTS.md`, the docs of a claude.ai Project; where they say which of several boards counts, that one counts). Otherwise list the artifacts whose title or description holds `event model`, and those that hold the name of the domain, the project or the system (or look under `docs/event-model/` when there are no artifacts): a board of several domains can be titled after another one. Several matches, or none clear: ask. What stands after the `#` in a link is one thing on the board, such as `order--event-order-placed--place-an-order`: its domain, what it is, its slice. `model.py show board "<all of it>"` answers for it (step 3), also when it has another name by now.
2. **Open it.** A page carries an overview for agents, hidden from people, at the top of its `index.html`: first the Landscape (the domains, the third parties, what isn't modeled here, and where the two ends of what crosses don't match), then every domain with each slice in a line, what is done, in progress or planned, who uses it, what crosses its edge, what is open and what changed last. That is about 1,600 tokens for one domain, 2,300 for two and 4,500 at most, with the page around it, and often the whole answer. On a big board a domain's first line only counts what has no room: steps, open points, slices. `page.js` and `page.css` only draw. A Whiteboard has no overview: its database collection `event-models` holds one model per domain; save those to disk and run `brief` (step 3), never read its `elements`. When that collection is empty, save `elements` to a file and let `model.py convert <file> --out <folder>` read the outlines back. If it refuses, the board is free-form: ask it by colour as [`WHITEBOARD.md`](../../reference/WHITEBOARD.md) → Reading it cheaply says.
3. **Go down only as far as the question needs.** Get `index.html` and the outlines it names with a read that writes files (`paths`, `out_dir` or `as_file`), so that they don't pass through the conversation. `model.py open board <the files>` ([`model.py`](../../reference/model.py)) gives each its name in a folder. Ask that, or one file in it (`board/order.md`):

   | Question | Command | Tokens, about |
   |---|---|---|
   | where a word stands: a field, a reason, a name, a piece of a note | `model.py find board "<text>"` | 50 to 500 |
   | what a person does, in all domains | `model.py find board "(<person>)"`, and `"caller <person>"` for what they do without a screen | 50 to 500 |
   | what a slice needs to be built, or what changing it touches | `model.py show board "<slice>"` | 500 |
   | who stores or reads an event, command, view or screen, in every domain | `model.py show board "<name>"` | 250 |
   | which slice an end without a match stands in, and what is wrong with it: an event nobody sends, a call nobody takes | `model.py check board` | 100 |
   | where a value comes from and goes, or which have no source | `model.py fields board ["<element>" or "<field>"]` | 200 |
   | what the code does without a name for it, so that no search in the code finds it | `model.py notes board unnamed` | 100 |
   | what is unsettled, by kind | `model.py notes board [problem \| question \| assumption \| placeholder \| accepted]` | 300 |
   | what is in one domain, what is open, what changed last | `model.py brief board/<file>` | 800 |
   | what changed since an earlier copy | `model.py check board/<file> --was <copy>` | 100 |

   An answer names what it couldn't look into: `open` that too. Without Python, or where no read writes files, read the outline itself (about 3,000 tokens): `##` a workflow, `###` a slice and its status, under it the command or view with its events, then its Given/When/Then; fields stand in braces once, and a spec says only what differs from them. A board someone hands you as one `.html` file answers the same commands.
4. **When the question is what is open,** read what people added too, where the session has a tool for it: the comment threads on a page, the sticky notes (elements of type `note`) on a Whiteboard.
5. **Answer** with what was asked, in the board's own names, and say which domain each thing is in when there are several. When a command adds that an outline isn't as its last save left it, say that too: nothing has checked that change, so something may be missing or wrong ([`GATE.md`](../../reference/GATE.md) → A change past the gate). For what is open: the counts in one line, then each note as its own text, unchanged, grouped by kind; say when a kind has none.

**When another agent needs it** (a subagent that builds a slice, a reviewer, a planning session), hand over the folder's path and the command, or the output of `show` for its slice; never a pasted model.

To bring something onto the board, or change what is there, use `event-model-edit`. What a note means, or what to do about one, belongs to the other skills: `event-model-smells` raises and settles smells, `event-model-review` checks the model against the rules, and a workshop session settles open questions.
