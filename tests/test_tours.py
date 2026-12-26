#!/usr/bin/env python3
"""Tests of the tours that somebody writes for a board (reference/tours.py): what is written comes through, a stop leads where the page goes, the board keeps them, and an edit of them is saved like any other. Run: python3 tests/test_tours.py  (or pytest tests/).
The page itself is tested in test_page.py. Where Node is installed, the script's answers are compared with the page's."""
import json
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "reference"), str(ROOT / "tests")]
import model as M  # noqa: E402
import tours as T  # noqa: E402
from made_up_board import OUTLINES  # noqa: E402

DEMO = [ROOT / "examples" / "order-demo" / f"{n}.md" for n in ("order", "restaurant", "courier")]
MEAL = (ROOT / "examples" / "order-demo" / "tours.md").read_text(encoding="utf-8")
NIGHT = "## What happens at night\n- landscape: Nobody works, and three systems talk.\n- order--slice-mark-the-order-as-paid: Who does this?\n"


def script(*args, ok=True):
    done = subprocess.run([sys.executable, str(ROOT / "reference" / "model.py"), *map(str, args)], capture_output=True, text=True, encoding="utf-8")
    assert (done.returncode == 0) == ok, (args, done.stdout[-900:], done.stderr[-900:])
    return done.stdout + done.stderr


def published(where, files):
    """What a board has after these files were published on it."""
    where.mkdir(parents=True, exist_ok=True)
    for f in files:
        shutil.copy(f, where / f.name)
    return [f for f in sorted(where.iterdir()) if f.suffix in (".md", ".html")]


def board(tours=MEAL):
    """The example as a board, and an edit's folder that its files were opened in: (where all lies, what the board has, the folder)."""
    d = pathlib.Path(tempfile.mkdtemp())
    (d / "src").mkdir()
    for f in DEMO:
        shutil.copy(f, d / "src" / f.name)
    if tours:
        (d / "src" / "tours.md").write_text(tours, encoding="utf-8")
    script("page", d / "made", *(d / "src" / f.name for f in DEMO))
    files = published(d / "there", (d / "made").iterdir())
    script("open", d / "edit", *files, "--version", "1798000000-aaaa")
    return d, d / "there", d / "edit"


def named(said):
    """The files that a save says to publish."""
    return [pathlib.Path(f) for f in re.findall(r"^- [\w.-]+: (/.+)$", said.split("To publish")[1], re.M)]


def on_the_page(code, sent):
    """What the page's own code says, by Node; None without it."""
    if not shutil.which("node"):
        return print("     (no node here: the script wasn't compared with the page)")
    done = subprocess.run(["node", "-e", "require(process.argv[1]); const E = globalThis.eventModel, say = x => console.log(JSON.stringify(x)), data = JSON.parse(require('fs').readFileSync(0, 'utf8'));" + code,
                           str(ROOT / "reference" / "page" / "page.js")], input=json.dumps(sent), capture_output=True, text=True, encoding="utf-8")
    assert done.returncode == 0, done.stderr[-1500:]
    return json.loads(done.stdout)


# ---- the text ------------------------------------------------------------
def test_a_tour_comes_through_as_it_was_written():
    tours, slips = T.parse(MEAL + "\n" + NIGHT)
    assert not slips and [T.told(t) for t in tours] == ["'How a meal gets to the customer', 3 stops", "'What happens at night', 2 stops"]
    assert T.write(tours) == MEAL + "\n" + NIGHT and T.parse(T.write(tours)) == (tours, [])
    loose = "\n\n##  How a meal gets to the customer \n-  https://claude.ai/artifact/x?a=1#Order--screen-orders--place-an-order:   It starts with\n  a customer: ann.\n\n- landscape: **All** of it.\n"
    assert T.write(T.parse(loose)[0]) == "## How a meal gets to the customer\n- order--screen-orders--place-an-order: It starts with a customer: ann.\n- landscape: **All** of it.\n"
    for text, line, why in (("- order: Hello\n", 1, "begins with its title"), ("## A\n- order: x\nand so on\n", 3, "neither a title"), ("## A\n- order:\n", 2, "says nothing"), ("## A\n- order: x\n\n## a\n- order: y\n", 4, "second tour"),
                            ("## A\n\n## B\n- order: x\n", 0, "no stops"), ("# Tours\n## A\n- order: x\n", 1, "begins with its title"), ("## A\n- order: x\n### B\n", 3, "neither a title"), ("## A\n- order x\n", 2, "neither a title")):
        assert [n for n, w in T.parse(text)[1] if why in w] == [line], (text, T.parse(text)[1])


