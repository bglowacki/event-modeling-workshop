# HTML board

The fallback board, for sessions where Artifact lists no Whiteboard type. One self-contained HTML page, published as an artifact and republished in place after each batch of edits.

## Build it

- **Data first.** The board's content lives in one data block at the top of the page's script: the legend, then the regions, each with its status strip, flows, columns, lanes, rows, cards (with their drift tags) and placeholders, slices, scenario cards, field cards, and its notes (problems, open questions, assumptions), each card and note carrying its row and column. The rendering code sits below it. Each batch of edits changes the data; the drawing code stays put.
- **Draw as inline SVG**, following the conventions in [`BOARD.md`](BOARD.md): the rows and columns of the `BOARD.md` layout, cards in the notation's exact colors, slice frames as columns, short arrows between neighbours only, scenario and field cards in the specs area, and notes in the notes area under their element's column.
- **Copy as prompt.** Add a button that exports the board's data as text. When the user wants to change the board by hand, they paste that text into the session and you apply it.
- **Stay within artifact limits:** images as SVG or data URIs, libraries only from the CDNs artifacts allow, and a small page.

## Keep it in step

- Republish to the same artifact URL after each batch of edits, so open views update in place.
- The published artifact is the source: read it back before each edit, and treat any local copy as scratch.

## No artifacts at all

Keep `board.html` as a local file the user opens in a browser, and say so once.
