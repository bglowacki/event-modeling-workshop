# The model: one outline per domain

Each domain's model is one Markdown outline. The board is drawn from it, the checks read it, and every agent works on it; nobody works on the picture. [`model.py`](model.py) answers questions about an outline in a few hundred tokens, so a model never has to be read whole to know what is in it.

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

**Files first, then questions.** Save what you need to disk (a read with `paths`, `out_dir` or `as_file`), so that nothing passes through the conversation: from a page, `index.html` and the domain's file ([`PAGE.md`](PAGE.md)); from a Whiteboard, the saved model ([`WHITEBOARD.md`](WHITEBOARD.md)), which `model.py` reads as it is. Without Python, open the page for its overview and then read the outline itself: its headings are its index.

**Handing work on:** a subagent, a reviewer or a coding session gets the outline's path and the command to run, not a pasted model. For building a slice, `show` on that slice is the whole brief.

## The outline

```markdown
# Ordering

- project: Shop
- language: Python
- people: Customer, Manager
- events: Ordering, Payments
- outside: Restaurant
- ? Can an order be changed after it was placed?

## Order a meal
A customer orders from a restaurant and follows the order until it is accepted.

- status: 7 Elaborate Scenarios · reviewed · 2026-12-22 · 41dfb47

> Starts: a customer places an order.
> Produces: an accepted order.

### Place an order [done]
- command Place order {order_id: o-17, items: 2 × ramen, address: Main St 1}
  - screen Menu (Customer): items, address [Place order]
  - event Order placed {order_id: o-17, items: 2 × ramen, address: Main St 1}
    - ! Gap: the price isn't recorded with the order
- spec A customer places an order
  - when Place order
  - then Order placed
- spec Nothing in the basket
  - when Place order {-items}
  - then refused: the basket is empty

### Accept the order [planned]
- event Order taken (Restaurant) {order_id: o-17}
- view Orders the restaurant has taken
  - from Order taken
- command Accept order {order_id: o-17}
  - processor Accept the order reads Orders the restaurant has taken
  - event Order accepted {order_id: o-17}

# Log
- 2026-12-22 17:40 event-modeling-workshop: + slice Accept the order
- formerly Order created → Order placed
```

