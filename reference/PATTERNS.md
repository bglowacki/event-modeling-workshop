# Event Modeling patterns

The building blocks every event model is made of, the four patterns that connect them, the GWT form each is specified in, and the information completeness rule.

## Building blocks

- **Command:** an intention to change the system's state, with its parameters. A request that only reads is never a command.
- **Event:** a business fact that changed the system's state and was stored.
- **Read model (view):** a query that reads, interprets and curates what events already recorded, for a screen, a report or a processor.
- **Trigger:** what starts a state change: a person through a screen, or a processor (`⚙`).
- **Processor:** anything that sends commands without a person: a subscriber, a saga, a scheduler, a webhook receiver, **and a command handler or service that sends other commands**. A handler that fans out (one `CreateConnector`, `UpdateConnector` or `DeleteConnector` per item) is a processor, not a command: draw every command it sends in its own automation slice: its own column with a ⚙, the command and its events. A fact it records itself (`ConnectorsRegistrySynced`) is the event of one more command it sends.
- **Stored state is not an event by itself:** state the code keeps with no event class (a cache key, a row update, a flag) is drawn as a placeholder with a question asking whether it is a business fact, never as a named event card.

## The 4 patterns

- **State change:** screen → command → event(s).
- **State view:** event(s) → read model → screen (or a processor's todo list).
- **Automation:** event(s) → todo-list read model → ⚙ → command → event(s). The processor holds no business logic: it reads its todo list and sends one command per item; the resulting event takes the item off the list. Without a todo list, it is not an automation: it is one command producing several events.
- **Translation:** event(s) from one outside system → ⚙ → our command → our event(s), or a no-op. A translation reads from one outside system only, and deals with duplicates and ID mapping on the way in.

A **slice** is one pattern instance: one independent, estimable, testable unit of work, framed on the board and named after the state change it makes or the view it shows (**Enable repository**).

- **One slice per command or read model**, whatever triggers it or shows it. When several triggers lead to the same command, they are scenarios of that one slice, and for an automation they are what fills its todo list. When a screen has several states (completed, failed), they are wireframe variants and scenarios of one slice, not slices of their own.
- **One processor per job, one ⚙ per command it sends:** each automation slice is to-do list → ⚙ → **one** command → its events, so a ⚙ sends exactly one command. A processor that sends several commands appears in each of their automation slices, each in its own column, under the same name; never one ⚙ fanning out to several commands. (Some modeling tools draw one processor with several commands; Event Modeling does not.) Each ⚙ reads the to-do list (a repeat of it beside the ⚙, or an arrow from the column before). Whatever feeds it, it never appears twice for the same command.
- **The processor's decisions come from read models:** what it sends, and with which fields, comes from its to-do list or another read model it reads, fed by events (an outside system's through a translation). When it decides by comparing data the board doesn't show (outside data it fetches, a diff it computes), that data is missing: draw it, or a placeholder with a question.
- **Repeating is allowed, splitting is not:** the same command or read model can appear again later on the timeline when the story needs that beat, such as a second trigger far from the first; it is still the same slice, with the same name. A repeat is how a far-away trigger gets its arrow; it never gets a slice of its own.
- **A repeat is identical:** a repeated command shows the same command and every event it can produce, exactly as in its slice; a repeated read model is the same card. Outcomes are never spread across repeats (created here, failed there): that is splitting under one name. Which outcome happens when is said by the scenarios.
- **A todo list is named after what it holds** (`SourcesAwaitingConnectorSync`), as a read model class would be, even when the code keeps that state inside a saga, process manager or service; that class's name goes into a naming note.
- **Every trigger of a processor goes through its todo list:** each event that gives the processor work feeds the todo list, and the only arrow into the processor comes from that list.
- **A live call is not a building block:** a call to an outside system whose result isn't stored (a connection test, a price lookup) is neither a command nor a read model. Whether its outcome is a fact worth recording is a business question: if it is, model it as a command and an event (`TestConnection` → `ConnectionTested`) with a read model; if not, it stays off the model, as a note on its screen.

## GWT scenarios

One scenario per card, always in the order Given, When, Then, each tied to exactly one command or one read model, with concrete values:

- **State change:** Given events, When command, Then events, or Then an error. Each business error is its own scenario, and its Given holds the event that proves it. An idempotent repeat is its own scenario: Then no events.
- **State view:** Given events, Then the read model's state. There is no When.
- **Automation and translation:** Given a todo-list state or an outside event, Then the command sent.

## Information completeness

Every screen reads a read model, every read model is fed by events, and every event comes from a command or from an outside system. Down to fields: every read model field traces back to an event field, and every event field to a command, an outside system or a processor. Each untraced field is a gap.
