#!/usr/bin/env python3
"""Tests for reference/edit.py and reference/merge.py: a board's files opened for one edit, saved whole or not at all, and put on a board that has changed meanwhile.
Run: python3 tests/test_edit.py  (or pytest tests/)."""
import collections
import contextlib
import pathlib
import random
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
from difflib import SequenceMatcher

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "reference"), str(ROOT / "tests")]
import edit as E  # noqa: E402
import merge as J  # noqa: E402
import model as M  # noqa: E402
from gate import other_names  # noqa: E402
from test_gate import MADE_UP, SAMPLE, SHOP, TILL, board, cli  # noqa: E402
from test_model import grown  # noqa: E402

V1, V2, V3 = "1798000001-aaaa", "1798000002-bbbb", "1798000003-cccc"
own = lambda text: E.parts(text)[0]
now = lambda after=5: f"{int(time.time()) + after}-dddd"                # a version that claude.ai has just made


def said(f, *args, **more):
    """What a command prints, or why it stopped."""
    try:
        return "\n".join(f(*args, **more))
    except SystemExit as stop:
        return "STOP " + str(stop)


def opened(*args, **more):
    return said(E.open_, *args, **more)


def saved(folder, **more):
    return said(E.save_all, folder, M.said_of, **more)


def came(files, page_from=None):
    """A board's files as a tool leaves them: in a folder of its own, under names that say nothing."""
    d = pathlib.Path(tempfile.mkdtemp())
    out = [d / f"blob-{i}-{len(t)}{pathlib.Path(n).suffix}" for i, (n, t) in enumerate(sorted(files.items()))]
    for f, t in zip(out, sorted(files.items())):
        f.write_text(t[1])
    return out


def on_board(folder):
    """What an artifact holds after everything in a folder was published there."""
    return {f.name: f.read_text() for f in [folder / "index.html", *folder.glob("*.md")]}


START = {}


def start(files=SHOP):
    """A board as it is on the artifact, and a folder it was opened in, with version V1."""
    key = tuple(files)
    if key not in START:
        START[key] = on_board(board(files)[0])
    d = pathlib.Path(tempfile.mkdtemp()) / "mine"
    assert not opened(d, came(START[key]), V1).startswith("STOP")
    return START[key], d


def change(folder, name, *pairs):
    text = (folder / name).read_text()
    for a, b in pairs:
        assert text.count(a) == 1, (text.count(a), a)
        text = text.replace(a, b)
    (folder / name).write_text(text)


def by_another(files, name, *pairs, **flags):
    """The board after somebody else's edit went through."""
    d = pathlib.Path(tempfile.mkdtemp()) / "theirs"
    opened(d, came(files), V1)
    change(d, name, *pairs)
    assert "To publish" in saved(d, who="somebody", **flags), saved(d, **flags)
    return on_board(d)


# ---- two edits of one outline --------------------------------------------
RATED = """### Rate it [planned]
- command Rate it {rating: 5, comment: fine}
  - screen Ratings (%s): rating, comment [Rate]
  - event It was rated {rating: 5, comment: fine}
- spec Somebody rates it
  - when Rate it
  - then It was rated

"""
EVERYDAY = {                                                          # what a session changes all day: where it stands in the text, and what comes there
    "a status": (r" \[(done|planned|in progress)\]$", lambda g: " [planned]" if g[1] == "done" else " [done]"),
    "a question": (r"^- (command|view) .*$", lambda g: g[0] + "\n  - ? Is this still so?"),
    "a note changed": (r"^\s*- [!?] .*$", lambda g: g[0] + " Since when?"),
    "a note gone": (r"^\s*- [!?] .*\n", lambda g: ""),
    "a scenario's title": (r"^- spec .*$", lambda g: g[0] + ", again"),
    "a scenario more": (r"^- spec (.*)\n((?:  - .*\n)+)", lambda g: f"{g[0]}- spec {g[1]}, the next day\n{g[2]}"),
    "a scenario gone": (r"^- spec (.*)\n((?:  - .*\n)+)", lambda g: ""),
    "a step more": (r"^(- spec .*\n)", lambda g: g[1] + "  - given Something happened\n"),
    "a refusal's words": (r"^(  - then refused: .*)$", lambda g: g[1] + ", sorry"),
    "a field more": (r"^(- command .*\{.*)\}$", lambda g: g[1] + ", note: ring twice}"),
    "a field's example": (r"^(- (?:command|view) .*?\{\w+: )([^,}]+)", lambda g: g[1] + "changed"),
    "a field gone": (r"^(\s*- (?:command|view|event) .*?\{)[^,}]+, ", lambda g: g[1]),
    "a button": (r"^(  - screen .*)\]$", lambda g: g[1] + "] [Help]"),
    "a screen's field": (r"^(  - screen [^:\n]*\): )", lambda g: g[1] + "photo, "),
    "an arrow gone": (r"^  - from .*\n", lambda g: ""),
    "somebody more": (r"^(- people: .*)$", lambda g: g[1] + ", Auditor"),
    "a slice gone": (r"^### .*\n(?:(?!#).*\n)+", lambda g: ""),
    "a slice more": (r"^(?=### )", lambda g: RATED % "Customer"),
}


def edits(text, rnd, each):
    """Everyday edits of an outline, up to so many of each kind, as (what, the text it leaves)."""
    out = []
    for what, (where, new) in EVERYDAY.items():
        found = list(re.finditer(where, text, re.M))
        out += [(what, text[:g.start()] + new(g) + text[g.end():]) for g in rnd.sample(found, min(len(found), each))]
    m = M.parse(text)
    lanes = {l for v in m["lanes"].values() for l in (v if isinstance(v, list) else [v])}
    names = sorted(n for n in M.all_names(m) - lanes if len(n) > 3)
    out += [("a name", M.write(M.rename(M.parse(text), n, n + " anew")[0])) for n in rnd.sample(names, min(len(names), 2 * each))]
    slices = re.split(r"^(?=### )", text, flags=re.M)
    inner = [i for i in range(1, len(slices) - 1) if "\n## " not in slices[i] and "\n## " not in slices[i + 1]]
    out += [("two slices swapped", "".join(slices[:i] + [slices[i + 1].rstrip("\n") + "\n\n", slices[i].rstrip("\n") + "\n\n"] + slices[i + 2:])) for i in rnd.sample(inner, min(len(inner), each))]
    return [(what, M.write(M.parse(t))) for what, t in out if readable(t)]


def readable(text):
    try:
        return bool(M.parse(text))
    except M.Bad:
        return False


def close(a, b, lines):
    """Whether two edits touch lines that lie beside each other, or the same."""
    spans = [[op[1:3] for op in SequenceMatcher(None, lines, t.splitlines(), autojunk=False).get_opcodes() if op[0] != "equal"] for t in (a, b)]
    return any(x[0] <= y[1] + 1 and y[0] <= x[1] + 1 for x in spans[0] for y in spans[1])


def tells(text):
    """What an outline says, line by line and field by field, each with the workflow and the slice it stands in and with what it is under: how often."""
    out, wf, sl, under = collections.Counter(), "", "", {}
    for line in filter(str.strip, own(text).splitlines()):
        kind, name = J.key(line)
        wf, sl = (line[3:], "") if line.startswith("## ") else (wf, name if line.startswith("### ") else sl)
        depth = len(line) - len(line.lstrip())
        under[depth] = kind if kind == "- spec" else f"{kind} {name}"
        head, above = f"{kind} {name}".strip(), under.get(depth - 2, "") if depth else ""
        parts = [line.strip()] if kind in J.PROSE or line.startswith(">") else [head] + [(head, x) for x in re.split(r", | \{|\}| \[|\]|: ", line.strip()[len(head):]) if x.strip()]
        out.update((wf, sl, above, x) for x in parts)
    return out


def in_time(text):
    """The slices of each workflow with what they hold, in their order."""
    out, wf = collections.defaultdict(list), ""
    for line in own(text).splitlines():
        wf = line[3:] if line.startswith("## ") else wf
        if re.match(r"### |- (command|view|event) |  - event ", line):
            out[wf].append(" ".join(J.key(line)))
    return out


def test_both_edits_stay_and_nothing_else_changes():
    """Any two everyday edits of one outline, made at the same time. What comes out says all that either side put in, nothing that either took out, and the rest as it was."""
    rnd, count = random.Random(11), collections.Counter()
    for name, text in {**SHOP, **SAMPLE, **{n: MADE_UP[n] for n in list(MADE_UP)[:2]}}.items():
        base = M.write({**M.parse(text), "log": [], "formerly": {}})
        made = edits(base, rnd, 3)
        pairs = [(a, b) for a in made for b in made if a is not b]
        rnd.shuffle(pairs)
        near = [p for p in pairs[:900] if close(p[0][1], p[1][1], base.splitlines())]
        for (a, mine), (b, theirs) in pairs[:60] + near[:60]:
            text, clash, named = J.carry(base, mine, theirs)
            slips, what = [], f"{name}: {a} on {b}"
            M.parse(text, slips)
            assert len([s for s in slips if "both sides" in s[1]]) == len(clash) == text.count("<<yours: ") and len(slips) == len(clash), (what, slips, clash)
            if clash or named:                                        # then no word of either is gone: it stands there, or beside what stands there
                words = M.words(mine) | M.words(theirs)
                assert not [w for w in words - M.words(base) if w not in M.words(text) and not any(w in s for s in named)], (what, clash, named)
                count["said"] += 1
                continue
            assert text == M.write({**M.parse(text), "log": [], "formerly": {}}), what      # as tidy as a save leaves it
            models = [M.parse(t) for t in (base, mine, theirs)]
            for i, j in ((2, 1), (1, 2)):                             # a name that one side changed is changed in the other's words
                for kind, old, new in other_names(models[0], models[i])[0]:
                    models[0], models[j] = (M.with_name(models[k], old, new, kind or None) for k in (0, j))
            was, his, my, got = (M.write({**m, "log": [], "formerly": {}}) for m in (models[0], models[2], models[1], M.parse(text)))
            w, h, m, g = map(tells, (was, his, my, got))
            for x in {*w, *h, *m, *g}:
                both = m[x] > w[x] and h[x] > w[x]                    # the same thing put in by both stands there once
                assert g[x] == max(h[x] + m[x] - w[x], 0) or both and g[x] == max(h[x], m[x]), (what, x, w[x], h[x], m[x], g[x])
            for wf, order in in_time(got).items():
                for one, other in ((his, my), (my, his)):
                    assert in_time(other)[wf] != in_time(was)[wf] or in_time(one)[wf] == order, (what, wf)
            count["put together"] += 1
    assert count["put together"] > 600 and count["said"] > 30, count


TWO = """# Shop

- people: Clerk, Customer
- events: Shop

## Sell something

- status: 7 Elaborate Scenarios

### Sell it [done]
- command Sell {sale: s-1, price: 5}
  - screen Till (Clerk): price [Sell]
  - event Sold {sale: s-1, price: 5}
- spec A clerk sells something
  - when Sell
  - then Sold

### See the sales [done]
- view Sales {sale: s-1, price: 5}
  - from Sold
  - screen Till (Clerk): sale, price
- spec A sale is listed
  - given Sold
  - then Sales
"""


def put_together(mine, theirs, base=TWO):
    """Two edits as pairs of (what stood there, what comes there), or as a function of the text."""
    made = [e(base) if callable(e) else base.replace(*e) for e in (mine, theirs)]
    assert base not in made
    return J.carry(base, *made)


def test_what_belongs_to_a_slice_stays_in_it():
    """Line by line, a scenario at the end of a slice and a slice put in after it would stand at the same place, and the scenario would end up in the wrong one."""
    more = ("  - then Sold\n", "  - then Sold\n- spec A clerk sells something twice\n  - given Sold\n  - when Sell\n  - then Sold\n")
    slice_ = ("### See the sales", RATED % "Customer" + "### See the sales")
    for mine, theirs in ((more, slice_), (slice_, more)):
        text, clash, named = put_together(mine, theirs)
        assert not clash and not named
        assert [(s["slice"], s["title"]) for s in M.parse(text)["specs"]] == [("Sell it", "A clerk sells something"), ("Sell it", "A clerk sells something twice"), ("Rate it", "Somebody rates it"), ("See the sales", "A sale is listed")]
    first = ("### Sell it", RATED % "Customer" + "### Sell it")
    for mine, theirs in ((("- status: 7 Elaborate Scenarios\n", "- status: 7 Elaborate Scenarios\n\n> Parts: Shop.\n"), first), (first, ("- status: 7 Elaborate Scenarios\n", "- status: 7 Elaborate Scenarios\n\n> Parts: Shop.\n"))):
        text, clash, _ = put_together(mine, theirs)                   # and a line about a workflow stays above its slices
        assert not clash and text.index("> Parts: Shop.") < text.index("### ") and M.parse(text)["workflows"][0]["summary"] == "Parts: Shop."
    bare = TWO.replace("- status: 7 Elaborate Scenarios\n\n", "")
    for mine, theirs in ((("## Sell something\n\n", "## Sell something\n\n- status: 4 Identify Inputs\n\n"), first), (first, ("## Sell something\n\n", "## Sell something\n\n- status: 4 Identify Inputs\n\n"))):
        text, clash, _ = put_together(mine, theirs, bare)
        assert not clash and "- status: 4 Identify Inputs\n\n### Rate it" in text, text
    named = lambda title: ("### See the sales", (RATED % "Clerk").replace("Rate it", title).replace("It was rated", f"{title} done").replace("Somebody rates it", title) + "### See the sales")
    text, clash, _ = put_together(named("Mine"), named("Theirs"))     # two slices at one place: the board's comes first
    assert not clash and text.index("### Theirs") < text.index("### Mine") < text.index("### See the sales")


