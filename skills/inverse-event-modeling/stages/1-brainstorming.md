# Step 1: Brainstorming

The events: every state-changing fact in the domain (`PATTERNS.md` → The seven steps). Everything later builds on this list.

**Harvest**
- **Code:** event types and everything that publishes, appends or persists a fact: event classes, message publishers, outbox writes, event-store appends; tests that assert them.
- **Specs:** the facts implied by every THEN clause in scope; ADDED / MODIFIED / REMOVED requirements in active changes.
- **Supporting sources:** event catalogs, AsyncAPI and message contracts, event names in docs and wikis.

**Reconcile**
- Match facts by meaning, not by name; one card per fact, its evidence kept for the report.
- Only state changes are events: reads, lookups and telemetry (logs, metrics, alerts) are not.
- A state change the code performs without an event class (a row update, a flag, a deletion, a cancellation) is an event of the as-is model when it is a business fact: a `???` card named in business terms, with a naming note (Extension → As-is fact without a class). Bookkeeping (caches, timestamps, counters) is not drawn. Outcomes the code doesn't produce at all go into the workflow's one candidates question.
- Name each card as the code's class (Extension → Code name, a deliberate deviation from the method's naming rule); a name that isn't business language gets a naming note proposing one, to be settled in the workshop. When the glossary already maps a business name to this class, use the business name.
- Each fact in only one of spec and code is a drift (Extension → Drift).

Positions come from `layout.py` (`LAYOUT.md`): put this into the region's model and run it. **Draw** our events in the event lane of the part that owns them in the code (`<part> (from code)`, from the survey's code boundaries; one lane named after the domain when the code has no parts); other models' and outside systems' events in a lane named after each, unordered for now.

**Done when:** every publisher, persisted fact and THEN clause in scope maps to an event card or a placeholder, and every drift and naming problem is noted.
