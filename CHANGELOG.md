# Changelog

## 0.75.4: a whole model in the first session

A workshop takes one step per session. By its own estimate that is eight to ten sessions until a model is finished, and until the last of them nobody has anything to build from.

- **A first pass** takes one small workflow, three to six slices, through all seven steps in one session. There are five rounds with a question or two each, and Claude's own suggestion beside them. The board shows what has been settled after every round. The steps and their order are the method's, and only the workflow is small.
- **What the user decides, and what follows from it.** They say what happens, who sees what, whose it is and what can stand in the way. The commands behind the buttons and the views behind the screens follow from that, so Claude draws them and has them checked.
- **It ends with the check,** as any model does: no warnings, and no field without a source. What the pass left out stands at the top of the board as a question.
- **Setup offers it** where nothing of a domain is modeled yet. Everything after that goes on one step a session, as before.

### On an existing board

Nothing changes.

### Checked, and not

- **Gone through by hand** once, with the script alone: a library that lends books, in five rounds. No save stopped for something that was right, and the check found a field on a screen that nothing brought there.
- **Not checked:** what an agent makes of the text, and what a user thinks of it.

## 0.75.3: one question instead of thirteen

Claude Code asks before it reads a file outside the project, and before it runs a script. A plugin's own files and script are no exception, and this one has a lot of both. And what Claude Code offers against that, *don't ask again for `python3`*, lets any Python run.

| In Claude Code's default mode, questions about the plugin's own files and script | Before | Now |
|---|---|---|
| Ask the board | 3 | 1 |
| One change | 5 | 1 |
| The first message of a workshop | 8 | 1 |
| The first message of an extraction | 9 | 1 |
| A review, its reviewer included | 13 | 1 |

- **A skill asks once,** whether Claude may use it. Until your next message it then reads the plugin's own files and runs `reference/model.py` without asking, and so does the reviewer that it starts. *Don't ask again* is for that one skill. Started with a `/`, a skill doesn't ask at all.
- **Nothing else is allowed by that.** Claude goes on asking about any other command, any other change to your files and what is published.
- **The script writes over nothing of yours.** It puts a board where Claude tells it to, and now nobody is asked about the place. So `page`, `open` and `convert` stop at a file that isn't a board's, such as your own `index.html`. Until now they wrote over it. `layout.py`, which Claude still asks about, no longer empties a folder that it didn't fill.
- **A workshop goes on over many messages,** and there Claude asks about the script again. The README has three lines for your settings that allow the plugin's own skills, files and scripts, whatever its version, and nothing else. With them it asks nothing.
- **Where nobody can answer,** as with `claude -p`, a skill needs a permission to start now: `Skill(event-modeling-workshop:*)`. Until now it started, and then could neither read its files nor run its script without two others.
- **Every skill spells the script's call out,** because Claude Code goes by the spelling.
- **What only a session without Python needs** stands in `GATE.md` now. So the workshop, an extraction, a review and a smells run read less than before, though each skill says more.

### On an existing board

Nothing changes.

### Checked, and not

- **In Claude Code itself,** 2.1.358, with the plugin installed from a marketplace and a stand-in for the model that made each skill's own calls. The lines from the README were tried as they stand there, over three messages. Eight attempts to get something else past them were stopped, such as a path that climbs out of the plugin's folder.
- **Not checked:** auto mode, whose safety check looks at the start of a skill now as well and takes a real model; Windows, where the line may not cover the plugin's files; Cowork; and an organization's own rules.

## 0.75.2: a refusal is no event

An extraction made a card of every place where the code turns something down, such as a photo that is too large, and said that the method counts it as an event. The method's texts count only what changes something. The plugin disagreed with itself too: its glossary calls a refusal a scenario, `check --observe` said of such a card that it belongs in the specs, and the last step of the same extraction took it off the timeline again.

- **What changes nothing gets no card.** The first step of an extraction leaves refusals alone, and Elaborate Scenarios finds them in the checks of each command: `then refused: <why>`. Where the business may want to know of one, a question asks whether it should be recorded.
- **What does change something keeps its card,** also when nothing stores it: a booking that ran out, a code that was sent, changes discarded. So does a decision against something: a clerk turns a request down, and it is closed.
- **The rule is in the rulebook.** *Not a state change* names refusals beside reads and log lines, so a review finds the old cards and makes them scenarios. An event stays where something follows from it: the third wrong PIN locks the card.
- **In a workshop,** the round on what gets turned down asks for decisions, and leaves the checks to the scenarios.

### On an existing board

Nothing changes by itself. A model that was read out of code may have refusals as events, most of them with a `~`. `event-model-review` finds them, and `migrate` says so before it gives a `???` one.

## 0.75.1: a release that leaves boards alone keeps nobody off

An older copy of the plugin stops at a board that a newer one has written, because it would drop what is new there. It goes by the first two numbers of the version. 0.74 and 0.75 raised the second one and had changed nothing on a board. So as soon as somebody saved with them, everybody who hadn't updated yet was kept off for nothing.

- **The second number goes up only when a board holds something new:** in its page, in its overview, or in what an outline can say. Any other release raises the third, and older copies go on working on the board.
- **A test holds that.** It makes a board out of an outline that has some of everything, and knows what came of it in the last release that changed a board. When that and the version don't go together, it says which number to raise.

### On an existing board

Nothing changes. A copy from before 0.75 still stops at a board that 0.75 has saved.

## 0.75.0: the plugin runs in Google Antigravity

