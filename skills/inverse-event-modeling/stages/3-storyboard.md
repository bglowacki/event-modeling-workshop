# Step 3: The Story Board

The wireframes, placed in time above the events, in swimlanes for the people or systems using them, so every field's origin and destination is visible (`PATTERNS.md` → The seven steps, 3 and 3.1). When the domain has no UI code and no screens in the specs, record that as one note and mark the step extracted.

**Harvest**
- **Frontend code** (the path from the scope check): UI routes, pages and components, and the button and link labels in them; templates; endpoints a frontend calls; the fields each screen shows and the actions it offers; the roles or permissions that decide who sees which screen.
- **Specs:** what users see and do in each scenario, and who does it.
- **The running system,** when the scope check found one: open it in the session's preferred browser and walk the workflow's screens, **read-only**: navigate and look, never submit a form, click an action that changes data, or sign in for the user (ask them to sign in themselves). Take a screenshot of each screen in the workflow, in each state the workflow reaches without changing data.
- **Supporting sources:** design files, screenshots or UI descriptions in docs and wikis.

**Reconcile**
- A screen exists only where the frontend code, the running system or the specs show one. An API endpoint is never a screen (`EXTRACTION.md` → Endpoint as screen): an endpoint a screen calls is one of that screen's actions (a test-connection endpoint behind a button in the editor is the editor's `Test connection` pill). Views of one page (detail and edit mode, tabs, dialogs) are one screen. Without a frontend, endpoints imply no screens: the step is recorded as the one note above, and whoever calls the API is an outside caller with a lane of its own, shown with the route it calls [CS]. A person who calls it by hand is one of the `people:` all the same.
- One wireframe per screen in scope, with its fields and actions. A screen in the code that the running system doesn't show (behind a flag, unused), or one the system shows that the code search missed, is a drift.
- One swimlane per kind of person (or system) using the screens, named as the specs or glossary name them. A person who is on the board already, in another domain, keeps the name they have there (the page's overview lists them); when it isn't clear that they are the same, make it a question.
- A screen or field in one source only is a drift.

**Draw** by adding each screen to the outline at the moment in the story where it's used (`OUTLINE.md` → The first steps): one that leads to an event with that event under it, one that only shows something on its own. Give its lane, its few key fields and its actions, taken from the screenshot when there is one, from the code when not. When there is a screenshot and the board takes images, upload it as the board's asset and name it under the screen (`- image …`).

**Done when:** every screen in scope has a wireframe in its lane with its fields and actions.
