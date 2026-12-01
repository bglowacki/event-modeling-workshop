# The project board

One canvas artifact per project holds the event models of its domains. The board shows Event Modeling's picture ([`PATTERNS.md`](PATTERNS.md)) and, kept apart from it, the skills' extension marks ([`CHECKLIST.md`](CHECKLIST.md) → Extension). Everything either skill draws goes onto this board.

The model is the source of truth; specs, code and docs link to it by **name**. Cards carry names in the domain's language, and, from Identify Inputs on, their fields (`PATTERNS.md` → Fields); no references to sources (no spec, file, line, symbol, doc or wiki page) and no made-up codes. Evidence belongs in the skills' reports and records.

## Finding it

Before creating anything, find the project board, in this order:

1. **A link** the user gives.
2. **Search:** have Artifact list artifacts matching `Event model` and the project or system name. One clear match: use it. Several, or an unclear one: ask the user which one.
3. **Create:** only when the first two find nothing. Title it `Event model: <project>` and draw the header line and the legend under the title.

The board carries its own state: a **header line** under the title (the implementation language, used by extraction for names; and the title of any board it replaces), and each region's **status strip** (Extension). An older board made for one domain is offered for merging into that domain's region; a reused one is renamed to the project.

## Kind

Chosen once, when the board is created: a **Whiteboard** when Artifact lists that type (create it from the type and follow the instructions it returns), otherwise an **HTML board** ([`HTML-BOARD.md`](HTML-BOARD.md)).

## One model per domain

The method doesn't fit every concern into one model: a large system is several models, a model sees another's events only through a translation, and inside a model Conway's Law splits the events into swimlanes for the parts teams own (`PATTERNS.md` → Several models, Swimlanes).

**Choice made here:** each domain (bounded context) is its own model, drawn as its own **region** on the one project board, labelled with the domain's name only (**Source Control**). Why one board with regions rather than a board per model:

- the user asked for one board per project;
- a translation links two models, and both ends stay in view, so the event names can be checked to be identical;
- regions keep each model separate, which is what the method asks for; the shared canvas only hosts them.

Work happens in one region at a time. Regions don't overlap; where a new one goes is a matter of readability.

## The picture

Each region shows its model as the method draws it:

- **Time runs left to right**, as one story without branches; an alternative workflow appears only when it is core or important.
- **Top:** the wireframes, in swimlanes for the people (or systems) using them, and the processors (`⚙`).
- **Middle:** commands and views, between their triggers and their events.
- **Bottom:** the events. Before Apply Conway's Law, in one swimlane for the domain; after it, one swimlane per autonomous part a team owns. Below them, a swimlane per other model or outside system whose events this model reads, named after it.
- **Connections** follow the patterns: trigger → command → event; event → view → screen or ⚙; source events → view → ⚙ → command for a translation.
- **Slices:** each pattern instance is a vertical slice through the lanes, framed and named in business terms. A later use of the same command or view is that slice repeated, under the same name.
- **Fields** sit on the cards themselves, under the name, one per line: commands their parameters, events their data, views what they show, wireframes what they display and take in. Brainstorming and The Plot may use name-only cards; fields are added from Identify Inputs on.
- **Specs:** each slice's Given/When/Then, one spec per command or view, placed with the slice.

Where exactly things sit is the drawing agent's judgment, made for readability; the method fixes only the above.

## Notation

**The method's building blocks:**

| Element | On the board | Whiteboard element | HTML board | Source |
|---|---|---|---|---|
| Trigger: screen | white wireframe with the fields it shows and takes in | `shape`, `kind: "rect"`, `hollow: true`, `stroke: "ink"` | no fill, black outline | [CS] |
| Command | blue note: name, then its parameters one per line | `shape`, `kind: "rounded"`, `color: "#74C0FC"` | fill `#74C0FC` | [CS], [WEM] |
| Event | orange note: name, then its data one per line | `shape`, `kind: "rounded"`, `color: "#FFA94D"` | fill `#FFA94D` | [CS] |
| View | green note: name, then its fields one per line | `shape`, `kind: "rounded"`, `color: "#8CE99A"` | fill `#8CE99A` | [CS] |
| Processor | `⚙` and its name | `shape`, `kind: "rect"`, `hollow: true`, `stroke: "ink"`, text starting with `⚙` | no fill, black outline, `⚙` | [WEM], [CS] |
| Swimlane | band named after the people, system or part it holds | `container` titled with that name | labelled band | [WEM] |
| Slice | frame named in business terms | `container` titled with that name | dashed outline, title | [CS], [WEM] |
| Given/When/Then | white card with `Given …` / `When …` / `Then …` lines | `shape`, `kind: "rect"`, `color: "white"`, `textAlign: "left"` | fill `#FFFFFF`, thin grey outline | [WEM] |

