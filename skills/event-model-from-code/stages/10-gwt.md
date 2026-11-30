# Stage 10: GWT

Given/When/Then specs per slice, in the forms `PATTERNS.md` gives.

**Harvest**
- **Specs:** every OpenSpec scenario for the slice: WHEN → When, THEN → Then, preconditions → Given events.
- **Code:** the tests that exercise the slice's handler, projection or automation, read as GWT.

**Reconcile**
- A scenario with no test, or a test with no scenario, is a *drift*.
- A business error with no spec proving it from a prior event is a *gap*.

**Draw** each slice's specs on its spec card in the specs row, under the slice.

**Done when:** every slice has GWT from a scenario or a test (with the happy path and each business error covered), or a *gap* saying what is missing.
