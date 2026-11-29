# Stage 1: events

The business facts the domain records. Everything later builds on this list, so dig for every one of them.

**Harvest**
- **Code:** event types and everything that publishes, appends or persists a fact: event classes, message publishers, outbox writes, event-store appends, state transitions that record something happened; tests that assert them.
- **Specs:** the facts implied by every THEN clause in scope; ADDED / MODIFIED / REMOVED requirements in active changes, tagged with the change.
- **Supporting sources:** event catalogs, AsyncAPI and message contracts, event names in docs and wikis.

**Reconcile**
- Match by meaning, not by name alone; one card per fact, with every piece of evidence for it.
- Name each event in the past tense, by `CHECKLIST.md`. When the code's name breaks a rule (`RepositoryUpdated`), keep it as evidence, propose a better name, and file a *smell*.
- Failure facts count: a caught error that is logged, retried or reported is a candidate failure event.

**Draw** the events in the region's events row, unordered for now (the timeline is the next stage), each with its drift tag.

**Done when:** every publisher, persisted fact and THEN clause in scope maps to an event card with evidence, every event has a drift status, and every naming problem is a *smell*.
