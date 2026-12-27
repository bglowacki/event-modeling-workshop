---
name: Event model board
description: "The workshop wall, tidied: notes in Event Modeling's colours on quiet lanes, and everything else steps back"
colors:
  event: "#ffa94d"
  command: "#74c0fc"
  view: "#8ce99a"
  ui: "#fff"
  ui-dark: "#e8e8e4"
  action: "#99e9f2"
  "on": "#15171a"
  question: "#ffe066"
  problem: "#f783ac"
  assumption: "#d0bfff"
  accepted: "#dee2e6"
  bad: "#c2121a"
  bad-dark: "#ff7a7a"
  sent: "#d97400"
  sent-dark: "#ffa94d"
  called: "#1f86dc"
  called-dark: "#74c0fc"
  ground: "#fff"
  ground-dark: "#131417"
  band: "#f2f2f0"
  band-dark: "#1d1f23"
  ink: "#15171a"
  ink-dark: "#f6f5f1"
  soft: "#5b5f66"
  soft-dark: "#a6aab0"
  line: "#868b91"
  line-dark: "#666b73"
  rule: "#dcdcd9"
  rule-dark: "#33363c"
  header: "#15171a"
  header-field: "#33363c"
  focus: "#2f7de1"
typography:
  panel-title: { fontFamily: "Barlow Semi Condensed", fontSize: "22px", fontWeight: 700, lineHeight: 1.07 }
  workflow: { fontFamily: "Barlow Semi Condensed", fontSize: "22px", fontWeight: 700, lineHeight: 1.1 }
  contents-domain: { fontFamily: "Barlow Semi Condensed", fontSize: "22px", fontWeight: 700, lineHeight: 1.15 }
  box: { fontFamily: "Barlow Semi Condensed", fontSize: "18px", fontWeight: 700, lineHeight: 1.12 }
  domain: { fontFamily: "Barlow Semi Condensed", fontSize: "18px", fontWeight: 700, lineHeight: 1.15 }
  card: { fontFamily: "Barlow Semi Condensed", fontSize: "16px", fontWeight: 600, lineHeight: 1.14 }
  slice: { fontFamily: "Barlow Semi Condensed", fontSize: "16px", fontWeight: 700, lineHeight: 1.14 }
  parent: { fontFamily: "Barlow Semi Condensed", fontSize: "16px", fontWeight: 700, lineHeight: 1.25 }
  section: { fontFamily: "Barlow Semi Condensed", fontSize: "14px", fontWeight: 700, lineHeight: 1.2, letterSpacing: "0.05em" }
  small: { fontFamily: "Barlow Semi Condensed", fontSize: "13px", fontWeight: 500, lineHeight: 1.2 }
  body: { fontFamily: "Barlow", fontSize: "16px", fontWeight: 400, lineHeight: 1.45 }
  name: { fontFamily: "Barlow", fontSize: "16px", fontWeight: 500, lineHeight: 1.3 }
  row: { fontFamily: "Barlow", fontSize: "15px", fontWeight: 400, lineHeight: 1.25 }
rounded:
  mark: "4px"
  card: "6px"
  control: "6px"
  box: "9px"
  pill: "15px"
spacing:
  column: "168px"
  column-gap: "36px"
  lane-gap: "6px"
  card-gap: "12px"
  control: "44px"
  side-column: "372px"
components:
  card: { textColor: "{colors.on}", typography: "{typography.card}", rounded: "{rounded.card}", padding: "9px 11px 10px", width: "168px" }
  box: { backgroundColor: "{colors.band}", textColor: "{colors.ink}", typography: "{typography.box}", rounded: "{rounded.box}" }
  button-header: { backgroundColor: "{colors.header-field}", textColor: "#fff", rounded: "{rounded.control}", padding: "0 14px", height: "44px" }
  button-panel: { textColor: "{colors.ink}", rounded: "{rounded.control}", padding: "0 14px", height: "44px" }
  strip: { backgroundColor: "{colors.band}", textColor: "{colors.ink}", typography: "{typography.section}", padding: "6px 18px 5px" }
  row-marked: { backgroundColor: "{colors.band}", textColor: "{colors.ink}", typography: "{typography.row}", rounded: "{rounded.card}", padding: "6px 8px" }
