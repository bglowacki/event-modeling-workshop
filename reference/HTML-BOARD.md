# HTML board

The fallback board, for sessions where Artifact lists no Whiteboard type. One self-contained HTML page, published as an artifact and republished in place after each batch of edits.

## Build it

- **Data first.** The board's content lives in one data block at the top of the page's script: the legend, then the regions, each with its status strip, columns, lanes, cards and placeholders (with drift tags and evidence where present), slices, GWT specs, and its notes (problems, open questions, assumptions), each note carrying the internal id of the card it is anchored to (data only, never shown). The rendering code sits below it. Each batch of edits changes the data; the drawing code stays put.
- **Draw as inline SVG**, following the conventions in [`BOARD.md`](BOARD.md): time columns, row bands and swimlanes, cards in the `BOARD.md` notation's exact colors, numbered slice frames with their GWT specs, and the extras as the notation shows, each note drawn beside its anchor card with an arrow to it.
- **Copy as prompt.** Add a button that exports the board's data as text. When the user wants to change the board by hand, they paste that text into the session and you apply it.
- **Stay within artifact limits:** images as SVG or data URIs, libraries only from the CDNs artifacts allow, and a small page.

## Keep it in step

- Republish to the same artifact URL after each batch of edits, so open views update in place.
- The published artifact is the source: read it back before each edit, and treat any local copy as scratch.

## No artifacts at all

Keep `board.html` as a local file the user opens in a browser, and say so once.