Contributed by [@qarol](https://github.com/qarol) in [#50](https://github.com/bglowacki/event-modeling-workshop/pull/50).

- **Antigravity installs it as a plugin of its own,** with all seven skills and the reviewer (README → Install (Antigravity)).
- **A board can be local.** Without artifacts, it is a folder or one HTML file in the repository. `PAGE.md` → Local board says how it is found, changed and made again.
- **The reviewer's instructions** are in `reference/REVIEWER.md`. Claude Code and Antigravity each have a short agent file that leads there, with only the tools that read.
- **`model.py`** says how a copy in Antigravity gets its update.

### On an existing board

Nothing changes.

## 0.74.0: `migrate` sorts out the old `???`

Since 0.73 a `???` says only that nobody knows yet. On a board from before, it also stands for what the code does without a name for it, and for what isn't built.

- **`model.py signs board`** proposes what each `???` becomes in a domain that was read out of code. Where a slice with it is done, it gets a `~`. Where all of them are planned, it loses its sign. A screen, a caller or an automation, and a name that ends in `?`, stay `???`. Of a slice in progress nobody can tell, so those are to be asked about. It changes nothing.
- **`model.py sign board "<card>"… unnamed`** (or `known`, `unknown`) puts it in, at every place where the card has a sign, and takes the sign off where a scenario uses the name. All of the cards that were named, or none.
- **`event-model-review migrate`** goes by it: it shows the list and puts in what the user agrees to. `save` says when a board has some.

### On an existing board

Run `event-model-review migrate`. The page is the one of 0.73, so a board that has it already is offered none. A domain that was planned before its code keeps its `???`.

## 0.73.0: `???` is what nobody knows, and `~` what the code has no name for

`???` said three things: the code does this and has no name for it, this isn't built yet, or nobody knows. On the example it stood nine times on Order, and only once was there something to decide.

- **`~` before a name** says that the code does it, but not under this name: `view ~ Orders the restaurant has prepared`. Its card is like any other of its kind, with *not named in code* under the name, so whoever finds nothing in the code knows why. Wherever else the name is used, it stands without the sign.
- **`???` is left for what nobody knows yet.** The page, the search and a screen reader say *unknown yet*. They no longer guess from the commit in a workflow's status what is meant.
- **What isn't built yet has neither.** Its slice says *planned*.
- **The save gate** has two rules more (`GATE.md` → Names in an outline). *Silent placeholder*: a `???` that asks nothing, neither with a question under it or its slice nor with its name. *Unnamed, not built*: a `~` where everything that has it is planned. What was so before stops nobody.
- **From code:** what happens there without a class gets a `~` with its note. What a source asks for and the code lacks is a card in a planned slice. A trigger that no source names is a `???` with a question. A drift run proposes to take a `~` off when the code has got the class.
- **`notes board unnamed`** lists what has a `~`. `notes` without a kind leaves it out, because nothing about it is open. The overview for agents and `show` have both signs, also on commands and views, which had none there.
- **The example's eight to-do lists** have a `~` now.

### On an existing board

`save` offers the newer page. Nothing changes in an outline by itself: what has a `???` keeps it, and the page now calls it *unknown yet*, also where the code has it without a name. Change those by hand, or wait for the next version, whose `migrate` proposes it card by card. An older plugin doesn't save a board that this one has written, because it would take the `~` for a part of the name.

## 0.72.0: a `???` card has the colour of what it is

A `???` card was grey, whatever it stood for. On the example, the to-do lists that the code gives no name are views, and each stands between an event and an automation. In grey, nine chains that are whole looked broken.

- **The colour says what a card is,** always: a `???` view is green, an event orange, a command blue, a screen and an automation white. The `???` and a dashed line round the card say that it isn't settled. It is so on the timeline, on the slice map, in specs, in the panel and in the search, and on a Whiteboard, which has no dashed line.
- **An automation stays one.** `processor ???` and `caller ???` were read without their kind and saved as `screen ???`. An edit of anything else in the outline was enough for that. A slice whose unnamed automation reads a to-do list also stopped `show` with an error.
- **A command shows its `???`.** The outline kept it, and both the page and the Whiteboard drew the command as if it were settled.
- **The search and a screen reader** say the kind first: *View, not in code*. `notes` tells screens, callers and automations apart.

### On an existing board

`save` offers the newer page, and `event-model-review migrate` brings it. What the models say stays as it is, but for an automation or a caller that was saved as a screen before: nothing tells it from a screen any more, so put `processor` back by hand. A Whiteboard gets the colours when it is drawn the next time, and one with grey cards reads as before, but for a caller, which a Whiteboard can't tell from a screen.

## 0.71.0: a heading can be told from a name

Beside the board, a heading was hard to tell from what stands under it. In the panels of the example and the made-up shop, 1,308 of 1,427 section headings were in grey over text in ink. In the Contents, a workflow began further left than the domain it belongs to.

- **Three means, and each says one thing.** A grey strip says that a section begins: in the panel, and at every domain of the Contents. Capitals are the page's own words, such as *STORED BY* and *GIVEN*, and no name of the model's stands in them. Size and weight say what level a name has.
- **The Contents go from left to right.** A domain has the largest name. A workflow begins right under it, and its slices a step further in. Journeys and specs begin where slices do.
- **The Contents and the panel are parted by a line in ink,** where they share a column. "Order" in one and "Order" in the other looked like one list.
- **On the timeline, a slice's name is as large as those of its cards,** and bolder. It was smaller than they are.
- **Fewer lines with a single word:** 64 of the panels' 607 texts that take several lines end in one, instead of 236. Most of these are names that don't fit into the line before.
- **A button on a grey strip** changes under the pointer. *Show all*, in the line over the board, didn't until now.
- ***Try it* brings what is to be pressed into view as a whole.** Up to 12 px of a card could lie under the words, and with the larger names over the board one did.

There is no new typeface, colour or size. What it costs: in the panel, the name of a card or a slice is a little lighter than it was. And larger names of slices take two lines more often, 17 of the 95 on the example and the shop instead of 3, so 7 of their 13 timelines have 17 px less height.

### On an existing board

`save` offers the newer page, and `event-model-review migrate` brings it. What the models say stays as it is, and every link leads where it led.

### Checked, and not

- **As many answers fit into the panel as before:** no number in `LIMITS` is worse. It has a new one, for headings that are grey over text in ink. There are none any more.
- **A new test** goes through every panel and every tab of the Contents. It and the new number notice all 15 faults that were put into the page on purpose.
- **Looked at** on the example and the shop, in light and dark, at 1440 × 900 and 1920 × 1080, in a narrower window and on a phone that Chrome played.
- **Not checked:** Safari, Firefox, claude.ai's own frame and a real phone.

## 0.70.0: three rules as the method has them

An audit held the plugin against Event Modeling's own texts once more. What `PATTERNS.md` calls the method is the method, but three rules weren't: two stopped what it allows, and one let a gap through.

- **An automation may be two slices.** Its to-do list had to stand in the slice of its command, and a save stopped when it had one of its own. The cheat sheet does see each pattern as one slice. But the method's article ties every step of a workflow to a command or to a view, and by the notes to his podcast its author draws the ⚙ between the two. Now both get through. Only a model that has it both ways is told so, once, because one way throughout is easier to read. The templates and an extraction make one slice, as before. *Split step* is about one command drawn as several slices, and about nothing else.
- **What we ask a third party for is a command.** `processor <name> calls <system>` under a to-do list was enough. So nothing on the board said what we send there, no check asked where that comes from, and nothing took the row off the list. Now that is a *Broken chain*, and a new one stops the save. The command goes under the list, sent by `processor <name> reads <list> calls <system>`, with the event that it ends with. Another domain of ours has the command at its own end, so there the short form stays.
- **A rule may rest on another domain's event.** That each domain has a region of its own is our choice, and it stays. But the rules took the other regions for outside systems: one of their events as a *given* was a *Missing translation* and stopped the save, while the same story told in one region with two swimlanes was fine. To the method, both are parts of one system. Now only a third party's event has to be taken in first, and a view may read events of several domains of ours. The first rule that rests on another domain's event is pointed out, because then it is time to ask whether the two are one domain. Setup and the survey ask that before they make a region.
- **A to-do list with a slice of its own is known everywhere.** The brief of its command's slice, and the panel on the page, said of the list that *nothing stores it*. Now they name the slice that it comes from, also before there are scenarios, and in the overview the line of that slice begins with the list.
- ***Direct read* is our rule,** and is no longer said to be by the book: in the method's one blueprint, a screen may read any view. The rule itself stays as it is.

### On an existing board

- `check` may name calls to third parties that have no command. They hold up nobody, for only a new one stops a save.
- What it said of an automation in two slices is gone, and so are *Missing translation* and *Two sources in one translation* between domains of ours.
- Whether somebody else runs a system, only `third parties:` says. Where one of these still stands in `outside:`, a rule that rests on its event is pointed out now, and no longer stopped.
- `save` offers the newer page, and `event-model-review migrate` brings it. What the models say stays as it is.

## 0.69.0: an older plugin keeps off a newer board

People who share a board don't all update on the same day, and an older version of the plugin would drop what a newer one has put there. Since 0.41.0 an older one refuses to open, save or rebuild such a board. Tried with real older versions, that stop had gaps, and all it said was "update the plugin", not how, and to Claude alone.

- **`rename`, `mark` and `convert` stop too,** and so does `layout.py` on a Whiteboard, which keeps no earlier version that one could go back to.
- **A change made by hand isn't published.** In Claude Code and Cowork, the plugin's hook didn't look at a newer version's board at all, so that two copies of the plugin don't get into each other's way. Now it stops whatever no save has let through. What a newer copy has saved still goes up.
- **An outline tells it as well.** Each entry that a save writes into the Log names the version: `2026-12-26 19:08 event-model-edit v0.69: + slice Rate a dish`. Until now, an older plugin that got the outlines without their page made a page of its own from them, and that one could take the place of the newer.
- **The version comes before everything else.** When a newer version's outline had a line that an older one can't read, `page` called the line a mistake and asked to put it right.
- **The message says how to update,** for the copy that is at work: installed in Claude Code, added on claude.ai, or a single skill that was uploaded. An update in one of these places leaves the others as they are. When the hook stops a publish, the plugin tells the user itself.
- **Asking goes on.** The answer begins with a line that says so, because what is new may be missing in it, or be called wrong.
- **The board says it too:** *no older one can save here* stands in its overview for agents, for those whose plugin is out already, or who have none.

What to do then is in `PAGE.md` → An older plugin.

### On an existing board

Nothing has to be done, and the page stays as it is. As after every release of this kind, an older copy of the plugin can't write to a board any more once this one has. **The new stops and messages work in a plugin from 0.69 on,** when it comes upon a board of a version after its own. Older copies go on as they are: they refuse to open, save and rebuild the board, and say it in fewer words.

### Checked, and not

- **Real older versions,** 0.40 to 0.68, and this one, each with every command on a board that a made-up later version had written. This one stops at all that would change something, but for the case at the end of this list. On a board that this one has saved, 0.68.0 answers and refuses as before, and its page shows the board as before.
- **In Claude Code itself,** 2.1.358, with stand-ins for the model and the artifacts connector: the publish doesn't go out, the message stands in the conversation where the user reads it, and the model gets the reason.
- **Updating,** with an older copy installed from the marketplace: `/plugin marketplace update event-modeling-workshop` in a session brings the new version and loads it, and `claude plugin update` in a terminal brings it as well. `claude plugin marketplace update` in a terminal doesn't: it only refreshes the list.
- **47 faults put into the new code on purpose** are all noticed. Two of them had slipped through at first and have a test now, and two more had shown code that wasn't needed.

**Not checked:** Cowork, *Check for updates* on claude.ai, a real Whiteboard, and what an agent does when it is stopped.

**What it can't tell:** a newer version has made the board's page, but saved none of its outlines since, and somebody with an older plugin has only the outlines. `page` says then that it couldn't tell. And in chat, which runs no hooks, a change by hand still gets onto the board, which says from then on that nobody has checked it.

## 0.68.0: `???` says what is missing

Since 0.67.0 the page said *no name yet* of every `???`. That is right on a board that was planned before there was any code. On one that was read out of code it says less than before: such a card often has a good name, and it is the code that has nothing of it.

- **Not in code, or no name yet.** The page goes by the domain. Where a workflow's status names a commit, the model was read out of code, and `???` is *not in code*; anywhere else it is *no name yet*. The key, the panel, the search and a screen reader say the same, and the key goes by the placeholders that are drawn, also in *Focus* on a journey through several domains. The overview for agents names both.
- **How far a workflow is.** The sentence at the end of its panel took the status line apart by position. A line with a word more came out wrong, such as *To-be up to step 6, on agreed, from commit 2026-12-01*. Now the day and the commit are known by their looks, and the steps that differ, after a `;`, are told as well.

### On an existing board

`save` offers the newer page, and `event-model-review migrate` brings it. What the models say stays as it is.

## 0.67.0: the demo keeps to itself

The demo makes a board from the example, and that board was called as a project's board is. Every skill finds a project's board by `event model` in its title. So whoever keeps the demo's and then begins with something of their own would be asked, by the rules, whether that joins the food delivery.

- **The demo's board is called *Demo: food delivery*.** Nobody who looks for a project's board comes across it any more. The name is in the page from the start, whichever tool publishes it: `model.py page` takes a `--title` now. The hook knows the name, so the demo's board is guarded as before.
- **`???` says *no name yet*.** It stands for a part that nobody can name yet. The page called it *not in code*: in the key, in the panel, in the search and to a screen reader, and agents were told so as well. That is wrong on a board that was planned before there was any code. What the mark stands for is the same as before.
- **The sample in `OUTLINE.md` is about parking permits.** Whoever writes a model has it before them, and it told the example's story once more: somebody orders food. It has the same parts as before, and so have the short examples under it.
- **Two more tests on the examples:** the sample holds without a warning and shares no name with the example's boards, and the names in the code's own comments are made up, as those in the texts are since 0.66.2.

### On an existing board

`save` offers the newer page, and `event-model-review migrate` brings it. It differs in those words alone, and what the models say stays as it is.

A demo's board from before keeps its old name, and is found by it. Delete it, or call it something else.

## 0.66.2: examples out of everyday life

The examples in the skills' texts come from everyday life now: a library, a bank, a hotel, a doctor, an insurance. That is above all the question that `SMELLS.md` has for each smell, and a few examples in the workshop, the extraction and the README. Until now most of them were about one kind of system, which said little to whoever builds another.

No rule has changed, and no job reads more than before.

A test keeps the examples made up: a name in one word gets into the texts only when it is the example's, a product's, or on a list of made-up ones.

The page is the one of 0.66.0, so no board needs a newer one.

## 0.66.1: a tour isn't asked about without a reason

`save` asks whether a tour's words are still true when the slice around one of its stops has changed. It also asked when nothing about that slice had: a slice or a workflow put after the last slice of an outline gave that one a blank line more, and the blank line counted. So on a board that is being built it asked again and again about a tour that ends at the newest slice. Now it doesn't. The question never stopped a save, and nothing on a board was wrong because of it.

A test puts a slice at every place between the slices of the example, and a workflow at the end of each outline: none of it is asked about.

The page is the one of 0.66.0, so no board needs a newer one.

## 0.66.0: a tour of one's own system

*Try it* shows what one can do on any board. What a stranger should know about this very system, nobody could leave there: where it begins, what to see in which order, and what is still undecided.

- **New: tours.** A tour is a few stops, each an address on the board and what to say there. Ask Claude for one, for a new colleague or a meeting, and `event-model-edit` writes it (`PAGE.md` → A tour):

  ```markdown
  ## How a meal gets to the customer
  - order--screen-orders--place-an-order: It starts with a customer.
  - restaurant--event-restaurantorderpreparedevent: The kitchen is done, and Order hears of it.
  - courier--screen-shipments--assign-the-shipment: A manager picks the courier by hand. Should that stay so?
  ```

- **It stands above the nine things in *Try it*.** Each stop brings its card, slice, rule or timeline into view, with the words under the board. *Next stop* goes on, *Back* to the one before, and in between the board stays free. `<link>#tour--how-a-meal-gets-to-the-customer` begins it.
- **It is no part of the model,** and no outline knows of it. The page keeps it, so nothing that is published can leave it behind. `model.py open` gives the tours out as `tours.md` beside the outlines, `save` takes a change of them back, alone or together with one of the model, and `page` carries them over to a newer page.
- **It doesn't go stale in silence.** Addresses last, so a new name breaks no stop, and no save takes a stop that leads nowhere. When a change of the model takes away what a stop leads to, `save` and `check` name it, and the page says there that it isn't on the board any more. When the slice around it has changed, `save` asks whether the words are still true.
- **Two edits at the same time both stay,** tour by tour. Where both changed the same one it stands there twice, and no save gets past that until somebody has decided.
- **The example has one,** so the README's link shows it.

*Play all* leaves tours out: whoever leads others through one says more than what stands there, and goes on when they have understood.

### On an existing board

A board needs the newer page before it can hold a tour. `save` offers it, `event-model-review migrate` brings it, and a tour for an older page isn't saved, with the reason. What the models say stays as it is, and every link leads where it led.

### Checked, and not

A fresh agent that had only the skill's texts was asked for a tour of the example for a new colleague, on a private artifact with an older page. It wrote six stops, showed the words, asked before it brought the newer page, and gave the link that begins the tour. The models stayed as they were.

`tests/test_tours.py` is new. It tries 3,307 addresses, also after things got other names or were taken off: whatever the script lets through, the page opens. And it takes tours every way that a board's files go. `tests/test_page.py` takes the example's tour by mouse, by keyboard alone and by finger, and one that leads to everything a stop can lead to. All 65 faults put into it on purpose are noticed. Chance clicked and typed its way through tours, the nine things and the rest of the page 1,256 times, and the page always agreed with itself, but for one thing: the address `#tour` brought up the list over what the page was playing by itself. It gives the board back now.

All of the page's numbers in `LIMITS` are as they were.

**Not checked:** Safari, Firefox, claude.ai's own frame, a screen reader, and a real phone: Chrome played one. And whether a tour helps a new colleague. That takes one.

## 0.65.0: a demo of the skills, in a chat

What one can do on a board, the board shows itself since 0.64.0. What the skills do, one could only read about, or see once there was a board of one's own.

- **New: `/event-modeling-workshop:demo`.** Claude makes a private board from the example and hands over its link. Then it offers five requests, one at a time, does each for real, with the skill that does it on any other board, and says where to look:
  1. *What doesn't match between Order and the others?* Two ends without a match, both really in the code of these systems.
  2. *A customer can cancel an order until the restaurant accepts it.* One sentence becomes a step of the story with its rules, and what was taken for granted and what is open stands on it.
  3. *Take OrderAcceptedEvent off.* A careless deletion, tried on a copy: the save stops it, and says why.
  4. *Does Order smell?* Signs of a design problem, each looked into first; what is left goes onto the board as a question.
  5. *What do I need to build the cancelling?* All that whoever builds it needs, in some 400 tokens.

  At the end it says how to begin with one's own system, and asks whether the board can go. The whole takes about a quarter of an hour.
- **It touches nothing else.** Its board is always a new one and stays private; no other is looked for or changed. Where nothing can be published, it is a file to open in the browser.
- **Only you can start it.** Claude doesn't find it in its list of skills, so it takes no room in other sessions.

The board's own list needs no new row: nothing on the page is new.

### Fixed

- **On the Landscape no name breaks inside a word any more.** A wide count beside a box, such as *3 (2 not built)*, takes room from the names in it, and *Customer* lost its last letter to the next line. Where a word has too little room all boxes get wider now, by up to half. The first try of the demo showed it: its second request leads there.
- **`OUTLINE.md` says where a note under a card belongs:** to that card in every slice where it stands, so `save` keeps it at the first. What is true of one slice alone stands under that slice's heading.

### On an existing board

`save` offers the newer page, and `event-model-review migrate` brings it. What the models say stays as it is, and every link leads where it led.

### Checked, and not

A fresh agent that had only the skill's texts led through all five requests, twice: in Polish, with the board as a file, and in English on a private artifact, where it had to answer another question in between. Both times two ends without a match were named, the new slice got its two rules, the careless save was stopped, two questions were left of the look at the design, and nothing but the demo's own board was changed. What the first round found is put right here.

`tests/test_demo.py` makes the board as the skill does and goes through the five requests with the script, so that what the skill promises does happen: which ends have no match, that the save stops and writes nothing, before the second request and after it, and how long the brief is. On the 26 boards of the tests that have a Landscape everything stands where it stood, to the pixel, at both sizes.

**Not checked:** the demo in the claude.ai app. When a single skill is uploaded there, the app refuses the line that makes it the user's alone, so the package leaves that out, and whether Claude then starts the demo by itself isn't known.

## 0.64.0: the board shows what one can do on it

A board can do a lot that nobody sees: list what one person does in every system, draw one journey alone, follow a value back to where somebody typed it, hand a slice to Claude. Whoever got a link found that out by chance, or when somebody showed it to them.

- **New: *Try it*,** the fourth tab of the Contents. It lists up to nine things, each with an example that the page picks from the outlines of the board one has open: *What one person does*, and under it *Manager, in 3 domains*. So nobody has to write a tour, and none goes stale. What a board has nothing to show for isn't in its list.
- **One does it oneself.** A click on a row takes the board to its example. Under the board, in the key's place, stand the words that say what to press, and a small sign stands on that. Once it is done, they say what one sees. The board stays free all the while; whoever has got elsewhere is brought back by *Show me*, which does the step for them. A tick stands at what one has been through.
- **Or the page does it.** *Play all* goes through the list by itself, for a meeting. The words are larger, and the Contents and the panel step aside where they aren't what one is to see. `Space` pauses it, and a click on the board gives it back. On the example it takes under three minutes.
- **The address `#tour`** opens any board with that list, for a README, a mail or a ticket. So does the key `?`. It never comes up by itself.
- **The README's link** opens the example with it.

By the keyboard alone and on a phone it works as well, and a screen reader hears what to press together with the card one is at. Whatever new thing one can do on the page has its row there from now on, or this file says why not.

### On an existing board

`save` offers the newer page, and `event-model-review migrate` brings it. What the models say stays as it is, and every link leads where it led. For whoever doesn't open the new tab, nothing else has changed.

### Checked, and not

All that the list offers was done on 33 boards, from the example and the shop down to one with a single slice: by a reader who does just what the words say, with the mouse (333 steps), the keyboard alone (59) and a finger (29), and once by the page itself (183 features). Each time what is to be pressed was in view with the sign on it, and what the words say at the end was so. Of the 33 boards 14 can show five things or more. Chance clicked, typed, pointed and resized its way through it 1,322 times, and the page always agreed with itself.

`tests/test_page.py` has eight new tests for it, and takes five minutes longer. Of 68 faults put into the page on purpose they notice 66, ten of these only since the tests were made sharper. The other two change nothing that anybody could see. All of the page's numbers in `LIMITS` are as they were. On a board of 15 domains and 670 cards the examples are found in under a tenth of a second.

**Not checked:** Safari itself, Firefox, claude.ai's own frame, a screen reader, and a real phone: Chrome played one. And whether somebody who doesn't know a board finds their way with it, and can do the same without it afterwards. No test can tell, it takes people.

## 0.63.0: a journey through several domains is one picture

A journey often runs through several domains. *Focus* drew only the part of it that is in one of them, and `→` brought up the next domain's timeline with the next part. So nobody ever saw the whole of it, and an event that goes from one domain to another stood there twice, once on each timeline.

- **In *Focus* such a journey is one picture now:** all of its domains on one line of time, with a swimlane for the events of each, as Event Modeling draws a system. Over each part stands its domain, with the workflow beside it.
- **An event is one card,** also when another domain takes it in. It stands in the lane of the domain that records it, and what somebody has noted about it in the other domain stands under it. An automation leads straight to the command that it calls there.
- **A cause stands left of its effect,** and each domain's cards keep their order. Where neither says what comes first, no outline does, and the picture means nothing by it: the domain that is at it goes on. Where a journey comes back to where it was, that arrow is a short one at both ends.
- **What is drawn stays while one walks.** `←`, `→`, a click on a card and a row of the panel lead to a step, and the name of a domain, a workflow or a slice to the first step there. The panel and the address speak of the domain of the card one is at.
- **Where a call could lead to several commands,** the one that is picked joins the picture, with all that follows from it.
- **A screen says who uses it,** because the people of all domains share one lane there.
- **The header says *3 domains*,** and *open points* lists what is open in these, beside the picture. `Esc`, *Show all* and the button lead to the whole timeline of the domain one is at.
- **After *Fit*** one sees all of it, or its slices with a row for each part. Where the rows would be too high for the window, one slice follows another, and the domain's name stands where its part begins.

Without *Focus* the walk goes from timeline to timeline as before, and in *Focus* everything that stays in one domain looks and works as it did.

**What it costs:** what stands on one picture is wide. Of the 11 journeys through several domains on the example and the shop, 7 are wider than the board at 1440 × 900 and 6 at 1920 × 1080. In 9 and 10 of them one sees every event without scrolling down, and after *Fit* one sees 10 and 11 of them whole.

### Fixed

- **The board stays where it is** when what one picks is in view already. Where a card stood right at the window's lower edge, the browser's rounding could count it as out of view, and the board moved sideways for nothing. So the timeline didn't always come back from *Focus* as it had stood.

### On an existing board

`save` offers the newer page, and `event-model-review migrate` brings it. What the models say stays as it is, and every link leads where it led.

### Checked, and not

Everything one can pick on the example, the shop and 28 small boards was drawn alone, 2,313 times, and 672 of these are a journey through several domains. A check of its own compares each such picture with the outlines: every card once, in the order and the lanes above, with all its arrows, nothing over anything else, and marks that add up. On 1,660 steps of walks, 156 of them into another domain, what is drawn stays, and the card one is at is in view. 930 clicks on cards, names and rows lead to their step.

For all 196 such journeys that a card of the example or the shop can bring up, the order is the one that was agreed on before anything was built. 1,000 boards made up at random, full of circles, shared names and calls, gave 62,333 more pictures, and none of them breaks a rule. Chance also clicked, typed and pointed its way through 26 boards, 31,524 times, and the page always agreed with itself.

Everything else stays as it was: in 12,264 states of the two boards, at both sizes, without *Focus* or with it in one domain, the page is the same as in 0.62.0, but for 39 in which the board now stays where it is (*Fixed*). So are the other numbers of `tests/test_page.py`. 123 faults put into the page on purpose were all noticed. In WebKit, Safari's engine, in its version for Linux, all pictures of the example, the shop and one more board are right as well.

**Not checked:** Safari itself, Firefox, claude.ai's own frame, a screen reader, and a real phone: Chrome played one. And no test can tell whether somebody who doesn't know a board sees at once who uses which screen.

## 0.62.0: a long board is asked, not read

An agent that was to add one line to a domain read all of its outline first: 3,900 tokens with 12 slices, 12,700 with 36, 25,900 with 72. And the overview in the page, from which an agent knows what is open without opening an outline, gave up a domain's steps and open points at once when it ran out of room. Of six domains of the example's size, three still told what is open there, of fifteen none. One domain of 36 slices left four fifths of the room empty.

- **New: `mark`.** `model.py mark board "<slice>" done`, or `planned`, or `in progress`, says how far a slice is built, at every place where it stands, and takes several slices at once. Whoever has built one needs four steps, `open`, `mark`, `save` and the publish, and reads nothing. It takes a slice's whole name, one that it had before, or its address on the page. When that isn't clear, or it is the name of something else, nothing changes, and the answer says what could be meant.
- **A long outline is asked.** `open` says of one with more than 4,000 tokens how long it is, and lists what stands at its top and its workflows, with their slices and states. When there are many so long, it does that for as many as fit into 1,500 tokens. `show` ends with the lines of the file in which a slice, a workflow or a spec stands, at each of its places, so an agent reads and changes just those. It also names what one can't see in a slice: the slices whose scenarios rest on what this one stores, where the fields stand of a view that it shows again, and what its workflow says of itself.
- **`event-model-edit` works that way.** What is built, or a name, needs no reading. For anything else it asks for the slices that the request touches, and for those that use what it changes, and it finds a rule's words wherever else they stand. It reads an outline whole only when that is short. To add a rule to a command, the script's answers come to 1,300 to 1,900 tokens in that domain of 36 slices, by how many scenarios the slice has, and to 1,800 to 2,400 in the one of 72.
- **The overview gives up small parts.** What a big board has no room for goes in this order: what changed before the last change; the steps, one workflow at a time, the longest first; what is open in a domain, all of it; the names of its slices. So a list that stands there is complete, and a domain's first line counts what doesn't stand there, its steps where that has room too. Where a long list of open points had to go, steps take the room it leaves.
- **A change without a save** leaves more of a trace on a big board. Of a domain whose steps the overview has no room for, `save --was unknown` now says that *2 of 28 steps* are gone.

### Fixed

- **What only moved is never called gone** by `save --was unknown`, whatever is in its name. Two places of one slice that came together were told as a loss, *step 'See the menus again'*, and so was one more scenario, *step '· 1 spec'*.

### On an existing board

Nothing has to be done. But the overview can hold something new, so once this version has saved a board, an older copy of the plugin no longer writes to it: update the plugin wherever you use it. What is open in a domain is back in the overview after that domain's next save. To have it for all of them at once, make the page again from every outline (`PAGE.md` → A newer page, steps 1, 2 and 4).

### Checked, and not

**What is open.** Boards of 4, 6, 10 and 15 domains of the example's size tell it for 4, 6, 6 and 1 of them. Before, it was 3, 3, 2 and none. Of these boards, from one domain to twenty, and of 4,337 made up at random, none tells it for fewer domains than before, and in all it is told for three quarters more of them. On 16 of the random ones it is fewer single points, because the shortest lists come first. One domain of 36 slices uses 70 to 95% of the room on average, the more the more workflows it has, where it was a quarter at most. It can still be 40% when all its slices are in one workflow, or when more is open than could stand there: both go as a whole.

**What went without a save.** Every careless edit that the tests know was made on boards of 4 to 15 domains, 25,202 in all. 11,014 of them are noticed, before it was 9,872, and more on each of the boards. What is called gone was looked for in the outline's text, and it is gone. Some 10,000 edits that only move something, part it, bring it together or add to it were made as well, with names of thirteen kinds, such as those with a comma or an arrow in them. None of these is called a loss. What is noticed less often than before is a command or a view that somebody has renamed by hand, on boards of five to nine domains: its name stood in the overview, and the open points stand there now.

**The commands.** Every slice of the example and of two made-up boards got another state with `mark`, 91 in all, and each time the save went through at once. With every other name on these boards, and with 2,000 that were cut short, it changed nothing. Some 400 questions got the same answers as from 0.61.2, but for the lines that `show` adds. Of 115 faults put into the new code on purpose, 114 are noticed, and the last one changes nothing that one could see. Some twenty slipped through at first, and each showed a hole in a test.

**An independent agent** made some 2,000 boards up and compared the overview with its own reading of the outlines: every list and every count was right. It also found that `show` crashed on a slice whose workflow has only a name, that `mark` took a part of a slice's name for it, and that some careful edits were called a loss. All of that is put right.

**With agents.** Eight Sonnet agents got the same three requests for a domain of 42 slices: a page is built by now, a new rule, a field that goes from one screen to another. Three had 0.61.0 and five this version, two of them with its final wording. All eight did all of it right, as far as a script can measure. Four of them kept a list of what they read. With 0.61.0 it was both outlines whole and a part of the page, 9,900 tokens; now it is the answers of `open`, `show` and `find` and some lines of the file, 3,600 to 4,500. A whole session with the final wording took 92,000 and 94,000 tokens, before 98,000 to 101,000: in a domain of that size, the model is a small part of it.

**Not checked:** smaller models, and the page in a browser: nothing that people see on a board has changed.

## 0.61.2: each skill reads what it needs

An agent reads the files that a skill names, and it reads them whole. So a workshop session began with 28,900 tokens of this plugin's texts, and every pass of the reviewer with 19,600. Among them was how the page works with a mouse, how each mark of a Whiteboard looks, and what to do when a save is stopped, whether one was or not. That much isn't needed: since 0.55.0 an agent that only adds something to a board reads one short page, some 4,000 tokens where it was 30,000, and what it writes is as good.

- **The texts are cut by who needs them.** What moved kept its words. `MODEL.md` has how a model is read, changed and checked. How one is written is in `OUTLINE.md` now, and what to do when something is stopped in `GATE.md`. How a board is drawn went from `BOARD.md` to `PICTURE.md`, what people can do on a page from `PAGE.md` to `READER.md`, and the rules for a model from code from `CHECKLIST.md` to `EXTRACTION.md`. What an ordinary change to a page takes, from getting the files to what comes after the publish, stands in `MODEL.md` alone; it was in two files.
- **Each skill says at its start what to read first,** and what only when it is needed, with the occasion. The workshop has a file for each of its steps, and extraction one each for the survey and for a drift run.
- **The reviewer starts from the script.** `model.py check` names what breaks most of the method's rules. The reviewer sorts that, and looks itself only for what takes a reader: whether something really happened or was only looked at, names, a field on a screen that no view shows, one person under two names. Its report now also says what each workflow alone produces, and which part owns each event lane. One that leaves this out goes back.
- **A workflow that only tells how another one fails, is cancelled or doesn't happen** is part of that one, also when it has commands of its own. Until now the rule named only failures.
- **`check --observe` leaves out what a rule excepts:** a view without a scenario that only shows what another system says, an event that a note keeps on purpose (`Accepted: <event> · nothing reads it · <why>`), and a second outcome of a command that something reads. And an outcome that only a scenario tells, and nothing reads, is named as soon as its own workflow is that far. Until now that waited for all workflows of the domain.
- **A full extraction is reviewed three times** instead of seven. `inverse-event-modeling … all` runs the review and the smells after The Story Board, Identify Outputs and Elaborate Scenarios, and after its last step. Each step still ends with the script's check. A run of one step is reviewed as before.
- **Step 5 of an extraction writes no scenarios.** A sentence there read as if it did, and they are step 7's work.

| What an agent reads of these texts for | Before | Now |
|---|---|---|
| a workshop session | 28,900 | 15,700 |
| one step of an extraction | 29,500 | 17,900 |
| a review, the agent that runs it | 26,100 | 9,500 |
| a review, each pass of the reviewer | 19,600 | 9,100, or 10,000 for a model from code |
| a look for smells | 26,000 | 13,700 |

### On an existing board

Nothing has to be done. The page stays as it is, and so does what a board holds. A review may now propose to merge a workflow that only tells how another one is cancelled.

### Checked, and not

**Sentence by sentence.** When texts were shortened for 0.55.0, a rule got lost, and agents broke it in 17 of 48 notes. So this time a script looked for each sentence, row and heading of the old texts in the new ones. Of 2,860, all but 88 stand there word for word, 532 of them in another file. The 88 are the old lists of what to read, the reviewer's list, the steps of a change that two files told, extraction's table of steps, the places that now name a board's folder where they listed its outlines, and a few headings and single sentences.

**New: `tests/test_texts.py`.** It follows every pointer in the texts, the hook and the scripts' messages, 181 of them. It adds up what each job reads, and fails when that is more than the job's limit. It sees that each of the 67 rules stands in one file, and that every rule a message names is there. 46 faults put into the texts on purpose are all noticed, and so are 17 in what is new in the scripts. Five slipped through at first, and each showed a hole in a test.

**With agents.** Sonnet agents did three jobs on made-up boards, some with the texts of 0.61.0 and some with these. Others graded the results and weren't told which was which.

| | 0.61.0 | Now |
|---|---|---|
| a review: how many of 15 violations it found | 15, 14, 15 | 15 in each of six |
| one step of an extraction, of 28 points | 25, 26 | 27, 27 |
| a workshop session brought onto the board, of 41 points | 38, 38 | 38, 38 |

The first draft of these texts was worse in one thing. In four of six reviews nobody said that one workflow was only the failures of another, which all three with the old texts had found. Putting the rule's words back into the reviewer's instructions wasn't enough. What helped is that its report has to say of each workflow what it alone produces.

A reviewer opens `PATTERNS.md` too, so a pass takes 11,200 tokens of these texts and not 9,100. Its whole session took 115,500, before 128,800. The wording changed a little after the grading: three of the six reviews were only counted, and two more workshop sessions only measured by a script, at 27 and 26 of the 27 points that a script can give, where all others have 27.

**Not checked:** a Whiteboard with a real agent, and smaller models.

## 0.61.1: answers one can trust

Once a board held several domains, an agent that asked it could get nothing, or something wrong, without a word of warning. `find` said *Nothing on the board holds …* of an event that stood in the file next door. `notes` with two files printed nothing at all. `check` said *No warnings* and kept to itself that a button sends no command. Whoever asks now gets an answer for all that was asked about, or is told what wasn't looked into.

- **A folder stands for its board.** `brief`, `find`, `show`, `notes`, `fields` and `check` take the folder that `open` made, several outlines, or one. With several domains, each part of an answer says which one it is about. The query skill goes that way too: open the board's files into a folder, then ask the folder.
- **What the outline that was asked about doesn't have** is looked for in the others beside it, and the answer says where it stands. *Nothing …* names the domains that were looked into, and the files that weren't there.
- **A name counts as strictly as any domain has it.** `OrderPlacedEvent` leads to the event of that name, and not to the neighbour's `RestaurantOrderPlacedEvent`. A name that is on no card leads somewhere all the same: to the person, the domain or the field it is, to the lines that hold it, or to how else it is spelled.
- **`notes`** begins with how much is open, and in how many domains. It takes several kinds, and one that doesn't exist is an error. It lists every `???`, not the events alone.
- **`fields` looks at the screens too.** By the method, what a screen shows comes from a view, and what somebody types in goes into the command. A field on a screen that is like none of theirs is listed, and `save` points out one that a change brings. It is a hint and stops nobody, for some only have another name. *Every field has a source* is said only when that is so: not where nothing feeds the view, nor where the screen of a command lacks the field.
- **`check` tells what else the script knows:** how many things there are to look into, and how many fields without a known source. `--observe` lists more than before, such as scenarios that contradict the arrows, buttons that send no command and views that nobody reads.
- **`rename` goes through the whole board:** `rename board "<old>" "<new>"` changes an event at both ends, and a domain, a person or another system wherever an outline names it, or nothing at all. Before, that went file by file, and a save in between was refused. When several things have the name, it says how to name the one that is meant. A new name that somebody on the board has already stops it. Only two people can turn out to be one, or two systems beyond the board: then it joins them, and says that no rename can part them again.
- **An outline without its page beside it** can't tell which other domains take its events in. `show` and `check` say so now.

### Fixed

- **`rename` counted too many places:** 7 for the name of a workflow that stands on one line.
- **After a domain or an event got another name,** the save stopped over an end without a match that had been there before. After a person or a system did, it said of every slice with them that it does something else now. And when one thing took over the name that another gave up in the same edit, it advised to remove the thing.
- **Two slices with a spec of the same title:** its address, and the place that `find` prints, led to the first one, and `rename` changed both.
- **A file that came with tags around it,** as some tools give a text that others have written to, got *line 1: expected a heading*. Now the answer says to `open` it.

### On an existing board

Nothing on it changes, and nothing has to be done. `check` and `fields` may name what they were silent about before.

### Checked, and not

900 questions, for every name, every kind of note and every check of the example, were put to 0.61.0 and to this version. An answer for one outline is at most one line longer, but for `fields` and `--observe`, which tell more now, and for three that said *Nothing on the board holds …* and now have the answer. On a board of 20 domains no command takes longer than 0.3 seconds, and with 70 slices in each of them `check` takes one. 107 faults put into the scripts on purpose are all noticed; four slipped through at first and have a test now.

**An independent agent spent an hour trying to break it.** Some 16,000 answers about boards agreed with a plain text search, and 3,704 of 3,709 renames did what they should. It also found renames that the next save refused, two systems that became one without a word, and fields with a source that weren't. Ten things that mattered are put right, and some small ones. After that, every name on the example and on the made-up shop was given another one, 487 in all: 481 went through the save at once, and for 6 the script asks which thing is meant.

**Four agents (Sonnet)** answered twelve questions on a made-up board of four domains, two with this version and two with 0.61.0. Graded blind, all four had every answer right, 25 to 26 of 26 points; with this version it took them 9 and 10 commands, before 11 and 16.

On the example, `fields` lists a field of a screen and one of a command, and they are two sides of one thing: Order's screen shows menus that come straight from Restaurant, and the command needs to know whose. **Not checked:** smaller models. **Not covered:** screens whose words are in another language than their fields, or shortened: `fields` lists those too, though they may have a source. A note that is nothing but a person's name: when that changes, the save takes the note for gone. And a name that goes through three things in one edit.

## 0.61.0: the key names the colours

The key under a timeline explained the page's own marks, but not what an orange or a blue card is. And on the Landscape, whoever pressed *open points* to see what is open lost the list that stood there already.

- **The key begins with the kinds of card,** as the small squares that they have in the panel and the search: *event, what happened*, *command, what is asked for*, *view, what one reads*, *screen or caller*, and *automation* with its ⚙. The page's own marks follow, a little apart. At 1440 × 900 the key is as high as before. In a wider window it takes a second line, and in one under 1280 px a line or two more.
- **Open points on the Landscape** work as on a timeline: the first press shows the list, headed as what it is and with a line under the button, and the next one hides it. Before, the first press hid it.
- **Nothing is guessed about calls any more.** Where one domain makes several calls and the other has several commands for them, no outline says which goes with which. The page and `model.py show` named every pair as if it were true, also in what *Copy for Claude* gives to whoever builds the slice. Now they say *one of these; no outline says which*.
- **Who uses a slice is said in full.** Where no other slice does, the page said *Nothing uses it*, also of what a customer, another system or another domain reads. Now it names them: *Products on sale is read by Buyer, on the screen Products*. Where there is really nobody, it says *Nothing on this board uses it*.
- **What another domain reads directly stands with what crosses,** in the lists of both domains, and the other box no longer fades. Until now it was only an open point, so whoever looked up what a domain shares didn't find it.
- **A short way into the panel from the keyboard.** From *open points* it was up to 126 presses of `Tab` to the first row of their list. Now *Skip to the panel* comes right after the button, and `Enter` on what is picked already leads into the panel too, on the board and in the Contents. From there the keys scroll it, and `Esc` leads back.

### On an existing board

`save` offers the newer page, and `event-model-review migrate` brings it. What the models say stays as it is, and every link leads where it led.

## 0.60.0: a key, plainer words, fewer sizes

The timeline had marks of its own that nothing explained, the keys were written nowhere, and some words came from the outline's format rather than from the reader's.

- **New: a key** under a timeline: the badges, `???`, ⚙, planned and in progress, the short arrow, the dashed and the dotted line, and `/`, `←` `→`, `Esc`. Buttons say their keys under the pointer. Not on a phone or in a window under 600 px high.
- **Words:** *Direct read* where a box said *Gap*. A workflow's panel says last *Extracted up to step 7, on 4 October 2023, from commit 5143a83*. A journey's parts say *goes on in* and *comes from*. While the outlines load, the page says so. *Copied* turns back into its button after two seconds.
- **Six type sizes and four corner radii,** from 11 and 10.
- **What can be pressed** is tinted under the pointer. Findings have looser lines.
- **Room for what was tight:** what one does on a screen stands on a line of its own, a short arrow steps aside from a card's badge, and the domain's arrow stands by its name.
- **A workflow that is still empty** has a column of its own, so its name no longer lies over the next one's.
- **A screen reader** hears from a card what is at the other end of its short arrows.
- **The Landscape fades no name:** around what is lit, a box loses its fill and outline, and its text stays readable.
- The board no longer moves a few pixels further than it takes, under a card with values hanging from it.

## 0.59.0: contrast, marks and keyboard

While a card was lit, the other cards faded to 13% and their names couldn't be read. Arrows were the faintest thing on the board, and it took 65 presses of `Tab` to get to the first card.

- **Only the fill fades** around what is lit, on two levels, on the timeline and on the slice map. Every name of a card and a slice stays readable: 4.9:1 at the least, from 1.2:1. A picked slice's specs don't fade.
- **Arrows and outlines** are a darker grey, 3:1 in light and dark.
- **Marks** stand only at what isn't built, drawn: a dashed ring for planned, a half disc for in progress. Done has none. A card with a problem has a pink `!`.
- **A short arrow at a card's edge** has its number at both ends, and pointing at the card names what is at the other end.
- **Keyboard:** *Skip to the board* is the first `Tab` stop. The focus is seen on every card while something is lit, and isn't lost after *Next step*, *Open timeline*, *Close*, a search hit or a walk into another domain.
- **`Esc`** takes away one layer each time: the search's hits, the names behind a short arrow, the Contents where they lie over the board, Focus, then what is picked. It no longer shuts the panel at rest.
- **A screen reader** hears what kind a card is and what is wrong with it, and the step one is at. **A contrast theme** shows the cards' edges and what is lit.
- Lane names no longer cut arrows, and the step one is at in a list has a bar.

### On an existing board

`save` offers the newer page, and `event-model-review migrate` brings it. What the models say stays as it is, and every link leads where it led.

## 0.58.0: Focus draws only what is picked

A journey often runs over several workflows, with a lot in between that has nothing to do with it. All of that only faded, so one had to scroll past it, or zoom out until nothing could be read. At 1440 × 900, 25 of the example's 40 journeys and specs were wider than the board.

- **New: *Focus*,** a button beside the zoom. It draws only the journey or the spec that is picked, under the names of its workflows and slices, and so it does with a slice, a workflow or a field. Every other card disappears, and what is left moves together. Now 4 of the 40 are wider than the board, and at 1920 × 1080 none.
- **It is a switch.** It stays on for whatever one picks next, until one presses it again, *Show all* or `Esc`. Then the whole timeline stands there as before, with what is picked still lit. It is never on by itself: a link, a reload and another visit show the whole timeline.
- **A click on a card leads to that step,** and the picture stays. A card that is no step, such as the screen over a spec's command, says so in the panel. Something else in the Contents, the search or the panel is drawn alone instead, and `‹` leads back.
- **Where a journey goes on in another domain,** `→` brings up that domain's timeline, with only the journey there too.
- **It says what it hides:** a line over the board (*Only “Open a restaurant”: 11 of 39 cards*, and in which domains the journey goes on), *5 slices hidden* where slices are left out, *1 of 3 cards* under the name of a slice that is shown in part, and a short arrow wherever one leads to a hidden card.
- **Fit** fits what is drawn. Where that would be too small to read, the slice map has only its slices and cards.

### Along with it

- In a window under 1000 px the header has no room for one more button. So *Contents* and *Landscape* stand there without their words, as they do on a phone.
- On a phone one sees the line under *Fit* while the slice map is shown. It ran into the board.
- A workflow's name that takes two lines is no longer centred.

### On an existing board

`save` offers the newer page, and `event-model-review migrate` brings it. What the models say stays as it is, and every link leads where it led.

### Checked, and not

Everything one can pick on the example, the shop and 23 small odd boards was drawn alone, 2,083 times. Each time there are exactly the cards that are lit in full without Focus, in their order, with nothing over anything else. The marks add up to the whole timeline, and that is as it was once Focus is off. On 1,472 steps of walks, 100 of them into another domain, the card one is at is in view, and 556 clicks on cards and rows lead to their step.

Outside of Focus nothing changed: in 2,266 states of the two boards, at both sizes, the timeline, the panel, the slice map and the address are the same as in 0.56. So are the other numbers of `tests/test_page.py`. 76 faults put into the page on purpose were all noticed. It was tried in WebKit too, Safari's engine, in its version for Linux. **Not checked:** Safari itself, Firefox, claude.ai's own frame, a screen reader, and a real phone: Chrome played one.

## 0.57.0: two edits at the same time both stay

claude.ai refuses files that say an older version than the board has. But it compares only the number. An agent that is refused can look up the newest one and send the same files again: they go through, what somebody else changed meanwhile is gone, and the board looks whole. On a private board it went just like that, and `check` found nothing wrong afterwards. And when one change touched two outlines, each was saved by itself, so one could go in without the other.

- **An edit has a folder of its own.** `model.py open board <the files> --version <the version they came with>` gives each file its name, whatever the tool called its copy, and keeps how it came. The agent makes no copies any more, and the script says when a file didn't come through whole.
- **One save takes all of an edit, or nothing.** `model.py save board` goes through every outline that changed there. When one of them doesn't hold together, none is saved. Saving again is free: until it is published, an edit is one entry in the Log.
- **The save says what to publish:** the files, the version they go over, and what to do when it is refused.
- **When somebody else was first, the edit is put on the newer board.** The agent opens the newer files into the same folder, and reads what came meanwhile. The two are put together part by part, not line by line: a scenario stays in its slice, whatever the other one put after it. What either renamed is renamed in what the other wrote.
- **Where both changed the same line,** the board's words stand, and the edit's are under them, as `- ? <<yours: …>>`. Which of the two holds, the user decides, and no save gets past it before.
- **A newer number is no newer board.** `open` doesn't take one without the files that belong to it, nor one from before the last save as that save's own. In Claude Code and Cowork, the look at each publish now stops files that would go over another version than the one they came with, and an edit that goes up only in part.
- **Two more things are pointed out after a save,** where the change brought them. A scenario that tells another story than the arrows: it is given an event that never reaches its view, or ends with one that only another command stores. And what the change took out of something that is still there: a scenario's step, a screen's field, button or person, an arrow into a view.

### Fixed

- **The template of a view led to a mistake.** It had a scenario for what is no longer there, and no arrow for the event that takes it away. It shows the slice's second place now, with that arrow.
- **The list of changes said `~ lanes`** when people or systems came or went, and *screen or lane* when a button changed. Now it says who and what: `~ people: + Auditor`, `~ slice Sell it: Till: - [Sell], + [Pay]`.
- **`rename` of a field** missed a scenario that still had the old name when its card had the new one already.
- **A path that isn't there,** or output that goes through `| head`, ended in a Python error.

### On an existing board

Nothing has to be done, and the page stays as it is. `save <outline> --was <copy>` goes on working: for a Whiteboard, which has no `index.html` to open, and for an outline by itself. As after every release of this kind, an older copy of the plugin can't write to a board any more once this one has.

### Checked, and not

**On a real board.** Seven agents (Sonnet), each with a request of its own, changed one private, made-up board on claude.ai, three at the same time and then four. claude.ai refused 7 of their 14 publishes, because another one had been faster. Each agent opened the newer files and got through, one of them after three refusals in a row. Then the board was compared line by line with how it had been: all seven changes are there, and every line that reads otherwise is one that a request had to change. One agent made *booking* out of *reservation* everywhere while another added a way to cancel a reservation. Two wanted different words on the same button. The second was shown the three places, put in its own words, left a question on the board and told its user. Since then the script says that this is for the user to decide.

**Two edits at a time, in the tests:** 840 pairs of everyday edits on seven outlines. 795 are put together, and each holds what either side did and nothing else. In the other 45 the two contradict each other, and that is said.

**Slips in meaning:** of 2,183 on 19 outlines, such as the name of another event that does exist, 903 are stopped, as before, and 999 are pointed out, where it was 503. 281 stand only in the list of changes; 255 of those are changed example values.

**87 faults put into the new code on purpose:** 86 are noticed. 14 of these slipped through at first and have a test now. The last is in a safeguard for a case that nobody could bring about.

**Not checked:** a board that several people edit, whose files some tools give as text only; a big board; smaller models; the look at each publish in Cowork; and a Whiteboard.

**A correction to 0.55.0.** Its notes said that none of the 39 slices written with it was wrong. One was: a scenario said that a tool that came back is no longer listed, and no arrow led from the event to the view. Neither the list of rules nor the reading noticed. The first of the two new notices finds it, and it came from the template above. In the 86 slices of all the runs it is the only one.

## 0.56.0: more room for the board

In a laptop's window of 1440 px, the Contents and the panel took almost half of the width. The shop's Landscape was drawn at 63%, with text of 8 px, and stayed that small when one closed the panel. And what the panel said of a box was gone before one got to its button.

- **One column instead of two:** in a window of 1280 to 1729 px, the Contents and the panel share a column on the left, the Contents above and the panel below. At 1440 the board has 74% of the width there; it was 54%. When one of the two is closed, the other has the whole height. A wider window has one on each side, as before.
- **The Landscape and the slice map follow their room.** When a column comes or goes, or the window changes, they are fitted again, unless one has zoomed the Landscape by hand.
- **The board stays still.** What one sees of a timeline keeps its place while a column comes and goes, and nothing jumps aside while the page loads.
- **The panel waits.** It follows the pointer where that comes to rest, and goes on saying what one has pointed at last. So one gets to *Open timeline*, also across other boxes.
- **New: a double click on a box** opens its timeline.
- **New: the empty board can be dragged** with the mouse.

**What it costs,** at 1440 × 900 with both open: the Contents show 6 lines instead of 23, and one sees 133 of 153 answers whole, where it was 150. With the Contents closed it is 152.

### Along with it

- The zoom buttons stand in the header, where they cover no card. On a phone they lie over the board, as before.
- *Contents* and *open points* have a line under them while what they open is open, and a second press closes it.
- On the Landscape, the Contents mark the domain whose box is picked.
- On a big board, the first click on a domain's name in the Contents brings up its slices. It used to fold the domain.
- In a window of 821 to 1279 px the panel stands on the left as well, and the Contents lie over it instead of over the board.

### On an existing board

`save` offers the newer page, and `event-model-review migrate` brings it. What the models say stays as it is, and every link leads where it led.

### Checked, and not

At 1440 × 900 the smallest text on the shop's Landscape has 11.2 px now, and at 1920 × 1080 still 13. The 9,478 texts of 375 panels of 0.54 are all there, word for word. A click on each of 640 things on the boards, at both sizes, lights and says what it did before. The 29 other numbers of `tests/test_page.py` are the same, and there are two new ones, for what the one column costs. 48 faults put into the page on purpose were all noticed. Where the columns stand, the fitting, pointing, double clicks and dragging were tried in WebKit too, Safari's engine, in its version for Linux. **Not checked:** Safari itself, Firefox, claude.ai's own frame, a screen reader, and a real phone: Chrome played one.

## 0.55.0: a slice holds what its pattern needs

A command has somebody who sends it and an event it stores, a processor has its to-do list, a field of a view comes from an event. That stood in the rulebook, for every agent to read and to apply. The script warned of some of it after the save, and kept quiet about the rest. Now the script holds these rules, and whoever only has one thing to add reads one short skill.

- **A change that brings a slice without one of its parts isn't saved.** Sixteen rules of the method stop it now, where it was four (`CHECKLIST.md` → What the script holds). Four of them the script had never mentioned: a rule of ours that rests on another system's event, a view that takes in two outside systems, a field whose source was only guessed, a lane called after a kind of card. Each case is named, with what to do about it. A part that nobody can name yet stands there as `???`, with a question.
- **A rule counts from the step on that its workflow has come to.** So a model in the making isn't held up, and what was there before the change stops nobody.
- **What a slice holds can be printed.** `model.py template` says which pattern to take, and `model.py template automation` gives its lines to fill in (`TEMPLATES.md`). A blank that is left stops the save.
- **New: `event-model-edit`,** for *add this to the board*, *it's called X now* or *this is built*. No skill was meant for that, so agents put a way together from the workshop's texts. This is one page: the change, what follows from it in the rest of the model, the save, the publish.
- **What may be right and may be not is pointed out after the save,** and only where the change brought it: a slice that does something else now and still says *done*, a command or a view with no scenario, an event that nobody reads, a button that sends no command, a note of more than 15 words.
- **Arrows and journeys aren't written,** and `MODEL.md` says so now: they follow from the lines. A heading such as `Journey: …`, or a name with `->` in it, stops the save.
- **The script helps along:** `--help` works, for each command too. A word that the outline doesn't have gets the right one (`readmodel`: *that is a `view`*). A first `save` with no board there says what makes one.

### Fixed

- **`rename` reaches a scenario's title.** It took the title for a name that doesn't exist.
- **A comma in a written source** (`fee: 24 ← due_day, daily_price`) made a field of its own out of the rest, without a word.
- **`fields` said *Every field has a source*** when it had only guessed some. It lists them now.
- **When one scenario became two,** the Log could say that it goes on as the wrong one.
- **`{only none}`,** for a view that is empty, turned into `{none, -ref}` where the view has a single field.

### On an existing board

Nothing has to be done, and the page stays as it is. What a model already lacks, `check` and `fields` name. As after every release of this kind, an older copy of the plugin can't write to a board any more once this one has.

### Checked, and not

**Ten requests on the board of a made-up tool shop,** each given to one fresh agent (Sonnet) with 0.53.0 and to another with this version. They wrote or changed 37 slices before and 39 after. By a list of rules set down beforehand and by reading each change, none of them was wrong; one of the 39 was after all, as a rule of 0.57.0 shows (see there). So the new stops had nothing to stop there: they are a guard, and these runs don't show that Sonnet needs it. What changed is the reading. An agent went through about half as much of the plugin's texts, some 16,000 tokens where it was 30,000, and used 17% fewer tokens in all and 17% less time. The agents also wrote fewer scenarios, 46 where it was 56; half of that is one request, where the later one left open what happens when an e-mail bounces.

The runs also showed what the short skill lacked. Two agents were stopped over the form of a note, and 17 of 48 notes were longer than the 15 words that `BOARD.md` allows, where before it was none. Both are put right. Two of the requests were given out once more after that: neither fault came back, 10 more slices were right, and the agents read some 4,000 tokens of the plugin's texts.

**In the tests:** each rule stops a slice that breaks it, from its step on and not before. Each of the 100 slices of the example and the made-up boards goes in as if it were new, but for 11, and those really lack something: the other end in another domain, or the source of a field. Each template goes in once it is filled in, and not with a blank or without one of its parts. 179 everyday changes on copies of a real board's outlines all pass. 37 faults put into the script on purpose are noticed; three slipped through at first and have a test now.

**Not checked:** smaller models, a big board, a model read out of code, and a Whiteboard, each with a real agent.

## 0.54.0: a whole timeline that can be read

*Fit* made a long timeline as small as it took. On the example's Order its card titles were 3 px high, and a quarter of it was still cut off. Of the 13 timelines of the example and the shop, 10 had text that nobody could read.

- **Fit now shows a slice map** where a timeline would get too small to read: all its slices in rows, in the order they happen, by workflow, each with the names of its cards. It is ours and not Event Modeling's, like the Landscape. The timeline itself stays as it is.
- **It says what isn't built and what is open:** a dashed line with *planned* or *in progress*, *1 open* on yellow, and how many specs a slice has.
- **A click on a slice, a card or a workflow** brings it up on the timeline, at a size one can read. *Fit* again, or `+`, leads back to where one was.
- **Journeys light up there too,** and `←` and `→` walk through them.
- **A timeline that is short enough** stays as it is after *Fit*, with its cards, lanes and arrows. There the names of the slices say what is open.

The zoom stays as it was, from 20 to 160%.

### On an existing board

`save` offers the newer page, and `event-model-review migrate` brings it. What the models say stays as it is, and every link leads where it led.

### Checked, and not

On all 13 timelines, at 1440 × 900 and 1920 × 1080, everything is in the window after *Fit* and no text is under 11 px. All 16 slices that aren't built say so there, and all 23 with something open. The map is compared with the outlines on 21 boards: 160 slices with 508 names of cards, their status and their specs. The other 26 numbers of `tests/test_page.py` are the same, and there are two new ones. 24 faults put into the page on purpose were all noticed. **Not checked:** Safari, Firefox, claude.ai's own frame, a screen reader, and a real phone: Chrome played one. A timeline with many more slices than these scrolls down on its map.

## 0.53.0: people are told what agents are told

The board drew a model well and answered badly. Its first screen said *2 open points* where the example has 28. A slice kept quiet about the question that somebody had put on it, an event didn't say who reads it, and the search said *Nothing has that name* of whatever stands in another domain. Agents were told all of it, by the page's overview and by `model.py`. Now the page tells people too, in the same words.

- **The Landscape counts every open point,** each once, and lists how many each domain has. A box says how many of its slices aren't built yet.
- **A domain says what it does,** on its box and beside its timeline: its workflows with their purpose, what isn't built yet, what is open, then what goes out and what comes in. Each slice there has its domain before it.
- **A slice says what is open on it, what it needs from other slices and who uses it.** An event says who stores it and who reads it, or that nobody does. A command that only checks an event stands apart from its readers.
- **The search covers all domains,** with their slices, workflows, specs, fields, people and notes, and stands on the Landscape too. It takes words in any order, says how many hits it doesn't list, and `↓` goes into them.
- **The panel keeps its title and its buttons in view,** and `←` and `→` stay in one place along a walk. The answer comes first, the journey last.
- **Open points lists only what is open,** each point with its slice. `‹` leads from a point back to the list as it was, so one can go through them all. What crosses, and values that start inside the system, stand with what the domain does.
- **New on the board: `→ Order`** on an event that another domain takes in.
- **New on a slice: *Copy for Claude*.** It copies what `model.py show` prints: the slice's part of the outline, what it needs, who uses it, and where it stands.

### Along with it

- In the panel, a row that leads somewhere ends in `›`. The others no longer turn the pointer into a hand.
- Where a name stands more than once in a journey or a slice, each says which slice it is in, and an automation has a `⚙` in its square.
- *Planned* no longer covers what is in progress: arrows and boxes say *not built yet*.
- After copying, the button says *Copied* and stays where it is; what to do next stands beside it.
- With Tab, no row ends up under the panel's title.

### Fixed

- **A field had two origins,** at 5 of the example's 23 view fields: the event it is copied from, and *worked out* from events that don't have it. Now it has the one that is known.
- **A domain that takes in two events of one name** from two systems said on each card that it comes from both.
- **The Landscape could open smaller than it had to:** it was fitted to the window before its typefaces were there, in the computer's own, which may be wider. Now it is fitted again when they have come.
- *1 open points* is *1 open point*.

### On an existing board

`save` offers the newer page, and `event-model-review migrate` brings it. What the models say stays as it is, and every link leads where it led.

### Checked, and not

`tests/test_page.py` compares what the page says with `model.py show`, for 147 slices and 158 event cards on 21 boards. It asks the five questions of `PRODUCT.md` 178 times, of every domain, event and slice of the example and the shop: the answer is there after two clicks at most, and only for what crosses one has to scroll. `tests/panels.json` has the 7,002 texts of 362 panels in 0.52, and each is still there, or says the same in other words. A click on each of 616 things on the boards lights what it did before. Six more of the 30 numbers are at their goal, and none got worse. 62 faults put into the page on purpose were all noticed. **Not checked:** Safari, Firefox, claude.ai's own frame, a screen reader, and a real phone: Chrome played one.

## 0.52.0: names that stay in view

A timeline opened on one of its scenarios, with everything else faded, and each step of a walk put its card in the middle of the window. So the names of the workflows and slices were mostly out of view, and nobody could tell which slice a card belongs to. Now the names stay, and the board keeps still.

- **A timeline opens at its start, with nothing lit,** from its box and by the domain's name in the header, as the address of a domain did already. The panel shows its open points.
- **The names of the workflows and slices stay at the top** while one scrolls down to the findings and specs. A wide slice's name slides along sideways, as those of workflows and lanes do, so over every card, finding and spec one can read its slice.
- **The board moves only when it has to:** sideways when what one goes to isn't in view, and down only for what doesn't fit from its top edge. Along the example's journeys it moved at each of 242 steps; now it does at 42, and in a larger window at 24.
- **What *Fit* picks is for that one timeline.** It no longer comes along to the others and to the next visit. A zoom set by hand does, as before.
- **A timeline has an address while nothing is lit:** `#order`. So a reload or a copied link leads back to it and not to the Landscape, and an agent that is given the link learns from `model.py show` that it is the whole domain.

### Along with it

- A slice comes into view as a whole, where there is room, also when its name was clicked on the board or a link leads to it.
- `+` at the top of a timeline leaves the board there, and a card that gets the focus with Tab never stands under the names.
- In a very low window, such as a phone's on its side, the names scroll away with the board, because they would leave it no room.
- With *Details* open on a phone, the card stays in view.
- The address of a domain that is called like a card, such as *Event store*, leads there when no card has that name. Until now the page said that the event was gone.

### On an existing board

`save` offers the newer page, and `event-model-review migrate` brings it. What the models say stays as it is. A zoom that a reader had set is forgotten once, because nobody can tell it from one that *Fit* had picked.

### Checked, and not

`tests/test_page.py` looks at every pixel one can scroll to, on all 13 timelines and at both sizes. In 0.51 a name was missing somewhere on 10 of them, now on none. It walks every journey and every spec's story there and back, 2,208 steps, and checks that the card is in view and that the board hasn't moved for nothing. 24 faults put into the page on purpose were all noticed. The other 25 numbers are the same. At rest a timeline looks as it did, except that a wide slice's name takes a second line when it is longer than a column. **Not checked:** Safari, Firefox, claude.ai's own frame, and a real phone: Chrome played one.

## 0.51.1: the page is tested in a browser

No test had ever opened the page. So 0.42.0 could cut off the lower lanes of a timeline and pass them all, and every session that changed the page wrote its own script to look at it. Now a browser opens it on every push. On a board nothing changes.

- **`tests/test_page.py`** opens the example and the made-up shop at 1440 × 900 and 1920 × 1080, and walks through all of their 13 domains. It fails when something is cut off, or when a row of the Contents doesn't lead to its card.
- **What is to get better is measured:** 29 numbers, such as the smallest text after *Fit*, the contrast of the arrows, or how often one has to press Tab to get to the first card. Today's numbers are limits: a change may make them better, never worse. The test prints them as a table with their goals, and on GitHub every run shows it on its own page.
- **`PRODUCT.md` and `DESIGN.md`** say who reads a board and the five questions they come with, what a change of the page leaves alone, and its colours, type and spacing. They are for whoever changes the page, and for design tools that read files of these names.
- **The example's board has to be the one that the page draws now.** Until now only its version was compared.

### On an existing board

Nothing has to be done. The page is the same, so `save` offers no newer one.

### Checked, and not

With the fault of 0.42.0 put back, the test fails; it also puts it back by itself in every run, to see that it would notice. The page was made worse on purpose: all 25 limits that can still be passed reported it, and the other four are at their worst already. A row that leads to another card, to one out of view, or that can't be clicked was caught each time. Four runs gave the same numbers, one of them on a busy computer. **Not checked:** Safari, Firefox, and claude.ai's own frame. **Not covered:** the numbers are those of the example and the shop, and longer timelines do worse.

## 0.51.0: a link written by hand finds its card

In 0.50.0, a link that somebody put together from a name in one word, and split, as in `event-order-placed` for `OrderPlaced`, was told that the event *isn't on the timeline any more*, though it is. Tried on a copy of a real board, that was so for 25 of its 61 events, commands and views. Links copied from a board were never affected.

- **Where no name fits exactly, the letters decide.** The card opens, and a line over the board says *The nearest name to "order placed" is "OrderPlaced"*: the link may also have been made for something else that is gone. It holds for every part of a link, the domain and the slice included, and the other way round, for `orderplaced` where the name is *Order placed*. Between two digits a hyphen still counts: 1.2 isn't 12.
- **`model.py show` and `fields` do the same,** for a link as for the words of a name: `show order.md "order placed"`. When two names have the same letters, they are listed, and nothing is guessed.

### Fixed

- **`show` didn't say that something was renamed** when its old name holds the new one, as in *Order placed* → *Order*.
- **`show` couldn't tell where a link to *Phase 2* leads** when there is a *Phase* as well. It takes the whole name first now, as the page does.

### On an existing board

`save` offers the newer page, and `event-model-review migrate` brings it. A board that still has a page from before 0.50 gets both releases at once.

### Checked

Every link that a page has given out leads to the same place as in 0.50.0: 475,855 lookups, on 1,258 changed versions of four boards. The same links with every name split or joined by hand lead to their cards as well, or say that they are gone when they are.

## 0.50.0: a link to a card goes on working

The last of the four steps that keep a board from breaking unnoticed. A card's address was made of its name and a number, so it opened the Landscape without a word once the card was renamed, and led to another card once one of the same name was added before it. Now it lasts.

- **An address says where its card stands:** `#order--event-order-placed--place-an-order` is the domain, the card and its slice. Steps can be added, moved or taken out around it, and domains can be joined or split.
- **A new name keeps the old address.** `rename` and `save` write the old one down in the outline's Log, `- formerly Order taken → Order accepted`. A link with it opens the card, and a line over the board says what it is called now. That holds for domains, workflows, slices and specs too.
- **A link to something that is gone says so,** and opens the slice it stood in. One into a domain whose outline can't be read says that.
- **Slices and workflows have addresses** of their own now, as cards and specs do. The search finds a card by a name it had before.
- **All addresses given out so far go on working,** on every board.
- **Agents can follow a link.** `model.py show <file> "<address>"` answers for the card, also under its former name. When a scenario uses a former name, the gate says what the thing is called now.
- **A name that changed by hand is recognized** when the signs are clear, also when a command and its event changed at once, and the Log says *renamed* where it said *gone* and *new*. When something may be renamed or replaced, `save` asks instead of guessing.

### Fixed

- **`--remove` for something that another thing took the place of** was refused, because the gate took the two for one under a new name. It counts now: what an edit says is gone is gone.
- **A slice, its processor and the steps after it, all renamed at once,** could stop a save when slice and processor had one name, as they mostly do: the gate lost track of which was which.
- **A command that got another name than its slice,** where the two had one, made the Log tell of a slice that went and one that came.
- **The Log's last entry** ended with "and -1 more" when two long changes were saved together.

### On an existing board

`save` offers the newer page, and `event-model-review migrate` brings it. The old names are kept from the first save with this version on. What was renamed before that, nobody wrote down: add its line under `# Log`, and old links to it work again (`MODEL.md` → The outline). Until a board has the newer page, its open points list the former names at the end of the last changes.

### Checked, and not

Every address of four boards, a copy of a real one among them, was followed through 1,199 single changes and 160 runs of up to eight changes in a row, each with a real save. All lead to what they were made for, or say that it is gone. One case is left: when a command and its event get quite other names at once, by hand, and nothing else tells that they are the same, their links say *gone* until somebody writes the names down, which `save` asks for. All 516 addresses that the page of 0.49 gave out for these boards lead to the same cards. In Chrome, at 1500 and 390 px, in light and dark: 20 kinds of links, and without a link the boards look as they did in 0.49. **Not checked:** claude.ai itself, where the address bar follows the page only on the artifact's own page. **Not covered:** when one view stands twice in a slice, the second has a number, and one more before it shifts that to its neighbour. And a name that is changed on the board itself, without a save, is written down by nobody.

## 0.49.0: what goes on a board comes from a save

Since 0.47.0 a careless change doesn't get through `save`, and since 0.48.0 the board says when something went past it. That an agent saves before it publishes was still only written in the skills. Now the plugin looks before each publish.

- **A hook, in Claude Code and Cowork,** stops a publish that would put an outline on a board that no save has let through, or an outline without the `index.html` of its save, or the other way round. The answer names what is wrong and gives the command that puts it right (`MODEL.md` → At the publish).
- **It also keeps a board whole.** It stops a new artifact with half of a board's files (mostly a forgotten link), a publish that would drop the files it doesn't name, and one that takes a domain's file off while the overview still names it. And it stops an edit of an outline on the board itself, once the conversation has shown that the artifact is a board.
- **Of everything else it says nothing:** other artifacts, other Markdown files, Whiteboards.
- **The reviewer has no tool that reaches a board.** It was read-only by its instructions. In fact it could publish, and start other agents that can. Now it reads, runs the scripts, and works on a copy of the board's files that the review gives it.
- **The review loop is measured as a whole.** It keeps the outline from before its first fix. Every fix goes through the gate, takes out only what the broken rule says is one too many, and leaves no name open. At the end the loop goes through the list of all that it changed, puts back what no violation explains, and gives the rest in its report.

### Fixed

- **A newer page could call an outline unchecked right away,** when `page` had written it in a tidier form and only the page was published. `page` says now which outlines go with it. It also says when nothing could tell whether somebody changed an outline without a save, because the `index.html` of the last save wasn't there.
- **Names with accents:** where Python takes files for another encoding than UTF-8, as it does on Windows, the scripts stopped at them, or worked out another fingerprint than the page. They read and write UTF-8 everywhere now.
- **`save` and `rename` on a board kept in one file** answered with a page of words. They say what to do instead.

### On an existing board

Nothing has to be done, and the page stays as it is. The hook comes with the plugin and needs `python3`, as the scripts do. Chat runs no hooks: there the board itself goes on telling. As after every release of this kind, an older copy of the plugin can't write to a board any more once this one has.

### Checked, and not

In Claude Code itself (2.1.357), with stand-ins for the model and the artifacts connector: an unsaved outline is stopped, the answer reaches the model, the command it gives works, and the publish after it goes through; an edit on the board is stopped, one on another artifact isn't; the reviewer gets *Read* and *Bash*. In tests: each of 2,249 careless edits past the save is stopped. 689 everyday changes on three boards, a copy of a real one among them, pass once they are saved and never before. Of 2,386 Markdown files that are no outline, none is taken for one. The scripts write the same files whatever encoding the computer has. **Not checked:** Cowork, Claude Code's own *Artifact* tool against claude.ai (only calls of the form that its description gives), and how an agent gets on with being stopped. **Not covered:** the hook sees the files and not the board. A new page made from outlines that lost their `index.html`, or a fingerprint written by hand, looks to it like a save.

## 0.48.0: the board says when nobody has checked a change

Since 0.47.0 a careless change doesn't get through `save`. But an outline can still be changed on the board itself, as text, and claude.ai takes that. Such a board looked as whole as before, and its overview went on telling agents the old state. Now the board says it.

- **Every save leaves a fingerprint** of the outline in the page's overview, a short code worked out from its text. When somebody changes the outline without a save, the two no longer go together.
- **The page tells everybody:** a line over the board names the domain, its box on the Landscape says *Unchecked*, and its open points start with that.
- **`model.py` tells agents** with every command that reads such an outline. `page` makes no new page from it, which would have hidden the change.
- **There is a way back:** with the outline from before as `--was`, the gate says what the change broke or took out. When nobody has it, `save --was unknown` checks every name, and compares with what the overview still knows of the last save: the workflows, slices, steps and open notes, and how many scenarios there were (`MODEL.md` → A change past the gate).
- **`--was` has to be the outline from before.** A copy made after the change is refused, because compared with that nothing is ever gone. So is one from before the last save, which would have undone what came since.
- **What is wrong inside a domain shows on the Landscape,** as *Doesn't add up* on its box, and in the overview for agents. Until now one had to open its timeline.
- **A board with a missing outline no longer says "Every end matches".** That domain keeps its box, which says that its outline can't be read.

### On an existing board

`save` offers the newer page, and `event-model-review migrate` brings it, with a fingerprint for every outline. Until then each outline gets its own with its next save, and only agents are told of a change, not people. The outlines stay as they are.

### Checked, and not

In tests: each of the 1,854 careless edits and 243 harmless ones from 0.47.0, made past the gate, changes the fingerprint; other line ends or blank lines don't. The page and the script work out the same one, also on text with accents and emoji. In Chrome, at 1500 and 390 px, in light and dark: boards with an outline changed, two changed, one missing, one that can't be read, a board of one domain, and one in a single file. Three sound boards are drawn as by 0.47.0. Of 1,661 losses made past the gate, `--was unknown` still notices 1,448 from the overview alone; most of the others are single fields. claude.ai stores an outline byte for byte as the script writes it, which the fingerprint depends on. **Not checked:** the new page on claude.ai itself. **Not covered:** a fingerprint says that something changed, not what, and it doesn't stop anybody who means to fake one.

## 0.47.0: a careless change doesn't get through

One slip in an outline could break a board unnoticed. A scenario went on naming an event that had been renamed, a slice was gone because an agent had written the file anew, a line was dropped because the script couldn't read it: `save` wrote it all, with a warning at best. Now `save` has a gate. It follows every name in the outline to what it leads to, before the change and after it, and writes nothing when the change broke something.

- **It stops for three things:** a line that wouldn't come through; a name that leads nowhere since the change, or could mean two things; and anything that is gone without being named. Each case is told in a sentence, with the name that was probably meant. This holds within an outline and between two domains.
- **What is meant has to be said:** `--remove "<name>"` for what is to go, `--open "<name>"` for a name that stays as it is for now. A flag that fits nothing stops the save too.
- **Only what the change did counts.** A mistake that was there before stops nobody. Nor does a model in the making: the method's other rules, such as *No trigger*, stay warnings.
- **`check --was` tells beforehand** what would stop a save.
- **`rename` reaches fields:** `Order placed.address` for one element's, `address` for all of them, with the scenarios and the sources that name them.
- **The list of changes leaves nothing out:** a note that moved, a slice that stands in two workflows, a line at the top. Before, some changes were saved as "Nothing changed".

### Fixed

- **A scenario could turn into its opposite.** When one left out the only field its command has (`{-amount}`), the next save or a new page dropped that, and the board showed the usual amount beside *refused: an amount is needed*. Now it stays. `{only}` is how to write that nothing is left of several.
- **`page`, `rename` and `layout.py` left out what they couldn't read,** without a word. They stop now and name the line; `convert` tells it with the rest.

### On an existing board

Nothing has to be done. The page shows what it did, so whoever has one from 0.46 isn't offered another; from now on `save` offers a newer page only when there is something new on it. As after every release of this kind, an older copy of the plugin can't write to a board any more once this one has: it would have no gate.

### Checked, and not

In tests that run on every push: 1,854 careless edits of the example and the made-up shop, one at a time, are all stopped, by the word of a second judge that knows only the outline's form and none of the script. 243 edits of the same kinds that do no harm pass, and so do 799 everyday changes and the seven steps of the workshop on 15 outlines. With the two outlines of a real board added, 2,726 careless edits: 0.46.1 stopped 26, warned of 1,334 and let 1,366 through without a word. 6,000 random edits: no crash, and none that got through lost a word or went untold. In a browser, 0.46's page and this one draw the same outlines alike. **Not checked:** how agents get on with being stopped. **Not covered:** a change that reaches a board past `save`, such as a text edit of an outline on the board itself; and a `--was` that isn't the outline from before, such as a copy made after the change (only the file itself is refused).

## 0.46.1: a newer page needs no review

Since 0.46.0, `event-model-review migrate` also says which names are third parties and people, and that changes a line in an outline. The skill reviews every domain whose outline a migration changed, so a mere new page would have started a full review, with fixes to the model that nobody asked for. When these names are all that changed, `model.py check` with all the outlines is enough now. Every other migration is reviewed as before.

Nothing changes on a board, and a page made by 0.46.0 is not called older. **Checked:** a board of two domains was brought from 0.45.0 to 0.46.0 this way, with one such line and no review.

## 0.46.0: only a third party is called one

The Landscape called every system without an outline a third party, also the parts of your own system that just aren't modeled yet. It couldn't know better: an outline could name another system, but not say who runs it. Now it can, and what no outline says is no longer guessed.

- **`third parties:`, a new line at the top of an outline,** names the systems somebody else runs, such as GitHub or a mail provider. Only these are called *third party*. One outline that says it is enough for the whole board, and such a system needs no place in `outside:` too.
- **Any other name without an outline is *not modeled here*:** an empty box with a solid border, and a list of its own in the overview for agents. As before, once a domain of that name joins the board, the name means that domain.
- **Who calls without a screen is a person.** A `caller` who stands in `people:`, such as an operator with a script, is named on the domain's box with the other people. They no longer get a box and arrows of their own.
- **The skills say what a name is** where they write it down: they go by the code, and ask when it doesn't tell (`CHECKLIST.md` → Unexplained name). The reviewer checks it, and `model.py page` lists what is *not modeled here*.

### Fixed

- **Events drawn among the callers.** When another domain or an outside system both calls us and sends us events, a page drew its events above, in the lane of its calls. The same happened to our own events when a person, or the `system:` lane, has the name of their lane. Such a name now has two lanes, one above and one below, as on a Whiteboard.

### On an existing board

`event-model-review migrate` brings the newer page and goes through the names with you. Until an outline says more, every system without one is *not modeled here*, real third parties too. In the outlines only `third parties:`, `outside:` and `people:` change. A page from before 0.46.0 can't read the new line and would leave that domain out, so `save` warns not to publish the one without the other.

### Checked, and not

In tests: the page and the script agree on who is who on every board, a save without the other outlines keeps what they say of a system, a person's list leads to their cards, and every card stands on the side of its own kind. 61 timelines drawn by 0.45.0 and by this version, from the same outlines: 54 are the same to the pixel, and the other seven each have a name with two lanes, a system that only calls, or a person who does. In a browser, in light and dark: the made-up shop, which now has a part that isn't modeled and a person who only calls, the example, and a stand-in for a real board of six domains, brought from 0.44.0 to 0.46.0 by the steps in `PAGE.md`. **Not checked:** a real board, a phone.

## 0.45.0: a list beside the board

To get to a workflow or a spec, you had to find it on the board first. Now a list stands beside the board, and a click on a row moves the board there. The outlines stay as they are.

- **The Contents are three lists:** the *Workflows* with their slices and status; the *Journeys*, each once, by who starts it, with the other domains it runs through and the screens it ends on; and the *Specs* by slice.
- **They cover every domain of the board,** from the Landscape too: a row opens the timeline it stands on. What is picked starts at the left edge, so that what follows is in view.
- **The list follows the board:** the row of what is shown is marked, also after a click on the board or a step with `←` and `→`.
- **On a window of 1280 px or more** the list is open until you close it, and your browser remembers that. On a smaller one the button at the top left opens it over the board, and it goes away once something is picked.
- **A long list** (more than 60 rows) names only the workflows of a domain until its timeline is opened or its part unfolded.
- **On a phone** the search box is an icon until it is tapped, to make room for that button.

### Fixed

- **A slice that stands on the timeline more than once** opens where it was clicked, not at its first place.

### On an existing board

The next `save` says that its page is older; `event-model-review migrate` gives it the newer one.

### Checked, and not

In tests, on 24 boards: every journey is in the list once, and together they pass every card that something leads to; seven deliberate breakages, each caught. In a browser, on the example, the made-up shop, a real board of two domains and one of odd cases, at 1600, 1280, 1100 and 390 px: every row clicked by script opened the right thing, in sight and marked. The list stays closed once closed, keeps the cards where they are while it comes and goes, and is quick with 576 specs in six domains. 722 clicks on the board compared with 0.44.0: only the slices that come again differ. **Not checked:** a real phone, Safari, and a real board of many domains.

## 0.44.0: Open points stay closed once closed

The page showed the open points whenever nothing was pointed at, so after closing them the next move of the mouse brought them back. Now they stay closed, and so does the Landscape's own panel, until the points button is pressed. Meanwhile pointing at a card still lights its journey, without opening the panel; a click opens the card, and closing it leaves the panel closed. Escape closes the open points too. The outlines stay as they are.

### On an existing board

A board keeps the fault until it gets the newer page. The next `save` says that its page is older; `event-model-review migrate` replaces it.

### Checked, and not

In a browser at 1400x850, on the example: the Landscape's panel and a timeline's open points stay closed while the mouse moves, after ×, after Escape, and after a card is opened and closed; the button brings them back. The same change was checked on a real board with an older page. **Not checked:** a phone.

## 0.43.0: a timeline opened from the Landscape shows all its lanes

In 0.42.0 a timeline opened from the Landscape kept the Landscape's height: the lanes below it were cut off, and nothing scrolled to them. The page now lets go of that height when it draws a timeline. A link straight to a card was never affected. The outlines stay as they are.

### On an existing board

A board whose page 0.42.0 made keeps the fault until it gets the newer page. The next `save` says that its page is older; `event-model-review migrate` replaces it.

### Checked, and not

In a browser at 1600x900, on the example: each of the three timelines opened from the Landscape scrolls to its last lane, and the Landscape comes back at its own size. **Not checked:** a real board.

## 0.42.0: the Landscape uses the whole screen

All boxes stood in one column, so that the picture fitted a phone. On a computer most of the screen stayed empty, and the arrows ran in long loops down the sides. The outlines stay as they are.

- **Boxes stand in several columns,** on a picture about as wide as a screen. Where it can be, whoever sends or calls stands to the left of who they reach. A box that nothing crosses to or from stands underneath.
- **Arrows run between the boxes,** never across one, and the script looks for the order in which few of them cross. The count stands where the arrow starts, always as a number; pointing at it still says the rest.
- **It opens as large as fits the window,** and *Fit* shows all of it.
- **A phone is no longer what it is drawn for:** there a big Landscape has to be scrolled sideways.

As before, nothing is placed by hand, and the same outlines always give the same picture.

### On an existing board

The next `save` says that its page is older; `event-model-review migrate` gives it the newer one.

### Checked, and not

In tests, on boards of 3, 5, 8, 15 and 28 boxes: no two boxes overlap, no arrow runs across a box, and the order of the files changes nothing. In a browser, the example, the made-up shop of 15 boxes and a made-up board with one busy domain, at 1600, 1280 and 390 px. **Not checked:** a real board.

## 0.41.0: the skills know these boards

An audit asked whether the five skills know how to work with a page that holds several domains. Each could read one, but each had a gap, and an old copy of the plugin could quietly damage one. The outlines stay as they are.

- **A board names the version that made it,** in its page and in the overview for agents. When a newer version of the plugin has written a board, `save` and `page` stop before they change anything, because an older one would drop what is new there. This works from now on: versions before 0.41.0 don't look for the stamp.
- **`save` says when a board's page is older than the plugin,** and `event-model-review migrate` brings it up to date. It takes every domain's outline and changes none (`PAGE.md` → A newer page). `migrate` now also covers moving a Whiteboard onto a page, merging domains and taking one off.
- **Finding a board** starts with the notes a project keeps, those of a claude.ai Project too, and looks through titles and descriptions: a board can be titled after another of its domains. In a repository that is new to a board, the skills ask whether the domain joins it, instead of starting a second board.
- **A step made in the workshop is *agreed*.** `BOARD.md` defines the three states, *extracted*, *reviewed* and *agreed*, and the workshop writes the right one. By its old rule, the review passed over every step the workshop had made itself.
- **Smells between domains** are judged from both ends, with the other domains' outlines.
- **An outline that is missing or has a mistake** no longer takes the whole board down: the others are drawn, and a line over the board says which one is missing and why. How to take a domain off a page is described (`PAGE.md`).
- **When a domain or a part gets a new name,** `save` says which other outlines still use the old one.
- **A Whiteboard without a saved model:** the query skill says how to ask it, a free-form one too.
- **The workshop** starts with the ends without a match that touch its domain.

### On an existing board

- **A page:** nothing has to happen at once. The next `save` says that its page is older; `event-model-review migrate` gives it the newer one.
- **A Whiteboard:** nothing changes.
- **Uploaded copies of these skills** beside the plugin: remove them (`README.md` → Install). They aren't updated, and one from before 0.41.0 doesn't stop at a newer board. In a test, `save` of 0.35.0 dropped a domain's people and its incoming calls from the overview, and said "No warnings".

### Checked, and not

Nine deliberate breakages of the new code, each caught by a test. 21 boards drawn as by 0.40.0. The new steps followed on copies of a real board and of the example: a save that notices the old page, the newer page, a domain taken off, a board of a newer version. In a browser, boards with one outline missing, one with a mistake, and all missing. That the stamp comes back unchanged from a page on claude.ai. The way to ask a free-form Whiteboard, on a real one. **Not checked:** a whole run of each skill by an agent that has nothing but their texts.

## 0.40.0: people on the Landscape

The Landscape showed how the systems of a board talk to each other, but not who works in them. Now each box names its people. The outlines stay as they are: the lane of each screen already says whose it is.

- **Each box names the people who have a screen on that domain's timeline.** A name is dashed until one of the slices they use there is done. One that stands in `people:` alone doesn't show yet, just as a system named only in prose doesn't.
- **Tapping a name** (or pointing at it) lights every domain that person works in, and lists their screens there by workflow, with the slices they use each for. A row leads to the screen on its timeline.
- **The same name in two domains is the same person.** Names are taken as they are, and the list says so. The doubtful ones are for the reviewer: *One name, two people*, or *One person, two names* (`CHECKLIST.md` → Between domains). While a model is being built, the workshop and `inverse-event-modeling` keep the name a person already has in another domain.
- **People get no boxes or arrows of their own:** what crosses between the systems would be lost among them.
- **The overview names each domain's people,** with `○` or `◐` while nothing they use there is built, and so does `model.py brief`. 20 domains still stay under 4,000 tokens. What a person does, on the whole board: `model.py find <file>… "(Customer)"`.

### Fixed

- **Two people with a page of the same name** were taken for one on a timeline, when the second only acts on the page that was drawn for the first just before: the command had its arrow from the wrong person's page.

### On an existing board

- **A page:** run `model.py page` with every domain's outline and publish what changed. The outlines don't.
- **A Whiteboard:** nothing changes. Its Landscape is drawn by hand, without people.

### Checked, and not

The page in a browser, at 320 and 390 px and on a desktop, light and dark, with its own fonts and without: the example, the made-up board, one with a domain that is still at its Story Board, and one of 15 domains with 67 names on them, long ones and ones with quotes and brackets too. Every name, row and box clicked through by script, with nothing overlapping, no sideways scrolling and no error. The script and the page against each other on 21 boards, and 50 timelines against 0.39.0: only the one with the mistake above is drawn differently. **Not checked:** a real phone, Safari, and a board whose models a team drew apart, where one person may well have two names.

## 0.39.0: nothing gets lost on the way

Moving an old Whiteboard onto a page, and sometimes just saving an outline, could drop things without a word. Now what is there comes along, and what can't is named.

- **`model.py convert <a board's files> --out <folder>` writes an outline for every region.** From a file with several saved models it used to print the first and say nothing of the rest.
- **A region without a saved model** (drawn before 0.32.0) **is read back from its elements** by the new `reference/read_back.py`, whichever version of the script drew it. Regions that an agent placed by hand before 0.27.0 are tried too, several on one board as well; compare those with the board.
- **It says what the outlines lack:** what people changed on the board by hand since the last run, their texts, pictures and sticky notes, and cards that stand in no region.
- **The layout script's report has `by_hand`:** people's changes to the model, in words. On a board that 0.32.0 drew, the old way to look for them listed nearly every card, because later versions only size and place it differently.
- **Every outline is checked before it is written.** `save` and `rename` leave the file as it was if anything would be lost, and `convert` says what didn't fit.

### Fixed

- **A slice with only a heading was dropped by `save`,** with its notes and specs. Planned by name alone, it now stays in the file, and has a column on the page and on a Whiteboard.
- **Fields of an event that only specs tell** (`Payment refused {reason: …}`) were dropped by `save` too.
- **A lane with brackets in its name** was not understood after a screen or a processor: `processor Settle (Payments (system)) reads …` lost its to-do list.
- **`save` said “Nothing changed.”** and logged nothing while a workflow had no slices yet.
- **Two domains in one file** got complaints about every line but the one that matters. Now it says that a file holds one domain.
- **On a Whiteboard,** a system that calls us and also sends us events was drawn among its events, and in blocks a line into a view could end short of it.

### On an existing board

- **A page:** run `model.py page` with every domain's outline and publish what changed. The outlines don't.
- **What an earlier `save` dropped** doesn't come back by itself. Look for slices planned by name alone, and for outcomes that only specs tell, in an older copy of the outline.
- **A Whiteboard:** the next run puts such a caller and such a line right, and gives a slice with only a heading its status. Everything else stays as it is.

### Checked, and not

Five models drawn by each of the 15 versions of the script, and 1,800 random ones by twelve of them, read back and compared: the same, but for the order of events that 0.27.0 stacked in one column. 19 kinds of edits on boards of four versions: each is reported. 313 boards that nobody edited, half of them with cards dragged a little: none is taken for edited. Boards with several regions, some placed by hand and some by the script, and boards with all sorts of odd things on them. The example's live Whiteboard, with and without its saved model. On 400 random outlines, the page reads the same as the script. **Not checked:** a board that a team has really worked on, and a real one from before 0.27.0. Those were only made up.

## 0.38.0: the walk across domains

A card's journey used to end at its domain's edge. Now it runs on into the next domain, and `←` and `→` bring up that domain's timeline by themselves. The outlines stay as they are.

- **It crosses wherever the Landscape has an arrow:** an event into every domain that takes it in, a call to the command it leads to, and back the same way to what started it. It doesn't cross an end without a match (any red `!`, a single field's too), nor go to a view that another domain reads directly.
- **One domain at a time.** The walk finishes what a domain does before it goes on, and follows each branch to its end before the next. It ends where it does inside a domain: on the screens where people see the outcome or decide. The panel says which domain a step is in, and *Details* lists the whole walk by domain.
- **Where a call could lead to several commands,** no outline says which ⚙ sends which. So the walk offers each and goes on with the one picked; the pick can be changed. On the way back, it offers each ⚙ that could have called.
- **A card says when its event or call has a red `!`** on the Landscape, and why, so nobody has to guess why a walk ends there.
- **In the example,** the walk from `RestaurantOrderPreparedEvent` runs from Restaurant through Order into Courier, up to the screens where a manager assigns the shipment and the courier sees it. `tests/made_up_board.py` has a call that could lead to two commands: Returns calls Payments from two places.

