# The model: one outline per domain

Each domain's model is one Markdown outline. The board is drawn from it, the checks read it, and every agent works on it; nobody works on the picture. [`model.py`](model.py) answers questions about an outline in a few hundred tokens, so a model never has to be read whole to know what is in it. How an outline is written is in [`OUTLINE.md`](OUTLINE.md).

## Reading it cheaply

Go down only as far as the question needs:

| To know | Read (`<board>`: a folder with a board's files, or some of its outlines) | About |
|---|---|---|
| what is on the board and what is going on: every domain, each slice in a line with its status, who uses it, what crosses between domains and where the two ends don't match, what is open, the last changes | the **overview** at the top of the page itself, or `model.py brief index.html`; for one domain, or on a Whiteboard, `model.py brief <file>` | 1,000 tokens a domain, 4,000 at most |
| where a word stands: a field, a reason, a name, a piece of a note | `model.py find <board> "<text>"` | 50 to 500 |
| what a person does, in one domain or in all of them | `model.py find <board> "(<person>)"`, such as `"(Customer)"`; without a screen, `"caller <person>"` | 50 to 500 |
| one slice, enough to build it: its command or view, its specs, the events it needs from other slices with their fields, who uses what it stores, and in another domain what takes its call or sends its command | `model.py show <board> "<slice>"` | 500 |
| one event, command, view, screen or spec: who stores it, who reads it (another domain too, when the page's `index.html` is beside the file), the specs it's in | `model.py show <board> "<name>"`; a name it had before does too, one whose words are split or joined otherwise, and what stands after the `#` in a link to the page | 250 |
| where domains don't fit together: an event nobody sends, a call nobody takes | `model.py check <board>` | 100 |
| what is unsettled | `model.py notes <board> [problem \| question \| assumption \| placeholder \| accepted]` | 300 |
| where a field comes from and goes, and which have no source | `model.py fields <board> ["<element>" or "<field>"]` | 200 |
| everything | the file | 3,000 |

The numbers are for a domain of 3 workflows, 9 slices and 32 specs. The same domain read as a Whiteboard's elements takes about 40,000.

**Files first, then questions.** Save what you need to disk (a read with `paths`, `out_dir` or `as_file`), so that nothing passes through the conversation: from a page, `index.html` and the domain's file; from a Whiteboard, the saved model ([`WHITEBOARD.md`](WHITEBOARD.md)), which `model.py` reads as it is. Without Python, open the page for its overview and then read the outline itself: its headings are its index.

**Handing work on:** a subagent, a reviewer or a coding session gets the folder's path and the command to run, not a pasted model. For building a slice, `show` on that slice is the whole brief.

## Changing it

1. **Get the files** from the artifact, with a read that saves them, and note the version they came with. They are `index.html`, which carries the overview, this domain's outline, and those of the domains it talks to (the overview's lines under it name them), to check both ends of what crosses. Open them in a fresh folder: `model.py open board <the files> --version <the version they came with>`. A tool may call its copies what it likes: `open` gives each its own name, and keeps in the folder how they came, so no copy has to be made. Where a read can't save files (a board that someone else has edited too, for some tools), write each to disk from the answer, whole and unchanged (the tag around the text may stay), and open those: `open` says when an outline didn't come through. When one was changed without a save, `open` says so: see to that first (`GATE.md` → A change past the gate).
2. **Edit the outline as text,** only the lines that change. A new slice starts from its template (`model.py template`). A slice that says `[done]` and now has to do something else is `[planned]` again, at every place where it stands; a new name, a note or other words change nothing. A name: `model.py rename board "<old>" "<new>"`, which reaches every place that uses it, in the other outlines too when it crosses (an event, a domain or a part of one, a person, another system), and writes the old one down where a link can lead to the thing, so not for a person, a part or another system; words on screens, on buttons and in sentences are changed by hand. A spec's title too, and a field: `"Order placed.address"` for that element's, `"address"` for all that have one. When it could mean several things, nothing changes and it says how to name the right one. Two people that get one name are one from then on, and so are two other systems.
3. **Save the folder:** `model.py save board --by <skill>`. It takes every outline that you changed there, or none of them. Each change has to get through the save gate first (when its message isn't clear from its own words: [`GATE.md`](GATE.md) → The save gate). Then `save` tidies the files, adds the change to each Log, and brings the page's overview and its Landscape up to date; it prints what changed, every warning, every end without a match in another domain, what the change leaves *to look at*, and what to publish. Settle each point: put it right and save again, or tell the user. Saving again is free: until the publish, an edit is one entry in the Log, however often it was saved. It also says which neighbours it couldn't check because their outlines aren't there. An outline that is new in the folder is a new domain. When there is a newer page than the board's, it says that too (`PAGE.md` → A newer page); when a newer version of the plugin has written the board, it stops and changes nothing.
4. **Publish what the save lists,** all of it and nothing else, in one call to the same artifact, keeping its other files. The save names the files and the version they go over. Give that a short label with the domain's name and what the request brought (`Ordering: + accept an order`); a long one is cut. Open pages show the new version by themselves, and whoever is on a card or a timeline stays on it.
5. **It went through:** `model.py open <the folder> --published <the new version>`, before anything else is changed there. Then the folder is ready for the next change.

   **It was refused:** somebody has changed the board since. Get the files again and `open` them into the same folder, with their version. Your edit is put on them, and what changed meanwhile is said (where both changed the same line: `GATE.md` → When the board has changed meanwhile). Read that, save, and publish; refused once more, do the same once more. Never send the files you have over a newer version: claude.ai compares only the number, so what the other one changed would be gone, and the board would look whole.

**A Whiteboard** has no `index.html` to open. Keep the outline as it is before you change it, `cp ordering.md was.md`, save it with `model.py save ordering.md --was was.md --by <skill>`, and draw it (`WHITEBOARD.md` → Drawing it).

One batch of changes per step or run, inside one domain.

A session without Python can edit the outline in the artifact directly (a text edit on that file's path) and leave the overview to the next save. (Claude Code and Cowork stop that: `GATE.md` → At the publish.) Nothing checks such an edit, and from then on the board says so to everyone who opens it, until a save has looked at it (`GATE.md` → A change past the gate). So do it only when it can't wait, change one thing at a time, look for every other place that uses a name before you touch it, and tell the user.

## Checks

`model.py check` (and `save`) gives **warnings**, each to be fixed in the model and named as in `CHECKLIST.md`: **No trigger**, **Broken chain**, **No to-do list**, **No source**, **Screen without view**, **Implausible order**, **Split step**, **Several state changes in one slice**, **Missing translation**, **Two sources in one translation**, **Lane by card type**, **Wrong spec form**, two slices under one name, a note on something the model doesn't have, and the rules of `GATE.md` → Names in an outline. A change can't bring a new one (`GATE.md` → The save gate), so those that `save` still prints were there before, were left open, or belong to a step the workflow hasn't come to. Checks that need commands wait until the workflow's status reaches Identify Inputs, those that need views until Identify Outputs.

**Between domains,** `check` takes all of a board's outlines at once (their folder, or the board as one `.html` file) and lists the **ends without a match**: **Event nobody sends**, **Field nobody sends**, **Call nobody takes** or **makes**, **Direct read**, **One system, two names**, each with a sentence that says what is wrong (the rules behind them: `GATE.md` → Between domains). Given one outline, `check` and `save` compare it with those beside it that the page's `index.html` names, and say so when there is none. An end without a match is a mistake in one of the two outlines, or how the systems really are; only the first is fixed in the model.

`--observe` adds **observations**: facts for the reviewer and `event-model-smells` to look into, never errors: an event stored by several commands and one that nothing reads, here or in another domain it was checked with (outcomes that only scenarios show included), a view read in several slices, alternative outcomes drawn as columns, commands and views with no scenario yet, and what a save would leave *to look at* if the whole outline had just come (`GATE.md` → What is left to look at). Without it, `check` says in a line how many there are.

`model.py fields` is the completeness check on fields: each **Untraced field**, and the values that start inside the system (right for an id or a time, otherwise a source is missing). It also lists the fields of views that are *only guessed*: no example shows where they come from, so the script takes them for worked out from what feeds the view, until somebody writes the source down. And, by their words, the fields on a screen that are like none of what it shows or sends, and those of a command that neither its screen nor its to-do list has: some only have another name; one that is missing belongs in the view or the command.

## Example

[`examples/order-demo/`](../examples/order-demo/) holds three complete outlines that talk to each other (the Order, Restaurant and Courier systems of fraktalio's demo, from three repositories) and their page.
