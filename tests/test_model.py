#!/usr/bin/env python3
"""Tests for reference/model.py and for the page that reads the same outlines. Run: python3 tests/test_model.py  (or pytest tests/)."""
import hashlib
import json
import pathlib
import re
import shlex
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "reference"), str(ROOT / "tests")]
import model as M  # noqa: E402
from made_up_board import NOT_MODELED, OUTLINES, THIRD_PARTIES  # noqa: E402

ORDER = (ROOT / "examples" / "order-demo" / "order.md").read_text()
from test_layout import NAMELESS, UNSETTLED  # noqa: E402
SAMPLE = [ROOT / "examples" / "order-demo" / f"{n}.md" for n in ("order", "restaurant", "courier")]      # three systems that talk to each other

# What an outline has to carry without loss: names that hold its own punctuation, every kind of trigger, a slice that comes back in
# another workflow, elements no slice holds yet, a screenshot, placeholders, sources written down.
ODD = {
    "region": "Desk", "project": "Shop", "language": "Python", "x": 0, "y": 40,
    "lanes": {"roles": ["Agent", "Lead, second line"], "processors": "Desk (system)", "events": ["Tickets", "Billing"], "external": ["Mail"], "third": ["Mail"]},
    "workflows": [
        {"name": "Answer a customer", "purpose": "An agent answers.", "status": "5 Identify Outputs", "summary": "Starts: a mail.\nProduces: an answer.", "moments": [
            {"events": [{"name": "Mail arrived", "lane": "Mail"}], "slice": "Take a mail"},
            {"slice": "Take a mail", "status": "in progress", "view": "Mails to take", "placeholder": True, "fed_by": ["Mail arrived"]},
            {"slice": "Take a mail", "status": "in progress", "command": "Open ticket", "trigger": {"processor": "Take mails", "reads": "Mails to take"},
             "events": [{"name": "Ticket opened (by mail)", "lane": "Tickets"}, {"name": "Fee charged", "lane": "Billing", "placeholder": True}]},
            {"slice": "See tickets", "status": "done", "view": "Open tickets", "fed_by": ["Ticket opened (by mail)"],
             "reader": {"screen": "Inbox: open", "role": "Agent", "fields": ["subject, from", "age [h]"], "actions": ["Open", "Say \"no\" [x]"], "image": {"src": "_blob/a b", "w": 1440, "h": 900}}},
            {"trigger": {"screen": "Ticket", "role": "Lead, second line", "actions": ["Close"]}, "events": [{"name": "Ticket closed", "lane": "Tickets"}]},
            {"reader": {"placeholder": "Who looks at closed tickets?", "role": "Agent"}}]},
        {"name": "Report", "moments": [
            {"slice": "See tickets", "status": "done", "view": "Open tickets", "fed_by": ["Ticket closed"], "reader": {"caller": "Dashboard", "fields": ["GET /tickets"]}},
            {"slice": "Send the report", "view": "Reports to send", "fed_by": ["Ticket closed"], "reader": {"processor": "Send reports", "calls": "Mail"}}]}],
    "specs": [
        {"slice": "Take a mail", "side": "command", "title": "A mail, with: everything", "given": [{"name": "Mails to take", "kind": "view", "fields": ["from: ann, bob"]}],
         "when": [{"name": "Open ticket", "kind": "command", "fields": ["from: ann, bob", "subject: a {b}, c: d"]}],
         "then": [{"name": "Ticket opened (by mail)", "fields": ["ticket_id: t-1", "from: ann, bob", "opened_by: anna \u2190 signed-in user"]}]},
        {"slice": "Take a mail", "side": "command", "title": "No subject", "given": [{"name": "Mails to take", "kind": "view", "fields": ["from: ann, bob"]}],
         "when": [{"name": "Open ticket", "kind": "command", "fields": ["from: ann, bob"]}], "then": [], "refused": "a ticket needs a subject"},
        {"slice": "Take a mail", "side": "command", "title": "It fails", "given": [], "when": [{"name": "Open ticket", "kind": "command", "fields": ["from: ann, bob"]}],
         "then": [{"name": "??? Mail bounced", "kind": "placeholder", "fields": ["just a line, with commas"]}]},
        {"slice": "See tickets", "side": "view", "title": "Two tickets", "given": [{"name": "Ticket opened (by mail)", "fields": ["ticket_id: t-1", "from: ann, bob", "opened_by: anna \u2190 signed-in user"]}],
         "then": [{"name": "Open tickets", "kind": "view", "fields": ["t-1: open"]}]}],
    "findings": [
        {"kind": "problem", "text": "! Gap: nobody answers at night"},
        {"kind": "question", "text": "? Who pays?", "on": "Fee charged", "workflow": "Answer a customer"},
        {"kind": "assumption", "text": "Assumed: one inbox", "slice": "See tickets", "workflow": "Answer a customer"},
        {"kind": "accepted", "text": "Accepted: Open ticket \u00b7 two events \u00b7 billed at once", "on": "Open ticket", "workflow": "Answer a customer"}],
}


def alike(m):
    """Two models that say the same: a status counts for its whole slice, an item without fields has the usual ones."""
    m, usual = json.loads(json.dumps(m)), M.usual_fields(m)
    for _, _, status, moments in M.runs_of(m):
        for mo in moments:
            mo.pop("status", None)
            if status and (mo.get("command") or mo.get("view")):
                mo["status"] = status
    for s in m["specs"]:
        for x in s["given"] + s.get("when", []) + s["then"]:
            x.setdefault("fields", usual.get(M.plain(x["name"]), []))
        s.setdefault("when", [])
    return {k: m.get(k) for k in ("region", "project", "language", "x", "y", "lanes", "workflows")}, sorted(json.dumps(s, sort_keys=True) for s in m["specs"]), \
        sorted(json.dumps(f, sort_keys=True) for f in m["findings"])


def cli(*args, ok=True):
    out = subprocess.run([sys.executable, str(ROOT / "reference" / "model.py"), *map(str, args)], capture_output=True, text=True)
    assert (out.returncode == 0) == ok, out.stderr or out.stdout
    return out.stdout if ok else out.stderr


def folder():
    return pathlib.Path(tempfile.mkdtemp())


def test_the_example_is_written_as_the_script_writes_it():
    for f in SAMPLE:
        assert M.write(M.parse(f.read_text())) == f.read_text(), f.name


def test_nothing_is_lost_between_the_outline_and_the_model():
    text = M.write(ODD)
    a, b = alike(ODD), alike(M.parse(text))
    for x, y in zip(a, b):
        assert x == y, text
    assert M.write(M.parse(text)) == text


def test_fields_are_written_once_and_specs_say_what_differs():
    m = M.parse("""# R
- events: E
## W
### S
- command Pay {order: o-1, amount: 10, by: card}
  - event Paid {order: o-1, amount: 10}
- spec Usual
  - when Pay
  - then Paid
- spec Other
  - when Pay {amount: 20, -by}
  - then Paid {only order: o-1}
""")
    usual, other = m["specs"]
    assert usual["when"][0]["fields"] == ["order: o-1", "amount: 10", "by: card"] and usual["then"][0]["fields"] == ["order: o-1", "amount: 10"]
    assert other["when"][0]["fields"] == ["order: o-1", "amount: 20"] and other["then"][0]["fields"] == ["order: o-1"]
    text = M.write(m)
    assert "- when Pay {amount: 20, -by}" in text and "- then Paid {-amount}" in text      # whichever is shorter: what is left out, or the only ones there
    other["when"][0]["fields"] = ["by: cash"]
    assert "- when Pay {only by: cash}" in M.write(m)
    for none, back in (("{only}", "{only}"), ("{-order, -amount, -by}", "{only}")):      # and nothing at all is not the same as the usual ones
        bare = M.parse(text.replace("{amount: 20, -by}", none))
        assert bare["specs"][1]["when"][0]["fields"] == [] and f"- when Pay {back}\n" in M.write(bare) and M.parse(M.write(bare)) == bare
        assert M.changes(M.parse(text), bare) == ["~ spec S: Other: when Pay {only}"], M.changes(M.parse(text), bare)
    text = "# R\n- events: E\n## W\n### S\n- command Pay {order: o-1}\n  - event Paid\n- spec No order\n  - when Pay {-order}\n  - then refused: which order?\n"
    empty = text + "### T\n- view Orders {order: o-1}\n  - from Paid\n- spec Paid ones go\n  - given Paid\n  - then Orders {only none}\n"
    assert "- then Orders {only none}\n" in M.write(M.parse(empty)) and M.parse(M.write(M.parse(empty))) == M.parse(empty)      # a view with one field alone is empty in the same words
    assert "- when Pay {-order}\n" in M.write(M.parse(text)) and M.changes(M.parse(text), M.parse(text.replace(" {-order}", ""))) != []


def test_an_agent_reads_little():
    m = M.parse(ORDER)
    brief, one = M.brief(m), M.show(m, "Accept the order")
    assert len(brief) < len(ORDER) / 2 and len(one) < len(ORDER) / 4 and len(M.piece(m).split("\n\n")[0]) < len(ORDER) / 6
    assert "\u25cf Accept the order" in brief and "RestaurantOrderPlacedEvent \u21d2 ~ Orders the restaurant has taken \u2192 \u2699 AcceptOrderCommand \u2192 OrderAcceptedEvent" in brief
    assert "Restaurant \u2192 Order: RestaurantOrderPlacedEvent" in brief
    assert all(f["text"] in brief for f in m["findings"] if f["kind"] != "accepted")


def test_a_slice_comes_with_what_it_needs_and_who_uses_it():
    out = M.show(M.parse(ORDER), "accept the order")
    assert "then refused: the order is no longer waiting for the restaurant" in out
    assert "- OrderPlacedEvent {orderId: o-17" in out and "from slice Place an order" in out      # its contract, though another slice stores it
    out = M.show(M.parse(ORDER), "OrderPreparedEvent")
    assert "stored by: MarkOrderAsPreparedCommand (slice Mark the order as prepared)" in out and "read by: Prepared orders awaiting a shipment" in out