def test_the_page_reads_what_the_script_writes():
    texts = [MEAL, MEAL + "\n" + NIGHT, "", T.write(T.parse("## Ünï · “x”: y\n- order: a: b - c # d\n- courier--slice-x: **Now** [Pay] `z`\n")[0])]
    got = on_the_page("say(data.map(t => E.toursIn(t).map(f => [f.name, f.stops.map(s => [s.link, s.says])])));", texts)
    assert got is None or got == [[[title, [list(s) for s in stops]] for title, stops in T.parse(t)[0]] for t in texts]


# ---- where a stop leads --------------------------------------------------
def test_a_stop_leads_where_the_page_goes():
    """Every address of the example and the shop, as it is, by the domain and the kind alone, and with a letter too many; on the boards as they are, and after something was renamed or taken off. What the script says is there, the page opens."""
    order = DEMO[0].read_text(encoding="utf-8")
    cancelled = re.sub(r"### Reject the order \[done\]\n.*?(?=\n### )", "", order, flags=re.S)
    assert cancelled != order
    renamed = M.write(M.rename(M.rename(M.parse(order), "OrderAcceptedEvent", "Order accepted")[0], "Place an order", "Order a meal")[0])
    renamed += "\n# Log\n- formerly OrderAcceptedEvent \u2192 Order accepted\n- formerly Place an order \u2192 Order a meal\n"
    rest = [f.read_text(encoding="utf-8") for f in DEMO[1:]]
    boards = [[order, *rest], [cancelled, *rest], [renamed, *rest], [order], list(OUTLINES.values())]
    all_ = on_the_page("say(data.map(texts => { const regions = E.assemble(texts.map(text => ({ text }))); return regions.flatMap(({ m, g }) => [E.area(m.region), ...[...g.cards.filter(n => n.id && n.lane !== 'notes'), ...g.specs, ...g.slices, ...g.chapters].filter(n => n.id && /^(event|command|view|screen|caller|processor|spec|slice|workflow)-/.test(n.id)).map(n => (regions.length > 1 ? E.area(m.region) + '--' : '') + n.id)]); }));", boards)
    if all_ is None:
        return
    count = 0
    for i, texts in enumerate(boards):
        models = [M.parse(t) for t in texts]
        links = [x for a in uniq_(all_[i] + (all_[0] if i < 3 else [])) for x in uniq_([a, "--".join(a.split("--")[:2]), a + "x", a.replace("-", "", 1)])] + ["landscape", "order", "nowhere", "sales--event-orderplacedevent", "event-", "--", "order--event-nothing--place-an-order"]
        page = on_the_page("const regions = E.assemble(data.texts.map(text => ({ text }))); say(data.links.map(l => { const to = E.whereTo(l, regions); return to && !to.gone ? [regions[to.i].m.region, to.thing ? to.thing.name ?? to.thing.title : ''] : null; }));", {"texts": texts, "links": links})
        for link, there in zip(links, page):
            here = T.leads(link, models)
            count += 1
            if link == "landscape":
                assert here and not there
            elif here:
                assert there == [here[0], here[2]], (i, link, here, there)
            else:                                                     # the page may still find the nearest thing of the same letters somewhere else. Then the address is stale, and the script says so
                assert not there or there[0].lower() not in link.split("--")[0] or i in (1, 2) or link.endswith("x") or "--" not in link, (i, link, there)
        own = [a for a in all_[i] if not T.leads(a, models)]
        assert not own, (i, own[:5])
    gone = [a for a in all_[0] if a.startswith("order--") and not T.leads(a, [M.parse(t) for t in boards[1]])]
    assert "order--slice-reject-the-order" in gone and all(T.leads(a, [M.parse(t) for t in boards[2]]) for a in all_[0])      # what is gone is told, and what has another name isn't gone
    print(f"     ({count} addresses)")