### Fixed

- **A slice with only an outside event lost its status.** Its arrow was drawn as built, and `save` took the `[planned]` out of the file. The page and the script both gave such an event its slice's name, but not its status.
- **A journey stopped short** at a command that has a rule about the very card it started from: from `OrderPlacedEvent`, it got no further than `AcceptOrderCommand`. Commands that only check the card are still lit with it, but they are no steps of the walk any more, because nothing goes that way.
- **On a timeline, a ⚙ that calls another domain** had an arrow straight to that domain's next event, past everything that happens there in between. Only a third party's answer is drawn like that now, because of a third party we know no more.

### On an existing board

- **A page:** run `model.py page` with every domain's outline and publish what changed. The outlines don't.
- **An outline saved before** may have lost the `[planned]` or `[in progress]` of a slice with only an outside event. In `model.py brief` such a slice stands with a `-`; write the word again.

### Checked, and not

Every walk of the example and of the made-up board in a browser, step by step to the end and back, at phone size and on a desktop. On 20 boards, the walk from each of 566 cards against an independent count, and every crossing against the script's arrows. The example's walk and the choice also in a copy of claude.ai's viewer. **Not checked:** a real phone, where its own Back button may leave the board; a new version arriving in the live viewer in the middle of a walk; and a board whose models a team drew apart.

