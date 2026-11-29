# Stage 8: automations

Work the system does by itself.

**Harvest**
- **Code:** subscribers that issue commands, process managers and sagas, schedulers and cron jobs, retry and timeout handling, compensation logic, dead-letter handling.
- **Specs:** scenarios where the system acts without a user, and their failure scenarios.
- **Supporting sources:** runbooks, incident notes, operational docs.

**Reconcile**
- Draw each automation as todo view → ⚙ → command → result events; take what adds to and removes from the todo list from the code.
- Each failure path (retryable or not), timeout and compensation the code handles becomes events and cards. One the code lacks is a *gap*, anchored to a placeholder where the missing event belongs; one the specs require and the code lacks is a *drift*.

**Draw** automations in the automation row, with their todo views.

**Done when:** every background worker in scope is an automation with its todo view, exit conditions and failure path, each with evidence.