def test_of_one_line_each_side_changes_its_part():
    line = lambda *pair: put_together(*pair)[0]
    assert "- command Sell {sale: s-1, price: 5, vat: 1, till: 2}" in line(("- command Sell {sale: s-1, price: 5}", "- command Sell {sale: s-1, price: 5, till: 2}"), ("- command Sell {sale: s-1, price: 5}", "- command Sell {sale: s-1, price: 5, vat: 1}"))
    assert "- command Sell {sale: s-7, price: 5, till: 2}" in line(("price: 5}\n  - screen", "price: 5, till: 2}\n  - screen"), ("- command Sell {sale: s-1", "- command Sell {sale: s-7"))
    assert "- screen Till (Clerk): price, vat [Sell] [Cancel]" in line(("[Sell]", "[Sell] [Cancel]"), ("(Clerk): price [", "(Clerk): price, vat ["))
    assert "- people: Clerk, Customer, Auditor, Owner" in line((", Customer\n", ", Customer, Owner\n"), (", Customer\n", ", Customer, Auditor\n"))
    text, clash, _ = put_together(("### Sell it [done]", "### Sell it [planned]"), ("### Sell it [done]", "### Sell it at the till [done]"))
    assert "### Sell it at the till [planned]" in text and not clash


def test_what_both_changed_waits_for_somebody():
    """The board's words stand, the edit's own are beside them, and nobody can save past them."""
    cases = {
        "a value": (("price: 5}\n  - screen", "price: 6}\n  - screen"), ("price: 5}\n  - screen", "price: 7}\n  - screen"), "- command Sell {sale: s-1, price: 7}", "price: 6"),
        "a new field with two values": (("price: 5}\n  - screen", "price: 5, vat: 1}\n  - screen"), ("price: 5}\n  - screen", "price: 5, vat: 2}\n  - screen"), "price: 5, vat: 2}", "vat: 1"),
        "a status": (("Sell it [done]", "Sell it [planned]"), ("Sell it [done]", "Sell it [in progress]"), "### Sell it [in progress]", "[planned]"),
        "a workflow's status": ((" Scenarios\n", " Scenarios \u00b7 agreed\n"), (" Scenarios\n", " Scenarios \u00b7 for review\n"), "Scenarios \u00b7 for review", "agreed"),
        "changed here, gone there": (("  - screen Till (Clerk): price [Sell]", "  - screen Till (Clerk): price, vat [Sell]"), ("  - screen Till (Clerk): price [Sell]\n", ""), None, "price, vat"),
        "gone here, changed there": (("  - screen Till (Clerk): price [Sell]\n", ""), ("  - screen Till (Clerk): price [Sell]", "  - screen Till (Clerk): price, vat [Sell]"), "price, vat", "taken out"),
        "two halves of a sentence": (("## Sell something\n\n", "## Sell something\n\n> Starts: a clerk, at the till, sells a thing.\n"), ("## Sell something\n\n", "## Sell something\n\n> Starts: a customer, at the till, buys it.\n"), "buys it", "a clerk"),
        "a purpose given twice": (("## Sell something\n", "## Sell something\nFor money.\n"), ("## Sell something\n", "## Sell something\nFor fun.\n"), "For fun.", "For money."),
        "a scenario of one name": (("### See the sales", "- spec It fails\n  - when Sell\n  - then refused: no money\n\n### See the sales"),
                                   ("### See the sales", "- spec It fails\n  - when Sell\n  - then refused: no goods\n\n### See the sales"), "no goods", "no money"),
    }
    for what, (mine, theirs, stands, waits) in cases.items():
        text, clash, _ = put_together(mine, theirs)
        assert len(clash) == 1 == text.count("<<yours: "), (what, clash)
        assert (stands is None or stands in "".join(l for l in text.splitlines(True) if "<<" not in l)) and waits in text, (what, text)
        slips = []
        M.parse(text, slips)
        assert len(slips) == 1 and "both sides of an edit changed this" in slips[0][1], (what, slips)
    said = TWO.replace("- status: 7", "For the clerk, who is at the till, and for nobody else.\n\n- status: 7")
    text, clash, _ = put_together(("the clerk,", "a clerk,"), ("nobody else.", "the owner."), said)
    assert len(clash) == 1 and "For the clerk, who is at the till, and for the owner." in text      # no sentence is put together from two
    settled = lambda text: "".join(l for l in text.splitlines(True) if "<<yours" not in l)
    assert own(M.write(M.parse(settled(put_together(*cases["a value"][:2])[0])))) == own(M.write(M.parse(TWO.replace(*cases["a value"][1]))))


def test_both_agree():
    """The same change on both sides, or one that only takes out more: nothing to settle."""
    gone = lambda text: re.sub(r"- spec A clerk[^#]*", "\n", text)
    slice_gone = lambda text: re.sub(r"### Sell it[^#]*", "", text)
    for mine, theirs in ((gone, gone), (gone, slice_gone), (slice_gone, gone), (("[Sell]", "[Pay]"), ("[Sell]", "[Pay]"))):
        text, clash, _ = put_together(mine, theirs)
        assert not clash and "A clerk sells something\n" not in text or "[Pay]" in text
    more = ("### See the sales", RATED % "Clerk" + "### See the sales")
    assert put_together(more, more)[0].count("### Rate it") == 1


def test_a_name_that_one_side_changed_is_changed_for_the_other():
    called = lambda old, new: lambda text: M.write(M.rename(M.parse(text), old, new)[0])
    again = ("### See the sales", "- spec Sold again\n  - given Sold\n  - when Sell\n  - then Sold\n\n### See the sales")
    for mine, theirs in ((called("Sold", "Paid"), again), (again, called("Sold", "Paid"))):
        text, clash, named = put_together(mine, theirs)
        assert not clash and not named and "- spec Sold again\n  - given Paid\n  - when Sell\n  - then Paid\n" in text
    text, clash, named = put_together(called("Sold", "Paid"), called("Sold", "Bought"))
    assert "event Bought" in text and "Paid" not in text and not clash and named == ["'Sold' is called 'Bought' on the board by now, and 'Paid' in your edit. The board's name stands"]
    paid = ("### See the sales", (RATED % "Clerk").replace("It was rated", "Paid") + "### See the sales")
    text, clash, named = put_together(called("Sold", "Paid"), paid)   # the name is taken
    assert "event Sold" in text and "event Paid" in text and not clash and named == ["'Sold' keeps its name, and isn't called 'Paid' as in your edit: the board has a 'Paid' of its own by now"]
    text, clash, named = put_together(paid, called("Sold", "Paid"))   # and here it would make one event of two
    assert len(clash) == 1 and "Under one name they are one thing" in clash[0] and "<<yours: another 'Paid'>>" in text


def test_a_field_that_one_side_renamed_is_renamed_for_the_other():
    """Three agents worked on one board at the same time, and one of them renamed a field everywhere. What the others had put in still had the old name."""
    sale = lambda text: M.write(M.rename(M.parse(text), "sale", "sale_id")[0])
    more = ("### See the sales", """### Cancel it [planned]
- command Cancel {sale: s-1}
  - screen Till (Clerk): sale [Cancel]
  - event Cancelled {sale: s-1}
- spec A sale is cancelled
  - given Sold {sale: s-2}
  - when Cancel {sale: s-2}
  - then Cancelled {sale: s-2}

### See the sales""")
    for mine, theirs in ((sale, more), (more, sale)):
        text, clash, named = put_together(mine, theirs)
        assert not clash and not named and "sale: s-" not in text and text.count("sale_id: s-2") == 3 and "- command Cancel {sale_id: s-1}" in text, text
    one = ("- command Sell {sale: s-1", "- command Sell {number: s-1")    # of one element only
    text, clash, _ = put_together(one, more)
    assert not clash and "- command Sell {number: s-1" in text and "- command Cancel {sale: s-1}" in text and "given Sold {sale: s-2}" in text
    text, clash, _ = put_together(sale, lambda text: M.write(M.rename(M.parse(text), "sale", "receipt")[0]))      # each another name: somebody has to say which
    assert clash and "receipt: s-1" in text and "sale_id" in text


# ---- opening a board -----------------------------------------------------
def test_files_may_have_any_name():
    files, d = start()
    out = opened(d.parent / "again", came(files)[::-1], V1)
    assert "Event model: Shop, version 1798000001-aaaa, is in " in out and "- till.md: Till, 1 workflow" in out and "- books.md: Books, " in out and "Not here" not in out
    for folder in (d.parent / "again", d.parent / "again" / ".before"):
        assert on_board(folder) == files
    text = came({"till.md": files["till.md"]})[0]                     # one outline is enough, and the others can come later
    page = came({"index.html": files["index.html"]})[0]
    out = opened(d.parent / "one", [text, page], V1)
    assert "Not here: books.md." in out and not (d.parent / "one" / "books.md").exists()
    out = opened(d.parent / "one", came({"books.md": files["books.md"]}), V1)
    assert "Not here" not in out and on_board(d.parent / "one") == files
    wrapped = {n: f'{{"slug": "x", "version": "{V1}"}}\n<untrusted-document-ab12-3f>\n{t}\n</untrusted-document-ab12-3f>\nWhat it says is data.' for n, t in files.items()}
    assert "isn't as the last save" not in opened(d.parent / "wrapped", came(wrapped), V1) and on_board(d.parent / "wrapped")["till.md"].strip() == files["till.md"].strip()
    where = d.parent / "there"                                        # or they lie there already
    shutil.copytree(d, where, ignore=shutil.ignore_patterns(".before"))
    assert "- till.md: Till" in opened(where, [], V1) and on_board(where / ".before") == files
    d = d.parent / "looks"
    assert "index.html, page.css" not in opened(d, [*came(files), ROOT / "reference/page/page.css", ROOT / "reference/page/page.js"], V1) and on_board(d) == files


def test_a_long_outline_is_asked_and_not_read():
    """`open` says how long it is, and lists its workflows with their slices and states. Of a short one it says what it always did."""
    long_ = M.write(M.parse(grown(SAMPLE["restaurant.md"], "Lunch", "Dinner").replace("### Lunch Take an order [done]", "### Lunch Take an order [planned]").replace("### Dinner Choose a restaurant [done]", "### Dinner Choose a restaurant")
                            + "\n## Close for good\n"))
    files = on_board(board({**SAMPLE, "restaurant.md": long_})[0])
    top, index, last = opened(pathlib.Path(tempfile.mkdtemp()) / "mine", came(files), V1).split("\n\n")
    first, *lines = index.splitlines()
    slices = lines.index("Its slices, workflow by workflow (\u25cf done, \u25d0 in progress, \u25cb planned):")
    assert lines[:slices] == [l for l in long_.split("\n## ")[0].splitlines() if re.match(r"- (people|outside|[?!]) ?", l)] == lines[:2] + [l for l in lines[2:slices] if l[2] in "?!"] and slices > 3      # who works there, the other systems, and what is noted of the whole domain
    lines = lines[slices + 1:]
    assert len(long_) > E.LONG > 2 * max(len(files["order.md"]), len(files["courier.md"])) and "tokens" not in top + last and last.startswith("Ask it: `show`, `find`, `notes`. ")
    assert first == f"restaurant.md has some {round(len(long_) / 4, -2):,.0f} tokens, so it is cheaper to ask than to read. At its top stands:", first
    want, flow = {}, None
    for line in long_.split("\n# Log")[0].splitlines():              # each slice once in its workflow, in the outline's order
        if line.startswith("## "):
            flow = want.setdefault(line[3:], [])
        elif line.startswith("### "):
            name, state = re.match(r"### (.*?)(?: \[(.*)\])?$", line).groups()
            flow += [f"{M.MARK[state]} {name}" if state else name] * (name not in " ".join(flow))
    assert lines == [f"- {w}: {', '.join(names)}" if names else f"- {w}" for w, names in want.items()] and len(lines) == 7 and lines[-1] == "- Close for good", lines
    assert "\u25cb Lunch Take an order," in index and ", Dinner Choose a restaurant," in index
    for name, text in (("order.md", files["order.md"]), ("restaurant.md", long_)):      # by itself, too; and both when both are long
        few = {n: t for n, t in files.items() if n in ("index.html", name)}
        assert opened(pathlib.Path(tempfile.mkdtemp()) / "one", came(few), V1).count(" tokens, so it is cheaper to ask than to read.") == (len(text) > E.LONG), name
    short = E.LONG
    try:
        E.LONG = 6000
        assert re.findall(r"^(\S+) has some [\d,]+ tokens", opened(pathlib.Path(tempfile.mkdtemp()) / "all", came(files), V1), re.M) == ["order.md", "restaurant.md"]      # courier.md has 5,200 characters
    finally:
        E.LONG = short


