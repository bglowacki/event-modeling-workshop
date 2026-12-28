# A first pass

One small workflow through all seven steps in one session. So a new domain has something whole on the board early: a story with its screens, commands, views and scenarios, and slices that could be built. The steps and their order are the method's. That one session takes them all, for one workflow, is ours.

1. **Pick the workflow with the user:** the shortest one that somebody would miss, three to six slices from what starts it to what comes of it. What else comes up waits in the log, under *Not yet specified*.
2. **Read the files of steps 1 to 7.** Their *Coverage* is to choose from here, not to get through. What is drawn meets their criteria.
3. **Five rounds,** one message each: one or two questions with your own suggestion beside them, so that a yes is an answer.
   - **The story:** what happens, in which order, and how it ends (steps 1 and 2).
   - **The screens:** who sees what at each point, and what they enter (step 3).
   - **What follows from them:** the command behind each button, the view behind each screen, and where each field comes from. Draw it, and have the user check it (steps 4 and 5).
   - **Whose it is:** the part that owns each event, and what comes from outside (step 6).
   - **The scenarios:** an example for every command and view, and for each command what most often stands in its way (step 7).
4. **On the board after every round,** from the first one on, so that the user sees it grow. The workflow's `status` names the step it has come to.
5. **Stop for nothing.** What the user can't say yet is an open question, and what they leave to you an assumption, both on the board. In a session without them, every answer of yours is an assumption. Grilling, the glossary and a reference version wait.
6. **Close it with the check.** `model.py check` has no warning left, and `model.py fields` no field without a source. Show the user one that it found: that is what a model is good for.
7. **Say what was left out:** a question at the top of the outline, `- ? <Workflow>: which failures, endings and changes from outside are missing?`, and in the log what of each *Coverage* wasn't touched. Offer the review and the smells run instead of starting them.

**Done when:** the workflow is at step 7, the check is clean, every slice has a scenario, and the user has gone through the whole of it once and agrees. Then they choose: this workflow again, one step a session, beginning with what was left out; the next workflow; or building a slice (`model.py show board "<slice>"`).
