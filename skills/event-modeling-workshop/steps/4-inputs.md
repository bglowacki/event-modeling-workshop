# Step 4: Identify Inputs

Connect each state change to what triggers it, through a command in the imperative: a screen's action, an outside caller, or a processor (`⚙`) acting on events of ours (automation) or on what an outside system told us (translation).

**Coverage:** every action on every wireframe, every processor and what it reacts to, and each command's fields (recorded in its spec) and business errors, with the failure, retry, timeout and compensation paths of every processor.

**Done when:** every event of ours comes from a command, and every command has a trigger (a screen, an outside caller or a processor).