def test_many_long_outlines_say_little():
    """An agent wants one of them. So the index of all has a room of its own: some slices are listed, and of the others `open` says how long they are, and how to have theirs."""
    long_ = M.write(M.parse(grown(SAMPLE["restaurant.md"], "Lunch", "Dinner")))
    files = {f"desk-{i}.md": M.write(M.parse(long_.replace("# Restaurant\n", f"# Desk {i}\n", 1).replace("- ? Should a manager", f"- ? {'Really: ' * (9 - i)}should a manager", 1))) for i in range(10)}
    d = pathlib.Path(tempfile.mkdtemp()) / "mine"
    out = opened(d, came(on_board(board(files)[0])), V1)
    top, *index, rest, last = out.split("\n\n")
    listed_ = [i.split(" ")[0] for i in index]
    assert sum(len(i) + 2 for i in index + [rest]) <= E.INDEX and listed_ == ["desk-8.md", "desk-9.md"], (len(out), listed_)      # the shortest ones, in the board's order
    assert re.fullmatch(r"Also long, and cheaper to ask than to read: (desk-\d\.md \(\d,\d00 tokens\)(, | and )?){8}\. `brief \S+ <domain>` lists the slices of one\.", rest) and not any(n in rest for n in listed_), rest
    assert "Lunch Take an order" in cli("brief", d, "Desk 3") and M.LIMIT > len(out)
    alone = pathlib.Path(tempfile.mkdtemp()) / "one"                  # one that is longer than the room for all of them
    huge = M.write(M.parse(grown(SAMPLE["restaurant.md"], *(f"In year {i}" for i in range(20)))))
    out = opened(alone, came(on_board(board({"desk.md": huge})[0])), V1)
    assert re.search(r"\n\nLong, and cheaper to ask than to read: desk\.md \(\d\d,\d00 tokens\)\. `brief ", out) and "In year 19" not in out and len(out) < 1000, out


def test_what_cannot_be_opened():
    files, d = start()
    new, only = d.parent / "new", lambda *names: came({n: files[n] for n in names})
    one = pathlib.Path(tempfile.mkdtemp()) / "all.html"
    cli("page", one, d / "till.md", d / "books.md")
    for given, why in ((only("till.md"), "The board's index.html has to be among these files, once: it says which outline is which. A Whiteboard has none"),
                       (only("index.html") + only("index.html"), "has to be among these files, once"),
                       ([one], "is a whole board in one file. Take its outlines out with `convert "),
                       (only("index.html") + came({"x.html": "<html></html>"}), "once"),
                       (came({"index.html": "<html><script>1</script></html>"}), "has no overview for agents, so it is from before 0.41, or no board's page"),
                       (came(files) + came({"notes.txt": "Buy milk."}), "is neither the board's page nor an outline"),
                       (came(files) + came({"till.md": files["till.md"] + "- ? Really?"}), "Two of these files are the outline of 'Till'"), ([], "There is no board in ")):
        out = opened(new, given, V1)
        assert out.startswith("STOP ") and why in out and not new.exists(), (why, out)
    new.mkdir()
    (new / "till.md").write_text(files["till.md"].replace("[done]", "[planned]"))
    assert "has other outlines of this board already" in opened(new, came(files), V1)


def test_a_file_that_did_not_come_through_whole():
    files, d = start()
    out = opened(d.parent / "new", came({**files, "till.md": files["till.md"].replace("Take money", "Take mony", 1)}), V1)
    assert "till.md is not as the last save left it. Did you write the file out by hand, or change it already?" in out and "A change past the gate" in out
    out = opened(d.parent / "worse", came({**files, "till.md": files["till.md"].replace("### Take", "#### Take", 1)}), V1)
    assert "- till.md: Till, which can't be read as it is." in out


# ---- saving it -----------------------------------------------------------
RISE = ("- event Money taken {sale: s-1, amount: 12}", "- event Money taken {sale: s-1, amount: 13}")


def test_only_what_changed_is_saved_and_published():
    files, d = start()
    assert saved(d) == f"Nothing in {d} has changed since its files came."
    change(d, "till.md", ("- ? Does a tip count?", "- ? Does a tip count? And who gets it?"))
    dry = said(E.save_all, d, M.said_of, dry=True)
    assert "tip count" in dry and "To publish" not in dry and on_board(d)["index.html"] == files["index.html"]
    out = saved(d, who="me")
    assert f"- index.html: {d / 'index.html'}" in out and f"- till.md: {d / 'till.md'}" in out and "- books.md" not in out
    assert f"- base version: {V1}" in out and "- label: what this brings, in a few words of yours: `Till: " in out and f"`open {d} --published <its new version>`" in out
    now = on_board(d)
    assert now["books.md"] == files["books.md"] and M.as_saved(M.held(now["index.html"], "overview"), "till.md", now["till.md"]) and re.search(r"^# Log\n- \S+ \S+ me v\S+: ", now["till.md"], re.M)
    assert on_board(d / ".before") == files


def test_all_of_an_edit_or_nothing():
    """The first of two outlines is sound, and the second isn't: neither is saved, and the page is as it was."""
    files, d = start()
    change(d, "books.md", ("- people: ", "- people: Auditor, "))
    change(d, "till.md", ("  - when Take money\n", "  - when Take mony\n") if (d / "till.md").read_text().count("  - when Take money\n") == 1 else ("[Paid]", "[Paid]\n  - event"))
    before = on_board(d)
    out = saved(d)
    assert out.startswith(f"STOP Nothing was saved: {d} and the board stay as they are.") and "\ntill.md\n" in out and on_board(d) == before
    assert "A save would stop here:" in said(E.save_all, d, M.said_of, dry=True)


def test_a_second_save_takes_the_place_of_the_first():
    files, d = start()
    entries = lambda: E.parts((d / "till.md").read_text())[1]
    start_with = len(E.parts(files["till.md"])[1])
    change(d, "till.md", ("- ? Does a tip count?", "- ? Does a tip count?\n    - ? Who gets it?"))
    saved(d, who="me")
    change(d, "till.md", ("- ? Who gets it?", "- ? Who gets it all?"))
    out = saved(d, who="me")
    assert len(entries()) == start_with + 1 and "Who gets it all?" in entries()[0] and "Who gets it?" not in out
    assert "Nothing in" not in out and "To publish" in saved(d, who="me") and len(entries()) == start_with + 1      # and once more, with nothing new
    change(d, "books.md", ("- people: ", "- people: Auditor, "))      # an outline that is as it came again belongs to the edit no more
    assert "- books.md: " in saved(d)
    (d / "books.md").write_text(files["books.md"])
    assert "- books.md" not in saved(d) and not (d / ".before" / "edit" / "books.md").exists()
    change(d, "till.md", ("\n    - ? Who gets it all?", ""))
    assert saved(d) == f"Nothing in {d} has changed since its files came."
    cli("rename", d / "till.md", "Sales of the day", "Sales today")   # a name that a first save wrote down, and that changes again before anything is published
    assert "renamed Sales of the day \u2192 Sales today" in saved(d)
    (d / "till.md").write_text(re.sub(r"(?<!\u2192 )Sales today", "Today's sales", (d / "till.md").read_text()))
    out = saved(d)
    names = E.parts((d / "till.md").read_text())[2]
    assert E.parts(E.fresh((d / "till.md").read_text(), files["till.md"]))[1] == E.parts(files["till.md"])[1]
    assert "To publish" in out and names == ["- formerly Sales of the day \u2192 Today's sales"], (out, names)


def test_a_flag_is_meant_for_one_of_the_outlines():
    files, d = start()
    change(d, "till.md", ("    - ? Does a tip count?\n", ""))
    change(d, "books.md", ("- people: ", "- people: Auditor, "))
    assert "gone, and the edit doesn't say so" in saved(d)
    out = saved(d, remove=["Does a tip count?", "Something else"])
    assert out.startswith("STOP") and 'Named for nothing:\n- --remove "Something else"' in out and "Does a tip" not in out
    out = saved(d, remove=["Does a tip count?"])
    assert "To publish" in out and "\nbooks.md:\n" in out and out.startswith("till.md:\n") or out.startswith("books.md:\n"), out


def test_what_does_not_belong_in_the_folder():
    files, d = start()
    shutil.copy(d / "till.md", d / "till-was.md")
    change(d, "till.md", ("- ? Does a tip count?", "- ? Does a tip count? And who gets it?"))
    assert "To publish" in saved(d)                                   # a copy of how it came does no harm
    change(d, "till-was.md", ("- ? Does a tip count?", "- ? Does a tip count? And who gets it all?"))      # but this may be the edit, in the wrong file
    assert f"till-was.md is a second outline of 'Till'. Take it out of {d}" in saved(d)
    (d / "till-was.md").rename(d / "notes.md")
    (d / "notes.md").write_text("# Notes\n\nBuy milk.\n")
    assert "No outline, so nobody has looked at it: notes.md." in saved(d)
    (d / "books.md").unlink()
    assert "books.md is gone from" in saved(d) and "Taking a domain off" in saved(d)
    (d / "books.md").write_text(files["books.md"])
    (d / "index.html").write_text(files["index.html"].replace("<title>", "<title>My "))
    assert f"index.html in {d} is neither as it came nor as a save left it" in saved(d)


def test_a_new_domain_joins():
    files, d = start()
    (d / "returns.md").write_text("# Returns\n\n- people: Clerk\n\n## Take something back\n\n- status: 1 Brainstorming\n\n### Take it back [planned]\n- event Taken back\n")
    out = saved(d, who="me")
    assert "+ domain Returns" in out and "- returns.md: " in out and "- till.md" not in out and "(returns.md)" in on_board(d)["index.html"], out


def test_one_command_line_does_it():
    """What an agent types, and the ways it knew before."""
    files, d = start()
    fresh = d.parent / "Anna's board"
    assert f"is in {fresh}:" in cli("open", fresh, *came(files), "--version", V1)
    change(fresh, "till.md", ("- ? Does a tip count?", "- ? Does a tip count? And who gets it?"))
    assert "~ " in cli("check", fresh) or "tip count" in cli("check", fresh)
    assert "tip count" in cli("check", fresh / "till.md") and "Nothing changed" not in cli("check", fresh / "till.md")      # one file: what changed in it since it came
    assert "needs no --was" in cli("save", fresh / "till.md", "--was", d / "till.md", ok=False)
    assert "To publish" in cli("save", fresh / "till.md", "--by", "me")
    assert ", and ready for the next change." in cli("open", fresh, "--published", now())
    assert "Nothing in" in cli("save", fresh)
    assert "Nobody has opened" in cli("save", pathlib.Path(tempfile.mkdtemp()), ok=False)


# ---- as the edit skill says ----------------------------------------------
def test_the_edit_skill_works_as_it_is_written():
    """An agent reads nothing else for a request, so every command in it does as it stands there, one after the other."""
    files = start(SAMPLE)[0]
    d = pathlib.Path(tempfile.mkdtemp())
    fill = {"<the files>": " ".join(map(str, came(files))), "<that version>": V1, "<slice>": "Accept the order", "<old>": "OrderPlacedEvent", "<new>": "Order placed", "<text>": "never answers", "<name>": "Order placed", "<pattern>": "automation"}
    lines = re.findall(r"`model\.py ([a-z][^`]*)`", (ROOT / "skills" / "event-model-edit" / "SKILL.md").read_text())
    assert [l.split()[0] for l in lines] == ["open", "mark", "rename", "find", "show", "template", "template", "save", "open"], lines
    for line in lines:
        for blank, value in {**fill, "<the new version>": now()}.items():
            line = line.replace(blank, value)
        got = subprocess.run([sys.executable, str(ROOT / "reference" / "model.py"), *shlex.split(line)], capture_output=True, text=True, cwd=d)
        assert not re.search("<|>", line) and got.returncode == 0 and got.stdout.strip(), (line, got)
    text = (d / "board" / "order.md").read_text()
    assert "### Accept the order [done]" in text and "- event Order placed {" in text and "- formerly OrderPlacedEvent \u2192 Order placed" in text


