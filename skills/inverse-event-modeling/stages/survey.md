# Survey

The first run in a domain: find the domain's high-level workflows from the code and the specs, each named in business terms (**Register owner and pets**, **Remind owners of vaccinations**). Cut them as `BOARD.md` → What a workflow is says, and:

- triggers from several source systems that converge on one command each come in through their own translation view, all leading to that same command;
- **merge check:** list each candidate's slices and hold it against the others by `CHECKLIST.md` → Split workflow before showing the list, and show the result.

Show the list to the user with a line on what each covers and which candidates were merged, and agree it. In an unattended run, don't accept the list silently: merge conservatively (when in doubt, one workflow), draw only the status strip, and stop for the user to confirm the list before any workflow is extracted. Draw nothing but the region (a new one: `PAGE.md` → Making it), its status strip as the workflow index (`BOARD.md` → What the board must answer), and, on a Whiteboard, the domain's lane and workflow frames in the **Landscape**.

**One domain or two:** when the workflows make no sense without those of a domain that is on the board already, the two are parts of one system, whatever the code's boundary: ask the user whether they join its region, with a swimlane each (`BOARD.md` → Hygiene), before you make another one.

**Code boundaries,** also part of the survey: record the parts the code splits the domain into (packages, modules, ownership files such as CODEOWNERS, message topics), each named in business terms where the code allows. They are a hypothesis until Apply Conway's Law, shown from step 1 as event lanes titled `<part> (from code)`.
