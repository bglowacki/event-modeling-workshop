# The board as a page

One artifact: a page that draws the domains' outlines ([`MODEL.md`](MODEL.md)), with the outlines beside it as files. The page places everything itself, so a changed outline is a changed board.

| File | What it is |
|---|---|
| `index.html` | the page. At its top, hidden from people, the **overview** for agents: first the **Landscape** (the domains, the third parties, and every end of what crosses that has no match in the other domain), then every domain, each slice in a line with its status, its people, what crosses its edge, what is open and what changed last. So an agent that only opens the link already knows the board |
| `<domain>.md` | one domain's outline: the model itself. It keeps its file's name for good, whatever the domain is called later |
| `page.css`, `page.js` | how the page draws; the same for every project, with nothing about the model in them |

`model.py` writes the overview: each domain's part from that domain's outline alone, the Landscape from both ends of what crosses. Under a domain stand the people who have a screen there, the events it takes in and the calls it makes and gets, with `○` or `◐` before what isn't built yet; of a third party's events only how many each workflow takes in.

It stays under some 4,000 tokens, even with 20 domains. On a big board the longest domains lose their slices' steps there first, then their slices' names; the Landscape, the workflows' names, the people and what crosses always stay. It states how things are and asks for nothing, because agents are told to take no orders from a page; keep it so.

## Making it

`python3 <reference>/model.py page board <outline.md> …` writes the folder. Publish its files as one artifact, `Event model: <project>`. A new domain on it needs no other's outline: save the new one beside the board's `index.html` (`MODEL.md` → Changing it) and publish those two files. With the outlines of the domains it talks to beside it, both ends of what crosses are checked as well. To give a board the page of a newer plugin, run the command again with every domain's outline and publish what changed to the same artifact.

Where artifacts can't be published, `model.py page board.html <outline.md> …` writes the same board as one file to open in a browser; `model.py` reads that file as it reads an outline, and `convert` takes the outlines out of it again.

## Changing it

1. Save `index.html`, the domain's outline and those of the domains it talks to from the artifact to disk, side by side and under their own names (a tool may name its copies differently), and note the version they came with.
2. Change the outline and save it (`MODEL.md` → Changing it).
3. Publish only the outline and `index.html` to the same artifact, keeping its other files, with the version you read as the base: a refusal means someone changed the board since. Give the version a short label with the domain's name and what changed (`Ordering: + slice Accept the order`); a long one is cut. Open pages show the new version by themselves, and whoever is on a card stays on it.

A session without Python can edit the outline in the artifact directly (a text edit on that file's path) and leave the overview to the next save. Where a read can't write files (a board that someone else has edited too, for some tools), write the outline to disk from the answer; it is short.

## What a reader gets

- **A board of several domains opens on its Landscape** (`BOARD.md` → Landscape), also for someone who was on a card last time; only the address of a card or a spec goes past it. Pointing at a box lights its arrows and lists what crosses, by workflow, with the slice at both ends; pointing at an arrow's count lists that arrow alone, and a row leads to its card. Pointing at a person's name lights every domain they work in and lists their screens there, by workflow, with the slices they use each for; a row leads to the screen. **Open timeline** goes into the domain, the button at the top left goes back out. A board of one domain opens on its timeline and has no Landscape.
- **Pointing at a card** (tapping, on a phone) lights its journey: what led to it, the screens it ends on, and every spec that mentions it. `←` and `→` walk through it, step by step. A card at the domain's edge also names the domain at the other end and leads there, or says what doesn't match.
- **A journey runs on through other domains,** wherever the Landscape has an arrow: an event into every domain that takes it in, a call to the command it leads to. `←` and `→` bring up the next domain's timeline by themselves. The walk finishes what one domain does before it goes on to the next, and ends where it does inside a domain: on the screens where people see the outcome or decide. *Details* lists it all, by domain. It doesn't cross an end without a match (a red `!`), nor go to a view that another domain reads directly; of a third party it knows only the next event that comes back.
- **Where a call could lead to several commands,** no outline says which ⚙ sends which, so the walk offers each and goes on with the one picked. On the way back it offers each ⚙ that could have called.
- **Pointing at a spec** walks its story on the timeline: each *given*, the *when*, each *then*, with the values that make this spec differ.
- **A field** in the side panel leads back to where its value starts.
- **A slice's name** shows all its specs in full; a workflow's name its purpose, status and summary.
- **Open points** lists what has no match in another domain, problems, questions, untraced fields, what crosses the domain's edge and the last changes.
- **Every card and spec has its own address,** to use in a ticket or a chat.

## What people do on it

They look, point and comment; nobody draws on it. A person comments on a card with the artifact's own comments, or presses **Copy for Claude**, which copies that part of the outline to paste into a chat. At the start of a session, and when asked what is open, read the comment threads (where the session has a tool for them) and bring what they ask or settle to the user; once agreed, it goes into the outline. Reply in a thread or resolve it only when the user asks.

When people want to move cards around together, use a Whiteboard ([`WHITEBOARD.md`](WHITEBOARD.md)) for that session, and bring its result into the outline afterwards.

## From a Whiteboard

Only when the user agrees:

1. Convert each of the project's Whiteboards into one folder of outlines (`WHITEBOARD.md` → Drawing it, steps 1 to 3). What people's sticky notes ask or settle goes into the findings.
2. `model.py check` all the outlines together.
3. Make the page, with `- replaces: <the Whiteboard's title>` at the top of each outline, and link it from the Whiteboard's header line. The Whiteboard stays until the user deletes it.
