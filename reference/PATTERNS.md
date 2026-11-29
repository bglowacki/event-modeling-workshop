# Event Modeling patterns

The building blocks every event model is made of, the GWT form each slice is specified in, and the information completeness rule.

## The 4 patterns

- **State change:** UI → command → event(s).
- **State view:** events → view → UI or automation.
- **Automation:** events → todo view → ⚙ → command → events.
- **Translation:** external event → ⚙ (dedupe, map IDs) → our command → our event, or a no-op.

A **slice** is one pattern instance: one independent, estimable, testable unit of work, framed on the board and named after what it does (**Enable repository**).

## GWT per slice

- **State change:** Given events, When command, Then events or an error. Every business error has a Given event that proves it. Idempotent repeats are no-ops.
- **State view:** Given events, Then view. There is no When.
- **Automation and translation:** Given a todo state or external event, Then the command issued.

## Information completeness

Every view field traces back to an event. Every event field traces back to a command, an external event or an automation. Each untraced field is a gap.