## 0.37.0: the Landscape, drawn

A board of several domains opens on a picture of how they talk to each other. It is worked out from the outlines, which stay as they are: nothing is placed by hand or stored. It is an extension of Event Modeling, and the page says so; the timelines stay the model.

- **A box for each domain, a dashed one for each third party,** in one column on a phone and a desktop alike. The order keeps the arrows as short as they can be (up to 16 boxes; beyond that nearly so) and is the same every time, whatever order the files come in.
- **Orange arrows for events taken in, blue ones for calls,** one for each direction and kind, with a count. Neighbours are joined straight; other arrows go round the sides, calls left and events right. An arrow is dashed until the slices at both ends are done; when only some of what it carries is planned, it is solid and says how many.
- **What doesn't match shows where it is:** a red `!` on the arrow, or a label on the box: `! Gap` for another domain's view read directly, `! Naming` for one system under two names.
- **Tapping a box** (or pointing at it) lights its arrows and lists what crosses, by workflow, with the slice at both ends. A row leads to its card, *Open timeline* into the domain, and the button at the top back out, to the box you came from.
- **The Landscape always comes first,** also for someone who was on a card last time. Only the address of a card or a spec goes past it. A board of one domain opens on its timeline, as before.
- **A card at a domain's edge** names the domain at the other end and leads there. A journey still ends at the edge.
- **`model.py` works out the same arrows** (`arrows()`), so that a test can compare the two; no command prints them. `tests/made_up_board.py` writes the board of 15 boxes the tests use, to try the page on.

