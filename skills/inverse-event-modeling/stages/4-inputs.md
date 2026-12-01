# Step 4: Identify Inputs

What triggers each state change: a command, sent by a screen, an outside caller or a processor (`PATTERNS.md` → Building blocks, The four patterns).

**Harvest**
- **Code:** for every command, every place that sends it (`Application.call(<Command>)`, a bus `send`, or the language's equivalent); command handlers, API endpoints, CLI and management commands, message consumers that change state; their input fields. For processors: subscribers, sagas and process managers, schedulers, webhook receivers.
- **Specs:** the intents in WHEN clauses and their inputs; scenarios where the system acts without a user.
- **Supporting sources:** OpenAPI operations, request schemas, runbooks.

**Reconcile**
- Each action pill on a wireframe either sends a command (draw the arrow from the wireframe to it) or changes no state (a read or a test that stores nothing); the latter stays a pill with no command, and whether its outcome is a business fact is a *question*.
- A handler that only reads is not a command: it belongs to a view in Identify Outputs.
- Each sender of a command is its trigger: a screen's action, an outside caller, or a processor. When the code names the sender, draw it; a gap ("no trigger") is filed only when the search for senders found none, saying what was searched.
- **Extraction mapping:** code that sends commands without a person is a processor, whatever the code calls it (a saga, a service, a command handler that calls other commands). Each command it sends is its own automation slice: to-do list → ⚙ → that command → its events. What a saga or service keeps as state is the to-do list view.
- Another model's or outside system's events reach our commands only through the translation pattern: their events → view → ⚙ → our command.
- Each command's fields come from its trigger; a field with no origin is a gap.

**Re-plot:** the triggers found here can show the story's order was wrong. Re-check The Plot against them and move events where needed.

**Draw** each command between its trigger and its events, name only (`BOARD.md` → Blueprint and its readability guidance), with each event directly under its command; the fields go into the specs in Elaborate Scenarios; and each processor at the top, in its slice.

**Done when:** every sender of every command in scope is drawn as its trigger, every event comes from a command or a translation (or is a gap with its search), and the plot has been re-checked.
