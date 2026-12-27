# The board as a Whiteboard

A Whiteboard artifact holding every domain's **region**, drawn by [`layout.py`](layout.py) from the same model as any board ([`MODEL.md`](MODEL.md)). Positions are never worked out by hand: you describe what the model holds, the script decides where everything sits, the same way every time, so two runs of one model give the same board and a review never argues about placement. Create the board from the Whiteboard type and follow the instructions it returns; draw the title, the header line and the legend under it.

## Drawing it

Work in a fresh directory inside the working directory, one per run.

1. **Read the live board into files:** the whole `elements` collection, `board/meta`, and `event-models`, which holds a saved model for each region. Have the tool save each read to a file (`as_file: true` on `db_list` and `db_get`; `out_dir` on Claude Code's own tool), so nothing passes through the conversation. A new board: skip this.
2. **Get the outlines:** `model.py convert <the files from step 1> --out <folder>` writes one for each region: from its saved model, or read back from its elements when it has none (drawn before 0.32.0). It ends with what the outlines lack: what people changed by hand on the board since the last run, their sticky notes, and whatever found no place. For a new region, write the outline.
3. **Take in what people did:** put each change `convert` names into the outline, because the next write draws the outline and nothing else. *Done when* every line it printed is in an outline or settled with the user.
4. **Change the outline** and save it (`MODEL.md` → Changing it: step 2, and *A Whiteboard* for the save). The script in the next step draws what it is given: only the save has a gate.
5. **Run** `python3 <reference>/layout.py <domain>.md --live <the files from step 1> --out ops`.
6. **Read the report** it prints (also `ops/report.json`): fix every **warning** in the outline and run again; follow **budget** when it isn't `ok`. `by_hand` names people's changes once more. `changed` also counts cards that this version of the script only places or sizes differently.
7. **Write**, one call at a time, with a pause of two seconds after a large one:
   - with a tool that writes documents from files (`db_write_files`; `file_path` on Claude Code's own tool): each `ops/files-*.json` is one call's `files`, then each `ops/deletes-*.json` is one `db_write` call's `ops`;
   - otherwise each `ops/ops-*.json` is one `db_write` call's `ops`.

   They hold everything: the elements, the board's order and the saved model, each with the version it was read at (`ifVersion`). A tool may spell the fields differently (`collection` and `doc_id` for `path`, `if_version`): rename them, nothing else. A refused call wrote nothing, because someone changed the board since step 1: start again from there.

Reruns are incremental: an element the model still has keeps its id and gets only its changed fields; one the model dropped is removed; anything the script didn't draw (a person's note, the legend, the Landscape, another region) is never touched. Don't hand-place or move what the script drew: change the model and run again.

## What it draws

- **Time is the horizontal axis, for every card.** Each event has its own column, left to right in the order it is recorded; a command sits above the first of its events, with an arrow to each; a view sits after the last event before it.
- **Every text fits its card.** The page cuts off what doesn't fit, so cards are sized with the page's own font: a finding or spec card is as tall as its text, and the region's cards are as wide as its longest name needs. Write findings and fields in full; do not shorten them with `…`.
- **One timeline**, however long, unless the model says blocks; on a region of blocks, reference copies of another workflow's events appear where a view needs them. You never list them; they follow from the model.
- **Routes are straight lines the script draws itself.** A command has one line out, down into its first event, then a rail with an arrow down into each further event. A view has one rail on a level of its own: a line rises from each feeding event to the rail, and one arrow goes up into the view. Do not add `bends` or re-attach these arrows by hand.
- Triggers and readers stand above the time axis in their lanes; lanes and frames are sized to their contents, cut into segments where the page couldn't draw them whole; no empty lanes.
- It doesn't draw the board's title, header line, legend or Landscape (What is placed by hand). Nor does it draw tables as lanes under the events, which the method offers for systems that store only state (`PATTERNS.md` → Existing systems): name the table a step changes in the run's report.

### A block per workflow

Extension, after EM-Studio boards that give each chapter its own group, only when the user asks for it (`- timeline: blocks` at the top of the outline): each workflow gets its own block with its own time axis, heading, summary card, findings and specs, stacked. Offer it when a region has become hard to read as one line. A region already drawn as blocks stays so until the user asks for one timeline; the script's report says which was drawn.

There, an event is recorded in one place: the slice whose command stores it (ideally one slice only; see `SMELLS.md` → One fact, several sources). When a view in another workflow is fed by it, that workflow shows a **reference copy**: the event's name in an orange outline with no fill, with `from <workflow>` under it, in its owner's lane, feeding the view. Reference copies are generated from the model by `layout.py`, so they can never differ from the event they point to; never draw or edit one by hand.

## What is placed by hand

The title, header line, legend and Landscape, once each, clear of the regions. Regions don't overlap (`layout.py` warns when one would cover something); where a new one goes is a matter of readability.

- **Header line,** under the title: the implementation language, and the title of any board it replaces.
- **Status strip,** above each region: one light-grey row per workflow: one pill with its name, purpose and owning parts, then one pill with its status. **Summary card:** a white card with the workflow's summary, beside its row, or, on a region of one workflow or of blocks, under the workflow's heading.
- **Landscape** (`PICTURE.md` → Landscape): one small region at the top of the project board, above every domain's, titled **Landscape**. One swimlane per domain and per outside system; inside each domain's lane, one empty frame per workflow, named after it; between the lanes, only the crossing events (orange cards under their owner's name, a placeholder as its `???` card), each with an arrow from the sending lane to the workflow that receives it through its translation. A domain that crosses to nothing still gets its lane and frames, and says so in one line (`No crossings found`). No commands, screens, views or specs. When a domain has a board of its own (after a split), that board's header line links here and draws none, and its lane stays. Whenever a workflow is extracted or a session settles its translations, its frames and crossing events are added or updated here.
- **Legend:** one small legend under the board's title, two rows, the second below the first, in a frame that holds both with a margin:
  - **Event Modeling:** the loop UI → Command → Event → View, with an arrow from View back to UI, plus `⚙` processor. Four stickies and a gear, drawn exactly as in the notation.
  - **Extension (not Event Modeling):** one sample each of problem, open question, assumption, `???` placeholder, `~` card, action pill and status strip (and reference copy, on a board that has any), side by side, each with its name underneath.

## How each mark is drawn

What the marks mean is in `PICTURE.md` → Notation; the script draws them, and this is what they are as elements:

| Mark | Whiteboard element |
|---|---|
| Trigger: screen | `shape`, `kind: "rect"`, `hollow: true`, `stroke: "ink"` |
| Trigger: outside caller | same |
| Command | `shape`, `kind: "rounded"`, `color: "#74C0FC"` |
| Event | `shape`, `kind: "rounded"`, `color: "#FFA94D"` |
| View | `shape`, `kind: "rounded"`, `color: "#8CE99A"` |
| Processor | `shape`, `kind: "rect"`, `hollow: true`, `stroke: "ink"`, text starting with `⚙` |
| Swimlane | `container` titled with that name |
| Slice | `text` heading and a grey `stroke` |
| Spec | `text` labels, stickies as the building blocks above with `size: "small"` |
| Screen action | `shape`, `kind: "pill"`, `color: "#99E9F2"`, `size: "small"` |
| Slice status | part of the slice's heading `text` |
| Reference copy | `shape`, `kind: "rounded"`, `hollow: true`, `stroke: "#FFA94D"`, `size: "small"` |
| Problem | `shape`, `kind: "rounded"`, `color: "#F783AC"`, `size: "small"`, `textAlign: "left"` |
| Open question | `shape`, `kind: "rounded"`, `color: "#FFE066"`, `size: "small"`, `textAlign: "left"` |
| Assumption | `shape`, `kind: "rounded"`, `color: "#D0BFFF"`, `size: "small"`, `textAlign: "left"` |
| Placeholder | as its kind above, text starting with `??? `, an automation's with `⚙ ??? `. Up to 0.71.0 it was grey (`#ADB5BD`); such a board reads as before |
| Built without a name | as its kind above, text starting with `~ `, an automation's with `⚙ ~ ` |
| Accepted smell | `shape`, `kind: "rounded"`, `color: "#DEE2E6"`, `size: "small"`, `textAlign: "left"` |
| Status strip | `shape`, `color: "#DEE2E6"`, `size: "small"` |
| Summary card | `shape`, `kind: "rect"`, `color: "#FFFFFF"`, `size: "small"`, `textAlign: "left"` |
| Part lane from code | `container` titled with that name |

## Reading it cheaply

Anything about the model's content or structure comes from the saved model: save `event-models/<group id>` to a file (`layout.py --group "<region>"` prints the id) and ask `model.py` (`MODEL.md` → Reading it cheaply). The board itself is needed only for what a person added or moved by hand. Never put the `elements` into the conversation (a region holds several hundred): save them to a file, or ask for what you need with `db_query` on `elements`. Filters name the element's own fields (`color`, `type`, `text`, `y`, `groups`), with no `data.` prefix, and several filters in one query must all match:

- **People's own sticky notes:** `where = [{"field":"type","op":"==","value":"note"}]`.
- **Notes, those added by hand included:** `[{"field":"color","op":"in","value":["#F783AC","#FFE066"]}]` for problems and open questions; add the other fills of `BOARD.md` → Findings for the rest. `#DEE2E6` is also the status strip's: keep only texts starting `Accepted:`.
- **One region:** every element the script drew carries its region's id in `groups`: add `{"field":"groups","op":"array-contains","value":"<id>"}`. A note with no group is a legend sample or was placed by hand; leave legend samples out.

**A free-form board** has no saved model, and `model.py convert` refuses it: it was drawn by hand, in a way of its own. All it has is the texts of its cards, so ask for one kind at a time by colour, and read them in the order of `x`. Where a person picked the colour, an event is `orange` or `peach`, a command `blue`, a view `green`, and screens are often `white`; the titles of the `container`s are its lanes. Say that the answer was read off the drawing, and offer to move the board to a page (`PAGE.md` → From a Whiteboard).

A filtered read is for answering and judging, never the basis for a write: `layout.py` needs every element, as a file.

## Hygiene

- **The saved model.** Every `layout.py` run writes the region's model to the board's own database, at `event-models/<group id>`, and the next run starts from it. When a newer version of the plugin saved that model, `convert` and `layout.py` stop (`PAGE.md` → An older plugin). If the board refuses the document, carry on and say so in the report: the region is then read back from its elements each time. An outline read back lacks what a Whiteboard never shows: `project:` and `language:`, fields that no spec uses, the fields of a screen that has a picture. A note about one card comes back on its slice.
- **Merging regions.** Draw the merged model (`PAGE.md` → Merging domains) with `--retire "<old region name>"` for each region that went into it, which removes that region's drawing, and delete its saved model.
- **Element budget:** a Whiteboard holds at most 3,000 elements, over all its pages. When a board passes 2,400, the next run proposes a split: a region onto its own board, `Event model: <project> · <domain>`, linked from the project board's header line.
- **Pages:** a big page is slow to move around long before the budget is reached. A region can move to a page of its own and stay on the one project board: make the page as the Whiteboard's instructions say, name it after the domain, and put its id in the outline's `page:`. A region a person moved to a page stays there. Splits and pages are made only with the user's agreement.
- **Snapshot before any rebuild or migration:** a board keeps no earlier versions, and a person's undo doesn't reach your edits. Save the full listing of `elements` and `board/meta` to a file and send it to the user before changing anything; they can also keep a copy with *Duplicate* in the menu on the board's title.
- A region drawn under older rules is brought up to date by a **migration** (`event-model-review <domain> migrate`): snapshot first, then change only what the current notation requires, keeping ids and anything a person added by hand. A full rebuild is offered only when the user asks.
- Unattended runs without a claim id skip the board's claim step and say so once in the report.
- After every edit to hand-placed elements, containers hold their contents and nothing overlaps.
- **Format facts,** for what you place by hand: `x`, `y` are an element's top-left corner; the page draws a container at most about 8,000 wide, so wider frames are cut into segments of at most 6,400; a container's title stands 28 above its box; a card shows only the lines that fit in 88% of its height, at 18.9 a line in the small size, and cuts off the rest.
- **Many marks, on purpose:** the Whiteboard's own guidance asks for at most four marks per board; an event model needs the notation above, which the user asked for, so the notation wins.

## Board tooling (extension)

- **Hand-placed layout:** on a Whiteboard, a region's elements not placed by `layout.py` (moved by hand, or drawn without it); fixed by running the script on the domain's outline. Fields on blueprint cards and notes on the blueprint are fixed the same way.
- **Unreadable board:** only for what a Whiteboard has placed by hand (title, legend, Landscape): overlaps, a container not holding its contents, arrows that can't be followed.
- **Hand-drawn copy:** another workflow's event drawn as a full event card, or a reference copy drawn or edited by hand; reference copies come only from `layout.py`.
- **Blocks unasked:** a region drawn as a block per workflow though the user didn't ask for it; the method tells one story on one timeline.

What a review looks at besides these: no marks or colors outside `PICTURE.md` → Notation; notes stand in the findings band under the slice they concern, never in the blueprint; each crossing event also appears in the Landscape, and every Landscape event of this domain exists here (a missing or stale one is *fixable*). A region whose elements don't carry the layout script's group or sit where it wouldn't put them is a hand-placed layout. Placement the script produced is never a violation: if it reads badly, say so once under *decision* as a note for the plugin's maintainer, not as something to move.
