#!/usr/bin/env python3
"""Tests for the texts that agents work by: every pointer leads somewhere, no job has to read more than its limit, every rule stands in one place. Run: python3 tests/test_texts.py  (or pytest tests/)."""
import builtins
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
REFERENCE, SKILLS, REVIEWER = ROOT / "reference", ROOT / "skills", ROOT / "reference" / "REVIEWER.md"
AGENTS_READ = [*sorted(REFERENCE.glob("*.md")), *sorted(SKILLS.rglob("*.md"))]
TEXTS = [*AGENTS_READ, *(ROOT / n for n in ("README.md", "GLOSSARY.md", "PRODUCT.md", "DESIGN.md", "examples/README.md", "site/README.md", "evals/README.md"))]      # not the changelog: it tells of the texts as they were
PAGES = "https://bglowacki.github.io/event-modeling-workshop/"      # where GitHub Pages serves this repository, file by file, as it is on main
SCRIPTS = [*sorted(REFERENCE.glob("*.py")), *sorted((ROOT / "hooks").glob("*.py")), *sorted((ROOT / "tests").glob("*.py"))]

# What a job may make an agent read of these texts, in tokens (characters / 4). Agents read whole files, so whole files count: the skill, its longest step, and all that it says to read
# first. The last one is for each skill by itself: after a conversation was compacted, Claude Code brings back only the first 5,000 tokens of a skill. The reviewer's two were 9,000 and
# 10,000, until its report had to show what it found for each workflow and each lane.
LIMITS = {"event-modeling-workshop": 16000, "event-modeling-workshop, a first pass": 18000, "inverse-event-modeling": 19000, "event-model-review": 10000, "event-model-smells": 14000,
          "event-model-reviewer": 9300, "event-model-reviewer, for a model from code": 10300, "a SKILL.md": 4700}

# Where the rules stand that a model is checked against, each as an item of a list: the file and its sections.
RULES = {"CHECKLIST.md": ("The method", "Extension"), "GATE.md": ("Names in an outline", "Between domains"), "EXTRACTION.md": ("Extraction",), "WHITEBOARD.md": ("Board tooling",)}

# The names in one word that the texts may have, beside those of the example's outlines: products, and what somebody made up for an example. These are the ones that are allowed, because a list
# of the others would say them.
PRODUCTS = set("AskUserQuestion CodeSmell GitHub OpenSpec PowerShell WebKit YouTube".split())
MADE_UP = set("""ApplicationStatus AppointmentBooked BillsAwaitingPayment BookingCancelled CancelCard CloseAccount CopiesOnTheShelf DiscountApplied EmailChanged EntryAdded InvoiceCorrected
    LoanDueDateMoved LoanExtended LoanStatistics LoanUpdated OpenRequests OrderPlaced PatientHistory RefundRequested ReminderRequested ReminderSkipped RenewLoan RequestQuote RoomAssigned RoomDetail
    RowInserted SaveAppointment SeatHeld StatusChanged SubmitClaim WebhookReceived""".split())
CODE = {*dir(builtins), *"""ArrowDown ArrowLeft ArrowRight ArrowUp CanvasText JavaScript KeyboardEvent NodeFilter PreToolUse RegExp ResizeObserver SequenceMatcher TextEncoder""".split()}      # the languages' own names, in the code that is shipped

read = lambda file: re.sub(r"^```.*?^```$", "", file.read_text(encoding="utf-8"), flags=re.M | re.S)      # without the samples: a heading in there is an outline's
tokens = lambda file: len(file.read_text(encoding="utf-8")) // 4
name_of = lambda file: str(file.relative_to(ROOT))
files_named = lambda text: {n for n in re.findall(r"\b[A-Z]+\.md\b", text) if (REFERENCE / n).is_file()}
# A heading, without what stands in brackets at its end; or a paragraph, an item of a list or a row of a table that begins in bold, with one name or with two (`**A,** or **B:**`).
MARK = re.compile(r"^(#+) (.+?)(?: \([^()]*(?:\([^()]*\))?[^()]*\))?$|^ *(- |\d+\. |\| )?\*\*(.+?)\*\*(?:,? (?:or|and) \*\*(.+?)\*\*)?", re.M)


