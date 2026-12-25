---
name: "event-model-edit"
description: "Event model edit: bring one request onto an event model board: add a feature, a rule, a field, a screen or an open question, change, rename or take off what is there, or mark what is built by now. Use for direct requests such as \"add this to the board\", \"it's called X now\", \"this is done\". To model a workflow with the user step by step use event-modeling-workshop, to build one from code inverse-event-modeling."
argument-hint: "<what to add, change or take off>"
---

# Event model edit

Bring one request onto the board, whatever steps of the method it touches. The user's request is their agreement for what it says; what you add to it shows as an assumption or a question. All you need is here and in what the script prints: it knows the method's rules, stops a change that breaks one, and says how to put it right. The other reference files are for longer work.

1. **Find the board:** the link the user gives, or the one the project keeps (the repository's `CLAUDE.md` or `AGENTS.md`, the docs of a claude.ai Project). Otherwise list the artifacts whose title or description holds `event model` or the system's name. Several, or none: ask. A Whiteboard is changed as [`WHITEBOARD.md`](../../reference/WHITEBOARD.md) → Drawing it says; steps 3 to 6 here take the place of its fourth.
2. **Open its files in a fresh folder.** Get `index.html`, the outline of the domain, and those of the domains it talks to, with a read that saves them to disk, and note the version they came with. Then `model.py open board <the files> --version <that version>`, with [`model.py`](../../reference/model.py) from this plugin. It gives each file its own name and keeps how they came, so you make no copies.
3. **See what is there:**
   - **What is built, or a name,** needs no reading: `model.py mark board "<slice>" done` (or `planned`, `in progress`) and `model.py rename board "<old>" "<new>"`, then step 7. Both reach every place: a card, slice, spec or field (`"Order placed.address"`), and what crosses in every outline. Words on screens and buttons, in notes and in sentences you change by hand.
   - **A question or a note:** `model.py find board "<text>"` or `show` what it is about, and put the line under it.
   - **Everything else:** `model.py show board "<name>"` for each slice the request touches, those that use what it changes, and each event you build on. It ends with the lines to read and change. Read an outline whole only when it is short: `open` lists the slices of a long one.

   In an outline, `##` is a workflow, `###` a slice with its state, in the order things happen. Under a slice, at the margin, its command, its view or an outside system's event; indented under each, what belongs to it; then its specs. Fields stand in braces once, with example values. A spec says only what differs: `{amount: 20}`, `{-amount}` left out, `{only none}` nothing there.
4. **Write it down.** What only changes a step that is there, such as a rule or a field, goes into that step's slice. Each new thing that somebody does or sees, or the system does, is a slice of its own: `model.py template` says which pattern to take, and `model.py template <pattern>` prints what a slice of it holds. Fill it in, in the board's words, and put it where it happens in the story.
5. **Follow it through the rest of the model:**
   - **Who has to see it:** each view that shows something else because of a new event. Its slice stands again after the event, with that `from` and its screen, and the spec for it goes to its first place. A new field stands in the command, in the event, and in each view and screen that shows it.
   - **What it forbids or allows:** a spec with `given <the event>` at each command it matters to.
   - **What is built:** a slice that says `[done]` and now has to do something else is `[planned]` again (`mark`), at every place where it stands; one in progress stays so. A new name, a note or other words change nothing.
   - **The other end:** what comes from another domain, or goes there, stands in both outlines.
   - **The workflow's lines** (`>`), where they are no longer true. Its `status` stays: it tells how far the workshop got.
6. **Decide nothing for the user.** What the request leaves open is a question, and no spec settles it: `- ? <question>`, on a line of its own right under the line it is about (a slice or a card, never a spec) and indented under it. What you had to take for granted stands there as `- Assumed: <what>`; a screen that nobody asked for is that too. Each is one sentence of at most 15 words, about the business.
7. **Save the folder:** `model.py save board --by event-model-edit`. It takes every outline you changed, or none: it writes nothing until all of it holds together, and names what is in the way. Put that right. `--remove "<name>"` is only for what the request takes off, `--open "<name>"` only for what the user has to settle, with a question on it. Then go through what it lists *to look at*, put right what you didn't mean, and save again, as often as you like.
8. **Publish** what the save lists at its end, all of it and nothing else, in one call to the same artifact: the files, and the version they go over. Give it a short label of your own (`Kitchen: + rate a dish`). When it is refused, somebody changed the board since. Get the files again and `open` them into the same folder, with their version: your edit is put on them. Read what came meanwhile, save, and publish. Where both of you changed the same line, `open` shows it, and the user decides which holds. Never send the files you have over a newer version, or what the other one changed is gone. When it went through and there is more to change, first `model.py open board --published <the new version>`.
9. **Tell the user** what the board says now, what you assumed and what is open. One request needs no session log, no review and no pass for smells; after more than three new slices, offer `event-model-review`.

Without Python, write by [`TEMPLATES.md`](../../reference/TEMPLATES.md) and change the outline on the board as [`MODEL.md`](../../reference/MODEL.md) → Changing it says.
