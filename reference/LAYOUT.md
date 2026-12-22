# Laying out a region: `layout.py`

Positions on a Whiteboard are computed by [`layout.py`](layout.py), never worked out by hand. You describe **what the model holds**; the script decides **where everything sits**. It adds no modeling rule: it draws the picture `BOARD.md` describes, the same way every time, so two runs of the same model give the same board and a review never argues about placement.

## Using it

Work in a fresh directory inside the working directory, one per run.

1. **Read the live board into files:** the whole `elements` collection, `board/meta`, and the saved model `event-models/<group id>` (`layout.py --group "<region>"` prints the id). Have the tool save each read to a file (`as_file: true` on `db_list` and `db_get`; `out_dir` on Claude Code's own tool), so nothing passes through the conversation. A new board: skip this.
2. **Get the model** as `model.json` (below): `layout.py --model <saved model file> > model.json`, or a new one. Only a region that has none saved is rebuilt from its elements.
3. **Check for hand edits:** run it unchanged first (step 5's command). Anything added, changed or removed is something a person did on the board: fold it into the model.
4. **Change the model** with this run's results.
5. **Run** `python3 <reference>/layout.py model.json --live <the files from step 1> --out ops`. Add `--html preview.html` to look at the layout before writing anything; with no Whiteboard, that page is the board (`HTML-BOARD.md`).
6. **Read the report** it prints (also `ops/report.json`): fix every **warning** in the model (each names a `CHECKLIST.md` rule) and run again; follow **budget** when it isn't `ok`.
7. **Write**, one call at a time, with a pause of two seconds after a large one:
   - with a tool that writes documents from files (`db_write_files`; `file_path` on Claude Code's own tool): each `ops/files-*.json` is one call's `files`, then each `ops/deletes-*.json` is one `db_write` call's `ops`;
   - otherwise each `ops/ops-*.json` is one `db_write` call's `ops`.

   They hold everything: the elements, the board's order and the saved model, each with the version it was read at (`ifVersion`). A tool may spell the fields differently (`collection` and `doc_id` for `path`, `if_version`): rename them, nothing else. A refused call wrote nothing, because someone changed the board since step 1: start again from there.

Reruns are incremental: an element the model still has keeps its id and gets only its changed fields; one the model dropped is removed; anything the script didn't draw (a person's note, the legend, the Landscape, another region) is never touched. Don't hand-place or move what the script drew: change the model and run again.

## The model

```jsonc
{
  "project": "My project",                 // names a new board: "Event model: <project>"
  "region": "AI Widget Builder",           // the domain's name
  "x": 0, "y": 0,                          // top-left corner of the region
  "lanes": {
    "roles": ["Community admin"],          // people (or systems) using screens, top to bottom
    "processors": "AI Widget Builder (system)",   // the lane processors sit in
    "events": ["AI Widget Builder (from code)"],  // our parts, top to bottom
    "external": ["GitHub", "Billing"]      // outside systems and other domains whose events we show
  },
  "workflows": [{
    "name": "Build a widget in conversation",
    "purpose": "An admin chats with the builder to create or refine a widget.",   // index row
    "status": "7 Elaborate Scenarios · extracted · 2026-12-08 · 41dfb47",         // index row; starts with the step's number
    "summary": "Starts: …\nProduces: …\nParts: …\nTalks to: …",                   // summary card
    "moments": [                           // the story, left to right
      { "slice": "Send a message", "status": "done", "command": "RecordTurn",
        "trigger": { "screen": "AI Widget Builder chat", "role": "Community admin",
                     "fields": ["messages", "widget summary"], "actions": ["Send", "Starter idea"] },
        "events": [ { "name": "ConversationStarted", "lane": "AI Widget Builder (from code)" },
                    { "name": "Reply cancelled", "lane": "AI Widget Builder (from code)", "placeholder": true } ] },
      { "slice": "Reopen the builder", "status": "done", "view": "ConversationHistory",
        "fed_by": ["ConversationStarted"],
        "reader": { "screen": "AI Widget Builder chat", "role": "Community admin" } },
      { "slice": "Stop on unpaid", "events": [ { "name": "SubscriptionLapsed", "lane": "Billing" } ] },
      { "slice": "Stop on unpaid", "status": "planned", "view": "ConversationsToStop", "fed_by": ["SubscriptionLapsed"] },
      { "slice": "Stop on unpaid", "command": "StopConversation",
        "trigger": { "processor": "Stop unpaid conversations", "reads": "ConversationsToStop" },
        "events": [ … ] }
    ]
  }],
  "specs": [ { "slice": "Send a message", "side": "command", "title": "First turn starts a conversation",
               "given": [], "when": [ { "kind": "command", "name": "RecordTurn", "fields": ["tenant_id: t-acme"] } ],
               "then": [ { "name": "ConversationStarted", "fields": ["conversation_id: c-7f3a"] } ] },
             { "slice": "Send a message", "side": "command", "title": "A message that is too long",
               "given": [], "when": [ … ], "then": [], "refused": "the message is over the limit" } ],
  "findings": [ { "slice": "Send a message", "kind": "problem", "text": "! Drift: …" } ]
}
```

- **A moment** is one step of the story: a `command` (with its `trigger` and the `events` it stores), a `view` (with the events that feed it and its `reader`), or `events` arriving from an `external` lane with no command of ours. It takes one column, or one per event.
- **A slice** is one pattern instance (`PATTERNS.md` → Slices). Neighbouring moments with the same `slice` name are one slice: for an automation or a translation, the outside event, the to-do list and the command. Its name stands over all of them, its `status` (`planned`, `in progress`, `done`) is given once, and its specs and findings spread under it.
- **The same slice again:** when the story returns to a command or view, list it again as a later moment under the same name. A repeated view shows only the feeding events recorded since its last appearance.
- **A trigger or reader** is a screen (`screen`, `role`, `fields`, `actions`, and `image` for a screenshot: `{"src": "_blob/<id>", "w": 1440, "h": 900}`, its upload's address and size), a processor (`processor`, and the view it `reads` as a trigger), an outside caller (`caller`, with its route in `fields`; it gets a lane of its own), or, when nobody is known to do it, a placeholder (`"placeholder": "Who records the payment?"`, with the `role` lane to show it in).
- **A processor** is drawn once, over the command it sends. One whose command goes to an outside system has no command here: make it the `reader` of its to-do list, with `"calls": "<system>"`. What that system answers comes back as an outside event.
- **`"placeholder": true`** on an event or on a view moment draws it as a grey `???` card (`BOARD.md` → Notation).
- **A command's `events` are one path,** in the order they happen. An outcome that happens only under a condition goes in the `then` of its own spec (a `???` one as `{"name": "??? Reply failed", "kind": "placeholder"}`), unless something reads it (`BOARD.md` → Blueprint).
- **A spec's items** have a `kind`: `event` (default), `command`, `view` or `placeholder`. `refused` says in business terms why a command can't succeed, in place of *no events*.
- **A finding** has a `kind` (`problem`, `question`, `assumption`, `accepted`) and the `slice` it concerns, or `on` with the name of the event, command, view or screen it is about; with neither it is about the whole domain. Add `workflow` to a finding or spec when two workflows have a slice of the same name.

**The first steps** use the same model with less in it. Until commands exist, a moment is just `events` (one each, no `slice`), a screen with the events it leads to (`trigger` and `events`), or a screen that shows something (`reader` alone); findings use `on`. The number at the start of `status` tells the script which step the workflow has reached, and so which rules apply yet.

**Only when asked:** `"timeline": "blocks"` draws a block per workflow (`BOARD.md` → The picture), and `"page": "p2"` puts the region on another page of the board (`BOARD.md` → Hygiene).

## What it draws

- **Time is the horizontal axis, for every card.** Each event has its own column, left to right in the order it is recorded; a command sits above the first of its events, with an arrow to each; a view sits after the last event before it.
- **Every text fits its card.** The page cuts off what doesn't fit, so cards are sized with the page's own font: a finding or spec card is as tall as its text, and the region's cards are as wide as its longest name needs. Write findings and fields in full; do not shorten them with `…`.
- **One timeline**, however long, unless the model says blocks; on a region of blocks, reference copies of another workflow's events appear where a view needs them. You never list them; they follow from the model.
- **Routes are straight lines the script draws itself.** A command has one line out, down into its first event, then a rail with an arrow down into each further event. A view has one rail on a level of its own: a line rises from each feeding event to the rail, and one arrow goes up into the view. Do not add `bends` or re-attach these arrows by hand.
- Triggers and readers stand above the time axis in their lanes; lanes and frames are sized to their contents, cut into segments where the page couldn't draw them whole; no empty lanes.
- It doesn't draw the board's title, header line, legend or Landscape: those are few and placed once, by hand. Nor does it draw tables as lanes under the events, which the method offers for systems that store only state (`PATTERNS.md` → Existing systems): name the table a step changes in the run's report.

## Checks it runs

**Warnings**, each to be fixed in the model before writing: **No trigger**, **Broken chain**, **No to-do list**, **No source**, **Screen without view**, **Implausible order**, **Split step**, **Several state changes in one slice**, two slices under one name, a finding or spec that names something the model doesn't have (it would not be drawn), and an **overlap** with what else is on the page (give the region a free place with `x` and `y`). Checks that need commands wait until the workflow reaches Identify Inputs, those that need views until Identify Outputs.

**Observations** are facts for the reviewer and `event-model-smells` to look into, never errors: an event stored by several commands and one nothing reads (outcomes that only scenarios show included), a view read in several slices, alternative outcomes drawn as columns, commands and views with no scenario yet, and scenarios given an event the region never records.

**Budget** compares the board's element count with what a Whiteboard holds (`BOARD.md` → Hygiene).

`layout.py model.json --report` prints these for a model and writes nothing: for a review, or for the smells.

## Example and tests

[`examples/order-demo/`](../examples/order-demo/) holds a complete model (the Order domain of fraktalio's `order-demo`) and the page the script makes from it. `python3 tests/test_layout.py` runs the script's tests.
