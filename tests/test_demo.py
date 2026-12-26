#!/usr/bin/env python3
"""Tests of the demo (skills/demo/SKILL.md): what it says will happen on the example does. Run: python3 tests/test_demo.py  (or pytest tests/).

They make the board as the skill does, and go through its five requests with the script. What an agent writes by itself, the new slice, stands here ready-made (CANCEL)."""
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
MODEL, DEMO = ROOT / "reference" / "model.py", ROOT / "skills" / "demo" / "SKILL.md"
TEXT = DEMO.read_text(encoding="utf-8")
MADE = re.search(r'`model\.py page demo <the three outlines> --title "([^"]+)"`', TEXT)      # how the skill makes the board, and what it is called
ROWS = re.findall(r"^\| (\d)\. \*(.+?)\* \| (.+?) \| (.+?) \|$", TEXT, re.M)      # the five requests: its number, its words, what to do, what to point at

# "A customer can cancel an order until the restaurant accepts it", as event-model-edit would write it down.
CANCEL = """### Cancel the order [planned]
- ? Does the restaurant hear of a cancelled order?
- command CancelOrderCommand {orderId: o-17}
  - screen Orders (Customer): my orders and their state [Cancel order]
  - event OrderCancelledEvent {orderId: o-17}
- spec A placed order is cancelled
  - given OrderPlacedEvent {only orderId: o-17}
  - when CancelOrderCommand
  - then OrderCancelledEvent
- spec An accepted order can't be cancelled
  - given OrderPlacedEvent {only orderId: o-17}
  - given OrderAcceptedEvent
  - when CancelOrderCommand
  - then refused: the restaurant has already accepted the order

"""


def script(*args, ok=True):
    done = subprocess.run([sys.executable, str(MODEL), *map(str, args)], capture_output=True, text=True)
    assert (done.returncode == 0) == ok, (args, done.stdout[-600:], done.stderr[-600:])
    return done.stdout + done.stderr


def board():
    """The demo's board as the skill makes it, opened to be changed."""
    d = pathlib.Path(tempfile.mkdtemp())
    outlines = [(DEMO.parent / to).resolve() for to in re.findall(r"\]\((\S+?/order-demo/\w+\.md)\)", TEXT)]
    script("page", d / "demo", *outlines, "--title", MADE[1])
    script("open", d / "board", *sorted((d / "demo").glob("*.md")), d / "demo" / "index.html", "--version", "1798000000-abcd")
    return d, outlines


def cancelled(d):
    """The board after the second request."""
    f = d / "board" / "order.md"
    text = f.read_text(encoding="utf-8")
    at = "### Place the restaurant order [done]\n"
    assert text.count(at) == 1 and "ancel" not in text, "the example has a cancelling already"
    text = text.replace(at, CANCEL + at)
    after = "- view OrderModel\n  - from OrderAcceptedEvent\n"
    assert text.count(after) == 1
    f.write_text(text.replace(after, after + "  - from OrderCancelledEvent\n"), encoding="utf-8")
    return script("save", d / "board", "--by", "event-model-edit")


def test_the_demo_is_only_the_users_to_start():
    top = TEXT.split("---")[1]
    assert re.search(r'^name: "demo"$', top, re.M) and re.search(r"^disable-model-invocation: true$", top, re.M), top
    assert len(TEXT) // 4 <= 1300, f"{len(TEXT) // 4} tokens: whoever leads a demo reads three more skills on the way"


def test_it_has_five_requests_and_the_skills_for_them():
    assert [n for n, *_ in ROWS] == list("12345"), ROWS
    for n, _, do, _ in ROWS:
        for name in re.findall(r"`(event-model-[\w-]+)`", do):
            assert (ROOT / "skills" / name / "SKILL.md").is_file(), (n, name)
    assert {name for _, _, do, _ in ROWS for name in re.findall(r"`(event-model-[\w-]+)`", do)} == {"event-model-board-query", "event-model-edit", "event-model-smells"}
    assert re.search(r"/event-modeling-workshop:(inverse-event-modeling)", TEXT) and (ROOT / "skills" / "inverse-event-modeling" / "SKILL.md").is_file()


