# HTML board

The project board when no Whiteboard is available: one self-contained HTML page per region, drawn by the same script as a Whiteboard region, from the same model ([`LAYOUT.md`](LAYOUT.md)).

## Making and changing it

1. Write the region's model as `model.json` (`LAYOUT.md` → The model). To continue an existing HTML board, take the model from the page: it is embedded in it (`<script type="application/json" id="model">`), and the page's **Copy as prompt** button copies it.
2. Run `python3 <reference>/layout.py model.json --html board.html` and fix every warning in its report (`LAYOUT.md` → Checks it runs).
3. Publish `board.html` as an artifact titled `Event model: <project>` (one page per region when the project has several, each named `Event model: <project> · <domain>`); republish to the same artifact on every change. Where artifacts can't be published, propose a local file instead and send it.

Never edit the page by hand: change the model and run the script again. The published page is the board; the model inside it is its state. People can't add notes to it, so what they say about it comes in the conversation, or as comments on the artifact where the session can read them.

## What the page has

- The region exactly as `LAYOUT.md` → What it draws describes, in the notation's colors (`BOARD.md`).
- *Fit width* and *100%* buttons, and *Copy as prompt*, which copies the model for a later session.
- No outside requests: fonts, scripts and styles are all inline. So a screenshot goes in as a `data:` address in the screen's `image` (scale it down to about 400 wide first); an address of a Whiteboard's upload shows an empty frame with the screen's name.

The title, legend and Landscape that a Whiteboard carries by hand are not on the page; put the legend in the artifact's description or the first lines of the report.
