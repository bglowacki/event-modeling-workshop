# Step 6: Apply Conway's Law

Split the events into swimlanes, one per autonomous part a team can own, plus one per outside system whose events we receive. For each outside event, decide which of the two translations it needs (`PATTERNS.md` → The four patterns): a view of ours is enough when we only show it or pass it on; it becomes an event of ours, in our own words, when a rule depends on it. When an extraction left `(from code)` lanes, the step confirms or corrects them against how the events cluster.

**Coverage:** every part's events, every outside system, every inbound event type, and what we send out (a processor calling an outside system, and the reply we keep).

**Done when:** every event sits in its part's lane, every outside event is read by a translation, no scenario or command of ours leans on an outside event directly, the events passing between parts are listed, and with other domains on the board `model.py check` with their outlines gives no end without a match, or each is an open question.
