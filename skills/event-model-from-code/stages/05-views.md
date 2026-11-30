# Stage 5: views

What screens and automations read.

**Harvest**
- **Code:** read models, projections, query handlers, query endpoints, caches built from events; which events update each one and how; tables that exist only to be read.
- **Specs:** what users see in each scenario, and the data automations need.
- **Supporting sources:** report or dashboard descriptions, query APIs.

**Reconcile**
- Define each view as "event → effect on view", taken from the projection code where it exists.
- A screen field or automation input that no view feeds is a *gap*.

**Draw** read models in the commands-and-read-models row, in the column of their slice, between their source events and their consumers. Each one's "event → effect" list goes on the slice's spec card.

**Done when:** every read model and query in scope is a view card with its event → effect list, and every wireframe field and automation input is fed by a view (or that is a *gap*).
