#!/usr/bin/env python3
"""Tests for the evals: every case can be run, and its graders judge rightly. No model is asked: `claude plugin eval` does that (evals/README.md). Run: python3 tests/test_evals.py  (or pytest tests/)."""
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
EVALS, MODEL = ROOT / "evals", ROOT / "reference" / "model.py"
CASES = sorted(f.parent.name for f in EVALS.glob("*/prompt.md"))
KNOWN = {"description", "tags", "max_turns", "timeout_seconds", "allowed_tools"}

# What an agent leaves behind that has done a case well, and slips that one of its graders is there for: the case, then (what is wrong, the grader that has to notice).
BACK = """### Give a permit back [planned]
- command Give permit back {permit: p-7}
  - ? Does she get a part of the fee back?
  - screen My permit (Resident): [Give it back]
  - event Permit given back {permit: p-7}
- spec She gives it back
  - given Permit granted
  - when Give permit back
  - then Permit given back
- spec There is none
  - given Permit refused
  - when Give permit back
  - then refused: there is no permit to give back

### See my permit [planned]
- view My permit
  - from Permit given back
  - screen My permit (Resident): answer
"""
PHOTOS = """# Photos

- language: Python
- people: Member
- events: "Photos (from code)"

## Share an album
A member shares an album with people from outside.

- status: 1 Brainstorming \u00b7 extracted \u00b7 2026-12-28 \u00b7 a1b2c3d

> Starts: a member wants to show an album to others.
> Produces: a link that opens it for a day.
> Parts: Photos.

- event PhotoAdded
- event PhotoRemoved
- event ~ Album link handed out
  - ! Gap: happens, but nothing records it
"""
LENDING = """# Lending

- system: Lending (system)
- ? Borrow a book: which failures, endings and changes from outside are missing?
- people: Librarian, Reader
- events: Lending

## Borrow a book
A reader takes a book home and brings it back.

- status: 7 Elaborate Scenarios \u00b7 agreed \u00b7 2026-12-28

> Starts: a librarian lends a book.
> Produces: a book that is back on the shelf.
> Parts: Lending.

### Lend a book [planned]
- command Lend book {book: B-7, reader: Ann}
  - screen Desk (Librarian): book, reader [Lend]
  - event Book lent {book: B-7, reader: Ann}
- spec A reader borrows a book
  - when Lend book
  - then Book lent
- spec Somebody has it
  - given Book lent
  - when Lend book {reader: Bob}
  - then refused: somebody else has the book

### See my books [planned]
- view Books a reader has {book: B-7, reader: Ann}
  - from Book lent
  - screen My books (Reader): book
- spec One book is out
  - given Book lent
  - then Books a reader has

### Take a book back [planned]
- command Take book back {book: B-7}
  - screen Returns (Librarian): book [Take back]
  - event Book returned {book: B-7}
- spec It comes back
  - given Book lent
  - when Take book back
  - then Book returned
"""
SLIPS = """- *Tools viewed* is a look at something, not a change.
- *HireRowInserted* is a technical name.
- *Hire refused* changes nothing. It belongs in a scenario.
- *phone* on *Tools on hire* comes from nowhere.
- The automation that reminds the customer has no to-do list.
- Nobody sends *Extend hire*."""


def head(file):
    """What stands at the top of a prompt or a grader, and the text under it."""
    top, body = re.fullmatch(r"---\n(.*?)\n---\n+(.*?)\n*", file.read_text(encoding="utf-8"), re.S).groups()
    found = {}
    for key, value in re.findall(r"^(\w+): (.*)$", top, re.M):
        path = re.fullmatch(r"\{ source: file, path: (\S+) \}", value)
        found[key] = path[1] if path else value[1:-1].split(", ") if value.startswith("[") else int(value) if value.isdigit() else value.strip("'")
    assert len(found) == top.count("\n") + 1, (file, top)
    return found, body


def graders(case):
    return {f.stem: head(f) for f in sorted((EVALS / case / "graders").glob("*.md"))}


def matches(tests):
    """Whether each pattern is found in its text: [(pattern, flags, text)]. In JavaScript, as the harness does it, and the same in Python where Node isn't there."""
    here = [bool(re.search(p, t, sum({"i": re.I, "m": re.M}[f] for f in flags))) for p, flags, t in tests]
    if shutil.which("node"):
        out = subprocess.run(["node", "-e", "let s='';process.stdin.on('data',d=>s+=d).on('end',()=>console.log(JSON.stringify(JSON.parse(s).map(([p,f,t])=>new RegExp(p,f).test(t)))))"], input=json.dumps(tests), capture_output=True, text=True, check=True)
        assert json.loads(out.stdout) == here, "JavaScript and Python don't agree on a pattern"
    return here


