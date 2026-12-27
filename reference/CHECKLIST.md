# Rulebook

The rules a model is checked against: by the workshop's critique, by `inverse-event-modeling` while it reconciles, and by `event-model-review`. Each rule has a name to cite.

A rule is broken by **what the model shows**. A sign that needs looking into first (what someone wanted, what the code does) is a **smell**, judged case by case by `event-model-smells` from [`SMELLS.md`](SMELLS.md): a command with several intentions, data-change events, a processor that decides. No sign is in both.

Two parts, never mixed:

- **The method:** rules that follow from [`PATTERNS.md`](PATTERNS.md); each cites its source there.
- **Extension:** what the skills add because they extract from code and specs, because a workshop keeps decisions with the user, and because one board serves a whole project. These are not Event Modeling. They live outside the model (the findings, the status strip, summary cards, the Landscape, a page's slice map and its Focus, the reports), with four exceptions that sit in the blueprint and are drawn so they can't be mistaken for the method's elements: `???` placeholders, action pills on wireframes, reference copies of another workflow's events, and `(from code)` on a lane's name. They don't change how the method's elements connect, but for one rule, *Direct read* (`GATE.md`).

Some rules of the extension stand where they are needed: those that only the script judges, about names and about both ends of what crosses, in [`GATE.md`](GATE.md); those for a model from code in [`EXTRACTION.md`](EXTRACTION.md); a Whiteboard's in [`WHITEBOARD.md`](WHITEBOARD.md) → Board tooling.

### What the script holds

`model.py` knows these rules, so nobody has to go through a change for them:

- **Stopped:** a change that breaks one of these doesn't get through the save gate (`GATE.md`), once its workflow has come to that step: No trigger, Broken chain, No to-do list, Bypassed to-do list, No source, Screen without view, Untraced field (of a view), Implausible order, Several state changes in one slice, More than one command per processor, Split step, Missing translation, Two sources in one translation, Lane by card type, Spec not tied to one element, Wrong spec form. Branching can't be written at all.
- **Pointed out** after the save, where the change brought it: No destination, Missing spec, Unlinked action, a view that nobody reads (Broken chain), an event's field that no command brings and a screen's that is like nothing there (Untraced field), a scenario that tells another story than the arrows, automations drawn in two ways, a rule that rests on another domain's event, and what the change took out of something that is still there.

These take a reader: Not a state change, Not business language, Read as command, Events not split by ownership. So does whatever stood there before a change, because that stops nobody: `model.py check` warns of it, its `--observe` points it out, and `model.py fields` names each field without a source.

## The method

### Events

- **Not a state change:** a read, lookup, view or telemetry (logs, metrics, alerts) drawn as an event. [WEM: 1] Having seen something is an event only where someone must be able to prove it (who opened a medical record).
- **Not business language:** an event, command or view named in technical terms (`WebhookReceived`, `RowInserted`) rather than for the business. [CS]
- **No destination:** an event whose information goes nowhere: no view reads it, and no scenario has it as a *given*. An outcome that appears only in a scenario's *then* counts too, and another domain on the board that takes the event in is a destination. [WEM: Completeness Check] Keeping one for audit is a decision, recorded as such: `Accepted: <event> · nothing reads it · <why>`.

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
- **Missing translation:** a third party's event used as a *given* in our scenarios, or wired straight into a command or a ⚙. A view of ours that only shows it, or passes its values on as parameters, is the method's simple translation and breaks nothing. [WEM: Translation], [CS] Another domain of ours isn't one: the method has it as a swimlane of the same blueprint [WEM: 6], so a rule may rest on its event.
- **Two sources in one translation:** a translation's view reading events of more than one third party. [CS]

### Slices and timeline

- **Several state changes in one slice:** one slice holding more than one command or more than one view. [CS], [WEM: 3.1]
- **Split step:** the same command drawn as several slices (one per trigger, per outcome or per screen state), when a later use is that step repeated [WEM: Flat Cost Curve]. One view read under several slice names is the smell *Shared view*.
- **Implausible order:** an element before what it depends on, or an arrow pointing back in time (a retry wired back to an earlier command); the step is repeated forward, or the retry stays in the command's specs. [WEM: 2]
- **Branching:** a workflow's timeline splits; a workflow tells one story, and what doesn't follow from it is another workflow. [WEM: The Model That Works]
- **Broken chain:** an element not connected as its pattern requires: a command with no event, an event no command or translation produces, a processor with no command, unless it calls another domain of ours, where the command stands. [CS], [WEM: Automation, Completeness Check]

### Swimlanes

- **Lane by card type:** a swimlane named after a kind of box ("Commands", "Events") instead of the people, systems or parts it holds. [WEM: 3.1, 6]
- **Events not split by ownership:** after Apply Conway's Law, events not grouped into the autonomous parts teams own. [WEM: 6]

### Specs

- **Spec not tied to one element:** a Given/When/Then that covers several commands or views, or none. [WEM: 7]
- **Missing spec:** a command or view without a spec; a view that is only a translation needs none. [WEM: 7, Translation]
- **Wrong spec form:** a spec not in its pattern's form (`PATTERNS.md` → Given/When/Then). [WEM: Commands, Views, Automation]

## Extension

Not Event Modeling. Used by the skills, kept outside the model.

### The project board (all skills)

- **Slice status:** every slice says whether it is planned, in progress or done. A slice marked *done* that the code doesn't have, or one the code has that is marked *planned*, is a drift. Changing a *done* slice makes it *planned* again: a changed step is a new version, so new work [WEM: Change Management].
- **Unchecked change:** an outline on the board that isn't as its last save left it: `model.py check` says so, and so does the page. Nobody knows yet what it broke or lost, so it is *fixable* before anything else in that domain (`GATE.md` → A change past the gate).
- **Workflow index, summaries and Landscape:** kept in step with the model (`BOARD.md` → What the board must answer). Missing or stale is *fixable*.
- **Split workflow:** a workflow that only tells how another one fails, is cancelled or doesn't happen, even when it has commands of its own; or one that starts from another's command, or shares more than half its slices with one. Merge the two.
- **Variant as a moment:** a step drawn again on the timeline for a variant (a different *given*) instead of a spec.
- **Alternative outcome as a column:** in a slice that has specs, an event a command stores only under a condition drawn in the timeline though nothing reads it; it belongs in the *then* of its own scenario (`BOARD.md` → Scenarios).

### Between domains (all skills)

`model.py check` compares both ends of what crosses from one domain to another, and names each **end without a match** ([`GATE.md`](GATE.md) → Between domains). These rules take a reader:

- **Unexplained name:** a name that isn't a domain on the board is one of three things, and the outlines say which, so that the Landscape can. Go by what the code shows:
  - **a part of our own system:** its code is in the project's repositories, or in another one of the same product. It stays in `outside:`, and is *not modeled here* until it has an outline;
  - **a third party:** somebody else runs it, and we reach it through its public API, its SDK or its webhooks. It goes in `third parties:`;
  - **a person:** someone who runs a script or calls the API by hand. They go in `people:`, under the name they have in the other domains.

  A name that says nobody, such as *Outside caller* or *Client*, is a question: who calls? So is a name the code doesn't settle. For the reviewer; the script takes the outlines at their word, and `model.py page` lists what is *not modeled here*.
- **Only in prose:** a workflow's *Talks to* line names a system that the outline never uses: no event in its lane, no `calls`, no `caller`. The Landscape can't show it. This one is for the reviewer; the script doesn't read prose.
- **One name, two people,** or **One person, two names:** the Landscape takes names as they are, so *Manager* in two domains is one person, and *Client* and *Customer* are two. Compare their screens: do they show two jobs under one name (one runs a restaurant, the other gives out the shipments), or one job under two names? It is a *decision* to ask about, unless a source says who is who; then it is *fixable* with `model.py rename`. For the reviewer too; the script doesn't judge names.

### Workshop (`event-modeling-workshop`)

- **Open question:** a business decision the user hasn't made yet.
- **Assumption:** a provisional answer to an open question that blocks the current step.