def marks(text):
    """What a pointer can lead to in a text, as (its name, where it starts, where it ends, whether it is an item of a list). A heading holds all up to the next one of its rank, a bold lead
    up to whatever comes next."""
    found = [(len(m[1]) if m[1] else 9, [n for n in (m[2], m[4], m[5]) if n], m.start(), bool(m[3])) for m in MARK.finditer(text)]
    for i, (rank, names, start, item) in enumerate(found):
        end = next((at for r, _, at, _ in found[i + 1:] if r <= rank), len(text))
        yield from ((n.replace("*", "").strip().rstrip(":,."), start, end, item) for n in names)


def lost(text, way, at=None):
    """Where a pointer leads nowhere: the part of its way that the text doesn't have. Empty when it arrives. The way may run on into the sentence it stands in, so it has to begin with a
    section's name, or be the beginning of one. After an arrow it goes on inside that section, after a comma and a capital comes another one, and a step is a number in its list."""
    way, said = way.replace("*", "").replace('"', ""), re.split(r"[.,;:)]| (?:→|->) ", way.replace("*", "").replace('"', ""))[0]
    starts = lambda a, b: re.match(re.escape(a) + r"(?!\w)", b)
    there = [(n, a, b) for n, a, b, _ in marks(text) if (not at or at[0] < a < at[1]) and (starts(n, way) or " " in said and starts(said, n))]
    if not there:
        return said
    left = []
    for n, a, b in sorted(there, key=lambda t: -len(t[0])):
        rest = way[len(n if starts(n, way) else said):]
        on, step = re.match(r" (?:→|->) |, (?=[A-Z])", rest), re.match(r"[,:]? steps? (\d)(?: (?:and|to) (\d))?", rest)
        if step and not all(re.search(rf"^{i}\. ", text[a:b], re.M) for i in step.groups() if i):
            left.append(n + step[0])
            continue
        left.append(lost(text, rest[on.end():], (a, b) if on[0] != ", " else None) if on else "")
    return "" if "" in left else left[0]


def pointers(text):
    """Every pointer in a text or a script, as (the file, the way that follows the arrow)."""
    text = re.sub(r"\s+", " ", re.sub(r"\"\s*\n\s*f?\"", "", text))
    return re.findall(r"\b([A-Z]+\.md)(?:`\]\([^)]*\)|`|'\})? (?:→|->) (?=(.{1,160}))", text)


def at_home(name, beside):
    """The file that a text means by a name in capitals: one of reference/, or one at the top of the repository."""
    return next((f for f in (REFERENCE / name, ROOT / name, beside.parent / name) if f.is_file()), None)


def said(file, lead):
    """The paragraph of a text that begins with this in bold, and the list right under it. Empty when it has none."""
    found = re.search(rf"^\*\*{lead}:\*\*.*?(?=\n\n(?!- )|\Z)", read(file), re.M | re.S)
    return found[0] if found else ""


steps = lambda file: [*file.parent.glob("steps/*.md"), *file.parent.glob("stages/*.md")]


def reads(job):
    """The whole files that a job makes an agent read before it can start: its skill, or the reviewer's instructions; the longest of its steps, or for a first pass that one and the seven it goes
    through; and what those say to read first."""
    name, _, code = job.partition(", ")
    whole, code = code == "a first pass", code.endswith("code")
    file = REVIEWER if name == "event-model-reviewer" else SKILLS / name / "SKILL.md"
    first = files_named(said(file, "Read first"))
    assert first, f"{name_of(file)} doesn't say what to read first"
    assert not code or "EXTRACTION.md" in said(file, "Only when needed")
    taken = [f for f in sorted(steps(file)) if whole and re.match(r"[1-7]-|first-pass", f.name)] or sorted([f for f in steps(file) if f.name != "first-pass.md"], key=tokens)[-1:]
    return [file, *taken, *(REFERENCE / n for n in sorted(first | ({"EXTRACTION.md"} if code else set())))]


