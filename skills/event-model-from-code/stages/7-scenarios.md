# Step 7: Elaborate Scenarios

Given/When/Then specs, each tied to exactly one command or one view, in the forms `PATTERNS.md` gives.

**Harvest**
- **Specs:** every OpenSpec scenario in scope: WHEN → When, THEN → Then, preconditions → Given events.
- **Code:** the tests that exercise each handler, projection or processor, read as Given/When/Then.

**Reconcile**
- Each command and view gets its specs; a translation usually has none of its own, its values showing as command parameters.
- A scenario with no test, or a test with no scenario, is a drift.
- A command or view with no spec in either source is a gap.

**Draw** each spec with its slice.

**Done when:** every command and view has its specs from a scenario or a test, or a gap saying what is missing.
