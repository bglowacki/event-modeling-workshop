# HTML board

The fallback board, for sessions where Artifact lists no Whiteboard type. One self-contained HTML page, published as an artifact and republished in place after each batch of edits.

## Build it

- **Data first.** The board's content lives in one data block at the top of the page's script: the legend, then the regions, each with its status strip, lanes, cards in story order with their connections, placeholders, slices, specs, field lists, and its notes (problems, open questions, assumptions), each carrying what it's about. The rendering code sits below it. Each batch of edits changes the data; the drawing code stays put.
- **Draw as inline SVG**, following [`BOARD.md`](BOARD.md): the picture (time left to right, triggers at the top, commands and views in the middle, events at the bottom, in swimlanes), the notation's exact colors, slices as vertical frames, specs with their slice, and notes in the notes area under the element they concern; laid out for readability.
- **Copy as prompt.** Add a button that exports the board's data as text. When the user wants to change the board by hand, they paste that text into the session and you apply it.
- **Stay within artifact limits:** images as SVG or data URIs, libraries only from the CDNs artifacts allow, and a small page.

## Keep it in step

- Republish to the same artifact URL after each batch of edits, so open views update in place.
- The published artifact is the source: read it back before each edit, and treat any local copy as scratch.

## No artifacts at all

Keep `board.html` as a local file the user opens in a browser, and say so once.