**Extension marks** (not Event Modeling; each kept for the reason given, and kept off the method's elements):

| Mark | On the board | Whiteboard element | HTML board | Kept because |
|---|---|---|---|---|
| Problem | pink note `! <Severity>: <one sentence>` in the notes area, e.g. `! Drift: archiving a repository doesn't withdraw its widgets` | `shape`, `kind: "rounded"`, `color: "#F783AC"`, `size: "small"`, `textAlign: "left"` | fill `#F783AC`, small text | extraction must show where spec and code disagree (drift) or the sources fall short (gap), without changing the model to hide it |
| Open question | yellow note `? <question>` in the notes area | `shape`, `kind: "rounded"`, `color: "#FFE066"`, `size: "small"`, `textAlign: "left"` | fill `#FFE066`, small text | business decisions stay with the user; the board shows what is undecided |
| Assumption | lavender note `Assumed: …` in the notes area | `shape`, `kind: "rounded"`, `color: "#D0BFFF"`, `size: "small"`, `textAlign: "left"` | fill `#D0BFFF`, small text | the workshop may proceed on a provisional answer only if it's visible |
| Placeholder | grey card `??? <what is missing>` on the timeline, where the missing element belongs | `shape`, `kind: "rounded"`, `color: "#ADB5BD"`, text starting with `??? ` | fill `#ADB5BD`, dashed outline | a missing event or command needs its moment in the story to be discussed; it's the one extension mark allowed on the timeline, and it's never drawn like a method element |
| Status strip | light-grey pills above the region: each extraction step and its state | `shape`, `kind: "pill"`, `color: "#DEE2E6"`, `size: "small"` | fill `#DEE2E6`, rounded ends, small text | extraction's review gate needs each step's state on the board itself |

**Every mark looks different from every other.** A plain outlined box with no fill belongs only to the method's screens and processors (a processor's name starts with `⚙`); every extension mark is filled, in a color no method element uses. No other marks or colors appear. Drift status is not marked on cards: it goes in the report, and a deviation the user must settle becomes a problem note.

## Notes area

Problems, open questions and assumptions sit in a notes area **below** the region's timeline (under its lowest swimlane, never above the lanes), each under the element it concerns, without arrows; one about the domain as a whole sits at the region's start. Each note is one sentence of at most 15 words, in business terms, about the business decision or the discrepancy, never about the mechanism. Related notes on one element become one. A note is moved or changed by its element id from the live board.

## Legend

One legend under the board's title: both tables above, each mark drawn exactly as specified, with the method's marks and the extension marks under separate headings. Add or correct it whenever it's missing or disagrees.

Lay it out as a grid, so nothing in it can overlap:

- **Two rows**, each under its own heading: *Event Modeling* (the building blocks), then *Extension (not Event Modeling)*. The second heading sits below the tallest sample of the first row, never beside or on top of it.
- **One cell per mark, all the same size** (a sample card plus its name underneath), side by side with a gap; a row that doesn't fit wraps into a new line of cells.
- **Swimlane and Slice are samples, not live containers:** draw each as a small outlined rectangle the size of a card, with its name inside, never as a container element that can grow or capture neighbouring cards.
- **Names under every sample,** even when the sample's text already says it (`Given … When … Then …` gets "Given/When/Then" under it).
- The legend's frame holds both rows with a margin and nothing else.

## Hygiene (tooling)

- Read the live board before every edit, never a copy read earlier; add to it incrementally, and redraw only when the user asks.
- After every edit, containers hold their contents and nothing overlaps.
- One batch of edits per step or run, inside one region.
- Unattended runs without a claim id skip the board's claim step and say so once in the report.
- A publicly shared, read-only board: say so, start a new working board seeded from it, and name the replaced board in the header line.
- A resolved note comes off the board once its decision is recorded, with any placeholder it alone needed.
- A region drawn under older rules gets one offer to be rebuilt in this picture, keeping anything a person added by hand.
