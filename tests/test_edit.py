#!/usr/bin/env python3
"""Tests for reference/edit.py and reference/merge.py: a board's files opened for one edit, saved whole or not at all, and put on a board that has changed meanwhile.
Run: python3 tests/test_edit.py  (or pytest tests/)."""
import collections
import pathlib
import random
import re
import shutil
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
from test_gate import MADE_UP, SAMPLE, SHOP, board, cli  # noqa: E402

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
                    models[0], models[j] = (M.with_name(models[k], old, new, kind or None)[0] for k in (0, j))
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
    assert now["books.md"] == files["books.md"] and M.as_saved(M.held(now["index.html"], "overview"), "till.md", now["till.md"]) and re.search(r"^# Log\n- \S+ \S+ me: ", now["till.md"], re.M)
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
        assert TIP[1] in text and GUARD[1] in text and [re.sub(r"^- \S+ \S+ (\S+): .*", r"\1", l) for l in E.parts(text)[1][:2]] == ["me", "somebody"]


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