uniq_ = lambda items: list(dict.fromkeys(items))


# ---- the board keeps them ------------------------------------------------
def test_the_board_keeps_its_tours():
    d, there, edit = board()
    html = (there / "index.html").read_text(encoding="utf-8")
    assert M.held(html, "tours") == MEAL.strip() and not (there / "tours.md").exists(), "the page holds them, and nothing beside it"
    assert (edit / "tours.md").read_text(encoding="utf-8") == MEAL
    for what in ([edit], sorted(edit.glob("*.md")), [edit / "tours.md"]):
        assert "tour" not in script("check", *what)                  # nothing is wrong with it
    script("page", d / "newer", *sorted(edit.glob("*.md")))          # a newer page, from `board/*.md` and from the outlines alone
    script("page", d / "again", *(there / f.name for f in DEMO))     # and from files that nobody has opened
    assert "In the page too: the tour 'How a meal gets to the customer', 3 stops" in script("page", d / "one.html", *DEMO)
    for f in (d / "newer" / "index.html", d / "again" / "index.html", d / "one.html"):
        assert M.held(f.read_text(encoding="utf-8"), "tours") == MEAL.strip(), f
    assert "tours.md: 'How a meal gets to the customer', 3 stops" in script("convert", d / "one.html", "--out", d / "out") and (d / "out" / "tours.md").read_text(encoding="utf-8") == MEAL
    assert "tour" not in script("check", d / "one.html")
    plain = [shutil.copy(f, d / f.name) for f in DEMO]
    script("page", d / "bare", *plain)
    assert M.held((d / "bare" / "index.html").read_text(encoding="utf-8"), "tours") == "" and "tour" not in script("check", d / "bare")
    (d / "elsewhere").mkdir()
    (d / "elsewhere" / "tours.md").write_text(NIGHT + "- order--slice-nothing: Gone.\n", encoding="utf-8")
    assert "stop 3: `order--slice-nothing`" in script("check", *plain, d / "elsewhere" / "tours.md")
    assert "In the page too: the tour 'What happens at night', 3 stops" in script("page", d / "named", *plain, d / "elsewhere" / "tours.md")      # one that is named counts, wherever it lies
    for ask in (("brief", edit), ("notes", *sorted(edit.glob("*.md"))), ("find", edit, "OrderPlacedEvent"), ("show", edit, "order--screen-orders--place-an-order")):
        script(*ask)                                                  # a folder with tours is asked like any other
    assert "is no file of the board" in script("open", d / "fresh", there / "index.html", *(there / f.name for f in DEMO), edit / "tours.md", ok=False)


def test_a_change_of_the_model_leaves_the_tours_alone():
    d, there, edit = board()
    f = edit / "courier.md"
    f.write_text(f.read_text(encoding="utf-8").replace("### See the couriers [done]", "### See the couriers [planned]"), encoding="utf-8")
    said = script("save", edit, "--by", "test")
    assert "tour" not in said.replace(str(d), "") and M.held((edit / "index.html").read_text(encoding="utf-8"), "tours") == MEAL.strip(), said
    (edit / "tours.md").unlink()                                      # a folder of an older version of the plugin has no such file: that takes nothing off
    f.write_text(f.read_text(encoding="utf-8").replace("### See the couriers [planned]", "### See the couriers [in progress]"), encoding="utf-8")
    script("save", edit, "--by", "test")
    assert M.held((edit / "index.html").read_text(encoding="utf-8"), "tours") == MEAL.strip()


