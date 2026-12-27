---
name: "event-model-review"
description: "Event model review: check a domain's region on the project board against Event Modeling's rules, fix what needs no business decision, and re-review until nothing fixable remains. Run after inverse-event-modeling or a workshop step. Its migrate brings a board up to date: a newer page, a Whiteboard moved onto a page, domains merged or taken off."
allowed-tools: Read(/${CLAUDE_PLUGIN_ROOT}/**) Bash(python3 "${CLAUDE_PLUGIN_ROOT}/reference/model.py" *)
argument-hint: "<domain> [report-only | migrate], or migrate for the whole board"
---

# Event model review

Review one domain's region on the project board against Event Modeling's rules, with an independent reviewer, then fix what can be fixed and review again, until no fixable violation remains. Business decisions are never made here: they become open questions for the user.

**Read first:** [`OUTLINE.md`](../../reference/OUTLINE.md) (how a model is written), [`MODEL.md`](../../reference/MODEL.md) (how it is read, changed and checked) and [`BOARD.md`](../../reference/BOARD.md) (how a board is found, and what it has to say). What you still have from earlier in this conversation needn't be read again. The rules are the reviewer's to read.

**Only when needed:**

- [`GATE.md`](../../reference/GATE.md): an outline was changed without a save (**Unchecked change**), or a message that stops a save or a publish isn't clear from its own words.
- [`CHECKLIST.md`](../../reference/CHECKLIST.md): a violation in the reviewer's report isn't clear without its rule.
- [`PAGE.md`](../../reference/PAGE.md): the run is a *migrate*, or the board is local (without artifacts).
- [`REVIEWER.md`](../../reference/REVIEWER.md): the reviewer's instructions, when dispatching a general-purpose agent or reviewing inline.
- [`WHITEBOARD.md`](../../reference/WHITEBOARD.md), with [`PICTURE.md`](../../reference/PICTURE.md): the board is a Whiteboard.

**In Claude Code,** spell each call of the script out: `python3 "${CLAUDE_PLUGIN_ROOT}/reference/model.py"` and what follows. Any other spelling asks the user again.

## Input

`$ARGUMENTS` is `<domain> [report-only | migrate]`, or `migrate` alone for the whole board:

- **domain**: the region to review.
- **report-only**: one review pass, no fixes; the workshop uses this so the user stays the one who changes the model.
- **migrate**: bring the board up to date. What its models say is not changed by that: only how they are grouped and drawn. Tell the user what will look different, send them a copy of the board as it is (`BOARD.md` → Hygiene), and start when they agree. Then do what applies:
  - **a page made by an older version** of this plugin: give it the newer one (`PAGE.md` → A newer page). It takes every domain's outline, and changes no more in them than which names are third parties and people, and what stands before the name of a `???` card, once the user agrees;
  - **a Whiteboard that is to become a page:** `PAGE.md` → From a Whiteboard;
  - **domains to merge,** or one to take off the board: `PAGE.md` → Merging domains, Taking a domain off;
  - **a region in an older notation:** check its outline, fix the warnings that only regroup or rename slices, and put it on the board (`MODEL.md` → Changing it).

  Then run the loop below for each region whose outline changed, unless all that changed is which names are third parties or people, or the sign before a card. That says what a name is and leaves the model as it was: `model.py check` on the folder is enough, and the review waits until the user asks for it.

## The loop

**Pass cap: 5.** This is the only place the number is set. At the cap, the loop asks the user before going on (step 4); it never runs past it silently.

**Live board only.** Every pass starts from the board as it is then. Get its files into a fresh, empty directory made for that pass: of a page, `index.html` and every domain's outline, with `model.py open` (`MODEL.md` → Changing it, step 1; for a local board without artifacts, `PAGE.md` → Local board); of a Whiteboard, what its database holds, with the outlines `convert` makes of it (`WHITEBOARD.md` → Drawing it, steps 1 and 2). The reviewer gets a copy of that directory, the fixes start from the directory itself, and both are deleted when the pass ends. Never reuse one from an earlier pass, nor a shared scratch directory.

**What a fix may do.** It puts right how the model is drawn or connected, and never changes what the model says. It goes through the save gate like any other change, and its save takes `--remove` only for what the broken rule itself says is one too many (the other half of a split step, a workflow merged into another, a wireframe that was an endpoint, an event that was a mere refusal), and never `--open`: a fix that leaves a name leading nowhere is none. What would need a flag for any other reason is a *decision*, not a fix. An **Unchecked change** comes before all fixes, and what it took out only the user can settle (`GATE.md` → A change past the gate).

1. **Locate.** Find the project board as `BOARD.md` → Finding it describes and read the domain's brief (`MODEL.md` → Reading it cheaply); its workflows' status gives the steps in scope: every step up to the one it names, be it *extracted*, *reviewed* or *agreed*. Keep the domain's outline as it is now, outside the passes' directories: the whole loop is measured against it at the end.
   *Done when:* you know the board, the region and the steps in scope, and have that copy.
2. **Review.** Dispatch a **fresh** `event-model-reviewer` agent (from this plugin; it may be listed as `event-modeling-workshop:event-model-reviewer`), giving it its copy of the pass's directory, the region, the steps in scope, this plugin's `reference/` folder path and, when the model came from code, the repository root. It has no tool that reaches the board, so without that directory it has nothing to review. On a board with other domains, it reads their outlines too, to check both ends of what crosses. Use a new reviewer on every pass, never one that has already seen this region: its independence is the point.
   - When that agent type isn't available, dispatch a general-purpose agent with the reviewer's instructions (`REVIEWER.md` in this plugin's `reference/` folder) as its brief. Only its brief keeps such an agent from the board, so see afterwards that the board still has the version this pass started from.
   - When no subagents are available at all, review inline by the same instructions, and say in the report that the review was not independent.
   - A report without its two **Checked** lines, with a zero count where the region has such elements, or with a workflow or event lane missing from the second line, is incomplete: send it back to the same reviewer to finish.
   *Done when:* the reviewer's complete report is in.
3. **Fix.** Unless the run is *report-only*:
   - change the outline for every *fixable* violation, as its fix says and as `BOARD.md` requires, in one batch, and save the directory (`MODEL.md` → Changing it). The loop runs the fixes, never the reviewer. Only what a Whiteboard has placed by hand (legend, Landscape) is moved directly;
   - add a problem note for every *as-is* violation and an open-question note for every *decision* violation (`BOARD.md` → Findings), each one sentence in domain language; a pass that only needs the notes already there, to avoid a duplicate or to report them, reads them with `model.py notes`;
   - update the workflow's status;
   - publish what the save lists, as one version. When it is refused, somebody has changed the board since: open its files into the same directory again, and the fixes are put on them (`GATE.md` → When the board has changed meanwhile).
   *Done when:* every violation of the pass is fixed or noted, on the board.
4. **Repeat** steps 2 and 3 until a pass reports no *fixable* violation. From the second pass on, the reviewer is told the elements the previous fixes touched and checks those and their neighbours first, then the rest. Stop early, and list what's left as **stuck**, when:
   - a pass reports a *fixable* violation that an earlier pass already reported (the fix didn't hold), or one that would undo an earlier pass's fix: that choice is settled and the violation is dropped;
   - every *fixable* violation left is one the loop can't apply unattended (it needs a tool or access this run doesn't have): those are reported as stuck at once, not retried.
   - the pass cap has been reached and the user chose to stop (below).

   **At the cap,** when fixable violations remain and none of the stop conditions above applies, show the user where the loop stands: the passes run, how the count of fixable violations changed from pass to pass, and what's left, by rule. Then ask (AskUserQuestion when available, otherwise in plain text):
   - **Continue** for another 5 passes (the same question comes back at the next cap);
   - **Stop here**: the last pass's fixes are still unverified, so run `model.py check` on the outline and fix every warning it gives (`MODEL.md` → Checks), and say in the report that the final fixes were checked this way rather than by a full review; what's left is listed as stuck.

   Recommend continuing when the count fell over the last two passes, and stopping when it didn't. In an unattended run (a scheduled run, `inverse-event-modeling ... all`, or after a question went unanswered), don't ask: stop as above and say in the report that the cap was reached.

5. **Look at the whole of it.** Several small fixes can add up to a change that nobody meant. When a fix was made, `model.py check <the outline as it is on the board now> --was <the copy from step 1>` lists all that the loop changed. Every line has to follow from a violation that a pass reported, or be a note or a status the loop wrote. What doesn't is a mistake: put it back, save and publish.
   *Done when:* every line of that list is explained.

## What the loop writes

The board only: fixes, notes and the workflows' status. Nothing goes to the repository or anywhere else.

## Report

End with, in this order:

1. the link to the project board;
2. the passes run, and the verdict of the last one; when the cap was reached, the result of the closing structural check;
3. the fixes applied, counted per rule, and by name whatever they took out, as the list from step 5 has it;
4. the notes added: questions for the user, and as-is design problems, each as its one line from the board;
5. anything **stuck**, with the rule, where, and why it didn't hold.
