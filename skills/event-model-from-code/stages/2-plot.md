# Step 2: The Plot

The events in one line, as a believable story in order.

**Harvest**
- **Code:** what must exist before each event can be recorded: preconditions in handlers, state checks, guards, the order of calls in flows and sagas, ordering in tests.
- **Specs:** the order of scenarios and requirements; GIVEN clauses that require earlier facts.
- **Supporting sources:** sequence and flow diagrams, onboarding or lifecycle descriptions.

**Reconcile**
- Split the domain into **flows**: stories that don't follow from each other (editing, syncing from an outside system, running, checking) each get their own timeline (`BOARD.md` → "Flows"). Within each flow, build one plausible life from its start to its ending, with failures and outside changes in their place. An event an earlier flow records and this one builds on is repeated at its start.
- Check each neighbouring pair: could the later event happen without the earlier one? Every effect comes after its cause. A required fact with no event is a *gap*. An order the specs and code disagree on is a *drift*.
- Business rules the order exposes that neither source settles become *questions*.

**Draw** each flow's frame and its events into columns, left to right, placed by `BOARD.md` → "Placement". Each missing fact gets a placeholder card in its column, with its *gap* note in the notes area under it (`BOARD.md`).

**Done when:** every event sits in a flow and a column, every neighbouring pair has been checked, and every gap and ordering conflict is a finding.
