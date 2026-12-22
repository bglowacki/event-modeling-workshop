# Rulebook

The rules a model is checked against: by the workshop's critique, by `inverse-event-modeling` while it reconciles, and by `event-model-review`. Each rule has a name to cite.

A rule is broken by **what the model shows**. A sign that needs looking into first (what someone wanted, what the code does) is a **smell**, judged case by case by `event-model-smells` from [`SMELLS.md`](SMELLS.md): a command with several intentions, data-change events, a processor that decides. No sign is in both.

Two parts, never mixed:

- **The method:** rules that follow from [`PATTERNS.md`](PATTERNS.md); each cites its source there.
- **Extension:** what the skills add because they extract from code and specs, because a workshop keeps decisions with the user, and because one board serves a whole project. These are not Event Modeling. They live outside the model (the findings, the status strip, summary cards, the Landscape, the reports), with four exceptions that sit in the blueprint and are drawn so they can't be mistaken for the method's elements: `???` placeholders, action pills on wireframes, reference copies of another workflow's events, and `(from code)` on a lane's name. They never change how the method's elements connect.

## The method

### Events

- **Not a state change:** a read, lookup, view or telemetry (logs, metrics, alerts) drawn as an event. [WEM: 1] Having seen something is an event only where someone must be able to prove it (who opened a medical record).
- **Not business language:** an event, command or view named in technical terms (`WebhookReceived`, `RowInserted`) rather than for the business. [CS]
- **No destination:** an event whose information goes nowhere: no view reads it, and no scenario has it as a *given*. An outcome that appears only in a scenario's *then* counts too. [WEM: Completeness Check] Keeping one for audit is a decision, recorded as such.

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
- **Workflow index, summary cards and Landscape:** kept in step with the model (`BOARD.md` → What the board must answer). Missing or stale is *fixable*.
- **Split workflow:** a workflow that starts from another's command, holds only another's failure outcomes, or shares more than half its slices with another; merge them.
- **Hand-drawn copy:** another workflow's event drawn as a full event card, or a reference copy drawn or edited by hand; reference copies come only from `layout.py`.
- **Variant as a moment:** a step drawn again on the timeline for a variant (a different *given*) instead of a spec.
- **Alternative outcome as a column:** in a slice that has specs, an event a command stores only under a condition drawn in the timeline though nothing reads it; it belongs in the *then* of its own scenario (`BOARD.md` → Blueprint).
- **Blocks unasked:** a region drawn as a block per workflow though the user didn't ask for it; the method tells one story on one timeline.
- **Code part lanes:** an as-is model shows the code's parts as `(from code)` event lanes until Apply Conway's Law confirms or corrects them; a mismatch between code parts and event clusters is a finding.

### Workshop (`event-modeling-workshop`)

- **Settling names:** when reviewing an extracted step, each naming note is settled with the user; the card takes the business name, and the glossary (via `domain-modeling`) records which code class it corresponds to, so later extraction runs still match it.
- **Draft specs:** extracted Given/When/Then specs are drafts until the workshop has reviewed them together with the user, as the method writes specs collaboratively [WEM: 7].
- **Open question:** a business decision the user hasn't made yet.
- **Assumption:** a provisional answer to an open question that blocks the current step.

### Board tooling

- **Hand-placed layout:** on a Whiteboard, a region's elements not placed by `layout.py` (moved by hand, or drawn without it); fixed by running the script on the region's model. Fields on blueprint cards and notes on the blueprint are fixed the same way.
- **Unreadable board:** only for what is placed by hand (title, legend, Landscape) and for HTML boards: overlaps, a container not holding its contents, arrows that can't be followed.
