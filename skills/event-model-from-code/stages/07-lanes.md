# Stage 7: lanes

Contexts, external systems and the translations between them.

**Harvest**
- **Code:** module and package boundaries, separate services, webhook receivers, API clients for external systems, message topics consumed from elsewhere; deduplication and ID mapping on inbound messages.
- **Specs:** external systems the requirements mention, and what they send or receive.
- **Supporting sources:** context maps, architecture diagrams, integration docs, the external systems' own docs (for delivery and ordering guarantees).

**Reconcile**
- Split the region into lanes per context and external system. External facts go in their system's lane; each one reaches our lane only through a translation (⚙ → command → our event, or a no-op).
- Inbound handling with no deduplication or ordering defence is a *smell*; a guarantee nobody has checked is a *question*.
- Links to other domains are drawn at the region's edge (`BOARD.md`).

**Done when:** every inbound external message in scope has a translation card, every element sits in a lane, and the events crossing the region's edge are listed.
