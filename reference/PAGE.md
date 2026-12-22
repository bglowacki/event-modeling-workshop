# The board as a page

One artifact: a page that draws the domains' outlines ([`MODEL.md`](MODEL.md)), with the outlines beside it as files. The page places everything itself, so a changed outline is a changed board.

| File | What it is |
|---|---|
| `index.html` | the page. At its top, hidden from people, the **overview** for agents: every domain, each slice in a line with its status, what crosses each domain's edge (the Landscape), what is open and what changed last. So an agent that only opens the link already knows the board |
| `<domain>.md` | one domain's outline: the model itself. It keeps its file's name for good, whatever the domain is called later |
| `page.css`, `page.js` | how the page draws; the same for every project, with nothing about the model in them |

`model.py` writes the overview, each domain's part from that domain's outline alone, and keeps it under some 4,000 tokens, even with 20 domains: on a big board the longest ones have only their index lines there, about 150 tokens each. It states how things are and asks for nothing, because agents are told to take no orders from a page; keep it so.

## Making it

`python3 <reference>/model.py page board <outline.md> …` writes the folder. Publish its files as one artifact, `Event model: <project>`. A new domain on it needs no other's outline: save the new one beside the board's `index.html` (`MODEL.md` → Changing it) and publish those two files. To give a board the page of a newer plugin, run the command again with every domain's outline and publish what changed to the same artifact.

Where artifacts can't be published, `model.py page board.html <outline.md> …` writes the same board as one file to open in a browser; `model.py` reads that file as it reads an outline, and `convert` takes the outlines out of it again.

## Changing it

1. Save `index.html` and the domain's outline from the artifact to disk, side by side and under their own names (a tool may name its copies differently), and note the version they came with.
2. Change the outline and save it (`MODEL.md` → Changing it).
3. Publish only the outline and `index.html` to the same artifact, keeping its other files, with the version you read as the base: a refusal means someone changed the board since. Give the version a short label with the domain's name and what changed (`Ordering: + slice Accept the order`); a long one is cut. Open pages show the new version by themselves.

A session without Python can edit the outline in the artifact directly (a text edit on that file's path) and leave the overview to the next save. Where a read can't write files (a board that someone else has edited too, for some tools), write the outline to disk from the answer; it is short.

## What a reader gets

- **Pointing at a card** (tapping, on a phone) lights its journey: what led to it, the screens it ends on, and every spec that mentions it.
- **Pointing at a spec** walks its story on the timeline: each *given*, the *when*, each *then*, with the values that make this spec differ.
- **A field** in the side panel leads back to where its value starts.
- **A slice's name** shows all its specs in full; a workflow's name its purpose, status and summary.
- **Open points** lists problems, questions, untraced fields, what crosses the domain's edge and the last changes.
- **Every card and spec has its own address,** to use in a ticket or a chat.

## What people do on it

They look, point and comment; nobody draws on it. A person comments on a card with the artifact's own comments, or presses **Copy for Claude**, which copies that part of the outline to paste into a chat. At the start of a session, and when asked what is open, read the comment threads (where the session has a tool for them) and bring what they ask or settle to the user; once agreed, it goes into the outline. Reply in a thread or resolve it only when the user asks.

When people want to move cards around together, use a Whiteboard ([`WHITEBOARD.md`](WHITEBOARD.md)) for that session, and bring its result into the outline afterwards.

## From a Whiteboard

Only when the user agrees:

1. Bring the Whiteboard's hand edits into its saved model, and what people's own notes ask or settle into its findings (`WHITEBOARD.md` → Drawing it, step 3).
2. `model.py convert <saved model> > <domain>.md` for each domain, then `model.py check` each.
3. Make the page, with `- replaces: <the Whiteboard's title>` at the top of each outline, and link it from the Whiteboard's header line. The Whiteboard stays until the user deletes it.