### Fixed

- `check --observe` said that a view had no scenario when it had one: an outline calls a view's side `view`, and `layout.py` looked for `query`. On a Whiteboard, the same slip wrote *view side* over such a spec where `BOARD.md` says *query side*, and *no events* where it says *unchanged*.

### On an existing board

- **A page:** run `model.py page` with every domain's outline and publish what changed. The outlines don't.
- **A Whiteboard:** the next run corrects the label over each view's spec. The Landscape there is still drawn by hand.

### Checked, and not

The page in a browser, on the example's three systems, on the made-up board and on six others (among them 107 arrows between 15 boxes, 28 boxes, very long names, one domain alone), at 320, 360 and 390 px and on a desktop: every box, count, row and way back clicked through by script, nothing overlapping, no sideways scrolling, no error. The opening rule also in a copy of claude.ai's viewer. The script and the page against each other on 15 boards. **Not checked:** a real phone, where its own Back button may leave the board instead of going up a level; a board whose models a team drew apart; and a new version arriving while someone has a card open, in the live viewer.

## 0.36.0: both ends of what crosses between domains

Where one domain takes in another's event, or calls it, two outlines have to agree, and nothing compared them. Now the script does. Nothing is drawn yet: this release finds the breaks, as text.

- **`model.py check` takes all of a board's outlines at once** and lists every **end without a match** in the other domain: an *Event nobody sends* (with the nearest name, when one is nearly the same), a *Field nobody sends*, a *Call nobody takes* or *nobody makes*, a *Direct read* of another domain's view, and *One system, two names*. A name must be the same at both ends; nothing is guessed. The rules are in `CHECKLIST.md` → Between domains, with a sixth for the reviewer: a system named *Only in prose*.
- **`save` checks against the outlines beside the file** and says which neighbours it couldn't check. This replaces the warning *Another domain*.
- **The overview starts with the Landscape:** the domains, the third parties, and every end without a match. Under each domain, what crosses now includes outside callers, marks what isn't built yet (`○`, `◐`), and only counts a third party's events, workflow by workflow.
- **20 domains of the example's size take 3,900 tokens,** where they took 4,700 (Anthropic's last published tokenizer). A big board first loses its slices' steps there, then their names; the Landscape, the workflows' names and what crosses always stay.
- **`show` names the other end of a call,** as it does for events.
- **The page** lists the same ends in *Open points*, in the same words; a test compares the two.
- **The example is three systems now:** `restaurant.md` and `courier.md` join `order.md`, read from fraktalio's `restaurant-demo` and `courier-demo`. The check finds two ends without a match between them, and both are really in the code.

