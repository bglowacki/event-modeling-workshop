# Step 1: Brainstorming

The events: every state-changing fact in the domain (`PATTERNS.md` → The seven steps). Everything later builds on this list.

**Harvest**
- **Code:** event types and everything that publishes, appends or persists a fact: event classes, message publishers, outbox writes, event-store appends, and rows inserted, updated or deleted; tests that assert them. Also what the code does without recording it: cancellations, timeouts, give-ups, what it sends or hands out, and what its log lines and metrics say happened.
- **Specs:** the facts implied by every THEN clause in scope; ADDED / MODIFIED / REMOVED requirements in active changes.
- **Supporting sources:** event catalogs, AsyncAPI and message contracts, event names in docs and wikis.

**Reconcile**
- Match facts by meaning, not by name; one card per fact, its evidence kept for the report.
- Only state changes are events: reads, lookups and telemetry (logs, metrics, alerts) are not. Nor is a command that the code turns down, when everything is as it was (`EXTRACTION.md` → Refusal): leave those checks to Elaborate Scenarios, which harvests them.
- **What happens counts, not what is stored.** Harvest outcomes as well as stored facts: every place where the code cancels, gives up, discards, sends or hands out something, or lets it run out, so that things are different afterwards for the business or a user, even when it ends in a log line or a metric. Each is an event of the as-is model with no class: a card with a `~`, named in business terms, with its note (`EXTRACTION.md` → As-is fact without a class): *recorded without an event class*, or *happens, but nothing records it*. Technical steps and bookkeeping are not drawn. An event class nothing ever raises is not drawn either; one note says so. Outcomes that don't happen in the code at all go into the workflow's one candidates question.
- **A system that stores only state** has events all the same [TS]: for every place that writes, ask what happened in the business for this row to change. Draw each as `EXTRACTION.md` → A system with no events at all says. One update behind several buttons is usually several facts.
- Name each card as the code's class (`EXTRACTION.md` → Code name, a deliberate deviation from the method's naming rule); a name that isn't business language gets a naming note proposing one, to be settled in the workshop. When the glossary already maps a business name to this class, use the business name.
- Each fact in only one of spec and code is a drift (`EXTRACTION.md` → Drift).

**Draw** by adding each event to the domain's outline as a line of its own, with no slice yet (`OUTLINE.md` → The first steps): our events in the event lane of the part that owns them in the code (`<part> (from code)`, from the survey's code boundaries; one lane named after the domain when the code has no parts); other domains' and outside systems' events in a lane named after each, unordered for now: in `third parties:` when somebody else runs the system, else in `outside:` (`CHECKLIST.md` → Unexplained name). A finding stands under the event it is about.

**Done when:** every publisher, persisted fact and THEN clause in scope maps to an event card, and every drift and naming problem is noted.