def section(file, name):
    """What stands under a heading of a text, up to the next one of its rank."""
    assert file.is_file(), f"{name_of(file)} isn't there"
    text = read(file)
    here = [text[a:b] for n, a, b, item in marks(text) if n == name and not item]
    assert len(here) == 1, f"{name_of(file)} has {len(here)} sections '{name}'"
    return here[0]


def rules():
    """The rules that a model is checked against, as [(the name, its file)]: the items of the lists in these sections, but not what stands indented under one."""
    return [(n, file) for file, names in RULES.items() for name in names for text in [section(REFERENCE / file, name)] for n, a, _, item in marks(text) if item and text[a] == "-"]


# ---- pointers ------------------------------------------------------------
def test_every_pointer_leads_somewhere():
    all_ = [(file, name, way, at_home(name, file)) for file in TEXTS + SCRIPTS for name, way in pointers(file.read_text(encoding="utf-8"))]
    dead = [f"{name_of(file)}: {name} -> {lost(read(there), way) if there else '(no such file)'}" for file, name, way, there in all_ if not there or lost(read(there), way)]
    assert not dead, "\n     ".join([f"{len(dead)} of {len(all_)} pointers lead nowhere:", *dead])
    assert len(all_) > 150, len(all_)


def test_every_file_a_text_names_is_there():
    """Markdown links, also those to the public copy, paths, and the names in capitals."""
    others, dead = {"CLAUDE.md", "AGENTS.md", "SKILL.md", "CHANGELOG.md"}, []      # a project's own, or said of all skills
    for file in TEXTS:
        text = file.read_text(encoding="utf-8")
        for to in [t for t in re.findall(r"\]\(([^)\s]+)\)", text) if not re.match(r"https?:|_blob/|#", t)]:
            dead += [] if (file.parent / to).exists() else [f"{name_of(file)} links to {to}"]
        for to in (t.rstrip(".,") for t in re.findall(rf"{re.escape(PAGES)}([^)\s#]*)", text)):
            dead += [] if (ROOT / (to or "index.html")).is_file() else [f"{name_of(file)} links to {PAGES}{to}"]      # the bare address is the start page
        for to in re.findall(r"`(?:\$\{CLAUDE_PLUGIN_ROOT\}/)?((?:reference|skills|agents|steps|stages|hooks|tests|examples|scripts)/[\w./-]+\.\w+)", text):
            dead += [] if any((d / to).exists() for d in (ROOT, file.parent, file.parent.parent)) else [f"{name_of(file)} names {to}"]
        dead += [f"{name_of(file)} names {name}" for name in sorted({*re.findall(r"\b[A-Z]{3,}\.md\b", text)} - others) if not at_home(name, file)]
    assert not dead, "\n     ".join(["Not there:", *dead])


def test_a_section_named_alone_is_in_the_same_file():
    """`(The save gate)` or `(Hygiene → Merging domains)`, without a file, means a section of the text one reads."""
    heads, dead = {n for f in REFERENCE.glob("*.md") for n, *_, item in marks(read(f)) if not item}, []
    for file in AGENTS_READ:
        text = read(file)
        own = {n for f in (file, file.parent.parent / "SKILL.md") if f.is_file() for n, *_ in marks(read(f))}      # a step goes by its skill's sections too
        for said in re.findall(r"\(([A-Z][^()`]*)\)", text):
            first = re.split(r",| →|;", said)[0]
            dead += [f"{name_of(file)} says ({said})"] if first in heads and first not in own else []
    assert not dead, "\n     ".join(["The section stands in another file:", *dead])


