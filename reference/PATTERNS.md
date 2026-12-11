# Event Modeling: the method

What Event Modeling itself defines, and nothing else. Every rule here cites its source; a rule with no citation doesn't belong in this file. What the skills add on top (extraction evidence, notes, review) is in [`CHECKLIST.md`](CHECKLIST.md) → "Extension", and the board's tooling in [`BOARD.md`](BOARD.md).

**Sources** (cited by key):

- **[WEM]** Adam Dymitruk, *Event Modeling: What is it?*, eventmodeling.org/posts/what-is-event-modeling/: the method's defining article (the seven steps, slices, swimlanes, completeness, GWT).
- **[CS]** *Event Modeling Cheat Sheet*, eventmodeling.org (Sebastian Bortz, 2020, updated 2022): the four building blocks and four patterns.

There is no book by Dymitruk; Martin Dilger's *Understanding Eventsourcing* (with Dymitruk's foreword) is a practitioner's book, not the definition, and is not cited for rules.

## Building blocks

- **Trigger:** what starts a use case: a person through a screen (a simple wireframe), outside software calling our API, or an automated process. Drawn as a white box. [CS]
- **Command:** an intention to change the system's state, with its parameters. Drawn blue. [CS], [WEM step 4]
- **Event:** a business fact that changed the system's state and was stored; named in business terms, carrying all relevant data. Drawn as the cheat sheet's yellow-orange box (orange on this board). Only state-changing events are modeled: viewing something is not an event. [CS], [WEM step 1]
- **View (read model):** a query that reads, interprets and curates events already stored, for a screen, a report or an automated process. Drawn green. A view can only use events that already exist. [CS]
- **Processor:** the automated trigger, drawn with a gear (`⚙`) at the top with the wireframes, doing work behind the scenes. [WEM step 4], [CS]

Every box gets a business-meaningful name first; detail and parameters come after. [CS]

## The four patterns

- **Command (state change):** trigger → command → event(s). [CS]
- **View (state view):** event(s) → view, which a screen or a processor reads. A view may be fed by many events. Views are passive: they can't reject an event. [CS], [WEM]
- **Automation:** event(s) → view (a to-do list) → ⚙ → command → event(s). The processor reads the to-do list and makes one call per row; the resulting event ticks the row off, so no row is acted on twice. It holds no business logic. [CS], [WEM step 4]
- **Translation:** event(s) from one source system → view → ⚙ → command → event(s) in our system. The view reads from one source system only. It turns outside information into terms our system uses. [CS], [WEM]

## Slices

- Each pattern instance on the board is a **slice**: the smallest unit of work a developer can take, covering everything from top to bottom. [CS]
- Each change of state is its own vertical slice of the blueprint. [WEM]
- Each step of a workflow is tied to exactly one command or one view. When a later step uses the same command or view, it's that step repeated, not a new one. [WEM] A repeat is one step, never a chain of steps redrawn.

## The timeline

- The model tells one story along a timeline, left to right, with no branching. Alternative workflows are added only when they are core to the system or important to communicate. [WEM] What else a command can lead to is told in its Given/When/Then scenarios, one scenario per outcome.
- The order must be plausible: each event comes after what it depends on. [WEM step 2]

## Swimlanes

- Wireframes sit at the top, in swimlanes for the different people (or sometimes systems) using them. Processors sit at the top too. [WEM step 3, step 4]
- In Apply Conway's Law, the events are organized into swimlanes, one per autonomous part a team can own. [WEM step 6]

## The seven steps

1. **Brainstorming:** everyone names the state-changing events they can imagine; non-state changes are set aside. [WEM]
2. **The Plot:** the events are arranged into a plausible timeline and reviewed. [WEM]
3. **The Story Board:** wireframes are added so every field's origin and destination is visible, including **3.1 UX Concurrency**: swimlanes for the people or systems involved. [WEM]
4. **Identify Inputs:** user actions are linked to commands (blue boxes), showing what comes from the screen or client state. [WEM]
5. **Identify Outputs:** stored information is linked back to the screens through views. [WEM]
6. **Apply Conway's Law:** events are grouped into swimlanes so teams can own autonomous parts. [WEM]
7. **Elaborate Scenarios:** Given/When/Then specs written together, each tied to exactly one command or one view. [WEM]

## Given/When/Then

- **Command:** Given the events that happened before, When the command is issued, Then the events stored. [WEM step 7]
- **View:** Given events, Then the view shows this state. [WEM step 7]
- **Automation:** Given a view of the tasks to do, When the command is launched for each item, Then these events come back. [WEM step 4]
- **Nothing happens:** a scenario where nothing changes uses its pattern's form, with *then* showing no events, or the view unchanged. (Extension: the method gives no separate form.)
- **Translation:** usually no spec of its own; the translated values appear as command parameters in the command's specs. [WEM]

## Fields

Every box gets its name first, then its detail and parameters. [CS] The blueprint carries the names; the detail is elaborated in the Given/When/Then specs, where each command, event and view appears with its fields. A command carries its parameters; an event carries all relevant data; a view carries what it shows. [CS] Wireframes show their fields so every field's origin and destination is visible. [WEM step 3] Events must carry the fields needed for each transition. [WEM]

## Information completeness

All information needs an origin and a destination: every field a screen shows comes from a view, every view field from an event field, and every event field from a command (that is, from a screen, client state or a processor). A team may skip the check, but then it absorbs the rework. [WEM]

## Several models

Fitting every concern into one model is an unnecessary constraint; views carry information between models. [WEM] So a large system is several models, each split into swimlanes for the parts teams own (Conway's Law), and a model reads another model's events through the translation pattern. [WEM], [CS]
