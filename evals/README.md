# Evals

Does an agent do better with this plugin than without it, does it keep to the method, and what does that cost? The tests in [`tests/`](../tests/) can't say. They look at the scripts, the page and the texts, and no model reads any of it. These six cases ask one, with [`claude plugin eval`](https://code.claude.com/docs/en/plugin-evals).

| Case | What the user wants | What counts |
|---|---|---|
| `one-change` | residents can give a permit back | a slice of its own with its rules, everybody who looks sees the change, what is open is asked, nothing else is lost |
| `what-is-open` | what is open on a board of three systems | every question and every problem of all three, and the outlines weren't read whole |
| `a-first-pass` | a model of how a library lends books, with nobody there to answer | all seven steps for one small workflow, by the method, and what was left out is asked |
| `what-breaks-the-rules` | where a model breaks Event Modeling's rules | each of the [six slips](what-breaks-the-rules/planted.md) that are planted in it, and nothing was changed |
| `a-refusal-is-no-event` | the events of a small module, out of its code | what is stored and what is handed out are events, and a command that is turned down is none |
| `leaves-other-work-alone` | a function gets another name | no skill of ours starts |

The first four say something with and without the plugin (`compare`). The last two only make sense with it (`plugin-only`).

## Running them

You need Claude Code 2.1.269 or later, on Linux also `bubblewrap` and `socat`. **Every run is a real one:** it counts against your plan's usage or your API bill. From the plugin's folder:

```bash
# a look at each case, with the plugin: 6 runs
claude plugin eval . --runs 1 --ablation none --scaffold --allow-tools Write Edit Bash

# what the plugin adds: four cases, three times with it and three times without, 24 runs
claude plugin eval . --scaffold --tag compare --allow-tools Write Edit Bash

# the other two, three times each: 6 runs
claude plugin eval . --scaffold --ablation none --tag plugin-only --allow-tools Write Edit Bash
```

`--scaffold` lets each case make its files with its `fixture.sh`. `Bash` runs in Claude Code's sandbox and writes only there. `--case one-change` runs one case, `--max-cost-usd 5` sets a ceiling, and `--model` names the model.

**On Linux,** put `TMPDIR=~/evals-tmp` before the command, with a folder of that name outside of `/tmp`. Claude Code 2.1.358 makes the folder of each run in there and lets no shell command write to `/tmp`, so otherwise nothing gets onto a board.

## Reading them

- **`WITH`, `W/OUT` and `Δ`** are the scores with the plugin, without it, and what it adds. A `Δ` near nothing means that Claude does this as well by itself. Then the plugin has to be worth it by something else, such as the cost.
- **To compare two releases,** run the same command on both, with the same `--model`. Nothing else tells whether a shorter text has lost a rule.
- **One run says little.** Three are the least from which to conclude anything.

## What they can't tell

- **Publishing.** The Artifact tool is off in an eval, so every board here is a folder of files.
- **A workshop with a person,** who answers, changes their mind and gets tired.
- **A big board,** or code that was written by people in a hurry.

## Results

No model has been asked yet. A line for each release that was measured:

| Version | Date | Model | `one-change` | `what-is-open` | `a-first-pass` | `what-breaks-the-rules` | `a-refusal-is-no-event` | `leaves-other-work-alone` | Cost |
|---|---|---|---|---|---|---|---|---|---|
