# Step 5: Identify Outputs

Connect stored events back to what reads them, through views, each defined by the events that feed it: every screen, and every processor's to-do list, in the slice of the processor's command or in one of its own (`PATTERNS.md` → Slices), the same way throughout. By default each slice gets its own view, named for what that reader needs (practitioners' guidance: a view shared between slices couples them; the canon allows a repeated view). Share one only when the user says the readers ask the same question. Then check information completeness (`PATTERNS.md` → Information completeness).

**Coverage:** every wireframe field and every processor input.

**Done when:** every field on every screen and processor traces back to an event, and every event field to a command, an outside system or a processor; each gap is fixed or logged as an open question.
