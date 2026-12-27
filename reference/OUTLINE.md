# The outline: how a model is written

One Markdown file holds one domain's model. How it is read cheaply, changed and checked is in [`MODEL.md`](MODEL.md).

```markdown
# Permits

- project: Town hall
- language: Python
- people: Resident, Clerk
- events: Permits, Payments
- outside: Register
- ? Can a permit move to another car?

## Get a permit
A resident asks for a parking permit and waits until the town grants it.

- status: 7 Elaborate Scenarios · reviewed · 2026-12-22 · 41dfb47

> Starts: a resident requests a permit.
> Produces: a granted permit.

### Request a permit [done]
- command Request permit {request_id: r-17, plate: AB 1234, address: Main St 1}
  - screen Parking (Resident): plate, address [Request permit]
  - event Permit requested {request_id: r-17, plate: AB 1234, address: Main St 1}
    - ! Gap: the fee isn't recorded with the request
- spec A resident requests a permit
  - when Request permit
  - then Permit requested
- spec Without a plate
  - when Request permit {-plate}
  - then refused: the plate is missing

### Grant the permit [planned]
- event Address confirmed (Register) {request_id: r-17}
- view Requests with a confirmed address
  - from Address confirmed
- command Grant permit {request_id: r-17}
  - processor Grant the permit reads Requests with a confirmed address
  - event Permit granted {request_id: r-17}

# Log
- 2026-12-22 17:40 event-modeling-workshop v0.69: + slice Grant the permit
- formerly Permit created → Permit requested
```

- **Headings:** `##` a workflow, with its purpose in a line, its `status` (it starts with the step's number) and its summary in `>` lines; `###` a slice, with `[planned]`, `[in progress]` or `[done]`; one planned by name alone is just its heading. From top to bottom is from left to right in time.
- **A list line at the margin starts a moment** of the story: a `command`, a `view`, or an outside system's `event`. What belongs to it is indented under it: under a command, who sends it and the events it stores; under a view, `from` and each event that feeds it, and who reads it. An automation or a translation is one slice: the outside event, the to-do list, the command. The list may have a slice of its own instead.
- **Who sends or reads:** `screen <name> (<lane>): field, field [Action] [Action]`, `caller <name>: POST /requests`, `processor <name> reads <view>`. What we ask a third party for is a command, sent by `processor <name> reads <view> calls <system>`. Another domain has the command itself, so here the processor stands under its to-do list: `processor <name> calls <domain>`. An answer that comes later is an outside event. A screenshot goes under its screen: `- image _blob/<id> 1440x900`.
- **Another domain, or a system without an outline here:** in `outside:`, after `calls` and as a `caller`, the name of a domain on the board, or of one of its parts, means that domain, so write it exactly as it is there. Of any other name the board says *not modeled here* and no more, until a domain of that name joins it. A system named only in a summary shows up nowhere: give it the event, the call or the caller it stands for.
- **Third parties:** `third parties: GitHub, Mail provider` names the systems somebody else runs, whether they send events, are called or call. Each has a lane for its events, so it needs no place in `outside:` too. One outline that says it is enough for the whole board. A part of your own system is never a third party, modeled or not (`CHECKLIST.md` → Unexplained name).
- **People:** `people:` names whoever uses the screens, and each screen says whose it is. Someone who works without a screen, with a script or a call to the API, stands there too, and is the `caller`: `caller Operator: POST /retries`. The same person has the same name in every domain, because the Landscape goes by the name.
- **Lanes:** an event is in the first lane of `events:` unless it names another: `event Permit paid (Payments)`. `system:` names the lane processors sit in.
- **Fields are written once,** with example values, in braces where the element first stands. A spec says only what differs: `{address: none}`; `{-items}` leaves one out; `{only reason: late}` is nothing but these, and `{only}` nothing at all.
- **Specs** stand under their slice: a line each for `given`, `when` and `then`. `then refused: <why>` when the command can't succeed, `then nothing` when nothing happens. A view's spec has no `when`; where the view has no row for it any more, it ends with `then <view> {only none}`.
- **Arrows and journeys have no line.** An arrow follows from what stands under what, and from `from <event>` and `reads <view>`. A journey is where the arrows lead, and the page works it out. Nor does anything say where a card sits.
- **What a slice holds** depends on its pattern. [`TEMPLATES.md`](TEMPLATES.md) has one of each to fill in, and `model.py template <pattern>` prints it.
- **A to-do list** has under `from` what puts a row on it. The event of its own command takes the row off, and happens only later, so that stands in a spec of the list.
- **`???` before a name** is a placeholder: `event ??? Request given up`, `view ??? Requests to check again`, `screen ??? Who checks the address? (Clerk)`. It stands for a part nobody can name yet, with a question under it. The word before it gives the card its colour. In a model from code it is something that happens in the code with no event class (`EXTRACTION.md` → As-is fact without a class), a fact a source asks for and the code lacks, a view the code keeps with no name of its own, or a trigger nobody is known to pull.
- **Notes** stand right under the line they are about (the domain, a slice, an element; never a scenario) and start as `BOARD.md` → Findings says: `! Gap:`, `? `, `Assumed:`, `Accepted:`. One under a card is said of that card in every slice where it stands, so `save` keeps it at the first; what is true of one slice alone stands under that slice's heading.
- **The same slice again:** repeat its heading where the story returns to it, with the moment alone; its specs stay at its first place.
- **A field's source** is worked out from the example values: the same value in the command, or in an event given before, is where it comes from. So give different things different examples. Write a source down only where the examples can't show it: `requested_by: anna ← signed-in user`, `fee: 40 € ← Zone opened.yearly_fee`, `total: 80 € ← the sum of the fees`, `resident_id: p-1 ← ?` when nobody knows. A comma ends it.
- **What something was called before** stands at the end of the Log, a line each: `formerly <the old name> → <the one of now>`. `rename` and `save` write it, for the domain, its workflows, slices and specs, and everything that stands on a card, and keep the last 100. So a link with the old name still leads there (`READER.md` → Addresses), and whoever uses that name in the outline is told the new one. For a name that changed before anybody wrote it down, add the line yourself.
- **A name that holds the outline's own punctuation** (`, ` in a list, `: `, ` {`, `[`, or brackets at its end) goes in double quotes.
- The other lines at the top: `replaces:` a board this one took over from; `place:`, `page:` and `timeline:` matter only on a Whiteboard.

**The first steps** use less of it. Until there are commands, a line is just `- event <name>`, a screen with the events it leads to indented under it, or a screen alone that shows something. Once a workflow has slices, what belongs to none yet stands under `### (not sliced yet)`.