---

# Design System: Event model board

The page as it is, with the values of `reference/page/page.css`. What a change leaves alone stands in `PRODUCT.md` → Capabilities and Constraints, and wins over the rules of any design tool.

## Overview

**Creative North Star: "The workshop wall, tidied"**

Event Modeling is done with notes on a wall. This is that wall after the workshop, hung straight: notes in the method's colours on quiet lanes, time from left to right, and everything around them steps back. It is read up close at a desk, and from the other end of a meeting room.

At rest the board is calm. When someone points at a note, its story lights up in ink and the colours of the rest fade; in *Focus* the rest isn't there at all. What the method doesn't know, above all the Landscape and the slice map, is drawn differently, so that nobody takes it for a part of the notation.

**Key Characteristics:**

- The notes carry the colour; lanes, lists and panels are white, grey and ink.
- Flat, with a shadow only under what lies over something else.
- A narrow typeface for names, which are long and often come from code.
- Dense but quiet: a lot on one screen, with few kinds of marks.

## Colors

Strong colour on the notes, and next to none elsewhere. The variables in `:root` have a light and a dark side; the notation's colours are the same in both, but for a screen's white.

- **The notation:** event orange, command blue and view green, with dark text. Screens, automations and outside callers are white with a dark outline, and what a person does on a screen is a pill in `action`.
- **What needs attention:** notes for a question, a problem, an assumption and an accepted smell. A `???` card needs attention too, and has no colour for it: it keeps the one of what it is, with `???` before its name and a dashed line round it. A `~` card needs none: *not named in code* stands under its name, a little fainter. The lines over the board take the yellow to tell and the pink to warn. `bad` is for refused, no source and no match.
- **The Landscape's arrows:** `sent` and `called` are the orange of events and the blue of commands, dark enough for a line on white.
- **Everything else:** `ground` is the page, `band` the lanes, boxes, marked rows and the strips where a section begins. Text is in `ink`, what is said second in `soft`, arrows and outlines at rest in `line`, the lines between rows in `rule`. The header is dark in both modes. The blue of `focus` is for the focus alone.

**The Notation Rule.** A card's colour says what kind of thing it is, as Event Modeling has it, and nothing else: no state, no owner, no brand.

**The Ink Rule.** On the board, a line or a ring in ink means lit, and at rest arrows are grey and no card has a ring. In Focus the arrows of what is picked are in ink, and only the card one is at has a ring: there is nothing beside it to be told apart from.

## Typography

**Names and headings:** Barlow Semi Condensed. **Lists, panels and buttons:** Barlow. A name such as `MarkRestaurantOrderAsPreparedCommand` needs the narrow one, and breaks between its words.

- **Headings:** the board, a workflow on it, the panel's title and a domain in the Contents (22px); a box of the Landscape, and a domain among a person's screens (18px); a slice's name on the timeline, and beside the board whatever has a list under it: a workflow, an arrow, a spec (16px). All in 700.
- **The page's own words** in the panel and the Contents: what a section is, *Given*, *When* and *Then*, and the lines over the lists of *Try it* (14px in 700, in capitals set .05em apart).
- **What one reads first:** a card's name (16px, 600); in the panel the name of a card or a slice (16px, 500) and the text (16px); rows in the Contents (15px).
- **What comes second:** what is said about a name, a card's further lines, lanes and the lines in boxes (14px), a slice's status (13px).

**The One Job Rule.** Beside the board there are three means, and each says one thing. A strip of `band` from edge to edge says that a section begins: in the panel, and at every domain of the Contents. Capitals say that the page is speaking, so no name of the model's stands in them. Size and weight say what level a name has. All three on one heading would shout, and no heading is grey over names in ink.

The board's zoom comes on top: a timeline opens at 90%, or at what the reader has set by hand, and goes from 20 to 160%. *Fit* never makes its text smaller than 11 px: what doesn't fit at that size is shown as a slice map, which has no zoom.

**The No-New-Size Rule.** There are six type sizes, 13, 14, 15, 16, 18 and 22 px, and four corner radii, 4, 6, 9 and 15 px. No change adds one: it takes one that is there.

