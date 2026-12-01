# Step 5: Identify Outputs

What reads the stored events: read models (views) for every screen and every processor's todo list, then the information completeness check (`PATTERNS.md`).

**Harvest**
- **Code:** read models, projections, query handlers, query endpoints, caches built from events, which events update each one and how; tables that exist only to be read; what adds to and removes from each processor's work queue.
- **Specs:** what users see in each scenario, and the data processors need.
- **Supporting sources:** report or dashboard descriptions, query APIs.

**Reconcile**
- Define each read model as "event → effect on view", taken from the projection code where it exists. Give it one slice at its first reader, whatever screens or screen states show it; every feeding event has an arrow to it or to a repeat beside that event, and every later reader gets a repeat (`BOARD.md` → "Ordering").
- A screen that shows the result of a live call to an outside system, with nothing stored, has no read model to find: file a *question* asking whether the outcome is a fact worth recording (`PATTERNS.md`), and leave it at that.
- Every screen reads a read model. A screen whose code reads data directly gets the read model it implies, with a *gap* finding.
- Every processor reads a todo-list read model: what adds an item, what takes it off. Name the list after what it holds (`SourcesAwaitingConnectorSync`), even when the code keeps it inside a saga or service, and put that class's name in a naming note. Every event that gives the processor work feeds the list. A processor whose code has no such list gets the todo list it implies and a *gap* finding; one with no condition at all is not an automation (`PATTERNS.md`).
- Trace every field: each screen and processor field back to a read model and an event, each event field back to a command, an outside system or a processor. An untraced field is a *gap*; a field the code fills from somewhere the model doesn't show (a direct database read, a call to another service) is a *gap* too, naming the hidden source.

**Draw** read models between the events and their consumers, in the column of their slice. Its fields go on its field card; its "event → effect" becomes scenarios in Elaborate Scenarios.

**Done when:** every screen and every processor reads a read model, every feeding event reaches its read model or one of its repeats, and every field in the region has been traced, with every failed trace a *gap*, and the region's frames are re-fitted and pass the frame check (`BOARD.md` → Placement, steps 5–6).
