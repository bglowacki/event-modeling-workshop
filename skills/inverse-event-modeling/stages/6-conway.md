# Step 6: Apply Conway's Law

The events grouped into swimlanes, one per autonomous part a team can own (`PATTERNS.md` → Swimlanes).

**Harvest**
- **Code:** module, package and service boundaries, ownership files (CODEOWNERS), message topics consumed from elsewhere.
- **Specs:** the parts the requirements name.
- **Supporting sources:** context maps, architecture diagrams, team ownership docs.

**Reconcile**
- Confirm or correct the `(from code)` lanes: group the events by which slices need them together (the events a command's *given* and a view read side by side). Where the clusters match a code part, the lane drops `(from code)`. Where they don't (a cluster spread over parts, or a part holding unrelated clusters), redraw the lanes by the clusters and file it as a question: does the code's boundary fit the process?
- Other domains' and third parties' events stay in their own lanes. What a third party says is read through a translation (`PATTERNS.md` → The four patterns): a scenario of ours that has it as a *given* is a **Missing translation**. Another domain's event may be a *given* as it is.
- Settle which of those systems somebody else runs, and name them in `third parties:`. A module with code of its own in the project's repositories is another part of our system, modeled or not, and never a third party (`CHECKLIST.md` → Unexplained name).
- Another domain on the board is named exactly as it is there, or as its part that owns the event is, and so are its events: `model.py check` on the folder gives every end that has no match (`MODEL.md` → Checks).
- Ownership the sources leave unclear is an open question.

**Draw** by naming the parts in the outline's `events:` and giving each event its lane (`OUTLINE.md`); its place in the story stays.

**Done when:** every event sits in its part's lane or its source's lane, no lane still says `(from code)`, each mismatch between code parts and event clusters is a finding, and the events passing between parts and to other domains are in the report and in the Landscape.