## Layout

A header 58 px high; under it the board, which takes what the Contents and the panel leave it and scrolls by itself. Where those two stand depends on the window's width:

| Window | Contents and panel | Board |
|---|---|---|
| up to 820 px, a phone | the panel at the bottom, the Contents over everything | all of the width |
| 821 to 1279 px | one column of 372 px on the left: the panel, and over it the Contents until something is picked | from 55 to 71% |
| 1280 to 1729 px | the same column: the Contents above, the panel below. *Try it* has all of it until something is picked | from 71 to 78% |
| from 1730 px | the Contents on the left (292 px), the panel on the right (372 px) | 62% and more |

**The One Column.** Most answers fit into 560 px of height, so the panel has two thirds of the column, and in a low window all but 200 px. A line of `ink` parts the two (2px). When one of them is closed, the other has all of it. The panel is set tighter there, with 5 px above and below a row instead of 8, in the same type. At 1730 px the board gets as much beside both columns as it has beside the one at 1440.

The header is full under 1000 px. There *Contents* and *Landscape* stand without their words, so that the domain's name and the search keep their width.

The columns are there from the first moment, before the outlines have come, so nothing jumps aside. While they come and go, a timeline stays where it is on the screen, and the Landscape and the slice map are fitted into their room again.

A timeline is a grid with a column for each moment and a row for each lane. From the top: workflow names, slice names over a bar as wide as the slice, the lanes of systems and people, commands and views, our events, the events of others, the findings, the specs. The names of workflows and slices stand over the board and stay at the top while it scrolls down. Sideways they slide along until their workflow or slice ends, and the lanes' names all the way. A slice's name is never wider than a column, so all of it can be read up to the slice's last card.

One picture of several domains, in Focus, has fewer lanes than their timelines together: one for the screens and automations of all of them, one for their commands and views, and then one for the events of each domain, in the order in which their first events happen. With lanes for the people of each domain, no journey of the example or the shop would have all its events in view at 1440 × 900. So a screen says itself who uses it.

**The Still Board Rule.** The board moves only to bring something into view: sideways when it isn't, and down only for what doesn't fit from the board's top edge. Whoever goes from card to card shouldn't have to look for their place again. The words of *Try it* bring what is to be pressed into view once, when they come, and never after that.

A slice map has as few columns as fit into the window's height, so that names have room, but none wider than 330 px unless there are no more slices, and none under 160. Each workflow starts a new row, and so does each part of a journey through several domains. Where that is too high for the window, these slices follow one another without a break, 12 px apart.

The Landscape stands in columns, about as wide as a screen, and is as large as fits the window, but not under 60% unless somebody presses *Fit*.

Buttons and fields are 44 px high. Rows in the Contents are 32 px, and 44 px for a finger. *Show all*, in the line over the board, is 32 px high and can be hit 6 px around it.

## Elevation & Depth

