# Step 6: Apply Conway's Law

The events grouped into swimlanes, one per autonomous part a team can own (`PATTERNS.md` → Swimlanes).

**Harvest**
- **Code:** module, package and service boundaries, ownership files (CODEOWNERS), message topics consumed from elsewhere.
- **Specs:** the parts the requirements name.
- **Supporting sources:** context maps, architecture diagrams, team ownership docs.

**Reconcile**
- Split our events into lanes, one per part, named after it.
- Other models' and outside systems' events stay in their own lanes and reach ours through translations.
- Ownership the sources leave unclear is an open question.

**Draw** the events into their lanes, keeping their place in the story.

**Done when:** every event sits in its part's lane or its source's lane, and the events passing between parts and to other models are listed in the report.
