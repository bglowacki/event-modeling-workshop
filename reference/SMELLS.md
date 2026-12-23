# Smell catalogue

What an event model can reveal about itself and about the design behind it. Used by `event-model-smells`. A smell is a **prompt to look, never a verdict**: each entry gives the *signal* that raises a candidate, what to **check before flagging** (usually the intention behind the element), the *legitimate cases* that clear it, and the *question* it becomes when it stands.

This is not the rulebook. [`CHECKLIST.md`](CHECKLIST.md) holds what the model itself shows to be broken (a broken chain, an event nothing reads, a spec tied to two commands); `event-model-review` handles those. Smells start where the drawing is right and the design may not be, and where telling needs a look at the code or at what someone wanted.

**Provenance**, on every smell, so a finding never claims more authority than it has:

- **Canon:** follows from the method's own texts: [WEM] and [TS] by Dymitruk, [CS] the eventmodeling.org cheat sheet (see `PATTERNS.md` → Sources).
- **Practitioner:** from people who practise Event Modeling, mainly Martin Dilger's anti-patterns and cheat sheet [D-AP], [D-CS]. Dilger himself calls his shapes things to keep an eye on, not red flags.
- **Adjacent:** from event sourcing, CQRS and DDD writing: Oskar Dudycz [OD], Greg Young [GY], Mathias Verraes [MV], Udi Dahan [UD], Derek Comartin [DC].

**Target:** *model* (the model can be improved), *design* (an as-is model shows what the code does; the finding is for the team), or both.

## Commands

| Smell | Signal | Check before flagging | Legitimate when | Question | Provenance · target |
|---|---|---|---|---|---|
| **Several intentions in one command** | a command storing two or more events, on the timeline or across its scenarios | For each event: **who or what wanted it, and when?** Read the trigger, the handler and the specs. It stands when events come from different actors (a person and the system), happen at different times (some later, conditionally or asynchronously), or undo each other (record and cancel). | the events are alternative outcomes of one decision, or optional parts of the same decision by one actor at one moment (`OrderPlaced` with an optional `DiscountApplied`). The canon allows a command one or several events [CS]: the count alone never makes this smell. | "`RecordTurn` stores the admin's message and the system's reply. Are those one intention, or should the reply be a step the system takes?" | Canon-derived [WEM: a command is an intention; each state change its own slice]; [D-AP] left chair; [OD] · both |
| **Command named for storage** | a verb of persistence or plumbing: Record, Save, Process, Handle, Sync, Set, Upsert | What does the person or system **want to achieve**? Look at the screen's button and the spec titles. | the domain's own word (an accountant *records* an entry) | "What is someone trying to do when `RecordTurn` is sent?" | Canon-derived [CS: business-meaningful names] · both |
| **Data-entry command** | Create/Update/Edit + entity, parameters mirroring every field of the entity | Which business tasks hide behind the form: are there fields that change for different reasons or by different people? | the domain really is record-keeping with no behaviour | "Which reasons does someone have for changing a connector, and do they differ?" | Adjacent [GY task-based UI]; [D-CS] · both |
| **No way to fail** | a command with no spec in which it is refused or stores nothing | Read the handler's checks and the specs: is there a rule that could refuse it? | a command that only records something that already happened outside | "Can `EnableRepository` ever be refused? When?" | Canon (soft) [WEM: Commands, specs show how a command can and can't succeed]; [D-CS] · model |
| **Decision read from a view** | a command's handler, or its spec's *given*, depends on a view | Is the value passed in from the trigger (fine), or does the handler query a read model to decide? | values the trigger passes as parameters, including a translation's [WEM: Translation]; a to-do list as an automation's *given* | "The decision to publish reads `PublishAttemptStatus`. Could that be out of date when it decides?" | Adjacent [GY]; Practitioner [Dilger] · design |
| **Command sends command** | a handler that issues another command directly | Is it hidden orchestration, or one decision split across functions? | — | "After `SyncFromRegistry`, the handler calls `CreateConnector`. Should the system take that step from a to-do list?" | Canon-derived [CS automation pattern] · design |
| **One action, many commands** | one screen action issuing three or more commands in sequence | Does the user have one intention that the front end is orchestrating? | a console with independent buttons | "Is 'Save' one decision, or three the screen strings together?" | Practitioner [D-AP] bed · both |