- **Headings:** `##` a workflow, with its purpose in a line, its `status` (it starts with the step's number) and its summary in `>` lines; `###` a slice, with `[planned]`, `[in progress]` or `[done]`; one planned by name alone is just its heading. From top to bottom is from left to right in time.
- **A list line at the margin starts a moment** of the story: a `command`, a `view`, or an outside system's `event`. What belongs to it is indented under it: under a command, who sends it and the events it stores; under a view, `from` and each event that feeds it, and who reads it. An automation or a translation is one slice: the outside event, the to-do list, the command.
- **Who sends or reads:** `screen <name> (<lane>): field, field [Action] [Action]`, `caller <name>: POST /orders`, `processor <name> reads <view>`. A processor that calls an outside system stands under its to-do list: `processor <name> calls <system>`; the answer comes back as an outside event. A screenshot goes under its screen: `- image _blob/<id> 1440x900`.
- **Another domain, or a system without an outline here:** in `outside:`, after `calls` and as a `caller`, the name of a domain on the board, or of one of its parts, means that domain, so write it exactly as it is there. Of any other name the board says *not modeled here* and no more, until a domain of that name joins it. A system named only in a summary shows up nowhere: give it the event, the call or the caller it stands for.
- **Third parties:** `third parties: GitHub, Mail provider` names the systems somebody else runs, whether they send events, are called or call. Each has a lane for its events, so it needs no place in `outside:` too. One outline that says it is enough for the whole board. A part of your own system is never a third party, modeled or not (`CHECKLIST.md` → Unexplained name).
- **People:** `people:` names whoever uses the screens, and each screen says whose it is. Someone who works without a screen, with a script or a call to the API, stands there too, and is the `caller`: `caller Operator: POST /retries`. The same person has the same name in every domain, because the Landscape goes by the name.
- **Lanes:** an event is in the first lane of `events:` unless it names another: `event Order paid (Payments)`. `system:` names the lane processors sit in.
- **Fields are written once,** with example values, in braces where the element first stands. A spec says only what differs: `{address: none}`; `{-items}` leaves one out; `{only reason: late}` is nothing but these, and `{only}` nothing at all.
- **Specs** stand under their slice: a line each for `given`, `when` and `then`. `then refused: <why>` when the command can't succeed, `then nothing` when nothing happens. A view's spec has no `when`; where the view has no row for it any more, it ends with `then <view> {only none}`.
- **Arrows and journeys have no line.** An arrow follows from what stands under what, and from `from <event>` and `reads <view>`. A journey is where the arrows lead, and the page works it out. Nor does anything say where a card sits.
- **What a slice holds** depends on its pattern. [`TEMPLATES.md`](TEMPLATES.md) has one of each to fill in, and `model.py template <pattern>` prints it.
- **A to-do list** has under `from` what puts a row on it. The event of its own command takes the row off, and happens only later, so that stands in a spec of the list.
- **`???` before a name** is a placeholder (`BOARD.md` → Notation): `event ??? Reply cancelled`, `view ??? Orders to retry`, `screen ??? Who records the payment? (Manager)`.
- **Notes** stand right under the line they are about (the domain, a slice, an element; never a scenario) and start as `BOARD.md` → Findings says: `! Gap:`, `? `, `Assumed:`, `Accepted:`.
- **The same slice again:** repeat its heading where the story returns to it, with the moment alone; its specs stay at its first place.
- **A field's source** is worked out from the example values: the same value in the command, or in an event given before, is where it comes from. So give different things different examples. Write a source down only where the examples can't show it: `opened_by: anna ← signed-in user`, `branch: main ← Repository added.default_branch`, `total: 36 € ← the sum of the items`, `customer_id: c-1 ← ?` when nobody knows. A comma ends it.
- **What something was called before** stands at the end of the Log, a line each: `formerly <the old name> → <the one of now>`. `rename` and `save` write it, for the domain, its workflows, slices and specs, and everything that stands on a card, and keep the last 100. So a link with the old name still leads there (`PAGE.md` → Addresses), and whoever uses that name in the outline is told the new one. For a name that changed before anybody wrote it down, add the line yourself.
- **A name that holds the outline's own punctuation** (`, ` in a list, `: `, ` {`, `[`, or brackets at its end) goes in double quotes.
- The other lines at the top: `replaces:` a board this one took over from; `place:`, `page:` and `timeline:` matter only on a Whiteboard.

**The first steps** use less of it. Until there are commands, a line is just `- event <name>`, a screen with the events it leads to indented under it, or a screen alone that shows something. Once a workflow has slices, what belongs to none yet stands under `### (not sliced yet)`.

## Changing it

1. **Open the files** in a fresh folder: `model.py open board <the files> --version <the version they came with>` (`PAGE.md` → Changing it). They are `index.html`, which carries the overview, this domain's outline, and those of the domains it talks to (the overview's lines under it name them), to check both ends of what crosses. The folder keeps how they came, so no copy has to be made. When one was changed without a save, `open` says so: see to that first (A change past the gate).
2. **Edit the outline as text,** only the lines that change. A new slice starts from its template (`model.py template`). A slice that says `[done]` and now has to do something else is `[planned]` again, at every place where it stands; a new name, a note or other words change nothing. A name: `model.py rename board "<old>" "<new>"`, which reaches every place that uses it, in the other outlines too when it crosses (an event, a domain or a part of one, a person, another system), and writes the old one down where a link can lead to the thing, so not for a person, a part or another system; words on screens, on buttons and in sentences are changed by hand. A spec's title too, and a field: `"Order placed.address"` for that element's, `"address"` for all that have one. When it could mean several things, nothing changes and it says how to name the right one. Two people that get one name are one from then on, and so are two other systems.
3. **Save the folder:** `model.py save board --by <skill>`. It takes every outline that you changed there, or none of them. Each change has to get through the save gate first (below). Then `save` tidies the files, adds the change to each Log, and brings the page's overview and its Landscape up to date; it prints what changed, every warning, every end without a match in another domain, what the change leaves *to look at*, and what to publish. Settle each point: put it right and save again, or tell the user. Saving again is free: until the publish, an edit is one entry in the Log, however often it was saved. It also says which neighbours it couldn't check because their outlines aren't there. An outline that is new in the folder is a new domain. When there is a newer page than the board's, it says that too (`PAGE.md` → A newer page); when a newer version of the plugin has written the board, it stops and changes nothing.
4. **Put it on the board:** publish what the save lists (`PAGE.md` → Changing it).