def test_its_board_is_the_example():
    d, outlines = board()
    assert [f.name for f in outlines] == ["order.md", "restaurant.md", "courier.md"] and all(f.is_file() for f in outlines)
    assert sorted(f.name for f in (d / "demo").iterdir()) == ["courier.md", "index.html", "order.md", "page.css", "page.js", "restaurant.md"]
    assert "How a meal gets to the customer" in (d / "demo" / "index.html").read_text(encoding="utf-8").split('id="tours">')[1], "and the tour that the skill speaks of comes along"
    script("page", d / "demo.html", *outlines)                          # where nothing can be published
    script("open", d / "alone", *sorted((d / "demo").glob("*.md")), d / "demo" / "index.html")
    assert (d / "demo.html").stat().st_size > 100_000


def test_nobody_takes_its_board_for_a_projects():
    """Every skill looks for a project's board by a word in its title. The demo's has another name, in the page itself, so that it doesn't depend on who publishes it and how. A change of the board leaves it."""
    looked_for = {re.search(r"title or description holds `([^`]+)`", f.read_text(encoding="utf-8"))[1]
                  for f in (ROOT / "reference" / "BOARD.md", *(ROOT / "skills" / n / "SKILL.md" for n in ("event-model-board-query", "event-model-edit")))}
    assert looked_for == {"event model"} and "event model" not in MADE[1].lower(), (looked_for, MADE[1])
    d, _ = board()
    called = lambda folder: re.findall(r"<title>(.*?)</title>", (d / folder / "index.html").read_text(encoding="utf-8"))
    assert called("demo") == [MADE[1]], called("demo")
    cancelled(d)
    assert called("board") == [MADE[1]], called("board")


def test_two_ends_have_no_match():
    """The first request, and that the board shows them where the skill says: a red ! on an arrow, and a line on Order's box."""
    d, _ = board()
    said = script("check", d / "board")
    ends = re.findall(r"^- (Event nobody sends|Direct read|Call nobody takes|Field nobody sends|Call nobody makes)", said, re.M)
    assert "2 ends without a match" in said and sorted(ends) == ["Direct read", "Event nobody sends"], said
    assert all("Order" in l for l in re.findall(r"^- (?:Event nobody sends|Direct read).*$", said, re.M)), said
    assert "*Direct read*" in ROWS[0][3] and "red `!`" in ROWS[0][3]


def test_one_sentence_becomes_a_slice():
    """The second request, and the fifth: what is planned can be saved, and what the script tells of it is as long as the skill says."""
    d, _ = board()
    said = cancelled(d)
    assert "index.html" in said and "order.md" in said and "restaurant.md" not in said.split("To publish")[1], said
    told = script("show", d / "board", "Cancel the order")
    asked = int(re.search(r"some (\d+) tokens", ROWS[4][3])[1])
    assert .6 * asked <= len(told) / 4 <= 1.4 * asked, f"{len(told) // 4} tokens, and the skill says {asked}"
    assert all(x in told for x in ("An accepted order can't be cancelled", "Does the restaurant hear", "OrderPlacedEvent", "OrderAcceptedEvent")), told


def test_a_careless_deletion_is_stopped():
    """The third request, with and without the second: in a copy, the save writes nothing and says why."""
    for with_slice in (False, True):
        d, _ = board()
        if with_slice:
            cancelled(d)
        there = {f: f.read_bytes() for f in (d / "board").rglob("*") if f.is_file()}
        shutil.copytree(d / "board", d / "careless")
        f = d / "careless" / "order.md"
        text = f.read_text(encoding="utf-8")
        line = "  - event OrderAcceptedEvent {orderId: o-17}\n"
        assert text.count(line) == 1
        f.write_text(text.replace(line, ""), encoding="utf-8")
        careless = f.read_bytes()
        said = script("save", d / "careless", "--by", "event-model-edit", ok=False)
        assert "Nothing was saved" in said and "leading nowhere" in said and "Broken chain" in said, said      # "a name would lead nowhere, a slice would lack its event"
        assert f.read_bytes() == careless and there == {f: f.read_bytes() for f in (d / "board").rglob("*") if f.is_file()}


def test_there_is_something_to_look_into():
    """The fourth request: enough signs on Order for a look at the design, and none that somebody has settled already."""
    d, _ = board()
    said = script("check", d / "board" / "order.md", "--observe")
    assert "To look into, not errors:" in said and "Accepted:" not in (d / "board" / "order.md").read_text(encoding="utf-8")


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