# ---- what a job reads ----------------------------------------------------
def test_no_job_reads_more_than_its_limit():
    over, skills = [], sorted(SKILLS.glob("*/SKILL.md"), key=tokens)
    for job, limit in LIMITS.items():
        files = [skills[-1]] if job == "a SKILL.md" else reads(job)
        n = sum(map(tokens, files))
        print(f"     {job}: {n:,} of {limit:,} tokens (" + ", ".join(f"{f.parent.name if f.name == 'SKILL.md' else f.stem} {tokens(f):,}" for f in files) + ")")
        over += [f"{job}: {n:,} tokens, and {limit:,} is the limit. Move what not every run needs into a file for the occasion, or a sentence to the job that needs it"] if n > limit else []
    assert not over, "\n     ".join(over)


def test_what_to_read_stands_in_one_place():
    """A skill that needs more than itself says so near its start: what every run reads, and what only some do, and when. No other sentence of it links a whole file."""
    wrong = []
    for file in [*sorted(SKILLS.glob("*/SKILL.md")), REVIEWER]:
        text, first, needed = read(file), said(file, "Read first"), said(file, "Only when needed")
        if not first and file.parent.name in ("event-model-edit", "event-model-board-query", "demo"):      # these stand by themselves
            continue
        named, start = set().union(*(files_named(read(f)) for f in [file, *steps(file)])), text.find("\n## ")
        both, neither = files_named(first) & files_named(needed), named - files_named(first) - files_named(needed)
        linked = files_named(" ".join(re.findall(r"\]\([^)]*\)", text.replace(first, "").replace(needed, ""))))
        wrong += [f"{name_of(file)}: {what}" for what in (
            not first and "no **Read first:**", not needed and "no **Only when needed:**", not 0 < text.find(first) < text.find(needed) < start and "the two don't stand at its start",
            both and f"in both lists: {sorted(both)}", neither and f"in neither list: {sorted(neither)}", linked and f"linked elsewhere: {sorted(linked)}") if what]
    assert not wrong, "\n     ".join(["What to read:", *wrong])


def test_the_plugin_reads_and_runs_its_own_without_asking():
    """Claude Code asks before it reads a file outside the project or runs a script, and a plugin's own are no exception. This line lets a skill do both for a turn, once the user has agreed to the
    skill. It covers the script only when the call is spelled as it is here, so each text that an agent begins with has to say so."""
    call = 'python3 "${CLAUDE_PLUGIN_ROOT}/reference/model.py"'
    grant, say = f"allowed-tools: Read(/${{CLAUDE_PLUGIN_ROOT}}/**) Bash({call} *)", f"the script out: `{call}` and what follows."
    for file in SKILLS.glob("*/SKILL.md"):
        text = file.read_text(encoding="utf-8")
        top, body = re.fullmatch(r"---\n(.*?)\n---\n(.*)", text, re.S).groups()
        assert re.findall(r"^allowed-tools:.*$", top, re.M) == [grant] and body.count(say) == 1, name_of(file)
    wrapper = (ROOT / ".claude-plugin" / "agents" / "event-model-reviewer.md").read_text(encoding="utf-8")
    assert f"its script out: `{call}` and what follows." in wrapper, wrapper


def test_every_file_is_reached():
    """What no skill and no reviewer names, nobody will ever read."""
    named = set().union(*(files_named(f.read_text(encoding="utf-8")) for f in AGENTS_READ if f.parent != REFERENCE))
    assert not {f.name for f in REFERENCE.glob("*.md")} - named, {f.name for f in REFERENCE.glob("*.md")} - named
    for wrapper in (ROOT / "agents" / "event-model-reviewer.md", ROOT / ".claude-plugin" / "agents" / "event-model-reviewer.md"):
        lines = wrapper.read_text(encoding="utf-8").splitlines()
        assert "REVIEWER.md" in "\n".join(lines) and len(lines) <= 20, wrapper


