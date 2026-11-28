# HTML board

The fallback board, for sessions where Artifact lists no Whiteboard type (typically Claude Code in the terminal). One self-contained HTML page, published as an artifact and republished in place after each agreed step.

## Build it

- **Data first.** The board's content lives in one data block at the top of the page's script: columns, lanes, cards, slices, GWT specs, open questions and assumptions. The rendering code sits below it. Each step edits the data; the drawing code stays put.
- **Draw as inline SVG**, following the board conventions in `SKILL.md`: time columns, row bands and swimlanes, colored cards, numbered slice frames with their GWT specs, open-question and assumption markers.
- **Copy as prompt.** Add a button that exports the board's data as text. When the user wants to change the board by hand, they paste that text into the session and you apply it.
- **Stay within artifact limits:** images as SVG or data URIs, libraries only from the CDNs artifacts allow, and a small page.

## Keep it in step

- The source file lives at `docs/event-model/board.html` in the system's repository (or next to the log elsewhere); `board.md` records its path and the artifact URL.
- Republish to the same artifact URL after each agreed step, so open views update in place.
- Before editing, compare the source file with the published artifact. If the source is missing or older, read the artifact back and restore the source from it first.

## No artifacts at all

Keep `board.html` as a local file the user opens in a browser, and say so once.
