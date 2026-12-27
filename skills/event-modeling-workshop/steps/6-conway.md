# Step 6: Apply Conway's Law

Split the events into swimlanes, one per autonomous part a team can own, plus one per outside system whose events we receive. For each event of a third party, decide which of the two translations it needs (`PATTERNS.md` → The four patterns): a view of ours is enough when we only show it or pass it on; it becomes an event of ours, in our own words, when a rule depends on it. An event of another domain of ours needs none: a rule may rest on it as it is. Where many do, ask whether the two are parts of one domain. When an extraction left `(from code)` lanes, the step confirms or corrects them against how the events cluster.

**Coverage:** every part's events, every outside system, every inbound event type, and what we send out (what we ask a third party for, as a command, and what we keep of the answer).

**Done when:** every event sits in its part's lane, every third party's event is read by a translation, no scenario or command of ours leans on one directly, the events passing between parts are listed, and with other domains on the board `model.py check` on the folder gives no end without a match, or each is an open question.
