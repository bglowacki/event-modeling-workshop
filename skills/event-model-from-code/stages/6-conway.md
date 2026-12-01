# Step 6: Apply Conway's Law

The events split into swimlanes, one per autonomous part a team can own, plus one per outside system whose events we receive.

**Harvest**
- **Code:** module and package boundaries, separate services, ownership files (CODEOWNERS), message topics consumed from elsewhere; for outside systems, webhook receivers and API clients, with deduplication and ID mapping on inbound messages.
- **Specs:** the parts and outside systems the requirements name, and what they send or receive.
- **Supporting sources:** context maps, architecture diagrams, team ownership docs, the outside systems' own docs (for delivery and ordering guarantees).

**Reconcile**
- Split our events into lanes, one per part, named after it (**Publishing**, **Source Control**), never after a kind of card. Other domains and outside systems already have their lanes from Brainstorming; check each other domain's lane is named after the domain that owns its events.
- A part that owns work in the domain but has no slice for it gets a *gap* finding.
- Outside facts sit in their system's lane and reach ours only through a translation.
- Inbound handling with no deduplication or ordering defence is a *smell*; a guarantee nobody has checked is a *question*.
- Links to other domains are drawn at the region's edge (`BOARD.md`).

**Draw** the events into their lanes, keeping their columns.

**Done when:** every event sits in its part's or system's lane, every outside event in scope reaches ours through a translation, and the events crossing between parts and out of the region are listed in the report, and the region's frames are re-fitted and pass the frame check (`BOARD.md` → Placement, steps 5–6).