## Events

| Smell | Signal | Check before flagging | Legitimate when | Question | Provenance · target |
|---|---|---|---|---|---|
| **One fact, several sources** | the same event stored by more than one command (`model.py check --observe` lists them, outcomes that only scenarios show included) | Is it one fact reached in several ways, or different facts sharing a name? Compare what each command means and the fields each fills. | one command repeated in the story; alternative entry points to the same decision | "`ConnectorDeleted` is stored by an admin's delete, the registry sync and three clean-ups. Is that one fact for the business, or five?" | Practitioner (an event is ideally the effect of one slice) · both |
| **Data change, not a fact** | Created/Updated/Changed/Deleted/Saved + entity; `<Field>Updated` | **Why** did it change? Look for the business reasons in callers, UI labels and specs: several reasons behind one event confirm it. | the business itself says it (an account is *created*, a customer *registered*) | "What are the reasons a connector gets 'updated'? Would the business name them differently?" | Canon-derived [CS: name what happened for the business]; [OD] state obsession; [DC] · both |
| **One event per field** | three or more events of one entity differing only by a property, one or two fields each | Do the fields change together for one reason? | a field whose change means something by itself and starts work (`EmailChanged`) | "Do name, URL and method change for separate reasons, or as one edit?" | Adjacent [OD] property sourcing · both |
| **Event with a kind inside** | a field named type, kind, status, action, mode with a fixed set of values; or a catch-all name (`StatusChanged`) | Do readers branch on that field? Read the views and processors that consume it. | the values are data the business treats alike (a currency, a language) | "`MessageAdded` carries role user or assistant. Do readers treat those as different facts?" | Adjacent [OD] · both |
| **Computed, not decided** | Calculated, Computed, Total; every field derivable from earlier events | Was it a decision fixed at a moment (a quote, a price lock), or arithmetic a view could do? | a value the business committed to at that time | "Is the total a promise made at that moment, or something to work out when shown?" | Practitioner (tooling checklists) · model |
| **Ids only** | payload of ids and timestamps while a reader needs more | Do readers go back and query for the rest? | personal data kept out on purpose; large payloads | "What must a reader look up after `WidgetPublished`, and where?" | Adjacent [OD] clickbait event; canon-derived (completeness) · both |
| **Request dressed as a fact** | an event phrased as a request or need, with exactly one reader that always sends one command | Is it a fact about the customer (`RefundRequested` is), or an instruction to another part? | a real request someone made | "Is `SyncRequested` something that happened, or a way of telling the sync to run?" | Adjacent [OD] passive-aggressive event · design |
| **Another part's state inside** | many fields whose origin is another lane's events | Do we copy to avoid asking, or because readers need it? | a few fields added on purpose so readers needn't call back [MV fat event, a pattern] | "Why does `ConnectorCreated` carry the repository's details?" | Adjacent [MV], [OD] · design |

## Views

