---
name: "event-model-smells"
description: "Event model smells: look at a domain's event model for signs of design problems (a command with several intentions, data-change events, a processor that decides…), investigate each before raising it, and turn what stands into questions for the team. Runs after inverse-event-modeling or a workshop step, or by itself."
allowed-tools: Read(/${CLAUDE_PLUGIN_ROOT}/**) Bash(python3 "${CLAUDE_PLUGIN_ROOT}/reference/model.py" *)
argument-hint: "<domain> [workflow] [category | smell name]"
---

# Event model smells

Find what a domain's event model reveals about its design, and raise it as questions. A smell is a **prompt to look, never a verdict**: a signal raises a candidate, you investigate what is really going on, and only what survives becomes a finding, worded as a question the team can answer.

This is different from `event-model-review`. The review checks what the model itself shows (is it drawn and connected as the method requires, does every fact have an origin and a reader) and fixes it. This skill starts from a correct drawing and asks whether the design behind it is sound. It changes nothing in the model, and raises nothing the review already covers.

**Read first:** [`SMELLS.md`](../../reference/SMELLS.md) (the catalogue: each smell's signal, what to check before flagging, when it's legitimate, the question it becomes, and where it comes from), [`BOARD.md`](../../reference/BOARD.md) (how a board is found, and what it has to say), [`OUTLINE.md`](../../reference/OUTLINE.md) (how a model is written) and [`MODEL.md`](../../reference/MODEL.md) (how it is read, changed and checked). What you still have from earlier in this conversation needn't be read again.

**Only when needed:**

- [`GATE.md`](../../reference/GATE.md): an outline was changed without a save, or a message that stops a save or a publish isn't clear from its own words.
- [`PATTERNS.md`](../../reference/PATTERNS.md): a smell turns on what the method itself allows, and the catalogue doesn't settle it.
- [`WHITEBOARD.md`](../../reference/WHITEBOARD.md): the board is a Whiteboard.

**In Claude Code,** spell each call of the script out: `python3 "${CLAUDE_PLUGIN_ROOT}/reference/model.py"` and what follows. Any other spelling asks the user again.

## Input

`$ARGUMENTS` is `<domain> [workflow] [category | smell name]`:

- **domain:** the region to look at.
- **workflow:** one workflow of it; without one, all of them.
- **category or smell name:** from the catalogue (`commands`, `events`, `views`, `automations`, `between`, `specs`, or one smell); without one, every smell that applies to the steps modeled so far.

## How a smell is judged

Work each candidate through these four steps, in order. A candidate that fails any of them is dropped, and counted in the report.

1. **Signal.** The pattern in `SMELLS.md` matches. This only earns the candidate a closer look. Counts and name patterns never decide by themselves: one command with five events is a signal, not a finding.
2. **Investigate.** Answer the catalogue's *check before flagging* for this element, from evidence: the model's own triggers, specs and fields; and, when a repository is available, the code (who calls it, when, under which conditions), the specs and the tests. The usual question is about **intention**: who or what wanted this to happen, when, and why? Write the answer down in a sentence or two; it goes in the report.
   - When the evidence can't answer it (no repository, an ambiguous name), don't guess: the candidate becomes a question that asks exactly that.
3. **Clear the legitimate cases.** Compare your answer with the catalogue's *legitimate when*. When it fits, the candidate is cleared: no finding. Say so in the report, with the reason, so the user can see it was looked at.
4. **Phrase what stands as a question,** in the domain's language, naming the elements and what you found, never the smell's label alone: "`RequestQuote` stores the customer's request and, later, the quote. Is asking for a quote one intention with giving it, or should the quote be a step the system takes?" Add what the usual remedy would look like only as an option, never as an instruction.

A model extracted from code shows the system as it is. There, a standing smell is a **finding about the design**, for the team; never redraw the model to make it go away. When you suspect the extraction drew something wrongly instead (the code doesn't actually do this), say that, and point to `event-model-review` or a rerun of the step.

## Run

1. **Locate.** Find the project board (`BOARD.md` → Finding it) and read the domain's brief live (`MODEL.md` → Reading it cheaply): its workflows, the steps modeled so far, its slices and existing findings; then, for the scope asked, each slice with `model.py show`. On a board of several domains, save the outlines of those it talks to as well (the overview's lines under it name them): the smells `between` domains need both ends.
   *Done when:* you know the region, the steps modeled, and whether a repository is available to investigate in.
2. **Scope by step.** Only smells whose elements exist yet apply: event and naming smells from Brainstorming on; command smells from Identify Inputs; view and automation smells from Identify Outputs; smells between parts from Apply Conway's Law; spec and field smells from Elaborate Scenarios. Run alone on a finished model, everything applies.
3. **Collect candidates** by signal, for the scope asked. `model.py check --observe` lists several kinds (`MODEL.md` → Checks). Count the outcomes that only scenarios show as well: since alternative outcomes left the timeline, a command's events are its moments' and its specs' together. For `between`, go through everything that crosses, at both ends: what the overview's lines under the domain name, with `model.py show <board> "<name>"`, which answers for both. An end without a match is for the review, not a smell.
4. **Judge** each candidate as above. Investigate independent candidates in parallel with read-only Explore subagents when the repository is large; each gets the element, the smell's check, and returns the evidence and its answer.
5. **Skip what's settled.** A candidate matching an existing note, an **accepted** entry (below), or a decision in the workshop log is not raised again. One whose evidence changed since it was accepted is raised, saying what changed.
6. **Write the findings** that stand into the workflow's findings, each under its slice, as `! Smell: <question>` for design findings and `? <question>` where the evidence couldn't settle the investigation (`BOARD.md` → Findings, through the outline: `MODEL.md` → Changing it). At most one note per element and smell; related ones on one element become one. One about two domains goes into the outline of the domain you were asked about and names the other, whose outline stays as it is.
   *Done when:* every candidate is a finding, cleared with its reason, or skipped as settled.

In a run without the user present, steps 1-6 are the whole run. With the user present, offer to go through the findings together: for each, they can answer it (a decision for the workshop log), **accept** it as intentional, or leave it open.

### Accepted smells

When the user says a smell is intentional, record it so it isn't raised again: in the workshop log under *Accepted smells* when the project has one, otherwise as one grey `Accepted: <element> · <smell> · <reason>` note in the findings. An accepted smell is the user's decision; never accept one yourself.

## Report

End with, in this order:

1. the link to the board, the domain, workflow and scope;
2. **what stands:** each finding as its question, with the smell's name, its provenance (canon, practitioner or adjacent, from `SMELLS.md`), whether it concerns the model or the design, and the evidence from the investigation. Canon-based ones first, then practitioner, then adjacent;
3. **what was cleared:** each candidate dropped at step 3, one line with the reason ("five events, but all are outcomes of one decision by the admin");
4. counts: candidates raised by signal, cleared, skipped as settled, standing;
5. what to do next: the findings worth a workshop session, and any that suggest the extraction should be checked.
