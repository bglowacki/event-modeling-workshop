# Critique checklist

Flag each by name, with the rule it breaks and a fix:

- CRUD events (`XUpdated`, `XChanged`, `XSet`, `XConfigured`): ask what the actor actually did.
- Technical events (`WebhookReceived`, `RowInserted`) or vague verbs (`Synced`, `Processed`, `Pulled`).
- States posing as events (`Unavailable`, `Invalid`).
- Commands named like events, and events named like commands.
- Events with no consumer; views with no source.
- Events that copy the command instead of serving their consumers.
- Timestamps and IDs treated as business concepts (they're metadata or identifiers).
- A read creating a fact.
- God slices and god commands.
- Happy path only: a success event with no failure partner.
- Distinct external causes merged into one event (prefer separate events with a shared reaction).
- External facts drawn in our lane, or decisions resting on external state instead of our translated events.
- Name collisions, or names that contradict the glossary.
- Business errors with no proving event.
- Aggregate- or table-first thinking (aggregates may return later as the implementation of a consistency boundary).