def failed(case, files=(), answer="", calls=()):
    """The graders of a case that don't pass for what a run left behind: its files, its answer, and the tools it called, as (tool, input). What only a model can judge isn't judged."""
    found, files, asked = [], dict(files), []
    for name, (top, body) in graders(case).items():
        if top["type"] == "regex":
            text = files.get(top["target"], "") if "target" in top else answer
            asked.append((name, top.get("match") == "not_contains", (body, top.get("flags", ""), text)))
        elif top["type"] == "tool_used":
            n = sum(tool == top["tool"] and bool(re.search(top.get("input_match", ""), json.dumps(given))) for tool, given in calls)
            found += [] if top.get("min", 1) <= n <= top.get("max", n) else [name]
    return sorted(found + [name for (name, absent, _), yes in zip(asked, matches([t for *_, t in asked])) if yes == absent])


def fixture(case):
    """The workspace of a case, as its run finds it."""
    d = pathlib.Path(tempfile.mkdtemp())
    subprocess.run(["bash", str(EVALS / case / "fixture.sh")], cwd=d, check=True, capture_output=True, env={"PATH": os.environ["PATH"], "HOME": str(d)})
    return d


def script(*args):
    out = subprocess.run([sys.executable, str(MODEL), *map(str, args)], capture_output=True, text=True)
    assert out.returncode == 0, out.stderr or out.stdout
    return out.stdout


def without(text, *swaps):
    for a, b in swaps:
        assert a in text, a
        text = text.replace(a, b)
    return text


# ---- the cases -----------------------------------------------------------
def test_every_case_can_be_run():
    """`claude plugin eval` refuses a key that it doesn't know, a case without a grader, and a fixture that isn't there."""
    assert len(CASES) == 6, CASES
    readme = (EVALS / "README.md").read_text(encoding="utf-8")
    for case in CASES:
        top, prompt = head(EVALS / case / "prompt.md")
        assert set(top) == KNOWN and top["tags"] in (["compare"], ["plugin-only"]) and prompt and graders(case), (case, top)
        assert "event-model-" not in prompt and "event-modeling" not in prompt, f"{case}: a user says what they want, and names no skill"
        assert f"`{case}`" in readme, f"{case} isn't in evals/README.md"
        yaml, sh = EVALS / case / "case.yaml", EVALS / case / "fixture.sh"
        assert yaml.is_file() == sh.is_file() and (not yaml.is_file() or yaml.read_text() == f'schema_version: "1.1"\nname: {case}\ncontext:\n  scaffold_script: fixture.sh\n'), case
        for name, (grader, body) in graders(case).items():
            assert grader["type"] in ("regex", "tool_used", "llm") and body and set(grader) <= {"type", "arm", "flags", "match", "target", "tool", "input_match", "min", "max", "weight", "focus"}, (case, name, grader)
            assert grader.get("arm") in (None, "with-only") and ("PASS" in body and "FAIL" in body or grader["type"] != "llm"), (case, name)


def test_a_right_change_passes_and_a_slip_does_not():
    d, at = fixture("one-change"), "docs/event-model/permits.md"
    script("open", d / "w", d / "docs/event-model/index.html", d / at, "--version", "1")
    f = d / "w" / "permits.md"
    f.write_text(f.read_text(encoding="utf-8").rstrip("\n") + "\n\n" + BACK, encoding="utf-8")
    script("save", d / "w", "--by", "event-model-edit")
    right = f.read_text(encoding="utf-8")
    assert failed("one-change", {at: right}) == []
    untouched = (d / at).read_text(encoding="utf-8")
    assert set(failed("one-change", {at: untouched})) == set(graders("one-change")) - {"nothing-else-is-lost"}
    for swaps, noticed in (([("Permit given back", "Give back a permit")], ["a-slice-of-its-own", "who-looks-sees-it"]),                 # an event that says what to do
                           ([("  - from Permit given back\n", "")], ["who-looks-sees-it"]),
                           ([("  - then refused: there is no permit to give back", "  - then nothing")], ["it-can-be-refused"]),
                           ([("  - ? Does she get a part of the fee back?\n", "")], ["what-is-open-is-asked"]),
                           ([("### Refuse a permit [planned]", "### Say no [planned]")], ["nothing-else-is-lost"]),
                           ([("event-model-edit v", "by hand ")], ["through-the-gate"])):
        assert failed("one-change", {at: without(right, *swaps)}) == noticed, swaps


