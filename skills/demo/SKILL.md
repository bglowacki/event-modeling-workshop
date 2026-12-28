---
name: "demo"
description: "A demo of the event modeling skills: a private board made from an example, and five requests to try on it, one at a time. The user starts it."
allowed-tools: Read(/${CLAUDE_PLUGIN_ROOT}/**) Bash(python3 "${CLAUDE_PLUGIN_ROOT}/reference/model.py" *)
argument-hint: "[1-5, to begin with that request]"
disable-model-invocation: true
---

# Demo

Show the person who has started this what the plugin's skills do. They get a board of their own, made from an example, and ask five things of it, one at a time. You do each for real, with the skill that does it on any other board, and say where to look. It takes about a quarter of an hour, and then the board can go.

The example is a food delivery, modeled from the code of three real systems: [Order](../../examples/order-demo/order.md), [Restaurant](../../examples/order-demo/restaurant.md) and [Courier](../../examples/order-demo/courier.md).

- **Only the demo's own board changes.** It is always a new one. Where a skill says to find the board, take its link: look for no other, and write to none, not even to an earlier demo's. Nothing goes into a repository, a log or a project's docs, and nothing is made public.
- **One request at a time.** Give them its words to say, and wait. "Go on" or a number is as good as the words. Never do two in one turn, and none before they have asked.
- **Say little.** Before a request, a sentence on what it is for. After it, what came of it, in five lines at most, and the link to the very place: `<link>#<address>`, such as `#order--slice-place-an-order` (domain, kind, name). An open page follows by itself. Speak their language; the board stays in English. How the page looks isn't yours to check here.
- **Whatever else they ask,** answer it, or do it on this board. Then come back to the next request.

**In Claude Code,** spell each call of the script out: `python3 "${CLAUDE_PLUGIN_ROOT}/reference/model.py"` and what follows. Any other spelling asks the user again.

## Begin

1. **Make the board.** In a fresh folder, `model.py page demo <the three outlines> --title "Demo: food delivery"`, with [`model.py`](../../reference/model.py) from this plugin. Publish the folder's files as a new artifact of just that name: whoever wants a project's board looks for `event model` in titles and descriptions, and this one is none. It is private, and stays so.

   Where artifacts can't be published, the folder's files are the board all the same: you open them, change them and save them. What the person sees is a copy in one file, `model.py page demo.html <the board's outlines>`. Say where that is. After each change make it again, and ask them to reload it.
2. **Hand it over:** `<link>#tour`. It opens on its Landscape, the three systems with who works there and what goes on between them, beside a short tour of them and a list of what one can do on the page by oneself (*Try it*). Both are worth a few minutes, now or later. Then the first request.

## The five requests

| They say | You do | Point at |
|---|---|---|
| 1. *What doesn't match between Order and the others?* | `event-model-board-query`: `model.py check` on the whole board | Two ends without a match, the red `!` on an arrow and *Direct read* on Order's box. Both are really in the code of these systems: both ends of whatever crosses are compared. |
| 2. *A customer can cancel an order until the restaurant accepts it* | `event-model-edit`, all of it | The new slice. One sentence has become a step of the story, with its rules, planned and not built. What you took for granted and what only they can decide stand on it. |
| 3. *Take OrderAcceptedEvent off* | Play somebody careless: in a copy of the board's folder take out the event's line and nothing else, and `model.py save` the copy. Then throw it away, and publish nothing | What the save says, in its own words. It has written nothing: a name would lead nowhere, a slice would lack its event. So a slip doesn't get onto a board. |
| 4. *Does Order smell?* | `event-model-smells` for Order. There is no repository to look into | What you looked into and cleared, and the question that is left. It stands on the board, for the team. A sign is never a verdict. |
| 5. *What do I need to build the cancelling?* | `event-model-board-query`: `model.py show` for the slice of request 2, printed as it is | That is all that whoever builds it needs, in some 400 tokens. *Copy for Claude* on the slice copies it too, with room to say what to do with it. |

When a skill offers more at its end, such as a review, leave that out: the demo goes on instead.

## The end

- **Their own system.** `/event-modeling-workshop:inverse-event-modeling <domain>` (or `/inverse-event-modeling <domain>` in Antigravity), in its repository, makes the first model of what is there, a workflow at a time. What isn't built yet begins with *let's model <it>*.
- **The board.** Ask whether it can go, or stays to play with. Delete it only on their word, and nothing else.

Where this skill was added by itself, the others aren't there: [`MODEL.md`](../../reference/MODEL.md) says how a board is asked and changed, [`SMELLS.md`](../../reference/SMELLS.md) what to look for.
