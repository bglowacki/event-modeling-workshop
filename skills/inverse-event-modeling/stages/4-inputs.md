# Step 4: Identify Inputs

What triggers each state change: a command, sent by a screen, an outside caller or a processor (`PATTERNS.md` → Building blocks, The four patterns).

**Harvest**
- **Code:** for every command, every place that sends it (`Application.call(<Command>)`, a bus `send`, or the language's equivalent); command handlers, API endpoints, CLI and management commands, message consumers that change state; their input fields. For processors: subscribers, sagas and process managers, schedulers, webhook receivers.
- **Specs:** the intents in WHEN clauses and their inputs; scenarios where the system acts without a user.
- **Supporting sources:** OpenAPI operations, request schemas, runbooks.

**Reconcile**
- Each action pill on a wireframe either sends a command (draw the arrow from the wireframe to it) or changes no state (a read or a test that stores nothing); the latter stays a pill with no command, and joins the workflow's one candidates question.
- A handler that only reads is not a command: it belongs to a view in Identify Outputs.
- Each sender of a command is its trigger: a screen's action, an outside caller, or a processor. When the code names the sender, draw it; a gap ("no trigger") is filed only when the search for senders found none, saying what was searched.
- An outside caller goes by its own name, never by a general one such as *Outside caller*, and the outline says what it is: another part of our own system, a third party or a person (`CHECKLIST.md` → Unexplained name). When nothing says who calls, that is a question.
- **Extraction mapping:** code that sends commands without a person is a processor, whatever the code calls it (a saga, a service, a command handler that calls other commands). Each command it sends is its own automation slice: to-do list → ⚙ → that command → its events. What a saga or service keeps as state is the to-do list view. A call to a third party is such a command too (`EXTRACTION.md` → Call to a third party), and the ⚙ says whom it calls. When it goes to another domain, the command stands there, and the ⚙ here only says which domain. What either answers is an outside event.
- Another domain's or outside system's event that makes something happen here comes in through a translation: their event → view → ⚙ → our command → our event. One whose values are only shown or passed on as a command's parameters needs just the view, drawn in Identify Outputs.
- Each command's fields come from its trigger; a field with no origin is a gap.

**Re-plot:** the triggers found here can show the story's order was wrong. Re-check The Plot against them and move events where needed.

**Draw** by giving each moment of the outline its command, its trigger and its slice (`OUTLINE.md`), with the fields the evidence shows in braces beside the command and its events; `model.py fields` then names the ones no command brings. The to-do lists come with the outputs.

**Done when:** every sender of every command in scope is drawn as its trigger, every event comes from a command or a translation (or is a gap with its search), and the plot has been re-checked.