def test_the_readme_lists_what_is_there():
    """Its Layout has a path at the start of each line, and the texts of reference/ by name, indented."""
    found = re.search(r"^## Layout\n+```\n(.*?)^```", (ROOT / "README.md").read_text(encoding="utf-8"), re.M | re.S)
    assert found, "README.md has no Layout"
    lines = found[1].splitlines()
    there = [(l.split()[0], REFERENCE / f"{l.split()[0]}.md" if l.startswith(" ") else ROOT / l.split()[0]) for l in lines]
    assert not [n for n, f in there if not f.exists()], [n for n, f in there if not f.exists()]
    named = set(re.findall(r"\b[A-Z]{4,}\b", "\n".join(l for l in lines if l.startswith(" "))))
    assert {f.stem for f in REFERENCE.glob("*.md")} == named, {f.stem for f in REFERENCE.glob("*.md")} ^ named


def test_a_full_extraction_is_reviewed_where_its_table_says():
    text = read(SKILLS / "inverse-event-modeling" / "SKILL.md")
    marked = re.findall(r"^\| (\d) \| ([^|]+?) \|.*\| yes \|$", text, re.M)
    told = re.search(r"^For `all`.*?come only after (.*?), and after the last step", text, re.M)
    assert told and marked == [(n, name) for name, n in re.findall(r"([A-Z][\w ]+?) \((\d)\)", told[1])] and len(marked) == 3, (marked, told)


def test_a_report_is_held_to_what_the_reviewer_is_told():
    """The review sends a report back when something is missing in it, so the reviewer has to know beforehand what that is."""
    asked = re.search(r"^ *- A report without (.*?), is incomplete", read(SKILLS / "event-model-review" / "SKILL.md"), re.M)
    told = re.search(r"^\d\. \*\*Checked:\*\* (.*)$", section(REVIEWER, "Report"), re.M)
    assert asked and told, (asked, told)
    apart = [w for w in ("count", "second line", "workflow", "event lane") if (w in asked[1]) + (w in told[1]) < 2]
    assert not apart, f"Not in both, what the review asks for and what the reviewer is told: {apart}"


# ---- the rules -----------------------------------------------------------
def test_every_rule_stands_in_one_place():
    found = rules()
    names, homes = [n for n, _ in found], {n: file for n, file in found}
    twice = sorted({n for n in names if names.count(n) > 1})
    twice += [f"{n} ({homes[n]} and {name_of(f)})" for f in AGENTS_READ for n, a, _, item in marks(read(f)) if item and n in homes and f.name != homes[n]]
    assert not twice, f"A rule in two places will say two things one day: {twice}"
    assert len(names) > 50, len(names)


def test_a_refusal_is_no_event_in_any_text():
    """A command that is turned down, after which all is as it was, is a scenario: `then refused: <why>`. Until 0.75 the extraction made a card of it, and the glossary, the workshop and the checker
    said otherwise. What gets a card without having a class in the code must not name one, and whoever looks at a finished model has to know that it is none."""
    item = lambda file, name: next(text[a:b] for text in [read(file)] for n, a, b, i in marks(text) if i and n == name)
    first = SKILLS / "inverse-event-modeling" / "stages" / "1-brainstorming.md"
    drawn = [item(REFERENCE / "EXTRACTION.md", "As-is fact without a class"), item(first, "Code"), item(first, "What happens counts, not what is stored"),
             *re.findall(r"^- .*`~` facts.*$", read(REFERENCE / "SMELLS.md"), re.M)]
    assert len(drawn) == 5 and not [d for d in drawn if re.search(r"refus|reject|denie|turn\w* down|error response", d, re.I)], drawn
    judged = [item(REFERENCE / "CHECKLIST.md", "Not a state change"), next(l for l in read(REVIEWER).splitlines() if "is **Not a state change**" in l)]
    assert all("refusal" in j for j in judged) and ("Refusal", "EXTRACTION.md") in rules(), judged


def test_every_rule_that_a_message_names_has_its_place():
    """The names that a warning of the scripts begins with, as the scripts write them."""
    given = re.compile(r'(?:\bwarn\(|\bloose\(|\byield |\(\(|"rule": |if first is None else )"([A-Z][a-z][^".:]{4,40})"')
    named = {n for f in ("layout.py", "gate.py", "model.py") for n in given.findall((REFERENCE / f).read_text(encoding="utf-8"))}
    assert {"No trigger", "Broken chain", "Untraced field", "Unknown name", "Direct read", "One system, two names"} <= named and len(named) >= 28, sorted(named)
    assert not named - {n for n, _ in rules()}, f"In no list of rules: {sorted(named - {n for n, _ in rules()})}"


