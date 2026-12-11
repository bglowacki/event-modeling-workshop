---
name: "event-model-review"
description: "Event model review: check a domain's region on the project board against Event Modeling's rules, fix what needs no business decision, and re-review until nothing fixable remains. Run after inverse-event-modeling or a workshop step."
argument-hint: "<domain> [report-only | migrate]"
---

# Event model review

Review one domain's region on the project board against Event Modeling's rules, with an independent reviewer, then fix what can be fixed and review again, until no fixable violation remains. Business decisions are never made here: they become open questions for the user.

## Input

`$ARGUMENTS` is `<domain> [report-only | migrate]`:

- **domain**: the region to review.
- **report-only**: one review pass, no fixes; the workshop uses this so the user stays the one who changes the model.
- **migrate**: bring a region drawn under an older plugin version to the current notation, then review it. Snapshot the region first (`BOARD.md` → Hygiene) and send the snapshot to the user; then list what the current notation changes for this region (marks, areas, layout guidance), apply it element by element in batches, keeping element ids and anything a person added by hand, and run the loop below. Model content is not changed by a migration: only how it is drawn.

## The rules

The reviewer checks against the shared reference: [`PATTERNS.md`](../../reference/PATTERNS.md), [`CHECKLIST.md`](../../reference/CHECKLIST.md) and [`BOARD.md`](../../reference/BOARD.md). Read them too, before the first fix.

## The loop

**Pass cap: 5.** This is the only place the number is set. At the cap, the loop asks the user before going on (step 4); it never runs past it silently.

**Live board only.** Every pass, the reviewer's and the fixes alike, reads the board live at the start of that pass. When a pass needs a local copy (an export, say), it goes in a fresh, empty directory made for that pass, and that directory is deleted when the pass ends. Never reuse a copy from an earlier pass or a shared scratch directory.

1. **Locate.** Find the project board as `BOARD.md` describes and read the region; its status strip gives the steps in scope (every step *extracted* or *reviewed*).
   *Done when:* you know the board, the region and the steps in scope.
2. **Review.** Dispatch a **fresh** `event-model-reviewer` agent (from this plugin; it may be listed as `event-modeling-workshop:event-model-reviewer`), giving it the board link, the region, the steps in scope and, when the model came from code, the repository root. Use a new reviewer on every pass, never one that has already seen this region: its independence is the point.
   - When that agent type isn't available, dispatch a general-purpose agent with the reviewer's instructions (`agents/event-model-reviewer.md`, in this plugin or in this skill's folder) as its brief, with `${CLAUDE_PLUGIN_ROOT}/reference/` pointing to the folder that holds `PATTERNS.md`.
   - When no subagents are available at all, review inline by the same instructions, and say in the report that the review was not independent.
   - A report without its **Checked** line, or with a zero count where the region has such elements, is incomplete: send it back to the same reviewer to finish.
   *Done when:* the reviewer's complete report is in.
3. **Fix.** Unless the run is *report-only*:
   - change the board for every *fixable* violation, as its fix says and as `BOARD.md` requires, in one batch. The loop runs the fixes, never the reviewer, which is read-only. Fixes go through the region's model and `layout.py` (`LAYOUT.md`): take the region's saved model (`BOARD.md` → Hygiene → The saved model; rebuilt from the elements only when none is saved or the board no longer matches it), apply the fixes to it, run the script, and write its ops; only hand-placed parts (legend, Landscape) are moved directly;
   - add a problem note for every *as-is* violation and an open-question note for every *decision* violation (`BOARD.md` → Notes area), each one sentence in domain language; a pass that only needs the notes already there, to avoid a duplicate or to report them, reads them with the notes query (`BOARD.md` → Reading the board cheaply);
   - update the status strip.
   *Done when:* every violation of the pass is fixed or noted.
4. **Repeat** steps 2 and 3 until a pass reports no *fixable* violation. From the second pass on, the reviewer is told the elements the previous fixes touched and checks those and their neighbours first, then the rest. Stop early, and list what's left as **stuck**, when:
   - a pass reports a *fixable* violation that an earlier pass already reported (the fix didn't hold), or one that would undo an earlier pass's fix: that choice is settled and the violation is dropped;
   - every *fixable* violation left is one the loop can't apply unattended (it needs a tool or access this run doesn't have): those are reported as stuck at once, not retried.
   - the pass cap has been reached and the user chose to stop (below).

   **At the cap,** when fixable violations remain and none of the stop conditions above applies, show the user where the loop stands: the passes run, how the count of fixable violations changed from pass to pass, and what's left, by rule. Then ask (AskUserQuestion when available, otherwise in plain text):
   - **Continue** for another 5 passes (the same question comes back at the next cap);
   - **Stop here**: the last pass's fixes are still unverified, so run `layout.py` on the region's model and fix every warning it reports (`LAYOUT.md` → Checks it runs), and say in the report that the final fixes were checked this way rather than by a full review; what's left is listed as stuck.

   Recommend continuing when the count fell over the last two passes, and stopping when it didn't. In an unattended run (a scheduled run, `inverse-event-modeling ... all`, or after a question went unanswered), don't ask: stop as above and say in the report that the cap was reached.

## What the loop writes

The board only: fixes, notes and the status strip. Nothing goes to the repository or anywhere else.

## Report

End with, in this order:

1. the link to the project board;
2. the passes run, and the verdict of the last one; when the cap was reached, the result of the closing structural check;
3. the fixes applied, counted per rule;
4. the notes added: questions for the user, and as-is design problems, each as its one line from the board;
5. anything **stuck**, with the rule, where, and why it didn't hold.
