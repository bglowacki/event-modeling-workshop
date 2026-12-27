# Drift run

`drift` keeps an extracted model current with the code, as a pick-and-choose review, never a silent rewrite.

1. **Baseline:** read the watermark of each extracted step of the workflow from the status strip. Without one, there is nothing to compare: run the extraction instead.
2. **Changes:** list what changed between the oldest watermark and `HEAD` in the workflow's scope: `git log` and `git diff` over its code paths, specs and active OpenSpec changes. Uncommitted changes are left out and mentioned in the report.
3. **Proposals:** map each change to the model, in business terms: an element to add, change or remove, a field gained or lost, a spec that no longer holds, a drift between spec and code. When the code has got a class for a card with a `~` (`model.py notes board unnamed`), propose to take the `~` off, and `rename` it if the class says it otherwise. A change to a slice is a new version of it [WEM: Change Management]: name the slice, and what its *given*, its event or its view now holds. Where a step was *reviewed* or *agreed* in the workshop, the model is the agreed process: a change that departs from it is proposed both ways, *update the model* or *flag the code*, because the code may be the one that's wrong.
4. **Choose:** show the proposals as one numbered list, each one line, and let the user pick which to apply (AskUserQuestion with multiple choice when available, otherwise in plain text). Apply nothing unasked. In an unattended run, apply nothing: draw each proposal as a `! Drift:` note in the findings and list them in the report.
5. **Apply** the picked ones in one batch, run the connectivity check, and move the watermark of every step touched to `HEAD`. Proposals not picked stay as drift notes.
6. **Review:** run `event-model-review` for the domain, as after any extraction.

**Report:** the baseline and `HEAD`, the proposals with which were applied, which became drift notes, and the review.
