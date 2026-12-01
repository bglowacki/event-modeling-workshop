# Step 3: The Story Board

The screens, placed in time above the events, in one swimlane per user role, with each state change as its own vertical slice. When the domain has no UI code and no screens in the specs, record that as one finding and mark the step extracted.

**Harvest**
- **Code:** UI routes, pages and components; templates; API endpoints a frontend calls; the fields each screen shows and the actions it offers; empty, loading, error and other states; the roles or permissions that decide who sees which screen.
- **Specs:** what users see and do in each scenario, and which role does it.
- **Supporting sources:** design files, screenshots or UI descriptions in docs and wikis.

**Reconcile**
- One wireframe per screen state that matters to the model (empty, in progress, failed…), with its fields and actions. A screen's states are variants within one slice, never slices of their own.
- One swimlane per user role that uses the domain, named as the glossary or specs name it (**Admin**, **Customer**); never invent a role. Internal tools follow `BOARD.md` → Layout: those that change state are triggers in the lane of the role that runs them (a `???` lane with a question when no source names it); those that only read stay off the board and go in the report. Only people get screens: an outside system (a repository, a webhook sender) has none, its facts are events in its own lane.
- A screen or field in one source only is a *drift*.

**Draw** each wireframe in its role's lane, in the column where the user meets it; one screen per column. Frame each state change as its own slice, named after the state change, never after what triggers it.

**Done when:** every screen in scope has a wireframe in its role's lane and its own column, with its fields and actions, and the region's frames are re-fitted and pass the frame check (`BOARD.md` → Placement, steps 5–6).
