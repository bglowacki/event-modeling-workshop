# When something is stopped

What to do when a save or a publish is stopped, or when an outline was changed without a save; and the rules that only the script judges. Nobody needs this beforehand.

## When the board has changed meanwhile

The publish is refused, because somebody else's went through first. `open` the board's newer files into the same folder (`MODEL.md` → Changing it, step 5), and your edit is put on them, part by part: a scenario stays in its slice, whatever the other one put after it, and what either renamed is renamed in what the other wrote. `open` says what came meanwhile. Nothing can tell whether the two still make sense together, so read it.

Where both changed the same line, or one changed what the other took out, the board's words stand, and yours are in a line under them: `- ? <<yours: …>>`. No save gets past it. Which of the two holds is the user's to say, also when their request seems to say it: they don't know yet what the other one did. Write what they decide, and take the line out. In a run without them, leave the board's words, put yours into a question there (`- ? Or is it called 'Receive tool'?`), and say so in the report. The edit as it was before is in the folder, under `.before/yours`.

## The save gate

In an outline every name is a thread: a view's to its events, a scenario's to its command, another domain's to the event it takes in. `save` follows them all, before the change and after it. When the change has cut one, brought a slice that lacks what its pattern needs, or taken something out without saying so, it writes nothing, names each case and ends with an error. `model.py check board` tells the same beforehand. It stops for

- **a line that wouldn't come through:** something an outline can't hold or takes for something else, such as a comment, a scenario without its `then`, brackets that name no lane. Write it another way;
- **a name that leads nowhere** since the change, in this outline or between it and another, **or that could mean two things** (Names in an outline, Between domains);
- **a slice that lacks a part of its pattern, or holds what it can't:** a command that nobody sends or that stores nothing, a processor without its to-do list, a call to a third party without the command that says what we ask for, a view that nothing feeds, a field of a view when nothing says where its value comes from (`← ?` with a question says that nobody knows), two commands in one slice, a rule of ours that rests on a third party's event (`CHECKLIST.md` → What the script holds). It counts from the step on that the workflow's `status` names: until then it is a model in the making, and the save that moves the status on asks for all that the step needs;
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
- automations drawn in two ways: some with the to-do list in the slice of its command, others with it in a slice of its own. The method has both (`PATTERNS.md` → Slices), the templates the first. Those who practise it say to choose one and keep to it;
- a rule that rests on an event of another domain, the first one that does. That is right between two parts of one system. It is also the moment to ask whether these are two systems at all, or one domain with a swimlane for each part (`BOARD.md` → Hygiene);
- a field on a screen that is like none of what the screen shows or sends: it is missing in the view or the command, or only has another name here;
- a note of more than 15 words.

## At the publish

In Claude Code and Cowork, which run a plugin's hooks, this plugin looks at every publish before it happens. It stops

- an outline that no save has let through, or that goes up without the `index.html` of its save, and the other way round;
- files that would go over another version of the board than the one they came with, and an edit that goes up only in part;
- a publish after which a file is missing that the board needs;
- an edit of an outline on the board itself;
- any of these on the board of a newer version of the plugin, where the way on is an update (`PAGE.md` → An older plugin).

The answer says what is wrong and how to go on, most often: save, then publish what the save lists in one call. Do that; don't look for another way in. It goes by the files, their fingerprints and what the opened folder knows, and can't see the board, so start from the files as the board has them. Where no hooks run, as in chat, claude.ai still refuses files that say an older version; what no save has checked, only the board itself tells, and only afterwards (A change past the gate).

## Without Python

