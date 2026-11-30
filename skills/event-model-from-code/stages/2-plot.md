# Step 2: The Plot

The events in one line, as a believable story in order.

**Harvest**
- **Code:** what must exist before each event can be recorded: preconditions in handlers, state checks, guards, the order of calls in flows and sagas, ordering in tests.
- **Specs:** the order of scenarios and requirements; GIVEN clauses that require earlier facts.
- **Supporting sources:** sequence and flow diagrams, onboarding or lifecycle descriptions.

**Reconcile**
- Build one plausible life of the main actor, from first contact to the ending, with failures and outside changes in their place.
- Check each neighbouring pair: could the later event happen without the earlier one? Every effect comes after its cause. A required fact with no event is a *gap*. An order the specs and code disagree on is a *drift*.
- Business rules the order exposes that neither source settles become *questions*.

**Draw** the events into columns, left to right, in the region. Each missing fact gets a placeholder card in its column, with its *gap* note in the notes area under it (`BOARD.md`).

**Done when:** every event sits in a column, every neighbouring pair has been checked, and every gap and ordering conflict is a finding.