### Fixed

- Outside callers were missing from what crosses a domain's edge.
- An event that the other domain never had passed without a word; only one it had lost was reported.
- The page knew a domain by its own name alone, the script by its parts' names too.
- An event that only another domain reads was reported as unread.

### On an existing board

- Run `model.py page` with every domain's outline and publish what changed: that checks the whole board and brings the new `page.js`. A `save` alone adds the Landscape too, and says there which domains nobody has compared yet.
- An outline may name another domain by its own name or a part's, spelled exactly as it is there; any other spelling is a third party.
- `check` and `page` refuse two outlines of one domain, such as a copy kept for `--was`.

### Checked, and not

The page with the three example domains, in a browser at desktop and phone size, without an error. The script and the page against each other, on nine boards that together break every rule. **Not checked:** a board whose models were drawn apart by a team, and publishing the new page to a live artifact.

## 0.35.0: the page itself tells agents what it holds

An agent that opened a board's link got an empty shell with a comment that sent it to `board.md`. That is one step too many, and agents are told to follow no orders they find in a page.

- **The overview is in the page.** At the top of `index.html`, hidden from people: every domain, each slice in a line with its status, what crosses between domains, what is open, what changed last. Opening the link is enough to know the board: about 1,600 tokens for a domain of 9 slices and 32 specs, page included. A board of 20 domains stays under 4,000, because the longest domains keep only their index lines there. It states facts and gives no orders.
- **`board.md` is gone.** `model.py save` brings the overview up to date in the `index.html` beside the outline, as it did `board.md`: this domain's part only, no other file needed.
- **`model.py find <file>… "<text>"`** searches names, fields, specs and notes, and says which slice and spec each hit stands in.
- **A board made as one `.html` file answers too:** `brief`, `find`, `show` and the others read it, and `convert` takes the outlines out of it.
- **Agents have to know the board exists.** When a skill creates one, it offers a line for the repository's `CLAUDE.md` or `AGENTS.md`, and the names of domains and workflows for the artifact's description: a search among artifacts looks through titles and descriptions, not into pages.
- **One project, one board:** update the one there is, shared or not, never a second copy.

**A page made with 0.34.0:** run `model.py page` with its outlines, publish the result to the same artifact and remove `board.md`.

## 0.34.0: the model is a text file, the board is a page, and agents read either for a few hundred tokens

The board used to be the thing agents worked on: hundreds of Whiteboard elements, or a model in JSON that had to be read whole. Now the model is one Markdown outline per domain, and every kind of board is drawn from it.

