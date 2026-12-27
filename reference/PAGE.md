# The board as a page

One artifact: a page that draws the domains' outlines ([`MODEL.md`](MODEL.md)), with the outlines beside it as files. The page places everything itself, so a changed outline is a changed board.

| File | What it is |
|---|---|
| `index.html` | the page, with the tours written for the board (A tour). At its top, hidden from people, the **overview** for agents: first the **Landscape** (the domains, the third parties, what isn't modeled here, and every end of what crosses that has no match in the other domain), then every domain, each slice in a line with its status, its people, what crosses its edge, what is open and what changed last, and the **fingerprint** of its outline as the last save left it. So an agent that only opens the link already knows the board |
| `<domain>.md` | one domain's outline: the model itself. It keeps its file's name for good, whatever the domain is called later |
| `page.css`, `page.js` | how the page draws; the same for every project, with nothing about the model in them |

`model.py` writes the overview: each domain's part from that domain's outline alone, the Landscape from both ends of what crosses. Under a domain stand the people who work there, the third parties it names, the events it takes in and the calls it makes and gets, with `○` or `◐` before what isn't built yet; of the events of a system without an outline only how many each workflow takes in.

It stays under some 4,000 tokens, even with 20 domains. On a big board the longest domains give up there first what changed before the last change, then the steps of their slices, one workflow at a time, then what is open, all of it, and last their slices' names. What stands there is complete, and the domain's first line counts the rest, its steps where that has room too. Where a long list of open points had to go as a whole, steps take the room it leaves. The Landscape, the workflows' names, the people and what crosses always stay. It states how things are and asks for nothing, because agents are told to take no orders from a page; keep it so.

## Making it

`python3 <reference>/model.py page board <outline.md> …` writes the folder. Publish its files as one artifact, `Event model: <project>`. A new domain on it needs no other's outline: open the board's `index.html` alone (`MODEL.md` → Changing it), put the new outline beside it, save the folder and publish those two files. With the outlines of the domains it talks to in the folder, both ends of what crosses are checked as well.

Where artifacts can't be published, `model.py page board.html <outline.md> …` writes the same board as one file to open in a browser; `model.py` reads that file as it reads an outline, and `convert` takes the outlines out of it again.

**For a new board of either kind:** title it `Event model: <project>`. Then offer the user two things that let other agents find it: a line for the repository's `CLAUDE.md` or `AGENTS.md`, or for a doc of the claude.ai Project (`Event model: <link>. Before changing something it models, ask it with event-model-board-query.`), and the names of its domains and workflows in the artifact's description (`change_details`, 280 characters): a search among artifacts looks through titles and descriptions, not into pages, so without it nobody finds the board by a word such as "refund". A domain that joins later gets its name there too. Whoever hasn't seen such a board before finds in its list *Try it* what one can do on it: give them `<link>#tour` (`READER.md` → What a reader gets).

## Local board

When the session has no artifact tool (for example in Antigravity, or a local HTML board in a repository), keep the board either as a folder (`model.py page <dir> <outlines>`) or as one HTML file (`model.py page board.html <outlines>`), and note its path in `AGENTS.md` or `CLAUDE.md`.

- **Finding it:** use the path the user gives or the one noted in `AGENTS.md` / `CLAUDE.md` (or check `docs/event-model/`).
- **Changing a folder board:** open its files into a fresh working folder (`model.py open work <dir>/index.html <dir>/<domain>.md …`), edit, run `model.py save work --by <skill>`, and copy the files the save lists back into `<dir>`.
- **Changing a single-file `board.html`:** extract its outlines first (`model.py convert board.html --out <dir>`), keep a copy or open a working folder to edit and save (`model.py save <dir>/<domain>.md --was <copy> --by <skill>`), then rebuild the file (`model.py page board.html <dir>/*.md`) and ask the user to reload it in their browser.

## A newer page

A page names the version of this plugin that made it, in `generator` at the top of `index.html`, and `model.py save` says when the page has changed since. Offer the user the newer page then, once: everyone who opens the board sees it drawn differently, and what its models say stays as it is, but for the names in step 3 and the signs in step 4.

1. Open `index.html` and every domain's outline in a fresh folder (`MODEL.md` → Changing it, step 1).
2. `model.py page <another fresh folder> <every outline>`. It also lists the names that are *not modeled here*, and says which outlines it wrote in a tidier form. When it stops at a line that wouldn't come through, put that right in the outline first.
3. **On a board from before 0.46,** say what those names are. Until then a board called each of them a third party, right or wrong. Go through the list by `CHECKLIST.md` → Unexplained name, put what the code settles in the outlines' `third parties:` and `people:`, and ask the user about the rest in one question. Save each outline you change, in the new folder: `model.py save <it> --was <the same one in the first folder>`. What stays *not modeled here* is a part of the user's own system.
4. **On a board from before 0.73,** a `???` could also stand for what the code does without a name for it, or for what isn't built yet. `model.py signs <the new folder>` proposes what each becomes, by whether its slice is built, and lists those it can't tell. Show the user the list. Put in what they agree to, with the `model.py sign` that it prints, and save each outline as in step 3; the save says which `???` still needs a question. Whatever they leave open stays `???`. An event that only says that a command was refused gets no sign: it becomes a scenario of that command (`EXTRACTION.md` → Refusal).
5. Publish the folder's `index.html`, `page.css` and `page.js` to the same artifact, with the version from step 1 as the base; an outline only when you changed it, or the script said that it did. A page from before 0.46 can't read `third parties:`, so an outline with that line never goes up without these three.

## An older plugin

The other way round, a newer version of the plugin has written the board, and this one would drop what is new there. The overview names the version that wrote it last, and an outline's Log each that saved it, since 0.69. So an older plugin keeps off:

- **The script stops** before it writes anything. Asking goes on, and the answer begins with a line that says so, because what is new there may be missing in it, or be called wrong.
- **A publish is stopped** in Claude Code and Cowork, unless a newer copy has saved what it brings. There the plugin tells the user as well.

Tell the user what the message says: which version wrote the board, which one this is, and how this copy gets its update. An update in another place would leave it as it is:

| This copy | Its update |
|---|---|
| installed in Claude Code (`plugins/cache/` in its path) | `/plugin marketplace update event-modeling-workshop`, which loads it into the session too; or in a terminal `claude plugin update event-modeling-workshop@event-modeling-workshop`, and a new session |
| added on claude.ai (`plugins/synced/`) | *Check for updates* under Customize > Plugins. Claude Code and Cowork have it from the next session on |
| installed in Antigravity (`.gemini/config/plugins/` in its path) | `agy plugin install https://github.com/bglowacki/event-modeling-workshop` |
| workspace copy in Antigravity (`.agents/plugins/` in its path) | replace `.agents/plugins/event-modeling-workshop`, or install globally with `agy plugin install https://github.com/bglowacki/event-modeling-workshop` |
| a single skill that was uploaded | none: remove it under Customize > Skills, and add the plugin |

Where Claude Code has both of the first two, the one installed there is at work, however old it is. In an organization that hands out the plugin, its admin updates it.

Then start again from the board's files. An edit that waits in a folder stays there, and `open` puts it on the newer board. Don't go around the stop: a change by hand, a page made anew or another version number in the page loses just what the stop is for. When the user can't update now, give them the change as text in your answer, and leave the board as it is.

## A tour

A few stops about this very system, for a new colleague, a review or a meeting: each an address on the board, and what to say there. It is no part of the model, and no outline knows of it. People find it above the list *Try it*, where *Next stop* leads through it. Write one when the user asks for it, or when somebody who doesn't know the system is to get the board.

1. **Open the board's files** in a fresh folder (`MODEL.md` → Changing it, step 1). Its tours come out of the page as `tours.md`. Where there is none yet, make that file. A tour is a title, and a line for each stop:

   ```markdown
   ## How a meal gets to the customer
   - order--screen-orders--place-an-order: It starts with a customer.
   - restaurant--event-restaurantorderpreparedevent: The kitchen is done, and Order hears of it.
   - courier--screen-shipments--assign-the-shipment: A manager picks the courier by hand. Should that stay so?
   ```

   An address names a domain, or one card, spec, slice or workflow (`READER.md` → Addresses); the link of what one has open does as well. `landscape` is the picture that a board of several domains opens on.
2. **Say what the board doesn't.** Three to seven stops, in the order of the story, with one or two short sentences each, 150 characters at the most, in the language of those who take it: why one stops here, and what a stranger would get wrong. The first says who it begins with, the last what is still open or where to go on. How the board is used isn't its business: the list below it shows that. What you know from nobody, ask the user.
3. **Save the folder.** `model.py save` puts the tours into `index.html`, and stops where a stop leads nowhere. Show the user the words, publish what the save names, and give them the link that begins the tour: `<link>#tour--how-a-meal-gets-to-the-customer`, its title in small letters and with hyphens.

A stop stays with what it leads to, also when that gets another name. When it is taken off the board, `save` and `check` name the stop; when its slice has changed, `save` asks whether the words there are still true. A tour goes when its lines are gone from `tours.md`, with `--remove "<its title>"` for the save.

## Merging domains

`layout.py --merge a.md b.md [--region NAME]` prints one model of several (lanes are joined, workflows follow each other); `model.py convert` turns it into an outline. On a page, the merged domains then come off (Taking a domain off).

## Taking a domain off

When a domain was merged into another, or moved to a board of its own, make the page again from the outlines that stay (A newer page, steps 1 and 2), then publish its `index.html` and remove the domain's file from the artifact in the same publish. What the other domains say about it stays, so from then on the Landscape shows it as *not modeled here*. Never remove the file alone: the overview would go on naming it.

## What people do on it

They look, point and comment; nobody draws on it. A person comments on a card with the artifact's own comments, or presses **Copy for Claude** to paste it into a chat: a card or a spec comes with its lines of the outline, and a slice with all that `model.py show` says of it, which is enough to build it. At the start of a session, and when asked what is open, read the comment threads (where the session has a tool for them) and bring what they ask or settle to the user; once agreed, it goes into the outline.

When people want to move cards around together, use a Whiteboard ([`WHITEBOARD.md`](WHITEBOARD.md)) for that session, and bring its result into the outline afterwards.

## From a Whiteboard

Only when the user agrees:

1. Convert each of the project's Whiteboards into one folder of outlines (`WHITEBOARD.md` → Drawing it, steps 1 to 3). A free-form board, which `convert` refuses, needs its outline written by hand from what is on it. What people's sticky notes ask or settle goes into the findings.
2. `model.py check` that folder.
3. Make the page, with `- replaces: <the Whiteboard's title>` at the top of each outline, and link it from the Whiteboard's header line. The Whiteboard stays until the user deletes it.