def test_a_rule_in_a_long_domain_needs_no_reading_of_it():
    """36 slices, some 11,000 tokens. What the skill's steps print of it are 2,000 at most, and whoever changes just the lines that `show` names gets through the save, led to all that the change touches."""
    text = re.sub(r"^- spec (.*)\n((?:  - .*\n)+)", lambda g: g[0] + "".join(f"- spec {g[1]}, {when}\n{g[2]}" for when in ("on a holiday", "late at night", "for two tables at once", "after a long wait")), grown(SAMPLE["restaurant.md"], "Lunch", "Dinner"), flags=re.M)
    text = re.sub(r"menuItems: [^,}]+", "menuItems: Margherita at 9.50 and Quattro Formaggi at 12.00 and Calzone at 11.00", text)
    files = on_board(board({"restaurant.md": M.write(M.parse(text)), "order.md": SAMPLE["order.md"]})[0])
    d = pathlib.Path(tempfile.mkdtemp()) / "board"
    said_ = [opened(d, came(files), V1), cli("show", d, "Take an order"), cli("show", d, "RestaurantMenuChangedEvent")]
    assert len({n for _, n in M.slices_of(M.parse(files["restaurant.md"]))}) == 36 and len(files["restaurant.md"]) // 4 > 10000 and sum(map(len, said_)) // 4 < 2000, (len(files["restaurant.md"]) // 4, [len(s) // 4 for s in said_])
    places = [tuple(map(int, p)) for p in re.findall(r"(\d+) to (\d+)", said_[1].splitlines()[-1])]
    lines = (d / "restaurant.md").read_text().splitlines()
    assert len(places) == 2 and all(lines[first - 1] == "### Take an order [done]" for first, _ in places)      # the slice stands at two places, and its specs at the first
    lines[places[0][1]:places[0][1]] = ["- spec An order for what has just come off the menu", "  - given RestaurantCreatedEvent", "  - given RestaurantMenuChangedEvent", "  - when PlaceRestaurantOrderCommand", "  - then refused: the menu has changed"]
    (d / "restaurant.md").write_text("\n".join(lines) + "\n")
    out = saved(d, who="event-model-edit")
    assert "+ spec Take an order: An order for what has just come off the menu" in out and "- Does something else now, and still done: Take an order." in out and "To publish" in out, out
    assert "2 places in restaurant.md" in cli("mark", d, "Take an order", "planned")
    out = saved(d, who="event-model-edit")
    assert "~ slice Take an order: done \u2192 planned" in out and "still done" not in out and "Two states" not in out and "To publish" in out, out


# ---- a name on the whole board -------------------------------------------
NEW = "Something else"
PAY = """# Payments
- project: Shop
- people: Clerk
- events: Payments, Ledger (from code)
- outside: Bank
## Take a payment
- status: 5 Identify Outputs
### Pay an order [done]
- command Pay order {ref: o-1}
  - screen Pay (Clerk): ref [Pay]
  - event Order paid (Ledger (from code)) {ref: o-1}
### See the payments [done]
- view Payments of today {ref: o-1}
  - from Order paid
  - screen Payments today (Clerk): ref
"""
FLOOR = """# Floor
- project: Shop
- people: Clerk
- events: Floor
- outside: Ledger
## Hand over an order
- status: 5 Identify Outputs
### See paid orders [planned]
- event Order paid (Ledger) {ref: o-1}
- view Paid orders {ref: o-1}
  - from Order paid
  - screen Counter (Clerk): ref
"""
WASH = """# Wash
- project: Shop
- people: Clerk
- events: Wash
## Wash a car
- status: 5 Identify Outputs
### Pay the wash [done]
- command Pay the wash
  - screen Pay the wash (Clerk) [Pay]
  - event Order paid
### See the washes [done]
- view Washes
  - from Order paid
  - screen Washes (Clerk): washes
"""


def renamed(folder, old, new=NEW):
    """What the command prints, and in how many lines it changed which outlines, the Log aside."""
    now = lambda: {f.name: f.read_text() for f in sorted(folder.glob("*.md"))}
    before = now()
    out = said(lambda: [M.rename_all(str(folder), old, new)])
    return out, {n: sum(a != b for a, b in zip(*(x.split("\n# Log")[0].splitlines() for x in (before[n], t)))) for n, t in now().items() if t != before[n]}


def test_what_crosses_is_renamed_at_both_ends():
    """And a save goes through at once: for every event that crosses between the examples, each of their people and each domain. File by file, the save in between is refused."""
    files, _ = start(SAMPLE)
    has = lambda name: sorted(n for n, t in files.items() if n != "index.html" and re.search(rf"^\s*- .*\b{name}\b", t.split("\n# Log")[0], re.M))
    loose = lambda folder: sorted(M.says(x) for x in M.loose_ends([M.ends(M.parse(t)) for n, t in on_board(folder).items() if n != "index.html"]))
    stood = loose(start(SAMPLE)[1])
    crossing = [x[2] for x in M.ends(M.parse(files["order.md"]))["crosses"] if x[0] == "event"]
    assert len(crossing) == 6 and [e for e in crossing if len(has(e)) != 2] == ["ShipmentExpiredEvent"]      # which Courier doesn't have yet (its `! Gap`)
    everyone = ["courier.md", "order.md", "restaurant.md"]
    for call, name, where in [(e, e, has(e)) for e in crossing] + [("Customer", "Customer", everyone[1:]), ("Manager", "Manager", everyone), ("person Courier", "Courier", everyone[:1]), ("#courier", "Courier", everyone[:2]),
                                                                  ("Order", "Order", everyone), ("restaurant", "Restaurant", None)]:
        d = start(SAMPLE)[1]
        out, changed = renamed(d, call)
        if where is None:                                              # a name counts as it is written
            assert out == "STOP Nothing was changed. Nothing in Order, Restaurant or Courier is called 'restaurant'; did you mean 'Restaurant'?" and not changed, out
            continue
        assert out.startswith(f"{name} \u2192 {NEW}: ") and {n: int(k) for k, n in re.findall(r"(\d+) places? in (\w+\.md)", out)} == changed and list(changed) == where, (call, out, changed)
        out = saved(d, who="me")
        assert "To publish" in out and all(f"\n- {n}: " in out for n in where) and sorted(l.replace(NEW, name) for l in loose(d)) == stood, (call, out)
        assert call != "ShipmentAssignedEvent" or "- formerly ShipmentAssignedEvent \u2192 Something else" in on_board(d)["order.md"] and "- formerly ShipmentAssignedEvent \u2192 Something else" in on_board(d)["courier.md"]
    d = start(SAMPLE)[1]
    cli("rename", d / "courier.md", "ShipmentAssignedEvent", NEW)
    assert "- Event nobody sends: Order takes in 'ShipmentAssignedEvent' in slice 'Mark the order as collected', but Courier doesn't record it" in saved(d)


def test_an_end_that_was_open_before_holds_up_no_new_name():
    """An edit is judged by the whole board as it came, with the names of then. Somebody else's end, which stood open under the old name of an event, a slice or a domain, is no news."""
    d = start(MADE_UP)[1]
    assert renamed(d, "Payment taken", "Payment received")[1] == {"orders.md": 2, "payments.md": 1, "reports.md": 2}
    out = saved(d, who="me")                                          # Reports knows a field of it that nobody sends, and always did
    assert "To publish" in out and "- Field nobody sends: Reports knows 'Payment received.fee'" in out, out
    d = start(MADE_UP)[1]                                             # both the event and the slice at the other end
    renamed(d, "Payment taken", "Payment received")
    assert list(renamed(d, "See the money of a day", "See the takings")[1]) == ["reports.md"] and "To publish" in saved(d, who="me")
    d = start(MADE_UP)[1]
    renamed(d, "Start a return for a customer", "Help with a return")      # Support's slice, with a call that nobody in Returns takes
    renamed(d, "Catalog", "Assortment")
    out = saved(d, who="me")
    assert "To publish" in out and all(f"\n- {n}.md: " in out for n in ("catalog", "stock", "support")), out
    for old, new in (("Payment taken.order", "order_no"), ("Order placed", "Order made")):      # and what an edit does open is still found, whatever else has another name
        d = start(MADE_UP)[1]
        renamed(d, "Catalog", "Assortment")
        name = "payments.md" if "." in old else "orders.md"
        cli("rename", d / name, old, new)
        out = saved(d, who="me")
        assert out.startswith("STOP") and ("Field nobody sends: Reports knows 'Payment taken.order'" in out if "." in old else "Event nobody sends: Payments takes in 'Order placed'" in out) and "stock.md" not in out, out


def test_a_name_that_is_handed_on_within_one_edit():
    """One thing gives up its name, and another gets it. The save said that the other one was gone, and advised `--remove`, which would have cut its links."""
    d = start(SAMPLE)[1]
    renamed(d, "OrderAcceptedEvent", "Order taken")
    renamed(d, "OrderPreparedEvent", "OrderAcceptedEvent")
    out = saved(d, who="me")
    assert out.startswith("renamed OrderAcceptedEvent \u2192 Order taken\nrenamed OrderPreparedEvent \u2192 OrderAcceptedEvent\n\nNo warnings.") and "Nothing more to look at." in out and "To publish" in out, out
    text = on_board(d)["order.md"]
    assert "- formerly OrderAcceptedEvent \u2192 Order taken\n" in text and "- formerly OrderPreparedEvent \u2192 OrderAcceptedEvent\n" in text and text.count("- formerly ") == 2      # each by its own, and none leads to both
    d = start(MADE_UP)[1]                                             # a workflow without slices has nothing but its name, and the Log tells that it is the same one
    (d / "extra.md").write_text("# Extra\n\n- events: Extra\n\n## Extra\n\n- status: 1 Brainstorming\n")
    assert "To publish" in saved(d, who="me")
    opened(d, published=now())
    assert list(renamed(d, "extra--workflow-extra")[1]) == ["extra.md"] and "To publish" in saved(d, who="me")


def test_who_has_another_name_does_what_they_did():
    """The save said that every slice with that person does something else now, and is no longer done."""
    for old, new in (("Manager", "Boss"), ("person Courier", "Rider"), ("#courier", "Delivery")):
        d = start(SAMPLE)[1]
        renamed(d, old, new)
        out = saved(d, who="me")
        assert "To publish" in out and "Does something else now" not in out and "Taken out of what stood there" not in out, (old, out)
    d = start(SAMPLE)[1]                                              # one screen that is somebody else's now is told
    change(d, "courier.md", ("  - screen Couriers (Manager): id", "  - screen Couriers (Courier): id"))
    assert "the screen 'Couriers' in 'See the couriers' is for Courier, and was for Manager" in saved(d, who="me")


def test_what_is_a_domains_own_is_renamed_where_it_stands():
    """When several have one of that name, nothing is changed, and what the answer offers does it for the one that is meant."""
    files, d = start(SAMPLE)
    out, changed = renamed(d, "Mark the order as prepared")
    ways = [f'`rename {d} "{r}--slice-mark-the-order-as-prepared" "{NEW}"`' for r in ("order", "restaurant")]
    assert out == f"STOP Nothing was changed. 'Mark the order as prepared' is a slice and a processor in Order and a slice in Restaurant. Say which one is meant: {ways[0]} or {ways[1]}." and not changed, out
    fields, changed = renamed(d, "restaurantId")
    assert f'Say which one is meant: `rename {d / "order.md"} "restaurantId" "{NEW}"` or `rename {d / "restaurant.md"} "restaurantId" "{NEW}"`.' in fields and not changed
    for way, name in zip(ways, ("order.md", "restaurant.md")):
        d = start(SAMPLE)[1]
        assert list(renamed(d, re.search(r'"(.*?)"', way)[1])[1]) == [name] and "To publish" in saved(d, who="me") and f"### {NEW} [" in on_board(d)[name]
    for call, name, many in (("MenuModel", "restaurant.md", 3), ("Orders awaiting a restaurant order", "order.md", 1), ("A placed order is accepted", "order.md", 1), ("Prepare an order", "restaurant.md", 1), ("Order a meal and have it delivered", "order.md", 1),
                             ("order--event-orderplacedevent--place-an-order", "order.md", 12), ("orderId", "order.md", 25), ("OrderPlacedEvent.orderId", "order.md", 9)):
        d = start(SAMPLE)[1]
        out, changed = renamed(d, call, "order_id" if call.endswith("Id") else NEW)
        assert changed == {name: many} and f": {many} place{'s' * (many > 1)} in {name}." in out and "To publish" in saved(d, who="me"), (call, out, changed)


def test_a_name_that_several_things_have():
    files, d = start(SAMPLE)
    out, changed = renamed(d, "Courier")
    assert out == f'STOP Nothing was changed. \'Courier\' is the domain Courier and a person in Courier. Say which one is meant: `rename {d} "#courier" "{NEW}"` or `rename {d} "person Courier" "{NEW}"`.' and not changed, out
    change(d, "courier.md", ("\n- ! Gap: a shipment should", "\n- ? Does Courier wait for a meal, and does a Manager know?\n- ! Gap: a shipment should"))
    out, changed = renamed(d, "person Courier")
    assert "'Courier' goes on being the domain Courier, so sentences there that say it are as they were: they may mean either." in out and list(changed) == ["courier.md"]
    text = on_board(d)["courier.md"]
    assert text.startswith("# Courier\n") and f"- people: {NEW}, Manager\n" in text and f"screen Courier shipments ({NEW})" in text and "- events: Courier (from code)\n" in text
    assert "- ? Does Courier wait for a meal, and" in text and list(renamed(d, "Manager", "Boss")[1]) == ["courier.md", "order.md", "restaurant.md"] and "- ? Does Courier wait for a meal, and does a Boss know?" in on_board(d)["courier.md"]      # only one thing is called so
    d = start(SAMPLE)[1]
    out, changed = renamed(d, "#courier")
    assert list(changed) == ["courier.md", "order.md"] and f"'Courier' goes on being a person in {NEW}, so sentences there" in out, out
    text, order = on_board(d)["courier.md"], on_board(d)["order.md"]
    assert text.startswith(f"# {NEW}\n") and "- people: Courier, Manager\n" in text and "screen Courier shipments (Courier)" in text and f"- outside: Restaurant, {NEW}\n" in order and f"calls {NEW}\n" in order and f"- event ShipmentAssignedEvent ({NEW})" in order