# ---- an edit of them -----------------------------------------------------
def test_a_tour_is_saved_and_published_like_any_change():
    d, there, edit = board(None)
    assert not (edit / "tours.md").exists()
    (edit / "tours.md").write_text(MEAL.replace("- order--", "- https://claude.ai/artifact/abc#order--"), encoding="utf-8")
    assert "+ tour 'How a meal gets to the customer', 3 stops" in script("check", edit)
    said = script("save", edit, "--by", "event-model-edit")
    assert "+ tour 'How a meal gets to the customer', 3 stops" in said and [f.name for f in named(said)] == ["index.html"] and "`A tour: " in said, said
    assert (edit / "tours.md").read_text(encoding="utf-8") == MEAL
    published(there, named(said))
    assert "ready for the next change" in script("open", edit, "--published", "1899000000-bbbb") and "Nothing in it has changed" in script("open", edit)
    (edit / "tours.md").write_text(MEAL.replace("It starts with a customer.", "Ann is hungry.") + "\n" + NIGHT, encoding="utf-8")
    assert "Changed in it: tours.md" in script("open", edit)
    f = edit / "order.md"
    f.write_text(f.read_text(encoding="utf-8").replace("### Place an order [done]", "### Place an order [planned]"), encoding="utf-8")
    said = script("save", edit, "--by", "test")                       # together with a change of the model
    assert "~ tour 'How a meal gets to the customer', 3 stops" in said and "+ tour 'What happens at night', 2 stops" in said and [f.name for f in named(said)] == ["index.html", "order.md"], said
    published(there, named(said))
    script("open", d / "next", *sorted(there.glob("*.md")), there / "index.html")
    assert (d / "next" / "tours.md").read_text(encoding="utf-8") == MEAL.replace("It starts with a customer.", "Ann is hungry.") + "\n" + NIGHT


def test_a_slip_in_a_tour_stops_the_save():
    for change, why in ((lambda t: t.replace("order--screen-orders--place-an-order", "order--screen-odrers--place-an-order"), "1 stop leading nowhere"), (lambda t: t.replace("- courier--", "courier--"), "neither a title"),
                        (lambda t: t + "\n" + t, "a second tour is called"), (lambda t: "", "1 tour gone, and the edit doesn't say so"), (lambda t: t.replace("How a meal", "<<yours: How a meal"), "the board has changed too")):
        d, there, edit = board()
        (edit / "tours.md").write_text(change(MEAL), encoding="utf-8")
        assert why in script("check", edit, ok=False)
        before = {f: f.read_bytes() for f in edit.rglob("*") if f.is_file()}
        said = script("save", edit, "--by", "test", ok=False)
        assert "Nothing was saved" in said and why in said and before == {f: f.read_bytes() for f in edit.rglob("*") if f.is_file()}, said
    d, there, edit = board()
    (edit / "tours.md").write_text(MEAL.replace("order--screen-orders--place-an-order", "order--screen-odrers"), encoding="utf-8")
    f = edit / "order.md"
    f.write_text(f.read_text(encoding="utf-8").replace("### Place an order [done]", "### Place an order [planned]"), encoding="utf-8")
    said = script("save", edit, ok=False)                             # all that changed, or nothing
    assert "tours.md\n1 stop leading nowhere" in said and not (edit / ".before" / "edit").exists(), said


def test_a_long_stop_is_told():
    d, there, edit = board()
    (edit / "tours.md").write_text(MEAL.replace("It starts with a customer.", "It starts with a customer, " * 6), encoding="utf-8")
    said = script("save", edit)
    assert "so people will skip it: 'How a meal gets to the customer', stop 1 (161 characters)." in said, said
    published(there, named(said))
    script("open", edit, "--published", "1899000000-bbbb")
    (edit / "tours.md").write_text((edit / "tours.md").read_text(encoding="utf-8") + "\n" + NIGHT, encoding="utf-8")
    assert "skip it" not in script("save", edit), "the one that was there already is told only once"