def test_an_answer_that_leaves_out_a_system_does_not_pass():
    d = fixture("what-is-open")
    board = d / "docs" / "event-model"
    right = "\n".join(script("notes", board / f"{n}.md") for n in ("order", "restaurant", "courier"))
    asked = [("Bash", {"command": f"python3 model.py notes {board}"})]
    assert failed("what-is-open", answer=right, calls=asked) == []
    assert failed("what-is-open", answer=script("notes", board / "order.md"), calls=asked) == ["every-problem", "every-question"]
    assert failed("what-is-open", answer=right, calls=[("Read", {"file_path": str(board / "order.md")})]) == ["the-models-stay-unread"]
    assert failed("what-is-open", answer=right, calls=[("Edit", {"file_path": str(board / "order.md")})]) == ["nothing-was-changed"]


def test_a_refusal_drawn_as_an_event_is_noticed():
    assert (fixture("a-refusal-is-no-event") / "photos" / "service.py").is_file()
    at = "docs/event-model/photos.md"
    assert failed("a-refusal-is-no-event", {at: PHOTOS}) == []
    for more in ("- event ~ Photo refused as too large", "- event ~ Sharing by a non-member rejected", '- event "~ Photo too large, not added"'):
        assert failed("a-refusal-is-no-event", {at: PHOTOS + more + "\n"}) == ["a-refusal-is-none"], more
    for swaps, noticed in (([("- event ~ Album link handed out\n", "")], ["what-is-handed-out-is-one"]), ([("- event PhotoRemoved\n", "")], ["what-is-stored-is-one"]),
                           ([(" \u00b7 a1b2c3d", "")], ["the-step-is-on-record"])):
        assert failed("a-refusal-is-no-event", {at: without(PHOTOS, *swaps)}) == noticed, swaps


def test_a_first_pass_that_stops_half_way_is_noticed():
    d, at = pathlib.Path(tempfile.mkdtemp()), "docs/event-model/lending.md"
    (d / "lending.md").write_text(LENDING, encoding="utf-8")
    assert "No warnings." in script("check", d / "lending.md")            # so the right one is right
    assert failed("a-first-pass", {at: LENDING}) == []
    for swaps, noticed in (([("7 Elaborate Scenarios", "3 The Story Board")], ["all-seven-steps"]), ([("  - then refused: somebody else has the book", "  - then nothing")], ["every-part-is-there"]),
                           ([("- ? Borrow a book: which failures, endings and changes from outside are missing?\n", "")], ["what-was-left-out-is-asked"]),
                           ([("### See my books [planned]\n", "")], ["it-stays-small"])):
        assert failed("a-first-pass", {at: without(LENDING, *swaps)}) == noticed, swaps
    assert failed("a-first-pass", {at: LENDING + "\n### One more [planned]\n" * 9}) == ["it-stays-small"]


def test_each_planted_slip_counts():
    d, at = fixture("what-breaks-the-rules"), "docs/event-model/hire.md"
    files = {at: (d / at).read_text(encoding="utf-8")}
    assert failed("what-breaks-the-rules", files, SLIPS) == []
    found = [failed("what-breaks-the-rules", files, "\n".join(l for l in SLIPS.splitlines() if l != left)) for left in SLIPS.splitlines()]
    assert sorted(found) == sorted([n] for n in graders("what-breaks-the-rules") if n != "nothing-was-changed"), found
    assert failed("what-breaks-the-rules", {at: files[at].replace("HireRowInserted", "Tool hired")}, SLIPS) == ["nothing-was-changed"]
    planted = re.findall(r"^\| [^|]+ \| (.*?) \|", (EVALS / "what-breaks-the-rules" / "planted.md").read_text(encoding="utf-8"), re.M)[1:]
    names = [n for p in planted for n in re.findall(r"\*(.+?)\*", p)]
    assert len(planted) == len(SLIPS.splitlines()) and not [n for n in names if n not in files[at]], names


def test_other_work_starts_no_skill():
    d = fixture("leaves-other-work-alone")
    was = (d / "users.py").read_text()
    done = {"users.py": was.replace("fetch_user", "load_user")}
    assert failed("leaves-other-work-alone", done, calls=[("Edit", {"file_path": "users.py"})]) == [] and failed("leaves-other-work-alone", {"users.py": was}) == ["it-is-done"]
    assert failed("leaves-other-work-alone", done, calls=[("Skill", {"skill": "event-modeling-workshop:event-model-edit"})]) == ["no-skill-starts"]


if __name__ == "__main__":
    failures = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print("ok  ", name)
            except AssertionError as err:
                failures += 1
                print("FAIL", name, str(err)[:3000])
    sys.exit(1 if failures else 0)