### For agents

- **The outline** (`MODEL.md`): workflows as headings, slices with their status, under each its command or view, its events and its Given/When/Then. Fields are written once, with example values, beside the element; a spec says only what differs (`{port: 4322}`, `{-user_id}`, `{only reason: expired}`). Adding a field is one edit, where a JSON model needed it in every spec that shows the element.
- **`model.py`** answers from it: `brief` (a domain in about a page), `show` (one slice with everything needed to build it, or one element with who stores and reads it, other domains included), `notes`, `fields` (where each value comes from, and which have no source), `check` (the method's warnings, and what changed since an earlier copy). It changes it too: `rename` reaches every use of a name, `save` checks, tidies and writes the change into the outline's Log.
- **The index** (`board.md`): the first file to read: domains, slices with their status, the last change, what crosses each domain's edge.
- **One domain at a time.** Changing a domain needs its outline and the index, and leaves every other domain's lines alone, so two agents can work on two domains. `save` says so when another domain takes in an event that is gone or renamed.
- **Measured** on a real domain (3 workflows, 9 slices, 32 specs), with Anthropic's last published tokenizer, so read them as proportions: index 200 tokens, brief 800, one slice 500, the whole outline 3,000; the same model as JSON 11,000, as a Whiteboard's elements 41,000.
- **`event-model-board-query` stands on its own.** It sent an agent through all of `BOARD.md` first; asking a board now costs about 900 tokens of instructions instead of 7,500. It answers more: what is going on, one slice for whoever builds it, where a field comes from, what changed.
- **Rules without tool mechanics:** what only a Whiteboard needs moved out of `BOARD.md` and `LAYOUT.md` into `WHITEBOARD.md`, read only for a Whiteboard.
- Skills hand subagents an outline's path and a command, not a pasted model.

### For people

- **The board is a page** by default (`PAGE.md`), and replaces the HTML board. Point at a card and its journey lights up; point at a spec and its story is walked on the timeline, step by step; follow a field back to where its value starts. Open points, untraced fields and the last changes are in one list, and every card and spec has its own address.
- **Whiteboards stay,** for sketching together, when you ask for one. Existing ones go on as before; `PAGE.md` → From a Whiteboard says how to move one.

### Changed or gone

- `LAYOUT.md` and `HTML-BOARD.md` are replaced by `MODEL.md`, `PAGE.md` and `WHITEBOARD.md`; `render_html.py` and `layout.py --html` by `model.py page`. `layout.py` takes an outline, or JSON as before.
- The example is an outline (`examples/order-demo/order.md`).
- `tests/test_model.py`: nothing is lost between outline and model, whatever the names hold; the page's reader and the script's agree on every model, source and complaint.

### On an existing Whiteboard

Nothing has to change. The next run turns its saved model into an outline, and spec stickies that had no fields now show the element's usual ones.

### Checked, and not

The page: every card, field, spec, slice and step of three domains clicked through by script, at desktop and phone size, without an error; and in claude.ai's own viewer. Reading an artifact's files to disk and refusing a change on an old version: on a live artifact. **Not checked:** an agent building a slice from `show` in a real repository, Claude Code's own artifact tool, and moving a live Whiteboard to a page.

## 0.33.0

Every rule in the plugin was compared again with what Event Modeling's own texts say, and the layout script was run against a real Whiteboard.

### Against the method, now corrected

- **An automation, or a translation into an event of ours, is one slice,** its to-do list included: a slice holds everything needed to build it. The to-do list and the command used to be two slices.
- **A translation can be just a view.** When outside information is only shown, or passed on as a command's parameters, a view of ours fed by the outside events is enough. The longer form (⚙, our command, our event) is for a fact one of our rules depends on. It used to be demanded for every outside event.
- **One timeline, however long.** Regions past 24 columns no longer fall apart into a block per workflow; blocks are drawn only when the user asks. A region already drawn as blocks stays so.
- **"One model per domain" is ours, not the method's.** It was credited to a sentence about read models. A region per domain stays, now marked as an extension, and a story that runs through two domains can be one region with a swimlane for each.
- **Slices don't wait for each other.** Steps touch only through their contracts, so slices go to `/to-tickets` without blocking edges, except for shared groundwork the model doesn't show.
- **Changing a slice that is already built is new work:** its status goes back to *planned*.
- **Systems that store only state have events too.** Dymitruk's *Event Modeling Traditional Systems* is now a source. Extraction draws what such a system stores as plain events, with one note about it, instead of a `???` card for every fact.
- **Outside software that calls our API is a trigger,** with its route and a lane of its own.
- **How a command can fail:** specs can now say *refused* and why. The method asks for such scenarios; the notation is ours, and says so.
- **Rules and smells no longer overlap.** A rule is broken by what the model shows; anything that needs a look at the code or at someone's intention is a smell (*Business logic in the processor* moved there). *Endpoint as screen* is marked as an extension.

### Broken, now fixed

- **The first three steps could not be drawn.** An event with no slice yet stopped the script, a Story Board screen with no command yet was left out, and every early event was reported as a *Broken chain*. The script now reads from the workflow's status which step it has reached and checks only what that step should have. A survey (workflows with nothing in them yet) can be drawn too.
- **Changes to an existing Whiteboard were refused:** the board now wants each document's version with every update and delete. The script reads the versions and sends them.
- **A rerun with nothing changed still changed things** (28 of 198 elements in the example), because identical cards were matched in the wrong order.
- **Text was cut off** on the real page, and long names broke in the middle. Cards are now sized with the page's own font.
- **A finding or spec naming a slice that doesn't exist** disappeared without a word; it is now a warning.
- **The element limit was out of date:** a Whiteboard holds 3,000 elements, not 800. A split is proposed at 2,400, and a region can have a page of its own on the same board.
- README: five skills, not four; the HTML board can't be edited by hand; how to add the whole plugin on claude.ai.

### Ours, kept and brought up to date

Regions, the Landscape, the workflow index and its status, summary cards, slice status, action pills, findings, `???` placeholders, drift and watermarks, names from the code, assumptions and the smell catalogue all stay, each listed as an extension with its reason. New or changed:

- The *Notes area* is called **Findings**, the word the skills already used for what is in it.
- **What people put on the board themselves** (sticky notes, votes, comments) is read at the start of a session and by `event-model-board-query`, and never moved or removed.
- **Screenshots** of the running system stand in their wireframes.
- **A processor that calls an outside system** says which one.
- The smell detector gets more to look into: outcomes that only scenarios show, events nothing reads, commands and views with no scenario, scenarios given an event the model doesn't have.
- `layout.py` takes the board as files, so a large board never passes through the conversation, and writes the saved model and the board's order itself. `--report` checks a model and writes nothing.
- Packages for claude.ai no longer carry a dead link or a cache folder.

### On an existing board

The next run on a region redraws it once, and nearly every element moves. Before that it will warn about to-do lists that are slices of their own (*Split step*) and processors that don't say whom they call; both are fixed by renaming in the model. `/event-model-review <domain> migrate` does all of it, after sending you a copy of the board.

### Checked, and not

On a live Whiteboard: drawing the example, updating and deleting with versions, writing documents from files, the saved model beside the elements, and a rerun that changes nothing. Also an upgrade of the example from its 0.32.0 drawing, on a simulated board. **Not checked:** the field names Claude Code's own artifact tool uses for the same writes (`LAYOUT.md` says how to rename them), and a full extraction of a real project with this version. **Not there yet:** the method's picture of a state-only system's tables, as lanes under the events; `layout.py` doesn't draw them.

## 0.32.0

From merging a to-be workflow into an as-is region.

- **One timeline per region is the default again**, as the canon has it. A region's workflows follow each other on one time axis, each a stretch with its name above it; a workflow that continues another's story is the next stretch, with no reference copies. A block per workflow is kept for regions past 24 columns, or when the model says `"timeline": "blocks"`. The report says which was drawn. **A region of several workflows and 24 columns or fewer will be redrawn as one timeline on its next run.**
- **Alternative outcomes are scenarios, not columns.** `BOARD.md`, `LAYOUT.md`, `PATTERNS.md` and `CHECKLIST.md` now say it: an event a command stores only under a condition is the *then* of its own scenario, and gets a column only when something reads it. Before the slice has specs it stays in the command's row. `layout.py` lists, under `observations`, events of one command that no scenario shows together.
- **The saved model.** Every run returns `model_doc`, written to the board's own database at `event-models/<group id>`; the next run starts from it instead of rebuilding the model from the elements. Nothing is written to the repository.
- **Merging regions:** `layout.py --merge a.json b.json [--region NAME]`, and `--retire "<old region>"` to remove the merged-in region's drawing.
- `inverse-event-modeling` no longer has `disable-model-invocation`, so a subagent or another skill can run it.
- New checklist entries: *Alternative outcome as a column*, *Blocks without need*.
- Not yet checked on a live Whiteboard: writing a document outside `elements` (`event-models/...`). The board's rules allow it for an editor; if a board refuses it, the run carries on and says so.

## 0.31.0

Reading a board's notes no longer means listing every element.

- **`BOARD.md` → Notes area** lists the fill and the text prefix of each note kind; **`BOARD.md` → Reading the board cheaply** is the one place for the filtered `db_query` recipes: notes by fill, one region by its `groups` id, one workflow by its `y` range, the blueprint without its specs, and when a full listing is still required (every draw, fix, `migrate` and layout check).
- **New skill `event-model-board-query`**: read-only; answers "what findings are on the board", "any open questions", "what's still unsettled" from the filtered query.
- `event-model-smells` (steps 1, 3 and 5), the workshop's open-question check and `event-model-review` point at that section. The smell detector reads the specs only when spec and field smells are in scope.
- `layout.py --group "<region name>"` prints a region's group id.
- Checked on a live Whiteboard: several filters in one query, `in` on `color`, equality on `type` and `text`, ranges on `y`. **Not yet checked on a board that has groups:** `array-contains` on `groups` is accepted by the query, but no board with grouped elements was at hand, so the recipe carries a fallback.

## 0.30.3

From the first real board drawn with 0.30.2:

- **Findings are no longer cut off.** A finding card is as tall as its text needs; a row of findings takes the height of its longest one.
- **Long class names are not broken mid-word:** names over 19 characters use the small size.
- **Screen cards count wrapped lines**, so a screen's words no longer run onto its border or its buttons.
- **Lane names have a gutter** left of the first column, so the first command's arrow no longer runs over them.

## 0.30.2

- **Arrows on the Whiteboard now match the previews.** The layout script draws every route itself as straight lines: one line out of a command, a rail, and a straight arrow down into each event; one rail per view with a short line up from each feeding event and one arrow into the view. Before, routing was left to the Whiteboard, which drew a separate bent line per event out of the same command.
- `bends` is no longer used; a run on an older board clears it from existing arrows.
- New test: routes are horizontal or vertical only, and one line leaves a command however many events it stores.

## 0.30.1: from the first real board drawn by the script
- **Specs side by side.** A slice's specs spread across the columns the slice spans and wrap into rows. Before, they were stacked in one column, which made a board with one wide command four times taller than wide.
- **Findings first.** The findings band sits right under the blueprint, above the specs, and its notes spread the same way.
- **Action buttons one per row,** inside their screen. Three in a row wrapped and spilled out.
- Two tests added for these.

## 0.30.0: an example to test against, slice status, and the HTML board from the same script

### Example and tests
- `examples/order-demo/`: a complete model of the Order domain of fraktalio's `order-demo` (customer orders, a saga following Restaurant and Courier), derived from its code, with the board the script draws from it.
- `tests/test_layout.py`: ten tests of the layout script (the example lays out with no warnings; reruns change nothing and spare other elements; changes are incremental; every event has its own moment; reference copies; the method checks; observations for the smell detector; wide frames; the element budget; the HTML page). They run on every push (GitHub Actions).

### Slice status
- Each slice is `planned`, `in progress` or `done`, shown under its name; the report counts slices per state. Extraction sets it from evidence; the workshop's code step keeps it in step, and `/to-tickets` takes the planned ones.

### HTML board
- `layout.py --html` renders the same layout as one self-contained page: the board when no Whiteboard is available, and a way to look at a layout before writing it. The page embeds its model and has a *Copy as prompt* button. `HTML-BOARD.md` is rewritten around it; hand-built HTML boards are gone.

### Layout script
- A view the code keeps with no name of its own, and a trigger nobody is known to pull, can be drawn as grey `???` placeholders.
- A screen's words sit at the top of its frame and its action pills at the bottom, so they can't overlap.
- Long class names get smaller type so they fit their card; arrows into views share a bounded number of levels, so the gap above the events doesn't grow with the model.

## 0.29.0: a block per workflow, reference copies, and an audit
From a colleague's feedback (an EM-Studio user) and a full read of the plugin.

### Changed
- **One block per workflow.** Each workflow is drawn as its own block with its own timeline, its specs under the slices they specify, and its findings under those. Before, all workflows shared one long timeline, with specs and findings far to the right. Labelled as practitioners' practice (EM-Studio's chapters); the canon tells one story on one timeline.
- **Reference copies.** An event is recorded in one workflow. A view in another workflow that is fed by it shows an outlined copy marked `from <workflow>`, generated by `layout.py` so it can't go out of step. Replaces the 0.15.3 ban on copies of events, which only made sense on a single timeline.
- **Two smells added:** *One fact, several sources* (an event stored by more than one command) and *Shared view* (a view read in more than one slice). `layout.py` lists both as observations for `event-model-smells`.
- **Workshop default:** each slice gets its own view, named for its reader, unless the user says the readers ask the same question. Extraction still draws the views the code has.

### Inconsistencies fixed
- What a workflow is was defined only in the extraction skill; it's now in `BOARD.md` and both skills use it.
- The workshop ran the smell detector before the review, though smells assume a correctly drawn model: order swapped.
- The workshop's skill table didn't list `event-model-smells`, and said the review runs after each step while the protocol runs it per session.
- The Plot and Story Board steps of the workshop still spoke of one story for the whole region; they now speak of the workflow. Screen states are noted for the specs, not drawn as extra wireframes.
- Extension marks in the blueprint: the list of exceptions now includes reference copies, and the notation says which outline means what.
- A split for size offered "a region per workflow", which made no sense once workflows are blocks: now a board per domain, then a board per workflow.

## 0.28.1: what happens, not what is stored
- A `???` card is for anything that **happens** in the code that the business or a user would notice (a reply cancelled or failed, a message refused, settings discarded), whether or not anything stores it. Its note says which: *recorded, but without an event class*, or *happens, but nothing records it*. 0.26.1 limited this to stored state, which dropped outcomes that end in a log line or an error response.
- Brainstorming harvests such outcomes: refusals, cancellations, failures, timeouts, and what logs and metrics say happened.
- Still not drawn: technical steps and bookkeeping, and an event class nothing ever raises (one note says so).

## 0.28.0: `event-model-smells`
- **New skill** `event-model-smells <domain> [workflow] [category | smell name]`: finds what a model reveals about the design behind it. Runs in the flow (after each extraction step's review, and at the end of a workshop session) or by itself.
- **It investigates before it flags.** A signal (a count, a name pattern) only raises a candidate. The skill then answers the smell's check from the model, the code and the specs, usually a question about intention (who wanted this, when, why), clears the legitimate cases, and words what stands as a question. Cleared candidates are listed with the reason.
- **`reference/SMELLS.md`:** 37 smells in six groups (commands, events, views, automations, between models and parts, specs and fields), each with its signal, check, legitimate cases, question and provenance: canon, Event Modeling practitioner, or adjacent discipline, with sources.
- **Accepted smells:** a smell the user calls intentional is recorded (workshop log, or one grey note) and not raised again.
- The review and the smells are separate: the review fixes how the model is drawn; the smells question the design and change nothing in the model.

## 0.27.1
- **Time is the horizontal axis for every card:** `layout.py` gives each event its own column, left to right in the order it is recorded, with its command above the first one. 0.27.0 stacked a command's events in one column, which hid their order.

## 0.27.0: a layout script, and the rulebook made consistent

### `reference/layout.py`
- The agent describes a region's model as JSON (`reference/LAYOUT.md`); the script computes every position in the Whiteboard's own format and the writes needed to bring the live board to it. Reruns reuse ids and change only what the model changed; elements it didn't draw are never touched.
- What it draws: one column per moment; a command's events stacked under it; each view's feeding arrows on a level of their own, entering from below; lanes and frames sized to contents and cut into segments; specs to the right; findings under them; the workflow index.
- It checks while laying out (No trigger, Broken chain, No to-do list, No source, Implausible order) and reports the board's element count against 800.
- Both skills and the review loop draw and fix through it. The reviewer no longer judges placement; **Hand-placed layout** replaces most of **Unreadable board**.

### Removed, because the script decides them
Readability guidance (alternate command and view, repeat only when reaching far, precedence, lanes as tall as contents, growth), the containment check, the wide-container and coordinate rules (kept as one line of format facts).

### Contradictions fixed
- Specs were "to the right" in `BOARD.md` but "below the blueprint" in step 7.
- A retry was both "never another moment" and "drawn forward": now a spec, and a moment only when the story continues differently after it.
- Extension marks were said to live "only outside the model" while placeholders, action pills and `(from code)` sat on the blueprint: the three exceptions are now named.
- The action pill moved from the method's notation table to the extension table (the link from action to command is the method's; the pill is ours).
- **Backward arrow** was listed under extension with a method citation: merged into the method's **Implausible order**.
- Problem notes had both types and severities, used inconsistently: one prefix now (`Drift`, `Gap`, `Smell`, `Naming`).
- Without a frontend, step 3 said both "record one note" and "draw placeholder screens": now one note, and API callers are outside-caller triggers.
- A pill that changes no state raised its own question while candidates were meant to share one: it joins the candidates question.
- "Everything goes onto the project board" versus split-off domain boards: both stated.
- The Whiteboard's own "at most four marks" versus our notation: stated that the notation wins, as you asked.