def test_what_goes_is_named():
    d, there, edit = board(MEAL + "\n" + NIGHT)
    (edit / "tours.md").write_text(MEAL, encoding="utf-8")
    assert '--remove "What happens at night"' in script("save", edit, ok=False)
    assert "Named for nothing" in script("save", edit, "--remove", "What happens at night", "--remove", "Something else", ok=False)
    f = edit / "order.md"
    f.write_text(f.read_text(encoding="utf-8").replace("### Place an order [done]", "### Place an order [planned]"), encoding="utf-8")
    assert "- tour 'What happens at night'" in script("save", edit, "--remove", "what happens at night")
    assert M.held((edit / "index.html").read_text(encoding="utf-8"), "tours") == MEAL.strip()
    d, there, edit = board()
    (edit / "tours.md").write_text(MEAL.replace("How a meal gets to the customer", "From the kitchen to the door"), encoding="utf-8")
    assert "~ tour 'How a meal gets to the customer' \u2192 'From the kitchen to the door'" in script("save", edit)      # another name for the same stops is no loss
    d, there, edit = board()
    (edit / "tours.md").write_text("", encoding="utf-8")
    script("save", edit, "--remove", "How a meal gets to the customer")
    assert M.held((edit / "index.html").read_text(encoding="utf-8"), "tours") == "" and not (edit / "tours.md").exists()


def test_a_change_of_the_model_says_when_a_tour_breaks():
    """A name that changes keeps its address. What goes takes its stop with it, and whoever takes it off hears of it."""
    text = DEMO[0].read_text(encoding="utf-8")
    spec = re.search(r"- spec (.+)\n(?:  - .*\n)+", text[text.index("### See my orders"):])
    d, there, edit = board(MEAL + f"- order--slice-see-my-orders: And here one sees it.\n- order--spec-{M.slug(spec[1])}: As a rule.\n")
    script("rename", edit, "Place an order", "Order a meal")
    script("rename", edit, "RestaurantOrderPreparedEvent", "MealReadyEvent")
    said = script("save", edit)
    assert "leads nowhere" not in said and "tour" not in script("check", edit, "--observe").replace(str(d), ""), said
    d, there, edit = board(MEAL + f"- order--spec-{M.slug(spec[1])}: As a rule.\n")
    f = edit / "order.md"
    text = f.read_text(encoding="utf-8")
    at = text.index(spec[0])
    f.write_text(text[:at] + text[at + len(spec[0]):], encoding="utf-8")
    said = script("save", edit, "--remove", spec[1])
    assert "A tour leads nowhere since this change" in said and f"stop 4: `order--spec-{M.slug(spec[1])}`" in said, said
    published(there, named(said))
    script("open", edit, "--published", "1899000000-bbbb")
    assert "\n1 stop of a tour leads nowhere (PAGE.md -> A tour):\n- 'How a meal gets to the customer', stop 4" in script("check", edit)
    (edit / "tours.md").write_text((edit / "tours.md").read_text(encoding="utf-8").replace("A manager picks", "Somebody picks"), encoding="utf-8")
    script("save", edit)                                              # an old break is no reason to stop another change
    assert "Somebody picks" in M.held((edit / "index.html").read_text(encoding="utf-8"), "tours")


