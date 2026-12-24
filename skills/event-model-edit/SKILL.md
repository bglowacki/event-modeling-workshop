---
name: "event-model-edit"
description: "Event model edit: bring one request onto an event model board: add a feature, a rule, a field, a screen or an open question, change, rename or take off what is there, or mark what is built by now. Use for direct requests such as \"add this to the board\", \"it's called X now\", \"this is done\". To model a workflow with the user step by step use event-modeling-workshop, to build one from code inverse-event-modeling."
argument-hint: "<what to add, change or take off>"
---

# Event model edit

Bring one request onto the board, whatever steps of the method it touches. The user's request is their agreement for what it says; what you add to it shows as an assumption or a question. All you need is here and in what the script prints: it knows the method's rules, stops a change that breaks one, and says how to put it right. The other reference files are for longer work.

1. **Find the board:** the link the user gives, or the one the project keeps (the repository's `CLAUDE.md` or `AGENTS.md`, the docs of a claude.ai Project). Otherwise list the artifacts whose title or description holds `event model` or the system's name. Several, or none: ask. A Whiteboard is changed as [`WHITEBOARD.md`](../../reference/WHITEBOARD.md) → Drawing it says; steps 3 to 7 here take the place of its fourth.
2. **Get its files** into a fresh folder, side by side and under their own names: `index.html`, the outline of the domain, and those of the domains it talks to. Note the version they came with, and keep each outline you are going to change as it is: `cp orders.md was.md`.
3. **See what is there:** the overview at the top of `index.html`, then the outline itself. It is short: `##` a workflow, `###` a slice with its state, in the order things happen. Under a slice, at the margin, its command, its view or an outside system's event; indented under each, what belongs to it; then its specs. Fields stand in braces once, with example values. A spec says only what differs: `{amount: 20}`, `{-amount}` left out, `{only none}` nothing there.
4. **Write each thing the request asks for as a slice of its own.** The script is [`model.py`](../../reference/model.py): `model.py template` says which pattern to take, and `model.py template <pattern>` prints what a slice of it holds. Fill it in, in the board's words, and put it where it happens in the story. What only changes a step that is there, such as a rule or a field, goes into that step's slice.
5. **Follow it through the rest of the model:**
   - **Who has to see it:** each view that shows something else because of a new event. Its slice stands again after the event, with that `from` and its screen, and the spec for it goes to its first place. A new field stands in the command, in the event, and in each view and screen that shows it.
   - **What it forbids or allows:** a spec with `given <the event>` at each command it matters to.
   - **What is built:** a slice that says `[done]` and now has to do something else is `[planned]` again, at every place where it stands; one in progress stays so. A new name, a note or other words change nothing.
   - **The other end:** what comes from another domain, or goes there, stands in both outlines.
   - **The workflow's lines** (`>`), where they are no longer true. Its `status` stays: it tells how far the workshop got.

   For a name, `model.py rename <file> "<old>" "<new>"` reaches every place in that outline: a card, slice, spec or field (`"Order placed.address"`). Words on screens, buttons and in sentences you change by hand.
6. **Decide nothing for the user.** What the request leaves open is a question, and no spec settles it: `- ? <question>`, on a line of its own right under the line it is about (a slice or a card, never a spec) and indented under it. What you had to take for granted stands there as `- Assumed: <what>`; a screen that nobody asked for is that too. Each is one sentence of at most 15 words, about the business.
7. **Save:** `model.py save orders.md --was was.md --by event-model-edit`. It writes nothing until the change holds together, and names what is in the way. Put that right. `--remove "<name>"` is only for what the request takes off, `--open "<name>"` only for what the user has to settle, with a question on it. Then go through what it lists *to look at*. When two outlines changed, change both first, then save the one and the other. To change something after that, first copy the saved outline to `was.md` again; a second entry in the Log does no harm.
8. **Publish** the outlines you changed and `index.html`, and only these, in one call to the same artifact, with the version you noted as the base and a short label (`Kitchen: + rate a dish`). When it is refused, somebody changed the board since: get the files again, and make the change on those.
9. **Tell the user** what the board says now, what you assumed and what is open. One request needs no session log, no review and no pass for smells; after more than three new slices, offer `event-model-review`.

Without Python, write by [`TEMPLATES.md`](../../reference/TEMPLATES.md) and change the outline on the board as [`PAGE.md`](../../reference/PAGE.md) → Changing it says.
