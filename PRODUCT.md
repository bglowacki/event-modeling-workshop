# Product

<!-- impeccable:product-schema 1 -->

A plugin for Claude that makes an event model of its user's own system, and keeps it true. This file is for whoever changes the plugin, shows it or writes about it. **To change how a board looks or works, read *Capabilities and Constraints* first:** it says what a change leaves alone, and it wins over the rules of any design tool. How a board looks is in `DESIGN.md`, what a reader can do on it in `reference/READER.md`, and the skills in `README.md`.

## Platform

web

## Users

**Whoever makes a model:** a developer or an architect who works with Claude, alone or for a team. Many have never heard of Event Modeling. They bring one of two things:

1. **Something new, or something that is to change.** They want to settle what it does before anybody builds it.
2. **A system that exists.** They want to know what it really does, and where that isn't what somebody meant.

They want to decide, and to have the rest done: the questions asked, the facts looked up, the rules checked, the board drawn.

**Whoever reads the board:** the whole team of a project: the developers who build the slices, and product and domain people who may know nothing of Event Modeling. Many of them didn't build the board. They open it alone at their own computer, often from a link, and about as often on a shared screen in a meeting.

They come with five questions:

1. What does a domain do, and what isn't built yet?
2. Where does an event come from, and who reads it?
3. What does a slice need before someone can build it?
4. What is still open?
5. What crosses to another domain?

**Agents** ask the same, and read text: the overview in the page, and `reference/model.py`. They also build from it, a slice at a time.

## Product Purpose

One says what one wants, or points at the code, and out of that comes a model that the team agrees on and an agent can build from.

- **Making it:** a workshop with Claude, from the first events to the rules: one small workflow in the first session, then one step a session; or a model worked out from the code, a workflow at a time, that its user then goes through.
- **Keeping it true:** a review against the method's rules, a look for signs of design problems, a save that stops what doesn't hold together, and runs that bring in what has changed in the code.
- **Using it:** the team reads the board, anybody asks it, and a slice with its specs is handed over to be built.

It does its job when somebody who began with an idea, or with code that nobody can explain, has a model of it that the team agrees on.

**The board's page** is the part that people see. An event model is a text outline for each domain, and the page is its picture. It draws the timelines, and the Landscape between them, shows a long timeline as a whole by its slices, and lights what belongs together, or draws only that, over all the domains it runs through. It does its job when each of the five questions gets its answer within two clicks from the first screen, and when people learn from it what agents are told. What else one can do on it, the page shows by itself, on the board that one has open (*Try it*). What a stranger should know about this very system, somebody can write as a tour.

## Positioning

- **The user decides.** Claude makes up no rule of the business: what nobody has settled stands on the board as a question, and what was taken for granted as an assumption.
- **Nobody draws the board.** The page works the whole picture out from the outlines, and the same outlines always give the same picture.
- **By the book.** It shows Event Modeling as its author describes it, and what is ours looks like an addition.

## Operating Context

- One works in a chat with Claude, in Claude Code, in Cowork or on claude.ai; for a system that exists, in its repository. One board holds all the models of a project.
- The board's page is published as an artifact on claude.ai, where it runs in a frame, or opened as one local file. It is three files, `index.html`, `page.css` and `page.js`, without a build step or a library.
- People look, point and comment. To change the model or build from it they tell Claude, or copy a card or a slice into a chat.
- A board of several domains opens on its Landscape, a board of one on its timeline. Nothing explains itself unasked: *Try it* waits in its tab, for whoever wants to know what one can do here, or shows it to others.

## Capabilities and Constraints

What a change to the board's page leaves alone, whatever a design tool's own rules say. The start page isn't bound by these, it has its own (`site/README.md`):

1. **The method.** Time runs left to right, the lanes keep their order, and the card colours are the notation's. One picture has lanes of its own: a journey through several domains in Focus, which puts their timelines together (`DESIGN.md` → Layout). What is ours stays marked as an extension (`reference/CHECKLIST.md` → Extension).
2. **The look.** It is refined, not redesigned.
3. **The outlines,** and what agents read. The page still places everything itself.
4. **What readers can do today** (`reference/READER.md` → What a reader gets). The Landscape comes first, panels stay closed once closed, the Contents stand beside the board, and every card, spec, slice and workflow has an address that lasts.
5. **A computer's screen comes first.** Every change is checked at 1440 × 900 and 1920 × 1080, in light and dark. A phone must keep working, but nothing is designed for it.

How far cards fade around a lit journey (only their fill, never a name) and where the Contents and the panel stand were settled on pictures of both versions (`DESIGN.md` → Components, Layout).

## Evidence on Hand

- **What the plugin makes:** the user's own board, from an empty one to the last rule. That is what to show of it, and to begin with.
- **The example,** `examples/order-demo/`, is the proof: three real systems, modeled from their public code, with two places where they really don't fit together. It is one finished board among many, so it comes after what the plugin does.
- **What there isn't:** users' voices, figures of use, logos of companies.
- **Two boards to try things on:** the example, and `tests/made_up_board.py`, a made-up shop of ten domains and 15 boxes.
- **This repository is public.** Tests and pictures use only these two, and the examples in the texts are made up. Nothing comes out of a system that isn't public itself, not even a name.
- **Numbers of the board's page:** `tests/test_page.py` opens both in a browser. It fails when something is cut off, when a row of the Contents doesn't lead to its card, when the board moves further than it has to, or when the Landscape and the slice map don't follow their room. It compares what the slice map names with the outlines, and what Focus draws of everything one can pick with what is lit without it. It asks the five questions of every domain, event and slice, and compares what the page says of them with `model.py`. It goes through all that *Try it* offers on every board of the tests, does just what the words say, and looks whether what they say at the end is so. `tests/panels.json` has every text that the panels showed in the release before the last change to them, so that none gets lost. Its table has what is to get better, with today's number as the limit and the goal.

## Product Principles

1. **The user's own system is the subject.** Whatever introduces the plugin begins with what one can make with it.
2. **The answer first.** What people come to ask stands at the top; the rest is below it, or one click away.
3. **People are told what agents are told,** in the same words.
4. **A label makes sense without the method.** Whoever has never heard of Event Modeling can still tell where they are and what they look at.
5. **Nothing is guessed.** What doesn't match, or what nobody knows yet, is shown as just that.

## Accessibility & Inclusion

The goals follow WCAG 2: 4.5:1 for text, and 3:1 for arrows, marks and the names of cards that fade. Everything can be done from the keyboard, and one always sees where the focus is. Light and dark follow the reader's system, and whoever asks for less motion gets none. `tests/test_page.py` measures the contrasts and the keyboard, and lets none get worse.