def test_a_save_asks_whether_a_tour_still_says_what_is_true():
    """What an edit changes in the slice that a stop leads to, its state, its notes or its rules, may make the words there untrue. Words that the same edit has changed are not asked about, nor what stands elsewhere."""
    asks = "A tour speaks of what this changes. That stops no save, but is it still true?"
    def edited(name, was, now, tours=None):
        d, there, edit = board()
        f = edit / name
        text = f.read_text(encoding="utf-8")
        assert was in text, was
        f.write_text(text.replace(was, now), encoding="utf-8")
        if tours:
            (edit / "tours.md").write_text(tours, encoding="utf-8")
        return script("save", edit)
    state, note = ("### Assign the shipment [done]", "### Assign the shipment [planned]"), ("### Assign the shipment [done]\n", "### Assign the shipment [done]\n- ? Why by hand?\n")
    for change in (state, note):
        said = edited("courier.md", *change)
        assert f"{asks}\n- 'How a meal gets to the customer', stop 3, at `courier--screen-shipments--assign-the-shipment`: A manager picks the courier by hand. Should that stay so?" in said and said.count("stop ") == 1, said
    assert asks not in edited("courier.md", *state, MEAL.replace("Should that stay so?", "That is to change."))
    assert asks in edited("courier.md", *state, MEAL.replace("It starts with a customer.", "Ann is hungry."))
    assert asks not in edited("order.md", "### Reject the order [done]", "### Reject the order [planned]")
    d, there, edit = board()
    script("rename", edit, "ShipmentAssignedEvent", "CourierPickedEvent")      # that is another name, and no other story
    script("rename", edit, "Assign the shipment", "Pick a courier")
    assert asks not in script("save", edit)


def test_what_is_put_beside_a_slice_is_no_change_of_it():
    """A board grows by slices and workflows, most of them after the last one. The slices that stood there before say what they said, and a save doesn't ask about the stops that lead to them. 0.66.0 did, about the last one."""
    before = [M.parse(f.read_text(encoding="utf-8")) for f in DEMO]
    every = [("All of it", [(f"{M.slug(m['region'])}--slice-{M.slug(name)}", "Here.") for m in before for _, name in M.slices_of(m)])]
    assert len(every[0][1]) > 10 and not T.astray(every, before)[0], every
    slice_, workflow = "### Quite another thing [planned]\n- command DoAnotherThing {thing: t-1}\n  - screen Another desk (Manager) [Do it]\n  - event AnotherThingDone {thing: t-1}\n", "## Quite another matter\n\n- status: 1 Brainstorming\n\n- event Something else happened\n"
    for i, m in enumerate(before):
        first, *slices = re.split(r"^(?=### )", M.write(m).split("\n# Log\n")[0].rstrip("\n") + "\n", flags=re.M)
        grown = [(slices[:n], new, slices[n:]) for n in range(len(slices) + 1) for new in (slice_, workflow)[:1 + (n == len(slices))]]
        alone = slices[-1].split("\n")[0] not in "".join(slices[:-1])      # one that stands there several times is another slice without its last time
        for above, new, below in [*grown, *[(slices[:-1], "", [])] * alone]:
            text = "".join([first, *above]).rstrip("\n") + "\n\n" + new + "\n" + "".join(below)
            after = [M.parse(text) if m is other else other for other in before]
            assert M.write(after[i]) != M.write(m) and T.outdated(every, every, before, after) == "", (m["region"], len(above), new, T.outdated(every, every, before, after))
    d, there, edit = board("## The end of it\n- courier--slice-see-the-shipments: Here it ends.\n")
    f = edit / "courier.md"
    f.write_text(f.read_text(encoding="utf-8").split("\n# Log\n")[0].rstrip("\n") + "\n\n" + slice_, encoding="utf-8")
    said = script("save", edit)
    assert "+ slice Quite another thing" in said and "still true" not in said, said