def untidy(text):
    """The same outline as somebody leaves it who edits by hand: blank lines where none were, tabs, headings and lines with spaces around them, Windows line ends."""
    out = []
    for i, line in enumerate(text.splitlines()):
        deep = len(line) - len(line.lstrip())
        out += [""] * (i % 3 == 0) + ["  " * line.startswith("##") + "\t" * (deep // 2) + line.lstrip() + " " * (i % 4)] + ["   "] * (i % 5 == 0 and not line.startswith("- spec"))
    return "\r\n".join(out) + "\r\n\r\n"


def test_show_says_where_it_stands_in_the_file():
    """So that an agent reads and changes just those lines. Whoever takes them out of the file has all of the slice, the workflow or the spec, and nothing else, also when somebody has edited it by hand."""
    d, tried, several_ = folder(), 0, 0
    between = re.sub(r"^- spec .*\n(?:  .*\n)+", r"\g<0>- ? Is that always so?\n", ORDER, flags=re.M)      # a note at the margin is the slice's, and ends the spec before it
    young = re.sub(r"^(## .*\n)(?:(?!###).*\n)*", r"\1", ORDER, flags=re.M)                                 # its workflows have a name, and nothing else yet
    for text in (*(f.read_text() for f in SAMPLE), PLANS, AGAIN, ONCE, grown(ORDER, "Late"), between, young):
        for i, now in enumerate((text, untidy(text))):
            f = d / f"{i}.md"
            f.write_bytes(now.encode())
            m, lines, top = M.parse(f.read_text()), now.splitlines(), re.split(r"^ *## ", now, maxsplit=1, flags=re.M)[0]
            for kind, name in [("workflow", w["name"]) for w in m["workflows"]] + [("slice", n) for _, n in M.slices_of(m)] + [("spec", s["title"]) for s in m.get("specs", [])]:
                where = M.for_an_edit(f, m, name, kind, name).splitlines()[-1]
                assert re.fullmatch(rf"In the file: {i}\.md, (line \d+|lines \d+( to \d+)?(, \d+( to \d+)?)*( and \d+( to \d+)?)?)\.", where), where
                places = [tuple(map(int, p.split(" to "))) for p in re.findall(r"\d+(?: to \d+)?", where.split(".md, line")[1])]
                taken = [lines[p[0] - 1:p[-1]] for p in places]
                assert all(t[0].strip() and t[-1].strip() and not any(l.strip() == "# Log" for l in t) for t in taken), (where, taken)      # no blank line at either end, and nothing of the Log
                alone = M.parse("\n".join([top, *(["## W", "### S"][:M.RANKS[kind] - 2]), *(l for t in taken for l in t)]))
                if kind == "workflow":
                    assert [w["name"] for w in alone["workflows"]] == [name] and M.write({**alone, "log": [], "formerly": {}}).split("\n## ", 1)[1].rstrip() in M.write(m)
                elif kind == "slice":
                    whole = [mo for (_, n), s in M.slices_of(m).items() if n == name for r in s["runs"] for mo in r]
                    assert [mo for w in alone["workflows"] for mo in w["moments"] if mo.get("slice") != "S"] == whole and len(places) >= len(M.slices_of(alone)) == 1, (where, name)
                    assert [s["title"] for s in alone.get("specs", [])] == [s["title"] for s in m.get("specs", []) if s["slice"] == name]
                    several_ += len(places) > 1
                else:
                    held = lambda own: [(s["title"], [x["name"] for part in ("given", "when", "then") for x in s[part]], s.get("refused")) for s in own["specs"] if s["title"] == name]
                    assert held(alone) == held(m) and len(alone["specs"]) == len(places) and all(l[:1].isspace() for t in taken for l in t[1:] if l), where
                tried += 1
    assert tried > 200 and several_ > 20, (tried, several_)


def test_only_a_file_of_its_own_has_lines_to_name():
    b, restaurant = demo(), SAMPLE[1].read_text()
    at = lambda text, first: text.splitlines().index(first) + 1
    said = cli("show", b, "See the menus").splitlines()
    first = at(restaurant, "### See the menus [done]")
    second = first + at("\n".join(restaurant.splitlines()[first:]), "### See the menus [done]")
    assert said[-3].startswith("On the timeline: ") and said[-1] == f"In the file: restaurant.md, lines {first} to {first + 4} and {second} to {second + 5}."
    assert cli("show", b / "order.md", "See the menus").splitlines()[-1] == said[-1]      # it stands in another outline than was asked about
    out = cli("show", b, "Take an order", "Accept the order", "OrderPlacedEvent", "An order is rejected while the menu is off")      # each part of an answer names its own
    assert re.findall(r"^In the file: (\S+), lines", out, re.M) == ["restaurant.md", "order.md", "restaurant.md"] and "\n\nIn the file: restaurant.md, lines 114 to 118.\n" in out + "\n", out
    f = b / "restaurant.md"
    f.write_text(f.read_text().replace("## Open a restaurant and keep its menu\n", "\n\n## Open a restaurant and keep its menu\n"))      # nobody has saved that yet
    assert f"restaurant.md, lines {first + 2} to {first + 6} and " in cli("show", b, "See the menus")
    f.write_text(f.read_text().replace("- spec A menu is put on\n", "- spec A menu is taken off\n"))      # two slices have a scenario of that title: both are told, or the one in the slice that is named
    off, on = (at(f.read_text(), f"### {name} [done]") for name in ("Take the menu off", "Put the menu back on"))
    for name, lines in (("A menu is taken off", f"lines {off + 5} to {off + 8} and {on + 4} to {on + 7}"), ("restaurant--spec-a-menu-is-taken-off--put-the-menu-back-on", f"lines {on + 4} to {on + 7}")):
        out = cli("show", b, name)
        assert f"\n\nIn the file: restaurant.md, {lines}.\n" in out and out.count("- spec A menu is taken off\n") == lines.count(" to "), out
    d = folder()
    cli("page", d / "one.html", *SAMPLE)
    (d / "desk.json").write_text(json.dumps(ODD))
    assert "In the file" not in cli("show", d / "one.html", "See the menus") + cli("show", d / "desk.json", "Take a mail")      # a board in one page, and a model as JSON


def test_show_leads_to_what_stands_elsewhere():
    """Whoever reads only a slice doesn't see the fields of a view that it shows again, for they stand once, at its first place, nor what its workflow says of itself. So `show` names those lines."""
    b, lines = demo(), SAMPLE[1].read_text().splitlines()
    more = lambda *args: re.search(r"\nOn the timeline: .*\n((?:.*\n)*)In the file: ", cli("show", *args))[1].splitlines()
    fields, says = more(b, "See my restaurant orders")
    line = int(re.search(r"in line (\d+)", fields)[1])
    assert fields == f"The fields of RestaurantOrderModel stand once, in line {line}: {lines[line - 1].split('RestaurantOrderModel ')[1]}." and lines[line - 1].startswith("- view RestaurantOrderModel {")
    first, last = map(int, re.fullmatch(r"What its workflow says of itself: lines (\d+) to (\d+)\.", says).groups())
    assert lines[first - 1] == "## Prepare an order" and lines[last - 1].startswith("> Talks to: ") and lines[last:last + 2] == ["", "### Take an order [done]"]
    assert [len(more(b, name)) for name in ("Take an order", "See the menus")] == [2, 1] and more(b, "Take an order")[0].startswith("Given in scenarios of other slices: ")      # these have the fields of all that is in them, at one of their places
    d = folder()
    (d / "p.md").write_text(PAYMENTS.replace("- status: 5 Identify Outputs\n", "") + "\n## Look back\nOnce a day.\n\n### See them again\n- view Transfers to record\n  - from Transfer arrived\n  - screen Desk\n- event Order paid\n\n### Record a payment [done]\n- event Transfer arrived (Bank)\n")
    assert more(d / "p.md", "See them again") == ["The fields of Transfers to record stand once, in line 11: {ref: o-1}.", "The fields of Order paid stand once, in line 15: {ref: o-1}.", "What its workflow says of itself: lines 17 to 18."]
    assert more(d / "p.md", "Record a payment") == ["What its workflow says of itself: lines 17 to 18."]      # the other one has only its name
    (d / "p.md").write_text((d / "p.md").read_text().replace("  - screen Desk\n", "  - screen Order paid\n").replace("  - screen Desk", "").replace("- event Order paid\n", "", 1))
    assert more(d / "p.md", "See them again") == ["The fields of Transfers to record stand once, in line 11: {ref: o-1}.", "What its workflow says of itself: lines 17 to 18."]      # a screen may well have an event's name
    (d / "p.md").write_text((d / "p.md").read_text().replace("- view Transfers to record {ref: o-1}", "- view Transfers to record {}"))
    assert more(d / "p.md", "See them again") == ["What its workflow says of itself: lines 17 to 18."]      # nothing stands in those braces
    (d / "p.md").write_text("# Till\n## Sell\n### Take money\n- command Take money\n")      # a workflow that says nothing of itself yet
    assert more(d / "p.md", "Take money") == [] and "\nIn the file: p.md, lines 3 to 4.\n" in cli("show", d / "p.md", "Take money")


def test_show_names_the_scenarios_that_rest_on_a_slice():
    """A rule of another slice may rest on what this one stores: whoever changes that has to know, and no view tells it."""
    b = demo()
    rests = lambda *args: re.findall(r"^Given in scenarios of other slices: (.*)\.$", cli("show", *args), re.M)
    assert rests(b, "Reject the order") == ["OrderRejectedEvent in Accept the order"] and rests(b, "See my orders") == []
    order, stored = M.parse(ORDER), "OrderPlacedEvent"
    found = re.fullmatch(r"OrderPlacedEvent in (.*)", rests(b, "Place an order")[0])[1].replace(" and ", ", ").split(", ")
    known = {l for l in cli("show", b, stored).splitlines() if l.startswith("given in specs of: ")}.pop()
    assert found == [n for n in M.uniq(s["slice"] for s in order["specs"]) if f" {n} (" in known and n != "See my orders"] and len(found) == 6      # the slice of a view that reads it stands under Used by
    assert rests(b, "Open a restaurant") == ["RestaurantCreatedEvent in Take the menu off, Put the menu back on, Change the menu and Take an order"] and "RestaurantCreatedEvent in " not in cli("show", b, "Take an order")
    assert not rests(b, "RestaurantCreatedEvent") and "Given in scenarios" not in M.show(order, "Reject the order")      # it says so itself, and the page's copy has only the slice
    d = folder()
    (d / "a.md").write_text("# Till\n- events: Till\n## Sell\n### Take money\n- command Take money\n  - event Money taken\n  - event Till opened\n- spec Not twice\n  - given Money taken\n  - when Take money\n  - then refused: it is paid\n### Close\n- command Close\n  - event Till closed\n- spec Not today\n  - given Till opened\n  - when Close\n  - then refused: it was opened today\n")
    (d / "b.md").write_text("# Books\n- events: Books\n- outside: Till\n## Keep\n### See the money\n- event Money taken (Till)\n- view Money\n  - from Money taken\n### Close the year\n- command Close the year\n  - event Year closed\n- spec Too early\n  - given Money taken\n  - when Close the year\n  - then refused: there is more to come\n")
    cli("page", d / "p", d / "a.md", d / "b.md")
    assert rests(d / "p", "Take money") == ["Money taken in Close the year (Books); Till opened in Close"]      # in another domain that takes it in, too
    (d / "p" / "b.md").write_text((d / "p" / "b.md").read_text().replace("- event Money taken (Till)\n", "").replace("  - from Money taken\n", ""))
    assert rests(d / "p", "Take money") == ["Till opened in Close"]     # one that only has that name is another event


def test_where_fields_come_from():
    t = M.Trail(M.parse(M.write(ODD)))
    assert t.of("Ticket opened (by mail)", "from") == "Open ticket.from"
    assert t.of("Ticket opened (by mail)", "opened_by") == "signed-in user"
    assert t.of("Ticket opened (by mail)", "ticket_id") == "starts here"
    m = M.parse("# R\n- events: E\n## W\n### S\n- command Pay {order: o-1}\n  - event Paid {order: o-1, at: 09:00, who: ann \u2190 ?, bank: b-1 \u2190 Payed.bank}\n")
    t = M.Trail(m)
    d = folder() / "r.md"
    d.write_text(M.write(m))
    assert cli("fields", d, "order").splitlines() == ["- Pay.order: o-1 \u2190 not traced \u2192 Paid.order", "- Paid.order: o-1 \u2190 Pay.order"], cli("fields", d, "order")
    d.write_text("# R\n- people: A\n- events: E\n## W\n### S\n- command Pay {order: o-1}\n  - screen Till (A): order [Pay]\n  - event Paid {order: o-1}\n### V\n- view Sums {order: o-1, sum: 7}\n  - from Paid\n  - screen Sums (A): order, sum\n")
    said = cli("fields", d)
    assert "Only guessed (1): no example shows where the view has it from. Write it down, as `field: value \u2190 source`:\n- Sums.sum: worked out from Paid\n" in said and "Every field" not in said, said
    d.write_text(d.read_text().replace("sum: 7", "sum: 7 \u2190 all that was paid"))
    assert "Every field has a source.\n" in cli("fields", d), cli("fields", d)
    assert t.of("Paid", "order") == "Pay.order" and t.of("Paid", "at").startswith("? Pay doesn") and t.of("Paid", "who").startswith("? Nobody") and "Payed.bank" in t.of("Paid", "bank")


TILL_ROLL = """# Till
- people: Clerk
- events: Till
## Sell something
- status: 7 Elaborate Scenarios
### Sell it [done]
- command Sell {price: 5}
  - screen Till (Clerk): price [Sell]
  - event Sold {price: 5}
- spec A clerk sells something
  - when Sell
  - then Sold
### See the sales [done]
- view Sales {price: 5}
  - from Sold
  - screen Sales (Clerk): price
- spec A sale is listed
  - given Sold
  - then Sales
"""


def test_fields_look_at_screens_too():
    """By the method, what a screen shows comes from a view, and what somebody types in goes into the command. A field on a screen that nothing there has was nobody's business before."""
    f = folder() / "till.md"
    def said(*swaps, ask=()):
        text = TILL_ROLL
        for a, b in swaps:
            assert a in text, a
            text = text.replace(a, b)
        f.write_text(text)
        return cli("fields", f, *ask)
    assert said() == "3 fields on 3 elements, and 2 fields on 2 screens.\nEvery field has a source.\n"
    out = said(("(Clerk): price", "(Clerk): price, shoe_size"))
    assert out == "3 fields on 3 elements, and 4 fields on 2 screens.\nOn a screen, and like no field of what it shows or sends there (2). Some may only have another name. What is missing belongs in the view or the command, or in a question " \
                  "under it:\n- Till: shoe_size (Sell it)\n- Sales: shoe_size (See the sales)\nEvery other field has a source.\n", out
    assert said(("(Clerk): price", "(Clerk): price, shoe_size"), ask=["shoe size"]) == "- shoe_size on Till (Sell it): like no field of what it shows or sends there\n- shoe_size on Sales (See the sales): like no field of what it shows or sends there\n"
    out = said(("{price: 5}\n  - screen Till", "{price: 5, at: 09:00}\n  - screen Till"), ("event Sold {price: 5}", "event Sold {price: 5, sale: s-1}"))
    assert "Every field" not in out and "Values that start inside the system (1): fine for an id or a time, otherwise a source is missing\n- Sold.sale by Sell\nEvery other field has a source.\n" in out      # a source may be missing there
    out = said(("- view Sales {price: 5}", "- view Sales"))
    assert out == "2 fields on 2 elements, and 2 fields on 2 screens.\nNot compared: 1 field on 1 screen. 'Sales' has no fields here yet.\nEvery other field has a source.\n", out
    f.write_text(SKETCH)
    assert cli("fields", f) == "0 fields on 0 elements, and 2 fields on 1 screen.\nNot compared: 2 fields on 1 screen. No view or command stands there yet.\n"
    f.write_text("# R\n- events: E\n## W\n- event E\n")
    assert cli("fields", f) == "No fields yet.\n"


def test_fields_answer_for_a_screen_a_slice_and_any_spelling():
    """These said "no fields yet", or that nothing is called so."""
    order, restaurant = SAMPLE[:2]
    assert cli("fields", order, "Orders").splitlines() == ["Orders", "- menus (Place an order): like no field of what it shows or sends there", "- line items (Place an order): PlaceOrderCommand.lineItems",
        "- delivery address (Place an order): PlaceOrderCommand.deliveryAddress", "- my orders and their state (See my orders): can't be compared, 'OrderModel' has no fields here yet"]
    assert [l for l in cli("fields", order, "Accept the order").splitlines() if not l.startswith("- ")] == ["AcceptOrderCommand", "OrderAcceptedEvent"]
    assert [l for l in cli("fields", order, "Place an order").splitlines() if not l.startswith("- ")] == ["PlaceOrderCommand", "OrderPlacedEvent", "Orders"] and "my orders" not in cli("fields", order, "Place an order")
    every = cli("fields", restaurant, "menu_items")
    assert "- RestaurantModel.menuItems: " in every and "- menu items on Menus (See the menus): MenuModel.menuItems\n" in every and every == cli("fields", restaurant, "menuItems")
    both = cli("fields", order, "delivery address")                    # a screen says it for people, and that leads to the field in the code
    assert both == cli("fields", order, "deliveryAddress") and "- PlaceOrderCommand.deliveryAddress: " in both and both.endswith("- delivery address on Orders (Place an order): PlaceOrderCommand.deliveryAddress\n")
    assert cli("fields", restaurant, "MenuModel.menuItems").count("\n") == 1 and cli("fields", order, "Place the restaurant order") == "Place the restaurant order\nno fields yet\n"
    assert cli("fields", order, "A placed order is accepted") == "A placed order is accepted\na spec has no fields of its own; `show` tells what is in it\n"
    assert cli("fields", order, "OrderPlacedEvent", "Orders") == cli("fields", order, "OrderPlacedEvent") + "\n" + cli("fields", order, "Orders")      # each of several names
    assert cli("fields", *SAMPLE[:2], "restaurantId").count("# ") == 2 and cli("fields", *SAMPLE).startswith("Order: 26 fields on 14 elements, and 5 fields on 2 screens.\n") and "\n\nCourier: 32 fields on 12 elements, " in cli("fields", *SAMPLE)


def test_every_field_has_a_source_only_where_that_is_so():
    """The trail puts down what feeds a view, or what sends a command, when no example shows more. That is no source where nothing feeds it, nothing records what does, or what sends it doesn't have the field."""
    f = folder() / "t.md"
    def said(slices, name=None, step="7 Elaborate Scenarios", head="- people: Clerk\n- events: Till\n- outside: Shop\n"):
        f.write_text(f"# Till\n{head}## Work\n- status: {step}\n{slices}")
        return cli("fields", f, *([name] if name else [])).splitlines()
    paint, see = "### Paint\n- command Paint {{tone: red{}}}\n  - {}\n  - event Painted {{tone: red{}}}\n".format, lambda fed: f"### See\n- view Wall {{colour: blue}}\n{fed}  - screen Shop (Clerk): colour\n"
    shop, last = "screen Shop (Clerk): tone [Paint]", "Every field has a source."
    assert said(paint("", shop, "")) == ["2 fields on 2 elements, and 1 field on 1 screen.", last]
    loose, hint = see(""), "Not shown by the examples (1); write where they come from as `field: value \u2190 source`:"
    assert said(loose) == ["1 field on 1 element, and 1 field on 1 screen.", "Untraced field (1):", "- Wall.colour: nothing feeds it.", "Every other field has a source."] and said(loose, "Wall") == ["Wall", "- colour: blue \u2190 ? nothing feeds it"]
    lost = see("  - from Painted\n")
    assert "- Wall.colour: nothing records 'Painted', which feeds it." in said(lost) and last not in said(lost) and said(lost, "Wall")[1] == "- colour: blue \u2190 ? nothing records 'Painted', which feeds it"
    for step in ("4 Identify Inputs", "7 Elaborate Scenarios"):       # the gate waits for the step, and what is so doesn't
        out = said(paint("", shop, "") + lost, step=step)
        assert out[1:3] == ["Only guessed (1): no example shows where the view has it from. Write it down, as `field: value \u2190 source`:", "- Wall.colour: worked out from Painted"] and last not in out, step
    out = said(paint(", size: 5", shop, ", size: 5"))
    assert out[1:] == [hint, "- Paint.size: not on 'Shop'", "Every other field has a source."] and said(paint(", size: 5", shop, ", size: 5"), "Paint")[1:] == ["- tone: red \u2190 Shop \u2192 Painted.tone", "- size: 5 \u2190 ? not on 'Shop' \u2192 Painted.size"]
    todo = "### Paint\n- event Asked (Shop) {tone: red}\n- view To paint {tone: red}\n  - from Asked\n" + paint(", size: 5", "processor Painter reads To paint", ", size: 5").split("\n", 1)[1]
    assert said(todo)[1:3] == [hint, "- Paint.size: not in 'To paint'"] and said(todo.replace(", size: 5", ""))[-1] == last
    bare = todo.replace(", size: 5", "").replace("view To paint {tone: red}", "view To paint").replace(" {tone: red}\n- view", "\n- view")
    assert said(bare)[1:] == ["Not compared: 1 field of 1 command. 'To paint' has no fields here yet.", "Every other field has a source."] and said(bare, "Paint")[1].startswith("- tone: red \u2190 Painter, but 'To paint' has no fields here yet")
    assert said(paint(", size: 5", "caller Shop: POST /paint", ", size: 5"))[-1] == last      # a caller sends what it likes
    said(paint(", size: 5", shop, ", size: 5"))
    assert "1 field without a known source (`fields`)" in cli("check", f)


def test_an_element_comes_before_a_slice_of_its_name():
    f = folder() / "till.md"
    f.write_text("# Till\n- people: Clerk\n- events: Till\n## Refund\n- status: 5 Identify Outputs\n### Refund\n- command Pay back {sum: 5}\n  - screen Till (Clerk): sum [Back]\n  - event Paid back {sum: 5}\n### See\n- view Refund {total: 5}\n  - from Paid back\n  - screen Till (Clerk): total\n")
    assert cli("fields", f, "Refund") == "Refund\n- total: 5 \u2190 Paid back.sum\n" and cli("show", f, "Refund").startswith("## Refund\n### Refund\n") and cli("fields", f, "See").startswith("Refund\n- total: 5")


def test_rename_reaches_every_place_and_no_other_name():
    m, n = M.rename(M.parse(ORDER), "OrderPreparedEvent", "Order prepared")
    text, log = M.write(m).split("\n# Log\n")
    assert n > 3 and "RestaurantOrderPreparedEvent" in text and "OrderPreparedEvent" not in text.replace("RestaurantOrderPreparedEvent", "") and log == "- formerly OrderPreparedEvent \u2192 Order prepared\n"
    d = folder() / "o.md"
    d.write_text(ORDER)
    assert "already a name" in cli("rename", d, "OrderPreparedEvent", "OrderPlacedEvent", ok=False) and d.read_text() == ORDER
    title = next(s["title"] for s in M.parse(ORDER)["specs"])
    cli("rename", d, title, "It goes well")                           # a scenario's title too
    assert f"- spec {title}\n" not in d.read_text() and "- spec It goes well\n" in d.read_text() and f"- formerly {title} \u2192 It goes well\n" in d.read_text()
    for old, new in (("Accept the order", "Take it on"), ("Order a meal and have it delivered", "Have a meal"), ("Order (from code)", "Orders (from code)"), ("OrderPlacedEvent.orderId", "number"), ("orderId", "number"), ("Orders", "My orders")):
        d.write_text(ORDER)                                            # how many places: what stands in the text, not how often the model says it
        many = int(cli("rename", d, old, new).split(f"{old} \u2192 {new}: ")[1].split(" place")[0])
        assert many == sum(a != b for a, b in zip(ORDER.splitlines(), d.read_text().split("\n# Log")[0].splitlines())), old


def test_rename_reaches_a_field_wherever_it_is_told():
    """Beside its element, in the specs that say something else of it, and where another field was said to come from it."""
    text = PAYMENTS + "- spec Another\n  - given Transfers to record {ref: o-2}\n  - when Record payment {-ref}\n  - then refused: no ref\n\n" \
        "### Send a receipt [planned]\n- view Receipts to send {ref: o-1, number: 7 \u2190 Order paid.ref}\n  - from Order paid\n"
    one, n = M.rename(M.parse(text), "Order paid.ref", "reference")
    out = M.write(one)
    assert n == 2 and "- event Order paid {reference: o-1}" in out and "number: 7 \u2190 Order paid.reference}" in out and "- command Record payment {ref: o-1}" in out, out
    every, _ = M.rename(M.parse(text), "ref", "reference")
    assert "ref: " not in M.write(every).replace("reference: ", "") and "{-reference}" in M.write(every) and "Order paid.reference" in M.write(every)
    moved, _ = M.rename(M.parse(text), "Order paid", "Payment made")
    assert "number: 7 \u2190 Payment made.ref}" in M.write(moved)
    for old, new, why in (("Order paid.ref", "a ref", "can't be a field's name"), ("Receipts to send.ref", "number", "has a field 'number' already"), ("Order paid.date", "day", "Nothing is called")):
        try:
            assert not M.rename(M.parse(text), old, new), old
        except SystemExit as err:
            assert why in str(err), err


def test_saving_says_what_changed_and_logs_it():
    d = folder()
    (d / "was.md").write_text(ORDER)
    cli("page", d / "board", ROOT / "examples" / "order-demo" / "order.md")
    f = d / "board" / "order.md"
    f.write_text(ORDER.replace("lineItems: 2 \u00d7 Margherita, deliveryAddress: 12 Mill Lane}\n  - screen", "lineItems: 2 \u00d7 Margherita, deliveryAddress: 12 Mill Lane, note: ring twice}\n  - screen", 1)
                 .replace("### Accept the order [done]", "### Accept the order [planned]"))
    out = cli("save", f, "--was", d / "was.md", "--by", "test")
    said = out.split("\n\n")[0].splitlines()
    assert said == ["~ slice Accept the order: done \u2192 planned", "~ fields of PlaceOrderCommand: +note"], said       # not every spec that carries the command
    assert "# Log\n- 20" in f.read_text() and f" test v{M.dotted(M.OURS)}: ~ slice Accept the order" in f.read_text()
    seen = M.held((d / "board" / "index.html").read_text(), "overview")
    assert "\u25cb Accept the order" in seen and "- last change: 20" in seen
    cli("rename", f, "OrderAcceptedEvent", "Order accepted")
    assert "renamed OrderAcceptedEvent \u2192 Order accepted" in cli("check", f, "--was", d / "was.md")
    assert "Nothing changed." in cli("check", f, "--was", f)


PAYMENTS = """# Payments
- project: Shop
- events: Payments
- outside: Bank

## Take a payment

- status: 5 Identify Outputs

### Record a payment [done]
- event Transfer arrived (Bank) {ref: o-1}
- view Transfers to record {ref: o-1}
  - from Transfer arrived
- command Record payment {ref: o-1}
  - processor Record payments reads Transfers to record
  - event Order paid {ref: o-1}
"""
SHOP = """# Shop floor
- project: Shop
- people: Clerk
- events: Shop floor
- outside: Payments

## Hand over an order

- status: 5 Identify Outputs

### See paid orders [planned]
- event Order paid (Payments) {ref: o-1}
- view Paid orders {ref: o-1}
  - from Order paid
  - screen Counter (Clerk): ref
"""


def test_changing_one_domain_needs_no_other_and_loses_none():
    d = folder()
    for name, text in (("payments", PAYMENTS), ("shop-floor", SHOP), ("order", ORDER)):
        (d / f"{name}.md").write_text(text)
    cli("page", d / "board", d / "payments.md", d / "shop-floor.md", d / "order.md")
    mine = d / "mine"                                                  # what an agent gets: the page and the one outline it works on
    mine.mkdir()
    for f in ("index.html", "payments.md"):
        shutil.copy(d / "board" / f, mine / f)
    shutil.copy(mine / "payments.md", mine / "was.md")
    f, html = mine / "payments.md", mine / "index.html"
    was, before = html.read_text(), M.overview_beside(f)
    assert "taken in by another domain: Shop floor" in cli("show", f, "Order paid")
    assert "- Order paid is taken in by another domain: Shop floor" in cli("show", f, "Record a payment")
    f.write_text(f.read_text().replace("[done]", "[in progress]"))
    assert "without a match" not in cli("save", f, "--was", mine / "was.md")
    after = M.overview_beside(f)
    piece = lambda text, name: next(p for p in text.split("\n## [") if p.startswith(name)).strip()
    assert M.PIECE.findall(after) == M.PIECE.findall(before) == ["payments.md", "shop-floor.md", "order.md"]
    assert html.read_text().replace(after, "") == was.replace(before, "")      # the page around it is as it was
    assert piece(after, "Shop floor") == piece(before, "Shop floor") and piece(after, "Order") == piece(before, "Order")
    assert "\u25d0 Record a payment" in piece(after, "Payments") and "Bank \u2192 Payments: 1 in Take a payment (1 \u25d0)" in piece(after, "Payments")
    cli("rename", f, "Order paid", "Payment recorded")
    assert "Shop floor takes in 'Order paid'" in cli("save", f, "--was", mine / "was.md", ok=False)      # what Shop floor takes in is known from the overview alone
    out = cli("save", f, "--was", mine / "was.md", "--open", "Order paid")
    assert "- Event nobody sends: Shop floor takes in 'Order paid', but Payments doesn't record it\n" in out and "Not checked against Shop floor (shop-floor.md isn't beside this file)." in out
    # a copy saved under another name is still the same domain
    shutil.move(f, mine / "working.md")
    cli("save", mine / "working.md", "--was", mine / "was.md", "--open", "Order paid")
    assert M.PIECE.findall(html.read_text()) == ["payments.md", "shop-floor.md", "order.md"]


def test_a_new_domain_joins_the_board_by_itself():
    d = folder()
    (d / "p.md").write_text(PAYMENTS)
    cli("page", d / "board", d / "p.md")
    shutil.copy(d / "p.md", d / "board" / "was.md")
    new = d / "board" / "shop-floor.md"
    new.write_text(SHOP)
    assert "+ domain Shop floor" in cli("save", new, "--by", "test")
    seen = M.overview_beside(new)
    assert M.PIECE.findall(seen) == ["p.md", "shop-floor.md"] and "- Payments \u2192 Shop floor: \u25cb Order paid" in seen
    assert "What was it before?" in cli("save", new, ok=False)          # from then on, a change is told from the copy before it
    (d / "alone").mkdir()
    shutil.copy(d / "p.md", d / "alone" / "p.md")
    assert "What was it before?" in cli("save", d / "alone" / "p.md", ok=False)
    assert "No index.html beside it" in cli("save", d / "alone" / "p.md", "--was", d / "p.md")
    (d / "alone" / "index.html").write_text("<!DOCTYPE html><title>made with 0.34.0</title>")
    assert "from an older version" in cli("save", d / "alone" / "p.md", "--was", d / "p.md")
    assert "a file name of its own" in cli("page", d / "x", d / "p.md", d / "alone" / "p.md", ok=False)


REFUSED = PAYMENTS + "- spec No such order\n  - when Record payment\n  - then Payment refused {ref: o-1}\n"      # an event only a scenario tells
EMPTY = "# Payments\n\n## Take a payment\n"                             # a survey: a workflow with nothing in it yet
ASK = "\n### Ask for the money [planned]\n- view Orders to charge\n  - from Order paid\n  - processor Charge the customer calls Payments\n"
CLOSE = "\n### Close the till [done]\n- command Close the till\n  - screen Counter (Clerk) [Close]\n  - event Till closed\n"
TAKES = PAYMENTS.replace("  - processor Record payments reads Transfers to record\n", "  - caller Shop floor: POST /payments\n")


def loose(*texts):
    """What has no match between these domains, in short."""
    return [(x["rule"], x["names"]) if "names" in x else (x["rule"], x["from"], x["to"], x["what"]) for x in M.loose_ends([M.ends(M.parse(t)) for t in texts])]


def test_the_sample_has_two_ends_without_a_match_and_no_other():
    assert cli("check", *SAMPLE).splitlines() == ["Order: no warnings.", "Restaurant: no warnings.", "Courier: no warnings.",
        "More to know: 17 things to look into (`--observe`: Order 5, Restaurant 7, Courier 5), 7 fields without a known source (`fields`: Order 2, Restaurant 3, Courier 2).", "", "2 ends without a match in the other domain:",
        "- Event nobody sends: Order takes in 'ShipmentExpiredEvent' in slice 'Mark the order as expired', but Courier doesn't record it",
        "- Direct read: Order reads 'MenuModel' straight from Restaurant in slice 'Let Order show the menus', and has no view of its own, fed by events from Restaurant"]
    d = folder()
    cli("page", d / "one.html", *SAMPLE)
    assert cli("check", d / "one.html") == cli("check", *SAMPLE)        # a board in one file is checked the same way
    assert "goes with one domain" in cli("check", *SAMPLE, "--was", SAMPLE[0], ok=False)


def test_an_event_must_be_one_the_other_domain_records():
    assert loose(PAYMENTS, SHOP) == [] == loose(SHOP)                  # alone on a board, Shop floor takes in events of a system nobody has modeled
    typo = SHOP.replace("Order paid", "Order payed")
    assert loose(PAYMENTS, typo) == [("Event nobody sends", "Payments", "Shop floor", "Order payed")]
    d = folder()
    for name, text in (("payments", PAYMENTS), ("typo", typo), ("other", SHOP.replace("Order paid", "Order shipped"))):
        (d / f"{name}.md").write_text(text)
    assert "but Payments doesn't record it. The nearest it has is 'Order paid'\n" in cli("check", d / "payments.md", d / "typo.md")
    assert "'Order shipped' in slice 'See paid orders', but Payments doesn't record it\n" in cli("check", d / "payments.md", d / "other.md")      # no name is near: none is suggested
    assert loose(REFUSED, SHOP.replace("Order paid", "Payment refused")) == []      # an outcome only a scenario tells is recorded too
    assert loose(EMPTY, SHOP) == []                                    # a domain with nothing in it yet isn't asked


def test_a_receiver_knows_no_more_fields_than_the_sender_sends():
    more = lambda text, fields: text.replace("Order paid (Payments) {ref: o-1}", f"Order paid (Payments) {{ref: o-1, {fields}}}").replace("event Order paid {ref: o-1}", f"event Order paid {{ref: o-1, {fields}}}")
    assert loose(PAYMENTS, more(SHOP, "tip: 2")) == [("Field nobody sends", "Payments", "Shop floor", "Order paid.tip")]
    assert loose(more(PAYMENTS, "tip: 2, by: card"), SHOP) == [] == loose(more(PAYMENTS, "tip: 2"), more(SHOP, "tip: 3"))
    assert loose(PAYMENTS + "- spec With a tip\n  - when Record payment\n  - then Order paid {tip: 2}\n", more(SHOP, "tip: 2")) == []       # sent, if only sometimes
    assert loose(PAYMENTS.replace(" {ref: o-1}", ""), SHOP) == []       # a domain with no fields yet isn't asked for them


def test_a_call_has_both_ends():
    assert loose(TAKES, SHOP + ASK) == [] and TAKES != PAYMENTS
    assert loose(PAYMENTS, SHOP + ASK) == [("Call nobody takes", "Shop floor", "Payments", "\u2699 Charge the customer")]
    assert loose(TAKES, SHOP + CLOSE) == [("Call nobody makes", "Shop floor", "Payments", "Record payment")]
    assert loose(TAKES, SHOP) == [] == loose(EMPTY, SHOP + ASK)         # a domain without commands yet isn't asked what it sends, or takes


def test_a_domain_that_reads_anothers_view_is_no_crossing_but_a_system_without_an_outline_is():
    reads = PAYMENTS + "\n### See the payments [done]\n- view Payments made\n  - from Order paid\n  - caller Shop floor: GET /payments\n"
    assert loose(reads, SHOP) == [("Direct read", "Shop floor", "Payments", "Payments made")] and loose(reads, ORDER) == []
    a, b = (M.overview([M.parse(x) for x in y], ["a.md", "b.md"]) for y in ((reads, SHOP), (reads, ORDER)))
    assert "- ! Direct read (Shop floor \u2192 Payments): Payments made\n" in a and "Shop floor calls Payments" not in a
    assert "- Shop floor calls Payments: Payments made\n" in b and "Every end matches." in b


def test_one_system_has_one_name_and_a_part_means_its_domain():
    assert loose(PAYMENTS, SHOP.replace("Payments", "payments")) == [("One system, two names", {"Payments": ["Payments"], "payments": ["Shop floor"]})]
    two = SHOP.replace("- outside: Payments", "- outside: Payments, BANK") + "\n### Hear from the bank\n- event Card blocked (BANK)\n"
    assert loose(PAYMENTS, two) == [("One system, two names", {"Bank": ["Payments"], "BANK": ["Shop floor"]})]
    parts = PAYMENTS.replace("- events: Payments", "- events: Payments, Ledger (from code)").replace("- event Order paid {", "- event Order paid (Ledger (from code)) {")
    assert "Ledger" in M.ends(M.parse(parts))["names"] and loose(parts, SHOP.replace("Payments", "Ledger")) == []
    assert loose(parts, SHOP.replace("Payments", "Ledger").replace("Order paid", "Order lost")) == [("Event nobody sends", "Payments", "Shop floor", "Order lost")]


def test_an_event_only_another_domain_reads_is_not_unread():
    unread = "- No view and no scenario's given reads: "
    assert unread + "RestaurantOrderRejectedEvent" in cli("check", SAMPLE[1], "--observe") and unread not in cli("check", *SAMPLE, "--observe")
    d = folder()
    cli("page", d / "b", *SAMPLE)
    for f in ("order.md", "courier.md"):
        (d / "b" / f).unlink()
    assert unread not in cli("check", d / "b" / "restaurant.md", "--observe")     # the page beside it says who takes the event in


def test_an_overview_starts_with_the_landscape():
    order, restaurant, courier = (M.parse(f.read_text()) for f in SAMPLE)
    text = M.overview([order, restaurant, courier], ["order.md", "restaurant.md", "courier.md"])
    head, land, pieces = M.cut(text)
    assert land == "## Landscape\n3 domains: Order, Restaurant, Courier. No third parties.\n2 ends without a match:\n- ! Event nobody sends (Courier \u2192 Order): ShipmentExpiredEvent\n" \
                   "- ! Direct read (Order \u2192 Restaurant): MenuModel\n\n" and len(pieces) == 3 and M.PIECE.findall(text) == ["order.md", "restaurant.md", "courier.md"]
    assert "- Order calls Courier: \u2699 Create the shipment\n" in pieces[0] and "- Order calls Courier: CreateShipmentCommand\n" in pieces[2]      # both ends of one call
    assert "- Courier \u2192 Order: ShipmentAssignedEvent, ShipmentDeliveredEvent, ShipmentExpiredEvent\n" in pieces[0]
    alone = M.overview([order], ["order.md"])                          # until a domain of that name joins the board, its events are only counted
    assert "\n1 domain: Order. 2 not modeled here: Restaurant, Courier.\n\n" in alone and "- Courier \u2192 Order: 3 in Order a meal and have it delivered\n" in alone
    late = M.parse(ORDER.replace("### Mark the order as delivered [done]", "### Mark the order as delivered [planned]").replace("### Create the shipment [done]", "### Create the shipment [in progress]"))
    lines = M.overview([late, courier], ["order.md", "courier.md"]).splitlines()      # what isn't built yet is marked
    assert "- Courier \u2192 Order: ShipmentAssignedEvent, \u25cb ShipmentDeliveredEvent, ShipmentExpiredEvent" in lines and "- Order calls Courier: \u25d0 \u2699 Create the shipment" in lines
    assert "- Courier \u2192 Order: 3 in Order a meal and have it delivered (1 \u25cb)" in M.overview([late]).splitlines()


def test_saving_checks_both_ends_as_far_as_the_folder_holds_them():
    d = folder()
    cli("page", d / "b", *SAMPLE)
    land = lambda folder: M.cut(M.overview_beside(folder / "x"))[1]
    def save(folder, name, *edits):
        f = folder / name
        shutil.copy(f, folder / "was.md")
        for a, b in edits:
            assert a in f.read_text(), a
            f.write_text(f.read_text().replace(a, b))
        return cli("save", f, "--was", folder / "was.md")
    nobody = "- Event nobody sends: Order takes in 'ShipmentExpiredEvent' in slice 'Mark the order as expired', but Courier doesn't record it"
    out = save(d / "b", "order.md", ("an empty basket", "nothing in it"))
    assert nobody in out and "Direct read" in out and "Not checked" not in out     # the whole board is here
    part = d / "part"                                                   # one outline and the page: the rest is what the overview tells
    part.mkdir()
    for f in ("index.html", "order.md"):
        shutil.copy(d / "b" / f, part / f)
    before = land(part)
    out = save(part, "order.md", ("nothing in it", "an empty basket"))
    assert "Not checked against Restaurant (restaurant.md isn't beside this file), Courier (courier.md isn't beside this file)." in out and land(part) == before
    out = save(part, "order.md", ("- event ShipmentDeliveredEvent (Courier)", "- event ShipmentArrivedEvent (Courier)"), ("from ShipmentDeliveredEvent", "from ShipmentArrivedEvent"))
    assert "Every end matches" not in out and land(part) == before.replace("\n\n", "\n- Not checked: Order with Courier\n\n")      # nobody can tell, and the overview says so
    shutil.copy(d / "b" / "courier.md", part)
    out = save(part, "order.md", ("an empty basket", "nothing in it"))
    assert "'ShipmentArrivedEvent' in slice 'Mark the order as delivered', but Courier doesn't record it" in out and nobody in out
    assert "(Courier \u2192 Order): ShipmentArrivedEvent, ShipmentExpiredEvent\n" in land(part) and "Not checked" not in land(part)
    (part / "courier.md").unlink()
    save(part, "order.md", ("- event ShipmentArrivedEvent (Courier)", "- event ShipmentDeliveredEvent (Courier)"), ("from ShipmentArrivedEvent", "from ShipmentDeliveredEvent"))
    assert "(Courier \u2192 Order): ShipmentExpiredEvent\n" in land(part)      # what this domain no longer names is settled, whoever is away
    (part / "restaurant.md").write_text("no outline")
    assert "Restaurant (restaurant.md can't be read)" in save(part, "order.md", ("nothing in it", "an empty basket"))


def test_a_page_nobody_checked_does_not_claim_that_every_end_matches():
    d = folder()
    cli("page", d / "b", *SAMPLE)
    html = d / "b" / "index.html"
    seen = M.overview_beside(html)
    html.write_text(M.tell(html.read_text(), seen.replace(M.cut(seen)[1], "")))    # as 0.35.0 wrote it
    for f in ("order.md", "courier.md"):
        (d / "b" / f).unlink()
    f = d / "b" / "restaurant.md"
    shutil.copy(f, d / "was.md")
    f.write_text(f.read_text().replace("close a restaurant?", "close one?"))
    cli("save", f, "--was", d / "was.md")
    seen = M.overview_beside(f)
    assert "- Not checked: Order with Restaurant, Order with Courier\n" in seen and "Every end matches" not in seen and M.PIECE.findall(seen) == ["order.md", "restaurant.md", "courier.md"]


def test_a_slice_names_the_other_end_of_a_call():
    d = folder()
    cli("page", d / "b", *SAMPLE)
    (d / "part").mkdir()
    for f in ("index.html", "order.md", "courier.md"):
        shutil.copy(d / "b" / f, d / "part")
    for here in (d / "b", d / "part"):                                 # from the outlines beside it, or from what the page tells
        assert "- \u2699 Place the restaurant order is taken by another domain: Restaurant, with PlaceRestaurantOrderCommand\n" in cli("show", here / "order.md", "Place the restaurant order")
        assert "\ncalled by another domain: Order, \u2699 Create the shipment\n" in cli("show", here / "courier.md", "CreateShipmentCommand")
        assert "- ShipmentAssignedEvent is taken in by another domain: Order\n" in cli("show", here / "courier.md", "Assign the shipment")
    assert "another domain" not in cli("show", d / "b" / "restaurant.md", "MenuModel")      # read straight, not called


def test_a_system_that_joins_the_board_becomes_a_domain():
    d = folder()
    (d / "shop.md").write_text(SHOP)
    (d / "order.md").write_text(ORDER)
    for here in ("alone", "beside"):
        cli("page", d / here, d / "shop.md", d / "order.md")
        assert "\n2 domains: Shop floor, Order. 3 not modeled here: Payments, Restaurant, Courier.\nEvery end matches.\n" in M.overview_beside(d / here / "x")
        assert "- Payments \u2192 Shop floor: 1 in Hand over an order (1 \u25cb)\n" in M.overview_beside(d / here / "x")
        (d / here / "payments.md").write_text(PAYMENTS.replace("Order paid", "Bill paid"))
    (d / "alone" / "shop.md").unlink()
    out, seen = cli("save", d / "alone" / "payments.md"), M.overview_beside(d / "alone" / "x")
    assert "Not checked against Shop floor (shop.md isn't beside this file)." in out and "without a match" not in out      # a count names no event
    assert "- Not checked: Shop floor with Payments\n" in seen and "\n3 domains: Shop floor, Order, Payments. 3 not modeled here: Restaurant, Courier, Bank.\n" in seen
    out, seen = cli("save", d / "beside" / "payments.md"), M.overview_beside(d / "beside" / "x")
    assert "- Event nobody sends: Shop floor takes in 'Order paid' in slice 'See paid orders', but Payments doesn't record it" in out
    assert "- Payments \u2192 Shop floor: \u25cb Order paid\n" in seen and "- ! Event nobody sends (Payments \u2192 Shop floor): Order paid\n" in seen and "- Courier \u2192 Order: 3 in " in seen


def test_only_an_outline_makes_a_third_party():
    """The board guesses nothing: a name that no outline explains is *not modeled here*, whoever runs the system."""
    land = lambda *texts: M.cut(M.overview([M.parse(t) for t in texts], [f"{i}.md" for i in range(len(texts))]))[1].splitlines()[1]
    also = SHOP.replace("- outside: Payments", "- outside: Payments, Bank, Mail room") + "\n### Hear from the bank\n- event Card blocked (Bank)\n\n### Get the post\n- event Post arrived (Mail room)\n"
    assert land(PAYMENTS, SHOP) == "2 domains: Payments, Shop floor. 1 not modeled here: Bank."
    assert land(THEIRS, SHOP) == "2 domains: Payments, Shop floor. 1 third party: Bank."
    assert land(THEIRS, also) == "2 domains: Payments, Shop floor. 1 third party: Bank. 1 not modeled here: Mail room."      # one outline that says it is enough for the board
    assert land(PAYMENTS, SHOP.replace("- outside:", "- third parties:")) == land(PAYMENTS, SHOP)      # what has an outline here is a domain, whatever another calls it
    assert land(PAYMENTS.replace("- outside: Bank", "- third parties: Bank, Post office")) == "1 domain: Payments. 1 third party: Bank."      # nothing crosses to the other one


def test_a_field_keeps_no_old_name_in_a_scenario():
    """Put together from two edits, a card can have a field's new name and a scenario of it still the old one."""
    text = """# Shop

- events: Shop

## Sell something

- status: 7 Elaborate Scenarios

### Sell it [planned]
- command Sell {sale_id: s-1}
  - screen Till: sale [Sell]
  - event Sold {sale_id: s-1}
- spec Twice
  - given Sold {sale: s-2}
  - when Sell
  - then Sold
"""
    m, n = M.rename(M.parse(text), "sale", "sale_id")
    assert n == 1 and "given Sold {sale_id: s-2}" in M.write(m)
    m, n = M.rename(M.parse(text), "Sold.sale", "sale_id")
    assert n == 1 and "given Sold {sale_id: s-2}" in M.write(m)
    both = M.parse(text.replace("command Sell {sale_id: s-1}", "command Sell {sale_id: s-1, sale: s-1}"))
    try:
        M.rename(both, "sale", "sale_id")
        raise AssertionError("two fields became one")
    except SystemExit as stop:
        assert "'Sell' has a field 'sale_id' already" in str(stop)


def test_a_third_party_is_named_once_and_has_a_lane():
    m = M.parse(THEIRS)
    assert m["lanes"]["external"] == ["Bank"] == m["lanes"]["third"] and M.check(m)[0] == []
    assert M.write(m) == M.write(M.parse(PAYMENTS)).replace("- outside: Bank\n", "- third parties: Bank\n")
    twice = M.parse(THEIRS.replace("- third parties: Bank\n", "- third parties: Bank, Post, Bank\n- outside: Post, Till, Bank\n"))      # in both lines, and in any order
    assert twice["lanes"]["external"] == ["Till", "Bank", "Post"] and "- outside: Till\n- third parties: Bank, Post\n" in M.write(twice) and M.parse(M.write(twice)) == twice
    renamed = M.write(M.rename(m, "Bank", "Giro bank")[0])
    assert "- third parties: Giro bank\n" in renamed and "- event Transfer arrived (Giro bank)" in renamed
    assert M.changes(M.parse(PAYMENTS), m) == ["~ outside: - Bank", "~ third parties: + Bank"]
    now = SHOP.replace("(Clerk): ref", "(Clerk): number, total [Hand over]")
    assert M.changes(M.parse(SHOP), M.parse(now)) == ["~ slice See paid orders: Counter: - ref, + number, + total, + [Hand over]"]
    more = M.parse(PAYMENTS.replace("- events: ", "- people: Auditor\n- events: ", 1))
    assert M.changes(M.parse(PAYMENTS), more) == ["~ people: + Auditor"]
    assert M.brief(m).splitlines()[1] == "Third parties: Bank" and "Third parties" not in M.brief(M.parse(PAYMENTS))


def test_a_save_keeps_what_the_others_say_of_a_system():
    d = folder()
    (d / "payments.md").write_text(THEIRS)
    (d / "shop.md").write_text(SHOP)
    assert "Not modeled here" not in cli("page", d / "b", d / "payments.md", d / "shop.md")
    land = lambda: M.cut(M.overview_beside(d / "b" / "x"))[1]
    (d / "b" / "payments.md").unlink()                                 # what it says of the bank is in the overview
    (d / "b" / "shop.md").write_text(SHOP.replace("[planned]", "[done]"))
    cli("save", d / "b" / "shop.md", "--was", d / "shop.md")
    assert "\n2 domains: Payments, Shop floor. 1 third party: Bank.\n" in land() and "\n- third parties: Bank\n" in M.overview_beside(d / "b" / "x")
    (d / "b" / "payments.md").write_text(PAYMENTS)
    cli("save", d / "b" / "payments.md", "--was", d / "payments.md")
    assert "\n2 domains: Payments, Shop floor. 1 not modeled here: Bank.\n" in land() and "- third parties:" not in M.overview_beside(d / "b" / "x")      # and goes when nobody says it any more


def test_making_a_page_lists_what_nobody_has_explained():
    d = folder()
    for name, text in (("payments", PAYMENTS), ("theirs", THEIRS), ("stock", STOCK)):
        (d / f"{name}.md").write_text(text)
    assert "\nNot modeled here: Bank, Scanner. " in cli("page", d / "a", d / "payments.md", d / "stock.md")
    assert "\nNot modeled here: Scanner. " in cli("page", d / "b", d / "theirs.md", d / "stock.md")
    assert "Not modeled here" not in cli("page", d / "c", d / "theirs.md")


def test_an_older_page_is_not_given_a_line_it_cannot_read():
    d = folder()
    for name, text in (("payments", PAYMENTS), ("shop", SHOP)):
        (d / f"{name}.md").write_text(text)
    cli("page", d / "b", d / "payments.md", d / "shop.md")
    stamped(d / "b", made="0.45.0")                                    # the last one that can't
    f, warning = d / "b" / "payments.md", "Don't publish this outline without the newer page"
    f.write_text(f.read_text().replace("### Record a payment [done]", "### Record a payment [planned]"))
    assert warning not in cli("save", f, "--was", d / "payments.md")      # nothing in it that the older page doesn't know
    shutil.copy(f, d / "payments.md")
    f.write_text(f.read_text().replace("- outside: Bank\n", "- third parties: Bank\n"))
    assert warning in cli("save", f, "--was", d / "payments.md")
    stamped(d / "b", wrote=None)
    cli("page", d / "b", f, d / "shop.md")
    shutil.copy(f, d / "payments.md")
    f.write_text(f.read_text().replace("### Record a payment [planned]", "### Record a payment [done]"))
    assert warning not in cli("save", f, "--was", d / "payments.md")


def test_who_calls_without_a_screen_is_a_person_and_no_system():
    e, flow = M.ends(M.parse(STOCK)), "Keep the shelves full"
    assert e["people"] == {"Packer": [("Fill a shelf", "Fill a shelf", flow, "")],
        "Operator": [("Count a shelf", "Count a shelf", flow, ""), ("Count a shelf", "Count it again", flow, "\u25cb "), ("Counts", "See the counts", flow, "\u25cb "), ("Empty a shelf", "Empty a shelf", flow, "")]}      # the Auditor does nothing here yet
    assert drawn(STOCK) == {("call", "Scanner", "Stock"): (1, 0, 0)} and M.strangers([e]) == ([], ["Scanner"])
    seen = M.overview([M.parse(STOCK), M.parse(PAYMENTS)], ["stock.md", "payments.md"])
    assert "\n- people: Packer, Operator\n" in seen and "- Scanner calls Stock: Take a scan\n" in seen and "Operator calls" not in seen
    system = STOCK.replace("- people: Packer, Operator, Auditor", "- people: Packer, Auditor")      # until the outline says that it is a person
    assert drawn(system)[("call", "Operator", "Stock")] == (3, 1, 0) and M.strangers([M.ends(M.parse(system))]) == ([], ["Operator", "Scanner"])
    d = folder() / "stock.md"
    d.write_text(STOCK)
    assert cli("find", d, "caller Operator").startswith("3 lines")
    if not shutil.which("node"):
        return print("     (no node here: the page's lanes weren't checked)")
    (lanes,), = on_the_page("say(read(data).map(r => r.g.lanes));", [STOCK])
    assert lanes == ["Night run", "Scanner", "Packer", "Operator", "Commands and views", "Stock"]      # with the people, in their order; and a system that only calls has one lane


TWO_LANES = """# Provider
- people: Courier, Admin
- system: Provider
- events: Provider, Courier
- outside: GitHub, Admin

## Follow a repository

- status: 5 Identify Outputs

### Take a push [done]
- command Take a push
  - caller GitHub: POST /webhooks
  - event Push taken

### Hear of a rename [done]
- event Repository renamed (GitHub)
- view Renames to take over
  - from Repository renamed
- command Rename repository
  - processor Rename it reads Renames to take over
  - event Name changed

### Hand it over [done]
- command Hand over
  - screen Handover (Courier) [Hand over]
  - event Handed over (Courier)

### See the state [done]
- view State
  - from Push taken
  - screen Repositories (Admin): state

### Pass it on [done]
- command Pass on
  - caller GitHub: POST /pass
  - event Passed on
- event Pass seen (GitHub)
- command Close
  - processor Close it
  - event Closed
"""                                                                    # names that have a lane above and one below: a system that calls and sends events, a person called like a part of ours, and our own system


BUILT = SHOP.replace("[planned]", "[done]")
AGAIN = BUILT + "".join(f"\n### {name} [planned]\n- event Order paid (Payments)\n- view {view}\n  - from Order paid\n" for name, view in (("See them again", "Paid today"), ("See paid orders", "Paid orders")))      # one event taken in three times
READS = PAYMENTS + "\n### See the payments [done]\n- view Payments made\n  - from Order paid\n  - caller Shop floor: GET /payments\n"
ASKED = SHOP + ASK.replace("[planned]", "[done]")
WAITS = SHOP.split("- view Paid orders")[0]                            # the event is there, and nothing reads it yet
HANDS = BUILT + "\n### Hand it over [done]\n- command Hand over\n  - screen Counter (Clerk)\n  - event Order handed over\n"      # on the screen that shows it, the clerk decides what comes next
TILL = PAYMENTS.replace("# Payments", "# Till").replace("- events: Payments", "- events: Till")
BOTH = BUILT.replace("- outside: Payments", "- outside: Payments, Till") + "\n### See what the till took [done]\n- event Order paid (Till)\n- view Paid at the till\n  - from Order paid\n"      # one name for the events of two domains
BANK = "\n### Hear about a chargeback [done]\n- command Open a chargeback\n  - caller Bank: POST /chargebacks\n  - event Chargeback opened\n"      # an outside system calls too
THEIRS = PAYMENTS.replace("- outside: Bank\n", "- third parties: Bank\n")      # somebody else runs the bank
APART = PAYMENTS.replace("### Record a payment [done]\n", "### Hear of transfers [done]\n").replace("- command Record payment", "\n### Record a payment [done]\n- command Record payment")      # the to-do list has a slice of its own
STOCK = """# Stock
- project: Shop
- people: Packer, Operator, Auditor
- events: Stock
- outside: Scanner

## Keep the shelves full

- status: 5 Identify Outputs

### Count a shelf [done]
- command Count a shelf {shelf: s-1}
  - caller Operator: POST /counts
  - event Shelf counted {shelf: s-1}

### Count it again [planned]
- command Count a shelf
  - caller Operator: POST /counts
  - event Shelf counted

### See the counts [planned]
- view Counts {shelf: s-1}
  - from Shelf counted
  - caller Operator: GET /counts

### Fill a shelf [done]
- command Fill a shelf {shelf: s-1}
  - caller Handheld (Packer): fill
  - event Shelf filled {shelf: s-1}

### Empty a shelf [done]
- command Empty a shelf {shelf: s-1}
  - caller "Operator" (Night run): script
  - event Shelf emptied {shelf: s-1}

### Take a scan [done]
- command Take a scan {shelf: s-1}
  - caller Scanner: POST /scans
  - event Shelf scanned {shelf: s-1}
"""                                                                    # two people who work without a screen, one by name, once from another lane, and one with a device in their own lane; and a system that calls
DESK = """# Desk
- people: Agent, Lead (night), Auditor
- system: Desk (system)
- events: Desk
## Close
### See tickets [done]
- view Tickets
  - from Ticket closed
  - screen Inbox (Agent): subject
### Close a ticket [planned]
- command Close ticket
  - screen Inbox (Lead (night))
  - event Ticket closed
### Look into a ticket [in progress]
- view Old tickets
  - from Ticket closed
  - screen ??? Who looks at closed tickets? (Lead (night))
### Clean up [done]
- command Clean up
  - screen Console (Desk (system)) [Clean]
  - event Tickets gone
"""                                                                    # two people with a page of the same name, one without a screen, and a screen that is the system's own
SKETCH = """# Sketch
- people: Agent
- events: Sketch
## Begin
- screen Start (Agent) [Go]
  - event Begun
- screen Start (Agent): begun
## Go on
- screen Start (Agent): going on
"""                                                                    # at the Story Board: no slices yet
TWICE = ASKED + ASK + ASK.replace("Ask for the money", "Ask once more").replace("Charge the customer", "Remind the customer")      # two that call, one of them again later in the story
AGAIN_ASKED = ASKED + ASK.replace("Ask for the money", "Ask once more")      # one \u2699 that calls in two slices
GIVES = TAKES + "\n### Give it back [planned]\n- command Refund\n  - caller Shop floor: POST /refunds\n  - event Order refunded\n"      # and two commands to call


def drawn(*texts):
    """The Landscape's arrows between these domains, in short: {(kind, from, to): (how many, how many of them planned, how many without a match)}."""
    return {(a["kind"], a["from"], a["to"]): (len(a["items"]), sum(i["planned"] for i in a["items"]), sum(bool(i["off"]) for i in a["items"])) for a in M.arrows([M.ends(M.parse(t)) for t in texts])}


def test_the_sample_is_four_arrows_around_order():
    assert drawn(*(f.read_text() for f in SAMPLE)) == {("call", "Order", "Restaurant"): (1, 0, 0), ("event", "Restaurant", "Order"): (3, 0, 0), ("call", "Order", "Courier"): (1, 0, 0), ("event", "Courier", "Order"): (3, 0, 1)}


def test_an_arrow_is_planned_until_both_ends_are_built():
    paid, built = ("event", "Payments", "Shop floor"), BUILT
    assert drawn(PAYMENTS, built)[paid] == (1, 0, 0) and drawn(PAYMENTS, SHOP)[paid] == (1, 1, 0) == drawn(PAYMENTS.replace("[done]", "[in progress]"), built)[paid]
    assert drawn(built)[paid] == (1, 0, 0) and drawn(SHOP)[paid] == (1, 1, 0)      # of a system without an outline, only our end counts
    assert drawn(PAYMENTS, AGAIN)[paid] == (1, 0, 0)                   # one event, however often it is taken in; built once is built
    assert [p[1:] for p in M.arrows([M.ends(M.parse(x)) for x in (PAYMENTS, AGAIN)])[-1]["items"][0]["to"]] == [("See paid orders", "Hand over an order", ""), ("See them again", "Hand over an order", "\u25cb ")]
    lost = built.replace("Order paid", "Order lost")
    assert drawn(PAYMENTS, lost)[paid] == (1, 0, 1) and drawn(PAYMENTS, lost.replace("[done]", "[planned]"))[paid] == (1, 1, 1)      # without a match, the end we know counts
    assert drawn(REFUSED.replace("[done]", "[planned]"), built.replace("Order paid", "Payment refused"))[paid] == (1, 1, 0)      # an outcome only a scenario tells is built with its slice


def test_a_slice_with_only_an_outside_event_keeps_its_status():
    """The event has a place in the story, and nothing reads it yet."""
    for word, late in (("planned", 1), ("in progress", 1), ("done", 0)):
        text = WAITS.replace("[planned]", f"[{word}]")
        assert f"### See paid orders [{word}]\n- event Order paid (Payments) {{ref: o-1}}\n" in M.write(M.parse(text)), word
        assert drawn(PAYMENTS, text)[("event", "Payments", "Shop floor")] == (1, late, 0) == drawn(text)[("event", "Payments", "Shop floor")]
    d = folder()
    for name, text in (("shop-floor", WAITS), ("was", WAITS.replace("Hand over an order", "Hand over"))):
        (d / f"{name}.md").write_text(text)
    cli("save", d / "shop-floor.md", "--was", d / "was.md")
    assert "### See paid orders [planned]\n" in (d / "shop-floor.md").read_text() and "\u25cb See paid orders" in cli("brief", d / "shop-floor.md")


def test_a_call_is_counted_at_the_end_that_names_more():
    call, two = ("call", "Shop floor", "Payments"), GIVES
    slices = lambda *texts: [(i["what"], [p[1] for p in i["from"]], [p[1] for p in i["to"]]) for a in M.arrows([M.ends(M.parse(x)) for x in texts]) if (a["kind"], a["from"], a["to"]) == call for i in a["items"]]
    assert drawn(TAKES, ASKED)[call] == (1, 0, 0) and drawn(two, ASKED)[call] == (2, 1, 0) == drawn(TAKES, TWICE)[call]
    assert slices(TAKES, TWICE) == [("\u2699 Charge the customer", ["Ask for the money"], ["Record a payment"]), ("\u2699 Remind the customer", ["Ask once more"], ["Record a payment"])]
    assert slices(two, ASKED) == [("Record payment", ["Ask for the money"], ["Record a payment"]), ("Refund", ["Ask for the money"], ["Give it back"])]
    assert drawn(PAYMENTS, ASKED)[call] == (1, 0, 1) == drawn(TAKES, SHOP + CLOSE)[call]      # nobody takes it, nobody makes it
    assert drawn(ASKED)[call] == (1, 0, 0)                             # to a system without an outline
    assert call not in drawn(READS, SHOP) and drawn(READS)[call] == (1, 0, 0)      # another domain that reads a view is no arrow, a system without an outline is
    assert slices(READS, ASKED) == [("Payments made", ["Ask for the money"], ["See the payments"])]      # unless its outline says that it calls
    assert drawn(TAKES.replace("- events: Payments", "- events: Till"), ASKED.replace("calls Payments", "calls Till"))[call] == (1, 0, 0)      # a part's name means its domain


def test_which_of_several_calls_goes_with_which_command_is_left_open():
    """No outline says it. So an arrow says at which end nobody knows, and `show` that nobody does. Where one end has only one, there is nothing to tell apart."""
    def told(*texts):
        read = [M.parse(t) for t in texts]
        board = [M.ends(m) for m in read]
        said = [x for m in read for x in M.other_end(m, {"Record payment", "Refund", "Charge the customer", "Remind the customer", "Warn the customer"}, board)]
        return [i["either"] for a in M.arrows(board) if a["kind"] == "call" for i in a["items"]], {what: s for what, s in said if s.startswith(("taken by", "called by"))}
    charge, remind, warn = (f"\u2699 {n} the customer" for n in ("Charge", "Remind", "Warn"))
    either, said = told(GIVES, TWICE)
    assert either == ["from", "from"] and said == {**dict.fromkeys(("Record payment", "Refund"), f"called by another domain: Shop floor, one or more of {charge}, {remind}; no outline says which"),
                                                   **dict.fromkeys((charge, remind), "taken by another domain: Payments, with one of Record payment, Refund; no outline says which")}, (either, said)
    either, said = told(GIVES, TWICE + ASK.replace("Ask for the money", "Ask at last").replace("Charge the customer", "Warn the customer"))      # more calls than commands
    assert either == ["to"] * 3 and said[warn] == said[charge] and said["Refund"].endswith(f"one or more of {charge}, {remind}, {warn}; no outline says which"), (either, said)
    either, said = told(GIVES, AGAIN_ASKED)                            # who calls is certain then, and not from which slice
    assert either == ["from", "from"] and said == {**dict.fromkeys(("Record payment", "Refund"), f"called by another domain: Shop floor, {charge}"), charge: "taken by another domain: Payments, with one of Record payment, Refund; no outline says which"}, (either, said)
    for texts in ((TAKES, TWICE), (GIVES, ASKED), (TAKES, ASKED)):
        either, said = told(*texts)
        assert not any(either) and said and not any("one of" in s or "which" in s for s in said.values()), (either, said)


def test_the_made_up_board_has_all_there_is_to_draw():
    ways, board = drawn(*OUTLINES.values()), [M.ends(M.parse(t)) for t in OUTLINES.values()]
    theirs, bare = M.strangers(board)
    assert len(board) == 10 and {n for _, a, b in ways for n in (a, b)} == {e["region"] for e in board} | set(theirs) | set(bare) and (set(theirs), set(bare)) == (set(THIRD_PARTIES), set(NOT_MODELED)) and len(theirs + bare) == 5
    for kind in ("event", "call"):
        states = {"built" if not late else "planned" if late == n else "mixed" for (k, *_), (n, late, _) in ways.items() if k == kind}
        assert states == {"built", "planned", "mixed"} and any(off for (k, *_), (_, _, off) in ways.items() if k == kind), kind
    assert ("call", "Price comparison", "Catalog") in ways             # a third party that calls us
    assert {e["region"]: M.folk(e) for e in board if e["people"]} == {"Catalog": "Buyer", "Customers": "Customer", "Orders": "Customer", "Payments": "Operator", "Reports": "Manager", "Returns": "Customer, \u25cb Clerk", "Support": "Agent"}      # people in one domain and in several, one with nothing built yet, and one who only calls
    assert {x["rule"] for x in M.loose_ends(board)} == {"Event nobody sends", "Field nobody sends", "Call nobody takes", "Direct read"}
    d = folder()
    for name, text in OUTLINES.items():
        (d / f"{name}.md").write_text(text)
    assert cli("check", *(d / f"{name}.md" for name in OUTLINES)).count("no warnings") == 10


def test_the_people_of_a_domain_are_those_with_a_screen_there():
    order, restaurant, courier = (M.ends(M.parse(f.read_text())) for f in SAMPLE)
    assert [M.folk(e) for e in (order, restaurant, courier)] == ["Customer, \u25d0 Manager", "Customer, Manager", "Courier, Manager"]
    assert order["people"]["Manager"] == [("Orders (manager)", "See all orders", "Order a meal and have it delivered", "\u25d0 ")]
    desk, sketch = M.ends(M.parse(DESK)), M.ends(M.parse(SKETCH))
    assert desk["people"] == {"Agent": [("Inbox", "See tickets", "Close", "")], "Lead (night)": [("Inbox", "Close a ticket", "Close", "\u25cb "), ("??? Who looks at closed tickets?", "Look into a ticket", "Close", "\u25d0 ")]}      # named in `people:` alone, or the system's own: no
    assert sketch["people"] == {"Agent": [("Start", None, "Begin", ""), ("Start", None, "Begin", ""), ("Start", None, "Go on", "")]}
    d = folder()
    (d / "desk.md").write_text(DESK)
    cli("page", d / "b", *SAMPLE, d / "desk.md")
    seen = M.overview_beside(d / "b" / "x")
    assert "\n- people: Customer, \u25d0 Manager\n" in seen and "\n- people: Agent, \u25cb Lead (night)\n" in seen and "Auditor" not in seen
    assert cli("brief", d / "desk.md").splitlines()[1] == "People: Agent, \u25cb Lead (night)" and "People:" not in cli("brief", d / "b" / "index.html")
    for f in ("restaurant.md", "courier.md", "desk.md"):               # a save needs no other domain's outline to keep them
        (d / "b" / f).unlink()
    f = d / "b" / "order.md"
    shutil.copy(f, d / "was.md")
    cli("rename", f, "Manager", "Shop manager")
    assert "- people: Customer, Shop manager\n" in f.read_text() and '"Orders (manager)" (Shop manager)' in f.read_text()
    cli("save", f, "--was", d / "was.md")
    assert [l for l in M.overview_beside(f).splitlines() if l.startswith("- people: ")] == ["- people: Customer, \u25d0 Shop manager", "- people: Customer, Manager", "- people: Courier, Manager", "- people: Agent, \u25cb Lead (night)"]
    asked = cli("find", *SAMPLE, "(Manager)")                          # what a person does, on the whole board
    assert "Courier \u203a Deliver a shipment \u203a Assign the shipment [done]\n  screen Shipments (Manager): courier [Assign]" in asked and "Order \u203a " in asked and "(Customer)" not in asked


def test_a_kept_copy_is_no_domain_of_the_board():
    d = folder()
    cli("page", d / "b", *SAMPLE)
    shutil.copy(d / "b" / "order.md", d / "b" / "was.md")
    for what in (["check"], ["page", d / "x"]):
        assert "Two outlines of one domain: Order." in cli(*what, *sorted((d / "b").glob("*.md")), ok=False)


def test_mistakes_are_named_with_their_line():
    d = folder() / "bad.md"
    d.write_text("# R\n- people: A\n## W\n### S [done]\n- comand Foo\n- view V\n  - event E\nloose text\n- spec T\n  - wen Foo\n")
    err = cli("brief", d, ok=False)
    assert all(f"line {n}:" in err for n in (5, 7, 8, 10)) and "Traceback" not in err


def test_a_wrong_word_is_told_the_right_one():
    """People and agents bring words from elsewhere: other tools, other languages of modeling. The page says what is wrong; the script says what to write as well."""
    d = folder() / "bad.md"
    for line, said in (("- comand Pay", "did you mean 'command'?"), ("- Command Pay", "write it as `command`"), ("- event: Paid", "write it as `event`"), ("- readmodel Orders", "that is a `view`"),
                       ("- automation Pay", "an automation is `processor <name> reads <to-do list>`, under the command it sends"), ("- button Pay", "that is `screen <name> (<person>): <field>, <field> [<button>]`"),
                       ("- arrow Pay to Paid", "an arrow isn't written: it follows from what stands under what, and from `from <event>` and `reads <view>`"), ("- journey Buy", "a journey isn't written: the page follows the arrows"),
                       ("- slice Pay", "a slice is a heading: `### <name> [planned]`"), ("- hotspot Who pays?", "a note starts with `? `, `! Gap: `, `Assumed: ` or `Accepted: `, and stands under what it is about"),
                       ("- given Paid", "that is `spec <title>` at the margin, with `given`, `when` and `then` under it"), ("- webhook Paid", "what another system tells is `event <name> (<system>)`, with the system in `outside:` or `third parties:`"),
                       ("- command Pay\n  - actor Clerk", None), ("- command Pay\n  - reads Orders", None), ("- spec Paid\n  - whn Pay", "did you mean 'when'?"), ("- spec Paid\n  - Given Paid", "write it as `given`"),
                       ("- view Orders\n  - fed by Paid", None), ("#### Scenario: paid", "a heading has one to three #: `##` a workflow, `###` a slice. A spec is a line under its slice: `- spec <title>`"),
                       ("- command Pay\n  ? Who pays?", "a note is a list line too: `- ? <question>`, `- Assumed: <what>`"), ("Assumed: they pay at once.", "a note is a list line too: `- ? <question>`, `- Assumed: <what>`")):
        d.write_text(f"# R\n## W\n### S\n{line}\n")
        err = cli("check", d, ok=False).splitlines()
        assert err[0] == "The outline can't be read:" and err[1].startswith(f"line {4 + line.count(chr(10))}: ") and (said is None or err[2] == "    " + said), (line, err)
        try:
            M.parse(d.read_text())
        except M.Bad as bad:
            assert "\n    " not in str(bad) and str(bad) in "\n".join(l for l in err if not l.startswith("    ")), line      # the reader itself says what the page's says


def test_every_command_says_how_it_goes():
    """An agent that asks for help gets it, and so does one that only guesses a command."""
    listed = [l.split()[2] for l in M.__doc__.splitlines() if l.startswith("    python3 model.py ")]
    assert len(M.uniq(listed)) == 16, listed
    for c in M.uniq(listed):
        for ask in ((c, "--help"), (c, "-h"), ("help", c)):
            said = cli(*ask)
            assert said.startswith(f"    python3 model.py {c}") and all(f" {o} " not in said for o in {f"model.py {x}" for x in listed} - {f"model.py {c}"}), (ask, said)
        assert "Traceback" not in subprocess.run([sys.executable, str(ROOT / "reference" / "model.py"), c], capture_output=True, text=True).stderr, c
    assert cli("--help") == cli("help") == cli("-h") == M.__doc__.strip() + "\n"
    assert "There is no `add`. Slices, cards and specs are lines of the outline: `template` prints what one holds, and `save` checks it." in cli("add", "slice", ok=False)
    assert "There is no `chek`; did you mean 'check'?" in cli("chek", "x.md", ok=False)
    here, there = folder(), ROOT / "examples" / "order-demo" / "order.md"
    for ask, said in ((("open", here / "new", here / "blob.md"), f"There is no {here / 'blob.md'}"), (("open", here / "new", here), f"{here} is a folder: name the files in it"), (("save", here / "x"), f"There is no {here / 'x'}")):
        assert cli(*ask, ok=False).strip() == said, ask
    cut = subprocess.run(f'"{sys.executable}" "{ROOT / "reference" / "model.py"}" find "{there}" e | head -1', shell=True, capture_output=True, text=True)
    assert cut.stdout.count("\n") == 1 and cut.stderr == ""           # `| head` reads no more than that, and nobody minds


def test_the_first_board_is_made_with_page():
    """`save` is for a board that is there. On a new one it says what makes it."""
    d = folder()
    (d / "p.md").write_text(PAYMENTS)
    assert "a new domain needs the board's index.html beside it, and a new board is made with `page` (PAGE.md -> Making it)" in cli("save", d / "p.md", ok=False)


def test_check_names_what_the_model_does_not_have():
    warnings, _ = M.check(M.parse(ORDER.replace("- given OrderRejectedEvent", "- given OrderRefusedEvent", 1)))
    assert any("OrderRefusedEvent" in w for w in warnings) and M.check(M.parse(ORDER))[0] == []


def test_a_page_can_be_called_otherwise():
    """`Event model: <project>` is how a project's board is found, so what isn't one gets another name. A save leaves it, and what agents read on the page is the same."""
    d, name, shown = folder(), "Demo: bread & <butter>", "<title>Demo: bread &amp; &lt;butter></title>"
    cli("page", d / "b", *SAMPLE, "--title", name)
    cli("page", d / "one.html", *SAMPLE, "--title", name)
    html = lambda f: (d / f).read_text(encoding="utf-8")
    assert all(html(f).split("</title>")[0].endswith(shown[:-8]) for f in ("b/index.html", "one.html")) and cli("brief", d / "b" / "index.html").startswith("# Event model: Food delivery\n")
    shutil.copy(d / "b" / "order.md", d / "was.md")
    (d / "b" / "order.md").write_text(html("b/order.md").replace("### Accept the order [done]", "### Accept the order [planned]"), encoding="utf-8")
    cli("save", d / "b" / "order.md", "--was", d / "was.md")
    assert shown in html("b/index.html") and "\u25cb Accept the order" in cli("brief", d / "b" / "index.html")


def test_the_sample_outline_holds_and_tells_another_story():
    """Whoever writes a model has the sample of OUTLINE.md before them. So it comes through as it stands, without a warning. And no name in it is one of the example's: a plugin whose texts are all about ordering food looks made for that."""
    sample, d = re.search(r"^```markdown\n(.*?)^```$", (ROOT / "reference" / "OUTLINE.md").read_text(encoding="utf-8"), re.M | re.S)[1], folder()
    (d / "sample.md").write_text(sample, encoding="utf-8")
    assert M.write(M.parse(sample)) == sample and cli("check", d / "sample.md").startswith("No warnings.\n"), cli("check", d / "sample.md")
    def names(text):
        m = M.parse(text)
        acts = [t for w in m["workflows"] for mo in w["moments"] for t in (mo, mo.get("trigger") or {}, mo.get("reader") or {})]
        found = {m["region"], *m["lanes"]["roles"], *(l for k in ("events", "external") for l in m["lanes"].get(k, [])), *(w["name"] for w in m["workflows"]), *M.kinds_in(m), *(s["title"] for s in m["specs"])}
        return {n.lower() for n in found | {t.get(k) for t in acts for k in ("slice", "screen", "processor", "caller")} if n}
    mine = names(sample)
    assert len(mine) > 15 and not mine & {n for f in SAMPLE for n in names(f.read_text(encoding="utf-8"))}, (len(mine), mine & {n for f in SAMPLE for n in names(f.read_text(encoding="utf-8"))})


def test_the_page_is_built_from_the_outlines():
    d = folder()
    (d / "odd.json").write_text(json.dumps(ODD))
    cli("page", d / "b", ROOT / "examples" / "order-demo" / "order.md", d / "odd.json")
    assert sorted(p.name for p in (d / "b").iterdir()) == ["desk.md", "index.html", "order.md", "page.css", "page.js"]
    html = (d / "b" / "index.html").read_text()
    assert "\n## [Order](order.md): 1 workflow, 12 slices (10 done, 2 in progress)" in html and "\n- Mail \u2192 Desk: 1 in Answer a customer (1 \u25d0)" in html and "\n- parts: Tickets, Billing" in html
    assert "<title>Event model: Shop</title>" in html and "function parse" not in html
    cli("page", d / "one.html", ROOT / "examples" / "order-demo" / "order.md")
    one = (d / "one.html").read_text()
    assert "### Accept the order [done]" in one and 'src="page.js"' not in one and "function parse(text)" in one


def test_an_agent_that_opens_the_page_learns_the_board():
    d = folder()
    cli("page", d / "b", ROOT / "examples" / "order-demo" / "order.md")
    seen, m = cli("brief", d / "b" / "index.html"), M.parse(ORDER)
    assert seen.strip() == M.overview([m], ["order.md"]).strip()
    assert all(k[1] in seen for k in M.slices_of(m)) and all(f["text"] in seen for f in m["findings"] if f["kind"] != "accepted")
    assert len((d / "b" / "index.html").read_text()) < 9000             # with everything around it
    err = cli("show", d / "b" / "index.html", "Accept the order", ok=False)
    assert "order.md" in err and "Traceback" not in err                  # the page isn't an outline; the error names the ones it draws


def stamped(folder, made=None, wrote=None):
    """The board in this folder as another version of the plugin made its page, or wrote its overview last; "" as one before 0.41.0 did, which said nothing."""
    html = folder / "index.html"
    text = html.read_text()
    for version, now, then in ((made, f'content="event-modeling-workshop {M.VERSION}"', 'content="event-modeling-workshop {}"'), (wrote, f" Last written by event-modeling-workshop {M.VERSION}; no older one can save here.", " Last written by event-modeling-workshop {}; no older one can save here.")):
        if version is not None:
            assert text.count(now) == 1, now
            text = text.replace(now, then.format(version) if version else "")
    html.write_text(text)


def test_a_board_names_the_version_that_made_it():
    assert M.VERSION == json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text())["version"] == json.loads((ROOT / ".antigravity-plugin" / "plugin.json").read_text())["version"]
    d = folder()
    cli("page", d / "b", *SAMPLE)
    cli("page", d / "one.html", *SAMPLE)
    for html in (d / "b" / "index.html", d / "one.html", ROOT / "examples" / "order-demo" / "board.html"):      # the example is made again for every release
        assert M.stamps(html.read_text()) == [M.OURS, M.OURS], html
    stamped(d / "b", made="0.7.3", wrote="")
    assert M.stamps((d / "b" / "index.html").read_text()) == [(0, 7), None]
    f = d / "b" / "order.md"
    shutil.copy(f, d / "was.md")
    f.write_text(f.read_text().replace("an empty basket", "nothing in it"))
    out = cli("save", f, "--was", d / "was.md")
    assert M.stamps((d / "b" / "index.html").read_text()) == [(0, 7), M.OURS]      # a save writes the overview, and leaves the page as it was
    assert f"The board's page is from 0.7, and this is {M.VERSION}. Offer the user the newer page" in out
    cli("page", d / "c", *SAMPLE)
    shutil.copy(d / "c" / "order.md", d / "was.md")
    assert "The board's page is from" not in cli("save", d / "c" / "order.md", "--was", d / "was.md")
    stamped(d / "c", made="")
    assert "The board's page is from before 0.41" in cli("save", d / "c" / "order.md", "--was", d / "was.md")


def test_a_newer_page_is_offered_when_there_is_one():
    """A release that shows nothing differently offers nobody a page. PAGE alone decides that, so it can't be left behind when the page's files change."""
    d, (major, minor) = folder(), M.PAGE
    for made, offered in ((f"{major}.{minor}.0", False), (f"{major}.{minor - 1}.0", True)):
        cli("page", d / made, *SAMPLE)
        stamped(d / made, made=made)
        shutil.copy(d / made / "order.md", d / "was.md")
        assert ("Offer the user the newer page" in cli("save", d / made / "order.md", "--was", d / "was.md")) == offered, made
    files = hashlib.sha256(b"".join((ROOT / "reference" / "page" / f).read_bytes() for f in ("index.html", "page.css", "page.js"))).hexdigest()[:12]
    assert files == "0bb6f6ee9164" and M.PAGE <= M.OURS, f"The page's files have changed. When they show anything differently, set PAGE in model.py to the coming version; then put {files} here"


HELD = "0.75 5dd8683d3aaa"                                             # the version since which a board holds what it holds, and a code for all of that


def test_an_older_copy_is_kept_off_only_by_something_new():
    """An older copy of the plugin stops at a board whose second number is higher than its own, because it would drop what is new there. 0.74 and 0.75 raised that number and had changed nothing on a
    board, so whoever hadn't updated yet was kept off for nothing. What a board holds is made here out of an outline that has some of everything, and saved once. Versions, times and fingerprints
    don't count."""
    d = folder()
    (d / "desk.md").write_text(M.write(ODD))
    cli("page", d / "b", d / "desk.md")
    f = d / "b" / "desk.md"
    shutil.copy(f, d / "was.md")
    f.write_text(f.read_text().replace("nobody answers at night", "nobody answers on Sundays"))
    cli("save", f, "--was", d / "was.md", "--by", "me")
    held = "\n".join(f"{p.name}\n{p.read_text(encoding='utf-8')}" for p in sorted((d / "b").iterdir()))
    held = re.sub(r"(event-modeling-workshop |\bv)\d+\.\d+(\.\d+)?|20\d\d-\d\d-\d\d \d\d:\d\d|(?<=fingerprint: )\w{8}", "", held)
    (was, code), now, found = HELD.split(), M.dotted(M.OURS), hashlib.sha256(held.encode()).hexdigest()[:12]
    assert found != code or now == was, f"Nothing that a board holds has changed since {was}. Raise the third number alone: a higher second one keeps off everybody who hasn't updated yet. When an outline can have a line now that it couldn't have before, put one into ODD"
    assert found == code or now != was, f"What a board holds has changed since {was}, and an older copy would drop it. So this release raises the second number"
    assert (now, found) == (was, code), f"HELD is '{now} {found}' now"


def test_nothing_of_the_users_is_written_over():
    """Claude Code asks about the script once a turn at most, so nobody may have looked at the folder that Claude names. A page, a stylesheet or a text of the user's own stays as it is there, whatever
    writes; a board, an empty file and what was named to be read do not stand in the way."""
    d, one, mine = folder(), SAMPLE[0], {"index.html": "<html>my shop</html>", "page.css": "body{}", "order.md": "# How to order\n\nCall us.\n", "tours.md": "# Tours\n\n## Rome\n\nWe went there.\n"}
    (d / "own").mkdir()
    for name, text in mine.items():
        (d / "own" / name).write_text(text)
    cli("page", d / "b", *SAMPLE)
    cli("page", d / "one.html", *SAMPLE)
    board = [d / "b" / "index.html", *sorted((d / "b").glob("*.md"))]
    for names, args in (("index.html, page.css, order.md", ("page", d / "own", one)), ("index.html", ("page", d / "own" / "index.html", one)), ("index.html, tours.md, order.md", ("open", d / "own", *board))):
        assert cli(*args, ok=False).startswith(f"Nothing was written. {names} in {d / 'own'} {'is' if names == 'index.html' else 'are'} no part of a board. Give a fresh folder"), args
    assert "tours.md: already in" in cli("convert", ROOT / "examples" / "order-demo" / "board.html", "--out", d / "own", ok=False)
    assert {f.name: f.read_text() for f in (d / "own").iterdir()} == mine
    (d / "empty").mkdir()
    (d / "empty" / "index.html").touch()
    (d / "old").mkdir()
    (d / "old" / "index.html").write_text('<script type="text/markdown" id="model"></script>')      # all that a page of 0.34 has of what one has today
    (d / "old" / "page.css").write_text("body{}")
    for args in (("page", d / "b", *board[1:]), ("page", d / "b", *SAMPLE), ("page", d / "one.html", *SAMPLE), ("page", d / "empty", one), ("page", d / "old", one), ("open", d / "b"), ("open", d / "b", *board), ("open", d / "c", *board)):
        cli(*args)


LATER = f"{M.OURS[0]}.{M.OURS[1] + 1}"                                  # a version of the plugin that is still to come


def refused(name, *args, by=LATER):
    """What the script says when the board was written by a later version: who wrote what, and what the user can do."""
    err = cli(*args, ok=False)
    assert err.startswith(f"'{name}' was written by event-modeling-workshop {by}, and this plugin is {M.VERSION}, an older one, which would drop what is new there. Nothing was changed.\n\nTell the user that it needs an update: "), (args[0], err)
    assert "`/plugin marketplace update event-modeling-workshop` in Claude Code" in err and "*Check for updates*" in err and f"(This copy is in {ROOT}.)" in err and "Traceback" not in err, err


def test_an_older_version_leaves_a_newer_board_alone():
    d, (major, minor) = folder(), M.OURS
    for name, by, stamp in (("page", LATER, {"made": f"{LATER}.0"}), ("overview", LATER, {"wrote": f"{LATER}.0"}), ("major", f"{major + 1}.0", {"wrote": f"{major + 1}.0.0"})):
        cli("page", d / name, *SAMPLE)
        stamped(d / name, **stamp)
        f, before = d / name / "order.md", {p.name: p.read_text() for p in (d / name).iterdir()}
        shutil.copy(f, d / "was.md")
        tries = (["save", f, "--was", d / "was.md"], ["page", d / name, *SAMPLE], ["page", d / "fresh", f], ["page", d / "one.html", f],      # onto the board, or from its own files
                 ["rename", f, "OrderAcceptedEvent", "Order accepted"], ["rename", d / name, "OrderAcceptedEvent", "Order accepted"], ["mark", f, "Accept the order", "planned"],
                 ["mark", d / name, "Accept the order", "planned"], ["convert", f, "--out", d / "fresh"])
        for line in ("", "- deadline two hours\n"):                    # with one that only the newer version can read: it isn't to be taken for a mistake, and put right
            f.write_text(before["order.md"].replace("\n### Accept the order [done]\n", f"\n### Accept the order [done]\n{line}"))
            for args in tries:
                refused("Event model: Food delivery", *args, by=by)
            assert {p.name: p.read_text() for p in (d / name).iterdir()} == {**before, "order.md": f.read_text()} and not (d / "fresh").exists() and not (d / "one.html").exists()
        assert "deadline two hours" in f.read_text() and "'deadline'" in cli("save", shutil.copy(f, d / "alone.md"), "--was", d / "was.md", ok=False)
    one = d / "alone.html"                                            # a board in one file
    cli("page", one, *SAMPLE)
    one.write_text(one.read_text().replace(f"Last written by event-modeling-workshop {M.VERSION}", f"Last written by event-modeling-workshop {LATER}.0"))
    text = one.read_text()
    for args in (["convert", one, "--out", d / "fresh"], ["page", one, *SAMPLE]):
        refused("Event model: Food delivery", *args)
    assert one.read_text() == text and not (d / "fresh").exists()
    cli("page", d / "patch", *SAMPLE)
    stamped(d / "patch", made=f"{major}.{minor}.99", wrote=f"{major}.{minor}.99")      # a third number changes nothing on a board
    shutil.copy(d / "patch" / "order.md", d / "was.md")
    assert "The board's page is from" not in cli("save", d / "patch" / "order.md", "--was", d / "was.md")
    cli("page", d / "patch", *SAMPLE)


def test_an_outline_tells_who_saved_it():
    """It may come without its page. Then an entry in its Log says that a later version has saved it, and nothing else that is written there does."""
    d, now = folder(), M.dotted(M.OURS)
    cli("page", d / "b", *SAMPLE)
    f = d / "b" / "order.md"
    for who, state in ((["--by", "event-model-edit"], "planned"), ([], "done")):
        shutil.copy(f, d / "was.md")
        f.write_text(re.sub(r"### Accept the order \[\w+\]", f"### Accept the order [{state}]", f.read_text()))
        cli("save", f, "--was", d / "was.md", *who)
        entry = M.parse(f.read_text())["log"][0]
        assert re.fullmatch(rf"20\d\d-\d\d-\d\d \d\d:\d\d {'event-model-edit ' * bool(who)}v{re.escape(now)}: ~ slice Accept the order: \w+ \u2192 {state}", entry), entry
    shutil.copy(f, d / "order.md")                                    # by itself, saved by this version
    assert "Nothing changed." in cli("save", d / "order.md", "--was", f) and cli("brief", d / "order.md").startswith("Order: ")
    alone, text = d / "later" / "order.md", f.read_text()
    alone.parent.mkdir()
    alone.write_text(text.replace(f" event-model-edit v{now}: ", f" event-model-edit v{LATER}: "))      # the older of the two entries: what that version brought may still be there
    assert alone.read_text() != text
    before = alone.read_text()
    for args in (["save", alone, "--was", f], ["page", d / "fresh", alone], ["page", d / "one.html", *SAMPLE[1:], alone], ["rename", alone, "OrderAcceptedEvent", "Order accepted"], ["mark", alone.parent, "Accept the order", "done"],
                 ["convert", alone]):
        refused("Order", *args)
    assert alone.read_text() == before and not (d / "fresh").exists() and not (d / "one.html").exists()
    for old, new in ((" v" + now + ": ~ slice", " ann: ~ the API v9.9: gone, slice"), ("\n### Accept the order [done]\n", "\n### Accept the order [done]\n- ? Since 2026-12-24 10:00 v9.9: who has seen it?\n"),
                     (f" event-model-edit v{now}: ", " event-model-edit: ")):      # the text of an entry, a note, and an entry from before 0.69
        assert old in text, old
        alone.write_text(text.replace(old, new, 1))
        assert M.ahead(alone.read_text()) is None and "Nothing was changed" not in cli("mark", alone, "Accept the order", "planned"), new
    assert M.latest([None, ((1, 2), "the board"), ((1, 3), "Order"), ((1, 3), "Courier")]) == ((1, 3), "Order") and M.latest([None]) is None
    (alone.parent / "notes.md").write_text("# Releases\n\n# Log\n- 2026-12-24 10:00 shipped v9.9: at last\n")      # what lies beside it and is no outline
    assert cli("mark", alone.parent, "Accept the order", "done")


def test_asking_goes_on_and_says_so_first():
    """An older version can read a newer board, as far as it knows what stands there. What it takes for a mistake may be none, so that comes before the answer."""
    d = folder()
    ask = lambda *args: subprocess.run([sys.executable, str(ROOT / "reference" / "model.py"), *map(str, args)], capture_output=True, text=True)
    for name in ("same", "newer"):
        cli("page", d / name, *SAMPLE)
    stamped(d / "newer", wrote=f"{LATER}.0")
    note = f"'Event model: Food delivery' was written by event-modeling-workshop {LATER}, and this plugin is {M.VERSION}, an older one, so what is new there may be missing here, or be called wrong. Tell the user that it needs an update: "
    for what, *more in (["brief"], ["brief", "Order"], ["find", "Accept"], ["show", "Accept the order"], ["notes"], ["fields"], ["check"], ["check", "Order"], ["show", "Nothing of that name"]):
        one, two = (ask(what, d / name, *more) for name in ("same", "newer"))
        said, _, rest = two.stdout.partition("\n\n")
        assert said.startswith(note) and rest.replace("newer", "same") == one.stdout and two.stderr.replace("newer", "same") == one.stderr and two.returncode == one.returncode, (what, more, two.stdout[:600])
        assert "event-modeling-workshop" not in one.stdout + one.stderr
    got = ask("json", d / "newer" / "order.md")                       # what another script reads stays as it is
    assert got.stderr.startswith(note) and json.loads(got.stdout)["region"] == "Order"
    f = d / "newer" / "order.md"
    f.write_text(f.read_text().replace("\n### Accept the order [done]\n", "\n### Accept the order [done]\n- deadline two hours\n"))      # a line that only the later version can read
    got = ask("show", f, "Accept the order")
    assert got.returncode and got.stdout.startswith(note) and "'deadline'" in got.stderr, (got.stdout, got.stderr)


def test_how_a_copy_gets_its_update():
    """The folder it lies in tells how it got there, and only that way brings the new version into its place."""
    code, web = "`/plugin marketplace update event-modeling-workshop` in Claude Code", "*Check for updates* under Customize > Plugins on claude.ai"
    home = pathlib.PurePosixPath("/home/ann/.claude/plugins")
    package = folder() / "event-model-edit"
    package.mkdir()
    (package / "SKILL.md").write_text("")
    class At(type(package)):
        """A folder that isn't here."""
    assert M.update(At(home / "cache" / "event-modeling-workshop" / "event-modeling-workshop" / "0.68.0")) == code
    assert M.update(At(home / "cache" / "our-tools" / "event-modeling-workshop" / "0.68.0")) == "`/plugin marketplace update our-tools` in Claude Code"      # handed on by a marketplace of somebody else
    assert M.update(At(home / "synced" / "da302ca6" / "event-modeling-workshop")) == web
    repo = json.loads((ROOT / ".antigravity-plugin" / "plugin.json").read_text())["repository"]
    assert M.update(At("/home/ann/.gemini/config/plugins/event-modeling-workshop")) == f"`agy plugin install {repo}` in Antigravity"
    assert M.update(At("/home/ann/proj/.agents/plugins/event-modeling-workshop")) == f"replace the workspace copy in `.agents/plugins/event-modeling-workshop` (or install globally with `agy plugin install {repo}`)"
    assert M.update(At("/home/ann/event-modeling-workshop")) == f"{code}, or {web}, wherever it was added"
    assert "uploaded" in M.update(package) and "Customize > Skills" in M.update(package)
    assert json.loads((ROOT / ".claude-plugin" / "marketplace.json").read_text())["name"] == "event-modeling-workshop"      # which is what the command names


def test_a_name_that_others_still_use_is_told():
    """A domain, or a part of it, goes by another name now. The others' outlines don't know."""
    d = folder()
    cli("page", d / "b", *SAMPLE)
    f = d / "b" / "order.md"
    shutil.copy(f, d / "was.md")
    f.write_text(f.read_text().replace("# Order\n", "# Sales\n", 1).replace("- events: Order (from code)\n", "- events: Sales (from code)\n"))
    told = "'Order' is no name here any more, but Restaurant, Courier still use it, so there it means no domain now."
    (d / "part").mkdir()
    for name in ("index.html", "order.md"):
        shutil.copy(d / "b" / name, d / "part")
    for here in (d / "b", d / "part"):                                 # from the outlines beside it, or from what the page tells
        assert told in cli("save", here / "order.md", "--was", d / "was.md", "--open", "Order"), here
    parts = PAYMENTS.replace("- events: Payments", "- events: Payments, Ledger")
    (d / "payments.md").write_text(parts)
    (d / "shop.md").write_text(SHOP.replace("Payments", "Ledger"))
    cli("page", d / "p", d / "payments.md", d / "shop.md")
    (d / "p" / "payments.md").write_text(parts.replace("Ledger", "Books"))
    assert "'Ledger' is no name here any more, but Shop floor still uses it" in cli("save", d / "p" / "payments.md", "--was", d / "payments.md", "--open", "Ledger")
    shutil.copy(d / "p" / "payments.md", d / "payments.md")
    assert "no name here" not in cli("save", d / "p" / "payments.md", "--was", d / "payments.md")


def test_a_big_board_stays_cheap_to_open():
    d, names = folder(), [f"Domain {i}" for i in range(20)]
    def built(n):
        for name in names[:n]:
            (d / f"{M.slug(name)}.md").write_text(ORDER.replace("# Order\n", f"# {name}\n", 1))
        cli("page", d / f"b{n}", *(d / f"{M.slug(name)}.md" for name in names[:n]))
        return M.overview_beside(d / f"b{n}" / "x")
    def told(seen):
        return [sum(x in p for p in M.cut(seen)[2]) for x in ("[Orders] PlaceOrderCommand", "\nOpen:\n", "  \u25cf Place an order, ")]
    assert len(M.head("")) < 1000                                       # each letter there is one that a big board can't tell of its domains
    for n in (3, 6, 12, 20):                                            # first the steps go, then what is open, then the slices' names; the Landscape, the workflows and what crosses never do
        seen = built(n)
        head, land, pieces = M.cut(seen)
        assert len(seen) <= M.LIMIT and f"\n{n} domains: Domain 0, " in land and len(pieces) == n
        assert all("\n- Order a meal and have it delivered\n" in p and "calls Courier: \u2699 Create the shipment\n" in p for p in pieces)
        steps, still, slices = told(seen)
        assert {3: steps == still == slices == 3, 6: 0 < steps < still == slices == 6, 12: 0 == steps < still < slices == 12, 20: 0 == steps == still < slices < 20}[n], (n, steps, still, slices)
    for n, keeps in ((6, "\u25cb Accept the order: "), (12, "\nOpen:\n")):      # the domain just changed keeps what another has to give up
        f = d / f"b{n}" / "domain-5.md"
        f.write_text(f.read_text().replace("### Accept the order [done]", "### Accept the order [planned]"))
        cli("save", f, "--was", d / "domain-5.md")
        seen = M.overview_beside(f)
        assert keeps in next(p for p in M.cut(seen)[2] if p.startswith("## [Domain 5]")) and len(M.cut(seen)[2]) == n and len(seen) <= M.LIMIT and told(seen)[1] > (5 if n == 6 else 2)


def grown(text, *words):
    """One domain as it is after a few years: the workflows of this outline again for each of these words, with every name in them another one."""
    m = M.parse(text)
    names = M.addressed(m) - {m["region"]} - {t["caller"] for w in m["workflows"] for mo in w["moments"] for t in (mo.get("trigger"), mo.get("reader")) if t and t.get("caller")}
    def walk(x, word):
        if isinstance(x, (dict, list)):
            return {walk(k, word): walk(v, word) for k, v in x.items()} if isinstance(x, dict) else [walk(v, word) for v in x]
        return f"{word} {x}" if x in names else x
    all_ = [m, *(walk(m, word) for word in words)]
    return M.write({**m, **{k: [x for own in all_ for x in own.get(k, [])] for k in ("workflows", "specs", "findings")}, "fields": {n: ls for own in all_ for n, ls in own["fields"].items()}, "log": []})


def doubted(text):
    """This outline with a question under each place of each slice."""
    return re.sub(r"^(### (.*?) \[.*\])$", lambda g: f"{g[1]}\n- ? Is this so for '{g[2]}' on every day, or only when nobody is ill?", text, flags=re.M)


def test_what_a_big_board_leaves_out_goes_part_by_part():
    """Whatever room there is: what stands there is whole, and what doesn't had none left beside all that is needed more. The one just changed comes before the others. And the same save made again changes nothing."""
    logged = lambda text: text.rstrip("\n") + "\n\n# Log\n" + "".join(f"- 2026-12-2{i} 10:00 ann: ~ something about {'x' * 60}\n" for i in range(4))
    boards = [[M.piece(m, f"{M.slug(m['region'])}.md") for m in map(M.parse, map(logged, texts))] for texts in (
        (grown(ORDER, "Late"), *(f.read_text() for f in SAMPLE[1:]), PAYMENTS), (doubted(doubted(grown(SAMPLE[2].read_text(), "Night"))), PAYMENTS, SAMPLE[0].read_text()))]      # the second one with more that is open than there is of everything else
    assert [(len(flows), bool(still), bool(before)) for _, flows, still, before in map(M.parts_of, boards[0])] == [(2, True, True), (2, True, True), (2, True, True), (1, False, True)]
    seen, cost, stays = set(), lambda part: len(part) + 2 if part else 0, lambda index: re.sub(r"\n  .*", "", re.sub(r", \d+ steps", "", index, count=1))
    for whole, mine in ((boards[0], None), (boards[0], 0), (boards[0], 3), (boards[1], None), (boards[1], 2)):
        had = list(map(M.parts_of, whole))
        assert all(M.laid(*h) == w for h, w in zip(had, whole)) and M.fit(list(whole), sum(map(len, whole)), mine) == whole
        for room in range(0, sum(map(len, whole)) + 100, 100):
            ps = M.fit(list(whole), room, mine)
            total, needed, there = sum(map(len, ps)), [], sum(cost(stays(h[0])) for h in had)
            for i, (p, (index, flows, still, before), h) in enumerate(zip(ps, map(M.parts_of, ps), had)):
                other, names, number = i != mine, len(h[0]) - len(stays(h[0])), re.search(r"\), (\d+) steps, |$", index.split("\n")[0])[1]
                assert stays(index) == stays(h[0]) and flows == [f for f in h[1] if f in flows] and still in ("", h[2]) and before in ("", h[3]) and ("\n  " in index or not flows)      # as it stood there, or not at all
                assert not number or len(flows) < len(h[1]) and int(number) == len(M.steps_told("\n".join(h[1]), []))
                assert M.told_ends(p) == M.told_ends(whole[i]) and M.told_print(p) == M.told_print(whole[i]) != "" and M.cut("# x\n\n" + p)[2] == [p]      # and all that a save or a check takes from here
                needed += [(0, other, names, i, names, "\n  " in index), (1, other, len(h[2]), i, cost(h[2]), bool(still))] + [(2, other, 0, i, 10, bool(number))] * (len(flows) < len(h[1]))
                long = len(M.laid(index, [], still))
                for f in sorted(h[1], key=len):
                    long += len(f)
                    needed.append((3, other, long, i, cost(f), f in flows))
                needed.append((4, other, len(M.laid(index, flows, still)) + len(h[3]), i, cost(h[3]), bool(before)))
            assert total <= room or total == there, room              # when not even that has room, nothing more is there
            for *order, more, stands in sorted(needed):
                there += more * stands
                assert stands or not more or there + more + 12 * len(ps) > room, (room, mine, order)
            assert M.fit([w if i == mine else p for i, (w, p) in enumerate(zip(whole, ps))], room, mine) == ps, (room, mine)
            seen.add(tuple(stands for *_, stands in needed))
    assert len(seen) > 60, len(seen)
    whole, had = boards[0], list(map(M.parts_of, boards[0]))
    first = M.fit(list(whole), sum(map(len, whole)) - 1)                # one character too many, and only the longest gives up what is needed least
    assert first[1:] == whole[1:] and first[0] == whole[0][:whole[0].index("Before the last change:")]
    half = M.laid(had[1][0], had[1][1][:1])                            # steps are missing, and nothing says how many there were: then no number is made of the others
    assert " steps, " not in M.fit([half, whole[2]], len(half) + len(whole[2]) - 1)[0].split("\n")[0]
    names = M.piece(M.parse("# Desk\n## Look\n### Look\n- view Seen\n  - from Done\n## Do\n" + "".join(f"### Do the thing with number {i} [planned]\n" for i in range(40))), "desk.md")
    assert M.parts_of(M.fit([names], 400)[0])[1] == [] != M.parts_of(M.fit([names], len(names) - 1)[0])[1]      # no steps where the slices have no names, though these would have room
    then = M.fit(list(whole), sum(len(M.laid(*h[:3])) for h in had) - 1)      # and when that has gone everywhere, the longest workflow of the longest
    assert [len(M.parts_of(p)[1]) for p in then] == [1, 2, 2, 1] and max(had[0][1], key=len) not in then[0]


def test_one_long_domain_uses_the_room_there_is():
    """One of 36 slices lost everything but its names at once. Now the steps of a workflow go, and the next one when that isn't enough. And where the open points are too many to stand there as a whole,
    the steps take their place."""
    m = M.parse(doubted(grown(SAMPLE[1].read_text(), "Lunch", "Dinner")))
    seen = M.overview([m], ["restaurant.md"])
    (index, flows, still, _), every = M.parts_of(M.cut(seen)[2][0]), M.parts_of(M.piece(m, "restaurant.md"))
    assert len(M.slices_of(m)) == 36 and .8 * M.LIMIT < len(seen) <= M.LIMIT < len(M.piece(m, "restaurant.md")), len(seen)
    assert still == every[2] and still.count("\n") == len(m["findings"]) > 60 and 0 < len(flows) < len(every[1]) == 6 and set(flows) < set(every[1])
    assert min(map(len, set(every[1]) - set(flows))) >= max(map(len, flows))      # the longest went first
    m = M.parse(doubted(doubted(grown(SAMPLE[1].read_text(), "Lunch", "Dinner", "Late", "Early"))))
    seen = M.overview([m], ["restaurant.md"])
    index, flows, still, _ = M.parts_of(M.cut(seen)[2][0])
    assert not still and .8 * M.LIMIT < len(seen) <= M.LIMIT and len(flows) > 5 and re.search(r", \d+ steps, .*, \d+ questions$", index.split("\n")[0]), (len(seen), len(flows))


def test_a_kind_goes_before_a_name_in_any_script():
    """`event Order placed`, as an outline writes it, and so does what `find` prints."""
    f = folder() / "g.md"
    f.write_text("# T\n- events: T\n## S\n- status: 5 Identify Outputs\n### Gr\u00f6\u00dfe \u00e4ndern\n- event Gr\u00f6\u00dfe ge\u00e4ndert\n- view V\n  - from Gr\u00f6\u00dfe ge\u00e4ndert\n- spec \u0417\u0430\u043a\u0430\u0437: null\n  - given Gr\u00f6\u00dfe ge\u00e4ndert\n  - then V\n")
    place = next(l for l in cli("find", f, "null").splitlines() if " \u203a spec " in l)
    for name, head in (("event Gr\u00f6\u00dfe ge\u00e4ndert", "event Gr\u00f6\u00dfe"), ("slice gr\u00f6\u00dfe \u00e4ndern", "## S\n### Gr"), ("spec \u0417\u0430\u043a\u0430\u0437: null", "slice Gr"), (place, "slice Gr")):
        assert cli("show", f, name).startswith(head), name
    assert "Nothing in T is called 'view Gr\u00f6\u00dfe ge\u00e4ndert'" in cli("show", f, "view Gr\u00f6\u00dfe ge\u00e4ndert", ok=False)


def test_text_is_found_wherever_it_stands():
    d = folder()
    for name, text in (("payments", PAYMENTS), ("order", ORDER)):
        (d / f"{name}.md").write_text(text)
    out = cli("find", d / "payments.md", d / "order.md", "deliveryaddress")
    assert out.splitlines()[0].endswith("lines with 'deliveryaddress':") and "Order \u203a Order a meal and have it delivered \u203a Place an order" in out and "Payments" not in out
    assert "Payments \u203a Take a payment \u203a Record a payment" in cli("find", d / "payments.md", "record a payment")
    assert cli("find", d / "order.md", "zebra") == "Nothing in Order holds 'zebra'.\n"      # and not "on the board": nobody knows here what else is on it
    assert cli("find", d / "order.md", "Order placed").splitlines()[-1] == "Spelled `OrderPlaced`: 14 lines more."      # a person writes a name otherwise than the code
    assert "Spelled" not in cli("find", d / "order.md", "OrderPlacedEvent") + cli("find", d / "order.md", "(Customer)") + cli("find", d / "payments.md", "Order paid") and cli("find", d / "order.md", "order_i_d") == "Nothing in Order holds 'order_i_d'. Spelled `orderId`: 25 lines more.\n"
    assert cli("find", d / "order.md", "usto mer") == "Nothing in Order holds 'usto mer'.\n"      # and half a word is no name


# ---- a whole board, and what of it was not looked into -------------------
def demo(*gone, **more):
    """The example as a page makes it: a folder with three outlines that talk to each other. `gone`: those that somebody left out; `more`: other files in there."""
    b = folder() / "b"
    cli("page", b, *SAMPLE)
    for name in gone:
        (b / f"{name}.md").unlink()
    for name, text in more.items():
        (b / f"{name}.md").write_text(text)
    return b


ALONE = "The board's index.html isn't beside it, so nobody can tell from here which other domains take it in, send it or call it."


def test_what_one_outline_lacks_is_looked_for_in_the_others():
    """The page beside it names them, so nobody is told that something is nowhere while it stands in the file next door."""
    b = demo()
    out = cli("find", b / "order.md", "RestaurantCreatedEvent").splitlines()
    assert out[0] == "Nothing in Order holds 'RestaurantCreatedEvent'. Elsewhere on the board 13 lines do:" and out[1] == "Restaurant \u203a Open a restaurant and keep its menu \u203a Open a restaurant [done]"
    for what, first in (("show", "event RestaurantCreatedEvent {restaurantId: r-1,"), ("fields", "RestaurantCreatedEvent\n- restaurantId: r-1 \u2190 starts here")):
        assert cli(what, b / "order.md", "RestaurantCreatedEvent").startswith(f"Order has no 'RestaurantCreatedEvent'. Restaurant has:\n\n# Restaurant\n{first}"), what
    assert cli("find", b / "order.md", "Manager").splitlines()[-1] == "Elsewhere on the board: Restaurant 17, Courier 16."
    assert cli("find", b / "order.md", "never answers").splitlines()[-1] == "Nowhere else on the board."
    assert cli("find", b / "order.md", "zebra") == "Nothing in Order, Restaurant or Courier holds 'zebra'.\n"
    err = cli("show", b / "order.md", "OrderPlacdEvent", ok=False)
    assert err == "Nothing in Order, Restaurant or Courier is called 'OrderPlacdEvent'; did you mean 'OrderPlacedEvent'? `brief` lists the names.\n"
    none = "Nothing in Order, Restaurant or Courier is called '{}'".format
    for name, said in (("zebra", ", and no line holds it. `brief` lists the names."), ("lineItems", ". It is a field in Order and Restaurant: `fields` tells where that comes from and goes."), ("Create order", ". But 1 line holds it: `find` tells where."),
                       ("order--event-zebra", ". `brief` lists the names.")):
        assert cli("show", b, name, ok=False) == none(name) + said + "\n", name      # what is known of it beside the cards
    assert cli("fields", b, "Create order", ok=False) == none("Create order") + ". But 1 line holds it: `find` tells where.\n"
    out = cli("show", b / "restaurant.md", "OrderPlacedEvent")         # a part of a name is no answer while another domain has exactly this one
    assert out.startswith("Restaurant has no 'OrderPlacedEvent', only RestaurantOrderPlacedEvent. Order has:\n\n# Order\nevent OrderPlacedEvent {orderId: o-17,")
    assert cli("show", b / "restaurant.md", "OrderPlacedEv").startswith("event RestaurantOrderPlacedEvent")      # and when nobody has it better, it goes by the outline that was asked about
    out = cli("show", b / "order.md", "OrderPlacedEvent", "zebra", "ShipmentCreatedEvent", ok=False)
    assert out.startswith("Nothing in Order, Restaurant or Courier is called 'zebra', and no line holds it.")      # each name gets its answer


def test_what_could_not_be_looked_into_is_named():
    b, there = demo("restaurant", "courier"), "Not looked into, because they aren't here: restaurant.md, courier.md."
    for asked in (b, b / "order.md"):
        assert cli("find", asked, "RestaurantCreatedEvent") == f"Nothing in Order holds 'RestaurantCreatedEvent'. {there}\n"
        assert cli("find", asked, "never answers").splitlines()[-1] == there
        for what in ("show", "fields"):
            assert cli(what, asked, "RestaurantCreatedEvent", ok=False).endswith(f" {there}\n"), what
    for args in (("notes", b), ("notes", b, "question"), ("fields", b), ("fields", b, "orderId"), ("brief", b), ("show", b, "ShipmentAssignedEvent")):
        assert cli(*args).endswith(f"\n\n{there}\n"), args
    assert cli("notes", b, "question").startswith("2 questions in 1 domain.\n\n# Order\nQuestions: 2\n") and cli("show", b, "ShipmentAssignedEvent").startswith("# Order\nevent ")      # somebody asked about the board, and this is Order's part of it
    for args in (("notes", b / "order.md"), ("fields", b / "order.md"), ("brief", b / "order.md"), ("show", b / "order.md", "ShipmentAssignedEvent")):
        assert "Not looked into" not in cli(*args) and "# Order" not in cli(*args), args      # but nobody asked for more than this one
    for what, name in (("show", "#courier"), ("show", "Courier"), ("fields", "courier")):      # a domain that is known by the page alone
        assert cli(what, b, name, ok=False) == f"'{name}' is the whole domain, Courier, and courier.md isn't here. Get it from the board, and ask again.\n", name
    assert cli("check", b).endswith("\n\nNot checked, because they aren't here: restaurant.md, courier.md.\n") and cli("check", b).startswith("Order: no warnings.\n") and "Every end matches" not in cli("check", b)
    assert cli("find", demo("courier") / "order.md", "never answers").splitlines()[-1] == "None in Restaurant. Not looked into, because it isn't here: courier.md."      # so nobody can say "nowhere else"
    b = demo()                                                         # and a line from an outline that nobody has checked since it was changed
    (b / "courier.md").write_text((b / "courier.md").read_text().replace("a shipment cancelled", "a zebra cancelled"))
    assert "\ncourier.md isn't as its last save left it." in cli("find", b / "order.md", "zebra") and "last save" not in cli("find", b / "order.md", "never answers")
    asked = demo("restaurant") / "order.md"                           # that Order reads a view of Restaurant's directly, only Restaurant's outline tells, and the page's Landscape
    asked.with_name("courier.md").unlink()
    assert "- Direct read: Order reads 'MenuModel' straight from Restaurant, and has no view of its own" in cli("check", asked) and "Every end matches" not in cli("check", asked) and "Not checked against Restaurant (restaurant.md isn't beside this file)" in cli("check", asked)
    b = demo("restaurant", courier=(ROOT / "examples" / "order-demo" / "courier.md").read_text().replace("### Create a shipment", "#### Create a shipment", 1))
    left = "Not looked into, because it isn't here: restaurant.md. Not looked into, because it can't be read (`check` says why): courier.md."
    assert cli("find", b, "zebra") == f"Nothing in Order holds 'zebra'. {left}\n" and cli("find", b / "order.md", "never answers").splitlines()[-1] == left
    said = subprocess.run([sys.executable, str(ROOT / "reference" / "model.py"), "check", str(b)], capture_output=True, text=True)
    assert said.returncode and said.stdout.startswith("Order: no warnings.\n") and "\ncourier.md can't be read:\nline 47: a spec stands in a slice (###)" in "\n" + said.stderr
    assert cli("show", b, "#courier", ok=False) == "'#courier' is the whole domain, Courier, and courier.md can't be read. `check` says why.\n"
    (b / "order.md").unlink()                                          # nothing else is here
    assert cli("find", b, "zebra", ok=False).startswith("The outline can't be read:\ncourier.md, line 47: ")


def test_a_folder_stands_for_its_board():
    """The outlines that its page names, in the page's order, and new ones. Neither what the files were like before, nor what else lies there."""
    b = demo(books=PAYMENTS, notes="# Notes\n\nBuy milk for the zebra.\n", old=SAMPLE[0].read_text().replace("never answers", "never says a zebra"))
    (b / ".before").mkdir()
    (b / ".before" / "order.md").write_text("# Order\n- events: Order\n## Zebra\n### Zebra [done]\n- event Zebra\n- view Zebras\n")
    copy = "Not looked into, because it is a second outline of a domain: old.md."
    assert cli("find", b, "zebra") == f"Nothing in Order, Restaurant, Courier or Payments holds 'zebra'. {copy}\n"
    assert [l.split(":")[0] for l in cli("brief", b).splitlines() if " workflow" in l and " slice" in l] == ["Order", "Restaurant", "Courier", "Payments"]
    assert cli("brief", b).count(M.LEGEND) == 1 and cli("brief", b).endswith(copy + "\n")
    (b / "old.md").unlink()
    for args in (("find", "Manager"), ("show", "See the orders"), ("notes",), ("fields",), ("fields", "restaurantId"), ("brief",)):
        assert cli(args[0], b, *args[1:]) == cli(args[0], *(b / f"{n}.md" for n in ("order", "restaurant", "courier", "books")), *args[1:]), args
    assert cli("check", b) == cli("check", *(b / f"{n}.md" for n in ("order", "restaurant", "courier", "books"))) and cli("check", b).startswith("Order: no warnings.\nRestaurant: no warnings.\nCourier: no warnings.\nPayments: no warnings.\n")
    lying = folder()                                                   # without a page, whatever looks like an outline
    for name, text in (("payments", PAYMENTS), ("shop", SHOP), ("notes", "# Notes\n\nBuy milk.\n")):
        (lying / f"{name}.md").write_text(text)
    assert cli("find", lying, "milk") == "Nothing in Payments or Shop floor holds 'milk'.\n"
    (lying / "copy.md").write_text(PAYMENTS)
    assert "Two outlines of one domain: Payments." in cli("find", lying, "ref", ok=False)


def test_a_folder_without_an_outline_says_what_to_do():
    bare, page = folder(), demo("order", "restaurant", "courier")
    (bare / "README.md").write_text("# A project\n\nWith a text.\n")
    (bare / "package.json").write_text('{"name": "shop", "type": "module"}')
    (bare / "list.json").write_text('["a"]')
    get = "Get index.html and the outlines from the board, and give them all, whatever the tool called its copies: `open {} FILE... --version <the version they came with>`\n".format
    for what in (("brief",), ("find", "x"), ("show", "x"), ("notes",), ("fields",), ("check",), ("rename", "a", "b")):
        assert cli(what[0], bare, *what[1:], ok=False) == f"There is no outline in {bare}. {get('<a fresh folder>')}", what
        assert cli(what[0], page, *what[1:], ok=False) == f"There is no outline in {page}, only the page of a board with order.md, restaurant.md, courier.md. {get(page)}", what
    err = cli("notes", page / "index.html", ok=False)
    assert "index.html is the page; its outlines are the files beside it: order.md, restaurant.md, courier.md. Give their folder: " in err
    (bare / "a.html").write_text("<html></html>")
    assert cli("brief", bare / "a.html") == f"{bare / 'a.html'} has no overview for agents: it is no board's page, or one from before 0.41.\n"
    (bare / "odd.md").write_bytes(b"\xff\xfe\x00")
    assert cli("brief", bare / "odd.md", ok=False) == "One of these files is no text in UTF-8, so it can't be an outline or a page.\n"


TWO_TELL = PAYMENTS + "- spec It goes well\n  - given Transfers to record\n  - when Record payment\n  - then Order paid\n\n### Send a receipt [planned]\n- view Receipts to send\n  - from Order paid\n- spec It goes well\n  - given Order paid\n  - then Receipts to send\n"


def test_a_scenario_is_meant_by_its_slice():
    """Two slices can each have one of the same title. Its address on the page and the place that `find` prints say which; the title alone means both."""
    f = folder() / "p.md"
    f.write_text(TWO_TELL)
    first, second = ("payments--spec-it-goes-well--record-a-payment", "slice Record a payment\n- spec It goes well\n  - given Transfers to record\n"), ("payments--spec-it-goes-well--send-a-receipt", "slice Send a receipt\n- spec It goes well\n  - given Order paid\n")
    places = [l for l in cli("find", f, "spec It goes well").splitlines() if " \u203a spec " in l]
    assert len(places) == 2
    for (address, own), place in zip((first, second), places):
        for name in (address, "#" + address.split("--", 1)[1], place):
            assert cli("show", f, name).startswith(own) and cli("show", f, name).count("- spec It goes well") == 1, name
    both = cli("show", f, "It goes well")
    assert both.startswith(first[1]) and "\n\n" + second[1] in both and both.count("\nFields:\n") == 2


def test_what_is_asked_about_and_what_is_asked():
    """The arguments at the start that are files or folders, and the rest. Somebody asks for `orders` in a project that has a folder of that name."""
    b, here = demo(), folder()
    (here / "orders").mkdir()
    (here / "zebra").write_text("x")
    run = lambda *args: subprocess.run([sys.executable, str(ROOT / "reference" / "model.py"), *map(str, args)], capture_output=True, text=True, cwd=here)
    assert run("show", b, "orders").stdout.startswith("# Order\nscreen Orders\n") and run("fields", b, "orders").stdout.startswith("# Order\nOrders\n- menus (Place an order): ")
    assert run("find", b, "zebra").stdout == "Nothing in Order, Restaurant or Courier holds 'zebra'.\n"
    assert run("find", b, "delivery", "address").stdout.startswith("1 line with 'delivery address':")      # a text without quotes
    for args, said in ((("find", b / "order.md", "nowhere.md", "x"), "There is no nowhere.md"), (("notes", b, "nowhere.json"), "There is no nowhere.json"), (("fields", "nowhere.html"), "There is no nowhere.html"), (("brief", b / "Order.md"), f"There is no {b / 'Order.md'}"),
                       (("show", "nowhere", "x"), "There is no file or folder 'nowhere' here. First comes the board's folder or an outline, then what is asked."), (("brief", "Order"), "There is no file or folder 'Order' here. First comes the board's folder or an outline, then what is asked."),
                       (("check", b, "Payments"), f"'Payments' is no domain in {b}. There are: Order, Restaurant, Courier."), (("brief", b, "Order", "here"), f"'here' is no domain in {b}. There are: Order, Restaurant, Courier.")):
        assert run(*args).stderr == said + "\n", (args, run(*args))
    (here / "order").mkdir()                                           # the code of that domain, and no board
    for what in ("brief", "check"):                                    # `show` says of a domain that `brief` has it, so its name does there
        assert run(what, b, "order").stdout == run(what, b, "Order").stdout != "" and "is no domain in" in run(what, b, "orders").stderr, what
        assert run(what, b, "Restaurant").stdout == run(what, b, "#restaurant").stdout == run(what, b / "restaurant.md").stdout and run(what, b, "courier", "Order").stdout == run(what, b / "courier.md", b / "order.md").stdout, what
    assert run("find", b, "manifest.json").stdout == "Nothing in Order, Restaurant or Courier holds 'manifest.json'.\n"      # the last is always the text
    assert run("show", ".", "x").stderr.startswith("There is no outline in this folder. Get index.html and the outlines from the board")
    assert "`find` needs more than that" in run("find", b).stderr and "`show` needs more than that" in run("show", b).stderr


def test_the_query_skill_works_as_it_is_written():
    """An agent reads nothing else for a question, so every command in it does as it stands there."""
    d = folder()
    cli("page", d / "src", *SAMPLE)
    fill = {"<the files>": " ".join(str(f) for f in sorted((d / "src").iterdir())), "<all of it>": "order--event-orderplacedevent--place-an-order", "<text>": "never answers", "<person>": "Customer", "<slice>": "Place an order",
            "<name>": "OrderPlacedEvent", "<element>": "OrderPlacedEvent", "<field>": "orderId", "<file>": "order.md", "<copy>": str(SAMPLE[0])}
    lines = re.findall(r"`model\.py ((?:open|brief|find|show|notes|fields|check) [^`]*)`", (ROOT / "skills" / "event-model-board-query" / "SKILL.md").read_text())
    assert {l.split()[0] for l in lines} == {"open", "brief", "find", "show", "notes", "fields", "check"}
    for line in sorted(lines, key=lambda l: not l.startswith("open ")):      # step 1 has a question already, and step 3 the folder to ask
        base, _, some = line.partition(" [")
        for one in [base] + [f"{base} {x}" for x in re.split(r" or | \\\| ", some.rstrip("]")) if x]:      # `[a \| b]`: without it, and with each
            for blank, value in fill.items():
                one = one.replace(blank, value)
            got = subprocess.run([sys.executable, str(ROOT / "reference" / "model.py"), *shlex.split(one)], capture_output=True, text=True, cwd=d)
            assert not re.search("<|>", one.replace("-->", "")) and got.returncode == 0 and got.stdout.strip() and "Nothing in Order" not in got.stdout, (one, got)


def test_a_name_counts_as_strictly_as_any_domain_has_it():
    b = demo()
    show = lambda *names, ok=True: cli("show", b, *names, ok=ok)
    parts = lambda out: [p.splitlines()[0] for p in ("\n" + out).split("\n# ")[1:]]
    both = show("Mark the order as prepared")
    assert parts(both) == ["Order", "Restaurant"] and both.count("### Mark the order as prepared [done]") == 2      # two domains have a slice of that name
    assert parts(show("ShipmentAssignedEvent")) == ["Courier", "Order"] and "\ntaken in by another domain: Order\n" in show("ShipmentAssignedEvent")      # whoever records it comes before who takes it in
    assert show("place order") == show("PlaceOrder") == show("PlaceOrderCommand") and "\nOrders\n" not in show("place order")      # a part of a name, by its letters
    assert parts(show("OrderPlacedEvent")) == ["Order"] and parts(show("order placed event")) == ["Order"]      # RestaurantOrderPlacedEvent only holds it
    assert parts(show("courier--event-shipmentassignedevent")) == ["Courier"] and parts(show("#order--event-shipmentassignedevent--mark-the-order-as-collected")) == ["Order"]      # an address goes to its own domain
    assert cli("show", b / "order.md", "restaurant--event-restaurantorderplacedevent--take-an-order").startswith("# Restaurant\nevent RestaurantOrderPlacedEvent {restaurantOrderId: ro-5,")      # also when another was asked about that has such an event
    assert parts(show("Order \u203a Order a meal and have it delivered \u203a Accept the order [done]")) == ["Order"] and parts(show("Accept the order [done]")) == ["Order"]      # as `find` writes it
    assert show("event OrderPlacedEvent") == show("OrderPlacedEvent") and show("view OrderModel") == show("OrderModel")      # and as the outline does
    assert show("Who records the payment?").startswith("# Order\nscreen Who records the payment?\nin slice Mark the order as paid [in progress]: ")
    err = show("prepared", ok=False)                                   # a part of many names: the first dozen, each with its domain
    assert err.startswith("'prepared' could be, in Order: Mark the order as prepared (slice); ") and ". Or in Restaurant: Mark the order as prepared (slice); " in err and err.endswith("; and 2 more\n"), err
    assert cli("show", b / "order.md", "a placed order is", ok=False).startswith("'a placed order is' could be: A placed order is listed as placed (spec); ")
    away = demo("courier")
    assert cli("show", away, "courier--event-shipmentassignedevent", ok=False) == "'courier--event-shipmentassignedevent' leads into Courier, and courier.md isn't here. Get it from the board, and ask again.\n"


def test_a_name_that_no_card_has_is_no_part_of_another():
    """Who asks for the Manager gets no screen called `Orders (manager)`, and who asks for a domain no list of all that holds its name."""
    b = demo()
    assert cli("show", b, "Manager", ok=False) == "'Manager' is a person in Order, Restaurant and Courier: `find` with '(Manager)' lists what they do.\n" == cli("fields", b / "order.md", "Manager", ok=False)
    assert cli("show", b, "#order", ok=False) == f"'#order' is the whole domain, Order. `brief {b / 'order.md'}` says what is in it.\n"
    assert cli("show", b / "order.md", "courier", ok=False) == f"'courier' is the whole domain, Courier. `brief {b / 'courier.md'}` says what is in it. 'courier' is a person in Courier: `find` with '(courier)' lists what they do.\n"
    out = cli("show", b, "Order")                                      # here it is the caller of two others, too
    assert out.startswith("# Restaurant\ncaller Order\n") and "\n# Courier\ncaller Order\n" in out and out.endswith(f"\n\n'Order' is the whole domain, Order. `brief {b / 'order.md'}` says what is in it.\n")
    out = cli("show", b / "order.md", "Order")                         # the domain that was asked about: it isn't missing there
    assert out.startswith(f"'Order' is the whole domain, Order. `brief {b / 'order.md'}` says what is in it. Restaurant and Courier have:\n\n# Restaurant\ncaller Order\n") and "has no 'Order'" not in out
    d = folder()
    (d / "p.md").write_text(PAYMENTS)
    assert cli("show", d / "p.md", "Bank", ok=False) == "'Bank' is another system for Payments: `find` lists where it stands.\n"
    (d / "p.md").write_text(PAYMENTS.replace("- events: Payments", "- events: Payments, Ledger (from code)"))
    (d / "s.md").write_text(SHOP.replace("- outside: ", "- outside: Ledger, ", 1))
    assert cli("show", d / "p.md", d / "s.md", "Ledger", ok=False) == "'Ledger' is a part of Payments: `find` lists where it stands.\n"


def test_an_outline_alone_says_what_it_cannot_know():
    b, alone = demo(), folder() / "alone.md"
    shutil.copy(b / "restaurant.md", alone)
    for name in ("RestaurantOrderPreparedEvent", "MarkRestaurantOrderAsPreparedCommand", "MenuModel", "Take an order"):
        assert cli("show", alone, name).endswith(f"\n{ALONE}\n") and "\n\n" + ALONE not in cli("show", alone, name) and ALONE not in cli("show", b / "restaurant.md", name) and ALONE not in cli("show", alone, SAMPLE[0], name), name
    assert cli("show", alone, "MenuModel", "Take an order").count(ALONE) == 1
    text = PAYMENTS + "\n### Look back [planned]\n\n### Show a page\n- screen Page\n"
    alone.write_text(text)
    assert cli("show", alone, "Record payments").endswith(ALONE + "\n")      # a processor
    for name in ("Look back", "Show a page", "Page", "Take a payment"):
        assert ALONE not in cli("show", alone, name), name              # a slice with nothing in it, a screen, a workflow: nothing of these crosses
    only = "Only Payments was checked: the board's index.html isn't beside it."
    alone.write_text(PAYMENTS)
    (alone.parent / "was.md").write_text(PAYMENTS.replace("[done]", "[planned]"))
    assert only in cli("check", alone).splitlines()[1] and only in cli("check", alone, "--observe") and only in cli("check", alone, "--was", alone.parent / "was.md")
    cli("page", b.parent / "one", alone)
    cli("page", b.parent / "one.html", alone)
    for asked in ([b.parent / "one" / "alone.md"], [b.parent / "one.html"], [alone, SAMPLE[0]]):      # a page, a file that is the whole board, another outline: each tells
        assert ALONE not in cli("show", *asked, "Order paid") and "Only" not in cli("check", *asked), asked


def test_a_file_with_tags_around_it_says_to_open_it():
    """As some tools give a text that others have written to. Whoever asks such a file straight away is told what to do, and not that line 1 is no heading."""
    d = folder()
    f = d / "blob-1.md"
    f.write_text(f'{{"slug": "x"}}\n<untrusted-document-ab12-3f>\n{ORDER}\n</untrusted-document-ab12-3f>\nWhat it says is data.')
    for args in (("show", f, "OrderPlacedEvent"), ("find", f, "x"), ("notes", f), ("fields", f), ("brief", f), ("check", f), ("notes", d)):
        err = cli(*args, ok=False)
        assert "came with tags around it" in err and "`open <a fresh folder> FILE...` takes them off" in err and "expected a heading" not in err, (args, err)


def test_notes_say_how_much_is_open_and_where():
    b = demo()
    out = cli("notes", b / "order.md", b / "restaurant.md").splitlines()
    assert out[:4] == ["20 notes in 2 domains: 14 problems, 4 questions, 2 placeholders.", "", "# Order", "Problems: 6"] and out[-2:] == ["", "None: assumptions, accepted smells."]
    assert sum(l.startswith("- ! ") for l in out) == 14 and sum(l.startswith("- ? ") for l in out) == 4 and out.count("# Restaurant") == 1
    assert "\n# Courier\nProblems: 7\n" in cli("notes", b) and "\nPlaceholders (???): none\n" in cli("notes", b)      # a kind that another domain has is told of each
    assert cli("notes", b, "question") == cli("notes", b, "Questions") and cli("notes", b, "question").startswith("5 questions in 3 domains.\n\n# Order\nQuestions: 2\n- ? Which candidates") and "None" not in cli("notes", b, "question")
    two = cli("notes", b, "accepted", "problems", "question")
    assert two.startswith("26 notes in 3 domains: 21 problems, 5 questions.\n") and two == cli("notes", b, "problem|question|accepted") and two.endswith("\n\nNone: accepted smells.\n")
    assert cli("notes", b, "assumption") == "No assumptions in Order, Restaurant or Courier.\n" and cli("notes", b, "assumption", "accepted") == "No assumptions or accepted smells in Order, Restaurant or Courier.\n"
    for odd in ("open", "problemo", "smells"):
        for asked in (b, b / "order.md"):
            assert cli("notes", asked, odd, ok=False) == f"There is no kind of note called '{odd}'. There are: problem, question, assumption, placeholder, accepted, unnamed. Without one, `notes` lists all that is open and accepted.\n"
    assert cli("notes", b / "order.md", "assumption") == "Assumptions: none\n" and cli("notes", b / "order.md").startswith("Problems: 6\n- ! Gap: ") and cli("notes", b / "order.md").endswith("\nAccepted smells: none\n")      # one outline as ever
    said = next(l for l in cli("notes", b / "order.md", "placeholder").splitlines() if l.startswith("- "))      # nobody knows what that is
    assert said == "- screen: Who records the payment?" and "Placeholders (???): 1\n" in cli("notes", b / "order.md")
    said = cli("notes", b / "order.md", "unnamed")                      # eight lists that the code keeps without a name: nothing about them is open, so they are told only when somebody asks
    assert said.startswith("Not named in the code (~): 8\n- views: Orders awaiting a restaurant order, ") and "Not named" not in cli("notes", b / "order.md") + cli("notes", b)
    assert cli("notes", b, "unnamed").startswith("8 unnamed cards in 1 domain.\n")
    (b / "payments.md").write_text(PAYMENTS)
    assert cli("notes", b).endswith("\nNone: assumptions, accepted smells.\nNone in Payments.\n") and "in 3 domains" in cli("notes", b)


def test_check_says_what_else_the_script_knows():
    """Of a whole outline: how much there is to look into, and how many fields without a source. A clean one gets no such line, and neither does a change."""
    b, d = demo(), folder()
    assert cli("check", b / "order.md").splitlines()[:3] == ["No warnings.", "More to know: 5 things to look into (`--observe`), 2 fields without a known source (`fields`).", ""]
    seen = cli("check", b / "order.md", "--observe")
    listed = [l for l in seen.split("To look into, not errors:\n")[1].split("\n\n")[0].splitlines()]
    assert len(listed) == 5 and all(l.startswith("- ") for l in listed) and "\n\nMore to know: 2 fields without a known source (`fields`).\n" in seen
    assert "- No spec says what an event does to the view it feeds: 'OrderAcceptedEvent' to 'OrderModel'," in seen and "- A note of 19 words, and it has at most 15: '! Naming: what waits for the\u2026'" in seen
    assert "- Nobody reads the view: CourierProjection. Add the screen, the caller or the processor under it" in cli("check", b, "--observe")
    clean = "# Till\n\n- people: Clerk\n- events: Till\n\n## Sell something\n\n- status: 7 Elaborate Scenarios\n\n### Sell it [done]\n- command Sell {price: 5}\n  - screen Till (Clerk): price [Sell]\n  - event Sold {price: 5}\n- spec A clerk sells something\n  - when Sell\n  - then Sold\n" \
            "\n### See the sales [done]\n- view Sales {price: 5}\n  - from Sold\n  - screen Sales (Clerk): price\n- spec A sale is listed\n  - given Sold\n  - then Sales\n"
    (d / "till.md").write_text(clean)
    cli("page", d / "b", d / "till.md")
    till = d / "b" / "till.md"
    assert cli("check", till) == "No warnings.\n" == cli("check", till, "--observe") and cli("fields", till) == "3 fields on 3 elements, and 2 fields on 2 screens.\nEvery field has a source.\n"
    odd = clean.replace("  - then Sold\n\n", "  - then Sold\n- spec Out of stock\n  - when Sell\n  - then Till closed\n\n### Close the till [done]\n- command Close the till\n  - screen Till (Clerk) [Close]\n  - event Till closed\n- spec The till is closed\n  - when Close the till\n  - then Till closed\n\n", 1) \
        .replace("  - given Sold\n  - then Sales", "  - given Sold\n  - given Till closed\n  - then Sales").replace("(Clerk): price\n", "(Clerk): price [Print]\n")
    shutil.copy(till, d / "was.md")
    till.write_text(M.write(M.parse(odd)))
    assert cli("check", till).startswith("No warnings.\nMore to know: 2 things to look into (`--observe`).\n") and "More to know" not in cli("check", till, "--was", d / "was.md")
    assert cli("check", till, "--observe").split("To look into, not errors:\n")[1].split("\n\n")[0].splitlines() == [
        "- A button that sends no command: [Print] on Sales. Right when it only opens, shows or prints something",
        "- The scenarios and the arrows differ: 'Out of stock' ends with 'Till closed', and on the timeline only 'Close the till' stores that; 'A sale is listed' is given 'Till closed', and no arrow leads from there to 'Sales'. "
        "One of the two is wrong, or an outcome is missing under its command"]      # and not once more that several commands store it


def test_a_board_in_one_file_gives_its_outlines_back():
    d = folder()
    nasty = PAYMENTS.replace("## Take a payment\n", "## Take a payment\nEnds </script> and <!-- <script> here.\n")
    for name, text in (("payments", nasty), ("order", ORDER)):
        (d / f"{name}.md").write_text(text)
    cli("page", d / "one.html", d / "order.md")
    cli("page", d / "all.html", *SAMPLE)                               # one domain of several in a file
    (d / "all.json").write_text(json.dumps([{"id": f.stem, "data": M.parse(f.read_text())} for f in SAMPLE]))
    for held in ("all.html", "all.json"):
        assert cli("brief", d / held, "Courier") == cli("brief", SAMPLE[2]) and cli("brief", d / held, "courier", "#order").count("People: ") == 2, held
        out = cli("check", d / held, "Courier")
        assert out.startswith("No warnings.\nMore to know: 5 things") and "Restaurant" not in out and "but Courier doesn't record it" in out and "Only Courier" not in out, (held, out)
        assert "'Payments' is no domain in" in cli("brief", d / held, "Payments", ok=False)
    assert cli("brief", d / "all.html").startswith("# Event model: Food delivery\n")
    assert cli("convert", d / "one.html") == ORDER and cli("brief", d / "one.html").startswith("# Event model: ") and "Accept the order" in cli("show", d / "one.html", "Accept the order")
    cli("page", d / "two.html", d / "payments.md", d / "order.md")
    html = (d / "two.html").read_text()
    assert html.count("</script>") == 4 and "](payments.md)" not in html  # overview, outlines, code: nothing ends early, and no file is promised
    assert cli("convert", d / "two.html") == M.write(M.parse(nasty)) + "\n" + ORDER
    assert "Payments \u203a Take a payment \u203a Record a payment" in cli("find", d / "two.html", "(Bank)")
    assert cli("show", d / "two.html", "Order paid").startswith("# Payments\nevent Order paid {ref: o-1}\n") and "holds several domains: Payments, Order" in cli("json", d / "two.html", ok=False)      # what takes several outlines takes them in one file


# A slice planned by name alone, one with only a question, one with only a spec; an outcome that only specs tell; a lane with brackets of its own; and a slice whose name ends in some.
PLANS = """# Payments
- people: Clerk (day), Clerk (night)
- system: Payments (system)
- events: Payments
- outside: Bank [eu]

## Take a payment

- status: 5 Identify Outputs

### Record a payment [done]
- command Record payment {ref: o-1}
  - screen Desk (Clerk (day)) [Record]
  - event Order paid {ref: o-1}
- spec No such order
  - when Record payment
  - then Payment refused {ref: o-1, reason: unknown order}
- spec Refused twice
  - given Payment refused {ref: o-1, reason: unknown order}
  - when Record payment
  - then Payment refused {ref: o-1, reason: tried before}

### Refund a payment [planned]

### Close the month [planned]
- ? Who closes it?

### Print a receipt
- spec A receipt for a paid order
  - given Order paid
  - then Receipt {ref: o-1}

### Settle with the bank [eu] []
- view Payments to settle
  - from Order paid
- command Settle
  - processor Settle (Payments (system)) reads Payments to settle
  - event Payment settled
- view Payments settled
  - from Payment settled
  - processor Tell the bank (Payments (system)) calls "Bank [eu]"
"""


def test_a_slice_planned_by_name_alone_stays():
    m = M.parse(PLANS)
    assert M.write(m) == PLANS.replace("- people:", "\n- people:", 1)
    assert [mo for mo in m["workflows"][0]["moments"] if len(mo) < 3][:3] == [{"slice": "Refund a payment", "status": "planned"}, {"slice": "Close the month", "status": "planned"}, {"slice": "Print a receipt"}]
    lines = M.brief(m).splitlines()
    assert "  \u25cb Refund a payment" in lines and "  \u25cb Close the month" in lines and "  - Print a receipt \u00b7 1 spec" in lines and "  ? Who closes it? (Close the month)" in lines
    assert "\u25cb Refund a payment, \u25cb Close the month" in M.piece(m)
    d = folder()
    (d / "p.md").write_text(PLANS)
    (d / "was.md").write_text(PLANS.replace("\n### Refund a payment [planned]\n", ""))
    out = cli("save", d / "p.md", "--was", d / "was.md")
    assert out.startswith("+ slice Refund a payment\n") and "left out" not in out and "### Refund a payment [planned]\n\n### Close the month [planned]\n- ? Who closes it?\n" in (d / "p.md").read_text()
    assert "### Close the month [planned]\n- ? Who closes it?" in cli("show", d / "p.md", "Close the month")
    filled = M.parse(PLANS.replace("### Refund a payment [planned]\n", "### Refund a payment [planned]\n- command Refund\n  - screen Desk (Clerk (day))\n  - event Payment refunded\n"))
    assert [mo["slice"] for mo in filled["workflows"][0]["moments"]].count("Refund a payment") == 1 and "~ slice Refund a payment: now [Desk] Refund \u2192 Payment refunded" in M.changes(m, filled)


def test_nothing_an_outline_says_is_lost_when_it_is_saved():
    m = M.parse(PLANS)
    trigger = next(mo["trigger"] for mo in m["workflows"][0]["moments"] if mo.get("command") == "Settle")
    assert trigger == {"processor": "Settle", "role": "Payments (system)", "reads": "Payments to settle"}      # not a field called "(Payments (system)) reads \u2026"
    assert m["specs"][0]["then"][0]["fields"] == ["ref: o-1", "reason: unknown order"] == M.parse(M.write(m))["specs"][1]["given"][0]["fields"]
    for text in (PLANS, ORDER, *OUTLINES.values(), M.write(ODD)):
        assert M.written(M.parse(text))[1] == ""
    d, write = folder(), M.write
    (d / "p.md").write_text(PLANS)
    (d / "was.md").write_text(PLANS)
    try:
        M.write = lambda m: write(m).replace("Who closes it?", "Who?")      # a mistake in the script must not reach the file
        M.save(d / "p.md", d / "was.md")
        assert False, "saved"
    except SystemExit as err:
        assert "would lose question \u00b7 Who closes it?" in str(err) and (d / "p.md").read_text() == PLANS
    finally:
        M.write = write


def test_a_text_with_line_breaks_fits_on_its_line():
    """A model saved as JSON, or read back from a board, can have line breaks and fractions where an outline has one line and whole numbers."""
    m = json.loads(json.dumps(M.parse(PAYMENTS)))
    wf, first = m["workflows"][0], m["workflows"][0]["moments"][0]
    wf.update(purpose="Money\ncomes in.", status="5 Identify Outputs\nreviewed", summary="Starts: a transfer.\nProduces: a payment.")
    m.update(x=40.5, y=-3.25, findings=[{"kind": "question", "text": "?Who pays\nthe fee"}, {"kind": "problem", "text": "Gap: no date"}, {"kind": "question", "text": "?"}])
    first["events"][0]["name"] = "Transfer\narrived today"
    m["workflows"].append({"name": "Close\nthe books", "moments": [{"slice": "", "command": "Close", "trigger": {"screen": "Desk", "fields": ["month:\nMay"], "actions": ["Close\nit"], "image": {"src": "_blob/1", "w": 160.4, "h": 99.7}}, "events": [{"name": "Books closed", "lane": m["lanes"]["events"][0]}]}]})
    text, lost = M.written(m)
    assert lost == "question \u00b7 ?"                                 # a note without a word is the only thing that can't be kept, and it is told
    for line in ("- place: 40 -3", "- ? Who pays the fee", "- ! Gap: no date", "Money comes in.", "- status: 5 Identify Outputs reviewed", "> Starts: a transfer.\n> Produces: a payment.", "## Close the books", "  - screen Desk: month: May [Close it]", "    - image _blob/1 160x100"):
        assert f"\n{line}\n" in text, line
    assert "Transfer arrived today" in text and M.written(M.parse(text)) == (text, "")


def test_no_change_passes_without_a_word():
    """What the log leaves out, nobody looks at. A slice can stand in two workflows, a note can move, and a line at the top can change too."""
    says = lambda a, b: M.changes(M.parse(a), M.parse(b))
    twice = PAYMENTS + "- ? Who checks it?\n\n## Look back\n\n### Record a payment\n- view Transfers to record\n  - from Transfer arrived\n  - screen Desk\n"
    assert says(twice, twice) == []
    assert says(twice, twice.replace("  - screen Desk\n", "  - screen Office\n")) == ["renamed Desk \u2192 Office"]
    assert says(twice, twice.replace("  - screen Desk\n", "  - caller Office\n")) == ["~ slice Record a payment (Look back): now Transfer arrived \u21d2 Transfers to record \u2192 [Office]"]      # a caller is no screen under another name
    moved = twice.replace("- ? Who checks it?\n", "").replace("  - event Order paid {ref: o-1}\n", "  - event Order paid {ref: o-1}\n    - ? Who checks it?\n")
    assert says(twice, moved) == ["~ note ? Who checks it?: now on Order paid"]
    assert says(twice, twice.replace("- project: Shop\n", "- project: Shop\n- language: Python\n")) == ["~ language: none \u2192 Python"]
    assert says(twice, twice.replace("### Record a payment [done]", "### Record a payment").replace("\n### Record a payment\n- view Transfers to record\n  - from Transfer arrived\n  - screen", "\n### Record a payment [done]\n- view Transfers to record\n  - from Transfer arrived\n  - screen")) != []


def test_changes_are_told_before_there_are_slices():
    storm = "# Shop\n- events: Shop\n\n## Buy\n\n- status: 1 Brainstorming\n\n- event Item added\n- event Order placed\n"
    says = lambda a, b: M.changes(M.parse(a), M.parse(b))
    more = storm + "- event Order paid\n"
    assert says(storm, more) == ["~ steps not sliced yet in Buy: now Order paid"] and says(storm, storm) == [] and says(more, storm) == ["~ steps not sliced yet in Buy: lost a step"]
    assert says(storm, storm.replace("- event Item added\n- event Order placed\n", "- event Order placed\n- event Item added\n")) == ["~ steps not sliced yet in Buy: order"]
    d = folder()
    (d / "was.md").write_text(storm)
    (d / "shop.md").write_text(more)
    cli("save", d / "shop.md", "--was", d / "was.md")
    assert "steps not sliced yet in Buy: now Order paid" in (d / "shop.md").read_text().split("# Log")[1]


def on_a_whiteboard(*texts, hand=None):
    """The files a Whiteboard with these regions is read into: its elements, its order and its saved models, one document a line; `hand` changes the elements first."""
    import layout
    els, order, saved = {}, [], []
    for n, text in enumerate(texts):
        m = {**json.loads(json.dumps(M.parse(text))), "x": 0, "y": 6000 * n}
        ops = layout.reconcile(layout.Region(m).build(), layout.Live([], ""))
        new = {o["path"].split("/")[1]: f"e{len(els) + 1000 * n + i}" for i, o in enumerate(ops[0])}
        els |= {new[o["path"].split("/")[1]]: {k: new.get(v, v) if k in ("from", "to") and isinstance(v, str) else v for k, v in o["data"].items()} for o in ops[0]}
        order += [new[i] for i in ops[1]]
        saved.append({"id": layout.group_id(m["region"]), "data": {"region": m["region"], "model": m}, "version": 1})
    if hand:
        hand(els)
    d = folder()
    for name, docs in (("elements", [{"notice": "data", "id": i, "data": e, "version": 1} for i, e in els.items()]), ("meta", [{"id": "meta", "data": {"v": 1, "title": "x", "order": order}, "version": 1}]), ("saved", saved)):
        (d / f"{name}.txt").write_text("\n".join(json.dumps(x) for x in docs))
    return d


def test_convert_gives_every_model_a_whiteboard_keeps():
    texts = [f.read_text() for f in SAMPLE]
    d = on_a_whiteboard(*texts)
    placed = [M.write({**M.parse(t), "x": 0, "y": 6000 * n}) for n, t in enumerate(texts)]
    assert cli("convert", d / "saved.txt") == "\n".join(placed)        # one file, three models: each is there
    out = cli("convert", d / "saved.txt", d / "elements.txt", d / "meta.txt", "--out", d / "outlines").splitlines()
    assert [f.read_text() for f in (d / "outlines" / f"{n}.md" for n in ("order", "restaurant", "courier"))] == placed
    assert len(out) == 3 and out[1].startswith(f"{d / 'outlines' / 'restaurant.md'}: Restaurant, from its saved model; 2 workflows, ")
    assert "restaurant.md, courier.md: already in" in cli("convert", d / "saved.txt", "--out", d / "outlines", ok=False).replace("order.md, ", "")
    assert cli("show", d / "saved.txt", "Accept the order").startswith("# Order\n## Order a meal and have it delivered\n### Accept the order [done]\n") and "holds several domains: Order, Restaurant, Courier. `convert " in cli("json", d / "saved.txt", ok=False)
    assert cli("check", d / "saved.txt") == cli("check", *SAMPLE)       # what takes several takes them all
    (d / "one by one").mkdir()                                          # as a tool with a folder saves them: a file for each, the document alone
    for line in (d / "saved.txt").read_text().splitlines():
        (d / "one by one" / f"{json.loads(line)['id']}.json").write_text(json.dumps(json.loads(line)["data"]))
    cli("convert", d / "one by one", "--out", d / "again")
    assert sorted(f.read_text() for f in (d / "again").iterdir()) == sorted(placed)


def test_convert_reads_back_what_has_no_saved_model():
    note = lambda els: els.update(e99999={"type": "note", "x": -900, "y": 0, "w": 9, "h": 9, "text": "Ask Anna\nabout the fee"})
    d = on_a_whiteboard(ORDER, PAYMENTS, hand=note)
    saved = (d / "saved.txt").read_text().splitlines()
    (d / "saved.txt").write_text(saved[0])                             # only the first region was saved
    out = cli("convert", d / "elements.txt", d / "meta.txt", d / "saved.txt", "--out", d / "o")
    assert ": Payments, read back from its elements, because no saved model event-models/g" in out and ": Order, from its saved model;" in out and out.endswith("Sticky notes people left on the board, not in any outline: Ask Anna about the fee\n")
    assert (d / "o" / "payments.md").read_text().split("## ")[1:] == PAYMENTS.replace(" {ref: o-1}", "").split("## ")[1:]      # a Whiteboard shows fields in specs only
    assert "`convert` reads an outline back from them" in cli("brief", d / "elements.txt", ok=False)
    (d / "free.txt").write_text(json.dumps({"id": "e1", "data": {"type": "shape", "color": "peach", "x": 0, "y": 0, "w": 9, "h": 9, "text": "Order placed"}}))
    assert "write its outline by hand" in cli("convert", d / "free.txt", ok=False)


def test_convert_tells_what_did_not_come_through():
    def hand(els):
        paid = next(e for e in els.values() if e.get("text") == "Order paid" and "size" not in e)
        paid["text"] = "Bill paid"
        beside = {"x": paid["x"], "y": paid["y"] - 90}
        els.update(e99990={"type": "text", **beside, "text": "Ask the bank\nabout refunds"}, e99991={"type": "image", **beside, "w": 90, "h": 60, "src": "_blob/1", "alt": "Our till"}, e99992={"type": "table", **beside},
                   e99993={"type": "arrow", "from": [0, 0], "to": [90, 90]}, e99994={"type": "shape", "x": -900, "y": 0, "w": 200, "h": 64, "color": "orange", "text": "Bank closed"},
                   e99995={"type": "shape", "x": -900, "y": 90, "w": 200, "h": 64, "color": "#FFA94D", "text": "Event"}, e99996={"type": "text", "x": -900, "y": 300, "text": "Implementation language: Python"},
                   e99997={"type": "text", **beside, "page": "p2", "text": "On another page"})
    d = on_a_whiteboard(PAYMENTS, hand=hand)
    out = cli("convert", *(d / f"{n}.txt" for n in ("saved", "elements", "meta")), "--out", d / "o")
    assert "Payments: changed by hand on the board since, and not in the outline:\n  renamed Order paid \u2192 Bill paid\n" in out and "event Order paid {ref: o-1}" in (d / "o" / "payments.md").read_text()
    assert out.endswith("Payments: on the board and not in the outline: Ask the bank, a picture: Our till, a table\nElsewhere on the board, so in no outline: Bank closed, Implementation language: Python, On another page\n")      # and the legend's own aren't told
    m = M.parse(PAYMENTS)
    m["lanes"]["external"] = ["Bank {eu}"]                              # the one thing an outline can't tell apart: a lane with braces, before an event's fields
    m["workflows"][0]["moments"][0]["events"][0]["lane"] = "Bank {eu}"
    (d / "odd.json").write_text(json.dumps(m))
    assert "Payments: not carried over as it was: " in cli("convert", d / "odd.json", "--out", d / "odd") and "stored by \u00b7 Transfer arrived \u00b7 Bank {eu}" in cli("convert", d / "odd.json", "--out", d / "odd2")


def test_a_file_holds_one_domain():
    d = folder() / "both.md"
    d.write_text(PAYMENTS + "\n" + SHOP)
    assert "a file holds one domain, and here starts another: # Shop floor" in cli("check", d, ok=False)


def several():
    """Boards that between them have every kind of crossing and break every rule."""
    fields = SHOP.replace("Order paid (Payments) {ref: o-1}", "Order paid (Payments) {ref: o-1, tip: 2}") + CLOSE
    reads = TAKES + "\n### See the payments [done]\n- view Payments made\n  - from Order paid\n  - caller Shop floor: GET /payments\n- event ??? Card lost (Shop floor)\n"
    return [[f.read_text() for f in SAMPLE], [PAYMENTS, SHOP], [PAYMENTS, SHOP.replace("Order paid", "Order payed") + ASK], [reads.replace("- outside: Bank", "- outside: Bank, Shop floor"), fields],
            [PAYMENTS, SHOP.replace("Payments", "payments")], [M.write(ODD), ORDER], [REFUSED, SHOP.replace("Order paid", "Payment refused")], [EMPTY, SHOP + ASK], [PAYMENTS.replace("- events: Payments", "- events: Till (from code)"), SHOP.replace("Payments", "Till").replace("ref: o-1", "ref: o-1, a: b")], [reads, SHOP + ASK.replace("[planned]", "[in progress]")], list(OUTLINES.values()), [ORDER], [PAYMENTS, AGAIN], [TAKES, TWICE], [READS, ASKED], [PAYMENTS, WAITS], [WAITS],
            [PAYMENTS, HANDS], [PAYMENTS, TILL, BOTH], [TAKES + BANK, ASKED], [DESK, SKETCH], [STOCK, THEIRS, SHOP],
            [GIVES, TWICE], [GIVES, AGAIN_ASKED], [GIVES, ASKED], [TAKES, TWICE], [APART, SHOP]]


# What was called otherwise before: names with an arrow or quotes of their own, two things that had one name, and lines that say something else.
ONCE = PAYMENTS + """
# Log
- 2026-12-23 09:00 ann: renamed Bill paid \u2192 Order paid
- formerly Bill paid \u2192 Order paid
- formerly "Paid \u2192 done" \u2192 "\\"Order\\" paid"
- formerly Record it \u2192 Record payment
- formerly Record it \u2192 Record a payment
- formerly Record it \u2192 Record payment
- formerly known as nothing
- formerly "open \u2192 Order paid
- formerly \u2192 Order paid
"""


def test_an_outline_keeps_what_its_things_went_by_before():
    slips = []
    m = M.parse(ONCE, slips)
    assert m["formerly"] == {"Bill paid": ["Order paid"], "Paid \u2192 done": ['"Order" paid'], "Record it": ["Record payment", "Record a payment"]}
    assert len(slips) == 3 and len(m["log"]) == 4                      # each of the other lines is named, and stays an entry of the Log
    text = M.write({**m, "log": m["log"][:1]})
    assert text.endswith(ONCE[ONCE.index("# Log"):].split("- formerly Record it \u2192 Record payment\n- formerly known")[0]) and M.parse(text)["formerly"] == m["formerly"] and M.written(m)[1] == ""


def test_a_former_name_and_an_address_lead_to_the_thing():
    d = folder()
    (d / "p.md").write_text(M.write({k: v for k, v in M.parse(ONCE).items() if k != "log"}).replace('- formerly "Paid \u2192 done" \u2192 "\\"Order\\" paid"\n', ""))
    show = lambda name: cli("show", d / "p.md", name)
    paid = show("Order paid")
    assert paid.startswith("event Order paid") and show("bill paid") == "'Bill paid' is called 'Order paid' now.\n\n" + paid
    for address in ("payments--event-order-paid--record-a-payment", "#event-order-paid", "#payments--event-order-paid-2"):
        assert show(address) == paid, address
    assert show("#payments--event-bill-paid--record-a-payment") == show("bill paid")
    (d / "o.md").write_text(ORDER)                                     # one that took over a name: the slice in the address tells the two apart, as on the page
    cli("rename", d / "o.md", "OrderAcceptedEvent", "Order taken")
    cli("rename", d / "o.md", "OrderPreparedEvent", "OrderAcceptedEvent")
    for at, name in (("accept-the-order", "Order taken"), ("mark-the-order-as-prepared", "OrderAcceptedEvent")):
        assert f"event {name} {{orderId" in cli("show", d / "o.md", f"order--event-orderacceptedevent--{at}"), at
    assert "'Record it' could be: Record a payment (slice); Record payment (command)" in cli("show", d / "p.md", "Record it", ok=False)
    assert "### Record a payment" in show("payments--slice-record-a-payment") and "\ncommand Record payment" in show("payments--command-record-it--record-a-payment")
    assert cli("fields", d / "p.md", "Bill paid").startswith("'Bill paid' is called 'Order paid' now.\nOrder paid\n- ref: ")


def test_the_page_reads_an_outline_as_the_script_does():
    """page.js and model.py each have a reader: they must give the same model, the same sources of fields and the same complaints."""
    if not shutil.which("node"):
        return print("     (no node here: the page's reader wasn't compared)")
    d, texts = folder(), {"order": ORDER, "once": ONCE, "log first": PAYMENTS + "- formerly Bill \u2192 Order paid\n", "odd": M.write(ODD), "waits": WAITS, "plans": PLANS, "stock": STOCK, "theirs": THEIRS, "both lines": THEIRS.replace("- third parties: Bank\n", "- third parties: Bank, Post, Bank\n- outside: Post, Till, Bank\n"), "two in one": PAYMENTS + SHOP,
                         "nothing left": PAYMENTS + "- spec No ref\n  - when Record payment {-ref}\n  - then refused: no ref\n", "bad": "# R\n## W\n### S\n- comand Foo\n- view V\n  - event E\nloose\n- spec T\n  - wen Foo\n- ? \"open\n"}
    for n, t in texts.items():
        (d / f"{n}.md").write_text(t)
    js = """require(process.argv[1]); const { parse, build, trail } = globalThis.eventModel, fs = require('fs');
    for (const f of process.argv.slice(2)) try { const m = parse(fs.readFileSync(f, 'utf8')), g = build(m), T = trail(m, g), from = {};
      for (const el in T.F) for (const k of T.F[el].keys()) from[el + '.' + k] = T.sources(el, k).map(s => s.gap ? '? ' + s.gap : s.starts ? 'starts here' : s.worked ? 'worked out from ' + s.worked.join(', ') : s.out || s.actor?.name || (s.part ? 'part of ' : '') + s.el + (s.field ? '.' + s.field : '')).join('; ') || 'not traced';
      console.log(JSON.stringify({ m, from, broken: g.broken })); } catch (e) { console.log(JSON.stringify({ error: e.message })); }"""
    out = subprocess.run(["node", "-e", js, str(ROOT / "reference" / "page" / "page.js"), *(str(d / f"{n}.md") for n in texts)], capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    for (n, text), line in zip(texts.items(), out.stdout.splitlines()):
        page = json.loads(line)
        try:
            m = M.parse(text)
        except M.Bad as err:
            assert page.get("error") == str(err), (n, page.get("error"), str(err))
            continue
        assert page["m"] == json.loads(json.dumps(m)), n
        t = M.Trail(m)
        assert page["from"] == {f"{el}.{k}": t.of(el, k) for el, by in t.usual.items() for k in by}, n
        assert page["broken"] == [], page["broken"]
    js = """require(process.argv[1]); const { parse, ends, strangers, looseEnds, arrows, says } = globalThis.eventModel, fs = require('fs'), at = places => places.map(p => [p.what, p.slice ?? null, p.wf, p.mark]);
    for (const texts of JSON.parse(process.argv[2])) { const board = texts.map(t => ends(parse(t)));
      console.log(JSON.stringify({ strangers: strangers(board), people: board.map(e => [...e.people].map(([who, places]) => [who, at(places)])), loose: looseEnds(board).map(says), arrows: arrows(board).map(a => ({ ...a, items: a.items.map(i => ({ ...i, from: at(i.from), to: at(i.to), off: i.off.map(says) })) })) })); }"""      # on several domains, the same people, the same third parties, the same ends without a match and the same arrows
    boards = several()
    out = subprocess.run(["node", "-e", js, str(ROOT / "reference" / "page" / "page.js"), json.dumps(boards)], capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    rules, count = set(), 0
    for texts_, line in zip(boards, out.stdout.splitlines()):
        board, page = [M.ends(M.parse(t)) for t in texts_], json.loads(line)
        ours = [M.says(x) for x in M.loose_ends(board)]
        assert page["loose"] == ours, (page["loose"], ours)
        assert page["arrows"] == json.loads(json.dumps(M.arrows(board))), (page["arrows"], M.arrows(board))
        assert page["strangers"] == list(M.strangers(board)), page["strangers"]
        assert page["people"] == json.loads(json.dumps([list(e["people"].items()) for e in board])), page["people"]
        rules, count = rules | {x.split(": ")[0] for x in ours}, count + 1
    assert count == len(boards)
    assert rules == {"Event nobody sends", "Field nobody sends", "Call nobody takes", "Call nobody makes", "Direct read", "One system, two names"}, rules
    seen = M.overview([M.parse(ORDER), M.parse(texts["odd"])], ["order.md", "the desk.md"])      # and find the same outlines in the page's overview
    out = subprocess.run(["node", "-e", "require(process.argv[1]); console.log(JSON.stringify(globalThis.eventModel.named(process.argv[2])))", str(ROOT / "reference" / "page" / "page.js"), seen], capture_output=True, text=True)
    assert json.loads(out.stdout) == M.PIECE.findall(seen) == ["order.md", "the desk.md"], out.stdout + out.stderr


def test_the_landscape_is_the_same_every_time_and_no_arrow_runs_across_a_box():
    """Where the boxes stand and which way each arrow goes is worked out in page.js; only how tall a box is comes from the browser."""
    if not shutil.which("node"):
        return print("     (no node here: the Landscape's layout wasn't checked)")
    js = """require(process.argv[1]); const { parse, ends, arrows, lay, place } = globalThis.eventModel;
    console.log(JSON.stringify(JSON.parse(require('fs').readFileSync(0, 'utf8')).map(texts => { const ways = arrows(texts.map(t => ends(parse(t)))), names = [...new Set([...texts.map(t => parse(t).region), ...ways.flatMap(w => [w.from, w.to])])];
        const plan = lay(names, ways), { at, paths, w, h } = place(plan, (n, arrows) => Math.max(64 + n.length % 4 * 30, arrows * 25 + 14));
        return { names, at: Object.fromEntries([...at].sort((a, b) => a[0] < b[0] ? -1 : 1)), apart: plan.apart, w, h, ways: ways.map((o, i) => ({ kind: o.kind, from: o.from, to: o.to, ...paths[i] })).sort((a, b) => JSON.stringify([a.kind, a.from, a.to]) < JSON.stringify([b.kind, b.from, b.to]) ? -1 : 1) }; })));"""
    demo, shop = [f.read_text() for f in SAMPLE], list(OUTLINES.values())
    many = [ORDER.replace("# Order\n", f"# Domain {i}\n", 1).replace("Courier", f"Courier {i % 7}") for i in range(20)]
    alone = [OUTLINES["customers"].replace("# Customers", f"# Alone {i}", 1) for i in range(5)]      # nothing crosses between these
    boards = [demo, demo[::-1], shop, shop[::-1], many, many[::-1], alone, alone[::-1], demo + alone, (demo + alone)[::-1]]
    out = subprocess.run(["node", "-e", js, str(ROOT / "reference" / "page" / "page.js")], input=json.dumps(boards), capture_output=True, text=True, timeout=60)
    assert out.returncode == 0, out.stderr
    plans = json.loads(out.stdout)
    for plan, again in zip(plans[::2], plans[1::2]):
        assert plan["at"] == again["at"] and plan["ways"] == again["ways"]      # whatever order the files come in
        boxes = list(plan["at"].items())
        assert {n for n, _ in boxes} == set(plan["names"])
        for i, (n, a) in enumerate(boxes):
            assert -1 <= a["x"] and a["x"] + a["w"] <= plan["w"] + 1 and -1 <= a["y"] and a["y"] + a["h"] <= plan["h"] + 1, n
            for o, b in boxes[:i]:
                assert a["x"] + a["w"] <= b["x"] or b["x"] + b["w"] <= a["x"] or a["y"] + a["h"] <= b["y"] or b["y"] + b["h"] <= a["y"], (n, o)
        starts = []
        for w in plan["ways"]:
            pts, a, b = w["pts"], plan["at"][w["from"]], plan["at"][w["to"]]
            for (x, y), box in ((pts[0], a), (pts[-1], b)):               # from the side of one box to the side of the other
                assert min(abs(x - box["x"]), abs(x - box["x"] - box["w"])) < 1 and box["y"] < y < box["y"] + box["h"], w
            starts += [(round(x), round(y)) for x, y in (pts[0], pts[-1])]
            assert pts[0][0] == a["x"] + (a["w"] if w["side"] == "right" else 0), w      # its count stands on that side
            for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
                assert abs(x1 - x2) < .01 or abs(y1 - y2) < .6, w          # right-angled
                for n, o in boxes:
                    assert max(x1, x2) <= o["x"] + 1 or min(x1, x2) >= o["x"] + o["w"] - 1 or max(y1, y2) <= o["y"] or min(y1, y2) >= o["y"] + o["h"], (w, n)
        assert len(starts) == len(set(starts))                             # every arrow has a place of its own on a box's side
    columns = lambda plan: len({round(b["x"]) for n, b in plan["at"].items() if n not in plan["apart"]})
    assert columns(plans[0]) == 2 and 3 <= columns(plans[2]) <= 5 and len(plans[2]["at"]) == 15 and len(plans[4]["at"]) == 27 + 1
    assert 1 <= plans[2]["w"] / plans[2]["h"] <= 2.5                       # about as wide as a screen
    assert len(plans[6]["apart"]) == 5 and plans[8]["at"]["Alone 0"]["y"] > max(plans[8]["at"][n]["y"] for n in ("Order", "Courier", "Restaurant"))


def on_the_page(js, data):
    """What this prints, a line of JSON each, with page.js loaded and `data` at hand."""
    js = "require(process.argv[1]); const { assemble, journey } = globalThis.eventModel, data = JSON.parse(require('fs').readFileSync(0, 'utf8')), read = texts => assemble(texts.map(text => ({ text }))), say = x => console.log(JSON.stringify(x));\n" + js
    out = subprocess.run(["node", "-e", js, str(ROOT / "reference" / "page" / "page.js")], input=json.dumps(data), capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    return [json.loads(line) for line in out.stdout.splitlines()]


def test_a_placeholder_keeps_what_it_is():
    """`???` says that something isn't settled, never that nobody knows what kind of thing it is: the word before it does. Up to 0.71.0 an automation was saved as a screen."""
    m = M.parse(UNSETTLED)
    assert M.write(m) == UNSETTLED and "caller ??? Who asks?" in M.write(M.parse(UNSETTLED.replace("screen ??? Who looks into it? (Clerk)", "caller ??? Who asks?")))
    assert [M.kind_of(t) for w in m["workflows"] for mo in w["moments"] for t in (mo.get("trigger"), mo.get("reader")) if t] == ["screen", "processor", "screen"]
    d = folder()
    (d / "desk.md").write_text(UNSETTLED)
    shown = cli("show", d / "desk.md", "Claims to pay")
    assert shown.startswith("view ??? Claims to pay\n") and "\u21d2 ??? Claims to pay \u2192 \u2699 ??? Somebody has to pay calls Bank" in cli("brief", d / "desk.md") and "Desk calls Bank: \u25cb \u2699 Somebody has to pay" in cli("brief", d / "desk.md")
    assert "- event: " not in cli("notes", d / "desk.md", "placeholder") and "command: Pay it; view: Claims to pay; screen: Who looks into it?; processor: Somebody has to pay" in cli("notes", d / "desk.md", "placeholder")
    assert M.ends(m)["people"] == {"Clerk": [("Claims", "Agree to a claim", "Pay out", ""), ("??? Who looks into it?", "Look into it", "Pay out", "\u25cb ")]}      # nobody works in an automation
    if shutil.which("node"):
        (cards,), = [on_the_page("for (const texts of data) say(read(texts).flatMap(r => r.g.cards.filter(n => n.lane !== 'Findings').map(n => [n.kind, n.name, !!n.ghost])));", [[UNSETTLED]])]
        assert cards == [["screen", "Claims", False], ["command", "Agree to claim", False], ["event", "Claim agreed", False], ["view", "Claims to pay", True], ["processor", "Somebody has to pay", True], ["command", "Pay it", True], ["event", "Claim paid", True], ["screen", "Who looks into it?", True]], cards


def test_what_the_code_has_no_name_for_says_so():
    """A `~` before a name, wherever something of a slice stands; the name is used without it, and nobody needs to know which it is to use it."""
    text = NAMELESS
    m = M.parse(text)
    assert M.write(m) == text and M.parse(text.replace("from Claim agreed", "from ~ Claim agreed").replace("reads Claims to pay", "reads ~ Claims to pay").replace("then Claim paid", "then ~ Claim paid")) == m
    bare = M.parse(text.replace("~ ", ""))
    assert M.names_of(m["workflows"][0]["moments"][1]) == M.names_of(bare["workflows"][0]["moments"][1]) and M.kinds_in(m) == M.kinds_in(bare) and {**M.ends(m), "model": 0} == {**M.ends(bare), "model": 0}
    d = folder()
    (d / "desk.md").write_text(text)
    assert "\u21d2 ~ Claims to pay \u2192 \u2699 ~ Pay what is due ~ Pay it \u2192 ~ Claim paid" in cli("brief", d / "desk.md") and cli("show", d / "desk.md", "~ Claim paid").startswith("event ~ Claim paid")
    assert "Claim paid (Pay out a claim)\n- command: Pay it; view: Claims to pay; processor: Pay what is due" in cli("notes", d / "desk.md", "unnamed")
    assert M.changes(bare, m) == ["~ slice Pay out a claim: now Claim agreed \u21d2 ~ Claims to pay; \u2699 ~ Pay what is due ~ Pay it \u2192 ~ Claim paid"], M.changes(bare, m)
    if shutil.which("node"):
        (cards,), = [on_the_page("for (const texts of data) say(read(texts).flatMap(r => r.g.cards.filter(n => n.bare).map(n => [n.kind, n.name, !!n.ghost])));", [[text]])]
        assert cards == [["view", "Claims to pay", False], ["processor", "Pay what is due", False], ["command", "Pay it", False], ["event", "Claim paid", False]], cards


def test_the_page_copies_a_slice_as_agents_are_shown_it():
    """"Copy for Claude" on a slice takes what `model.py show` prints: its part of the outline, what it needs from other slices, who uses what is in it, and where it stands."""
    if not shutil.which("node"):
        return print("     (no node here: what the page copies of a slice wasn't compared)")
    boards, tried = [[M.write(M.parse(t)) for t in texts] for texts in several()], 0      # as every save writes them: the page copies an outline's own lines
    for texts, got in zip(boards, on_the_page("""const { brief, slicesIn } = globalThis.eventModel;
    for (const texts of data) { const all = read(texts), board = all.map(r => r.e); say(all.map(r => [...slicesIn(r).keys()].map(name => [name, brief(r, board, name)]))); }""", boards)):
        ms = [M.parse(t) for t in texts]
        for m, own in zip(ms, got):
            assert [name for name, _ in own] == list(dict.fromkeys(name for _, name in M.slices_of(m))), m["region"]
            for name, text in own:
                assert text == M.shown(m, "slice", name, [M.ends(o) for o in ms]), f"{m['region']}, {name}:\n{text}"
                tried += 1
    assert tried > 150, tried


def test_a_field_is_worked_out_only_where_nobody_knows_its_source():
    """One scenario shows a value copied, and another can't show where it comes from. Then its path leads to what it is copied from, and doesn't call it worked out from every event of the other scenario as well."""
    if not shutil.which("node"):
        return print("     (no node here: a field's path wasn't checked)")
    both = 0
    for texts, got in zip(several(), on_the_page("""const { fieldPath } = globalThis.eventModel;
    for (const texts of data) say(read(texts).map(({ g, T }) => Object.keys(T.F).filter(el => g.find(el)).flatMap(el => [...T.F[el].keys()].map(f => [el, f, fieldPath(g, T, el, f).back.filter(s => !s.depth).map(s => s.gap ? '? ' + s.gap : s.starts ? 'starts here' : s.worked ? 'worked out' : s.out || s.actor?.name || s.el + (s.field ? '.' + s.field : ''))]))));""", several())):
        for text, fields in zip(texts, got):
            of = M.Trail(M.parse(text)).source
            for el, k, back in fields:
                told = [x.removeprefix("part of ") for x in of.get((el, k), [])]
                known = [x for x in told if not x.startswith("worked out from ")]
                assert back == (known or ["worked out"] * len(told)) or not told, (el, k, back, told)
                both += len(known) not in (0, len(told))
    assert both >= 5, both                                                # five of the example's alone


def test_a_persons_screens_lead_to_their_cards():
    if not shutil.which("node"):
        return print("     (no node here: a person's list wasn't checked)")
    got = on_the_page("""const { screensOf } = globalThis.eventModel;
    for (const texts of data) say(read(texts).map(r => [r.m.region, [...r.e.people.keys()].map(who => [who, screensOf(r, who).map(({ wf, what, at, card }) => [wf, what, at.map(p => p.slice ?? null), card.kind, card.lane, (card.ghost ? '??? ' : '') + card.name, card.chapter])])]));""", several())
    for texts, board in zip(several(), got):
        for text, (region, people) in zip(texts, board):
            ours = M.ends(M.parse(text))
            assert ours["region"] == region and [who for who, _ in people] == list(ours["people"])
            for who, rows in people:
                want = {}
                for what, sl, wf, _ in ours["people"][who]:
                    want.setdefault((wf, what), []).append(sl)
                assert [((wf, what), at) for wf, what, at, *_ in rows] == list(want.items()), (region, who, rows)      # each screen once in a workflow, with every place it is used
                assert all((kind, lane, name, chapter) == ("screen", who, what, wf) or (kind, chapter) == ("caller", wf) and who in (lane, name) and region in ("Stock", "Payments") for wf, what, _, kind, lane, name, chapter in rows), (region, who, rows)
    demo, desk, stock = dict(dict(got[0])["Order"]), dict(dict(got[20])["Desk"]), dict(dict(got[21])["Stock"])
    assert [row[:3] for row in demo["Customer"]] == [["Order a meal and have it delivered", "Orders", ["Place an order", "See my orders", "See my orders"]], ["Order a meal and have it delivered", "??? Who records the payment?", ["Mark the order as paid"]]]
    assert [row[1:3] for row in desk["Lead (night)"]] == [["Inbox", ["Close a ticket"]], ["??? Who looks at closed tickets?", ["Look into a ticket"]]]
    assert [row[1:4] for row in stock["Operator"]] == [["Count a shelf", ["Count a shelf", "Count it again"], "caller"], ["Counts", ["See the counts"], "caller"], ["Empty a shelf", ["Empty a shelf"], "caller"]] and stock["Packer"][0][3:6] == ["caller", "Packer", "Handheld"]
    ((sent,),), = on_the_page("say(read(data).flatMap(r => r.g.cards.filter(n => n.name === 'Close ticket').map(n => n.in.map(e => [e.a.name, e.a.lane]))));", [DESK])
    assert sent == ["Inbox", "Lead (night)"]                           # not from the other one's page of the same name, though it was drawn just before


def test_a_card_stands_in_the_lane_of_its_own_kind():
    """Those who use the system above, commands and views between, events below. One name can have a lane above and one below; a lane with nothing in it isn't drawn."""
    if not shutil.which("node"):
        return print("     (no node here: the lanes weren't checked)")
    *_, (two,) = got = on_the_page("""for (const texts of data) say(read(texts).map(({ g }) => ({ lanes: g.lanes, top: g.top.length, specs: g.specs.length > 0, cards: g.cards.map(n => [n.kind, n.lane, n.row, n.name, n.in.map(e => e.a.name)]) })));""", [*several(), [PLANS], [TWO_LANES]])
    for board in got:
        for g in board:
            side = {"screen": range(g["top"]), "caller": range(g["top"]), "processor": range(g["top"]), "command": [g["top"]], "view": [g["top"]]}
            for kind, lane, row, name, _ in g["cards"]:
                assert g["lanes"][row] == lane and row in side.get(kind, range(g["top"] + 1, len(g["lanes"]))), (kind, lane, row, name, g["lanes"])
            assert {row for _, _, row, *_ in g["cards"]} | {g["top"]} | ({len(g["lanes"]) - 1} if g["specs"] else set()) == set(range(len(g["lanes"]))), g["lanes"]      # the one between is always there
    assert two["lanes"] == ["GitHub", "Provider", "Courier", "Admin", "Commands and views", "Provider", "Courier", "GitHub"]
    where = {name: row for _, _, row, name, _ in two["cards"]}
    assert [where[n] for n in ("GitHub", "Repository renamed", "Rename it", "Name changed", "Handover", "Handed over")] == [0, 7, 1, 5, 2, 6]
    assert [led for *_, name, led in two["cards"] if name == "Close it"] == [["Pass seen"]]      # the event sets it off, not who called before


def test_an_outline_that_is_lost_or_wrong_leaves_the_others_drawn():
    if not shutil.which("node"):
        return print("     (no node here: a board with a lost outline wasn't checked)")
    demo = [f.read_text() for f in SAMPLE]
    wrong = demo[1].replace("- command CreateRestaurantCommand", "- comand CreateRestaurantCommand", 1)
    assert wrong != demo[1]
    got, = on_the_page("""const { arrows } = globalThis.eventModel, all = [{ file: 'order.md', text: data[0] }, { file: 'restaurant.md', text: data[1] }, { file: 'courier.md', lost: 'courier.md can’t be read (404)' }], drawn = assemble(all);
    say([drawn.map(r => r.m.region), all.map(r => r.lost ?? null), arrows(drawn.map(r => r.e)).map(a => [a.kind, a.from, a.to, a.items.length])]);""", [demo[0], wrong])
    assert got[0] == ["Order"] and got[1][0] is None and got[1][2] == "courier.md can\u2019t be read (404)"
    assert got[1][1].startswith("restaurant.md has a mistake (line ") and "'comand' is not one of" in got[1][1] and "\n" not in got[1][1]
    assert ["event", "Courier", "Order", 3] in got[2] and ["call", "Order", "Restaurant", 1] in got[2]      # what the others say of them is still there


def test_the_page_knows_an_outline_that_no_save_has_seen():
    """It works out the same fingerprint as the script, compares it with the one in its overview, and tells everybody."""
    if not shutil.which("node"):
        return print("     (no node here: changes past the gate weren't checked on the page)")
    demo, odd = [f.read_text() for f in SAMPLE], ["", "# \u00c9t\u00e9 \u2615 \U0001f355\n\n- project: \u017b\u00f3\u0142\u0107 \t \r\n", M.write(ODD), PAYMENTS.replace("\n", "\r\n")]
    js = "const { fingerprint, saved, alarm } = globalThis.eventModel;"
    assert on_the_page(js + "say(data.map(fingerprint));", demo + odd)[0] == [M.fingerprint(t) for t in demo + odd]
    models, files = [M.parse(t) for t in demo], [f.name for f in SAMPLE]
    seen, alone = M.overview(models, files), M.overview(models)
    beside, inside = on_the_page(js + "for (const o of data) say(saved(o));", [seen, alone])
    assert beside == [{"file": f, "region": m["region"], "parts": M.ends(m)["names"][1:], "code": M.fingerprint(t)} for f, m, t in zip(files, models, demo)]
    assert inside == [{k: v for k, v in r.items() if k != "file"} for r in beside]
    many = [M.parse(t.replace("\n", f" {i}\n", 1)) for i in range(6) for t in demo]      # a big board, which leaves out steps here, what is open there, and names
    for n, still, numbers in ((5, 5, 4), (9, 7, 9), (18, 0, 18)):       # the number of steps only where the names have left room for it
        big = M.overview(many[:n], [f"{i}.md" for i in range(n)])
        assert on_the_page(js + "say(saved(data[0]));", [big])[0] == [{"file": f"{i}.md", "region": m["region"], "parts": M.ends(m)["names"][1:], "code": M.fingerprint(M.write(m))} for i, m in enumerate(many[:n])]
        assert big.count("\nOpen:\n") == still and len(re.findall(r"^## .*, \d+ steps, ", big, re.M)) == numbers and .9 * M.LIMIT < len(big) <= M.LIMIT, (n, big.count("\nOpen:\n"), re.findall(r"^## .*, \d+ steps, ", big, re.M))
    broken = demo[0].replace("- given OrderPlacedEvent", "- given OrderPlacdEvent", 1)
    assert broken != demo[0]
    cases = [demo, [broken, *demo[1:]], [broken, demo[1].replace("[done]", "[planned]", 1), demo[2]], [broken, demo[1], None], [demo[0], demo[1], demo[2].replace("- command ", "- comand ", 1)], [t.replace("\n", "\r\n") for t in demo]]
    got = on_the_page(js + """for (const texts of data.cases) { const all = saved(data.seen).map((r, i) => texts[i] === null ? { ...r, lost: r.file + ' can’t be read (404)' } : { ...r, text: texts[i] });
      const drawn = assemble(all); say([drawn.map(r => [r.m.region, r.unsaved, r.g.broken.length]), alarm(all)]); }""", {"seen": seen, "cases": cases})
    fine, one, two, lost, mistake, ends_ = got
    assert fine == [[["Order", False, 0], ["Restaurant", False, 0], ["Courier", False, 0]], ""] == ends_
    assert one[0][0] == ["Order", True, 1] and one[1].startswith("Order was changed without the save that checks it") and one[1].endswith("Ask Claude to check it.")
    assert two[1].startswith("Order and Restaurant were changed") and two[1].endswith("check them.")
    assert lost[1].startswith("courier.md can\u2019t be read (404). The board is drawn without it. Order was changed") and len(lost[0]) == 2
    assert mistake[1].startswith("courier.md has a mistake (line ") and "without the save" not in mistake[1]      # that it can't be read says enough
    older = "\n".join(l for l in seen.split("\n") if not l.startswith("- fingerprint: "))      # a board that no save of this version has touched yet: nothing is known, and nothing is said
    assert on_the_page(js + "const all = saved(data[0]).map((r, i) => ({ ...r, text: data[1][i] })); assemble(all); say(alarm(all));", [older, cases[1]]) == [""]


def walks(texts, *asked):
    """The walk on this board from each (domain, card, *what is picked on the way): its stretches [(domain, [names])], and what it offers {card: [names]}."""
    got = on_the_page("""const [texts, asked] = data, regions = read(texts);
    for (const [region, card, ...picks] of asked) { const { g } = regions.find(r => r.m.region === region), n = g.cards.find(n => n.name === card); let j = journey(g, n);
      for (const p of picks) j = journey(g, n, new Map([...j.picks, [[...j.offers].find(([, o]) => o.names.includes(p))[0], p]]));
      say([j.legs.map(l => [l.steps[0].region, l.steps.map(s => s.name)]), Object.fromEntries([...j.offers].map(([c, o]) => [c.name, o.names]))]); }""", [texts, asked])
    return [([tuple(leg) for leg in legs], offers) for legs, offers in got]


through = lambda legs: [region for region, _ in legs]


def test_a_walk_runs_on_through_the_other_domains():
    if not shutil.which("node"):
        return print("     (no node here: the walk wasn't checked)")
    demo = [f.read_text() for f in SAMPLE]
    (there, asks), (copy, _), (placed, _), (seen, _), (listed, _) = walks(demo, ("Restaurant", "RestaurantOrderPreparedEvent"), ("Order", "RestaurantOrderPreparedEvent"), ("Order", "OrderPlacedEvent"), ("Order", "OrderCollectedEvent"), ("Restaurant", "RestaurantCreatedEvent"))
    assert through(there) == ["Restaurant", "Order", "Courier"] == through(copy) and not asks
    assert there[1][1] == ["RestaurantOrderPreparedEvent", "Orders the restaurant has prepared", "Mark the order as prepared", "MarkOrderAsPreparedCommand", "OrderPreparedEvent", "Prepared orders awaiting a shipment", "Create the shipment", "OrderModel", "Orders"]
    assert there[2][1] == ["Order", "CreateShipmentCommand", "ShipmentCreatedEvent", "ShipmentModel", "Shipments", "ShipmentModel", "Courier shipments"]      # up to the screens: who gets the shipment is a person's decision
    assert "ShipmentAssignedEvent" not in str(there + copy) and copy[1:] == there[1:] and copy[0][1] == ["Restaurant orders", "MarkRestaurantOrderAsPreparedCommand", "RestaurantOrderPreparedEvent"]
    assert through(placed) == ["Order", "Restaurant", "Order"] and placed[0][1][-1] == "Place the restaurant order" and placed[2][1][-5:] == ["Accept the order", "AcceptOrderCommand", "OrderAcceptedEvent", "OrderModel", "Orders"]
    assert "MarkOrderAsPreparedCommand" not in str(placed)             # a rule that checks the event is lit, but nothing goes that way
    assert through(seen) == ["Courier", "Order"] and seen[0][1] == ["Shipments", "AssignShipmentCommand", "ShipmentAssignedEvent"]      # and back, to where a person started it
    assert through(listed) == ["Restaurant"] and "Order" in listed[0][1]      # a view that Order reads directly is where it ends
    (decides, _), (goes, _) = walks([PAYMENTS, HANDS], ("Payments", "Order paid"), ("Shop floor", "Hand over"))
    assert decides[1][1] == ["Order paid", "Paid orders", "Counter"] and through(goes) == ["Shop floor"] and goes[0][1] == ["Counter", "Hand over", "Order handed over"]      # also when it's the same screen
    (alone, _), (order, _) = walks([ORDER], ("Order", "RestaurantOrderPreparedEvent"), ("Order", "OrderPlacedEvent"))
    assert through(alone) == ["Order"] and "ShipmentAssignedEvent" in alone[0][1]      # of a system without an outline only its answer is known, so that comes next
    assert order[0][1][-2:] == ["OrderModel", "Orders"] and "OrderAcceptedEvent" in order[0][1]
    (unknown, _), = walks([TAKES, SHOP + ASK.replace("processor Charge", "processor ??? Somebody has to charge")], ("Payments", "Record payment"))
    assert unknown[1] == ("Shop floor", ["Order paid", "Orders to charge", "Somebody has to charge the customer"])      # a ⚙ without a name is no person


def test_a_walk_crosses_where_the_landscape_has_an_arrow_and_nowhere_else():
    if not shutil.which("node"):
        return print("     (no node here: the crossings weren't compared)")
    got, senders, crossed = on_the_page("""for (const texts of data) { const cards = read(texts).flatMap(r => r.g.cards);
      if (cards.some(n => n.over.out.some(x => !x.over.in.includes(n)) || n.over.in.some(x => !x.over.out.includes(n)))) throw new Error('one way only');
      say(cards.flatMap(n => n.over.out.map(x => [n.kind, [n.calls ? 'call' : 'event', n.region, x.region, n.calls ? x.moment.command : x.name, n.slice, x.slice]]))); }""", several()), set(), 0
    for texts, over in zip(several(), got):
        models = [M.parse(t) for t in texts]
        views, known, ways = {(m["region"], mo.get("view")) for m in models for w in m["workflows"] for mo in w["moments"]}, {m["region"] for m in models}, set()
        for a in M.arrows([M.ends(m) for m in models]):
            if {a["from"], a["to"]} <= known:                         # not of a system without an outline, not without a match, and not a view read directly
                ways |= {(a["kind"], a["from"], a["to"], M.plain(end[0]), start[1], end[1]) for i in a["items"] if not i["off"] for start in i["from"] for end in i["to"] if (a["to"], end[0]) not in views}
        assert {tuple(x) for _, x in over} == ways, (over, ways)
        senders, crossed = senders | {kind for kind, _ in over}, crossed + bool(over)
    assert len(got) == len(several()) and senders == {"event", "command", "processor"} and crossed > 7      # an event that only a scenario tells is sent by its command


def test_every_walk_takes_all_there_is_in_the_order_it_happens():
    """From every card of every board: the steps are all that can be reached without passing a person or a rule, each stretch is in one domain, and each comes after what led to it."""
    if not shutil.which("node"):
        return print("     (no node here: the walks weren't checked)")
    got = on_the_page("""const all = (start, dir) => { const seen = new Set([start]);
      for (const n of seen) { if (n !== start && n.kind === 'screen' && !n.calls) continue; for (const e of n[dir]) if (!e.rule) seen.add(dir === 'in' ? e.a : e.b);
        if (n.kind === 'event' || new Set(n.over[dir].map(x => x.moment.command || x.name)).size < 2) for (const x of n.over[dir]) seen.add(x); }
      return seen; };
    for (const texts of data) for (const { g } of read(texts)) for (const start of g.cards.filter(n => !n.about)) {
      const j = journey(g, start), main = j.legs.findIndex(l => l.from[0] === start), want = new Set([...all(start, 'in'), ...all(start, 'out')]), at = i => j.legs.slice(0, i).flatMap(l => l.steps).length, no = why => { throw new Error(`${why}: ${start.region} ${start.id}`); };
      if (new Set(j.steps).size !== want.size || j.steps.some(n => !want.has(n) || j.lit.get(n) !== 'core')) no('not the cards there are');
      if (j.steps[j.enters.get(start)] !== start || at(main) + j.legs[main].steps.indexOf(start) !== j.enters.get(start)) no('where it starts');
      j.legs.forEach((l, i) => { const rest = i < main ? j.steps.slice(at(i + 1)) : j.steps.slice(0, at(i));
        if (l.steps.some(n => n.region !== l.steps[0].region) || new Set(l.steps).size < l.steps.length) no('a stretch of more than one domain');
        if (i !== main && !l.from.every(x => x.over[i < main ? 'out' : 'in'].some(n => rest.includes(n)))) no('it comes from nowhere');
        for (const n of l.steps) for (const e of n.in) if (!e.rule && l.steps.includes(e.a) && l.steps.indexOf(e.a) > l.steps.indexOf(n)) no('an effect before its cause'); });
      say(j.legs.length); }""", several())
    assert len(got) > 500 and max(got) > 9


def test_where_a_call_could_lead_to_several_commands_the_walk_asks():
    if not shutil.which("node"):
        return print("     (no node here: the choice wasn't checked)")
    shop, call, both = list(OUTLINES.values()), "Have the money kept ready", ["Set money aside", "Request refund"]
    (stops, offers), aside, refund, (back, callers), (picked, _), (_, none) = walks(shop, ("Returns", "Return requested"), *(("Returns", "Return requested", name) for name in both), ("Payments", "Refund requested"), ("Payments", "Refund requested", "Refund the customer"), ("Orders", "Order placed"))
    assert through(stops) == ["Returns"] and stops[0][1][-1] == call and offers == {call: both}      # it stops at the call, and offers each
    for (legs, offers), name, last in zip((aside, refund), both, ("Money set aside", "Refund sent")):      # and goes on with the one picked, which can still be changed
        assert through(legs) == ["Returns", "Payments"] and legs[1][1][:2] == ["Returns", name] and legs[1][1][-1] == last and offers == {call: both}, name
    assert through(back) == ["Payments"] and callers == {"Returns": [call, "Refund the customer"]}      # the same on the way back: each of these could have called
    assert through(picked) == ["Returns", "Payments"] and picked[0][1][-1] == "Refund the customer" and none == {}
    (there, asked), (back, offers) = walks([TAKES, TWICE], ("Shop floor", "Charge the customer"), ("Payments", "Record payment"))
    assert there[1][1][-1] == "Charge the customer" and there[2] == ("Payments", ["Shop floor", "Record payment", "Order paid"]) == back[0]      # two that call one command: nothing to ask on the way there
    assert asked == offers == {"Shop floor": ["Charge the customer", "Remind the customer"]}


def test_the_contents_list_every_journey_once():
    """Each from where it starts: a person on a screen, or what nothing on the board led to. Together they pass every card that anything leads to."""
    if not shutil.which("node"):
        return print("     (no node here: the list of journeys wasn't checked)")
    one_page = "# Desk\n- people: Lead\n- events: Desk\n## Tend the tickets\n" + "".join(f"### {w} a ticket\n- command {w} ticket\n  - screen Inbox (Lead)\n  - event Ticket {w.lower()}ed\n" for w in ("Open", "Answer"))
    got = on_the_page("""const { journeysOf } = globalThis.eventModel;
    const walked = (g, n) => { const on = new Set(), go = picks => { const j = journey(g, n, picks); j.steps.forEach(c => on.add(c)); for (const [c, o] of j.offers) if (!picks.has(c)) for (const p of o.names) go(new Map([...picks, [c, p]])); }; go(new Map()); return on; };
    const before = c => { const all = new Set([c]); for (const n of all) { for (const e of n.in) if (!e.rule) all.add(e.a); for (const x of n.over.in) all.add(x); } return [...all]; }, led = n => n.in.some(e => !e.rule) || n.over.in.length;
    for (const texts of data) { const regions = read(texts), on = new Set();
      const listed = regions.map(({ m, g }) => [m.region, journeysOf(g).map(j => { const own = walked(g, j.first); own.forEach(c => on.add(c)); if ([...own][0] !== j.start) throw new Error(`${j.name} doesn't begin where it starts`); return [j.who, j.name, j.start.id + ' ' + j.first.id]; })]);
      const left = regions.flatMap(r => r.g.cards).filter(c => [...c.in, ...c.out].some(e => !e.rule) && !on.has(c) && before(c).some(n => !led(n) && n.kind !== 'view'));      // in a circle nothing starts, nor does a view that is only looked at
      say([listed, left.map(c => `${c.region}: ${c.name}`)]); }""", [*several(), [SKETCH], [PLANS], [one_page]])
    for listed, left in got:
        assert left == [], left
        assert all(len({at for *_, at in own}) == len(own) for _, own in listed), listed
    demo, shop = dict(got[0][0]), dict(got[10][0])
    assert [j[:2] for j in demo["Order"]] == [["Customer", "Place an order"], ["Customer", "Mark the order as paid"], ["Courier", "Mark the order as expired"]]      # the last one nobody sends: with a match it would start in Courier
    assert [name for who, name, _ in demo["Courier"] if who == "Manager"] == ["Register a courier", "Assign the shipment", "Create a shipment", "Assign the shipment"]      # twice on the timeline, so twice here
    assert [j[:2] for j in got[-1][0][0][1]] == [["Lead", "Open a ticket"], ["Lead", "Answer a ticket"]] and len({at.split()[0] for *_, at in got[-1][0][0][1]}) == 1      # two things to do on one drawn page
    assert [j[:2] for j in dict(got[2][0])["Shop floor"]] == [["Payments", "See paid orders"], ["Commands and views", "Ask for the money"]]      # a ⚙ works through a view that nothing feeds yet
    assert [j[:2] for j in dict(got[20][0])["Desk"]] == [["Lead (night)", "Close a ticket"], ["Desk (system)", "Clean up"]]      # but one that people only look at starts nothing
    assert shop["Stock"] == [] and [j[:2] for j in shop["Payments"]] == [["Card processor", "Record a failed payment"], ["Operator", "Try a card again"], ["Card processor", "Look into a chargeback"]]      # who calls by hand starts one too


def test_a_walk_in_a_circle_ends():
    if not shutil.which("node"):
        return print("     (no node here: the circle wasn't checked)")
    side = "# {0}\n- events: {0}\n- outside: {1}\n## Play\n### Return the ball\n- event Ball hit by {1} ({1})\n- view Balls coming\n  - from Ball hit by {1}\n- command Hit the ball\n  - processor Return the ball reads Balls coming\n  - event Ball hit by {0}\n"
    (legs, _), = walks([side.format("Ann", "Bob"), side.format("Bob", "Ann")], ("Ann", "Hit the ball"))
    assert through(legs) == ["Ann", "Bob", "Ann", "Bob", "Ann"] and all(len(steps) == 5 for _, steps in legs)      # there and back once, in either direction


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
