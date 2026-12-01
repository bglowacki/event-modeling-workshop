# Event Modeling rulebook

The rules a model is checked against: by the workshop's critique, by `event-model-from-code` while it reconciles, and by `event-model-review`. Each rule has a name to cite. The patterns themselves are in [`PATTERNS.md`](PATTERNS.md); the board's layout and notation are in [`BOARD.md`](BOARD.md).

## Events

- **CRUD event:** `XCreated` / `XUpdated` / `XDeleted`, `XChanged`, `XSet`, `XConfigured`. Ask what the actor actually did.
- **Grab-bag event:** an event carrying "changed fields" or many optional fields; it usually hides several facts.
- **Kind-by-field:** one event told apart into kinds by a field (simple vs composite, admin vs imported); usually separate facts.
- **Technical event:** `WebhookReceived`, `RowInserted`, or a vague verb (`Synced`, `Processed`, `Pulled`).
- **State, not fact:** `Unavailable`, `Invalid`.
- **Invented event:** a named event card for state the code stores with no event class; it is a placeholder with a question (`PATTERNS.md`).
- **Not a state change:** a read, lookup or telemetry (logs, metrics, alerts) drawn as an event.
- **Copied command:** an event that mirrors its command instead of serving its consumers.
- **No consumer:** an event nothing reads.
- **Happy path only:** a success event with no failure partner.
- **Merged causes:** distinct outside causes folded into one event (prefer separate events with a shared reaction).

## Commands

- **Read as command:** a request that only reads, drawn as a command; it belongs to a state view. A side effect that matters is its own event.
- **No trigger:** a command no screen or processor sends.
- **Named like an event,** or an event named like a command.
- **God command:** one command doing several state changes a person would name separately.
- **Unproven error:** a business error with no prior event that proves it.
- **Vague command:** a command with a vague verb (`SyncFromRegistry`, `ProcessPush`, `HandleUpdate`) that hides which state change it makes.

## Read models

- **No source:** a read model no event feeds, or a feeding event in its scenarios with no arrow to it or to one of its repeats.
- **Screen without read model:** a screen showing data no read model provides.
- **Untraced field:** a read model field no event field supplies.
- **State-split view:** one read model split into several slices by screen or screen state (completed vs failed); it is one slice with scenarios.
- **Arrows on a repeat:** a repeat carrying arrows other than the link it was drawn for (`BOARD.md` → "Ordering").
- **Class-named read model:** a read model or todo list named after the class that keeps its state (`SourceChangeSyncSaga`, `ConnectorSyncService`) instead of what it holds (`SourcesAwaitingConnectorSync`).
- **Live call as building block:** an unstored call to an outside system drawn as a command or a read model, or as a silent placeholder, instead of asking whether its outcome is a fact.

## Processors

- **No todo list:** a processor that reads no todo-list read model.
- **Bypassed todo list:** an event wired straight into a processor that has a todo list; every trigger feeds the list, and the only arrow into the processor comes from it.
- **Unexplained trigger:** a processor whose input comes from off-screen or from nothing on the board, such as a reaction to an outside system's response with no event and translation for that response.
- **Business logic in the processor:** decisions that belong in a command's rules.
- **Class-named processor:** a processor named after a class (`ConnectorSyncService`) instead of its job (**Sync connectors from registry**).
- **Dispatcher as command:** a handler or service that sends other commands drawn as one command with a summary event, so the commands it sends have no trigger. It is a processor sending each of those commands.
- **Two levels for one trigger:** one cause modeled twice, at different granularities, when neither sends the other.

## Translations and outside systems

- **Missing translation:** an outside event with no ⚙ → command after it.
- **Outside system as a screen:** an outside system drawn with wireframes; it has no UI, its facts are events in its own lane.
- **Outside fact in our lane,** or a decision resting directly on outside state instead of our translated event.
- **Unguarded inbound:** inbound messages with no duplicate or ordering defence.

## Other domains

- **Provider-named lane:** another domain's lane named after a tool, provider or technology instead of the domain that owns the events.
- **Wired straight in:** another domain's event connected directly to our command or read model, with no ⚙ (and no todo list where several events lead to the same work).
- **Name drift between regions:** another domain's event shown under a different name than in the owning domain's region.
- **Detail on a lane copy:** a drift tag, field card, scenario or note on another domain's event in a lane copy; it belongs in the owning region.

## Timeline and slices

- **Effect before cause:** an element placed earlier on the timeline than what causes it. Placement is judged only by `BOARD.md` → "Ordering".
- **Branching:** a flow's timeline splits instead of staying one straight story; an unrelated story is a flow of its own.
- **God slice:** one slice holding several state changes.
- **Crowded column:** several commands, triggers or read models in one column, or a slice frame drawn around a single card instead of its whole column.
- **Trigger × outcome slicing:** the same command and event split into several slices by what triggered them; the triggers belong in scenarios and the todo list.
- **Duplicated processor:** the same ⚙ drawn more than once for the same command; one ⚙ per command it sends is correct.
- **Fan-out processor:** a ⚙ with more than one outgoing arrow, or several commands sharing one ⚙; each command gets its own column with its own ⚙.
- **Blind processor:** a ⚙ with no to-do list feeding it, or whose sent commands carry fields, or depend on a decision, that no read model it reads supplies.
- **Uneven repeats:** repeats of one command or read model showing different elements, such as outcome events spread across repeats; every repeat is identical to its slice.
- **Trigger in a slice name:** a slice named after its trigger ("Create on push") instead of its state change (**Create connector**).
- **Context copy:** an event drawn on its own as a flow's starting point or to shorten an arrow; an event appears again only under a repeat of its command.
- **Frame mismatch:** a lane band, slice frame, flow frame or region frame that fails the frame check (`BOARD.md` → Placement, step 6); always *fixable* by a re-fit.
- **Orphan element:** an element in no slice, placeholders included.
- **Broken chain:** a command with no trigger, an event with no command or translation, a read model with a feeding event that reaches neither it nor any of its repeats, or a processor whose sent commands aren't drawn. When the sources name the missing link, drawing it is the fix; a note never stands in for it.
- **Backward arrow:** an arrow pointing back in time (right to left); see `BOARD.md` → "Ordering".
- **Invented role:** a role lane named after no role in the glossary or specs.
- **Idle lane:** a lane whose owner has work in the domain but no slice for it.

## Specs

- **Bundled spec:** several scenarios on one card.
- **Out of order:** a scenario not in Given, When, Then order.
- **Error as prose:** a business error written as a sentence instead of its own Then-error scenario.
- **Abstract spec:** no concrete values.
- **Missing scenario:** a command or read model without its happy path, or a business error without its scenario.

## Language

- **Name collision,** or a name that contradicts the glossary.
- **Name off the code:** an event, command or read model not written as the implementation language names a class (`BOARD.md`).
- **Aggregate- or table-first thinking** (aggregates may return later as the implementation of a consistency boundary).

## Sources

The patterns and rules above follow Event Modeling's own descriptions (eventmodeling.org: "What is Event Modeling", the Event Modeling cheat sheet) and practitioner guides (Cratis's event modeling guide, the Confluent "Practical Event Modeling" course, Nebulit's material by Martin Dilger).
