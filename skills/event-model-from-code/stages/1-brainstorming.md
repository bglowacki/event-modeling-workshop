# Step 1: Brainstorming

The events: every fact that changes the domain's state. Everything later builds on this list, so dig for every one of them.

**Harvest**
- **Code:** event types and everything that publishes, appends or persists a fact: event classes, message publishers, outbox writes, event-store appends, state transitions that record something happened; tests that assert them.
- **Specs:** the facts implied by every THEN clause in scope; ADDED / MODIFIED / REMOVED requirements in active changes.
- **Supporting sources:** event catalogs, AsyncAPI and message contracts, event names in docs and wikis.

**Reconcile**
- Match by meaning, not by name alone; one card per fact, its evidence kept for the report.
- Only state changes are events: reads, lookups and views of data are not.
- Check every event against the Events rules in `CHECKLIST.md`, its shape as well as its name: a CRUD event, a grab-bag of changed fields, or kinds told apart by a field is a *smell*, even when the code really works that way (the as-is model shows it; the smell flags it). When the code's name breaks a rule, the card keeps the code's class name and a naming *smell* proposes the better one.
- State the code stores with no event class (a cache key, a row update, a flag) is not an event card: draw a placeholder and file a *question* asking whether it is a business fact.
- Failure facts count: a caught error that is logged, retried or reported is a candidate failure event.
- Telemetry is not an event: logs, metrics, traces and alerts the system emits about itself (a deprecation counter, a latency metric) stay off the board, unless the business reacts to them as a fact. List what you left out in the report.

**Draw** our events in the region's events lane (named after the domain), each other domain's events in a lane named after the domain that owns them (with the same names as in that domain's region, when it's on the board), and each outside system's events in that system's own lane below, unordered for now (The Plot is next), with a drift tag on those that deviate.

**Done when:** every publisher, persisted fact and THEN clause in scope maps to an event card, every event has a drift status, and every naming problem is a *smell*.
