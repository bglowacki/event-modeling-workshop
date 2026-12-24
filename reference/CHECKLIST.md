# Rulebook

The rules a model is checked against: by the workshop's critique, by `inverse-event-modeling` while it reconciles, and by `event-model-review`. Each rule has a name to cite.

A rule is broken by **what the model shows**. A sign that needs looking into first (what someone wanted, what the code does) is a **smell**, judged case by case by `event-model-smells` from [`SMELLS.md`](SMELLS.md): a command with several intentions, data-change events, a processor that decides. No sign is in both.

Two parts, never mixed:

- **The method:** rules that follow from [`PATTERNS.md`](PATTERNS.md); each cites its source there.
- **Extension:** what the skills add because they extract from code and specs, because a workshop keeps decisions with the user, and because one board serves a whole project. These are not Event Modeling. They live outside the model (the findings, the status strip, summary cards, the Landscape, a page's slice map and its Focus, the reports), with four exceptions that sit in the blueprint and are drawn so they can't be mistaken for the method's elements: `???` placeholders, action pills on wireframes, reference copies of another workflow's events, and `(from code)` on a lane's name. They never change how the method's elements connect.

### What the script holds

`model.py` knows these rules, so nobody has to go through a change for them:

- **Stopped:** a change that breaks one of these doesn't get through the save gate (`MODEL.md`), once its workflow has come to that step: No trigger, Broken chain, No to-do list, Bypassed to-do list, No source, Screen without view, Untraced field (of a view), Implausible order, Several state changes in one slice, More than one command per processor, Split step, Missing translation, Two sources in one translation, Lane by card type, Spec not tied to one element, Wrong spec form. Branching can't be written at all.
- **Pointed out** after the save, where the change brought it: No destination, Missing spec, Unlinked action, an event's field that no command brings (Untraced field), a scenario that tells another story than the arrows, and what the change took out of something that is still there.

These take a reader: Not a state change, Not business language, Read as command, Events not split by ownership. So does whatever stood there before a change, because that stops nobody: `model.py check` warns of it, and `model.py fields` names each field without a source.

## The method

### Events

- **Not a state change:** a read, lookup, view or telemetry (logs, metrics, alerts) drawn as an event. [WEM: 1] Having seen something is an event only where someone must be able to prove it (who opened a medical record).
- **Not business language:** an event, command or view named in technical terms (`WebhookReceived`, `RowInserted`) rather than for the business. [CS]
- **No destination:** an event whose information goes nowhere: no view reads it, and no scenario has it as a *given*. An outcome that appears only in a scenario's *then* counts too, and another domain on the board that takes the event in is a destination. [WEM: Completeness Check] Keeping one for audit is a decision, recorded as such.

### Commands

- **Read as command:** a request that only reads, drawn as a command; reads are views. [CS]
- **No trigger:** a command no screen, outside caller or processor sends. [CS]
- **Unlinked action:** an action on a wireframe that changes state but leads to no command. [WEM: 4]

### Views

- **No source:** a view no event feeds, or that uses an event the model doesn't have. [CS]
- **Screen without view:** a screen showing data no view provides. [WEM: 5]
- **Untraced field:** a screen or view field with no origin, or an event field with no origin in a command. [WEM: Completeness Check]

### Automation and translation

- **No to-do list:** a processor that reads no view. [CS]
- **Bypassed to-do list:** an event wired straight into a processor instead of through the view it reads. [CS]
- **More than one command per processor:** a ⚙ sending several commands. The pattern has one, so a processor that does several things appears once per command, each in its own slice. [CS]
- **Missing translation:** an outside system's event used as a *given* in our scenarios, or wired straight into a command or a ⚙. A view of ours that only shows it, or passes its values on as parameters, is the method's simple translation and breaks nothing. [WEM: Translation], [CS]
- **Two sources in one translation:** a translation's view reading events from more than one source system. [CS]

### Slices and timeline

- **Several state changes in one slice:** one slice holding more than one command or more than one view. [CS], [WEM: 3.1]
- **Split step:** the same command drawn as several slices (one per trigger, per outcome or per screen state), when a later use is that step repeated [WEM: Flat Cost Curve]; or one automation cut into a slice for its to-do list and another for its command [CS]. One view read under several slice names is the smell *Shared view*.
- **Implausible order:** an element before what it depends on, or an arrow pointing back in time (a retry wired back to an earlier command); the step is repeated forward, or the retry stays in the command's specs. [WEM: 2]
- **Branching:** a workflow's timeline splits; a workflow tells one story, and what doesn't follow from it is another workflow. [WEM: The Model That Works]
- **Broken chain:** an element not connected as its pattern requires: a command with no event, an event no command or translation produces, a processor with no command (its own, or the outside system it calls). [CS], [WEM: Completeness Check]

### Swimlanes

- **Lane by card type:** a swimlane named after a kind of box ("Commands", "Events") instead of the people, systems or parts it holds. [WEM: 3.1, 6]
- **Events not split by ownership:** after Apply Conway's Law, events not grouped into the autonomous parts teams own. [WEM: 6]

### Specs

- **Spec not tied to one element:** a Given/When/Then that covers several commands or views, or none. [WEM: 7]
- **Missing spec:** a command or view without a spec; a view that is only a translation needs none. [WEM: 7, Translation]
- **Wrong spec form:** a spec not in its pattern's form (`PATTERNS.md` → Given/When/Then). [WEM: Commands, Views, Automation]

## Extension

Not Event Modeling. Used by the skills, kept outside the model.

### The outline (all skills)

What a line names has to stand somewhere, and mean one thing. `model.py check` warns of these, and a change that adds one doesn't get through the save gate (`MODEL.md`).

- **Unknown name:** a view's `from`, a scenario's *given* or *when*, or a written source names something the model doesn't have. Also a scenario's *then* and a system after `calls`, when the name is nearly that of something there: else it is an outcome that only its scenario tells, or a system nobody has named yet.
- **Unknown field:** a scenario or a written source gives an element a field it doesn't have. A field that is nothing like the element's own ones is taken for one that this scenario alone tells.
- **Unlisted lane,** or **Unknown status:** a person or a part that no line at the top lists; a status other than *planned*, *in progress* and *done*.
- **Two under one name:** an event and a view called the same, two workflows, or two scenarios of one slice.
- **One thing, two names:** a new command, view, event or slice whose name is almost one that stands there already. A step that comes again keeps its name. Only the save gate names it, because only a change shows which of the two is new; when they really are two things, say `--open`.
- **Unclear name:** a heading that says what kind of thing it is (`Journey: …`, `Slice: …`), or a name with an arrow in it (`Order -> Shipment`). Arrows and journeys aren't written: they follow from the lines (`MODEL.md` → The outline).

### Extraction (`inverse-event-modeling`)

- **Drift:** an element in only one of spec and code, or in a pending change. It is filed as a drift note in the findings and in the report, never as a mark on the element.
- **As-is fact without a class:** something that **happens** in the code and that the business or a user would notice or care about (a reply cancelled, a reply that failed, a message refused as too large, settings discarded), with no event class for it. The method counts it as an event, stored or not [TS]; in a code base that does record events, the missing class is worth seeing. So it is drawn as a `???` card named in business terms, at the point of the story where it happens, with one note saying how the code treats it:
  - `! Naming: recorded, but without an event class` when the code stores it (a row, a flag, a deletion);
  - `! Gap: happens, but nothing records it` when it ends in a log line, a metric or an error response only. This is a finding about the system, not a reason to leave the fact off the board.
- **A system with no events at all** (it stores state) has every fact without a class, so a mark on each would say nothing. Draw the facts it stores as plain events, named in business terms [TS], and say once, in a note about the whole domain, that the system keeps state and not events. `???` stays for what nothing stores.
- **Not drawn:** technical steps and bookkeeping nobody outside the code would name (a cache refreshed, a retry attempted, a counter or timestamp updated, a token total), and an event class nothing ever raises (it doesn't happen: one note says so).
- **Gap:** something a source says must exist (a spec, a requirement, a screen that shows it) but the code doesn't do: a `???` card where it belongs, plus a note.
- **Candidates:** outcomes that don't happen in the code and that no source asks for, which only *could* be facts, go into one question per workflow listing them all, never a card each.
- **Speculative placeholder:** a `???` card for something that neither happens in the code nor is asked for by a source; it belongs in the candidates question.
- **Endpoint as screen:** a wireframe drawn for an API endpoint or a dialog instead of the page that offers it. An API that outside software calls is a trigger of its own, shown with its route [CS].
- **Code name:** a deliberate deviation from the method's naming rule ([CS]: business-meaningful names). The as-is model names events, commands and views as the code's classes, because it records the system as it is, choosing a business name is a decision extraction doesn't make, and reruns and drift match elements by name. A code name that isn't business language gets a naming note (`! Naming: technical name; business name to settle`) that proposes, never decides. Business names are settled in the workshop, which then renames the card.
- **Same name across regions:** another region's event, shown in this one's lane, carries exactly the name it has in its own region and nothing more; notes about it belong there.

### The project board (all skills)

- **Slice status:** every slice says whether it is planned, in progress or done. A slice marked *done* that the code doesn't have, or one the code has that is marked *planned*, is a drift. Changing a *done* slice makes it *planned* again: a changed step is a new version, so new work [WEM: Change Management].
- **Unchecked change:** an outline on the board that isn't as its last save left it: `model.py check` says so, and so does the page. Nobody knows yet what it broke or lost, so it is *fixable* before anything else in that domain (`MODEL.md` → A change past the gate).
- **Workflow index, summaries and Landscape:** kept in step with the model (`BOARD.md` → What the board must answer). Missing or stale is *fixable*.
- **Split workflow:** a workflow that starts from another's command, holds only another's failure outcomes, or shares more than half its slices with another; merge them.
- **Hand-drawn copy:** another workflow's event drawn as a full event card, or a reference copy drawn or edited by hand; reference copies come only from `layout.py`.
- **Variant as a moment:** a step drawn again on the timeline for a variant (a different *given*) instead of a spec.
- **Alternative outcome as a column:** in a slice that has specs, an event a command stores only under a condition drawn in the timeline though nothing reads it; it belongs in the *then* of its own scenario (`BOARD.md` → Blueprint).
- **Blocks unasked:** a region drawn as a block per workflow though the user didn't ask for it; the method tells one story on one timeline.
- **Code part lanes:** an as-is model shows the code's parts as `(from code)` event lanes until Apply Conway's Law confirms or corrects them; a mismatch between code parts and event clusters is a finding.

### Between domains (all skills)

What crosses from one domain to another has two ends: an event taken in, and the domain that records it; a call, and what takes it there. The method draws one system and has no rule for this; several models on one board need it. `model.py check` compares both ends (`MODEL.md` → Checks), and calls what it finds an **end without a match**. A name is the same at both ends: the domain's own, or one of its parts'. Nothing is guessed. An event that nobody takes in breaks no rule here, and a domain that has no events, fields or commands yet isn't asked for them.

- **Event nobody sends:** a domain takes in an event that the domain it names doesn't record. When a name there is nearly the same, the check says so.
- **Field nobody sends:** our copy of another domain's event has a field that the event doesn't have there. Knowing fewer fields is fine.
- **Call nobody takes,** or **Call nobody makes:** a domain calls another in which nothing has it as `caller`, or the reverse: it stands as the `caller` in a domain that nothing of its own calls.
- **Direct read:** a domain is the `caller` of another domain's view. By the book, the other's events feed a view of its own (`PATTERNS.md` → Translation). A system without an outline here that reads a view of ours through our API makes an ordinary call.
- **One system, two names:** names of outside systems that differ only in case, spaces or punctuation.
- **Unexplained name:** a name that isn't a domain on the board is one of three things, and the outlines say which, so that the Landscape can. Go by what the code shows:
  - **a part of our own system:** its code is in the project's repositories, or in another one of the same product. It stays in `outside:`, and is *not modeled here* until it has an outline;
  - **a third party:** somebody else runs it, and we reach it through its public API, its SDK or its webhooks. It goes in `third parties:`;
  - **a person:** someone who runs a script or calls the API by hand. They go in `people:`, under the name they have in the other domains.

  A name that says nobody, such as *Outside caller* or *Client*, is a question: who calls? So is a name the code doesn't settle. For the reviewer; the script takes the outlines at their word, and `model.py page` lists what is *not modeled here*.
- **Only in prose:** a workflow's *Talks to* line names a system that the outline never uses: no event in its lane, no `calls`, no `caller`. The Landscape can't show it. This one is for the reviewer; the script doesn't read prose.
- **One name, two people,** or **One person, two names:** the Landscape takes names as they are, so *Manager* in two domains is one person, and *Client* and *Customer* are two. Compare their screens: do they show two jobs under one name (one runs a restaurant, the other gives out the shipments), or one job under two names? It is a *decision* to ask about, unless a source says who is who; then it is *fixable* with `model.py rename`. For the reviewer too; the script doesn't judge names.

An outline that is wrong about its own system is *fixable*. Where the systems really don't fit, the model is right and the finding is *as-is*: note it at the end where it shows (`! Gap: …`); the check goes on naming it until the code changes.

### Workshop (`event-modeling-workshop`)

- **Settling names:** when reviewing an extracted step, each naming note is settled with the user; the card takes the business name, and the glossary (via `domain-modeling`) records which code class it corresponds to, so later extraction runs still match it.
- **Draft specs:** extracted Given/When/Then specs are drafts until the workshop has reviewed them together with the user, as the method writes specs collaboratively [WEM: 7].
- **Open question:** a business decision the user hasn't made yet.
- **Assumption:** a provisional answer to an open question that blocks the current step.

### Board tooling

- **Hand-placed layout:** on a Whiteboard, a region's elements not placed by `layout.py` (moved by hand, or drawn without it); fixed by running the script on the domain's outline. Fields on blueprint cards and notes on the blueprint are fixed the same way.
- **Unreadable board:** only for what a Whiteboard has placed by hand (title, legend, Landscape): overlaps, a container not holding its contents, arrows that can't be followed.
