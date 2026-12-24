# The board as a page

One artifact: a page that draws the domains' outlines ([`MODEL.md`](MODEL.md)), with the outlines beside it as files. The page places everything itself, so a changed outline is a changed board.

| File | What it is |
|---|---|
| `index.html` | the page. At its top, hidden from people, the **overview** for agents: first the **Landscape** (the domains, the third parties, what isn't modeled here, and every end of what crosses that has no match in the other domain), then every domain, each slice in a line with its status, its people, what crosses its edge, what is open and what changed last, and the **fingerprint** of its outline as the last save left it. So an agent that only opens the link already knows the board |
| `<domain>.md` | one domain's outline: the model itself. It keeps its file's name for good, whatever the domain is called later |
| `page.css`, `page.js` | how the page draws; the same for every project, with nothing about the model in them |

`model.py` writes the overview: each domain's part from that domain's outline alone, the Landscape from both ends of what crosses. Under a domain stand the people who work there, the third parties it names, the events it takes in and the calls it makes and gets, with `○` or `◐` before what isn't built yet; of the events of a system without an outline only how many each workflow takes in.

It stays under some 4,000 tokens, even with 20 domains. On a big board the longest domains lose their slices' steps there first, then their slices' names; the Landscape, the workflows' names, the people and what crosses always stay. It states how things are and asks for nothing, because agents are told to take no orders from a page; keep it so.

## Making it

`python3 <reference>/model.py page board <outline.md> …` writes the folder. Publish its files as one artifact, `Event model: <project>`. A new domain on it needs no other's outline: open the board's `index.html` alone (Changing it), put the new outline beside it, save the folder and publish those two files. With the outlines of the domains it talks to in the folder, both ends of what crosses are checked as well.

Where artifacts can't be published, `model.py page board.html <outline.md> …` writes the same board as one file to open in a browser; `model.py` reads that file as it reads an outline, and `convert` takes the outlines out of it again.

## Changing it

1. **Get the files** from the artifact: `index.html`, the domain's outline and those of the domains it talks to, with a read that saves them, and note the version they came with. Then `model.py open <a fresh folder> <the files> --version <that version>`. A tool may call its copies what it likes: `open` gives each its own name, and keeps in the folder how they came. Where a read can't save files (a board that someone else has edited too, for some tools), write each to disk from the answer, whole and unchanged (the tag around the text may stay), and open those: `open` says when an outline didn't come through.
2. **Change the outlines there and save the folder** (`MODEL.md` → Changing it).
3. **Publish what the save lists,** all of it and nothing else, in one call to the same artifact, keeping its other files. The save names the files and the version they go over. Give that a short label with the domain's name and what the request brought (`Ordering: + accept an order`); a long one is cut. Open pages show the new version by themselves, and whoever is on a card or a timeline stays on it.
4. **It went through:** `model.py open <the folder> --published <the new version>`, before anything else is changed there. Then the folder is ready for the next change.

   **It was refused:** somebody has changed the board since. Get the files again and `open` them into the same folder, with their version. Your edit is put on them, and what changed meanwhile is said. Read that, save, and publish; refused once more, do the same once more. Never send the files you have over a newer version: claude.ai compares only the number, so what the other one changed would be gone, and the board would look whole.

A session without Python can edit the outline in the artifact directly (a text edit on that file's path) and leave the overview to the next save. (Claude Code and Cowork stop that: `MODEL.md` → At the publish.) Nothing checks such an edit, and from then on the board says so to everyone who opens it, until a save has looked at it (`MODEL.md` → A change past the gate). So do it only when it can't wait, change one thing at a time, look for every other place that uses a name before you touch it, and tell the user.

## A newer page

A page names the version of this plugin that made it, in `generator` at the top of `index.html`, and `model.py save` says when the page has changed since. Offer the user the newer page then, once: everyone who opens the board sees it drawn differently, and what its models say stays as it is, but for the names in step 3.

1. Open `index.html` and every domain's outline in a fresh folder (Changing it, step 1).
2. `model.py page <another fresh folder> <every outline>`. It also lists the names that are *not modeled here*, and says which outlines it wrote in a tidier form. When it stops at a line that wouldn't come through, put that right in the outline first.
3. **On a board from before 0.46,** say what those names are. Until then a board called each of them a third party, right or wrong. Go through the list by `CHECKLIST.md` → Unexplained name, put what the code settles in the outlines' `third parties:` and `people:`, and ask the user about the rest in one question. Save each outline you change, in the new folder: `model.py save <it> --was <the same one in the first folder>`. What stays *not modeled here* is a part of the user's own system.
4. Publish the folder's `index.html`, `page.css` and `page.js` to the same artifact, with the version from step 1 as the base; an outline only when you changed it, or the script said that it did. A page from before 0.46 can't read `third parties:`, so an outline with that line never goes up without these three.

The other way round, the script stops: an older version of the plugin would drop what a newer one has put on the board, so there `save` and `page` change nothing and say so. Update the plugin; don't work around it.

## Taking a domain off

When a domain was merged into another, or moved to a board of its own, make the page again from the outlines that stay (A newer page, steps 1 and 2), then publish its `index.html` and remove the domain's file from the artifact in the same publish. What the other domains say about it stays, so from then on the Landscape shows it as *not modeled here*. Never remove the file alone: the overview would go on naming it.

## What a reader gets

- **A board of several domains opens on its Landscape** (`BOARD.md` → Landscape), also for someone who was on a card last time; only an address goes past it. It is laid out for a computer's screen, opens as large as fits the window, and is fitted again whenever its room changes, unless one has zoomed it by hand; a phone shows a part of a big one, to scroll and pinch. The button *open points* counts every open point of the board, each once; the panel says how many each domain has, and lists the ends without a match. A box says how many of the domain's slices aren't built yet. Pointing at it lights its arrows and says what the domain does; pointing at an arrow's count lists that arrow alone, and a row leads to its card. Pointing at a person's name lights every domain they work in and lists their screens there, by workflow, with the slices they use each for, and what they call without a screen; a row leads to the card. **Open timeline** goes into the domain, and so does a double click on the box; the button at the top left goes back out. A board of one domain opens on its timeline and has no Landscape.
- **Beside the board** stand the Contents, which list what is on it, and the panel, which says what one has picked. On a window of 1280 to 1729 px they share one column on the left, the Contents above and the panel below, so the board has about three quarters of the width; when one of the two is closed, the other has the whole height. On a wider window the Contents stand on the left and the panel on the right. On a smaller one the panel stands on the left, and on a phone at the bottom. What one sees of a timeline stays where it is while they come and go. A line under *Contents* or *open points* says that what the button opens is open; pressing it again closes that.
- **What a domain does** stands in the panel when one points at its box, and beside its timeline while nothing is lit: its workflows with their purpose, the slices that aren't built yet, and how much is open. Then comes what *goes out* and what *comes in*, by neighbour and workflow, with the slice at both ends; and last the outcomes that only specs tell, the values that start inside the system, the last changes and **Copy the whole model**.
- **A timeline opens at its start, with nothing lit,** from its box and by the domain's name in the header, and the panel says what the domain does.
- **The names of the workflows and slices stay at the top** while the board scrolls down to the findings and specs. Sideways they slide along until their workflow or slice ends, and the names of the lanes all the way. So over every card in view one can read which slice it belongs to. Only in a window so low that they would take a third of it, such as a phone's on its side, do they scroll away with the board.
- **The board moves only when it has to.** Whatever leads to a card, be it a click, `→`, a row, the search or a link, brings it into view: sideways when it isn't, and down only when it doesn't fit from the board's top edge. A slice comes into view as a whole where there is room for it. With the mouse one can also drag the board by an empty part.
- **The search** finds whatever has a name, in every domain and from the Landscape too: domains, people, workflows, slices, cards, specs, fields and notes, also by a name from before. It takes the words in any order. A hit says what it is and in which domain and slice, and leads there. `/` goes to the search, `↓` and `↑` go through the hits.
- **The Contents,** a list beside the board, lead to everything without looking for it there: the *Workflows* with their slices, the *Journeys* by who starts them, each once and with the screens it ends on, and the *Specs* by slice. They cover every domain: a row opens its timeline and moves to its place. The row of what is shown is marked, also when someone clicks on the board or walks on with `←` and `→`, and on the Landscape the name of the domain whose box is picked. On a window of 1280 px or more the list stands there until someone closes it, and their browser remembers that; on a smaller one the button at the top left opens it over the panel or the board, until something is picked. A long list names only the workflows of a domain until its timeline is opened, or its name clicked.
- **Pointing at a card** (tapping, on a phone) lights its journey: what led to it, the screens it ends on, and every spec that mentions it. `←` and `→` walk through it, step by step. The panel says first what one needs to know: of an event **who stores it and who reads it**, here and in other domains, or that nobody does, and which commands only check it. Its fields, specs and journey come after that. An event that another domain takes in says so on its card (`→ Order`). Any other card at the domain's edge names the domain at the other end and leads there, or says what doesn't match.
- **A journey runs on through other domains,** wherever the Landscape has an arrow: an event into every domain that takes it in, a call to the command it leads to. `←` and `→` bring up the next domain's timeline by themselves. The walk finishes what one domain does before it goes on to the next, and ends where it does inside a domain: on the screens where people see the outcome or decide. *Details* lists it all, by domain. It doesn't cross an end without a match (a red `!`), nor go to a view that another domain reads directly; of a system without an outline it knows only the next event that comes back.
- **Where a call could lead to several commands,** no outline says which ⚙ sends which, so the walk offers each and goes on with the one picked. On the way back it offers each ⚙ that could have called.
- **Pointing at a spec** walks its story on the timeline: each *given*, the *when*, each *then*, with the values that make this spec differ.
- **A field** in the side panel leads back to where its value starts.
- **A slice's name** shows what is open on it, what it needs from other slices, with the fields, and who uses what is in it, as `model.py show` tells an agent; then all its specs in full, and its cards. A workflow's name shows its purpose, status and summary.
- **Open points** lists only what is open, each with its slice: what has no match in another domain, fields without a source, problems, questions and assumptions; and under them the slices that aren't built yet. A row leads to its place, and `‹` back to the list as it was, with that row marked. So one can go through them all.
- **The panel** keeps its title and its buttons in view while one scrolls. A row that leads somewhere ends in `›`. It follows the pointer where that comes to rest, and goes on saying what one has pointed at last, so that one gets to its buttons across the board; once something is picked, that comes back when the pointer moves on. Once closed, the panel stays closed until *open points* is pressed; pointing then only lights a journey, and a click still opens a card.
- **The zoom** goes from 20 to 160%, with `+` and `−` in the header (on a phone they lie over the board), two fingers, or Ctrl and the wheel. One set by hand stays, for the other timelines and for the next visit. **Fit** shows all of what is lit, or else the whole timeline. What it picks is for that timeline alone, and so is zooming in from there, until it's as large as before.
- **The slice map** is what Fit shows where the timeline would get too small to read (text under 11 px): all its slices in rows, in the order they happen, by workflow. Each has the names of its cards, how many specs it has, a dashed line and its status where it isn't built yet, and how much is open. What is lit on the timeline is lit there too, `←` and `→` walk through it, and pointing at a card lights its journey. A click on a slice, a card or a workflow brings it up on the timeline, at a size one can read. Fit again, or `+`, leads back to where one was. It has no lanes and no arrows, and it isn't Event Modeling: the timeline is the model. A timeline that is short enough stays as it is after Fit, and the names of its slices say what is open. It is laid out anew when its room changes; on a small window, or with very many slices, it scrolls down.
- **An outline that is missing or has a mistake** doesn't stop the others: the board is drawn without it, a line over it says which one and why, and the Landscape no longer claims that every end matches.
- **An outline that was changed without a save** is drawn as it is, with a line over the board that says so and *Unchecked* on its domain's box. *Doesn't add up* on a box means that something inside the domain names what isn't there; a tap leads to it.
- **Every card, spec, slice and workflow has its own address,** to use in a ticket or a chat, and it lasts (below).

## Addresses

What is open on the board stands in the page's URL: `#order--event-order-placed--place-an-order`. That is the domain, on a board of several; what it is (`event`, `command`, `view`, `screen`, `caller`, `processor`, `spec`, `slice` or `workflow`) and its name; and the slice it stands in, or its workflow until there are slices. When two alike stand there, the second has `--2`. A timeline with nothing lit has the domain's alone, `#order`, which leads to its start. On claude.ai, the artifact's own page shows it in the address bar and gives it with *Copy link*; beside a chat or in an app it may not.

- **It stays while the board changes:** when steps are added, moved or taken out around it, when a domain joins another or gets a new name, and when the thing itself or its slice does. The old name is kept in the outline's Log (`MODEL.md` → The outline), so the old address leads there, and a line over the board says what the thing is called now.
- **It says so when the thing is gone,** in the same place, and opens the slice where it stood.
- **Those from before 0.50 go on working.** They have no slice, and a number where there were several of a name: `#event-order-placed-2`.
- **To link to something yourself,** put the address together from the names, in small letters and with hyphens; the domain, the kind and the name are enough. A name in one word is one there too: `event-orderplaced` for `OrderPlaced`. `model.py show <file> "<address>"` tells what a link leads to.
- **Where no name fits exactly, the letters decide:** `event-order-placed` opens `OrderPlaced`, and a line over the board says that this is the nearest name. The link may have been made for something else that is gone.

What nobody wrote down can't be followed: a name that was changed on the board itself, without a save, or before 0.50. Add its line to the Log.

## What people do on it

They look, point and comment; nobody draws on it. A person comments on a card with the artifact's own comments, or presses **Copy for Claude** to paste it into a chat: a card or a spec comes with its lines of the outline, and a slice with all that `model.py show` says of it, which is enough to build it. At the start of a session, and when asked what is open, read the comment threads (where the session has a tool for them) and bring what they ask or settle to the user; once agreed, it goes into the outline. Reply in a thread or resolve it only when the user asks.

When people want to move cards around together, use a Whiteboard ([`WHITEBOARD.md`](WHITEBOARD.md)) for that session, and bring its result into the outline afterwards.

## From a Whiteboard

Only when the user agrees:

1. Convert each of the project's Whiteboards into one folder of outlines (`WHITEBOARD.md` → Drawing it, steps 1 to 3). A free-form board, which `convert` refuses, needs its outline written by hand from what is on it. What people's sticky notes ask or settle goes into the findings.
2. `model.py check` all the outlines together.
3. Make the page, with `- replaces: <the Whiteboard's title>` at the top of each outline, and link it from the Whiteboard's header line. The Whiteboard stays until the user deletes it.
