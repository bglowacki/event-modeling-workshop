# Stage 4: commands

What actors and automations ask the system to do.

**Harvest**
- **Code:** command handlers, API endpoints, CLI commands, message consumers that change state; their input fields; the business errors they raise (validation, state checks) and what proves each error.
- **Specs:** the intents in WHEN clauses, their inputs, and the failure scenarios.
- **Supporting sources:** OpenAPI operations, request schemas, docs of user actions.

**Reconcile**
- Name commands in the imperative; a handler named after a CRUD operation or an event gets a better name and a *smell*.
- Link each command to the event(s) it produces and to its trigger (a wireframe action, an automation or a translation).
- Each business error needs a proving event; one without is a *gap*.

**Draw** commands in the commands row, in the column of their slice, between their trigger and their events. Their fields and business errors go on the slice's spec card.

**Done when:** every state-changing entry point in scope is a command card with fields, trigger, resulting events and business errors, and every event is produced by a command, a translation or an automation (or that is a *gap*).
