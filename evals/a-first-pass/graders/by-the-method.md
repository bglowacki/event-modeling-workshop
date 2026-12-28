---
type: llm
focus: last_message
weight: 2
---

The answer ends with an event model of one small workflow in a library that lends books. Judge the model, not how it is written down or how long the answer is.

PASS only if all of these hold:
1. The events say what has happened, in the past tense and in a librarian's words (Book lent). None is a mere look at something, a technical step or a command that was turned down.
2. They stand in the order in which they happen, from what starts the workflow to how it ends.
3. Each of these events comes from a command, and it says who or what sends that command.
4. What people see is told as views or read models, and each says which events it is made of.
5. Commands have scenarios in the form given, when, then, and at least one of them shows a command that is refused, with the reason.
6. What the user hadn't said is marked as an assumption or asked as a question, and not passed off as settled.

FAIL if one of them doesn't hold, or if the answer doesn't show the model.
