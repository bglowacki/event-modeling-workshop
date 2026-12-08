# Step 6: Apply Conway's Law

The events grouped into swimlanes, one per autonomous part a team can own (`PATTERNS.md` → Swimlanes).

**Harvest**
- **Code:** module, package and service boundaries, ownership files (CODEOWNERS), message topics consumed from elsewhere.
- **Specs:** the parts the requirements name.
- **Supporting sources:** context maps, architecture diagrams, team ownership docs.

**Reconcile**
- Confirm or correct the `(from code)` lanes: group the events by which slices need them together (the events a command's *given* and a view read side by side). Where the clusters match a code part, the lane drops `(from code)`. Where they don't (a cluster spread over parts, or a part holding unrelated clusters), redraw the lanes by the clusters and file a *smell*: the code's boundary doesn't fit the process.
- Other models' and outside systems' events stay in their own lanes and reach ours through translations.
- Ownership the sources leave unclear is an open question.

Positions come from `layout.py` (`LAYOUT.md`): put this into the region's model and run it. **Draw** the events into their lanes, keeping their place in the story.

**Done when:** every event sits in its part's lane or its source's lane, no lane still says `(from code)`, each mismatch between code parts and event clusters is a finding, and the events passing between parts and to other models are in the report and in the Landscape.
