# Product

<!-- impeccable:product-schema 1 -->

The page that draws an event model board (`reference/page/`), for whoever changes how it looks or works. **Read *Capabilities and Constraints* first:** it says what a change leaves alone, and it wins over the rules of any design tool. How the page looks is in `DESIGN.md`, what a reader can do on it in `reference/READER.md`, and the skills around it in `README.md`.

## Platform

web

## Users

The whole team of a project: the developers who build the slices, and product and domain people who may know nothing of Event Modeling. Many of them didn't build the board. They open it alone at their own computer, often from a link, and about as often on a shared screen in a meeting.

They come with five questions:

1. What does a domain do, and what isn't built yet?
2. Where does an event come from, and who reads it?
3. What does a slice need before someone can build it?
4. What is still open?
5. What crosses to another domain?

Agents ask the same, and read text: the overview in the page, and `reference/model.py`.

## Product Purpose

An event model is a text outline for each domain, and the page is its picture. It draws the timelines, and the Landscape between them, shows a long timeline as a whole by its slices, and lights what belongs together, or draws only that, over all the domains it runs through. It does its job when each of the five questions gets its answer within two clicks from the first screen, and when people learn from it what agents are told. What else one can do on it, the page shows by itself, on the board that one has open (*Try it*). What a stranger should know about this very system, somebody can write as a tour.

## Positioning

Nobody draws the board. The page works the whole picture out from the outlines, and the same outlines always give the same picture. It shows Event Modeling by the book, and what is ours looks like an addition.

## Operating Context

- It is published as an artifact on claude.ai, where it runs in a frame, or opened as one local file. It is three files, `index.html`, `page.css` and `page.js`, without a build step or a library.
- People look, point and comment. To change the model or build from it they tell Claude, or copy a card or a slice into a chat.
- A board of several domains opens on its Landscape, a board of one on its timeline. Nothing explains itself unasked: *Try it* waits in its tab, for whoever wants to know what one can do here, or shows it to others.

## Capabilities and Constraints

What a change to the page leaves alone, whatever a design tool's own rules say:

1. **The method.** Time runs left to right, the lanes keep their order, and the card colours are the notation's. One picture has lanes of its own: a journey through several domains in Focus, which puts their timelines together (`DESIGN.md` → Layout). What is ours stays marked as an extension (`reference/CHECKLIST.md` → Extension).
2. **The look.** It is refined, not redesigned.
3. **The outlines,** and what agents read. The page still places everything itself.
4. **What readers can do today** (`reference/READER.md` → What a reader gets). The Landscape comes first, panels stay closed once closed, the Contents stand beside the board, and every card, spec, slice and workflow has an address that lasts.
5. **A computer's screen comes first.** Every change is checked at 1440 × 900 and 1920 × 1080, in light and dark. A phone must keep working, but nothing is designed for it.

How far cards fade around a lit journey (only their fill, never a name) and where the Contents and the panel stand were settled on pictures of both versions (`DESIGN.md` → Components, Layout).

## Evidence on Hand

- **Two boards to try things on:** `examples/order-demo/`, three real systems, and `tests/made_up_board.py`, a made-up shop of ten domains and 15 boxes. This repository is public, so tests and pictures use only these two, never somebody's real board.
- **Numbers:** `tests/test_page.py` opens both in a browser. It fails when something is cut off, when a row of the Contents doesn't lead to its card, when the board moves further than it has to, or when the Landscape and the slice map don't follow their room. It compares what the slice map names with the outlines, and what Focus draws of everything one can pick with what is lit without it. It asks the five questions of every domain, event and slice, and compares what the page says of them with `model.py`. It goes through all that *Try it* offers on every board of the tests, does just what the words say, and looks whether what they say at the end is so. `tests/panels.json` has every text that the panels showed in the release before the last change to them, so that none gets lost. Its table has what is to get better, with today's number as the limit and the goal.

## Product Principles

1. **The answer first.** What people come to ask stands at the top; the rest is below it, or one click away.
2. **People are told what agents are told,** in the same words.
3. **A label makes sense without the method.** Whoever has never heard of Event Modeling can still tell where they are and what they look at.
4. **Nothing is guessed.** What doesn't match, or what nobody knows yet, is shown as just that.

## Accessibility & Inclusion

The goals follow WCAG 2: 4.5:1 for text, and 3:1 for arrows, marks and the names of cards that fade. Everything can be done from the keyboard, and one always sees where the focus is. Light and dark follow the reader's system, and whoever asks for less motion gets none. `tests/test_page.py` measures the contrasts and the keyboard, and lets none get worse.