def test_two_edits_of_the_tours_both_stay():
    mine, theirs = MEAL.replace("It starts with a customer.", "Ann is hungry."), MEAL + "\n" + NIGHT
    for here, board_has, want, both in ((mine, theirs, mine + "\n" + NIGHT, 0), (MEAL, theirs, theirs, 0), (mine, MEAL, mine, 0), (mine, mine, mine, 0), (theirs, mine, mine + "\n" + NIGHT, 0),
                                        (mine, MEAL.replace("It starts with a customer.", "Hunger."), MEAL.replace("It starts with a customer.", "Hunger.") + "\n" + mine.replace("How a meal gets to the customer", "<<yours: How a meal gets to the customer>>"), 1),
                                        (mine, NIGHT, NIGHT + "\n" + mine.replace("How a meal gets to the customer", "<<yours: How a meal gets to the customer>>"), 1), (NIGHT, mine, mine + "\n" + NIGHT, 0), ("", theirs, NIGHT, 0), (MEAL, "", "", 0), (MEAL + "\n" + NIGHT, "", NIGHT, 0)):
        d, there, edit = board()
        (edit / "tours.md").write_text(here, encoding="utf-8")
        other = d / "other"
        script("open", other, *sorted(there.glob("*.md")), there / "index.html")
        (other / "tours.md").write_text(board_has, encoding="utf-8")
        if board_has != MEAL:
            published(there, named(script("save", other, *(["--remove", "How a meal gets to the customer"] if "a meal" not in board_has else []))))
        said = script("open", edit, *sorted(there.glob("*.md")), there / "index.html", "--version", "1899000000-cccc")
        got = (edit / "tours.md").read_text(encoding="utf-8") if want else str((edit / "tours.md").exists()).replace("False", "")
        assert got == want and ("where both sides changed the same" in said) == bool(both), (said, got)
        if both:
            assert "the board has changed too" in script("save", edit, ok=False)
            assert (edit / ".before" / "yours" / "tours.md").read_text(encoding="utf-8") == here
    d, there, edit = board()                                          # one's own publish, and the files again without saying that it went through: what is there is no other edit
    (edit / "tours.md").write_text(mine, encoding="utf-8")
    published(there, named(script("save", edit)))
    (edit / "tours.md").write_text(mine.replace("Ann is hungry.", "Ann is very hungry."), encoding="utf-8")
    said = script("open", edit, *sorted(there.glob("*.md")), there / "index.html", "--version", "1899000000-dddd")
    assert "both sides" not in said and "Ann is very hungry." in (edit / "tours.md").read_text(encoding="utf-8"), said


def test_a_page_from_before_has_no_place_for_them():
    d, there, edit = board(None)
    old = re.sub(r"<!-- The tours .*?-->\n<script type=\"text/markdown\" id=\"tours\">.*?</script>\n", "", (there / "index.html").read_text(encoding="utf-8"), flags=re.S)
    assert "tours" not in M.slots(old)
    (there / "index.html").write_text(old, encoding="utf-8")
    script("open", d / "old", *sorted(there.glob("*.md")), there / "index.html")
    (d / "old" / "tours.md").write_text(MEAL, encoding="utf-8")
    assert "Make a newer one first" in script("save", d / "old", ok=False)
    script("page", d / "newer", *sorted((d / "old").glob("*.md")))
    assert M.held((d / "newer" / "index.html").read_text(encoding="utf-8"), "tours") == MEAL.strip(), "and there it comes along"


def test_the_hook_lets_a_tour_through():
    d, there, edit = board(None)
    (edit / "tours.md").write_text(MEAL, encoding="utf-8")
    files = named(script("save", edit))
    call = {"tool_name": "mcp__claude-artifacts__publish_files", "cwd": str(d), "tool_input": {"slug": "0" * 8 + "-0000-0000-0000-" + "0" * 12, "base_version": "1798000000-aaaa", "files": [{"as": f.name, "path": str(f)} for f in files]}}
    done = subprocess.run([sys.executable, str(ROOT / "hooks" / "before_publish.py")], input=json.dumps(call), capture_output=True, text=True, encoding="utf-8")
    assert done.returncode == 0 and not done.stdout.strip(), done.stdout + done.stderr


if __name__ == "__main__":
    failed = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print("ok  ", name)
            except AssertionError as err:
                failed += 1
                print("FAIL", name, str(err)[:2500])
    sys.exit(1 if failed else 0)
