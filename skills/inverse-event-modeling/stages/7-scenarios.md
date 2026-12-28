# Step 7: Elaborate Scenarios

Given/When/Then specs, each tied to exactly one command or one view, in the forms `PATTERNS.md` gives.

**Harvest**
- **Specs:** every OpenSpec scenario in scope: WHEN → When, THEN → Then, preconditions → Given events.
- **Code:** the tests that exercise each handler, projection or processor, read as Given/When/Then; and the checks in each handler that refuse a command, with the reason they give.

**Reconcile**
- Each command and view gets its specs: how the command can succeed, and how it can't (a refusal, with its reason in business terms, `BOARD.md` → Scenarios; where the business may want to know of it, ask: `? Should a refused photo be recorded?`). A to-do list gets the event that puts a row on it and the outcomes that take it off; an outcome that never does is a gap. A view that is only a translation usually has none of its own, its values showing as command parameters.
- A scenario with no test, or a test with no scenario, is a drift.
- A command or view with no spec in either source is a gap; when many have none, one note about the whole domain says which kinds are missing.
- An event a command stores only under a condition, read by nothing, moves from the timeline into the *then* of its own scenario (`BOARD.md` → Scenarios); `model.py check --observe` lists the candidates, and which outcomes nothing reads. One that only says that the command was turned down goes, and its scenario says `refused: <why>` (`EXTRACTION.md` → Refusal).
- Extracted specs are drafts (`EXTRACTION.md` → Draft specs): the method writes specs together, so they count as settled only once the workshop has reviewed them with the user. Say so in the report.

**Draw** by adding each spec under its slice in the outline (`OUTLINE.md`), its *given*, *when* and *then* with only the fields and example values that differ from the element's usual ones.

**Done when:** every command and view has its specs from a scenario or a test, or a gap saying what is missing.
