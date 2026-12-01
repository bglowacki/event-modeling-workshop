# Step 4: Identify Inputs

What triggers each state change: commands, sent by a screen or by a processor (`⚙`). A processor that reacts to our own events is an automation; one that reacts to an outside system is a translation.

**Harvest**
- **Code:** for every command, **every place that sends it** (`Application.call(<Command>)`, a bus `send`, or the language's equivalent): each sender is a trigger to draw. Command handlers, API endpoints, CLI commands, message consumers that change state; their input fields; the business errors they raise (validation, state checks). For processors: subscribers that issue commands, process managers and sagas, schedulers, webhook receivers, and their retry, timeout, compensation and dead-letter handling.
- **Specs:** the intents in WHEN clauses, their inputs and failure scenarios; scenarios where the system acts without a user.
- **Supporting sources:** OpenAPI operations, request schemas, docs of user actions, runbooks.

**Reconcile**
- Name commands in the imperative; a handler named after a CRUD operation or an event gets a better name and a *smell*.
- A live call to an outside system whose result isn't stored (a connection test) is not a command: file the *question* from `PATTERNS.md` instead.
- A handler that only reads is not a command: it belongs to a read model in Identify Outputs. When it has a side effect that matters (a hold, a usage count), that side effect is its own event.
- Each outside event gets its translation: the outside event in its lane → ⚙ → our command. A trigger drawn as a screen for an outside system is wrong; draw the translation instead.
- One slice per command, whatever triggers it: when several triggers (configure, enable, push, resync) lead to the same command, draw the command once and make the triggers its scenarios. When they go through a processor, they all feed one todo list, every ⚙ of that processor reads that list, and it appears once per command it sends. A repeat of the command shows every event it can produce, never one outcome per repeat.
- Another domain's event reaches ours only through a translation (`BOARD.md` → Other domains).
- A handler or service that sends other commands is a processor (`PATTERNS.md`): draw one column per command it sends, each with its own ⚙ (same name, named after its job) reading the to-do list, then that one command and its events straight down; never one ⚙ fanning out to several commands. A fact it records itself is the event of one more command it sends. Never fold the commands it sends into one command with a summary event.
- A command sent from several places gets its slice at its first trigger and a repeat under every later one (`BOARD.md` → "Ordering").
- Trace each processor's decision: what it sends and with which fields must come from a read model it reads. Data it fetches from an outside system becomes that system's events in its lane, through a translation into a read model (a placeholder with a *question* when no event exists); a diff it computes becomes a to-do list saying what to do per item.
- **Draw before you file:** when the evidence names a trigger, draw it. File "no trigger" or "only X sends it" only when the search for senders finds none, and say what you searched.
- Model each trigger at one level: when two levels exist and neither sends the other, draw the level that records the business facts and file a *smell* for the other.
- Name each processor after its job (**⚙ Sync connectors from registry**), never after its class.
- Link each command to its trigger (a screen's action or a processor) and to the event(s) it produces.
- Each business error needs a proving event; one without is a *gap*.
- Each failure path, timeout and compensation a processor handles becomes events and cards. One the code lacks is a *gap*, with a placeholder where the missing event belongs; one the specs require and the code lacks is a *drift*.

**Draw** commands between the top lanes and the events, in the column of their slice, under their trigger and above their events. Processors go in the top band, in a lane named after the system that runs them, in the column after the event that triggers them. Fields go on the command's field card; business errors become scenarios in Elaborate Scenarios.

**Re-plot:** the triggers found here show what The Plot couldn't: fan-out, several triggers for one command, flows that don't follow from each other. Re-check the flows and their order against them and move events, without leaving placeholders behind.

**Done when:** every sender of every command in scope is drawn as its trigger, every processor has its to-do list and every command it sends, every event is produced by a command or a translation (or that is a *gap* with its search), and the plot has been re-checked, and the region's frames are re-fitted and pass the frame check (`BOARD.md` → Placement, steps 5–6).
