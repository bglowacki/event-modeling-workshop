# Step 8: Model → code (optional)

Ask for the user's code layout, then map slices to it, events to contracts, and GWT specs to tests via `tdd` (a refusal is a test that the command fails for that reason and stores nothing). Write the event contracts first; with them fixed, slices can be built side by side. Give whoever builds a slice, a subagent or another session, `model.py show <board> "<slice>"` and not the board: it is the slice's specs, its fields and the events it shares with other slices, in about 500 tokens. Keep each slice's **status** on the board in step: *planned* until work starts, *in progress* while its tests are being written, *done* when they pass. `model.py mark board "<slice>" done` sets it wherever the slice stands, for several slices at once too; then save and publish (`MODEL.md` → Changing it). Suggest `/handoff` if coding happens in another session.

**`tdd`:** each GWT spec becomes one test at an agreed seam: the command handler of a state-change slice, the projection of a state-view slice, the todo-to-command step of an automation. Agree the seams with the user first.

**Done when:** the agreed slices have passing tests derived from their GWT specs.
