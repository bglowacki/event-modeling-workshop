# The board as a page

One artifact: a page that draws the domains' outlines ([`MODEL.md`](MODEL.md)), with the outlines beside it as files. The page places everything itself, so a changed outline is a changed board.

| File | What it is |
|---|---|
| `board.md` | the index: every domain with its slices and their status, and what crosses its edge (the Landscape). `model.py` writes it, each domain's lines from that domain's outline alone |
| `<domain>.md` | one domain's outline: the model itself. It keeps its file's name for good, whatever the domain is called later |
| `index.html`, `page.css`, `page.js` | the page, the same for every project |

## Making it

`python3 <reference>/model.py page board <outline.md> …` writes the folder. Publish its files as one artifact, `Event model: <project>`. A new domain on it needs no other's outline: save the new one beside the board's `board.md` (`MODEL.md` → Changing it) and publish those two files. To give a board the page of a newer plugin, run the command again with every domain's outline and publish what changed to the same artifact.

Where artifacts can't be published, `model.py page board.html <outline.md> …` writes the same board as one file to open in a browser; the outlines then stay with the user.

## Changing it

1. Read `board.md` from the artifact's files, and note the version it came with; save it and the domain's outline to disk, side by side and under their own names (a tool may name its copies differently).
2. Change the outline and save it (`MODEL.md` → Changing it).
3. Publish only the outline and `board.md` to the same artifact, keeping its other files, with the version you read as the base: a refusal means someone changed the board since. Open pages show the new version by themselves.

A session without Python can edit the outline in the artifact directly (a text edit on that file's path) and leave `board.md` to the next save. Where a read can't write files (a board that someone else has edited too, for some tools), write the outline to disk from the answer; it is short.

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
