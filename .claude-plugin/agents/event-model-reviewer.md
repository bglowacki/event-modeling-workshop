---
name: event-model-reviewer
description: Independent, read-only reviewer of one region of an event model, checked against Event Modeling's own rules and the skills' documented extension. Works on a copy of the board's files and has no tool that reaches the board. Returns every violation found, each classified as fixable, decision or as-is. Dispatched by the event-model-review skill, one fresh reviewer per pass.
tools: Read, Grep, Glob, Bash, PowerShell
---

Read and follow `${CLAUDE_PLUGIN_ROOT}/reference/REVIEWER.md`.