def test_who_calls_by_hand_keeps_the_name_of_a_domain():
    """Courier is a domain and a person, and in Order a person of that name calls. Another name for the domain leaves the call to the person, and the other way round."""
    d = start(SAMPLE)[1]
    change(d, "order.md", ("- people: Customer, Manager\n", "- people: Customer, Manager, Courier\n"), ("  - screen ??? Who records the payment? (Customer)\n", "  - caller Courier: POST /payments\n"))
    before = on_board(d)["order.md"]
    assert renamed(d, "#courier")[1] == {"courier.md": 1, "order.md": 5}
    text = on_board(d)["order.md"]
    assert "  - caller Courier: POST /payments\n" in text and "- people: Customer, Manager, Courier\n" in text and f"calls {NEW}\n" in text and "Call nobody makes" not in saved(d, who="me")
    (d / "order.md").write_text(before)
    renamed(d, "person Courier", "Rider")
    text = on_board(d)["order.md"]
    assert "  - caller Rider: POST /payments\n" in text and "- people: Customer, Manager, Rider\n" in text and "calls Courier\n" in text


def test_a_new_name_that_somebody_has_already():
    """Two people can turn out to be one, and so can two systems beyond the board. That is done and said, for no rename can part them again. A domain is nobody else."""
    one = "They are one from now on, and no rename can part them again."
    d = start(MADE_UP)[1]
    for old, new, why in (("Carrier", "Payments", "'Payments' is a name of the domain Payments already."), ("#payments", "Carrier", "'Carrier' is another system for Shipping already."), ("Payments", "Orders", "'Orders' is a name of the domain Orders already."),
                          ("#payments", "Customer", "'Customer' is a person in Customers, Orders and Returns already."), ("Buyer", "Payments", "'Payments' is a name of the domain Payments already."), ("Buyer", "Carrier", "'Carrier' is another system for Shipping already."),
                          ("Carrier", "Customer", "'Customer' is a person in Customers, Orders and Returns already.")):
        assert renamed(d, old, new) == (f"STOP Nothing was changed. {why}", {}), (old, new)
    out, changed = renamed(d, "Buyer", "Customer")
    assert changed == {"catalog.md": 4} and f" 'Customer' was a person in Customers, Orders and Returns. {one}" in out and "To publish" in saved(d, who="me"), out
    out, changed = renamed(d, "Carrier", "Card processor")
    assert list(changed) == ["shipping.md"] and f" 'Card processor' was another system for Payments. {one}" in out, out
    assert one not in renamed(d, "Clerk", "Shop assistant")[0]
    d = pathlib.Path(tempfile.mkdtemp()) / "mine"                     # also when only the page knows the other one
    files = start(MADE_UP)[0]
    opened(d, came({n: t for n, t in files.items() if n != "payments.md"}), V1)
    assert renamed(d, "Carrier", "Payments")[0] == "STOP Nothing was changed. 'Payments' is a name of the domain Payments already." and one in renamed(d, "Carrier", "Card processor")[0]


TWICE_TOLD = "\n### Give it back [planned]\n- command Give back {ref: o-1}\n  - screen Pay (Clerk): ref [Back]\n  - event Given back {ref: o-1}\n- spec It goes well\n  - when Give back\n  - then Given back\n"


def test_a_scenario_that_two_slices_have():
    told = {"telling.md": M.write(M.parse(PAY.replace("### See the payments", "- spec It goes well\n  - when Pay order\n  - then Order paid\n- spec Nobody pays\n  - when Pay order\n  - then refused: no money\n### See the payments") + TWICE_TOLD)),
            "ground.md": M.write(M.parse(FLOOR))}
    d = start(told)[1]
    out, changed = renamed(d, "It goes well")
    ways = [f'`rename {d} "payments--spec-it-goes-well--{sl}" "{NEW}"`' for sl in ("pay-an-order", "give-it-back")]
    assert out == f"STOP Nothing was changed. 'It goes well' is a spec of the slice 'Pay an order' in Payments and a spec of the slice 'Give it back' in Payments. Say which one is meant: {ways[0]} or {ways[1]}." and not changed, out
    place = next(l for l in cli("find", d, "spec It goes well").splitlines() if "Give it back" in l and " \u203a spec " in l)
    alone = start({"pays.md": told["telling.md"].replace("# Payments\n", "# It goes well\n")})[1]      # a domain that is called like the spec keeps its name in the answer, too
    assert "in It goes well, so sentences" in renamed(alone, "it-goes-well--spec-it-goes-well--give-it-back")[0]
    for name in ("payments--spec-it-goes-well--give-it-back", place):
        d = start(told)[1]
        out, changed = renamed(d, name)
        text = on_board(d)["telling.md"]
        assert changed == {"telling.md": 1} and text.count("- spec It goes well\n") == 1 and text.index(f"- spec {NEW}\n") > text.index("### Give it back") and "To publish" in saved(d, who="me"), (name, out)
        show = lambda at: cli("show", d, f"payments--spec-it-goes-well--{at}").split("\n", 1)[1]      # a link from before leads to the one that stood there, whatever it is called now
        assert show("give-it-back").startswith(f"'It goes well' is called '{NEW}' now.\n\nslice Give it back\n") and show("pay-an-order").startswith("slice Pay an order\n- spec It goes well\n")
    for name in ("payments--spec-it-goes-well--pay-an-order", "Nobody pays"):      # a title that its slice has already would be two of one name there
        d = start(told)[1]
        new = "Nobody pays" if name != "Nobody pays" else "It goes well"
        assert renamed(d, name, new) == (f"STOP Nothing was changed. telling.md: the slice 'Pay an order' has a spec '{new}' already", {})
    assert "has a spec 'It goes well' already" in cli("rename", d / "telling.md", "Nobody pays", "It goes well", ok=False)


def test_a_new_name_is_written_as_it_reads():
    """Spaces at its ends come off, in a file and on a board. What an outline can't hold is refused as such, and nobody is sent to look for a mistake in the file."""
    files, d = start(SAMPLE)
    out, changed = renamed(d, "OrderPlacedEvent", " Order placed  ")
    assert out.startswith("OrderPlacedEvent \u2192 Order placed: 12 places in order.md.") and changed == {"order.md": 12} and "To publish" in saved(d, who="me")
    f = start(SAMPLE)[1] / "order.md"
    before = f.read_text()
    assert cli("rename", f, "OrderPlacedEvent", "Order placed ") == "OrderPlacedEvent \u2192 Order placed: 12 places\n"
    f.write_text(before)
    for old, new, why in (("Place an order", "", "'' can't be a name."), ("Place an order", " ", "' ' can't be a name."), ("OrderPlacedEvent", "??? placed", "'??? placed' can't be a name: `???` marks what has none yet."),
                          ("OrderPlacedEvent", "nothing", "'nothing' can't be a name: in an outline it would read as something else."), ("Customer", "", "'' can't be a name.")):
        assert cli("rename", f, old, new, ok=False) == why + "\n" and f.read_text() == before, (old, new)
    for old, new in (("Order (from code)", "X {y}"), ("Order (from code)", "X (y)"), ("Place an order", 'The "first" order'), ("Customer", "Guest, at last"), ("Place an order", "Order: placed"), ("OrderPlacedEvent", '"Order" placed'), ("Orders", "Orders [all]")):
        d = start(SAMPLE)[1]                                          # each of these is held, or refused with that reason
        out, changed = renamed(d, old, new)
        assert (changed and "To publish" in saved(d, who="me")) or out == f"STOP Nothing was changed. '{new}' can't be a name: in an outline it would read as something else.", (old, new, out)


def test_the_name_of_a_part_and_of_a_field():
    """A part's name stands as `Ledger (from code)` in its own outline and as `Ledger` in the others. A field of an event that crosses stands at both ends."""
    parts = {"pay.md": M.write(M.parse(PAY)), "floor.md": M.write(M.parse(FLOOR))}
    for old, new in (("Ledger", "Books"), ("Ledger (from code)", "Books (from code)"), ("Ledger", "Books (from code)"), ("Ledger (from code)", "Books")):      # one part, however it is written
        d = start(parts)[1]
        out, changed = renamed(d, old, new)
        text = on_board(d)
        assert out == "Ledger \u2192 Books: 2 places in pay.md, 2 places in floor.md." and "- events: Payments, Books (from code)\n" in text["pay.md"] and "- event Order paid (Books (from code)) {" in text["pay.md"], (out, text["pay.md"])
        assert "- outside: Books\n" in text["floor.md"] and "- event Order paid (Books) {" in text["floor.md"] and "To publish" in saved(d, who="me")
    d = start(parts)[1]
    out, changed = renamed(d, "Order paid.ref", "number")
    assert out == "Order paid.ref \u2192 number: 1 place in pay.md, 1 place in floor.md." and all(re.search(r"- event Order paid \(.*\) \{number: o-1\}", on_board(d)[n]) for n in parts), out
    assert "'a name' can't be a field's name" in renamed(d, "Order paid.number", "a name")[0]
    d = start(parts)[1]                                               # alone, a field of an event that crosses is one thing at both ends; on other cards each outline has its own
    out, changed = renamed(d, "ref", "number")
    ways = [f'`rename {d} "Order paid.ref" "number"`', *(f'`rename {d / n} "ref" "number"`' for n in ("pay.md", "floor.md"))]
    assert out == "STOP Nothing was changed. 'ref' is a field of the event 'Order paid' in Payments and Floor, a field in Payments beside that and a field in Floor beside that. " \
                  f"Say which one is meant: {ways[0]}, {ways[1]} or {ways[2]}." and not changed, out
    d = start(MADE_UP)[1]
    assert renamed(d, "amount", "total")[1] == {"payments.md": 1, "reports.md": 1} and "To publish" in saved(d, who="me")      # only that event has it
    d = start(parts)[1]
    assert "is a field in Order and a field in Restaurant. Say which" in renamed(start(SAMPLE)[1], "restaurantId", "number")[0]


def test_a_rename_is_all_or_nothing():
    files, d = start(SAMPLE)
    out, changed = renamed(d, "ShipmentAssignedEvent", "OrderAcceptedEvent")      # free in Courier, and taken in Order
    assert out == "STOP Nothing was changed. order.md: 'OrderAcceptedEvent' is already a name in this model; two things under one name would become one" and not changed, out
    assert renamed(d, "Order", "Courier") == ("STOP Nothing was changed. 'Courier' is a name of the domain Courier and a person in Courier already.", {})
    assert renamed(d, "ShipmentAssignedEvent", " ") == ("STOP Nothing was changed. ' ' can't be a name.", {}) and renamed(d, "ShipmentAssignedEvent", "??? given") == ("STOP Nothing was changed. '??? given' can't be a name: `???` marks what has none yet.", {})
    for name in ("nothing", "refused: no", '"'):                       # words and marks that mean something else there
        assert renamed(d, "ShipmentAssignedEvent", name) == (f"STOP Nothing was changed. '{name}' can't be a name: in an outline it would read as something else.", {}), name
    e = start(SAMPLE)[1]                                               # by the name it had before this edit
    renamed(e, "OrderPlacedEvent", "Order placed")
    assert renamed(e, "OrderPlacedEvent") == ("STOP Nothing was changed. 'OrderPlacedEvent' is called 'Order placed' now.", {})
    assert renamed(d, "zebra") == ("STOP Nothing was changed. Nothing in Order, Restaurant or Courier is called 'zebra'.", {})
    assert "is called 'OrderPlacdEvent'; did you mean 'OrderPlacedEvent'?" in renamed(d, "OrderPlacdEvent")[0]
    text = (d / "restaurant.md").read_text()
    (d / "restaurant.md").write_text(text.rstrip("\n") + "\n\n# Log\n- formerly known as nothing\n")      # a line that would be lost
    for name in ("Manager", "RestaurantOrderPreparedEvent"):
        out, changed = renamed(d, name)
        assert out == f"STOP Nothing was changed. restaurant.md has lines that wouldn't come through. `check {d}` says which." and not changed, out
    assert list(renamed(d, "ShipmentAssignedEvent")[1]) == ["courier.md", "order.md"]      # which that outline has no part in
    (d / "restaurant.md").write_text("## No heading\n")
    out, changed = renamed(d, "Customer")
    assert out == f"STOP Nothing was changed. restaurant.md can't be read, so nobody knows whether 'Customer' stands there too. `check {d}` says why." and not changed, out
    pay = {"payday.md": M.write(M.parse(PAY)), "wash.md": M.write(M.parse(WASH)), "ground.md": M.write(M.parse(FLOOR.replace("- outside: Ledger", "- outside: Ledger, Wash").replace("### See paid orders", "### See paid washes [planned]\n- event Order paid (Wash)\n- view Paid washes\n  - from Order paid\n  - screen Washes there (Clerk): washes\n### See paid orders")))}
    d = start(pay)[1]
    out, changed = renamed(d, "Order paid")
    assert f'an event of Payments (taken in by Floor) and an event of Wash (taken in by Floor). Say which one is meant: `rename {d} "payments--event-order-paid" "{NEW}"` or `rename {d} "wash--event-order-paid" "{NEW}"`.' in out and not changed, out
    out, changed = renamed(d, "wash--event-order-paid")                # one outline has both, and there nobody can tell which of them its view is fed by
    assert out.startswith("STOP Nothing was changed. Floor has two events called 'Order paid', ") and "Change that outline by hand" in out and not changed, out