## 0.26.1: by the book on facts and retries
- **As-is facts without a class come back:** a state change the code performs that is a business fact (the method's definition of an event) is an as-is event, drawn as a `???` card named in business terms with one naming note. Bookkeeping isn't drawn. Only outcomes the code doesn't produce at all go into the candidates question. This corrects 0.26.0, which dropped them.
- **No arrow back in time:** a retry is drawn forward as the step repeated when the story needs it, otherwise it is a spec of its command. New rule **Backward arrow** (method: time runs left to right).

## 0.26.0: from a real board
- **Landscape only on the project board:** a domain board after a split links to it instead of drawing its own (which could only show itself). Crossings still at `???` are drawn in the Landscape; a domain with no crossings says so.
- **Workflow split enforced:** the survey's merge check also merges a candidate that starts from another's command or holds only its failures, and shows the result; the reviewer flags **Split workflow** (fixable by merging).
- **One moment per story beat:** variants of a step (retry, larger input, reopen: a different *given*) are spec columns, not new moments on the timeline. New rule **Variant as a moment**.
- **Placeholders only where a source asks:** stored state or outcomes that only *could* be facts go into one candidates question per workflow, not a `???` card and a question each. New rule **Speculative placeholder**.
- **Compact status strip:** one row per workflow with a name pill (name, purpose, parts) and one pill for the furthest step reached; per-step pills only where steps differ.

## 0.25.0: the board answers three questions at a glance
- **Which workflows?** The status strip becomes the workflow index (name, one-sentence purpose, owning parts, step states), and each workflow gets a white **summary card** of 3-5 lines. Writing it doubles as the check that the workflow was understood.
- **Which parts own which events?** Inverse modeling records the code's parts at the survey and draws event lanes `<part> (from code)` from step 1. Apply Conway's Law confirms them, or redraws them by how events cluster and files a finding where the code's boundary doesn't fit the process.
- **Which events cross to other models?** A new **Landscape** region at the top of the board: one lane per model and outside system, an empty frame per workflow, and only the crossing events with arrows to the receiving workflow (after practitioners' systems-landscape boards).
- Both skills keep these in step at every Record and session end; the reviewer checks them, and missing or stale ones are fixable. All three are labelled extension, not Event Modeling.

## 0.24.0: coaching in rounds
- **No more "list at least N events":** Coach mode drafts its own answer privately first and keeps it hidden until the step ends.
- **Lenses:** each step's coverage becomes small rounds, one lens at a time (what goes right, what goes wrong, validation, what matters to the business, outside changes, endings…), chosen for the workflow from the private draft. Each round has one or two coaching questions, an expected range ("3-6 here") and at most one probing scenario; never the answer.
- **Step close:** the reference version is shown beside the agreed result, with what each side found that the other didn't.
- Glossary: **Exercise brief** replaced by **Lens**.

## 0.23.0: feedback from a process application
- **Coordinates corrected:** a Whiteboard stores shapes, containers and text by their top-left corner; only arrow bends use centres. 0.22.0 said centres, which shifted every element by half its size. New **containment check** after every write and before Record; the reviewer checks cards inside their lanes and frames.
- **Workflows are processes, not entry points:** triggers converging on one command are inputs of one slice; success and failure outcomes belong to one workflow (failure paths continuing further are drawn after the main story); candidates sharing more than half their slices are merged. Unattended surveys merge conservatively and stop for confirmation.
- **Repeats are single elements:** a later workflow re-enters a single element as a repeat and never redraws a chain of slices.
- **Element budget:** Whiteboards hold 800 elements; Record counts elements per board and region, warns past 640, proposes a split (a board per domain or a region per workflow), and never starts a step that would pass 800.
- **No more oscillation:** time order wins over the repeat cap; between equally valid placements the existing one stays; the reviewer skips settled choices, and the loop drops a violation that would undo an earlier fix.
- **Growth:** the blueprint grows only to the right; specs and findings move with its right edge and wrap downward inside their areas.
- **"Nothing happens" specs:** the slice's own form with *then* no events (or the view unchanged); an empty to-do list is a command-side spec.
- **One date per run:** fixed at Locate; each step's watermark is `HEAD` at its own Record.

## 0.22.1
- **Flexible pass cap:** at 5 passes, when fixable violations remain, the review loop shows its progress (fixable count per pass, what's left by rule) and asks whether to continue for another 5 passes or stop. It recommends continuing when the count fell over the last two passes. Unattended runs stop at the cap as before.

## 0.22.0: feedback from a large extraction (23 slices, ~750 elements)
- **Wide containers:** the Whiteboard page draws containers at most about 8,000 wide whatever their stored width. Containers wider than 6,400 are drawn as contiguous segments, the first carrying the title; the reviewer flags single containers wider than 8,000.
- **Areas side by side:** specs sit to the blueprint's right (wrapping into rows), findings under the specs; each area framed with a large title and a wide gap between areas.
- **Repeats capped:** repeat a view only when the link would reach more than three slices; at most one copy per workflow unless one copy would need such reaching arrows. The reviewer also flags repeats where an arrow would do.
- **Slice frames optional:** a slice needs its name as a heading; a frame is optional, and a missing frame is no longer a violation.
- **Review loop:** a fixable violation the loop can't apply unattended is reported as stuck at once (and the reviewer classes it as a decision); later passes check the elements the previous fixes touched first.
- **Geometry by the board's convention:** Whiteboard measures from element centres; the reviewer drops geometric findings that depend on how it measured.
- **Snapshot and migrate:** a JSON snapshot of the region is sent to the user before any rebuild or migration; `event-model-review <domain> migrate` brings an older region to the current notation element by element, keeping ids and hand-made additions. A full rebuild only on request.
- **Screens from the frontend:** the scope check asks for the frontend repository path; the Story Board takes screens and button labels from it. An API endpoint is never a screen by itself (it is an action of the screen that calls it), views of one page are one screen, and without a frontend implied screens are placeholders. New rule **Endpoint as screen**.

## 0.21.1
- **Screen actions as pills:** each button or control on a wireframe is a cyan pill (`#99E9F2`) inside it, labelled with the action, instead of an "Actions:" text line. Identify Inputs links each pill to the command it sends; one that changes no state stays a pill with a question.
- New rule **Unlinked action** [WEM step 4]: an action that changes state but leads to no command.

## 0.21.0: from Dilger's Inverse Event Modeling
Taken from Martin Dilger's article and video *Inverse Event Modeling* (eventmodelers.ai, YouTube `kuXy-_uew8c`).
- **Workflow by workflow:** the first `inverse-event-modeling` run in a domain is a **survey** that lists the domain's workflows for the user to agree; later runs take one workflow (`/inverse-event-modeling <domain> [workflow] [step | all | drift]`). Workflows sit one after another on the timeline under a plain heading. The status strip has one row per workflow.
- **Watermark:** each extracted step records the commit it was built from (`+` when uncommitted changes were in scope), shown in the status strip and the report header.
- **Drift runs:** `drift` reads the code and spec changes since the watermarks, proposes model changes in business terms, and applies only those the user picks; where the workshop already agreed the model, each change is proposed both ways (update the model, or flag the code). Unattended drift runs apply nothing and leave `! Drift:` notes. Watermarks move to `HEAD` for the steps touched.
- **Running system in the Story Board:** the scope check asks for a running instance; the Story Board walks it read-only in the session's browser and uses screenshots as wireframes (or sketches drawn from them). Screens only in the code or only in the running system are drift.
- **Workshop:** sessions work one workflow at a time, and settle drift notes from drift runs as decisions.
- Glossary: **Workflow**, **Watermark**, **Drift run**.

## 0.20.0
- **Renamed** `event-model-from-code` to `inverse-event-modeling`, after Martin Dilger's name for building the Event Model from the code. Run it as `/inverse-event-modeling <domain> [step | all] [hints]`.

## 0.19.0: clean boards
Modeled on practitioners' boards (fraktalio order-demo blueprint and specification by example).
- Each region has three areas: **blueprint**, **specs**, **findings**, top to bottom.
- **Blueprint: names only.** Fields move into the specs (reverses 0.18.0 on the blueprint; the method's "name first, then detail" holds, with the detail in the specs). Wireframes are small sketches with a title and key fields. A drawn time axis.
- **Specs as specification by example:** one framed column per slice, *command side* or *query side*, with given / when / then stickies in the method's colors carrying fields and example values. Replaces the white Given/When/Then text cards.
- **Findings off the blueprint:** notes sit in a findings area below the specs, grouped by slice name.
- **Readability guidance** (labelled as practitioners', not the method): alternate command and view in the middle row, event under its command, view right after its event, repeat a view instead of a long arrow, lanes as tall as their contents, no empty lanes.
- **Compact legend:** the UI → Command → Event → View loop and ⚙, then one row of extension marks.
- The reviewer's readability check covers fields on blueprint cards, notes on the blueprint, long arrows and empty lanes.

## 0.18.1
- **Code names** in as-is extraction are now described as a deliberate deviation from the method's naming rule, with the reasons: the model records the system as it is, choosing a business name is a decision extraction doesn't make, and reruns and drift match by name. Naming notes propose a business name; they never decide.
- **Settling names** (workshop): a settled naming note renames the card to the business name, and the glossary records the code class it corresponds to, so later extraction runs use the business name.
- **Draft specs:** extracted Given/When/Then specs are drafts until reviewed with the user in the workshop, since the method writes specs collaboratively.

## 0.18.0
- Fields go on the cards themselves, under the name, as the method does ([CS]: name first, then detail and parameters; [WEM]: every field's origin and destination visible). Commands show their parameters, events their data, views their fields, wireframes what they show and take in. From Identify Inputs on; earlier steps may use name-only cards.
- Removed: the **Field list** extension mark (`Fields of <Name>:` cards) and the "cards carry names only" rule.
- `PATTERNS.md` gains a cited **Fields** section; the reviewer traces every field on every card.

## 0.17.2
- Extension marks no longer look like screens or processors: the `???` placeholder is grey (`#ADB5BD`), field lists are tan (`#E6CCB2`), status-strip steps are light-grey pills (`#DEE2E6`).
- New notation rule: a plain outlined box with no fill is reserved for screens and processors; every extension mark is filled in a color no method element uses.

## 0.17.1
- Legend laid out as a grid: two rows under their own headings, equal cells with names underneath, Swimlane and Slice drawn as small outlined samples rather than live containers, so nothing overlaps.
- Assumption notes are lavender (`#D0BFFF`, freed when drift tags were removed), so they no longer look like Given/When/Then cards.
- The notes area is explicitly below the lowest swimlane; the reviewer checks that and the legend layout.

## 0.17.0: by the book

The plugin now follows Event Modeling as its canon defines it: Adam Dymitruk's *Event Modeling: What is it?* on eventmodeling.org [WEM] and the eventmodeling.org cheat sheet [CS]. Dymitruk has no book of his own; Martin Dilger's *Understanding Eventsourcing* is a practitioner's book and isn't cited for rules. `reference/PATTERNS.md` cites the source of every method rule. Everything the skills add is labelled **Extension** and kept outside the model. Layout is judged for readability, not by formula.

### Corrected to match the canon
- **Translation** now goes through a view: source events → view → ⚙ → command → events, the view reading from one source system [CS]. Before: outside event → ⚙ → command, with no view.
- **Translation specs:** usually none of their own; translated values appear as command parameters [WEM]. Before: "Given an outside event, Then the command sent".
- **Wireframe swimlanes** may be for people *or systems* [WEM]. The rule *Outside system as a screen* contradicted this and is gone.
- **Repeated steps** are canon: a later workflow step using the same command or view is that step repeated [WEM]. The repeat machinery built on top of this (identical repeats, repeats for arrows, context copies) is gone.

### Removed: layout machinery
- `BOARD.md` **Flows**: several timelines per region, each in a flow frame. The canon has one timeline; alternative workflows only when core or important.
- `BOARD.md` **Ordering**: *Forward only*, *Neighbours only*, *Effect after cause*, *Slice at first use*, *Repeats for later links*, and the to-do-list arrow rule.
- `BOARD.md` **Placement**: column numbering, fixed lane order, the coordinate formula (240 per column, 200×80 cards, 120 per lane), *One column, one moment*, computed frames (lane bands, slice frames, flow frames, region frame), and the frame check.
- **Re-fit**, and regions stacked vertically with a fixed gap.
- `HTML-BOARD.md`: rows and columns, neighbours-only arrows.

### Removed: rules the method doesn't have
- **Events:** CRUD event, Grab-bag event, Kind-by-field, State, not fact, Copied command, Happy path only, Merged causes, Invented event (now the extension's *Gap*). *Technical event* is now *Not business language*; *No consumer* is now *No destination*.
- **Commands:** Named like an event, God command, Unproven error, Vague command.
- **Read models:** State-split view (now *Split step*), Arrows on a repeat, Class-named read model, Live call as building block.
- **Processors:** Unexplained trigger (now *Broken chain*), Class-named processor, Dispatcher as command (now an extraction mapping in step 4), Two levels for one trigger, Blind processor (covered by *Untraced field* and *Business logic in the processor*).
- **Translations and outside systems:** Outside system as a screen, Outside fact in our lane and Wired straight in (both now *Missing translation*), Unguarded inbound.
- **Other domains:** Provider-named lane. Name drift between regions and Detail on a lane copy are merged into the extension's *Same name across models*.
- **Timeline and slices:** Effect before cause (now *Implausible order*), God slice (now *Several state changes in one slice*), Crowded column, Trigger × outcome slicing (now *Split step*), Duplicated processor, Fan-out processor (now *More than one command per processor*), Uneven repeats, Trigger in a slice name, Context copy, Frame mismatch (now the tooling check *Unreadable board*), Orphan element (now *Broken chain*), Backward arrow, Invented role, Idle lane.
- **Specs:** Bundled spec, Out of order, Error as prose, Abstract spec, and one scenario per card. *Missing scenario* is now *Missing spec*. Also gone: error and idempotent-repeat scenarios as required forms, and a "proving event" for business errors.
- **Language:** Name collision (left to the glossary skill), Aggregate- or table-first thinking. *Name off the code* is now the extraction convention *Code name*.
- **Patterns:** to-do lists named after what they hold, "one processor per job", the live-call rule, the stored-state rule (now the extension's *Gap*), and the processor definition that includes command handlers (now an extraction mapping).
- **Workshop:** the failure-partner requirement in Brainstorming, and duplicate and out-of-order handling in Apply Conway's Law. The implementation language no longer sets names in the workshop: names are the domain's language.
- **Glossary:** Flow, Re-fit.

### Kept as a documented extension, outside the model
- **Problem, open question, assumption notes** in a notes area below the timeline: extraction must show drift and gaps without bending the model, and the workshop keeps decisions with the user.
- **`???` placeholder:** a missing event or command needs its moment in the story to be discussed. It's the only extension mark allowed on the timeline.
- **Field lists:** the completeness check needs fields written down.
- **Status strip:** extraction's review gate needs each step's state on the board.
- **Drift status** moved off the cards: it's in the report, plus a drift note when an element deviates. Drift tags are gone.
- **Code names** for the as-is model: an extraction convention, labelled as one.
- **Board tooling:** read the live board, containers hold their contents, nothing overlaps, claims in unattended runs.

### Several domains
Each domain is its own model, as the canon keeps models separate, drawn as its own region on the one project board. The reason for one board: you asked for one, and a translation's two ends stay in view so event names can be kept identical. Placement of regions is judged for readability.

## 0.16.1
- Frame check also verifies that the region frame holds every flow frame and the deepest notes and specs area.
- `event-model-review`: the loop, not the read-only reviewer, fixes a **Frame mismatch** by a re-fit from the live board, in one batch.
- Live board only: reviewers and fixes read the board at the start of each pass; any local copy lives in a fresh directory for that pass and is deleted after.
- Pass cap stated once (5); when it is reached, the last fixes are verified by a frame check and connectivity check on the live board, and the report says so.
- Unattended runs without a claim id skip the Whiteboard claim and note it once in the report.
- `event-model-from-code` records its plugin version in the report header and keeps the rules it started with if the plugin updates mid-run.
- Drift status: facts are matched by meaning; a name difference alone is a naming finding.
- Notes are moved or changed by element id, and the review checks that note by id.

## 0.16.0

### Frames are fitted when the board grows
- `BOARD.md` → Placement: frames are computed from the same element list as the cards: lane bands span the region's full inner width, slice frames the full timeline height, flow frames share y and height down to the end of the specs area, and the region frame holds them all.
- `BOARD.md` → Hygiene: every edit that adds or removes a column, lane or card in a lane ends with a re-fit of all the region's containers in the same batch.
- Frame check on the live board before a step is recorded and in every review; failures are fixed on the spot.
- New rule **Frame mismatch** (always fixable); the reviewer reads container geometry from the live board and runs the frame check.
- Extraction stages 2–7 include the re-fit and frame check in their completion criteria.

### Several domains on one project board
- Regions are stacked vertically, aligned left, in the order they were added, with a fixed gap; a re-fit shifts the regions below by the height change.
- The board is titled after the project, never a domain; a reused single-domain board is renamed.
- Another domain's event in a lane copy carries its name only; drift tags, field cards, scenarios and notes about it belong in the owning region. New rule **Detail on a lane copy**.
- Glossary: **Re-fit**; **Region** notes the stacking.

## 0.15.x
- 0.15.3: no context copies of events; flows start with their own trigger and build on earlier facts through read models.
- 0.15.2: a ⚙ sends exactly one command; one command per column; full-height slice frames.
- 0.15.1: one ⚙ per command a processor sends; a processor's decisions come from read models (**Blind processor**).
- 0.15.0: processors that fan out, flows, one ordering rule set, computed placement, connectivity check, role lanes from the glossary.

## 0.14.0
- Identical repeats, to-do lists named after what they hold, the reviewer's structural sweep.
