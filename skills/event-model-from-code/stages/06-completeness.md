# Stage 6: completeness

The information completeness check (`PATTERNS.md`) over everything drawn so far. This stage reads the region more than the sources; go back to the sources only to trace a field.

**Do**
- For every view field, find the event field it comes from; for every event field, find the command, external event or automation that supplies it. Use the code to settle each trace (mappings, projections, handlers).
- An untraced field is a *gap*. A field the code fills from somewhere the model doesn't show (a direct database read, a call to another service) is a *gap* too, naming the hidden source.

**Done when:** every field in the region has been traced, and every failed trace is a *gap* with evidence.
