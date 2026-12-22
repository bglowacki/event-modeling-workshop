# Event Modeling: the method

What Event Modeling itself defines, and nothing else. Every rule here cites its source; a rule with no citation doesn't belong in this file. What the skills add on top is in [`CHECKLIST.md`](CHECKLIST.md) → "Extension", and the board's tooling in [`BOARD.md`](BOARD.md).

**Sources**, cited by key and section:

- **[WEM]** Adam Dymitruk, *Event Modeling: What is it?* (2019), eventmodeling.org/posts/what-is-event-modeling/: the method's defining article. A number is one of its seven steps.
- **[TS]** Adam Dymitruk, *Event Modeling Traditional Systems* (2020), eventmodeling.org/posts/event-modeling-traditional-systems/: the method on systems that keep their state in tables.
- **[CS]** Sebastian Bortz, *Event Modeling Cheat Sheet* (2020, updated 2022), eventmodeling.org/posts/event-modeling-cheatsheet/: the building blocks and the four patterns.

We know of no book by Dymitruk himself. Martin Dilger's *Understanding Eventsourcing* (with Dymitruk's foreword) and his cheat sheet are a practitioner's: they are cited where an extension or a smell follows them, never here.

## Building blocks

- **Trigger:** what starts a use case: a person through a screen (a simple wireframe), outside software calling our API (its route will do), or an automated process. A white box. [CS]
- **Command:** an intention to change the system's state, with its parameters. Blue. [CS], [WEM: Commands]
- **Event:** a business fact that changed the system's state, named for what happened in the business and carrying all relevant data. Yellow in the cheat sheet, orange on this board. [CS] Only state changes are events; viewing something is not. [WEM: 1] An event happens whether or not the system stores it as one, so a system that only keeps tables has events too. [TS]
- **View (read model):** a query that reads, interprets and curates events already stored, for a screen, a report or an automated process. Green. [CS] There are usually many, each its own reading of the same facts. [WEM: Views]
- **Processor:** the automated trigger, a gear (`⚙`) among the wireframes: the system doing something by itself. [WEM: Wireframes, Automation], [CS]

Every box gets a business-meaningful name first; detail and parameters come after. [CS]

## The four patterns

- **Command (state change):** trigger → command → event(s). [CS]
- **View (state view):** event(s) → view, which a screen or a processor reads. It can show only what events already hold, and it can't reject an event. [CS], [WEM: Views]
- **Automation:** event(s) → view (a to-do list) → ⚙ → command → event(s). The processor goes through the list from time to time and sends one command per row; the resulting event ticks the row off, so no row is acted on twice. It holds no business logic. A person could stand in for it without changing the flow of information. [CS], [WEM: Automation] The command may go to an outside system; its reply is translated into an event we store. [WEM: Automation]
- **Translation:** what an outside system tells us, put in terms that mean something in ours. It has two forms:
  - **a view alone:** outside event(s) → our view, when we only show the information or pass its values on as a command's parameters. [WEM: Translation]
  - **an event of ours:** outside event(s) → view → ⚙ → command → our event(s), when a rule of ours depends on the fact, so that a scenario would have it as a *given*. [WEM: Translation], [CS]

  The view reads one source system only; the writing side may serve several. [CS]

## Slices

- Each pattern instance is a **slice**: the smallest piece of work a developer can be handed, with everything needed to build it, from top to bottom. [CS] So an automation, or a translation into an event of ours, is one slice: its to-do list, its ⚙, its command and its events.
- Each change of state is its own vertical slice of the blueprint, and no two screens stand above one another. [WEM: 3.1]
- Each workflow step is tied to a command or a view, and each of its specs to exactly one of them. [WEM: 7] A step that uses the same command or view as an earlier one is that step repeated, not a new one. [WEM: Flat Cost Curve]
- **Contracts:** a step touches its neighbours only through its contract: the information it starts from and the information it leaves. So slices can be built in any order, several at once, and a finished one isn't reopened because another is built. [WEM: Strong Contracts, Flat Cost Curve]

## The timeline

- The blueprint shows, by example, what the system does from start to finish, on one timeline with no branching. [WEM: The Model That Works] Here it runs left to right.
- An alternative workflow is added when it is core to the system or important to communicate. [WEM: 3.1] What else a command can lead to is told in its Given/When/Then scenarios. [WEM: Commands]
- The order must be plausible: each event comes after what it depends on. [WEM: 2]

## Swimlanes

- Wireframes sit at the top, in swimlanes for the different people (or sometimes systems) using them, and automation is shown there too. [WEM: 3.1, Wireframes]
- In Apply Conway's Law, the events are organized into swimlanes, one per autonomous part a team can own. [WEM: 6] That is how the method divides a system; its texts give no rule for several models.

## The seven steps

1. **Brainstorming:** everyone names the state-changing events they can imagine; non-state changes are set aside. [WEM: 1]
2. **The Plot:** the events are arranged into a plausible timeline and reviewed. [WEM: 2]
3. **The Story Board:** wireframes are added so every field's origin and destination is visible, including **3.1 UX Concurrency**: swimlanes for the people or systems involved. [WEM: 3]
4. **Identify Inputs:** user actions are linked to commands, showing what comes from the screen or client state. [WEM: 4]
5. **Identify Outputs:** stored information is linked back to the screens through views. [WEM: 5]
6. **Apply Conway's Law:** events are grouped into swimlanes so teams can own autonomous parts. [WEM: 6]
7. **Elaborate Scenarios:** Given/When/Then specs written together, each tied to exactly one command or one view. [WEM: 7]

The completeness check (below) closes the model.

## Given/When/Then

A command usually needs several: they show how it can succeed and how it can't. [WEM: Commands]

- **Command:** Given the events that happened before, When the command is issued, Then the events stored. [WEM: Commands]
- **View:** Given events, Then the view shows this state. [WEM: Views]
- **Automation:** Given a view of the tasks to do, When the command is launched for each item, Then these events come back. [WEM: Automation]
- **Translation by a view alone:** usually none of its own; its values appear as command parameters in the command's specs. [WEM: Translation]

## Fields

Every box gets its name first, then its detail and parameters. [CS] The blueprint carries the names; the detail is elaborated in the Given/When/Then specs, where each command, event and view appears with its fields. A command carries its parameters; an event carries all relevant data; a view carries what it shows. [CS] Wireframes show their fields so every field's origin and destination is visible. [WEM: 3]

## Information completeness

All information needs an origin and a destination, and events must carry the fields for each transition: every field a screen shows comes from a view, every view field from an event field, and every event field from a command (that is, from a screen, client state or a processor). A team may skip the check, but then it absorbs the rework. [WEM: Completeness Check]

## Changing a model

Copy the model, adjust it, and compare the two. New information in an event makes a new version of the step that stores it, and the same goes for a view. Changing a step that isn't built yet adds nothing to the plan; one that is built gets replaced, and that is new work. [WEM: Change Management]

## Existing systems

- A system that keeps its state in tables is modeled the same way, with no code or logic on the model. Its tables can be drawn as swimlanes at the bottom, one a row, showing which step inserts, updates or deletes; a value overwritten there is history lost. [TS]
- An old system that costs too much to change is frozen. Its events are gathered from its database through the translation pattern, and new behaviour is built beside it. [WEM: Legacy Systems]