A session without Python can edit the outline in the artifact directly (a text edit on that file's path) and leave the overview to the next save. (Claude Code and Cowork stop that: At the publish.) Nothing checks such an edit, and from then on the board says so to everyone who opens it, until a save has looked at it (A change past the gate). So do it only when it can't wait, and never when the overview names a newer version than `VERSION` in `model.py`; change one thing at a time, look for every other place that uses a name before you touch it, and tell the user.

## A change past the gate

Every save leaves a **fingerprint** of the outline in the page's overview, a short code worked out from its text. Whoever changes the outline on the board without a save leaves the old one there, and nothing has checked that change. From then on the page tells everybody who opens it, every command that reads the outline tells you, and `save` takes no change of yours on top of it. See to that change before you make your own:

1. **Tell the user,** and ask whether they know of it and can get the outline from before: in an earlier version of the artifact, the button **Copy the whole model** stands at the end of what the domain does, and on a page from before 0.53 at the end of its *Open points*.
2. **With the outline from before:** open that one in place of the board's, copy the board's over it in the folder, and save. The gate names all that the change broke or took out.
3. **Without it:** `model.py save board --was unknown`. Every name is checked as in a new outline, and what is gone is told from the overview, which still has the workflows, slices, steps, open notes and the number of scenarios of the last save. Of a field, an arrow, or a step that stands elsewhere too, it knows nothing, and of the steps that a big board leaves out at most how many there were: say so to the user.
4. **Settle each case** as at the gate, with `rename`, `--remove` and `--open`, and publish. Then `open board --published <the new version>`, and make your own change.

In a run without the user, do step 3. When that passes without a flag, go on, and report it. When something leads nowhere or is gone, leave this domain as it is and say so in the report: only the user knows what was meant. Don't write a fingerprint yourself, nor make the page anew to be rid of one: `page` stops at such an outline too.

## Names in an outline (extension)

What a line names has to stand somewhere, and mean one thing. `model.py check` warns of these, and a change that adds one doesn't get through the save gate.

- **Unknown name:** a view's `from`, a scenario's *given* or *when*, or a written source names something the model doesn't have. Also a scenario's *then* and a system after `calls`, when the name is nearly that of something there: else it is an outcome that only its scenario tells, or a system nobody has named yet.
- **Unknown field:** a scenario or a written source gives an element a field it doesn't have. A field that is nothing like the element's own ones is taken for one that this scenario alone tells.
- **Unlisted lane,** or **Unknown status:** a person or a part that no line at the top lists; a status other than *planned*, *in progress* and *done*.
- **Two under one name:** an event and a view called the same, two workflows, or two scenarios of one slice.
- **One thing, two names:** a new command, view, event or slice whose name is almost one that stands there already. A step that comes again keeps its name. Only the save gate names it, because only a change shows which of the two is new; when they really are two things, say `--open`.
- **Unclear name:** a heading that says what kind of thing it is (`Journey: …`, `Slice: …`), or a name with an arrow in it (`Order -> Shipment`). Arrows and journeys aren't written: they follow from the lines ([`OUTLINE.md`](OUTLINE.md)).
- **Silent placeholder:** a `???` with no question under it or its slice, whose name asks nothing either. Then nobody can settle it.
- **Unnamed, not built:** a `~`, which says that the code does it, where every slice that has it is *planned*. That code isn't there to have a name or none.
- **Two slices under one name:** a slice holds a view and a command, and no processor joins them. Name each for what it does.

## Between domains (extension)

What crosses from one domain to another has two ends: an event taken in, and the domain that records it; a call, and what takes it there. The method draws one system and has no rule for this; several models on one board need it. `model.py check` compares both ends (`MODEL.md` → Checks), and calls what it finds an **end without a match**. A name is the same at both ends: the domain's own, or one of its parts'. Nothing is guessed. An event that nobody takes in breaks no rule here, and a domain that has no events, fields or commands yet isn't asked for them.

- **Event nobody sends:** a domain takes in an event that the domain it names doesn't record. When a name there is nearly the same, the check says so.
- **Field nobody sends:** our copy of another domain's event has a field that the event doesn't have there. Knowing fewer fields is fine.
- **Call nobody takes,** or **Call nobody makes:** a domain calls another in which nothing has it as `caller`, or the reverse: it stands as the `caller` in a domain that nothing of its own calls.
- **Direct read:** a domain is the `caller` of another domain's view, and has none of its own, fed by the other's events. This rule is ours, so that each of two domains can change its views without asking the other: in the method's one blueprint, a screen may read any view. A system without an outline here that reads a view of ours through our API makes an ordinary call.
- **One system, two names:** names of outside systems that differ only in case, spaces or punctuation.

An outline that is wrong about its own system is *fixable*. Where the systems really don't fit, the model is right and the finding is *as-is*: note it at the end where it shows (`! Gap: …`); the check goes on naming it until the code changes.