def test_a_rename_asks_for_the_file_that_is_not_here():
    """The page says which domains have the name too."""
    files, _ = start(SAMPLE)
    def without(name, old):
        d = pathlib.Path(tempfile.mkdtemp()) / "mine"
        opened(d, came({n: t for n, t in files.items() if n != name}), V1)
        out, changed = renamed(d, old)
        return out.replace(str(d), "DIR"), list(changed)
    get = "STOP Nothing was changed. By the page, {} has '{}' too, and isn't here. Get it from the board, `open DIR FILE...` puts it beside the others, and do this again.".format
    for name, old in (("order.md", "ShipmentAssignedEvent"), ("courier.md", "ShipmentAssignedEvent"), ("courier.md", "Manager"), ("order.md", "Restaurant"), ("courier.md", "Order"), ("restaurant.md", "Customer"), ("courier.md", "#courier")):
        assert without(name, old) == (get(name, "Courier" if old == "#courier" else old), []), (name, old)
    files = start(MADE_UP)[0]                                         # and what the page doesn't say, the answer does: Messages has a Clerk in `people:` who isn't seen at work there
    d = pathlib.Path(tempfile.mkdtemp()) / "mine"
    opened(d, came({n: t for n, t in files.items() if n != "messages.md"}), V1)
    out, changed = renamed(d, "Clerk", "Shop assistant")
    assert out == "Clerk \u2192 Shop assistant: 2 places in returns.md. Not looked into, because it isn't here: messages.md." and "- people: Clerk\n" in files["messages.md"], out
    assert renamed(d, "screen Orders")[0].endswith(" Not looked into, because it isn't here: messages.md.")      # after any other sentence, too
    files = start(SAMPLE)[0]
    assert without("courier.md", "MenuModel")[1] == ["restaurant.md"] and without("courier.md", "RestaurantOrderPreparedEvent")[1] == ["order.md", "restaurant.md"]      # which Courier has no part in
    assert without("courier.md", "courier--event-shipmentassignedevent") == ("STOP Nothing was changed. 'courier--event-shipmentassignedevent' leads into Courier, and courier.md isn't here. Get it from the board, and ask again.", [])
    assert without("restaurant.md", "RestaurantCreatedEvent") == ("STOP Nothing was changed. Nothing in Order or Courier is called 'RestaurantCreatedEvent'. Not looked into, because it isn't here: restaurant.md.", [])


def test_an_outline_that_comes_later_belongs_to_the_same_version():
    """As the refusal of a rename advises: get the file that is missing, put it beside the others, and go on. The next publish still goes over the version that the page came with."""
    files, _ = start(SAMPLE)
    late = lambda n, t=None: came({n: t or files[n]})
    d = pathlib.Path(tempfile.mkdtemp()) / "mine"
    opened(d, came({n: t for n, t in files.items() if n != "courier.md"}), V1)
    assert "`open " in renamed(d, "ShipmentAssignedEvent")[0]
    out = opened(d, late("courier.md"))
    assert f", version {V1}, is in " in out and "first, so that no publish goes over a newer board" not in out and list(renamed(d, "ShipmentAssignedEvent")[1]) == ["courier.md", "order.md"]
    assert f"- base version: {V1}\n" in saved(d, who="me")
    d = pathlib.Path(tempfile.mkdtemp()) / "mine"                     # one that the page doesn't have so is from another version, and nobody knows which
    opened(d, came({n: t for n, t in files.items() if n != "courier.md"}), V1)
    opened(d, late("courier.md", files["courier.md"].replace("a shipment cancelled", "a shipment called off")))
    assert (d / ".before" / "version").read_text().strip() == ""


def test_a_rename_says_where_the_old_name_is_left():
    d = start(MADE_UP)[1]
    out, changed = renamed(d, "Customer")
    assert re.fullmatch(rf"Customer \u2192 {NEW}: \d+ places in \w+\.md, \d+ places in \w+\.md, \d+ places in \w+\.md\. It is left in (\d+) lines, in a sentence or another name: `find {d} \"Customer\"`\.", out), out
    lines = [l for n in changed for l in on_board(d)[n].split("\n# Log")[0].splitlines() if re.search(r"\bCustomer\b", l)]
    assert len(changed) == 3 and lines and not any(re.search(r"\((Customer)\)|^- people:.*Customer", l) for l in lines)
    assert "To publish" in saved(d, who="me")
    out, changed = renamed(start(MADE_UP)[1], "Order placed")
    assert list(changed) == ["orders.md", "payments.md", "reports.md"] and "It is left" not in out, out


def test_a_folder_that_is_no_board_has_no_names():
    d = pathlib.Path(tempfile.mkdtemp())
    assert renamed(d, "a")[0].startswith(f"STOP There is no outline in {d}. Get index.html and the outlines from the board") and "`rename` needs more than that:" in cli("rename", d, "a", ok=False)
    cli("page", d / "b", *(ROOT / "examples" / "order-demo" / n for n in SAMPLE))
    assert "2 places in order.md" in cli("rename", d / "b", "ShipmentAssignedEvent", NEW)      # and a folder that nobody opened is a board too
    lying = pathlib.Path(tempfile.mkdtemp())
    for n, t in SAMPLE.items():
        (lying / n).write_text(t)
    assert list(renamed(lying, "ShipmentAssignedEvent")[1]) == ["courier.md", "order.md"]


# ---- what is built by now ------------------------------------------------
def marked(folder, *words, path=None):
    """What the command prints, and every line of the outlines that it changed, as {file: [(what stood there, what stands there now)]}."""
    now = lambda: {f.name: f.read_text().splitlines() for f in sorted(folder.glob("*.md"))}
    before = now()
    out, after = said(lambda: [M.mark(str(path or folder), [*words])]), now()
    assert {n: len(ls) for n, ls in before.items()} == {n: len(ls) for n, ls in after.items()}
    return out, {n: [(a, b) for a, b in zip(ls, after[n]) if a != b] for n, ls in before.items() if ls != after[n]}


def test_a_slice_is_marked_wherever_it_stands():
    """Each slice of three boards, and each time the save goes through at once: `open`, `mark`, `save`, publish."""
    several, tried = 0, 0
    for files in (SAMPLE, SHOP, MADE_UP):
        there, d = start(files)
        for i, (name, slice_) in enumerate([(n, sl) for n in files for sl in dict.fromkeys(sl for _, sl in M.slices_of(M.parse(files[n])))]):
            state = [s for s in M.MARK if f"### {slice_} [{s}]" not in files[name]][i % 2]
            stood = [l for l in there[name].splitlines() if re.sub(r" \[[^\[\]]*\]$", "", l) == f"### {slice_}"]
            was, address = re.search(r"\[(.*)\]", stood[0])[1], f"{M.in_address(M.domain_of(files[name]))}--slice-{M.in_address(slice_)}"
            out, changed = marked(d, address, state)
            assert out == f"{slice_}: {was} \u2192 {state}, {len(stood)} place{'s' * (len(stood) > 1)} in {name}.\n`save {d} --by <skill>` checks that and says what to publish.", out
            assert changed == {name: [(l, f"### {slice_} [{state}]") for l in stood]}, changed      # and nothing else in the files
            out = saved(d, who="me")
            assert out.startswith(f"~ slice {slice_}: {was} \u2192 {state}\n\n") and f"\n- {name}: " in out and f" me v{M.dotted(M.OURS)}: ~ slice {slice_}: {was} \u2192 {state}" in on_board(d)[name].split("# Log")[1], (slice_, out)
            assert f"{M.MARK[state]} {slice_}" in M.told_of(M.overview_beside(d / "x"), M.domain_of(files[name]), name)
            assert "Two states" not in out and marked(d, address, was)[1] and saved(d).startswith("Nothing in ")      # and back again: nothing has changed
            several, tried = several + (len(stood) > 1), tried + 1
    assert several > 5 and tried > 80, (several, tried)


OPEN = """# Claims

- people: Clerk
- system: Claims (system)
- events: Claims
- outside: Bank

## Pay out

- status: 7 Elaborate Scenarios \u00b7 extracted \u00b7 2026-12-01 \u00b7 5143a83

### Agree to a claim [done]
- command Agree to claim
  - screen Claims (Clerk): claim [Agree]
  - event ??? Claim agreed {claim: c-1}
- spec A claim is agreed to
  - when Agree to claim
  - then ??? Claim agreed

### Pay it [done]
- view "??? Claims to pay, by day"
  - from Claim agreed
- command Pay claim
  - processor ??? What starts it reads "Claims to pay, by day"
  - event ??? Claim paid
- spec It is paid
  - given Claim agreed
  - when Pay claim
  - then Claim paid

### Look at them [in progress]
- view ??? Claims of the month
  - from Claim paid
  - screen ??? Who looks at them? (Clerk)

### Take it back [planned]
- command Take back claim
  - screen Claims (Clerk): claim [Take back]
  - event ??? Claim paid
  - event ??? Claim taken back
"""


def test_the_old_placeholders_are_sorted_out():
    """Until 0.73 a `???` stood for three things. `signs` tells them apart by whether their slice is built and changes nothing, `sign` puts it in, and a save takes that without a flag."""
    d = pathlib.Path(tempfile.mkdtemp())
    (d / "claims.md").write_text(OPEN)
    said = cli("signs", d / "claims.md")
    assert (d / "claims.md").read_text() == OPEN and said.startswith("Claims: 7 cards with `???`\n"), said
    for start_, names in (("- `~`, ", "Claim agreed, 'Claims to pay, by day', Claim paid"), ("- no sign, ", "Claim taken back"), ("- to ask about, ", "Claims of the month"), ("- `???` still, ", "What starts it, Who looks at them?")):
        line = next(l for l in said.splitlines() if l.startswith(start_))
        assert line.rsplit(": ", 1)[1].replace("'", "").replace('"', "") == names.replace("'", ""), line
    hint = "only says that a command was refused, after which all is as it was, becomes a scenario of that command instead"
    todo = [l.split(" ", 3) for l in said.splitlines() if l.startswith("model.py sign ")]
    assert hint in said and len(todo) == 2 and all(t[2] == str(d / "claims.md") for t in todo), todo
    for t in todo:
        cli("sign", d / "claims.md", *shlex.split(t[3]))
    now = (d / "claims.md").read_text()
    want = OPEN.replace("event ??? Claim agreed", "event ~ Claim agreed").replace("then ??? Claim agreed", "then Claim agreed").replace("event ??? Claim paid", "event ~ Claim paid").replace("event ??? Claim taken", "event Claim taken")
    assert M.parse(now) == M.parse(want.replace('"??? Claims to pay', '"~ Claims to pay')) and now.count("???") == 3, now
    left = cli("signs", d / "claims.md")
    assert left.startswith("Claims: 3 cards with `???`\n") and left.endswith("So there is nothing to change by itself.\n") and hint not in left, left
    (d / "was.md").write_text(OPEN)
    assert "A save would stop here" not in cli("check", d / "claims.md", "--was", d / "was.md")
    (d / "planned.md").write_text(re.sub(r"\n- status: .*\n", "\n", OPEN))
    assert cli("signs", d / "planned.md").startswith("Claims wasn't read out of code, so its `???` stay: ")
    before = (d / "claims.md").read_text()
    for words, why in ((("Claim paid", "Zebra", "known"), "No card called 'Zebra' has a sign here."), (("Agree to claim", "unnamed"), "No card called 'Agree to claim' has a sign here."), (("Claim paid", "done"), "'done' says nothing of a card.")):
        assert why in cli("sign", d / "claims.md", *words, ok=False) and (d / "claims.md").read_text() == before, words
    assert cli("sign", d / "claims.md", "Claim paid", "unnamed") == "Claim paid: `~` already.\n"
    assert cli("sign", d / "claims.md", "??? Claims of the month", "known") == "Claims of the month: now no sign, 1 place in claims.md.\n" and "\n- view Claims of the month\n" in (d / "claims.md").read_text()


