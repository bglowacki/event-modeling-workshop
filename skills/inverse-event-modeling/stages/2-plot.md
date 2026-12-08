# Step 2: The Plot

The events arranged into one plausible story, left to right, without branches (`PATTERNS.md` → The timeline).

**Harvest**
- **Code:** what must exist before each event can be recorded: preconditions in handlers, state checks, the order of calls in flows and sagas, ordering in tests.
- **Specs:** the order of scenarios and requirements; GIVEN clauses that require earlier facts.
- **Supporting sources:** sequence and flow diagrams, lifecycle descriptions.

**Reconcile**
- Tell one story of the domain from its start to its ending; add an alternative workflow only when it is core or important to communicate.
- Check each pair of neighbours: could the later event happen without the earlier one? A required fact with no event is a gap (placeholder). An order spec and code disagree on is a drift.
- Business rules the order exposes that neither source settles become open questions.

Positions come from `layout.py` (`LAYOUT.md`): put this into the region's model and run it. **Draw** the events in story order, left to right.

**Done when:** every event has its place in the story, every neighbouring pair has been checked, and every gap and ordering conflict is noted.
