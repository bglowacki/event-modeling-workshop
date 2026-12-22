#!/usr/bin/env python3
"""Tests for reference/model.py and for the page that reads the same outlines. Run: python3 tests/test_model.py  (or pytest tests/)."""
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "reference"))
import model as M  # noqa: E402

ORDER = (ROOT / "examples" / "order-demo" / "order.md").read_text()

# What an outline has to carry without loss: names that hold its own punctuation, every kind of trigger, a slice that comes back in
# another workflow, elements no slice holds yet, a screenshot, placeholders, sources written down.
ODD = {
    "region": "Desk", "project": "Shop", "language": "Python", "x": 0, "y": 40,
    "lanes": {"roles": ["Agent", "Lead, second line"], "processors": "Desk (system)", "events": ["Tickets", "Billing"], "external": ["Mail"]},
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
    assert M.write(M.parse(ORDER)) == ORDER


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


def test_an_agent_reads_little():
    m = M.parse(ORDER)
    brief, one = M.brief(m), M.show(m, "Accept the order")
    assert len(brief) < len(ORDER) / 2 and len(one) < len(ORDER) / 4 and len(M.piece(m).split("\n\n")[0]) < len(ORDER) / 6
    assert "\u25cf Accept the order" in brief and "RestaurantOrderPlacedEvent \u21d2 Orders the restaurant has taken \u2192 \u2699 AcceptOrderCommand \u2192 OrderAcceptedEvent" in brief
    assert "Restaurant \u2192 Order: RestaurantOrderPlacedEvent" in brief
    assert all(f["text"] in brief for f in m["findings"] if f["kind"] != "accepted")


def test_a_slice_comes_with_what_it_needs_and_who_uses_it():
    out = M.show(M.parse(ORDER), "accept the order")
    assert "then refused: the order is no longer waiting for the restaurant" in out
    assert "- OrderPlacedEvent {orderId: o-17" in out and "from slice Place an order" in out      # its contract, though another slice stores it
    out = M.show(M.parse(ORDER), "OrderPreparedEvent")
    assert "stored by: MarkOrderAsPreparedCommand (slice Mark the order as prepared)" in out and "read by: Prepared orders awaiting a shipment" in out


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
    assert t.of("Paid", "order") == "Pay.order" and t.of("Paid", "at").startswith("? Pay doesn") and t.of("Paid", "who").startswith("? Nobody") and "Payed.bank" in t.of("Paid", "bank")


def test_rename_reaches_every_place_and_no_other_name():
    m, n = M.rename(M.parse(ORDER), "OrderPreparedEvent", "Order prepared")
    text = M.write(m)
    assert n > 3 and "RestaurantOrderPreparedEvent" in text and "OrderPreparedEvent" not in text.replace("RestaurantOrderPreparedEvent", "")
    d = folder() / "o.md"
    d.write_text(ORDER)
    assert "already a name" in cli("rename", d, "OrderPreparedEvent", "OrderPlacedEvent", ok=False) and d.read_text() == ORDER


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
    assert "# Log\n- 20" in f.read_text() and " test: ~ slice Accept the order" in f.read_text()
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
    assert "Another domain" not in cli("save", f, "--was", mine / "was.md")
    after = M.overview_beside(f)
    piece = lambda text, name: next(p for p in text.split("\n## [") if p.startswith(name)).strip()
    assert M.PIECE.findall(after) == M.PIECE.findall(before) == ["payments.md", "shop-floor.md", "order.md"]
    assert html.read_text().replace(after, "") == was.replace(before, "")      # the page around it is as it was
    assert piece(after, "Shop floor") == piece(before, "Shop floor") and piece(after, "Order") == piece(before, "Order")
    assert "\u25d0 Record a payment" in piece(after, "Payments") and "Bank \u2192 Payments: Transfer arrived" in piece(after, "Payments")
    cli("rename", f, "Order paid", "Payment recorded")
    assert "Another domain: Shop floor takes in 'Order paid'" in cli("save", f, "--was", mine / "was.md")
    # a copy saved under another name is still the same domain
    shutil.move(f, mine / "working.md")
    cli("save", mine / "working.md", "--was", mine / "was.md")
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
    assert M.PIECE.findall(seen) == ["p.md", "shop-floor.md"] and "- Payments \u2192 Shop floor: Order paid" in seen
    assert "What was it before?" in cli("save", new, ok=False)          # from then on, a change is told from the copy before it
    (d / "alone").mkdir()
    shutil.copy(d / "p.md", d / "alone" / "p.md")
    assert "What was it before?" in cli("save", d / "alone" / "p.md", ok=False)
    assert "No index.html beside it" in cli("save", d / "alone" / "p.md", "--was", d / "p.md")
    (d / "alone" / "index.html").write_text("<!DOCTYPE html><title>made with 0.34.0</title>")
    assert "from an older version" in cli("save", d / "alone" / "p.md", "--was", d / "p.md")
    assert "a file name of its own" in cli("page", d / "x", d / "p.md", d / "alone" / "p.md", ok=False)


def test_mistakes_are_named_with_their_line():
    d = folder() / "bad.md"
    d.write_text("# R\n- people: A\n## W\n### S [done]\n- comand Foo\n- view V\n  - event E\nloose text\n- spec T\n  - wen Foo\n")
    err = cli("brief", d, ok=False)
    assert all(f"line {n}:" in err for n in (5, 7, 8, 10)) and "Traceback" not in err


def test_check_names_what_the_model_does_not_have():
    warnings, _ = M.check(M.parse(ORDER.replace("- given OrderRejectedEvent", "- given OrderRefusedEvent", 1)))
    assert any("OrderRefusedEvent" in w for w in warnings) and M.check(M.parse(ORDER))[0] == []


def test_the_page_is_built_from_the_outlines():
    d = folder()
    (d / "odd.json").write_text(json.dumps(ODD))
    cli("page", d / "b", ROOT / "examples" / "order-demo" / "order.md", d / "odd.json")
    assert sorted(p.name for p in (d / "b").iterdir()) == ["desk.md", "index.html", "order.md", "page.css", "page.js"]
    html = (d / "b" / "index.html").read_text()
    assert "\n## [Order](order.md): 1 workflow, 12 slices (10 done, 2 in progress)" in html and "\n- Mail \u2192 Desk: Mail arrived" in html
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


def test_a_big_board_stays_cheap_to_open():
    d, names = folder(), [f"Domain {i}" for i in range(12)]
    for n in names:
        (d / f"{M.slug(n)}.md").write_text(ORDER.replace("# Order\n", f"# {n}\n", 1))
    cli("page", d / "b", *(d / f"{M.slug(n)}.md" for n in names))
    seen = M.overview_beside(d / "b" / "x")
    assert len(M.PIECE.findall(seen)) == 12 and seen.count("\u25cf Accept the order") >= 12 and len(seen) < M.LIMIT + 1500
    f = d / "b" / "domain-7.md"
    f.write_text(f.read_text().replace("### Accept the order [done]", "### Accept the order [planned]"))
    cli("save", f, "--was", d / "domain-7.md")
    seen = M.overview_beside(f)
    mine = next(p for p in seen.split("\n## [") if p.startswith("Domain 7"))
    assert "\u25cb Accept the order: " in mine and len(M.PIECE.findall(seen)) == 12      # the domain just changed keeps its details


def test_text_is_found_wherever_it_stands():
    d = folder()
    for name, text in (("payments", PAYMENTS), ("order", ORDER)):
        (d / f"{name}.md").write_text(text)
    out = cli("find", d / "payments.md", d / "order.md", "deliveryaddress")
    assert out.splitlines()[0].endswith("lines with 'deliveryaddress':") and "Order \u203a Order a meal and have it delivered \u203a Place an order" in out and "Payments" not in out
    assert "Payments \u203a Take a payment \u203a Record a payment" in cli("find", d / "payments.md", "record a payment")
    assert "Nothing on the board holds 'zebra'." in cli("find", d / "order.md", "zebra")
    assert "`find` looks in fields" in cli("show", d / "order.md", "zebra", ok=False)


def test_a_board_in_one_file_gives_its_outlines_back():
    d = folder()
    nasty = PAYMENTS.replace("## Take a payment\n", "## Take a payment\nEnds </script> and <!-- <script> here.\n")
    for name, text in (("payments", nasty), ("order", ORDER)):
        (d / f"{name}.md").write_text(text)
    cli("page", d / "one.html", d / "order.md")
    assert cli("convert", d / "one.html") == ORDER and cli("brief", d / "one.html").startswith("# Event model: ") and "Accept the order" in cli("show", d / "one.html", "Accept the order")
    cli("page", d / "two.html", d / "payments.md", d / "order.md")
    html = (d / "two.html").read_text()
    assert html.count("</script>") == 3 and "](payments.md)" not in html  # overview, outlines, code: nothing ends early, and no file is promised
    assert cli("convert", d / "two.html") == M.write(M.parse(nasty)) + "\n" + ORDER
    assert "Payments \u203a Take a payment \u203a Record a payment" in cli("find", d / "two.html", "(Bank)")
    assert "holds several domains: Payments, Order" in cli("show", d / "two.html", "Order paid", ok=False)


def test_the_page_reads_an_outline_as_the_script_does():
    """page.js and model.py each have a reader: they must give the same model, the same sources of fields and the same complaints."""
    if not shutil.which("node"):
        return print("     (no node here: the page's reader wasn't compared)")
    d, texts = folder(), {"order": ORDER, "odd": M.write(ODD), "bad": "# R\n## W\n### S\n- comand Foo\n- view V\n  - event E\nloose\n- spec T\n  - wen Foo\n- ? \"open\n"}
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
    seen = M.overview([M.parse(ORDER), M.parse(texts["odd"])], ["order.md", "the desk.md"])      # and find the same outlines in the page's overview
    out = subprocess.run(["node", "-e", "require(process.argv[1]); console.log(JSON.stringify(globalThis.eventModel.named(process.argv[2])))", str(ROOT / "reference" / "page" / "page.js"), seen], capture_output=True, text=True)
    assert json.loads(out.stdout) == M.PIECE.findall(seen) == ["order.md", "the desk.md"], out.stdout + out.stderr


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