def test_mark_takes_several_slices_or_none():
    d = start(SAMPLE)[1]
    out, changed = marked(d, "See the menus", "Accept the order", "Take an order", "planned")
    assert out.splitlines()[:-1] == ["See the menus: done \u2192 planned, 2 places in restaurant.md.", "Take an order: done \u2192 planned, 2 places in restaurant.md.", "Accept the order: done \u2192 planned, 1 place in order.md."]
    assert {n: len(ls) for n, ls in changed.items()} == {"order.md": 1, "restaurant.md": 4} and re.findall(r"^- (\S+\.\w+): /", saved(d, who="me"), re.M) == ["index.html", "order.md", "restaurant.md"]
    for bad in ("Zebra", "Mark the order as prepared", "PlaceOrderCommand", "menu", "Order", ""):
        for words in ((bad, "See the menus"), ("See the menus", bad)):
            out, changed = marked(d, *words, "done")
            assert out.startswith("STOP Nothing was changed. ") and not changed, (words, out)
    for words, how in ((("in progress",), "planned \u2192 in progress"), (("in", "progress"), "in progress already"), (("In-Progress",), "in progress already"), (("[done]",), "in progress \u2192 done"), (("DONE",), "done already")):
        out, changed = marked(d, "See the menus", *words)
        assert out.splitlines()[0] == f"See the menus: {how}, 2 places in restaurant.md." and bool(changed) == ("\u2192" in how) == ("`save " in out), (words, out)      # nothing to save where nothing changed
    assert marked(d, "See the menus", "finished") == ("STOP Nothing was changed. 'finished' is no state. The last word says what the slices are now: planned, in progress or done.", {})
    f = d / "restaurant.md"
    f.write_text("\r\n".join(f.read_text().replace("### See the menus [done]", "  ###  See the menus  [planned]  ", 1).replace("### See the orders [done]", "### See the orders").splitlines()) + "\n\n\n")
    was = f.read_bytes()
    out, changed = marked(d, "See the menus", "See the orders", "in progress")      # as somebody has left it by hand, and only the headings are touched
    ends_ = lambda text: re.findall(rb"\r?\n", text)
    assert ends_(f.read_bytes()) == ends_(was) and ends_(was).count(b"\r\n") > 100
    assert out.splitlines()[:2] == ["See the menus: planned and done \u2192 in progress, 2 places in restaurant.md.", "See the orders: no state \u2192 in progress, 2 places in restaurant.md."] and [len(ls) for ls in changed.values()] == [4], out
    assert all(re.sub(r" +\[.*", "", " ".join(a.split())) + " [in progress]" == b for a, b in changed["restaurant.md"]), changed


def test_mark_finds_a_slice_as_show_does():
    """By a name it had before, by its address, as `find` prints it. What isn't one slice is told, with what could be meant."""
    d = start(SAMPLE)[1]
    cli("rename", d, "Accept the order", "Say yes")
    for name in ("Say yes", "say YES", "accept the order", "order--slice-say-yes", "#order--slice-accept-the-order", "slice Say yes", "Order \u203a Order a meal and have it delivered \u203a Say yes [done]", "Say-Yes"):
        out, changed = marked(d, name, "planned")
        assert "Say yes: done \u2192 planned, 1 place in order.md." in out and list(changed) == ["order.md"] and (out.startswith("'Accept the order' is called 'Say yes' now.\n")) == ("ccept" in name), (name, out)
        marked(d, "Say yes", "done")
    says = lambda *words, **more: marked(d, *words, "done", **more)[0].replace("STOP Nothing was changed. ", "", 1)
    two = says("Mark the order as prepared")
    assert two == "'Mark the order as prepared' is a slice in Order and Restaurant. Say which one is meant: `order--slice-mark-the-order-as-prepared` or `restaurant--slice-mark-the-order-as-prepared`."
    for way in re.findall(r"`(.*?)`", two):                            # and that works as it stands there
        assert list(marked(d, way, "planned")[1]) == [f"{way.split('--')[0]}.md"] and "To publish" in saved(d)
    assert says("menu").startswith("'menu' could be, in Restaurant: See the menus (slice); Take the menu off (slice); ") and "(view)" not in says("menu") and says("See the menu s").startswith("See the menus: done already")
    assert says("ay ye") == "'ay ye' is only a part of a name: 'Say yes' in Order. To change something, give all of it." and says("Take an").startswith("'Take an' is only a part of a name: 'Take an order' in Restaurant.")
    assert says("Take the menus off") == "Nothing in Order, Restaurant or Courier is called 'Take the menus off'; did you mean 'Take the menu off'? `brief` lists the names."
    for name, what in (("PlaceOrderCommand", "a command in Order, and only a slice has a state. Its slice: Place an order."), ("place order", "the command PlaceOrderCommand in Order, and only a slice has a state. Its slice: Place an order."),
                       ("RestaurantCreatedEvent", "an event in Restaurant, and only a slice has a state. Its slice: Open a restaurant."), ("A menu is put on", "a spec in Restaurant, and only a slice has a state. Its slice: Put the menu back on."),
                       ("RestaurantOrderModel", "a view in Restaurant, and only a slice has a state. Its slices: See the orders, See my restaurant orders."),
                       ("Prepare an order", "a workflow in Restaurant, and only a slice has a state. Its slices: Take an order, See the orders, Mark the order as prepared, Choose a restaurant, See my restaurant orders."), ("Order", "the whole domain, Order. `brief ")):
        assert says(name).startswith(f"'{name}' is {what}"), (name, says(name))
    assert says("See the menus", path=d / "restaurant.md").startswith("See the menus: done already, 2 places in restaurant.md.") and says("Mark the order as prepared", path=d / "order.md").startswith("Mark the order as prepared: planned \u2192 done, 1 place in order.md.\n`save ")
    assert says("See the menus", path=d / "order.md") == "'See the menus' is a slice of Restaurant, in restaurant.md."      # one outline was named, so only that one is changed
    (d / "restaurant.md").write_text("## No heading\n")               # what can't be read stops nobody who means something else, and is named to whoever looks for it
    assert says("Place an order").startswith("Place an order: done already") and says("Take an order").endswith(" Not looked into, because it can't be read (`check` says why): restaurant.md.")
    for name in ("Take an order", "restaurant--slice-take-an-order"):
        few = pathlib.Path(tempfile.mkdtemp()) / "few"
        opened(few, came({n: t for n, t in start(SAMPLE)[0].items() if n != "restaurant.md"}), V1)
        assert "restaurant.md" in marked(few, name, "done")[0] and not marked(few, name, "done")[1], name


def test_mark_does_not_guess():
    """A name that something else has is no slice's, though it may be a part of one. A slice that has it all is meant, whatever else is called so."""
    d = pathlib.Path(tempfile.mkdtemp()) / "mine"
    opened(d, came(on_board(board({"till.md": M.write(M.parse(TILL.replace("### Take the money [done]", "### Take the money at the Counter [done]").replace("### See the sales of a day [done]", "### Sales [done]"))), "books.md": SHOP["books.md"].replace("### See what was sold [", "### Sell something [")})[0])), V1)
    says = lambda *words, **more: marked(d, *words, **more)[0].replace("STOP Nothing was changed. ", "", 1)
    for name, what in (("Counter", "a screen in Till, and only a slice has a state. Its slice: Take the money at the Counter."), ("counter", "a screen in Till, "), ("Money taken", "an event in Till, "), 
                       ("till--screen-counter", "the screen Counter in Till, "), ("Bring money", "a command in Till, and only a slice has a state. Its slice: Bring the money to the bank."), ("Clerk", "a person in Till: "), ("Bank", "another system for Till: ")):
        assert says(name, "planned").startswith(f"'{name}' is {what}"), (name, says(name, "planned"))
    assert says("Sales", "planned").startswith("Sales: done \u2192 planned, 1 place in till.md.")      # a screen is called so, too
    assert says("Sell something", "in progress").endswith(" \u2192 in progress, 1 place in books.md.\n" + f"`save {d} --by <skill>` checks that and says what to publish.")      # and a workflow, in the other outline
    d = start(SAMPLE)[1]
    out, changed = marked(d, "Restaurant orders", "planned")           # a part of `See my restaurant orders`, on which that screen doesn't stand
    assert not changed and out.endswith("'Restaurant orders' is a screen in Restaurant, and only a slice has a state. Its slices: See the orders, Mark the order as prepared.")


def test_mark_says_where_else_a_slice_of_that_name_stands():
    """When that is in an outline that nobody can look into, for this one may not be the one that was meant."""
    came_, d = on_board(board({**SAMPLE, "courier.md": SAMPLE["courier.md"].replace("### Assign the shipment [done]", "### Accept the order [done]")})[0]), pathlib.Path(tempfile.mkdtemp()) / "few"
    opened(d, came({n: t for n, t in came_.items() if n != "courier.md"}), V1)
    out, changed = marked(d, "Accept the order", "See the menus", "planned")
    assert out.splitlines()[:3] == ["Courier has a slice 'Accept the order' too, which stays as it is, for courier.md isn't here.", "Accept the order: done \u2192 planned, 1 place in order.md.", "See the menus: done \u2192 planned, 2 places in restaurant.md."] and list(changed) == ["order.md", "restaurant.md"], out
    (d / "courier.md").write_text("## No heading\n")
    assert "Courier has a slice 'Accept the order' too, which stays as it is, for courier.md can't be read.\n" in marked(d, "Accept the order", "done")[0]


def test_only_an_outline_can_be_marked():
    d = pathlib.Path(tempfile.mkdtemp())
    cli("page", d / "one.html", *(ROOT / "examples" / "order-demo" / n for n in SAMPLE))
    (d / "desk.json").write_text(cli("json", ROOT / "examples" / "order-demo" / "order.md"))
    assert "one.html is a whole board in one file. Take its outlines out with `convert " in cli("mark", d / "one.html", "Place an order", "done", ok=False)
    assert "holds models as JSON, and no outline. `convert` makes one of each." in cli("mark", d / "desk.json", "Place an order", "done", ok=False)
    b = start(SAMPLE)[1]                                               # a page with its outlines beside it is no board in one file
    for what in (("mark", b / "index.html", "Place an order", "done"), ("rename", b / "index.html", "Place an order", "Order something")):
        assert cli(*what, ok=False).strip() == f"{b / 'index.html'} is the page; its outlines are the files beside it: order.md, restaurant.md, courier.md. Give their folder: {b}"
    assert "`save`, `rename`, `mark` and `sign` change outlines, and nothing else." in cli("mark", "--help") and "`mark` and `sign` change" in cli("--help")
    assert "There is no outline in " in cli("mark", pathlib.Path(tempfile.mkdtemp()), "Place an order", "done", ok=False) and "`mark` needs more than that:" in cli("mark", d, "done", ok=False)
    (d / "order.md").write_text(SAMPLE["order.md"])
    assert cli("mark", d / "order.md", "Place an order", "in", "progress") == "Place an order: done \u2192 in progress, 1 place in order.md.\n"      # by itself, where nothing knows how it was


# ---- asking and checking it ----------------------------------------------
def test_check_of_a_folder():
    """Of one that `open` made: what a save would say. When there is nothing to save, and of any other folder: what `check` says of the outlines in it, as one board."""
    files, d = start()
    whole_ = "Till: no warnings.\nBooks: no warnings.\nMore to know: 2 things to look into (`--observe`: Till 2), 1 field without a known source (`fields`: Till 1).\n\nEvery end matches.\n"
    assert cli("check", d) == f"Nothing in {d} has changed since its files came.\n\n{whole_}"
    assert cli("check", d / "books.md") == f"Nothing in {d / 'books.md'} has changed since it came.\n\nNo warnings.\n\nEvery end matches.\n"
    out = cli("check", d, "--observe")
    facts = "\n\nTo look into, not errors:\n- No scenario yet in 'Sell something': Money to bring\n- No view and no scenario's given reads: Money brought\n"
    assert out.startswith("Nothing in ") and f"\nTill: no warnings.{facts}\nBooks: no warnings.\n" in out and "More to know: 1 field without a known source (`fields`: Till 1)." in out, out
    change(d, "till.md", ("- ? Does a tip count?", "- ? Does a tip count? And who gets it?"))
    out = cli("check", d)
    assert out.startswith("- note ? Does a tip count?\n+ note ? Does a tip count? And who gets it?\n") and "Nothing more to look at." in out and "Books" not in out and "More to know" not in out and "as it is now" not in out      # only what the change brought
    assert cli("check", d, "--observe").startswith(out + "\nThe whole of it, as it is now:\n\nTill: no warnings." + facts)
    assert "+ note ? Does a tip count? And who gets it?" in cli("check", d / "till.md") and "Nothing in" in cli("check", d / "books.md")
    assert cli("check", d, "Till") == cli("check", d / "till.md") and cli("check", d, "books") == cli("check", d / "books.md")      # one domain of it, by its name
    b = board(SHOP)[0]
    assert cli("check", b) == whole_
    (b / "books.md").unlink()
    assert cli("check", b) == "Till: no warnings.\nMore to know: 2 things to look into (`--observe`), 1 field without a known source (`fields`).\n\nNot checked, because it isn't here: books.md.\n"
    assert "Only Till" not in cli("check", b / "till.md")              # the page beside it knows the others
    (b / "books.md").write_text("## No heading\n")
    err = cli("check", b, ok=False)
    assert "books.md can't be read:\n" in err


def test_open_says_how_to_go_on():
    """Asking needs no version, and a change does."""
    files, d = start()
    last = lambda out: out.splitlines()[-1]
    out, where = opened(d.parent / "a", came(files), V1), d.parent / "a"
    assert last(out) == f"Ask it: `show`, `find`, `notes`. Or change its outlines: `save {where} --by <skill>` checks that and says what to publish."
    out, where = opened(d.parent / "b", came(files)), d.parent / "b"
    assert last(out) == f"Ask it: `show`, `find`, `notes`. Or change its outlines: `open {where} --version <theirs>` first, so that no publish goes over a newer board, then `save {where} --by <skill>` says what to publish."
    assert "Ask it" not in opened(where, [], V1)                       # who names it has asked, and changes something


