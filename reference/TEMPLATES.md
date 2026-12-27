# Templates: what a slice holds

One per pattern ([`PATTERNS.md`](PATTERNS.md) → The four patterns), to copy into the outline and fill in. `model.py template <pattern>` prints one.

- **Every `<<blank>>` goes:** the save gate stops for one that is left. A line you don't need goes too.
- **A note** is a line of its own, right under the line it is about and indented under it, never under a spec: `- ? <question>`, `- Assumed: <what>`, `- ! Gap: <what is missing>`.
- **A part nobody can name yet** is `??? <what is missing>`, such as `screen ??? Who confirms it? (Manager)`, with a question under it.

| What is asked for | Template |
|---|---|
| somebody does something, and something is different afterwards | state change |
| somebody wants to see, find, print or export something | state view |
| the system does something by itself, because something happened or didn't | automation |
| we have another system do something | automation, with `calls` |
| a third party tells us something, and a rule of ours depends on it | translation |
| another domain of ours tells us something, and a rule of ours depends on it | state change, with its event as a `given` |
| another system tells us something, and we only show it | state view, fed by its event |

## State change

```markdown
### <<What somebody does>> [planned]
- command <<Do something>> {<<field>>: <<example>>}
  - ? <<What only the user can decide>>
  - screen <<Its title>> (<<Person>>): <<field>>, <<field>> [<<Button>>]
  - event <<Something done>> {<<field>>: <<the same example>>}
- spec <<It works>>
  - given <<Event that comes first>>
  - when <<Do something>>
  - then <<Something done>>
- spec <<It can't be done>>
  - given <<Event that stands in its way>>
  - when <<Do something>>
  - then refused: <<why, in business words>>
```

- One command a slice. What else can be done, even on the same screen, is a slice of its own.
- Sent without a screen: `caller <person or system>: POST /orders`.
- A value that is worked out on the way says from what: `fee: 24 € ← the daily price for 2 days`.
- An event of another domain that a scenario is given, and that no view here reads yet, stands at the margin before the command: `- event Order placed (Ordering) {order: o-1}`.
- The event is recorded for something: a view has it under `from`, a scenario as a `given`, or another domain takes it in.

## State view

```markdown
### See <<what>> [planned]
- view <<What it shows>> {<<field>>: <<example>>}
  - Assumed: <<What you took for granted>>
  - from <<Event that puts something there>>
  - screen <<Its title>> (<<Person>>): <<field>>, <<field>>
- spec <<Something is there>>
  - given <<Event that puts something there>>
  - then <<What it shows>>
- spec <<It is no longer there>>
  - given <<Event that puts something there>>
  - given <<Event that takes it away>>
  - then <<What it shows>> {only none}

### See <<what>> [planned]
- view <<What it shows>>
  - from <<Event that takes it away>>
  - screen <<Its title>> (<<Person>>): <<field>>, <<field>>
```

- Seeing, printing or exporting changes nothing, so it has no command and no event.
- **Every event a scenario is given has its arrow to the view.** `from` takes only what happened earlier on the timeline, so for a later event the slice stands there again: its second part goes after the slice that stores that event, with a `from` for each such event so far, no fields and no specs. What nothing takes away needs neither that part nor the last scenario.
- A field has the example of the event it comes from. When the examples can't show it, write it down: `total: 36 € ← the sum of the items`. When nothing records it: `phone: 555-01 ← ?`, with a question.

## Automation

```markdown
### <<What the system does>> [planned]
- view <<What is still to do>> {<<field>>: <<example>>}
  - ? <<What only the user can decide>>
  - from <<Event that puts a row on the list>>
- command <<Do something>> {<<field>>: <<example>>}
  - processor <<What the system does>> reads <<What is still to do>>
  - event <<Something done>> {<<field>>: <<example>>}
- spec <<A row waits>>
  - given <<Event that puts a row on the list>>
  - then <<What is still to do>>
- spec <<A row that is done no longer waits>>
  - given <<Event that puts a row on the list>>
  - given <<Something done>>
  - then <<What is still to do>> {only none}
- spec <<What waits is done>>
  - given <<What is still to do>>
  - when <<Do something>>
  - then <<Something done>>
```

- The event of its own command takes the row off the list. It happens later, so only the spec says so, never a `from`. Whatever else takes a row off gets such a spec too.
- The to-do list may have a slice of its own, right before this one, with the scenarios that end with it. Do as the board does, and keep to one way.
- When a third party does it: `processor <name> reads <list> calls <system>`, with the system in `third parties:` at the top. The command says what we ask for, and with which fields; its event is what we record of that. An answer that comes later, as a message of its own, is a translation.
- When another domain of ours does it, the command and its event stand there. Here the slice ends with the processor, under its list: `processor <name> calls <domain>`, with the domain in `outside:` at the top.
- Time that passes is no event. When the list depends on it (a due day is over), a spec's title says so, and a note under the view.
- `system: <domain> (system)` at the top names the lane the processors stand in.

## Translation

```markdown
### <<What we take in>> [planned]
- event <<What the other system says>> (<<System>>) {<<field>>: <<example>>}
  - Assumed: <<What you took for granted about their message>>
- view <<What is still to take in>> {<<field>>: <<example>>}
  - from <<What the other system says>>
- command <<Record it>> {<<field>>: <<example>>}
  - processor <<What we take in>> reads <<What is still to take in>>
  - event <<What it means for us>> {<<field>>: <<example>>}
- spec <<A message waits>>
  - given <<What the other system says>>
  - then <<What is still to take in>>
- spec <<A message that is taken in no longer waits>>
  - given <<What the other system says>>
  - given <<What it means for us>>
  - then <<What is still to take in>> {only none}
- spec <<What waits is taken in>>
  - given <<What is still to take in>>
  - when <<Record it>>
  - then <<What it means for us>>
```

- The system stands in `third parties:` at the top. What another domain of ours says needs this only when it makes us do something by ourselves, and that domain stands in `outside:`.
- Commands rest on our event: their *given* is what it means for us, never what the other system says.
- One such view reads one third party.
- `system: <domain> (system)` at the top names the lane the processors stand in.
