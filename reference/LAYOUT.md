# Laying out a region: `layout.py`

Positions on a Whiteboard are computed by [`layout.py`](layout.py), never worked out by hand. You describe **what the model holds**; the script decides **where everything sits**. It adds no modeling rule: it draws the picture `BOARD.md` describes, the same way every time, so two runs of the same model give the same board and a review never argues about placement.

## Using it

1. Read the region's elements from the live board into `live.json` (`{"<id>": {element}, …}`, every element on the board). A new board: skip `--live`.
2. Get the region's model as `model.json` (below), in a fresh directory: the saved one from the board (`db_get event-models/<group id>`, its `model` field; `BOARD.md` → Hygiene → The saved model) with this run's changes, or a new one. Only a region that has none saved is rebuilt from its elements.
3. Run `python3 <reference>/layout.py model.json --live live.json --out ops/`. Add `--html preview.html` to get the same layout as a page you can open and look at before writing anything; with no Whiteboard, that page is the board (`HTML-BOARD.md`).
4. Read `ops/report.json`: fix every **warning** in the model (each names a `CHECKLIST.md` rule) and run again; follow **budget** when it isn't `ok`.
5. Write `ops/ops-001.json`, `ops-002.json`… to the board in order, one batch each (at most 50 writes), then `board/meta` `order`: the ids already on the board that aren't this region's, followed by `ops/order.json`; then `ops/model-doc.json`: one `db_write` of its `data` at its `path`, which saves the model on the board for the next run.

Reruns are incremental: an element the model still has keeps its id and gets only its changed fields; one the model dropped is removed; anything the script didn't draw (a person's note, the legend, the Landscape, another region) is never touched. Don't hand-place or move what the script drew: change the model and run again.

## The model

```jsonc
{
  "region": "AI Widget Builder",          // the domain's name
  "timeline": "one",                       // optional: "one" or "blocks"; left out, one timeline up to 24 columns, blocks past that
  "x": 0, "y": 0,                          // top-left of the blueprint; leave room above for the status strip
  "lanes": {
    "roles": ["Community admin"],          // people (or systems) using screens, top to bottom
    "processors": "AI Widget Builder (system)",   // the lane processors sit in
    "events": ["AI Widget Builder (from code)"],  // our parts, top to bottom
    "external": ["Customer Communities"]   // other models and outside systems whose events we show
  },
  "workflows": [{
    "name": "Build a widget in conversation",
    "purpose": "An admin chats with the builder to create or refine a widget.",   // index row
    "status": "7 Scenarios · extracted · 2026-12-08 · 41dfb47",                   // index row
    "summary": "Starts: …\nProduces: …\nParts: …\nTalks to: …",                   // summary card
    "moments": [                           // the story, left to right: one moment, one column
      { "slice": "Send a message", "command": "RecordTurn",
        "trigger": { "screen": "AI Widget Builder chat", "role": "Community admin",
                     "fields": ["messages", "widget summary"], "actions": ["Send", "Starter idea"] },
        "events": [ { "name": "ConversationStarted", "lane": "AI Widget Builder (from code)" },
                    { "name": "Reply cancelled", "lane": "AI Widget Builder (from code)", "placeholder": true } ] },
      { "slice": "Reopen the builder", "view": "ConversationHistory",
        "fed_by": ["ConversationStarted", "MessageAdded"],
        "reader": { "screen": "AI Widget Builder chat", "role": "Community admin" } },
      { "slice": "Sync connectors", "command": "SyncFromRegistry",
        "trigger": { "processor": "Sync connectors from registry", "reads": "SourcesAwaitingSync" },
        "events": [ … ] },
      { "slice": "Repository enabled", "events": [ { "name": "RepoEnabledForTenant", "lane": "Source Control" } ] }
    ]
  }],
  "specs": [ { "slice": "Send a message", "side": "command", "title": "First turn starts a conversation",
               "given": [], "when": [ { "kind": "command", "name": "RecordTurn", "fields": ["tenant_id: t-acme"] } ],
               "then": [ { "name": "ConversationStarted", "fields": ["conversation_id: c-7f3a"] } ] } ],
  "findings": [ { "slice": "Send a message", "kind": "problem", "text": "! Drift: …" } ]   // add "workflow" to a spec or finding when two workflows have a slice of the same name
  //   // kind: problem | question | assumption | accepted; no slice: domain-wide
}
```