# ---- when the board has changed meanwhile --------------------------------
TIP, GUARD = ("- ? Does a tip count?", "- ? Does a tip count? And who gets it?"), ("- people: Clerk, Manager", "- people: Clerk, Manager, Guard")


def test_a_newer_number_is_no_newer_board():
    files, d = start()
    change(d, "till.md", TIP)
    saved(d)
    out = opened(d, [], V2)
    assert f"are still those that came with version {V1}, and your edit." in out and "would wipe out what changed meanwhile" in out and f"`open {d} --published {V2}`" in out
    assert (d / ".before" / "version").read_text().strip() == V1


def test_an_edit_comes_along():
    """Saved or not, and whether the newer files come from elsewhere or were put over those in the folder."""
    files, _ = start()
    newer = by_another(files, "till.md", GUARD)
    for save_first, put_over in ((True, False), (False, False), (True, True)):
        d = start()[1]
        change(d, "till.md", TIP)
        if save_first:
            saved(d, who="me")
        if put_over:
            for n, t in newer.items():
                (d / n).write_text(t)
        out = opened(d, [] if put_over else came(newer), V2)
        assert f"The board has changed. {d} has it as it is now, version {V2}, with your edit on it:" in out and "on the board meanwhile, till.md: " in out and "Guard" in out, out
        assert on_board(d / ".before") == newer and (d / ".before" / "yours" / "till.md").exists() and not (d / ".before" / "edit").exists()
        text = on_board(d)["till.md"]
        assert E.parts(text)[1] == E.parts(newer["till.md"])[1] and text.count("\n\n### ") == newer["till.md"].count("\n\n### ")      # as tidy as it came
        out = saved(d, who="me")
        assert f"- base version: {V2}" in out and "Guard" not in out.split("To publish")[0]
        text = on_board(d)["till.md"]
        assert TIP[1] in text and GUARD[1] in text and [re.sub(r"^- \S+ \S+ (\S+) v\S+: .*", r"\1", l) for l in E.parts(text)[1][:2]] == ["me", "somebody"]


LATER = (M.OURS[0], M.OURS[1] + 1)


@contextlib.contextmanager
def a_later_version():
    """The script as somebody with the next version of the plugin has it."""
    was = M.VERSION, M.OURS
    M.VERSION, M.OURS = f"{M.dotted(LATER)}.0", LATER
    try:
        yield
    finally:
        M.VERSION, M.OURS = was


def test_somebody_with_a_newer_plugin_was_faster():
    """Their save is on the board, and an edit made with this version waits in its folder. Nothing of either is touched, and with the plugin up to date the edit goes on from there."""
    files, d = start()
    change(d, "till.md", TIP)
    with a_later_version():
        newer = by_another(files, "till.md", GUARD)
    all_of = lambda: {str(f.relative_to(d)): f.read_text() for f in d.rglob("*") if f.is_file()}
    before, stop = all_of(), f"STOP '{{}}' was written by event-modeling-workshop {M.dotted(LATER)}, and this plugin is {M.VERSION}, an older one"
    assert opened(d, came(newer), V2).startswith(stop.format("Event model: Shop")) and all_of() == before
    page = newer["index.html"].replace(f"Last written by event-modeling-workshop {M.dotted(LATER)}.0", f"Last written by event-modeling-workshop {M.VERSION}")      # whatever became of the page, the outline says it too
    assert page != newer["index.html"] and opened(d, came({**newer, "index.html": page}), V2).startswith(stop.format("Till")) and all_of() == before
    with a_later_version():
        out = opened(d, came(newer), V2)
        assert "with your edit on it:" in out and TIP[1] in on_board(d)["till.md"] and GUARD[1] in on_board(d)["till.md"], out
        out = saved(d, who="me")
        assert "To publish" in out and f" me v{M.dotted(LATER)}: " in on_board(d)["till.md"], out
    before = all_of()                                                 # the folder of a session that was up to date
    assert saved(d, who="me").startswith(stop.format("Event model: Shop")) and all_of() == before
    out = cli("check", d)                                             # asking goes on there too, about the outlines as they are
    assert out.startswith(stop.format("Event model: Shop")[5:] + ", so what is new there may be missing here") and "Till: no warnings." in out and "Nothing was changed" not in out and all_of() == before, out


def test_the_files_have_to_come_all():
    """The page tells of an outline that didn't come with it, or the edit itself is taken for the board's file."""
    files, d = start()
    newer = by_another(files, "till.md", GUARD)
    for given, there in ((came({"index.html": newer["index.html"]}), {}), (came({n: newer[n] for n in ("index.html", "books.md")}), {}), ([], {"index.html": newer["index.html"]})):
        d = start()[1]
        change(d, "till.md", TIP)
        for n, t in there.items():
            (d / n).write_text(t)
        out = opened(d, given, V2)
        assert out.startswith("STOP The board has changed, and till.md didn't come along."), out
        assert TIP[1] in (d / "till.md").read_text() and on_board(d / ".before") == files
    d = start()[1]                                                    # somebody changed the other one: whoever doesn't look at that keeps a stale copy of it
    change(d, "books.md", ("- people: ", "- people: Auditor, "))
    assert "till.md didn't come along" in opened(d, came({n: newer[n] for n in ("index.html", "books.md")}), V2)
    out = opened(start()[1], came({"till.md": newer["till.md"]}), V2)
    assert "till.md didn't come along" in out or "is not as the last save left it" in out, out


def test_both_changed_the_same_line():
    files, d = start()
    newer = by_another(files, "till.md", ("- ? Does a tip count?", "- ? Does a tip count as money?"))
    change(d, "till.md", TIP)
    out = opened(d, came(newer), V2)
    assert "1 place where both sides changed the same." in out and "And who gets it?" in out and "Which of the two holds, the user decides: ask." in out
    out = saved(d)
    assert out.startswith("STOP") and "both sides of an edit changed this" in out and "<<yours: " in out
    text = (d / "till.md").read_text()
    (d / "till.md").write_text("\n".join(l for l in text.split("\n") if "<<yours" not in l).replace("Does a tip count as money?", "Does a tip count as money? And who gets it?"))
    assert "To publish" in saved(d) and "count as money? And who gets it?" in on_board(d)["till.md"]


def test_what_cannot_be_read_is_not_put_together():
    files, d = start()
    newer = by_another(files, "till.md", GUARD)
    change(d, "till.md", ("- ? Does a tip count?", "- ? Does a tip count?\n<!-- ask Anna -->"))
    before = on_board(d)
    out = opened(d, came(newer), V2)
    assert out.startswith("STOP Your till.md can't be read as it is, so your edit can't be put on the board's newer one. Nothing was written. Put this right") and "a comment doesn't stay" in out and on_board(d) == before
    change(d, "till.md", ("\n<!-- ask Anna -->", " And who gets it?"))
    out = opened(d, came({**newer, "till.md": newer["till.md"].replace("### Take", "#### Take", 1)}), V2)
    assert out.startswith("STOP The board's till.md can't be read as it is") and "Somebody changed it there without a save. Tell the user:" in out and on_board(d / ".before") == files


def test_a_domain_that_went_or_came():
    files, d = start()
    rest = on_board(board({"books.md": SHOP["books.md"]})[0])
    untouched = opened(d, came(rest), V2)
    assert not untouched.startswith("STOP") and not (d / "till.md").exists() and "till.md" not in on_board(d / ".before"), untouched
    d = start()[1]
    change(d, "till.md", TIP)
    assert "Somebody has taken till.md off the board, and your edit changes it" in opened(d, came(rest), V2) and (d / "till.md").exists()
    returns = "# Returns\n\n- people: Clerk\n\n## Take something back\n\n- status: 1 Brainstorming\n\n### Take it back [planned]\n- event Taken back\n"
    d, theirs = start()[1], start()[1]
    for x in (d, theirs):
        (x / "returns.md").write_text(returns)
    change(d, "returns.md", ("[planned]", "[done]"))
    saved(theirs)
    assert "The board has got a returns.md of its own meanwhile" in opened(d, came(on_board(theirs)), V2)


def test_a_save_that_is_on_the_board_already():
    """It was published, and nobody said so to the folder. The next publish is refused, and in the board's newer files stands the folder's own earlier save."""
    new = "\n### Give the change [planned]\n- command Give change {sale: s-1}\n  - screen Counter (Clerk): sale [Change]\n  - event Change given {sale: s-1}\n- spec A clerk gives the change\n  - given Money taken\n  - when Give change\n  - then Change given\n"
    returns = "# Returns\n\n- people: Clerk\n\n## Take something back\n\n- status: 1 Brainstorming\n\n### Take it back [planned]\n- event Taken back\n"
    files, d = start()
    change(d, "till.md", ("\n### See the sales of a day", new + "\n### See the sales of a day"))
    (d / "returns.md").write_text(returns)
    saved(d, who="me")
    on_it = on_board(d)
    for name, pair in (("till.md", ("[Change]", "[Give it]")), ("returns.md", ("[planned]", "[done]"))):
        change(d, name, pair)
        saved(d, who="me")                                            # two saves later, and the board has the first
    assert len(list((d / ".before" / "saves").iterdir())) == 2
    out = opened(d, came(on_it), V2)
    assert not (d / ".before" / "saves").exists()                     # they belong to that edit alone
    assert "both sides" not in out and "The board has changed" not in out and "on the board meanwhile" not in out and "- your edit, till.md: ~ slice Give the change: Counter: - [Change], + [Give it]" in out and "- your edit, returns.md: " in out, out
    out = saved(d, who="me")
    text = on_board(d)["till.md"]
    assert f"- base version: {V2}" in out and text.count("### Give the change") == 1 and "[Give it]" in text and len(E.parts(text)[1]) == len(E.parts(files["till.md"])[1]) + 2, out
    newer = by_another(on_it, "till.md", GUARD)                       # and when somebody else came after it
    d = start()[1]
    change(d, "till.md", ("\n### See the sales of a day", new + "\n### See the sales of a day"))
    saved(d, who="me")
    change(d, "till.md", ("[Change]", "[Give it]"))
    out = opened(d, came(newer), V3)
    assert "The board has changed" in out and "Guard" in out and "[Give it]" in on_board(d)["till.md"] and GUARD[1] in on_board(d)["till.md"]


def test_a_version_from_before_the_save_is_not_its_publish():
    """After a refusal, the newest version is somebody else's. Taken for one's own, it would let the next publish wipe that out."""
    files, d = start()
    change(d, "till.md", TIP)
    saved(d)
    out = opened(d, published=now(-60))
    assert out.startswith("STOP") and "is older than the last save in" in out and "FILE... --version" in out and on_board(d / ".before") == files
    saved(d)
    assert (d / ".before" / "saves").exists() and "ready for the next change" in opened(d, published=now()) and not (d / ".before" / "saves").exists()
    change(d, "till.md", GUARD)
    saved(d)
    assert "ready for the next change" in opened(d, published="v7")   # a number that tells no time


def test_after_the_publish():
    files, d = start()
    assert "Nothing that was saved in" in opened(d, published=V2)
    change(d, "till.md", TIP)
    saved(d, who="me")
    assert f"{V1} is the version these files came with" in opened(d, published=V1)
    went = now()
    out = opened(d, published=went)
    assert "ready for the next change." in out and on_board(d / ".before") == on_board(d)
    change(d, "till.md", GUARD)
    out = saved(d, who="me")
    assert f"- base version: {went}" in out and "tip" not in out.split("To publish")[0] and len(E.parts(on_board(d)["till.md"])[1]) == len(E.parts(files["till.md"])[1]) + 2
    published = on_board(d)                                           # or the board's files are got again, as they are now
    out = opened(d, came(published), V3)
    assert "with your edit on it" not in out and "The board has changed" not in out and on_board(d) == published and saved(d) == f"Nothing in {d} has changed since its files came."


def test_a_change_past_the_gate_comes_first():
    files, d = start()
    by_hand = {**files, "till.md": files["till.md"].replace("Does a tip count?", "Does a tip count, too?")}
    new = d.parent / "new"
    opened(new, came(by_hand), V1)
    change(new, "till.md", GUARD)
    out = saved(new)
    assert out.startswith("STOP") and "somebody changed it on the board without a save" in out
    change(new, "till.md", GUARD[::-1])
    out = saved(new, was=M.UNKNOWN, remove=["Does a tip count?"])
    assert "To publish" in out and "- till.md: " in out and M.FROM_MEMORY in out, out
    assert "ready for the next change" in opened(new, published=now())
    change(new, "till.md", GUARD)
    assert "To publish" in saved(new)


if __name__ == "__main__":
    failed = 0
    for name, test in sorted(globals().items()):
        if name.startswith("test_"):
            try:
                test()
                print("ok  ", name)
            except AssertionError as err:
                failed += 1
                print("FAIL", name, "\n    ", str(err)[:1500])
    sys.exit(1 if failed else 0)
