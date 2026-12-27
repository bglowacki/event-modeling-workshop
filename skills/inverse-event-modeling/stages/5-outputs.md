# Step 5: Identify Outputs

The views that carry stored events back to every screen and every processor, then the information completeness check (`PATTERNS.md` → The four patterns, Information completeness).

**Harvest**
- **Code:** read models, projections, query handlers and endpoints, caches built from events, and which events update each; what adds to and removes from each processor's work queue or saga state.
- **Specs:** what users see in each scenario, and the data processors need.
- **Supporting sources:** report or dashboard descriptions, query APIs.

**Reconcile**
- Define each view by which events feed it and how. Draw the views the code has: one the code reads from several slices is drawn where each reads it (the same step repeated [WEM: Flat Cost Curve]), and `event-model-smells` asks whether those readers really need the same thing. Never invent a view per slice the code doesn't have.
- Every screen reads a view. A screen whose code reads data directly gets the view it implies, and a gap note.
- Every processor reads a view (its to-do list), in the same slice as the command it sends, or in one of its own where the board has them so: the events that add a row, and the outcome that ticks it off. That outcome shows only in the list's specs, and specs come with Elaborate Scenarios: write none now, though a template has some. What the processor sends, and with which fields, must come from views it reads; data it fetches from an outside system comes in through a translation, and a decision the board doesn't show is a gap.
- Every outside event is read by a view of ours; one nobody here reads doesn't belong on the board.
- Trace every field: each screen and processor field to a view and an event, each event field to a command. An untraced field is a gap: write `← ?` after its example, or the hidden source when the code has one (`← the request's IP address`).

**Draw** by adding each view to the outline after the events that feed it, with a `from` line for each of them, its fields and its reader (`OUTLINE.md`). A to-do list goes right before its command, in the same slice. Repeat a view's slice later only when the story returns to it.

**Done when:** every screen and processor reads a view, every view is fed by events, and every field in the region has been traced, each failed trace a gap.
