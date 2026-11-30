# Step 7: Elaborate Scenarios

Given/When/Then specs, each tied to exactly one command or one read model, in the forms `PATTERNS.md` gives.

**Harvest**
- **Specs:** every OpenSpec scenario in scope: WHEN → When, THEN → Then, preconditions → Given events.
- **Code:** the tests that exercise each handler, projection or processor, read as GWT.

**Reconcile**
- A scenario with no test, or a test with no scenario, is a *drift*.
- A business error with no spec proving it from a prior event is a *gap*.

**Draw** the specs on each slice's spec card, under the slice.

**Done when:** every command and read model has GWT from a scenario or a test (with the happy path and each business error covered), or a *gap* saying what is missing.
