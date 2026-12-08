# Step 1: Brainstorming

The events: every state-changing fact in the domain (`PATTERNS.md` → The seven steps). Everything later builds on this list.

**Harvest**
- **Code:** event types and everything that publishes, appends or persists a fact: event classes, message publishers, outbox writes, event-store appends; tests that assert them.
- **Specs:** the facts implied by every THEN clause in scope; ADDED / MODIFIED / REMOVED requirements in active changes.
- **Supporting sources:** event catalogs, AsyncAPI and message contracts, event names in docs and wikis.

**Reconcile**
- Match facts by meaning, not by name; one card per fact, its evidence kept for the report.
- Only state changes are events: reads, lookups and telemetry (logs, metrics, alerts) are not.
- State the code stores with no event class (a cache key, a row update) is not drawn as an event. It becomes a placeholder only when a source says the fact should exist (a spec, a requirement, a screen that shows it); otherwise it goes, with every other "could this be a fact?" candidate of the workflow, into **one** question for the workflow listing them all (Extension → Gap).
- Name each card as the code's class (Extension → Code name, a deliberate deviation from the method's naming rule); a name that isn't business language gets a naming note proposing one, to be settled in the workshop. When the glossary already maps a business name to this class, use the business name.
- Each fact in only one of spec and code is a drift (Extension → Drift).

**Draw** our events in the event lane of the part that owns them in the code (`<part> (from code)`, from the survey's code boundaries; one lane named after the domain when the code has no parts); other models' and outside systems' events in a lane named after each, unordered for now.

**Done when:** every publisher, persisted fact and THEN clause in scope maps to an event card or a placeholder, and every drift and naming problem is noted.