**A Whiteboard** has no `index.html` to open. Keep the outline as it is before you change it, `cp ordering.md was.md`, save it with `model.py save ordering.md --was was.md --by <skill>`, and draw it (`WHITEBOARD.md` → Drawing it).

One batch of changes per step or run, inside one domain.

### When the board has changed meanwhile

The publish is refused, because somebody else's went through first. `open` the board's newer files into the same folder (`PAGE.md` → Changing it, step 4), and your edit is put on them, part by part: a scenario stays in its slice, whatever the other one put after it, and what either renamed is renamed in what the other wrote. `open` says what came meanwhile. Nothing can tell whether the two still make sense together, so read it.

Where both changed the same line, or one changed what the other took out, the board's words stand, and yours are in a line under them: `- ? <<yours: …>>`. No save gets past it. Which of the two holds is the user's to say, also when their request seems to say it: they don't know yet what the other one did. Write what they decide, and take the line out. In a run without them, leave the board's words, put yours into a question there (`- ? Or is it called 'Receive tool'?`), and say so in the report. The edit as it was before is in the folder, under `.before/yours`.

### The save gate

In an outline every name is a thread: a view's to its events, a scenario's to its command, another domain's to the event it takes in. `save` follows them all, before the change and after it. When the change has cut one, brought a slice that lacks what its pattern needs, or taken something out without saying so, it writes nothing, names each case and ends with an error. `model.py check board` tells the same beforehand. It stops for

- **a line that wouldn't come through:** something an outline can't hold or takes for something else, such as a comment, a scenario without its `then`, brackets that name no lane. Write it another way;
- **a name that leads nowhere** since the change, in this outline or between it and another, **or that could mean two things** (`CHECKLIST.md` → The outline, Between domains);
- **a slice that lacks a part of its pattern, or holds what it can't:** a command that nobody sends or that stores nothing, a processor without its to-do list, a view that nothing feeds, a field of a view when nothing says where its value comes from (`← ?` with a question says that nobody knows), two commands in one slice, a rule of ours that rests on another system's event (`CHECKLIST.md` → What the script holds). It counts from the step on that the workflow's `status` names: until then it is a model in the making, and the save that moves the status on asks for all that the step needs;
- **something gone that you didn't name:** a workflow, slice, command, view, event, screen, scenario, note or field, or the last arrow out of an event. What moved, goes by another name, or is told by its own scenario now isn't gone.

What you didn't mean, put right: a name in every place that uses it (`rename`), an end in the other outline as well. A part that nobody can name yet is there as `??? <what is missing>`, with a question under it. What you did mean, say with the save, once for each:

- `--remove "<name>"`: this is to go, with everything in it, whatever came in its place. A scenario or a note goes by a part of its text too. For a former name: nothing is to lead there from it any more.
- `--open "<name>"`: this is to stay so for now, because its other end comes later or is the user's to decide. Put a question on it, so that somebody does.

**When something else stands where something is gone,** the script can't always tell a new name from another thing. It takes the two for one only when the signs are clear, and lists the others after the save. If one of those is the same thing under another name, put the line it gives under `# Log` and save again; then the old links lead to it. If not, leave it: they say that it is gone.

A flag is a statement that the change is meant, never a way past the gate. When you can't tell, ask the user; in a run without them, keep what was there, or leave the name open with a question, and say in the report what you removed and left open. When another domain takes in an event that is gone or renamed here, tell the user, and change that outline too once they agree. What was so before the change stops nobody.

**What is left to look at** after a save, and in `check`, is only what the change brought and the script can't judge:

- a slice that does something else now and still says `[done]`;
- a scenario that tells another story than the arrows: it is given an event that never reaches the view, or ends with one that only another command stores;
- what the change took out of something that is still there, or put something else for: a scenario's step, a screen's field, button or person, an arrow into a view. It is right when the request says so, and a slip when it doesn't;
- a command or a view with no spec, or an event that feeds a view while no spec says what it does there;
- an event that nothing reads, a view that nobody reads, a button that sends no command, a value that starts inside the system;
- a note of more than 15 words.

### At the publish

In Claude Code and Cowork, which run a plugin's hooks, this plugin looks at every publish before it happens. It stops

