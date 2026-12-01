# Step 7: Elaborate Scenarios

Given/When/Then specs, each tied to exactly one command or one read model, in the forms `PATTERNS.md` gives.

**Harvest**
- **Specs:** every OpenSpec scenario in scope: WHEN → When, THEN → Then, preconditions → Given events.
- **Code:** the tests that exercise each handler, projection or processor, read as GWT.

**Reconcile**
- A scenario with no test, or a test with no scenario, is a *drift*.
- One scenario per card, in Given, When, Then order, with concrete values; each business error and each idempotent repeat is its own scenario (`PATTERNS.md`).
- A business error with no scenario proving it from a prior event is a *gap*.
- Each command, event and read model also gets a field card with its fields.

**Draw** the scenarios and field cards in the specs area, under their slice.

**Done when:** every command and read model has GWT from a scenario or a test (with the happy path and each business error covered), or a *gap* saying what is missing, and the region's frames are re-fitted and pass the frame check (`BOARD.md` → Placement, steps 5–6).
