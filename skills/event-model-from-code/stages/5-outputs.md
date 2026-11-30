# Step 5: Identify Outputs

What reads the stored events: read models (views) for every screen and every processor's todo list, then the information completeness check (`PATTERNS.md`).

**Harvest**
- **Code:** read models, projections, query handlers, query endpoints, caches built from events, which events update each one and how; tables that exist only to be read; what adds to and removes from each processor's work queue.
- **Specs:** what users see in each scenario, and the data processors need.
- **Supporting sources:** report or dashboard descriptions, query APIs.

**Reconcile**
- Define each read model as "event → effect on view", taken from the projection code where it exists.
- Trace every field: each screen and processor field back to a read model and an event, each event field back to a command, an outside system or a processor. An untraced field is a *gap*; a field the code fills from somewhere the model doesn't show (a direct database read, a call to another service) is a *gap* too, naming the hidden source.

**Draw** read models between the events and their consumers, in the column of their slice. Each one's "event → effect" list goes on the slice's spec card.

**Done when:** every read model and query in scope has its card, and every field in the region has been traced, with every failed trace a *gap*.