| Smell | Signal | Check before flagging | Legitimate when | Question | Provenance · target |
|---|---|---|---|---|---|
| **View that decides** | a view that refuses, stores or triggers | Read what the code calls a projection or query: does it write or reject? | — (views are passive [WEM: Views]) | "`ActiveContext` drops older turns. Is that a decision that should be a fact?" | Canon [WEM: Views] · both |
| **Shared view** | a view read in more than one slice (`model.py check --observe` lists them), or with a catch-all name (Lookup, All…, …Data) | What does each reader need from it: the same question, or different ones answered by one table? | the readers ask the same question at different moments (the canon's repeated step [WEM: Flat Cost Curve]) | "The chat and the replay both read `ConversationHistory`. Do they need the same thing from it?" | Practitioner [Dilger: a read model per slice, named for it; reuse couples slices]; canon allows a repeated view [WEM: Flat Cost Curve] · both |
| **One view, many questions** | fed by six or more event types, or from three or more lanes | Which questions does each reader ask of it? | a dashboard whose one question really spans them | "Do the editor and the list need the same things from `ConnectorDetail`?" | Practitioner [D-AP] right chair; [D-CS] a read model answers one question · both |
| **Nobody asks** | a view no screen, processor, report or API reads | Search for readers first. | — | "Who looks at `ConnectorStatistics`?" | Practitioner [D-CS] no question, no read model · both |
| **Column from elsewhere** | a view reading an event that only fills in one column of rows it doesn't own | Could the row-creating event carry that value? | the value changes and readers must see the change | "Must every rename of a repository touch the connector list?" | Practitioner (tool authors) · design |

## Automations

| Smell | Signal | Check before flagging | Legitimate when | Question | Provenance · target |
|---|---|---|---|---|---|
| **Processor that decides** | conditions in the processor; one processor choosing between commands by data | Read the saga, subscriber or job: where is the rule? The method wants "what is on the list" in the to-do view and "is it allowed" in the command. | outside Event Modeling, sagas that decide are accepted practice (Particular's guidance); say so, and ask rather than assert | "The sync job decides create, update or delete. Should the to-do list say what to do for each connector?" | Canon [CS: no business logic in the automation] · both |
| **Never done** | no outcome of the processor's command takes the item off its to-do list: the list has no scenario that empties it | Trace each outcome event to the list, failures included. | — | "What takes a source off `SourcesAwaitingConnectorSync` when the sync fails?" | Canon [CS], [WEM: Automation] · both |
| **Stuck on failure** | the processor's command has no failure outcome that removes or parks the item | Read retry and error handling. | retries are bounded and visible elsewhere | "What happens to a publish that keeps failing?" | Practitioner (agent-skill checklists) · both |
| **Answer not kept** | a processor calls an outside system and stores nothing about the reply | Is the reply used and then lost? | the reply carries nothing the business needs | "The registry answers with connector definitions. Do we keep what it said?" | Canon [WEM: Automation, the reply is translated into an event we store] · both |
| **One status, many workers** | a status field driving three or more processors; a long-lived process object | Is one object orchestrating several parts' work? | — | "Does `PublishAttemptStatus` run the whole pipeline? Could each step have its own list?" | Practitioner [Dilger]; Adjacent [UD] · design |
| **Clock with no trace** | a scheduled job with no to-do list and no fact marking time | What makes work due? | the canon lets processors poll from time to time [WEM: Automation] | "What makes a call count 'old', and where would someone see that it's due?" | Adjacent [MV passage of time event] · both |

## Between domains and parts

Look at both ends: what crosses, and what the other side does with it. With the other domains on the same board, their outlines say.

| Smell | Signal | Check before flagging | Legitimate when | Question | Provenance · target |
|---|---|---|---|---|---|
| **Translated in name only** | an event of ours that repeats an outside system's event: its name, its payload, its technical ids | What does the fact mean to us? Do our rules or screens depend on the other system's structure? | the outside word is the domain's own word too | "`PushRoutedToTenant` reaches us and we store it as it is. What would we call that fact ourselves?" | Canon [WEM: Translation, a form more familiar in our own system] · both |
| **Private events on the outside** | another part consumes events not meant as public, or public and internal events are identical | Would an internal change break them? | one team owns both sides | "Would renaming `MessageAdded` break the page editor?" | Adjacent [MV explicit public events] · design |
| **Back and forth** | two parts each translating the other's events in a cycle, or many crossings between one pair | Count crossings against each part's size; read what crosses. | a real conversation between two responsibilities | "Connectors and Source Control exchange six kinds of events. Are they one part?" | Adjacent [UD] · design |
| **Writing another's facts** | a command of one part storing an event in another part's lane | Who owns the fact? | — | "Why does the sync write `RepoResyncRequested`?" | Canon-derived [WEM: 6, autonomous parts] · design |
| **Needs everyone** | a spec's *given* drawing on three or more parts | Is the decision spread across teams? | the slice is where those parts truly meet | "This decision needs facts from four parts. Who owns it?" | Canon-derived [WEM: Strong Contracts, steps coupled only by contract] · design |
| **Sensitive data crossing** | personal or secret fields flowing into another part's events or views | Is the crossing intended and protected? | — | "Does the page editor need the admin's email?" | Canon (as a benefit) [WEM: Security] · both |

## Specs and fields

| Smell | Signal | Check before flagging | Legitimate when | Question | Provenance · target |
|---|---|---|---|---|---|
| **All the rules in one place** | one slice holding half or more of the specs while most have none | Are rules missing elsewhere, or is this slice doing everyone's work? | a small model | "Almost every rule lives in `RecordTurn`. Which belong to other steps?" | Practitioner [D-AP] shelf · both |
| **Flag instead of facts** | boolean or status fields set by one generic event | Which distinct things happen behind each value? | — | "What happens for a connector to become 'unsafe'?" | Adjacent [OD] · both |
| **Field that goes nowhere** | a command parameter stored on no event; an event field read by nothing | Search for readers before flagging. | audit fields kept on purpose | "What is `effort` used for after it's sent?" | Canon [WEM: Completeness Check] · both |
| **Made-up examples** | spec values such as foo, test, 123 | — | — | "What would a real message look like here?" | Canon [CS: realistic data] · model |

## What an as-is model typically reveals

When the model was extracted from code, these combinations point at the code's design, and the finding is for the team, never a reason to redraw the model to hide it:

- **Data-entry commands with data-change events per entity** → a CRUD service; the tasks behind the form are lost.
- **View fields with no origin event; `???` facts recorded without a class** → state changed by direct updates, batch jobs or database triggers.
- **`???` facts that happen but nothing records** (failures, cancellations, refusals that end in a log line) → the system can't later say what happened; whether each should become a recorded fact is the team's decision.
- **A fact recorded by overwriting the value before it** → the history is lost from then on, and the model shows where [TS]. Ask who will want to know what it was.
- **Processor that decides; one status, many workers** → business logic in sagas, handlers or jobs.
- **Command sends command** → orchestration hidden in handlers.
- **Decision read from a view** → read models used for write decisions.
- **Two parts reading or feeding the same view** → a shared table between them.
- **One endpoint storing many kinds of events by mode** (several intentions in one command) → a handler with a type switch.

Mark each with its evidence in the report, and separate what the extraction may have drawn wrongly (say so, and check the code again) from what the code really does.

## Sources

- [WEM] Adam Dymitruk, *Event Modeling: What is it?* https://eventmodeling.org/posts/what-is-event-modeling/
- [TS] Adam Dymitruk, *Event Modeling Traditional Systems* https://eventmodeling.org/posts/event-modeling-traditional-systems/
- [CS] *Event Modeling Cheat Sheet* (Sebastian Bortz) https://eventmodeling.org/posts/event-modeling-cheatsheet/
- [D-AP] Martin Dilger, *Event Modeling anti-patterns* https://eventmodelers.ai/docs/blog/event-modeling-anti-patterns/
- [D-CS] Martin Dilger, cheat sheet, with his modeling rules https://eventmodelers.ai/cheatsheet/
- [OD] Oskar Dudycz: one or more events https://event-driven.io/en/one_or_more_event_that_is_the_question/ · state obsession https://event-driven.io/en/state-obsession/ · property sourcing https://event-driven.io/en/property-sourcing/ · clickbait event https://event-driven.io/en/clickbait_event/ · passive-aggressive events https://event-driven.io/en/passive_aggressive_events/
- [GY] Greg Young, *CQRS Documents* (task-based UI) https://cqrs.wordpress.com/wp-content/uploads/2010/11/cqrs_documents.pdf
- [MV] Mathias Verraes, patterns for decoupling https://verraes.net/2019/05/patterns-for-decoupling-distsys-fat-event/ · https://verraes.net/2019/05/patterns-for-decoupling-distsys-explicit-public-events/
- [DC] Derek Comartin, event sourcing do's and don'ts https://codeopinion.com/event-sourcing-tips-dos-and-donts/
- [UD] Udi Dahan, talks on service boundaries https://particular.net/videos/finding-service-boundaries-illustrated-in-healthcare
- On smells as prompts, not verdicts: Martin Fowler, *CodeSmell* https://www.martinfowler.com/bliki/CodeSmell.html

Thresholds in the signals (three, six, half) are starting values of this plugin, not from any source.