- **A moment** is one slice at one point of the story: a `command` (with its `trigger` and the `events` it stores), a `view` (with the events that feed it and its `reader`), or outside `events` arriving from an `external` lane with no command of ours.
- **A trigger or reader** is a screen (`screen`, `role`, a few `fields`, `actions`), a processor (`processor`, and for a trigger the view it `reads`), an outside caller (`caller`), or, when nobody is known to do it, a placeholder (`"placeholder": "Who records the payment?"`, with the `role` lane to show it in).
- **`"placeholder": true`** on an event or on a view moment draws it as a grey `???` card: something that happens or is kept with no name of its own in the code.
- **`"status"`** on a moment is the slice's state: `planned`, `in progress` or `done`. It shows under the slice's name, and the report counts slices per state.
- **The same slice again:** when the story returns to a command or view, list it again as a later moment (the method's repeated step). A repeated view shows only the feeding events recorded since its last appearance.
- A spec item's `kind` is `event` (default), `command` or `view`.

## What it draws

- **Time is the horizontal axis, for every card.** Each event has its own column, left to right in the order it is recorded; a command sits above the first of its events, with an arrow to each. List a command's `events` in the order they happen.
- A view sits after the last event before it.
- **Cards are sized to their text.** A finding is as tall as its text needs, a screen card as tall as its wrapped words plus its buttons, and a class name longer than 19 characters is set in the small size so it is not broken mid-word. Write findings in full in the model; do not shorten them with `…` to fit.
- Lane names sit in a gutter left of the first column, so no arrow runs over them.
- **One timeline or blocks.** Up to 24 columns the region's workflows are drawn on one time axis, each a stretch with its name above it; past that, each workflow is its own block. `report.timeline` says which and why; set `timeline` in the model only when the user asked for the other. On one timeline a view fed by an event of a later workflow is an **Implausible order**: put the workflows in the order the story goes.
- **A command's `events` are one path.** List the events one telling records, in order. An outcome that happens only under a condition goes in the `then` of its own spec (a `???` one as `{"name": "??? Reply failed", "kind": "placeholder"}`), unless something reads it (`BOARD.md` → Blueprint).
- **The script draws every route itself, as straight lines; nothing is left to the Whiteboard's own routing.** A command has one line out: straight down into its first event, then a rail under the command with a straight arrow down into each further event. A view has one rail on a level of its own: a short line rises from each feeding event to the rail, and one arrow goes from the rail up into the view. Rails are plain `stroke` lines and the drops are arrows that start at a point on the rail, so the board and the HTML preview show the same picture. Do not add `bends` or re-attach these arrows by hand.
- Triggers and readers above the time axis in their lanes; lanes and area frames sized to their contents, cut into segments where the page couldn't draw them whole; no empty lanes.
- **On a board of blocks,** each workflow is stacked under the region's title and workflow index: its heading and summary, its blueprint, then a band with its findings and a band with its specs, each note and spec under the slice it belongs to. On one timeline there is one blueprint, one findings band and one specs band for the region.
- **Reference copies:** when a view's `fed_by` names an event that another workflow records, the script draws that event under the view as an outlined copy marked `from <workflow>`. You never list them; they follow from the model.

It doesn't draw the board's title, header line, legend or Landscape: those are few and placed once, by hand.

## Example and tests

[`examples/order-demo/`](../examples/order-demo/) holds a complete model (the Order domain of fraktalio's `order-demo`) and the page the script makes from it. `python3 tests/test_layout.py` runs the script's tests against it.

## Checks it runs

`observations` in `report.json` are facts for `event-model-smells` to look into, never errors: an event stored by several commands, a view read in several slices.

Warnings in `report.json`, each to be fixed in the model before writing: **No trigger**, **Broken chain**, **No to-do list**, **No source**, **Implausible order** (a view fed by an event no earlier moment records, which is also how an arrow back in time shows up). `budget` reports the board's element count against the Whiteboard's 800. `observations` also lists a command's events that no scenario shows together: alternative outcomes drawn as columns.
