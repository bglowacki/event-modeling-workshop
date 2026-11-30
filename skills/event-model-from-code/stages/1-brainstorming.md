# Step 1: Brainstorming

The events: every fact that changes the domain's state. Everything later builds on this list, so dig for every one of them.

**Harvest**
- **Code:** event types and everything that publishes, appends or persists a fact: event classes, message publishers, outbox writes, event-store appends, state transitions that record something happened; tests that assert them.
- **Specs:** the facts implied by every THEN clause in scope; ADDED / MODIFIED / REMOVED requirements in active changes.
- **Supporting sources:** event catalogs, AsyncAPI and message contracts, event names in docs and wikis.

**Reconcile**
- Match by meaning, not by name alone; one card per fact, its evidence kept for the report.
- Only state changes are events: reads, lookups and views of data are not.
- Name each event in the past tense, by `CHECKLIST.md`. When the code's name breaks a rule (`RepositoryUpdated`), name the card well and file a naming *smell* that gives both names.
- Failure facts count: a caught error that is logged, retried or reported is a candidate failure event.
- Telemetry is not an event: logs, metrics, traces and alerts the system emits about itself (a deprecation counter, a latency metric) stay off the board, unless the business reacts to them as a fact. List what you left out in the report.

**Draw** the events in the region's events lane (named after the domain), unordered for now (The Plot is next), with a drift tag on those that deviate.

**Done when:** every publisher, persisted fact and THEN clause in scope maps to an event card, every event has a drift status, and every naming problem is a *smell*.