- an outline that no save has let through, or that goes up without the `index.html` of its save, and the other way round;
- files that would go over another version of the board than the one they came with, and an edit that goes up only in part;
- a publish after which a file is missing that the board needs;
- an edit of an outline on the board itself.

The answer says what is wrong and how to go on, most often: save, then publish what the save lists in one call. Do that; don't look for another way in. It goes by the files, their fingerprints and what the opened folder knows, and can't see the board, so start from the files as the board has them. Where no hooks run, as in chat, claude.ai still refuses files that say an older version; what no save has checked, only the board itself tells, and only afterwards (below).

### A change past the gate

Every save leaves a **fingerprint** of the outline in the page's overview, a short code worked out from its text. Whoever changes the outline on the board without a save leaves the old one there, and nothing has checked that change. From then on the page tells everybody who opens it, every command that reads the outline tells you, and `save` takes no change of yours on top of it. See to that change before you make your own:

1. **Tell the user,** and ask whether they know of it and can get the outline from before: in an earlier version of the artifact, the button **Copy the whole model** stands at the end of what the domain does, and on a page from before 0.53 at the end of its *Open points*.
2. **With the outline from before:** open that one in place of the board's, copy the board's over it in the folder, and save. The gate names all that the change broke or took out.
3. **Without it:** `model.py save board --was unknown`. Every name is checked as in a new outline, and what is gone is told from the overview, which still has the workflows, slices, steps, open notes and the number of scenarios of the last save. Of a field, an arrow, or a step that stands elsewhere too, it knows nothing, and on a big board not even the steps it leaves out: say so to the user.
4. **Settle each case** as at the gate, with `rename`, `--remove` and `--open`, and publish. Then `open board --published <the new version>`, and make your own change.

In a run without the user, do step 3. When that passes without a flag, go on, and report it. When something leads nowhere or is gone, leave this domain as it is and say so in the report: only the user knows what was meant. Don't write a fingerprint yourself, nor make the page anew to be rid of one: `page` stops at such an outline too.

## Checks

`model.py check` (and `save`) gives **warnings**, each to be fixed in the model and named as in `CHECKLIST.md`: **No trigger**, **Broken chain**, **No to-do list**, **No source**, **Screen without view**, **Implausible order**, **Split step**, **Several state changes in one slice**, **Missing translation**, **Two sources in one translation**, **Lane by card type**, **Wrong spec form**, two slices under one name, a note on something the model doesn't have, and the rules of `CHECKLIST.md` → The outline. A change can't bring a new one (The save gate), so those that `save` still prints were there before, were left open, or belong to a step the workflow hasn't come to. Checks that need commands wait until the workflow's status reaches Identify Inputs, those that need views until Identify Outputs.

**Between domains,** `check` takes all of a board's outlines at once (their folder, or the board as one `.html` file) and lists the **ends without a match**: **Event nobody sends**, **Field nobody sends**, **Call nobody takes** or **makes**, **Direct read**, **One system, two names** (`CHECKLIST.md` → Between domains). Given one outline, `check` and `save` compare it with those beside it that the page's `index.html` names, and say so when there is none. An end without a match is a mistake in one of the two outlines, or how the systems really are; only the first is fixed in the model.

`--observe` adds **observations**: facts for the reviewer and `event-model-smells` to look into, never errors: an event stored by several commands and one that nothing reads, here or in another domain it was checked with (outcomes that only scenarios show included), a view read in several slices, alternative outcomes drawn as columns, commands and views with no scenario yet, and what a save would leave *to look at* if the whole outline had just come (The save gate). Without it, `check` says in a line how many there are.

`model.py fields` is the completeness check on fields: each **Untraced field**, and the values that start inside the system (right for an id or a time, otherwise a source is missing). It also lists the fields of views that are *only guessed*: no example shows where they come from, so the script takes them for worked out from what feeds the view, until somebody writes the source down. And, by their words, the fields on a screen that are like none of what it shows or sends, and those of a command that neither its screen nor its to-do list has: some only have another name; one that is missing belongs in the view or the command.

## Example

[`examples/order-demo/`](../examples/order-demo/) holds three complete outlines that talk to each other (the Order, Restaurant and Courier systems of fraktalio's demo, from three repositories) and their page.