Flat: lanes, cards and panels lie on one level, and tone tells them apart. Only what lies over something else has a shadow, but for the sign of *Try it*, which has an edge of `ground`: the hits of the search (`0 8px 30px #0006`, and a hairline of `rule`, since a shadow doesn't show in the dark), a phone's zoom buttons (`0 2px 10px #0004`), the Contents on a narrow window (`0 0 30px #0005`), and, once something is scrolled under them, the names at the top of a timeline and the head of the panel (`0 2px 10px #0004`).

**The Ring Rule.** A ring is a state and not depth: 2.5 px of ink round what is lit; 3 px of ground, then 4 px of ink round the card one is at; 3 px of ink round the picked box.

## Shapes

Softly cornered: 4 px on marks, 6 px on cards, notes, rows, buttons and fields, 9 px on boxes and on what floats, and 15 px for what is round: pills for people, actions and counts, and the badges.

Dashed means *not there yet*: a planned slice's mark, a `???` card, a slice on the slice map that isn't built, an arrow or a person of whom nothing is built. The one other use is the box of a third party.

## Components

**Status marks** are drawn, 10px: a dashed ring for planned, a half disc for in progress, nothing for done. **The keyboard's focus** is 3px of `focus`, drawn inside where what holds it hides what sticks out. **Skip to the board** at the header's start and **Skip to the panel** over *Open points* show only while they have the focus. **A lane's name** has a halo of `band` round its letters, so that no arrow is cut by a box. **In a contrast theme** notes and sheets have a border, and what is lit an outline.

### Cards

A name on a coloured note. A screen adds its fields and actions, an automation whom it calls, an event which domain takes it in (`→ Order`). **Lit:** a ring. **Faded:** only the fill, to 16% of its colour with the text in `soft`, and to 45% with the text in `ink` for the neighbours of what is lit; a screen, which has no colour, keeps a fainter outline. No text is made see-through. **Badge** at the corner: red `!` for a field without a source, pink `!` for a problem, `?` for a question, the first of these that holds. **Behind a stub:** the names at its other end, in white on ink, while one points at the card or it has the focus.

### Key

A strip under a timeline, on `ground` over a line of `rule`. First the kinds of card, each as the square that stands before it in the panel and the search, and the three colours with what they mean; then, a little apart, each of the page's own marks as it looks on the board; and the keys at the end. All names are in `soft` (14px). From 1280 px on it has two lines at the most. It is no part of the board, so it neither scrolls nor zooms. The Landscape has a key of its own; a phone and a window under 600 px high have none.

### Try it

**The list** is the fourth tab of the Contents. A row has the feature's name, and under it in `soft` the example from this board. A tick in ink stands before what somebody has been through, where other rows have their status. Where the list shares its column with the panel, each row has one line, and only the one that one is at keeps both. From 1730 px on, where the Contents are narrower, the four tabs are set in 14 px with 6 px beside each word, so that they stay on one line.

**The words** stand in the key's place, and on the Landscape too, in `ground` on `ink`, 56 px high as the key is. Over them the feature's name (14px), then what one reads first in 600, the thing to press or what one sees, and the rest in 400 (16px). At most two lines from 1280 px on, so they are kept under some 105 characters. The next thing to do is the one filled button at their end; in a narrow window the buttons stand under the words. While the page goes through the list by itself, the words are 22 px, and the strip keeps room for two lines, so that the board doesn't jump. On a phone the zoom buttons stand above it.

**The sign** is a small label in the same two colours, with its tip on what to press: over it, and under it where it would lie over the header or the words. It says *Click here*, or *or click here* where the words name a key. There is never more than one, and none where nothing is to be pressed.

**Tours that somebody has written** stand above the nine things, under a strip of their own, as the same rows: the title, and under it how many stops it has. Their words stand where the others do and look the same, with *1 of 3* beside the title. *Next stop* is the filled button, *Back* stands before it, and there is no sign, because nothing is to be pressed on the board.

### Specs

A sheet with a thin outline: the title, then *Given*, *When* and *Then* as strips in the notation's colours, with only the values that matter there.

### Slices on the slice map

A line over each, as under its name on the timeline; dashed and in ink where it isn't built yet. Under it the name (16px), then in one line its status in `ink`, how much is open on the yellow of a question, and how many specs it has in `soft`. Then its cards as strips in the notation's colours, each only as wide as its name (13px). **Lit:** the ring of a card. **Faded:** as a card. The slices' names and marks never fade. **A journey through several domains:** over each row the domain's name, with the workflow beside it in `soft`. Where the slices follow one another, the domain's name (18px) stands over the first of its part, and over the first of every other row once more, in 500 and `soft`.

### Focus

What is picked, drawn as at rest: no rings but the one of the card one is at, and nothing fades. Lanes and columns with nothing left in them are taken out. The arrows of what is picked are in ink, and any other between two cards that are drawn is grey.

What is left out has four marks, so that nobody takes a part for the whole. None of them makes the drawing wider:

- **A line over the board,** on `band`: what is drawn, how many cards of how many, in which domains, and *Show all*.
- **A cut through the lanes** where slices are left out between two columns: 22 px of `ground` in the gap that is there anyway. *5 slices hidden* stands over it in `soft` (13px), in a row of its own above the slices' names.
- ***1 of 3 cards*** beside the status of a slice that is shown in part, in `ink`.
- **A stub** for every arrow to a card that isn't drawn, as a far arrow has on the whole timeline.

**One picture of several domains** looks like a timeline. A thin line of `line` stands where another domain's part begins, as between two workflows, and over it the domain's name (22px), with the workflow beside it in `soft` (14px). Under a screen's name stands who uses it, with the sign that people have on the Landscape, and then its fields in one line, so that the card isn't higher than on the timeline. An arrow that would lead back is a stub at both ends.

### Boxes, people and counts

The Landscape's own. Around what is lit, a box loses its fill and outline and keeps its text in `soft`. A domain is a grey box, a system that isn't modeled here an empty one, a third party a dashed one. What a domain holds stands under its name in `soft`, and how much of it isn't built yet in `ink`. People are pills on their domain's box. A count stands where its arrow starts, with a red `!` when the two ends don't match.

### Buttons and the search

White on dark grey in the header, with *Open points* dark on white; in a panel an outline in ink. *Focus* and the zoom buttons stand at the header's end, where they cover nothing, and only on a phone over the board. A line under a button says that what it opens is open: under *Contents*, under *Open points*, under *Focus* while it is on, and under *Fit* while the slice map is shown. No button has opened the panel at rest, so *Open points* has no line then, not even on the Landscape, where that panel lists them. In a white button, and on a phone, it stands a little higher, or it would run into what is around the button. A hit of the search has its name, and under it in `soft` what it is, its domain and its slice. **Hover:** the grey of `band`, `ground` for a button that stands on that grey, and a lighter grey in the header. **Disabled:** 30%. **Focus:** a blue ring of 3 px.

### Rows

In the Contents and the panel. What stands second in a row, such as the slice, is 14 px in `soft`. In the Contents a workflow begins under the name of its domain, and what belongs to it 17 px further in, with a mark before it or without. In the panel, a row that leads somewhere is a button and ends in `›`; one that doesn't is plain text, without a hand as pointer. **Hover:** the grey of `band`. **Marked:** that grey, and in the Contents a bar of ink at the left edge, also at the name of the domain whose box is picked. A domain's arrow points down only once all of its rows are there.

### Panel

**The head** stays in view while the rest scrolls: a small line with what it is and where it stands, and the title, with `‹` and `×` beside them. A walk puts `←`, `→` and the step above that, so that they keep their place however long the title is.

**Under the head** a line in `soft` with the panel's one button at its end, *Copy for Claude* or *Open timeline*. Then the answer to what people ask (`PRODUCT.md` → Users), then the details, and a journey last. What is open on a slice stands there as a note in its colour, as on the board.

**Pointing** lights a card at once. The panel follows when the pointer has rested for 180 ms, because on the way to the panel it crosses other cards, and goes on saying it until one points at something else. The empty board has a hand as pointer where it can be dragged.

## The start page

The repository's start page ([`site/README.md`](site/README.md)) speaks the same language at another size: whole sections in the notes' colours, each for what that colour means, headlines up to 136px in Barlow Semi Condensed Bold, and notes that move. In its first part a talk stands beside a board: words lift off from what is said, turn over and land there as notes of the colour that they had in the sentence, while the board itself keeps still. None of that belongs on a real board.

## Do's and Don'ts

### Do:

- **Do** take colours from the variables in `:root`, and give a new one a light and a dark side.
- **Do** make what is ours look like none of the method, and say that it is an extension, as the Landscape and the slice map do.
- **Do** aim for 11 px or more for whatever is to be read, with the zoom counted in.
- **Do** give whatever new thing one can do on the page its row in *Try it*, or say in the CHANGELOG why it has none.
- **Do** look at a change on the example and the made-up shop, at 1440 × 900 and 1920 × 1080, in light and dark, and run `tests/test_page.py`.

### Don't:

- **Don't** redesign: no other typefaces, palette or order of rows.
- **Don't** place anything by hand, or write anything about one project into the page.
- **Don't** design for a phone, and don't break it.
- **Don't** repair what is settled, even where a design tool has a rule against it: the bar at the marked row, strong colours on cards that aren't lit, two typefaces, the room that the Contents take, the Landscape as everyone's first screen, and the small line over a panel's title.
