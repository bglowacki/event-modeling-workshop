# Changelog

## 0.16.1
- Frame check also verifies that the region frame holds every flow frame and the deepest notes and specs area.
- `event-model-review`: the loop, not the read-only reviewer, fixes a **Frame mismatch** by a re-fit from the live board, in one batch.
- Live board only: reviewers and fixes read the board at the start of each pass; any local copy lives in a fresh directory for that pass and is deleted after.
- Pass cap stated once (5); when it is reached, the last fixes are verified by a frame check and connectivity check on the live board, and the report says so.
- Unattended runs without a claim id skip the Whiteboard claim and note it once in the report.
- `event-model-from-code` records its plugin version in the report header and keeps the rules it started with if the plugin updates mid-run.
- Drift status: facts are matched by meaning; a name difference alone is a naming finding.
- Notes are moved or changed by element id, and the review checks that note by id.

## 0.16.0

### Frames are fitted when the board grows
- `BOARD.md` → Placement: frames are computed from the same element list as the cards: lane bands span the region's full inner width, slice frames the full timeline height, flow frames share y and height down to the end of the specs area, and the region frame holds them all.
- `BOARD.md` → Hygiene: every edit that adds or removes a column, lane or card in a lane ends with a re-fit of all the region's containers in the same batch.
- Frame check on the live board before a step is recorded and in every review; failures are fixed on the spot.
- New rule **Frame mismatch** (always fixable); the reviewer reads container geometry from the live board and runs the frame check.
- Extraction stages 2–7 include the re-fit and frame check in their completion criteria.

### Several domains on one project board
- Regions are stacked vertically, aligned left, in the order they were added, with a fixed gap; a re-fit shifts the regions below by the height change.
- The board is titled after the project, never a domain; a reused single-domain board is renamed.
- Another domain's event in a lane copy carries its name only; drift tags, field cards, scenarios and notes about it belong in the owning region. New rule **Detail on a lane copy**.
- Glossary: **Re-fit**; **Region** notes the stacking.

## 0.15.x
- 0.15.3: no context copies of events; flows start with their own trigger and build on earlier facts through read models.
- 0.15.2: a ⚙ sends exactly one command; one command per column; full-height slice frames.
- 0.15.1: one ⚙ per command a processor sends; a processor's decisions come from read models (**Blind processor**).
- 0.15.0: processors that fan out, flows, one ordering rule set, computed placement, connectivity check, role lanes from the glossary.

## 0.14.0
- Identical repeats, to-do lists named after what they hold, the reviewer's structural sweep.