def test_what_the_script_holds_are_rules():
    held = section(REFERENCE / "CHECKLIST.md", "What the script holds")
    listed = [re.sub(r" \(.*", "", n).strip() for l in re.findall(r"(?:come to that step|These take a reader): (.*?)\. ", held) for n in l.split(", ")]
    assert len(listed) > 15 and not set(listed) - {n for n, _ in rules()}, (len(listed), set(listed) - {n for n, _ in rules()})


# ---- the examples --------------------------------------------------------
def test_the_names_in_examples_are_made_up():
    """This repository is public, and a class name out of somebody's code tells everyone what they build. So a new one gets in here only by the lists at the top, once somebody has looked at it.
    That goes for the code that is shipped as well, because its comments have examples. What the test can't see is the same said in plain words."""
    word = re.compile(r"(?<![\w./#])[A-Z][a-z]+(?:[A-Z][a-z0-9]+)+(?!\w)")
    known = PRODUCTS | MADE_UP | {n for f in (ROOT / "examples" / "order-demo").glob("*.md") for n in word.findall(f.read_text(encoding="utf-8"))}
    code = [f for d in (REFERENCE, REFERENCE / "page", ROOT / "hooks", ROOT / "scripts") for f in sorted(d.iterdir()) if f.suffix in (".py", ".js", ".html", ".css", ".json", ".sh")]
    assert len(code) > 12, code
    new = [f"{n} in {name_of(f)}" for files, more in (([*TEXTS, ROOT / "CHANGELOG.md"], set()), (code, CODE)) for f in files for n in sorted({*word.findall(f.read_text(encoding="utf-8"))} - known - more)]
    assert not new, "\n     ".join(["Names that nobody has looked at. One out of real code: take one from everyday life that shows the same. One that is made up, or a language's own: put it on its list.", *new])


# ---- a package for each skill --------------------------------------------
def test_the_packages_for_claude_ai_hold_all_they_link_to():
    """scripts/build-claude-ai-zips.sh puts each skill into a package of its own, where it can't reach the rest of the plugin."""
    if not shutil.which("zip") or not shutil.which("bash"):
        return print("     (no zip here: the packages weren't built)")
    with tempfile.TemporaryDirectory() as d:
        there = pathlib.Path(d)
        for name in ("agents", "examples", "reference", "scripts", "skills"):
            shutil.copytree(ROOT / name, there / name)
        subprocess.run(["bash", str(there / "scripts" / "build-claude-ai-zips.sh")], check=True, capture_output=True)
        dead, packages = [], sorted((there / "dist").glob("*.zip"))
        for file in packages:
            shutil.unpack_archive(str(file), str(there / "out"))
            own = (there / "out" / file.stem).resolve()
            for text in sorted(own.rglob("*.md")):
                for to in [(text.parent / t).resolve() for t in re.findall(r"\]\(([^)\s]+)\)", text.read_text(encoding="utf-8")) if not re.match(r"https?:|_blob/|#", t)]:
                    dead += [] if to.exists() and own in to.parents else [f"{text.relative_to(own.parent)} links to {to}"]
            top = (own / "SKILL.md").read_text(encoding="utf-8")
            assert "CLAUDE_PLUGIN_ROOT" not in top and top.count('python3 "${CLAUDE_SKILL_DIR}/reference/model.py"') == 2 and (own / "reference" / "model.py").is_file(), own
        assert len(packages) == len([*SKILLS.glob("*/SKILL.md")]) and not dead, dead


if __name__ == "__main__":
    failed = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print("ok  ", name)
            except AssertionError as err:
                failed += 1
                print("FAIL", name, str(err)[:3000])
    sys.exit(1 if failed else 0)
