# Step 1: Brainstorming

Every event, in the past tense, that changes the system's state; reads and lookups are not events. Go well beyond the happy path.

**Coverage:** every lifecycle phase (onboarding → core flow → ending), the happy path, failures of each flow, what gets turned down (a decision against something is an event; a command that is merely refused is a scenario, for step 7), what matters most to the business, changes coming from each outside system, cancellations, expiries, recovery.

**Done when:** the coverage list has been worked through with the user, only state-changing events remain, and each name is settled in the glossary.
