#!/usr/bin/env python3
"""Tests for reference/gate.py: what stops a save, and what has to get through. Run: python3 tests/test_gate.py  (or pytest tests/)."""
import collections
import functools
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "reference"), str(ROOT / "tests")]
import gate as G  # noqa: E402
import model as M  # noqa: E402
from careless_edits import careful, edits, harmful, stands  # noqa: E402
from made_up_board import OUTLINES  # noqa: E402

SAMPLE = {f"{n}.md": (ROOT / "examples" / "order-demo" / f"{n}.md").read_text() for n in ("order", "restaurant", "courier")}
MADE_UP = {f"{n}.md": M.write(M.parse(t)) for n, t in OUTLINES.items()}
TILL = """# Till

- project: Shop
- people: Clerk, Manager
- system: Shop (system)
- events: Till
- outside: Bank

## Sell something

- status: 7 Elaborate Scenarios

### Take the money [done]
- command Take money {sale: s-1, amount: 12}
  - screen Counter (Clerk): amount [Paid]
  - event Money taken {sale: s-1, amount: 12}
    - ? Does a tip count?
- spec The clerk takes the money
  - when Take money
  - then Money taken
- spec Nothing was paid
  - when Take money {-amount}
  - then refused: an amount is needed

### See the sales of a day [done]
- view Sales of the day {sale: s-1, amount: 12}
  - from Money taken
  - screen Sales (Manager): sale, amount
- spec One sale
  - given Money taken {amount: 20}
  - then Sales of the day {amount: 20}

### Bring the money to the bank [planned]
- view Money to bring
  - from Money taken
- command Bring money {amount: 12, bag: b-7}
  - processor Bring the money reads Money to bring
  - event Money brought {amount: 12, bag: b-7}
- spec A full bag
  - given Money taken
  - when Bring money
  - then Money brought

### Hear from the bank [planned]
- event Money counted (Bank) {bag: b-7, amount: 12}
- view Counted money {bag: b-7, amount: 12}
  - from Money counted
  - screen Sales (Manager): bag, amount
"""
BOOKS = """# Books

- project: Shop
- people: Accountant
- events: Books
- outside: Till

## Keep the books

- status: 5 Identify Outputs

### See what was sold [done]
- event Money taken (Till) {sale: s-1, amount: 12}
- view Income {sale: s-1, amount: 12}
  - from Money taken
  - screen Ledger (Accountant): sale, amount
"""
SHOP = {"till.md": M.write(M.parse(TILL)), "books.md": M.write(M.parse(BOOKS))}


@functools.lru_cache(maxsize=None)
def ends_of(text):
    return M.ends(M.parse(text))


def stops(files, name, text, remove=(), leave=()):
    """What stands in the way when a board's file gets this text. Empty when nothing does."""
    slips = []
    try:
        new = M.parse(text, slips)
    except M.Bad as err:
        return str(err)
    old = ends_of(files[name])["model"] if name in files else None
    return G.gate(new, slips, [M.ends(new) if n == name else ends_of(t) for n, t in {**files, name: text}.items()], old, remove, leave)


def till(*swaps, files=SHOP, **named):
    """The same for the till, after these texts were swapped for others."""
    text = files["till.md"]
    for a, b in swaps:
        assert text.count(a) >= 1, a
        text = text.replace(a, b, 1)
    return stops(files, "till.md", text, **named)


def told(stop):
    """The lines of an answer that name something."""
    return [l[2:] for l in stop.splitlines() if l.startswith("- ")]


def cli(*args, ok=True):
    out = subprocess.run([sys.executable, str(ROOT / "reference" / "model.py"), *map(str, args)], capture_output=True, text=True)
    assert (out.returncode == 0) == ok, out.stderr or out.stdout
    return out.stdout if ok else out.stderr


def board(files):
    """A board in a folder, and a copy of each outline as it was."""
    d = pathlib.Path(tempfile.mkdtemp())
    for n, t in files.items():
        (d / n).write_text(t)
    cli("page", d / "b", *(d / n for n in files))
    return d / "b", d


# ---- what has to stop, and what has to pass ------------------------------
def test_no_careless_edit_gets_past():
    """One slip at a time, at every place of 13 outlines. What does harm by the look of the text alone is stopped, and nothing else is."""
    wrong, seen = [], collections.Counter()
    for files in (SAMPLE, MADE_UP):
        for name, text in files.items():
            for what, to, new in edits(text):
                harm, stop = harmful(files, name, what, to, new), stops(files, name, new)
                seen[what, harm] += 1
                if harm != bool(stop):
                    wrong.append(f"{name}, {what}: {to}. " + ("Nothing stops it" if harm else f"Stopped for nothing: {stop}"))
                assert stop or M.changes(ends_of(text)["model"], M.parse(new)), f"{name}, {what}: {to}. It passes without a word"
    assert not wrong, f"{len(wrong)} of {sum(seen.values())} judged wrong, such as\n" + "\n".join(wrong[:5])
    assert len({what for what, harm in seen if harm}) == 26 and sum(n for (_, harm), n in seen.items() if harm) > 1700 and sum(n for (_, harm), n in seen.items() if not harm) > 200, seen


EVERYDAY = {                                                          # what a session changes all day: where it stands in the text, and what comes there
    "a status": (r" \[(done|planned|in progress)\]$", lambda g: " [planned]" if g[1] == "done" else " [done]"),
    "a question": (r"^- (command|view) .*$", lambda g: g[0] + "\n  - ? Is this still so?"),
    "a note in other words": (r"^\s*- [!?] .*$", lambda g: g[0] + " Since when?"),
    "a scenario's title": (r"^- spec .*$", lambda g: g[0] + ", again"),
    "a scenario more": (r"^- spec (.*)\n((?:  - .*\n)+)", lambda g: f"{g[0]}- spec {g[1]}, the next day\n{g[2]}"),
    "a field more": (r"^(- command .*\{.*)\}$", lambda g: g[1] + ", note: ring twice}"),
    "a value of its own in a scenario": (r"^  - (given|when) (?!nothing|no events).*[^}]$", lambda g: g[0] + " {remark: by phone}"),
    "what a screen shows": (r"^  - screen ([^:\[\n]*)(: [^\[\n]*?)?( \[.*)?$", lambda g: f"  - screen {g[1].rstrip()}{g[2] or ': one'}, last change [Reload]"),
    "a purpose": (r"^(## .*\n[^\n-].*)$", lambda g: g[1] + " Told anew."),
}
RATED = """

### Rate it [planned]
- command Rate it {score: 5}
  - screen Rating (%s): score [Send]
  - event Rating given {score: 5}
- spec A good score
  - when Rate it
  - then Rating given
- spec No score
  - when Rate it {-score}
  - then refused: no score
- spec Too late
  - when Rate it
  - then Rating closed already {reason: a week has passed}
"""


def test_everyday_edits_pass():
    """At every place where one can be made. None needs a flag."""
    kept, tried = [], collections.Counter()
    for files in (SAMPLE, MADE_UP, SHOP):
        for name, text in files.items():
            m, others = M.parse(text), [t for n, t in files.items() if n != name]
            todo = [(what, text[:g.start()] + new(g) + text[g.end():]) for what, (where, new) in EVERYDAY.items() for g in re.finditer(where, text, re.M)]
            for w in m["workflows"]:
                here = text.index(f"## {w['name']}\n") + 3
                at = min([i for i in (text.find("\n## ", here), text.find("\n# Log", here)) if i > 0] or [len(text)])
                todo.append(("a slice more", text[:at].rstrip("\n") + RATED % (m["lanes"]["roles"] or ["Customer"])[0] + text[at:]))
            known = {x for t in (text, *others) for c in ends_of(t)["crosses"] for x in (c[1], M.plain(c[2]))}      # what another domain knows by its name has to change there too
            todo += [("a name, with `rename`", M.write(M.rename(M.parse(text), n, n + " anew")[0])) for n in M.all_names(m) - known]
            fields = {k for lines in m.get("fields", {}).values() for k in map(M.key_of, lines) if k and not any(f"{k}: " in t for t in others)}
            todo += [("a field, with `rename`", M.write(M.rename(M.parse(text), k, k + "_new")[0])) for k in fields]
            for what, new in todo:
                stop = stops(files, name, new)
                tried[what] += 1
                kept += [f"{name}, {what}: {stop}"] if stop else []
                assert stop or M.changes(m, M.parse(new)), f"{name}, {what}: it passes without a word"
    assert not kept, f"{len(kept)} of {sum(tried.values())} stopped, such as\n" + "\n".join(kept[:4])
    assert len(tried) == len(EVERYDAY) + 3 and min(tried.values()) > 5, tried


STEPS = ("Brainstorming", "The Plot", "The Story Board", "Identify Inputs", "Identify Outputs", "Apply Conway's Law", "Elaborate Scenarios")


def at_step(text, n):
    """An outline as it stood when the workshop had done this step and no other: first events alone, then screens, commands, views, and scenarios last."""
    m = json.loads(json.dumps(M.parse(text)))
    for w in m["workflows"]:
        w["status"], out, seen = f"{n} {STEPS[n - 1]}", [], set()
        for mo in w["moments"]:
            events = [e for e in mo.get("events", []) if n > 2 or e["name"] not in seen]
            seen |= {e["name"] for e in events}
            t, view = mo.get("trigger") or mo.get("reader") or {}, mo.get("view")
            if n > 4:
                out.append(mo)
            elif n == 4 and not view:
                out.append({**mo, **({"trigger": {k: v for k, v in t.items() if k != "reads"}} if t else {})})
            elif n > 2 and t.get("screen"):
                out.append({**({"trigger": t, "events": events} if events else {"reader": t}), **({k: mo[k] for k in ("slice", "status") if k in mo} if n == 4 else {})})
            elif not (n == 4 and view):
                out += [{"events": [e]} for e in events]
        w["moments"] = out[::-1] if n == 1 else out
    return M.write({**m, "findings": [], "log": [], "specs": m.get("specs", []) if n == 7 else [], "fields": {e: l for e, l in m.get("fields", {}).items() if e in M.kinds_in(m)} if n > 3 else {}})


UNSAID = {"restaurant.md": ("MenuModel.menuVersion", "MenuModel.active", "RestaurantOrderModel.state"), "courier.md": ("ShipmentModel.state", "CourierProjection.numberOfActiveOrders")}      # the example is as old as the code: nobody wrote down how these are worked out


def test_a_model_grows_step_by_step():
    """Each step of the workshop puts something in the place of what stood there: a screen above its events, a command between them. That is no loss."""
    for name, text in {**SAMPLE, **MADE_UP, **SHOP}.items():
        steps = [at_step(text, n) for n in range(1, 8)]
        for n, (before, after) in enumerate(zip(steps, steps[1:]), 1):
            stop = stops({name: before}, name, after, leave=UNSAID.get(name, ()) if n == 4 else ())
            assert before != after and not stop, f"{name}, from step {n} to {n + 1}: {stop}"


def test_what_was_so_before_stops_nobody():
    """An outline that came with a mistake can still be worked on. Only what an edit adds counts."""
    broken = SHOP["till.md"].replace("  - from Money taken\n  - screen Sales", "  - from Money takn\n  - screen Sales").replace("- spec One sale", "- spec One sale\n  - given Money forgotten").replace("### Hear from the bank [planned]", "### Hear from the bank [someday]")
    files = {**SHOP, "till.md": broken}
    assert broken != SHOP["till.md"] and len(G.adrift(M.parse(broken))) == 3
    assert till(("### Take the money [done]", "### Take the money [planned]"), files=files) == ""
    assert told(till(("  - given Money taken\n  - when Bring", "  - given Money taekn\n  - when Bring"), files=files)) == ["Unknown name: the spec 'A full bag' uses 'Money taekn', which nothing records; did you mean 'Money taken'?"]


def test_a_sound_outline_has_no_name_that_leads_nowhere():
    for files in (SAMPLE, MADE_UP, SHOP):
        for name, text in files.items():
            around = {n for f, t in files.items() if f != name for n in ends_of(t)["names"]}
            assert G.adrift(M.parse(text), around) == [], name


# ---- one kind of stop after the other ------------------------------------
def test_a_line_that_would_not_come_through_is_named():
    """What the outline says and the model can't hold used to vanish with the save."""
    take = "- command Take money {sale: s-1, amount: 12}\n"
    for a, b, said in (
            ("- outside: Bank\n", "- outside: Bank\n<!-- ask them -->\n", "line 8: a comment doesn't stay in the file"),
            ("- project: Shop\n", "- project: Shop\n- project: Till\n", "line 4: a second `project:`"),
            ("- status: 7 Elaborate Scenarios\n", "- status: 7 Elaborate Scenarios\n- status: reviewed\n", "a second status of this workflow"),
            ("- event Money counted (Bank)", "- event Money counted (Bnak)", "(Bnak) is none of `events:`, `outside:` and `third parties:`"),
            ("screen Sales (Manager)", "screen Sales (Boss)", "(Boss) is none of `people:`"),
            ("  - from Money taken\n", "  - from\n", "`from` names nothing"),
            (take, take.replace("}", ", sale: s-2}"), "'Take money' has the field 'sale' twice"),
            ("  - from Money counted\n", "  - from Money counted\n- event Money taken {sale: s-1}\n", "the fields of 'Money taken' stand at an earlier place already"),
            ("  - screen Counter (Clerk): amount [Paid]\n", "  - screen Counter (Clerk): amount [Paid]\n  - screen Phone (Clerk)\n", "this is sent by someone already"),
            ("  - screen Sales (Manager): sale, amount\n", "  - screen Sales (Manager): sale, amount\n  - screen Phone (Clerk)\n", "this view is read by someone already"),
            ("  - screen Counter (Clerk): amount [Paid]\n", "  - screen Counter (Clerk): amount [Paid]\n    - image _blob/1 4x3\n    - image _blob/2 4x3\n", "a second image of this screen"),
            ("  - then refused: an amount is needed\n", "  - then refused: an amount is needed\n  - then Money taken\n", "a scenario ends one way"),
            ("  - then refused: an amount is needed\n", "  - then refused\n", "refused, but not why"),
            ("  - then refused: an amount is needed\n", "", "the scenario 'Nothing was paid' has no `then`"),
            ("- spec One sale\n", "- spec One sale\n  - ? And two?\n", "a note stands under a slice or an element"),
            ("  - screen Sales (Manager): bag, amount\n", "  - screen Sales (Manager): bag, amount\n\n# Log\n- formerly Cash taken\n", "a former name says what it is called now"),
            ("  - from Money counted\n", "  - from Money counted\n  - from Money counted\n", "'Money counted' feeds this view already"),
            ("### Bring the money to the bank [planned]\n", "### Bring the money to the bank [planned]\n- ? <<What is open>>\n", "a blank of the template is still there: <<What is open>>"),
            (", bag: b-7}\n- spec A full", ", bag: b-7, fee: 3 \u2190 amount, bag}\n- spec A full", "a comma ends a source, so 'bag' would be a field of 'Money brought'. When it belongs to the source, leave the comma out: `\u2190 amount and bag`"),
            ("{-amount}", "{-amuont}", "'Take money' has no field 'amuont' to leave out; did you mean 'amount'?")):
        said_ = till((a, b))
        assert "wouldn't come through:" in said_ and any(said in l for l in told(said_)), f"{b!r}: {said_}"
    m = M.parse(TILL)
    assert M.parse(M.write(m)) == m and "comment" not in M.write(M.parse(TILL + "<!-- a comment -->\n"))      # without the gate, this is how a line got lost


def test_a_name_that_leads_nowhere_is_named():
    brought = "event Money brought {amount: 12, bag: b-7"
    for a, b, said in (
            ("  - from Money counted\n", "  - from Money conted\n", "Unknown name: the view 'Counted money' is fed by 'Money conted', which nothing records; did you mean 'Money counted'?"),
            ("reads Money to bring", "reads Money to carry", "No to-do list: 'Bring the money' in slice 'Bring the money to the bank' reads 'Money to carry', which is no view here"),
            ("  - given Money taken\n  - when Bring", "  - given Cash taken\n  - when Bring", "Unknown name: the spec 'A full bag' uses 'Cash taken', which nothing records"),
            ("  - then Money brought\n", "  - then Money broght\n", "Unknown name: the spec 'A full bag' ends with 'Money broght', which has no place on the timeline; did you mean 'Money brought'?"),
            ("  - when Take money\n", "", "Spec not tied to one element: 'The clerk takes the money' in slice 'Take the money' has no `when`, and 'Money taken' is no view of its slice"),
            ("  - when Bring money\n", "  - when Take money\n", "Spec not tied to one element: 'A full bag' in slice 'Bring the money to the bank' is about 'Take money', which is no command of its slice"),
            ("### Take the money [done]", "### Take the money [dne]", "Unknown status: 'dne' in slice 'Take the money' is none of planned, in progress and done"),
            ("given Money taken {amount: 20}", "given Money taken {amonut: 20}", "Unknown field: the spec 'One sale' gives 'Money taken' a field 'amonut', which it doesn't have; did you mean 'amount'?"),
            (brought, brought + " \u2190 Bring money.bagg", "Unknown field: 'Money brought.bag' comes from 'Bring money.bagg', a field that 'Bring money' doesn't have; did you mean 'bag'?"),
            (brought, brought + " \u2190 Bring mony.bag", "Unknown name: 'Money brought.bag' comes from 'Bring mony.bag', which the model doesn't have; did you mean 'Bring money'?"),
            ("\n### Bring the money", "\n### Order a pickup [planned]\n- view Pickups to order\n  - from Money taken\n  - processor Order a pickup calls Bnak\n\n### Bring the money",
             "Unknown name: 'Order a pickup' in slice 'Order a pickup' calls 'Bnak'; did you mean 'Bank'?")):
        stop = till((a, b))
        assert "leading nowhere:" in stop and said in told(stop), f"{b!r}: {stop}"
    assert till(("  - then Money brought\n", "  - then Bag was stolen {bag: b-7}\n")) == ""      # an outcome that only its scenario tells
    assert till((brought, brought + " \u2190 the label on the bag")) == ""      # a source outside the model


def test_a_name_means_one_thing():
    """Nothing is missing here, and yet the next one who reads the outline takes one thing for another."""
    again = "\n### Tell the clerk [planned]\n- view %s\n  - from Money brought\n  - screen Counter (Clerk)\n"
    for a, b, said in (
            ("\n### Hear from", again % "Money brought" + "\n### Hear from", "Two under one name: 'Money brought' is an event and a view"),
            ("- spec Nothing was paid", "- spec The clerk takes the money", "Two under one name: two specs of slice 'Take the money' are called 'The clerk takes the money'"),
            ("\n### Bring the money", "\n## Sell something\n\n### Bring the money", "Two under one name: two workflows are called 'Sell something'"),
            ("\n### Hear from", again % "Money to Bring" + "\n### Hear from", "One thing, two names: the view 'Money to Bring' in slice 'Tell the clerk' is new; did you mean 'Money to bring'?"),
            ("### Hear from the bank [planned]", "### Journey: from the till to the bank [planned]", "Unclear name: 'Journey: from the till to the bank': a journey isn't written: the page follows the arrows. This makes a slice"),
            ("## Sell something\n", "## Workflow: Sell something\n", "Unclear name: 'Workflow: Sell something': `##` makes a workflow, without the word"),
            ("\n### Hear from", again % "Counter -> Bank" + "\n### Hear from", "Unclear name: 'Counter -> Bank': an arrow isn't written. It follows from what stands under what, and from `from <event>` and `reads <view>`"),
            ("\n### Hear from", "\n### See the sale of a day [done]\n- view Sales of the day\n  - from Money brought\n\n### Hear from", "One thing, two names: the slice 'See the sale of a day' is new; did you mean 'See the sales of a day'?")):
        stop = till((a, b))
        assert "1 name not clear:" in stop and told(stop)[0] == said, f"{b!r}: {stop}"
    assert till(("\n### Hear from", again % "Money to bring" + "\n### Hear from")) == ""      # the same view again
    assert till(("\n### Hear from", again % "Money to brings" + "\n### Hear from"), leave=["Money to brings"]) == ""      # and one that is really another
    assert till(("### See the sales of a day", "### See the sale of a day")) == ""      # nor is a name put right a second one
    ours = "- command Count money\n  - processor Hear from the bank reads Counted money\n  - event Money Counted\n"      # what we make of another system's event may well sound like it
    assert till(("  - screen Sales (Manager): bag, amount\n", ours)) == ""


# ---- what a slice holds --------------------------------------------------
REFUND = """### Refund a sale [planned]
- command Refund sale {sale: s-1}
  - screen Refunds (Clerk): sale [Refund]
  - event Sale refunded {sale: s-1}
- spec The money goes back
  - given Money taken
  - when Refund sale
  - then Sale refunded
"""
LACKS = (                                                             # what was swapped in that slice; the step from which it counts; what the gate says; a name `--open` takes
    ((("  - screen Refunds (Clerk): sale [Refund]\n", ""),), 4, "No trigger: command 'Refund sale' in slice 'Refund a sale'", "Refund sale"),
    ((("  - event Sale refunded {sale: s-1}\n", ""), ("then Sale refunded", "then nothing")), 4, "Broken chain: command 'Refund sale' in slice 'Refund a sale' has no event", "Refund sale"),
    (((REFUND, "### Open the drawer [planned]\n- event Drawer opened\n"),), 4, "Broken chain: Drawer opened in slice 'Open the drawer': our events, but no command stores them", "Drawer opened"),
    ((("- spec The", "- command Void sale {sale: s-1}\n  - screen Refunds (Clerk): sale [Void]\n  - event Sale voided {sale: s-1}\n- spec The"),), 4,
     "Several state changes in one slice: 'Refund a sale' has the commands Refund sale, Void sale", "Refund a sale"),
    ((("screen Refunds (Clerk): sale [Refund]", "processor Refund a sale"),), 5, "No to-do list: processor 'Refund a sale' in slice 'Refund a sale' reads no view", "Refund a sale"),
    (((REFUND, "### See the refunds [planned]\n- view Refunds of the day\n  - screen Refunds (Clerk)\n"),), 5, "No source: view 'Refunds of the day' in slice 'See the refunds' has no feeding event", "Refunds of the day"),
    (((REFUND, "### See the tips [planned]\n- view Tips {sale: s-1, tip: 3}\n  - from Money taken\n  - screen Tips (Clerk): sale, tip\n"),), 5,
     "Untraced field: nothing that feeds the view 'Tips' has the value of 'tip'. Write where it comes from: `tip: 3 \u2190 <event>.<field>`, `\u2190 <how it is worked out>`, or `\u2190 ?` with a question", "Tips.tip"),
    (((REFUND, "### Look around [planned]\n- screen Shop window (Clerk): opening hours\n"),), 5, "Screen without view: 'Shop window' in slice 'Look around' shows data no view provides", "Shop window"),
    (((REFUND, "### Greet [planned]\n- view People to greet\n  - from Money taken\n  - processor Greet\n"),), 5,
     "Broken chain: processor 'Greet' in slice 'Greet' sends no command; draw it as the next moment, or name the domain of yours that it calls (`calls`), where the command stands", "Greet"),
    (((REFUND, "### Tell the bank [planned]\n- view Sales to tell\n  - from Money taken\n  - processor Tell the bank calls Bank\n"),), 5,
     "Broken chain: processor 'Tell the bank' in slice 'Tell the bank' calls Bank, a third party, and no command says what it asks for; draw that as the next moment, with "
     "`processor Tell the bank reads Sales to tell calls Bank` and the event it ends with under it", "Tell the bank"),
    ((("  - given Money taken\n", "  - given Money counted\n"),), 1, "Missing translation: the spec 'The money goes back' in slice 'Refund a sale' has 'Money counted' of Bank as a given; a rule of ours rests on an event of ours, so take theirs in "
     "first: their event, a to-do list, a processor, a command, our event", "Money counted"),
    ((("  - then Sale refunded\n", "  - then Sales of the day\n"),), 1, "Wrong spec form: the spec 'The money goes back' in slice 'Refund a sale' ends with 'Sales of the day', a view; a command's scenario ends with the events it stores", "Sales of the day"),
    ((("  - given Money taken\n", "  - given Refunds\n"),), 1, "Wrong spec form: the spec 'The money goes back' in slice 'Refund a sale' is given 'Refunds', a screen; a scenario is given what happened before, as events, and an automation's its to-do list", "Refunds"),
    (((REFUND, "### See the refunds [planned]\n- view Refunds of the day {sale: s-1}\n  - from Money taken\n  - screen Refunds (Clerk): sale\n- spec One\n  - given Sales of the day\n  - then Refunds of the day\n"),), 1,
     "Wrong spec form: the spec 'One' in slice 'See the refunds' is given 'Sales of the day', a view; a scenario is given what happened before, as events", "One"),
    (((REFUND, "### Hear from the tax office [planned]\n- event Tax set (Tax office) {sale: s-1}\n\n### See what they say [planned]\n- view What they say\n  - from Tax set\n  - from Money counted\n  - screen Post (Clerk)\n"),), 1,
     "Two sources in one translation: the view 'What they say' takes in events of Bank and Tax office; the view of a translation reads one third party", "What they say"),
    (((REFUND, REFUND.replace("  - event Sale refunded", "  - event Sale refunded (Events)")),), 1, "Lane by card type: the lane 'Events' is called after a kind of card; name the people, the system or the part it holds", "Events"),
)


def with_slice(*swaps, step=7):
    """A shop whose till knows a tax office too, and that somebody else runs both that and the bank; and the till with one workflow more, which has come to this step and holds that slice, after these
    texts were swapped in it."""
    text = REFUND
    for a, b in swaps:
        assert a in text, a
        text = text.replace(a, b, 1)
    was = SHOP["till.md"].replace("- outside: Bank\n", "- third parties: Bank, Tax office\n")
    now = was.replace("- events: Till\n", "- events: Till, Events\n") if "(Events)" in text else was
    return {**SHOP, "till.md": was}, now.rstrip("\n") + f"\n\n## Give it back\n\n- status: {step} {STEPS[step - 1]}\n\n{text}"


def test_a_slice_lacks_nothing_its_pattern_needs():
    """Each used to be a warning at most, after the save. Now nothing is saved until it is put right, or somebody says that it stays open."""
    files, sound = with_slice()
    assert stops(files, "till.md", sound) == ""
    for swaps, step, said, name in LACKS:
        files, new = with_slice(*swaps)
        stop = stops(files, "till.md", new)
        assert "that a slice lacks or can't hold:" in stop and said in told(stop), (said, stop)
        assert "A part that nobody can name yet stands there as `??? <what is missing>`, with a question." in stop and "`--open \"<name>\"` for a name that is to stay so for now" in stop, stop
        assert stops(files, "till.md", new, leave=[name]) == "", stops(files, "till.md", new, leave=[name])
        for n in range(1, 8):                                         # a model in the making breaks these on its way
            files, new = with_slice(*swaps, step=n)
            stop = stops(files, "till.md", new)
            assert (said in told(stop)) == (n >= step), (n, said, stop)
        files["till.md"] = new                                        # and where it stood already, it stops nobody
        assert stops(files, "till.md", new.replace("### Take the money [done]", "### Take the money [planned]")) == "", said


LOOK = "### Look for refunds [planned]\n- view Sales to refund {sale: s-1}\n  - from Money taken\n\n"      # the to-do list of a refund that the system gives by itself, in a slice of its own
BY_ITSELF = REFUND.replace("screen Refunds (Clerk): sale [Refund]", "processor Refund a sale reads Sales to refund")
left = lambda files, new, name="till.md": G.to_settle(M.parse(files[name]), M.parse(new), [M.ends(M.parse(new)), *(ends_of(t) for n, t in files.items() if n != name)])      # what a save would leave to look at


def test_an_automation_may_be_two_slices():
    """The method has it as one slice, or as one for the to-do list and one for the command. So either gets through, and only a model that has both ways hears of it, once."""
    said = "Automations are drawn in two ways: in 'Bring the money to the bank' the to-do list and the command are one slice, and in 'Refund a sale' the list has a slice of its own. Both are right. One way throughout is easier to read"
    files, new = with_slice((REFUND, LOOK + BY_ITSELF))
    assert stops(files, "till.md", new) == "" and said in left(files, new)
    apart = lambda t: t.replace("### Bring the money to the bank [planned]\n", "### See what the till holds [planned]\n").replace("- command Bring money", "\n### Bring the money to the bank [planned]\n- command Bring money")
    assert stops({**files, "till.md": apart(files["till.md"])}, "till.md", apart(new)) == "" and not [l for l in left({**files, "till.md": apart(files["till.md"])}, apart(new)) if "two ways" in l]      # one way throughout, the other one
    assert not [l for l in left({**files, "till.md": new}, new + "\n" + (LOOK + BY_ITSELF).replace("refund", "tip").replace("Refund", "Tip")) if "two ways" in l]      # it was so before
    seen = new.replace("  - from Money taken\n\n### Refund a sale", "  - from Money taken\n  - screen Refunds (Clerk): sale\n\n### Refund a sale")
    assert seen != new and stops(files, "till.md", seen) == "" and not [l for l in left(files, seen) if "two ways" in l]      # a list that somebody looks at stands alone anyway
    m = M.parse(new)
    assert "\n- Sales to refund {sale: s-1} from slice Look for refunds\n" in M.shown(m, "slice", "Refund a sale", []) and "Refund a sale: Sales to refund \u2192 \u2699 Refund sale \u2192 Sale refunded" in "\n".join(M.told(m))
    assert "- Sales to refund is read by Refund a sale (slice Refund a sale)" in M.shown(m, "slice", "Look for refunds", [])


def test_a_call_to_a_domain_of_ours_has_its_command_there():
    """Only what we ask a third party for has to stand here. In another domain it stands at the other end, and in a part of ours that isn't modeled yet it will."""
    calls = lambda who: with_slice((REFUND, f"### Tell them [planned]\n- view Sales to tell\n  - from Money taken\n  - processor Tell them calls {who}\n"))
    for who, lacks in (("Bank", True), ("Books", False), ("Cellar", False)):
        files, new = calls(who)
        said = [l for l in told(stops(files, "till.md", new)) if l.startswith("Broken chain")]
        assert bool(said) == lacks, (who, said)
    whole = with_slice((REFUND, "### Tell the bank [planned]\n- view Sales to tell\n  - from Money taken\n- command Tell sale\n  - processor Tell the bank reads Sales to tell calls Bank\n  - event Sale told\n"))
    assert stops(whole[0], "till.md", whole[1]) == ""


def test_a_rule_may_rest_on_another_domain_of_ours():
    """The parts of one system are swimlanes of one blueprint, so what one records may be a `given` in the other. What somebody else's system says is taken in first, whichever outline names it."""
    close = "\n### Close the day [planned]\n- command Close day\n  - screen Ledger (Accountant): day [Close]\n  - event Day closed\n- spec There was a sale\n  - given Money taken\n  - when Close day\n  - then Day closed\n"
    books, new = SHOP["books.md"], SHOP["books.md"].rstrip("\n") + "\n" + close
    assert stops(SHOP, "books.md", new) == ""
    rests = [l for l in left(SHOP, new, "books.md") if l.startswith("A rule rests")]
    assert rests == ["A rule rests on an event of Till: 'There was a sale' is given 'Money taken'. Right between two parts of one system. Where many rules do that, one domain with a swimlane for each part tells the story better "
                     "(PAGE.md -> Merging domains)"]
    more = new.rstrip("\n") + "\n- spec There was none\n  - given Money taken {amount: 0}\n  - when Close day\n  - then refused: nothing was sold\n"
    assert not [l for l in left({**SHOP, "books.md": new}, more, "books.md") if l.startswith("A rule rests")]      # asked once for each domain, and not for each rule
    counted = "\n### Close the till [planned]\n- command Close till\n  - screen Counter (Clerk) [Close]\n  - event Till closed\n- spec The bank has counted\n  - given Money counted\n  - when Close till\n  - then Till closed\n"
    now = SHOP["till.md"].rstrip("\n") + "\n" + counted
    assert stops(SHOP, "till.md", now) == "" and any("Bank has no outline here. Right when it is a part of your own system. When somebody else runs it, it belongs in `third parties:`" in l for l in left(SHOP, now))
    third = {**SHOP, "books.md": books.replace("- outside: Till\n", "- outside: Till\n- third parties: Bank\n")}      # one outline that says so is enough for the board
    assert third["books.md"] != books and [l.split(":")[0] for l in told(stops(third, "till.md", now))] == ["Missing translation"]
    assert not [l for l in left(third, now) if l.startswith("A rule rests")]      # that is said of domains of ours only
    warned = lambda files, name, text: [w.split(":")[0] for w in M.check(M.parse(text), [M.ends(M.parse(text)), *(ends_of(t) for n, t in files.items() if n != name)])[0]]
    assert warned(third, "till.md", now) == ["Missing translation"] and warned(SHOP, "till.md", now) == [] == warned(SHOP, "books.md", new)      # `check` goes by the whole board as well
    wrong = new.replace("- outside: Till\n", "- third parties: Till\n")       # what has an outline here is a domain, whatever another calls it
    assert wrong != new and stops(SHOP, "books.md", wrong) == "" and warned(SHOP, "books.md", wrong) == [] and any(l.startswith("A rule rests on an event of Till") for l in left(SHOP, wrong, "books.md"))
    assert stops({**SHOP, "till.md": now}, "till.md", now.replace("- outside: Bank\n", "- third parties: Bank\n")) == ""      # an edit that only says so finds the rule there, and brings no mistake


def without(text, i):
    """An outline before the slice whose heading stands in line i came: without it, and without what stands elsewhere because of it, a view's `from` or a scenario with its event."""
    lines = text.split("\n# Log")[0].split("\n")
    rest = lines[:i] + lines[next((j for j in range(i + 1, len(lines)) if re.match("#{1,3} ", lines[j])), len(lines)):]
    gone = set(M.kinds_in(M.parse(text))) - set(M.kinds_in(M.parse("\n".join(rest))))
    parts = re.split(r"\n(?=- |#)", "\n".join(rest))                  # a card or a scenario, with what stands under it
    of = lambda l: re.sub(r" \{.*", "", re.sub(r"^\s*- (from|given|when|then) (\?\?\? )?", "", l))
    parts = [part for part in parts if not (part.startswith("- spec ") and gone & set(map(of, part.split("\n"))))]
    return "\n".join(l for l in "\n".join(parts).split("\n") if not (l.startswith("  - from ") and of(l) in gone))


def test_a_sound_slice_goes_in_anywhere():
    """Each slice of 15 outlines, put in as if it were new. What stops it is only what the outline really lacks: an end without a match, or the source of a field that nobody wrote down."""
    tried, known = collections.Counter(), collections.Counter()
    for files in (SAMPLE, MADE_UP, SHOP):
        ends = {M.says(x) for x in M.loose_ends([ends_of(t) for t in files.values()])}
        for name, text in files.items():
            for i in [i for i, l in enumerate(text.split("\n")) if l.startswith("### ")]:
                tried["slices"] += 1
                for l in told(stops({**files, name: without(text, i)}, name, text)):
                    lacks = next((f for f in UNSAID.get(name, ()) if l.startswith("Untraced field: nothing that feeds the view '{}' has the value of '{}'.".format(*f.split(".")))), None)
                    assert lacks or any(l.startswith(e) for e in ends), f"{name}, {text.splitlines()[i]}: {l}"
                    known["field" if lacks else "end"] += 1
    assert tried["slices"] == 100 and known["field"] >= 5 and known["end"] >= 5, (tried, known)


def test_a_step_that_is_done_holds_what_it_needs():
    """The save that moves a workflow's status on asks for all that the step needs."""
    files, before = with_slice(("  - screen Refunds (Clerk): sale [Refund]\n", ""), step=3)
    files["till.md"], after = before, before.replace("- status: 3 The Story Board", "- status: 4 Identify Inputs")
    assert before != after and told(stops(files, "till.md", after)) == ["No trigger: command 'Refund sale' in slice 'Refund a sale'"]


def test_a_part_nobody_can_name_yet_is_a_placeholder():
    """What is missing stands on the board, for everybody to see, and holds up nobody."""
    for swaps in ((("  - screen Refunds (Clerk): sale [Refund]\n", "  - screen ??? Who gives it back? (Clerk)\n    - ? Who may give money back?\n"),),
                  (("  - event Sale refunded {sale: s-1}\n", "  - event ??? What is recorded? {sale: s-1}\n    - ? Do the books need it?\n"), ("then Sale refunded", "then ??? What is recorded?")),
                  (("  - screen Refunds (Clerk): sale [Refund]\n", "  - processor Refund a sale reads Sales to refund\n"), ("- command", "- view ??? Sales to refund\n  - ? Who keeps them?\n  - from Money taken\n- command")),
                  ((REFUND, "### See the refunds [planned]\n- view Refunds of the day {sale: s-1, reason: broken \u2190 ?}\n  - ? Who knows the reason?\n  - from Money taken\n  - screen Refunds (Clerk): sale, reason\n"),)):
        files, new = with_slice(*swaps)
        assert stops(files, "till.md", new) == "", swaps


def test_a_sign_before_a_name_has_to_be_borne_out():
    """`???` says that nobody knows: then somebody has to ask. `~` says that the code does it without a name: then some of it has to be built. What isn't built yet has neither, for its slice says so."""
    screen = "  - screen Refunds (Clerk): sale [Refund]\n"
    files, new = with_slice((screen, "  - screen ??? The one who pays (Clerk)\n"))
    assert "Silent placeholder: 'The one who pays' in" in stops(files, "till.md", new) and "leading nowhere" not in stops(files, "till.md", new)
    for asks in ("  - screen ??? The one who pays (Clerk)\n    - ? Who is that?\n", "  - screen ??? Who pays? (Clerk)\n"):
        files, new = with_slice((screen, asks))
        assert stops(files, "till.md", new) == "", asks
    event = "  - event Sale refunded {sale: s-1}\n"
    files, new = with_slice((event, event.replace("event ", "event ~ ")))
    assert "[planned]" in REFUND and "Unnamed, not built: 'Sale refunded' in" in stops(files, "till.md", new)
    built = new.replace(REFUND.split("\n")[0].replace("Sale refunded", "~ Sale refunded"), REFUND.split("\n")[0].replace("[planned]", "[done]"))
    assert built != new and stops(files, "till.md", built) == ""
    assert stops({**files, "till.md": built}, "till.md", new) == "", "what was built and is planned again keeps its sign"
    for a, b in (("event ~ ", "event ??? "), ("event ~ ", "event ")):  # the same card, whichever of them it has
        now = built.replace(a, b) if b == "event " else built.replace("  - event ~ Sale refunded {sale: s-1}\n", "  - event ??? Sale refunded {sale: s-1}\n    - ? Is it one?\n")
        assert stops({**files, "till.md": built}, "till.md", now) == "" == stops({**files, "till.md": now}, "till.md", built, ("? Is it one?",) if b != "event " else ()), (a, b, stops({**files, "till.md": built}, "till.md", now), stops({**files, "till.md": now}, "till.md", built))


def test_what_a_wrong_name_hid_stops_nobody():
    """A view that is fed by a name that leads nowhere has that to put right. Once it is, what the view lacked all along shows, and the edit didn't bring it."""
    files, new = with_slice((REFUND, "### See the tips [planned]\n- view Tips {sale: s-1, tip: 3}\n  - from Money taken\n  - screen Tips (Clerk): sale, tip\n"))
    files["till.md"] = new.replace("- view Tips {sale: s-1, tip: 3}\n  - from Money taken", "- view Tips {sale: s-1, tip: 3}\n  - from Money takn")
    assert files["till.md"] != new and stops(files, "till.md", new) == "" and len(told(stops(with_slice()[0], "till.md", new))) == 1


def test_a_rule_broken_before_may_change_its_name():
    """What stood there stops nobody, not even when it is called something else now."""
    files, new = with_slice(("  - screen Refunds (Clerk): sale [Refund]\n", ""))
    files["till.md"] = new
    for old, name in (("Refund sale", "Give money back"), ("Refund a sale", "Give it back to them")):
        assert stops(files, "till.md", M.write(M.rename(M.parse(new), old, name)[0])) == "", name
    assert told(stops(files, "till.md", new + REFUND.replace("Refund", "Double").replace("refunded", "doubled").replace("The money goes back", "Twice").replace("  - screen Doubles (Clerk): sale [Double]\n", ""))) == [
        "No trigger: command 'Double sale' in slice 'Double a sale'"]      # but a second one of its kind does, and so does the same one in a second place
    assert told(stops(files, "till.md", new + "\n### Refund a sale [planned]\n- command Refund sale\n  - event Sale refunded\n")) == ["No trigger: command 'Refund sale' in slice 'Refund a sale'"]


def test_each_template_makes_a_slice_that_passes():
    """Filled in, it goes through. With a blank left, or one of its parts gone, it doesn't."""
    fill = {"<<field>>": "sale", "<<example>>": "s-1", "<<the same example>>": "s-1", "<<Person>>": "Clerk", "<<Button>>": "Do it", "<<System>>": "Bank"}
    first = {"<<Event that comes first>>": "Money taken", "<<Event that stands in its way>>": "Money brought", "<<Event that puts something there>>": "Money taken", "<<Event that puts a row on the list>>": "Money taken", "<<Event that takes it away>>": "Money brought"}
    for pattern, parts in (("state change", ("  - screen", "  - event")), ("state view", ("  - from",)), ("automation", ("  - processor", "  - event", "  - from")), ("translation", ("  - processor", "  - event", "  - from"))):
        blank = cli("template", *pattern.split()).split("```")[1].partition("\n")[2]
        text = blank
        for b in M.uniq(re.findall("<<[^<>]*>>", blank)):
            text = text.replace(b, {**fill, **first}.get(b) or b[2:-2])
        text = text.replace("): sale, sale [", "): sale [")
        files, _ = with_slice()
        whole = lambda t: SHOP["till.md"].rstrip("\n") + "\n\n" + t
        assert "<<" in blank and "<<" not in text and stops(files, "till.md", whole(text)) == "", (pattern, stops(files, "till.md", whole(text)))
        assert "a blank of the template is still there: <<example>>" in stops(files, "till.md", whole(text.replace("s-1", "<<example>>", 1))), pattern
        for part in parts:
            lines = text.splitlines(True)
            lines.remove(next(l for l in lines if l.startswith(part)))
            assert stops(files, "till.md", whole("".join(lines))), (pattern, part)
        left = G.to_settle(M.parse(SHOP["till.md"]), M.parse(whole(text)))
        assert left == (["Nothing reads it yet, no view, no scenario's `given` and no other domain: Something done"] if pattern == "state change" else []), (pattern, left)
    assert "| somebody does something, and something is different afterwards | state change |" in cli("template")
    assert "There is no template 'journey'. There are: state change, state view, automation, translation" in cli("template", "journey", ok=False)


def test_what_a_change_leaves_to_look_at():
    """What may be right and may be not is said once, after the save, and holds up nobody."""
    was = M.parse(SHOP["till.md"])

    def asks(*swaps, more=""):
        text = SHOP["till.md"]
        for a, b in swaps:
            assert a in text, a
            text = text.replace(a, b, 1)
        m = M.parse(text.rstrip("\n") + "\n" + more)
        return G.to_settle(was, m, [M.ends(m), ends_of(SHOP["books.md"])])
    assert asks() == [] and asks(("  - ? Does a tip count?\n", "  - ? Does a tip count? And change?\n")) == []
    assert asks(("### Take the money [done]", "### Take the money [planned]")) == []
    still = "Does something else now, and still done: {}. Where the code doesn't have that yet, `[planned]` is right, at every place of the slice (`mark`)".format
    for a, b, sl in (("  - then refused: an amount is needed\n", "  - then refused: an amount is needed\n- spec The till is closed\n  - given Money brought\n  - when Take money\n  - then refused: closed\n", "Take the money"),
                     ("event Money taken {sale: s-1, amount: 12}", "event Money taken {sale: s-1, amount: 12, by: Clerk \u2190 signed-in user}", "Take the money"), ("sale, amount\n- spec One sale", "sale\n- spec One sale", "See the sales of a day"),
                     ("amount [Paid]", "amount [Paid] [Print]", "Take the money")):
        assert asks((a, b))[0] == still(sl), (b, asks((a, b)))
    for a, b in (("an amount is needed", "no amount"), ("screen Counter (Clerk): amount [Paid]", "screen Till (Clerk): sum [Money is in]"), ("- spec One sale", "- spec A sale"), ("  - given Money taken {amount: 20}\n  - then Sales of the day {amount: 20}", "  - given Money taken {amount: 30}\n  - then Sales of the day {amount: 30}")):
        assert asks((a, b)) == [], (b, asks((a, b)))                  # other words for the same step
    one = M.write(M.rename(M.rename(M.parse(SHOP["till.md"]), "Money taken", "Cash received")[0], "Take the money", "Take the cash")[0])
    assert G.to_settle(was, M.parse(one)) == []
    assert asks(more="\n### Take the money [planned]\n- command Take money\n  - screen Counter (Clerk): amount [Paid]\n  - event Money taken\n") == [
        still("Take the money"), "Two states for one slice: Take the money. Give it the same at every place"]
    assert asks(more="\n" + REFUND) == ["Nothing reads it yet, no view, no scenario's `given` and no other domain: Sale refunded"]
    assert asks(more="\n" + REFUND.split("- spec")[0]) == ["No spec yet: Refund sale", "Nothing reads it yet, no view, no scenario's `given` and no other domain: Sale refunded"]
    assert asks(more="\n### See what the bank has [planned]\n- view Money at the bank\n  - from Money counted\n  - screen Bank (Manager): amount\n") == []      # what another system says, only shown, needs no scenario
    assert asks(more="\n### See the bags [planned]\n- view Bags on their way\n  - from Money brought\n- spec A bag\n  - given Money brought\n  - then Bags on their way\n") == [
        "Nobody reads the view: Bags on their way. Add the screen, the caller or the processor under it"]
    assert asks(("  - from Money taken\n  - screen Sales", "  - from Money taken\n  - from Money brought\n  - screen Sales"), ("### See the sales of a day [done]", "### See the sales of a day [planned]")) == [
        "No spec says what an event does to the view it feeds: 'Money brought' to 'Sales of the day'"]
    assert asks(("sale, amount\n- spec One sale", "sale, amount [Print]\n- spec One sale")) == [
        still("See the sales of a day"), "A button that sends no command: [Print] on Sales. Right when it only opens, shows or prints something"]
    assert asks(("### Take the money [done]", "### Take the money [planned]"), ("event Money taken {sale: s-1, amount: 12}", "event Money taken {sale: s-1, amount: 12, taken_at: 10:15}")) == [
        "Starts inside the system: Money taken.taken_at. Right for an id or a time; anything else comes from the command, or needs its source"]
    note = "? Does a tip count, and if it does, who gets it: the clerk who took the money, or all?"
    assert asks(("? Does a tip count?", note)) == [f"A note of {len(note.split()) - 1} words, and it has at most 15: '? Does a tip count, and\u2026'"] and asks(("? Does a tip count?", " ".join(note.split()[:16]))) == []
    assert asks(("? Does a tip count?", "! Gap: " + " ".join(["word"] * 15))) == []
    bags = "\n### See the bags [planned]\n- view %s\n  - ? Since when?\n  - from Money brought\n  - screen Bags (Manager): bag\n- spec A bag\n  - given Money brought\n  - then %s\n"
    assert asks(more=bags % ("Bags", "Bags")) == ["A note on 'Bags' stands where that name comes first, and both a view and a screen have it: call one of them something else"] and asks(more=bags % ("All bags", "All bags")) == []
    b, d = board(SHOP)                                                # `check` says so beforehand, `save` afterwards
    (b / "till.md").write_text((b / "till.md").read_text().replace("amount [Paid]", "amount [Paid] [Open]"))
    said = "\nTo look at, though nothing here stops a save:\n- Does something else now, and still done: Take the money."
    assert said in cli("check", b / "till.md", "--was", d / "till.md") and said in cli("save", b / "till.md", "--was", d / "till.md")
    shutil.copy(b / "till.md", d / "till.md")
    (b / "till.md").write_text((b / "till.md").read_text().replace("Does a tip count?", "Does a tip count too?"))
    assert "\nNothing more to look at.\n" in cli("save", b / "till.md", "--was", d / "till.md")


def after(*swaps, files=SHOP, name="till.md", more=""):
    """What there is to look at after an edit, without the notice that a slice does something else now."""
    text = files[name].rstrip("\n") + "\n" + more
    for a, b in swaps:
        assert a in text, a
        text = text.replace(a, b, 1)
    return [l for l in G.to_settle(ends_of(files[name])["model"], M.parse(text), [ends_of(t) for t in {**files, name: text}.values()]) if not l.startswith("Does something else now")]


DIFFER = "The scenarios and the arrows differ: {}. One of the two is wrong, or an outcome is missing under its command".format
TAKEN = "Taken out of what stood there: {}. Right when that was asked for. Otherwise put it back".format


def test_a_scenario_and_the_arrows_say_the_same():
    """Every name in these scenarios is right by itself, so nothing else sees that they tell another story than the timeline."""
    gone = "\n### See the sales of a day [done]\n- spec A sale that went to the bank\n  - given Money taken\n  - given Money brought\n  - then nothing\n"
    assert after(more=gone.replace("[done]\n", "[done]\n- view Sales of the day\n  - from Money taken\n  - screen Sales (Manager): sale, amount\n")) == [
        DIFFER("'A sale that went to the bank' is given 'Money brought', and no arrow leads from there to 'Sales of the day'")]
    assert after(more=gone.replace("[done]\n", "[done]\n- view Sales of the day\n  - from Money brought\n  - screen Sales (Manager): sale, amount\n")) == []
    assert DIFFER("'The clerk takes the money' ends with 'Money brought', and on the timeline only 'Bring money' stores that") in after(("  - when Take money\n  - then Money taken", "  - when Take money\n  - then Money brought"))
    other = after(("  - when Take money {-amount}\n  - then refused: an amount is needed", "  - when Take money {-amount}\n  - then Money missing"))      # an outcome that only scenarios tell of
    assert not [l for l in other if l.startswith("The scenarios")]
    off = "\n- spec It is at the bank already\n  - given Money taken\n  - given Money brought\n  - then nothing\n"      # its own command stores that, and so takes the row off the to-do list
    assert "processor" in SHOP["till.md"].split("- view Money to bring")[1].split("###")[0] and after(("\n\n### Hear from the bank", off + "\n### Hear from the bank")) == []
    for files in (SAMPLE, SHOP, MADE_UP):
        for name, text in files.items():
            assert G.at_odds(ends_of(text)["model"]) == [], name
    odd = SHOP["till.md"].replace("  - when Take money\n  - then Money taken", "  - when Take money\n  - then Money brought")      # what was so before isn't held against an edit
    assert odd != SHOP["till.md"] and G.at_odds(M.parse(odd)) and after(("- ? Does a tip count?", "- ? Does a tip count, too?"), files={**SHOP, "till.md": odd}) == []


ON_SCREEN = "On a screen, and like no field of what it shows or sends there: {}. What is missing belongs in the view or the command. Right when it only has another name here".format


def test_what_a_screen_shows_is_like_a_field_there():
    """Compared by words, because a screen is written in a person's and a field in the code's."""
    alike = lambda a, b: (lambda x, y: x <= y or y <= x)(G.spoken(a), G.spoken(b))
    for a, b in (("line items", "lineItems"), ("line items", "line_items"), ("Line item", "LINE_ITEMS"), ("id", "restaurantId"), ("restaurant", "restaurantID"), ("my orders and their state", "state"), ("categories", "category"), ("status", "state"),
                 ("sum", "amount"), ("total", "amount"), ("street", "address"), ("city", "deliveryAddress"), ("zam\u00f3wienie", "zam\u00f3wienieId")):
        assert alike(a, b) and alike(b, a), (a, b)
    for a, b in (("shoe_size", "sale"), ("restaurant name", "restaurantId"), ("menus", "menuItemPrice2".replace("menu", "")), ("order number", "orderId"), ("size", "resize")):
        assert not alike(a, b), (a, b)
    odd = lambda *swaps, **more: [l for l in after(*swaps, **more) if l.startswith("On a screen")]
    assert odd(("(Clerk): amount [Paid]", "(Clerk): amount, shoe_size [Paid]")) == [ON_SCREEN("'shoe_size' on Counter")]
    assert odd(("(Manager): sale, amount\n- spec", "(Manager): sale, amount, shoe_size, clerk\n- spec")) == [ON_SCREEN("'shoe_size' on Sales, 'clerk' on Sales")]
    assert odd(("(Manager): sale, amount\n- spec", "(Manager): sale, amount, bag\n- spec")) == []      # another view that the same screen reads has it
    assert odd(("(Clerk): amount [Paid]", "(Clerk): amount: 12, sum [Paid]")) == [] == odd(more="\n### See the bags [planned]\n- view Bags\n  - from Money brought\n  - screen Bags (Manager): shoe_size\n")      # nobody has written this view's fields down
    stood = {**SHOP, "till.md": SHOP["till.md"].replace("(Clerk): amount [Paid]", "(Clerk): amount, shoe_size [Paid]")}
    assert odd(("- ? Does a tip count?", "- ? Does a tip count, too?"), files=stood) == [] == odd(("(Clerk): amount, shoe_size [Paid]", "(Clerk): shoe_size, amount [Paid] [Print]"), files=stood)      # what was so before isn't held against an edit
    assert odd(("(Clerk): amount, shoe_size [Paid]", "(Clerk): amount, shoe_size, hat [Paid]"), files=stood) == [ON_SCREEN("'hat' on Counter")]
    assert odd(("- view Sales of the day {sale: s-1, amount: 12}", "- view Sales of the day {sale: s-1}"), ("  - then Sales of the day {amount: 20}", "  - then Sales of the day")) == []      # Counted money, on the same screen, has an amount
    gone = odd(("- view Counted money {bag: b-7, amount: 12}", "- view Counted money {bag: b-7}"), ("- view Sales of the day {sale: s-1, amount: 12}", "- view Sales of the day {sale: s-1}"), ("  - then Sales of the day {amount: 20}", "  - then Sales of the day"))
    assert gone == [ON_SCREEN("'amount' on Sales")]                   # the field stood there, and the edit took away what it came from
    new = G.to_settle(None, M.parse(stood["till.md"]))
    assert ON_SCREEN("'shoe_size' on Counter") in new and stops(SHOP, "till.md", stood["till.md"]) == ""      # a new domain brings all of it; and it holds up nobody
    b, d = board(SHOP)
    (b / "till.md").write_text((b / "till.md").read_text().replace("amount [Paid]", "amount, shoe_size [Paid]"))
    assert f"\n- {ON_SCREEN(chr(39) + 'shoe_size' + chr(39) + ' on Counter')}\n" in cli("save", b / "till.md", "--was", d / "till.md")
    assert "shoe_size" not in "".join(w for w in M.check(M.parse(stood["till.md"]))[0]) and not any("shoe_size" in x for x in M.check(M.parse(stood["till.md"]))[1])      # never a warning, and `--observe` leaves it to `fields`


def test_a_whole_outline_says_each_thing_once():
    """`check --observe` has what layout.py saw, and what an edit that brought all of it would leave to look at. Both know some of the same."""
    def seen(text, *others):
        board_ = [ends_of(text), *map(ends_of, others)]
        return M.check(board_[0]["model"], board_)[1]
    till, books = SHOP["till.md"], SHOP["books.md"]
    bare, idle, never = "No scenario yet in 'Sell something': Money to bring", "No view and no scenario's given reads: Money brought", "Nothing reads it yet, no view, no scenario's `given` and no other domain: "
    assert seen(till, books) == [bare, idle] and seen(books) == []      # and not once more as "No spec yet" and "Nothing reads it yet"
    two = till.rstrip("\n") + "\n\n" + REFUND + "\n### Refund a sale [done]\n- command Refund sale\n  - screen Refunds (Clerk) [Refund]\n  - event Sale refunded\n"
    twice = "Two states for one slice: Refund a sale. Give it the same at every place"
    assert seen(two, books) == [bare, idle + ", Sale refunded", twice]
    assert seen(two + "\n## Something later\n\n- status: 1 Brainstorming\n\n- event Shop closed\n", books) == [bare, idle + ", Sale refunded", twice]      # each workflow is asked as far as it is, and step 1 for nothing
    assert seen(till + "\n### Open the drawer [planned]\n- event Drawer opened\n", books) == [bare, idle, never + "Drawer opened"]      # one that no command stores, which layout.py leaves out
    slip = till.replace("  - when Take money\n  - then Money taken", "  - when Take money\n  - then Money brought", 1)
    assert seen(slip, books) == [bare, idle, DIFFER("'The clerk takes the money' ends with 'Money brought', and on the timeline only 'Bring money' stores that")]      # not as "stored by several commands" too, which only that scenario says
    rest = "\n### Take the rest [planned]\n- command Take the rest\n  - screen Counter (Clerk) [Rest]\n  - event Money taken\n"
    assert seen(till + rest, books) == [bare + ", Take the rest", "Event 'Money taken' is stored by several commands: Take money, Take the rest", idle]      # here the timeline says it
    warnings, facts = M.check(M.parse(till.replace("- spec One sale\n", "- spec One sale\n  - given Something odd\n")))
    assert warnings == ["Unknown name: the spec 'One sale' uses 'Something odd', which nothing records"] and facts == [bare, idle]
    assert seen(till.replace("? Does a tip count?", "? Does a tip count, and if it does, who gets it: the clerk who took the money, or all?"), books) == [bare, idle, "A note of 19 words, and it has at most 15: '? Does a tip count, and\u2026'"]


def test_a_long_board_is_not_gone_through_for_each_thing_on_it():
    """What is the same for a whole outline is worked out once, not for each step or each thing that crosses. A board of 20 domains with 70 slices each took 9 seconds to check."""
    def asked(n):
        ours = "# Till\n- people: Clerk\n- events: Till\n## Sell\n- status: 7 Elaborate Scenarios\n" + "".join(f"### Sell {i} [done]\n- command Sell {i} {{sum: {i}}}\n  - screen Till (Clerk): sum [Sell]\n  - event Sold {i} {{sum: {i}}}\n- view Sales {i} {{sum: {i}}}\n  - from Sold {i}\n  - screen Sales (Clerk): sum\n" for i in range(n))
        theirs = "# Books\n- events: Books\n- outside: Till\n## Keep\n- status: 5 Identify Outputs\n" + "".join(f"### Keep {i} [done]\n- event Sold {i} (Till)\n- view Income {i}\n  - from Sold {i}\n" for i in range(n))
        board_, seen, real = [ends_of(ours), ends_of(theirs)], collections.Counter(), {(mod, name): getattr(mod, name) for mod, name in ((G, "ends"), (M, "ends"), (M, "usual_fields"))}
        for (mod, name), f in real.items():
            setattr(mod, name, lambda *a, f=f, name=name: (seen.update([name]), f(*a))[1])
        try:
            M.check(board_[0]["model"], board_)
            M.fields(board_[0]["model"])
        finally:
            for (mod, name), f in real.items():
                setattr(mod, name, f)
        return seen
    assert asked(3) == asked(12), (asked(3), asked(12))


def test_what_a_rule_excepts_is_not_put_forward():
    """A view that only shows what another system says needs no scenario, an event that a note keeps on purpose needs no reader, and an outcome that something reads may have its column."""
    seen = lambda text, *others: M.check(ends_of(text)["model"], [ends_of(text), *map(ends_of, others)])[1]
    till, later = SHOP["till.md"], "\n## Something later\n\n- status: 1 Brainstorming\n\n- event Shop closed\n"
    bare, idle = "No scenario yet in 'Sell something': Money to bring", "No view and no scenario's given reads: "
    assert "- view Counted money" in till and seen(till) == [bare, idle + "Money brought"] and seen(till.replace("7 Elaborate Scenarios", "4 Identify Inputs")) == []
    lists = "\n### Answer the bank [planned]\n- view Counts to answer\n  - from Money counted\n- command Answer the bank\n  - processor Answer the bank reads Counts to answer\n  - event Bank answered\n"
    both = "\n### See the bags [planned]\n- view Bags\n  - from Money brought\n  - from Money counted\n  - screen Bags (Manager): bag\n"
    assert seen(till + lists)[0] == bare + ", Counts to answer, Answer the bank" and seen(till + both) == [bare + ", Bags"]      # a to-do list needs one, and so does a view that an event of ours feeds too
    none = "\n### See the tills [planned]\n- view Tills\n  - screen Tills (Manager)\n"
    ours = "\n### Count it here too [planned]\n- command Count the money\n  - screen Counter (Clerk) [Count]\n  - event Money counted\n"
    assert seen(till + none)[0] == bare + ", Tills" and seen(till + ours)[0] == bare + ", Counted money, Count the money"      # and one that nothing feeds yet, or an event that both of us record

    note = "Accepted: {} \u00b7 nothing reads it \u00b7 the auditor asks for it".format
    brought = "  - event Money brought {amount: 12, bag: b-7}\n"
    under = lambda said: till.replace(brought, f"{brought}    - {said}\n")
    assert seen(under(note("Money brought"))) == [bare] == seen(under("Accepted: the auditor asks for it")) and seen(under("? Who reads it?")) == [bare, idle + "Money brought"]
    missing = till.replace("  - then refused: an amount is needed", "  - then Money missing")      # an outcome that only a scenario tells: no line of its own, so the note stands over it
    assert seen(missing) == [bare, idle + "Money brought, Money missing"] == seen(missing + later)      # also while another workflow has only begun
    assert seen(missing.replace("- spec Nothing was paid\n", f"- {note('Money missing')}\n- spec Nothing was paid\n")) == [bare, idle + "Money brought"]
    refund = "\n" + REFUND.replace("  - event Sale refunded {sale: s-1}\n", f"  - event Sale refunded {{sale: s-1}}\n    - {note('Sale refunded')}\n")
    assert "Accepted" in refund and after(more=refund) == [] and seen(till + refund) == [bare, idle + "Money brought"]      # nor after a save

    two = till.replace("  - event Money taken {sale: s-1, amount: 12}\n    - ? Does a tip count?\n", "  - event Money taken {sale: s-1, amount: 12}\n  - event Money missing {sale: s-1}\n") \
        .replace("  - then refused: an amount is needed", "  - then Money missing")
    apart = "Command 'Take money': Money missing never appear in a scenario together with Money taken. Alternative outcomes belong in the specs; the timeline shows one path. " \
        "One that only says that the command was refused is no event: `then refused: <why>`"
    assert seen(two, SHOP["books.md"]) == [apart, bare, idle + "Money brought, Money missing"]
    assert not any("Money missing never" in x for x in seen(two.replace("  - from Money taken\n  - screen Sales", "  - from Money taken\n  - from Money missing\n  - screen Sales")))
    takes = SHOP["books.md"].rstrip("\n") + "\n\n### See what is missing [planned]\n- event Money missing (Till) {sale: s-1}\n- view Losses {sale: s-1}\n  - from Money missing\n  - screen Ledger (Accountant): sale\n"
    assert seen(two, takes) == [bare, idle + "Money brought"]         # another domain goes on from it


def test_what_an_edit_took_out_of_the_rest():
    """One request changes a scenario, and by mistake something beside it. It is said by name, not only somewhere in the list of what changed."""
    for swaps, said in (([("  - given Money taken {amount: 20}\n", "  - given Money brought\n")], "'One sale' is no longer given 'Money taken', but 'Money brought'"),
                        ([("  - given Money taken {amount: 20}\n", "")], "'One sale' is no longer given 'Money taken'"),
                        ([("  - then refused: an amount is needed", "  - then Money taken")], "'Nothing was paid' ends with 'Money taken', and did with a refusal"),
                        ([("  - when Take money\n  - then Money taken", "  - when Take money\n  - then refused: closed")], "'The clerk takes the money' ends with a refusal, and did with 'Money taken'"),
                        ([("(Clerk): amount [Paid]", "(Manager): amount [Paid]")], "the screen 'Counter' in 'Take the money' is for Manager, and was for Clerk"),
                        ([("(Clerk): amount [Paid]", "(Clerk): amount")], "the screen 'Counter' in 'Take the money' no longer has [Paid]"),
                        ([("(Manager): sale, amount\n- spec", "(Manager): sale, total\n- spec")], "the screen 'Sales' in 'See the sales of a day' no longer has amount, but total")):
        assert TAKEN(said) in after(*swaps), (said, after(*swaps))
    two = after(more="\n### See the sales of a day [done]\n- view Sales of the day\n  - from Money brought\n  - screen Sales (Manager): sale, amount\n")
    assert not [l for l in two if l.startswith("Taken out")]         # only added
    for name, text in SAMPLE.items():                                 # an arrow, and a slice that stands in several places
        for g in list(re.finditer(r"^  - from (.*)\n", text, re.M))[:12]:
            left = [l for l in after((text[max(0, g.start() - 90):g.end()], text[max(0, g.start() - 90):g.start()]), files=SAMPLE, name=name) if l.startswith("Taken out")]
            assert left and f"no longer takes in '{g[1]}'" in left[0], (name, g[0], left)
        for g in list(re.finditer(r"^(  - screen .*?\): )[^,\n\[]+, (.*)$", text, re.M)):
            left = after((text[max(0, g.start() - 90):g.end()], text[max(0, g.start() - 90):g.start()] + g[1] + g[2]), files=SAMPLE, name=name)
            assert any("no longer has" in l for l in left), (name, g[0], left)
    slices = re.split(r"^(?=### )", SAMPLE["order.md"], flags=re.M)
    rest = [i for i, s in enumerate(slices) if "\n  - from " in s and "\n- command " not in s and slices.count(s) == 1 and "\n## " not in s]
    assert rest
    for i in rest:                                                    # a whole slice that is gone, the edit has named: nothing is said of its arrows and screens
        text = "".join(slices[:i] + slices[i + 1:])
        name = re.match(r"### (.*?)(?: \[|\n)", slices[i])[1]
        left = G.to_settle(ends_of(SAMPLE["order.md"])["model"], M.parse(text), [])
        assert not [l for l in left if l.startswith("Taken out") and f"in '{name}'" in l and f"### {name}" not in text], (name, left)
    events = SHOP["till.md"].replace("- spec One sale\n", "- spec One sale\n  - given Something odd\n")
    assert not [l for l in after(("  - given Something odd\n", ""), files={**SHOP, "till.md": events}) if l.startswith("Taken out")]      # what stands nowhere any more, the edit has named too
    twice = [l for l in after(("[Paid]", "[Pay]"), files={**SHOP, "till.md": SHOP["till.md"].rstrip("\n") + "\n\n### Take the money [done]\n- command Take money\n  - screen Counter (Clerk): amount [Paid]\n  - event Money taken\n"}) if "[Paid]" in l]
    assert len(twice) == 1 and twice[0].count("[Paid]") == 1
    many = after(*[(a, a.replace("Money taken", "Money brought")) for a in ("  - then Money taken", "  - given Money taken {amount: 20}")], ("amount [Paid]", "sum [Pay]"), ("sale, amount\n- spec", "id, sum\n- spec"))
    assert len([l for l in many if l.startswith("Taken out")]) == 1   # in one line, however many


def test_a_name_changed_in_one_place_is_missed_in_the_others():
    """The old name is no typo of the new one, so only what stood there before gives it away."""
    stop = till(("  - event Money taken {", "  - event Cash received {"))
    for said in ("No source: the view 'Sales of the day' in slice 'See the sales of a day' is fed by 'Money taken', which has no place on the timeline; it is 'Cash received' now",
                 "Unknown name: the spec 'The clerk takes the money' ends with 'Money taken', which has no place on the timeline; it is 'Cash received' now"):
        assert said in told(stop), stop
    assert "gone" not in stop
    bag = {**SHOP, "till.md": SHOP["till.md"].replace("  - then Money brought\n", "  - then Money brought {bag: b-9}\n")}
    assert told(till(("event Money brought {amount: 12, bag: b-7}", "event Money brought {amount: 12, sack: b-7}"), files=bag)) == ["Unknown field: the spec 'A full bag' gives 'Money brought' a field 'bag', which it doesn't have"]


def test_what_is_gone_has_to_be_named():
    t = SHOP["till.md"]
    piece = lambda a, z: t[t.index(a):t.index(z)]
    bring, spec, note = piece("### Bring", "### Hear"), piece("- spec Nothing", "### See"), "    - ? Does a tip count?\n"
    for cut, said, name in ((bring, "slice 'Bring the money to the bank' in 'Sell something', with 1 command, 2 views", None),
                            (spec, "spec 'Nothing was paid' in 'Take the money'", "nothing was paid"),
                            (note, "note '? Does a tip count?' on 'Money taken'", "a tip count"),
                            ("- status: 7 Elaborate Scenarios\n\n", "the status of Sell something", "status of Sell something")):
        stop = till((cut, ""))
        if name:
            assert told(stop) == [said] and "1 thing gone, and the edit doesn't say so:" in stop and '`--remove "<name>"` for each thing that is to go' in stop, stop
            assert till((cut, ""), remove=[name]) == "", name
        else:
            assert len(told(stop)) == 1 and told(stop)[0].startswith("slice 'Bring the money to the bank' in 'Sell something', with "), stop
    counter = ("  - screen Counter (Clerk): amount [Paid]\n", "")
    stop = till(counter)
    assert told(stop) == ["No trigger: command 'Take money' in slice 'Take the money'", "screen 'Counter' in 'Take the money'"], stop      # two things to say here: that it is to go, and that nobody sends the command now
    assert till(counter, remove=["Counter"], leave=["Take money"]) == ""
    assert till((bring, ""), remove=["Bring the money to the bank"]) == ""      # and with it everything that stood in it
    assert "Named for nothing:\n- --remove \"Bring money\": it went with something else; name that" in till((bring, ""), remove=["Bring money"])
    rest = t[:t.index("### See the sales")]                            # a write that stopped half way
    assert [l.split(",")[0] for l in told(stops(SHOP, "till.md", rest))] == ["slice 'See the sales of a day' in 'Sell something'", "slice 'Bring the money to the bank' in 'Sell something'", "slice 'Hear from the bank' in 'Sell something'"]
    assert told(stops(SHOP, "books.md", SHOP["books.md"].replace("  - from Money taken\n", ""))) == ["No source: view 'Income' in slice 'See what was sold' has no feeding event", "arrow 'Money taken \u21d2 Income'"]      # nothing reads that event any more


def test_a_field_with_another_name_and_example_is_asked_about():
    """Nothing says any more that the two are one. So it counts as gone, and the answer names what came."""
    stop = till(("event Money brought {amount: 12, bag: b-7}", "event Money brought {amount: 12, sack: s-9}"))
    assert told(stop) == ["field 'Money brought.bag'"], stop
    assert "When sack is one of these fields under another name, `rename` it first, with its old example, and change that afterwards." in stop, stop
    assert till(("event Money brought {amount: 12, bag: b-7}", "event Money brought {amount: 12, sack: b-7}")) == ""      # with its old example it is known again


def test_a_scenario_that_became_two_goes_on_as_the_one_it_was():
    """Its words tell, not its title: that may well be nearer to the other's."""
    old = SHOP["till.md"].replace("- spec A full bag", "- spec The money is brought to the bank")
    new = old.replace("- spec The money is brought to the bank\n  - given Money taken\n  - when Bring money\n  - then Money brought\n",
                      "- spec The money is brought to the bank late\n  - given Money taken\n  - when Bring money {bag: b-8}\n  - then Money brought {bag: b-8}\n- spec In time\n  - given Money taken\n  - when Bring money\n  - then Money brought\n")
    assert old != new and G.other_names(M.parse(old), M.parse(new))[0] == [("spec", "The money is brought to the bank", "In time")]


def test_what_comes_does_not_hide_what_goes():
    """A slice has many scenarios, notes and fields. A new one is no other name of the one that went in the same edit."""
    t = SHOP["till.md"]
    nothing = t[t.index("- spec Nothing was paid"):t.index("### See")]
    other = "- spec The till is locked\n  - given Money brought\n  - when Take money\n  - then refused: the day is over\n\n"
    assert told(till((nothing, other))) == ["spec 'Nothing was paid' in 'Take the money'"]
    assert till(("- spec Nothing was paid", "- spec An amount is missing")) == ""      # the same scenario under another title
    assert told(till(("    - ? Does a tip count?\n", "    - ! Gap: nobody counts the coins\n"))) == ["note '? Does a tip count?' on 'Money taken'"]
    assert told(till(("  - event Money brought {amount: 12, bag: b-7}", "  - event Money brought {bag: b-7, weather: rain}"))) == ["field 'Money brought.amount'"]
    assert till(("  - event Money brought {amount: 12, bag: b-7}", "  - event Money brought {total: 12, bag: b-7}")) == ""


def test_what_only_moved_or_changed_is_not_gone():
    t = SHOP["till.md"]
    see, bring = (t[t.index(a):t.index(z)] for a, z in (("### See", "### Bring"), ("### Bring", "### Hear")))
    assert till((see + bring, bring + see)) == ""                      # slices in another order
    assert till(("### Bring the money to the bank", "### Take the day's money to the bank")) == ""
    assert till(("screen Counter (Clerk)", "screen Cash desk (Clerk)")) == ""      # one thing in the place of another of its kind
    assert till(("## Sell something\n", "## Sell something over the counter\n")) == ""
    planned = {**SHOP, "till.md": t + "\n### Close the till [planned]\n"}
    assert till(("### Close the till [planned]", "### Close the till for the night [planned]\n- command Close till\n  - screen Counter (Clerk)\n  - event Till closed"), files=planned) == ""
    assert told(till(("### Close the till [planned]", "### Send a receipt [planned]"), files=planned)) == ["slice 'Close the till' in 'Sell something'"]      # that is another one
    alone = {**SHOP, "till.md": t.replace("## Sell something\n", "## Take the money\n")}      # a workflow with the name of its slice
    assert stops(alone, "till.md", M.write(M.rename(M.parse(alone["till.md"]), "Take the money", "Take payment")[0])) == ""
    assert till(("\n### Bring the money", "\n## Bring it to the bank\n\n- status: 7 Elaborate Scenarios\n\n### Bring the money")) == ""      # one workflow becomes two
    drawn = {**SHOP, "till.md": t.replace("  - event Money taken {sale: s-1, amount: 12}\n", "  - event Money taken {sale: s-1, amount: 12}\n  - event Sale refused {reason: no money}\n", 1)}
    outcome = "- spec The customer has no money\n  - when Take money\n  - then Sale refused {reason: no money}\n"
    assert told(till(("  - event Sale refused {reason: no money}\n", ""), files=drawn)) == ["event 'Sale refused' in 'Take the money', with 1 field"]
    assert till(("  - event Sale refused {reason: no money}\n", ""), ("- spec Nothing was paid", outcome + "- spec Nothing was paid"), files=drawn) == ""      # an alternative outcome belongs to its scenario


def test_an_end_that_loses_its_match_stops_the_save():
    """Books takes in what the till records. Neither may forget the other."""
    new = {n: t.replace("Money taken", "Money received") for n, t in SHOP.items()}
    stop = stops(SHOP, "till.md", new["till.md"])
    assert told(stop) == ["Event nobody sends: Books takes in 'Money taken' in slice 'See what was sold', but Till doesn't record it"] and "for now (Money taken)" in stop, stop
    assert stops(SHOP, "till.md", new["till.md"], leave=["money taken"]) == ""
    assert told(stops(SHOP, "books.md", new["books.md"])) == ["Event nobody sends: Books takes in 'Money received' in slice 'See what was sold', but Till doesn't record it"]
    assert stops({**SHOP, "books.md": new["books.md"]}, "till.md", new["till.md"]) == ""      # with the outline at the other end changed beside it, both can be saved
    assert stops({**SHOP, "till.md": new["till.md"]}, "books.md", new["books.md"]) == ""
    tip = SHOP["books.md"].replace("- event Money taken (Till) {sale: s-1", "- event Money taken (Till) {tip: 1, sale: s-1")
    assert told(stops(SHOP, "books.md", tip)) == ["Field nobody sends: Books knows 'Money taken.tip' in slice 'See what was sold', but Till doesn't send it"]      # whatever else is asked about that event


def test_a_domain_that_changes_its_name_is_missed_by_the_others():
    counter = SHOP["till.md"].replace("# Till\n", "# Counter\n").replace("- events: Till\n", "- events: Counter\n")
    assert told(stops(SHOP, "till.md", counter)) == ["'Till' is no name here any more, but Books still uses it: `outside:`, `calls` or `caller`"]
    assert stops(SHOP, "till.md", counter, leave=["Till"]) == "" == stops({**SHOP, "books.md": SHOP["books.md"].replace("Till", "Counter")}, "till.md", counter)


def test_a_new_domain_is_told_what_has_no_match():
    """Its ends are listed after the save as before: nothing is known yet of how it should fit. A name that leads nowhere inside it is a mistake at any time."""
    only = {"till.md": SHOP["till.md"]}
    assert stops(only, "books.md", SHOP["books.md"].replace("Money taken", "Money received")) == ""
    assert told(stops(only, "books.md", SHOP["books.md"].replace("  - from Money taken", "  - from Money takn"))) == ["Unknown name: the view 'Income' is fed by 'Money takn', which nothing records; did you mean 'Money taken'?"]
    assert "has a domain 'Till' already, in another file" in stops(only, "counter.md", SHOP["till.md"])


def test_a_flag_names_something_or_stops():
    """A flag for nothing is a slip too: what it was meant for would pass unseen, or not go."""
    note = "    - ? Does a tip count?\n"
    assert "Named for nothing:\n- --remove \"Counter\": nothing of that name is gone" in till((note, ""), remove=["a tip count", "Counter"])
    assert "Named for nothing:\n- --open \"Money taken\": nothing is open under that name" in till(leave=["Money taken"])
    assert "nothing of that name is gone" in till((note, ""), remove=["tip"])      # too short to say which
    two = {**SHOP, "till.md": SHOP["till.md"].replace(note, note + "    - ? Does a tip count as income?\n")}
    assert '--remove "a tip count": 2 things have that in them; name each' in till((note, ""), ("    - ? Does a tip count as income?\n", ""), files=two, remove=["a tip count"])
    assert till((note, ""), ("    - ? Does a tip count as income?\n", ""), files=two, remove=["? Does a tip count?", "count as income"]) == ""


# ---- what only goes by another name --------------------------------------
def logged(*swaps, files=SHOP, name="till.md", more="", **said):
    """The former names in the outline after a save of this change, and the save's answer. `more`: lines the change adds to its end."""
    b, was = board(files)
    text = (b / name).read_text()
    for x, y in swaps:
        assert x in text, x
        text = text.replace(x, y)
    (b / name).write_text(text + more)
    flags = [f for k, v in said.items() for x in v for f in ({"remove": "--remove", "leave": "--open"}[k], x)]
    out = cli("save", b / name, "--was", was / name, *flags)
    return M.parse((b / name).read_text()).get("formerly", {}), out, {**files, name: (b / name).read_text()}


def test_a_former_name_is_written_down():
    """So that an address with it still leads somewhere. Only of what has one, and only when it is the same thing by all signs."""
    for swaps, names in (
            ([("Money brought", "Cash carried")], {"Money brought": ["Cash carried"]}),
            ([("Bring money", "Carry money"), ("Money brought", "Money carried")], {"Bring money": ["Carry money"], "Money brought": ["Money carried"]}),      # both in one moment
            ([("screen Counter", "screen Desk")], {"Counter": ["Desk"]}),
            ([("### Bring the money to the bank", "### Take the day's money away")], {"Bring the money to the bank": ["Take the day's money away"]}),
            ([("## Sell something", "## Run the till")], {"Sell something": ["Run the till"]}),
            ([("- spec A full bag", "- spec Off it goes")], {"A full bag": ["Off it goes"]}),
            ([("bag: b-7", "sack: b-7"), ("bag, amount", "sack, amount")], {}),      # a field has no address
            ([("? Does a tip count?", "? Does a tip count as income?")], {})):       # nor has a note
        got, out, _ = logged(*swaps)
        assert got == names, (swaps, got, out)
        told = out.split("\n\n")[0].splitlines()
        assert not names or len(told) == len(names) and all(any(re.fullmatch(rf"renamed (\w+ )?{re.escape(a)} \u2192 {re.escape(b[0])}", l) for l in told) for a, b in names.items()), out      # and of nothing else
    alone = {"till.md": SHOP["till.md"]}
    got, out, _ = logged(("# Till\n", "# Counter\n"), ("- events: Till\n", "- events: Counter\n"), files=alone)
    assert got == {"Till": ["Counter"]} and "renamed domain Till \u2192 Counter" in out
    shop = {"till.md": SHOP["till.md"].replace("screen Counter (Clerk)", "screen ??? Where do they pay? (Clerk)")}
    assert logged(("??? Where do they pay?", "Cash desk"), files=shop)[0] == {"Where do they pay?": ["Cash desk"]}      # what had no name yet has got one


def test_another_thing_in_its_place_is_no_new_name():
    other = [("- command Bring money {amount: 12, bag: b-7}", "- command Lock the safe {code: 7}"), ("- event Money brought {amount: 12, bag: b-7}", "- event Safe locked {day: 3}"), ("  - when Bring money\n  - then Money brought", "  - when Lock the safe\n  - then Safe locked")]
    fields = ["Bring money.amount", "Bring money.bag", "Money brought.amount", "Money brought.bag"]
    got, out, _ = logged(*other, remove=fields)
    assert got == {} and "save again:\n- formerly Bring money \u2192 Lock the safe\n- formerly Money brought \u2192 Safe locked\n" in out, out      # the script can't tell, so it asks
    got, out, _ = logged(*other, remove=["Bring money", "Money brought"])      # whoever made the change says that they are gone
    assert got == {} and "formerly" not in out and "- fields of Bring money" in out, out
    got, out, _ = logged(("Money brought", "Money lost"), remove=["Money brought"])      # also where the two look alike
    assert got == {} and "renamed" not in out, out
    assert logged(("Money brought", "Money lost"))[0] == {"Money brought": ["Money lost"]}
    got, out, _ = logged(("screen Sales (Manager): bag, amount", "screen Vault (Manager): bag, amount"))      # the old one is still used elsewhere
    assert got == {} and "formerly" not in out and "renamed" not in out, out


def test_a_former_name_stays_and_follows():
    brought, _, files = logged(("Money brought", "Cash carried"))
    assert brought == {"Money brought": ["Cash carried"]}
    on, _, files = logged(("Cash carried", "Bag handed over"), files=files)      # the Log's own line too, as a replace over the whole file would
    assert on == {"Cash carried": ["Bag handed over"], "Money brought": ["Bag handed over"]}
    b, was = board(files)
    (b / "till.md").write_text(files["till.md"].split("\n# Log")[0].replace("? Does a tip count?", "? Does a tip count as income?") + "\n")      # the Log is lost on the way
    cli("save", b / "till.md", "--was", was / "till.md")
    assert M.parse((b / "till.md").read_text())["formerly"] == on
    back, _, _ = logged(("Bag handed over", "Money brought"), files=files)
    assert back == {"Bag handed over": ["Money brought"], "Cash carried": ["Money brought"]}      # called as at first again
    none, out, _ = logged(files=files, remove=["money BROUGHT"])
    assert none == {"Cash carried": ["Bag handed over"]} and out.startswith("- formerly Money brought\n"), out
    t = files["till.md"]
    went, _, _ = logged((t[t.index("- spec A full bag"):t.index("### Hear")], "\n"), ("  - event Bag handed over {amount: 12, bag: b-7}\n", ""), files=files, remove=["Bag handed over", "A full bag"], leave=["Bring money"])
    assert went == {}                                                  # what is gone has no former names either
    assert "by the Log, 'Sums' is called 'Sales of the dya' now, and nothing here is; did you mean 'Sales of the day'?" in stops(files, "till.md", t + "- formerly Sums \u2192 Sales of the dya\n")
    assert logged(files=files, more="- formerly Sums \u2192 Sales of the day\n")[0] == {"Sums": ["Sales of the day"], **on}      # one from before anybody wrote them down
    many = M.former(M.parse(t), [(f"Name {i}", "Till") for i in range(300)])
    assert len(many) == M.KEPT and "Name 0" in many and "Name 299" not in many


def test_a_slice_and_its_processor_are_told_apart():
    """They mostly have one name. When each gets another, what stood in the slice still stands in it, and an address with the old name leads to the one of its kind."""
    post = {"post.md": M.write(M.parse("""# Shipping
- people: Clerk
- system: Shipping (system)
- events: Shipping
- outside: Post

## Send a parcel

- status: 6 Apply Conway's Law

### Pack a parcel [done]
- command Pack parcel {id: p-1}
  - screen Bench (Clerk): id [Pack]
  - event Parcel packed {id: p-1}

### Book a pickup [done]
- view Pickups to book {id: p-1}
  - from Parcel packed
  - processor Book a pickup calls Post
- event Pickup confirmed (Post) {id: p-1}
- view Confirmed pickups {id: p-1}
  - from Pickup confirmed
- command Note pickup {id: p-1}
  - processor Note the pickup reads Confirmed pickups
  - event Pickup booked {id: p-1}
"""))}
    all_at_once = [("### Book a pickup", "### Order a van"), ("processor Book a pickup", "processor Call the post"), ("Note pickup", "Write it down"), ("Pickup booked", "Van ordered")]
    got, out, files = logged(*all_at_once, files=post, name="post.md")
    assert got == {"Book a pickup": ["Order a van", "Call the post"], "Note pickup": ["Write it down"], "Pickup booked": ["Van ordered"]}, got
    assert "gone" not in out and "renamed slice Book a pickup \u2192 Order a van" in out and "renamed Book a pickup \u2192 Call the post" in out, out
    got, out, files = logged(all_at_once[0], files=post, name="post.md")      # the heading alone
    assert got == {"Book a pickup": ["Order a van"]} and out.startswith("renamed slice Book a pickup \u2192 Order a van\n\n"), out
    got, _, files = logged(("processor Book a pickup", "processor Call the post"), files=files, name="post.md")
    assert got == {"Book a pickup": ["Call the post", "Order a van"]}
    got, _, _ = logged(("Order a van", "Send for a van"), files=files, name="post.md")
    assert got == {"Order a van": ["Send for a van"], "Book a pickup": ["Call the post", "Send for a van"]}
    _, _, files = logged(("### Book a pickup", "### Order a van"), ("processor Book a pickup", "processor Order a van"), files=post, name="post.md")      # both alike, and then the heading alone
    assert logged(("### Order a van", "### Send for a van"), files=files, name="post.md")[0] == {"Order a van": ["Send for a van"], "Book a pickup": ["Order a van", "Send for a van"]}


def test_a_new_name_is_told_as_one_and_nothing_else():
    """The Log is what people read: *renamed*, and not a list of all that went and came with it."""
    t = SHOP["till.md"].replace("## Sell something\n", "## Sell something\nMoney brought is the end of the day.\n").replace("- outside: Bank\n", "- outside: Bank\n- ? Who signs for Money brought?\n")
    files = {**SHOP, "till.md": M.write(M.parse(t))}
    for how in ("event Money brought", "then Money brought"), ("Money brought",):      # the texts go on with the old name, or not
        _, out, _ = logged(*((x, x.replace("Money brought", "Cash carried")) for x in how), files=files)
        assert out.startswith("renamed Money brought \u2192 Cash carried\n\n"), out
    bare = {**SHOP, "till.md": SHOP["till.md"] + "\n### Close the till [planned]\n- command Close the till\n  - screen Counter (Clerk)\n  - event Till closed\n"}
    for a, b, said in (("command Close the till", "command Shut it", "renamed Close the till \u2192 Shut it"), ("### Close the till", "### Shut it", "renamed slice Close the till \u2192 Shut it"),
                       ("Close the till", "Shut it", "renamed Close the till \u2192 Shut it")):      # a slice and its command by one name: the one, the other, or both
        got, out, _ = logged((a, b), files=bare)
        assert got == {"Close the till": ["Shut it"]} and out.startswith(said + "\n\n"), (a, got, out)
    got, out, _ = logged(("command Close the till", "command Close a till"), ("event Till closed", "event A till closed"), files=bare)      # no field tells, but the names do
    assert got == {"Close the till": ["Close a till"], "Till closed": ["A till closed"]} and out.startswith("renamed Close the till \u2192 Close a till\nrenamed Till closed \u2192 A till closed\n\n"), (got, out)
    long = [("? Does a tip count?", "? " + "Does a tip count? " * 9), ("- spec One sale\n", "- spec One sale\n  - given Money taken {amount: 30, sale: s-2}\n"), ("  - then refused: an amount is needed", "  - then refused: " + "an amount is needed " * 8)]
    _, _, after = logged(*long[1:])
    assert " more" not in M.parse(after["till.md"])["log"][0], after["till.md"]


def test_a_name_written_down_counts_as_changed():
    """`rename` writes it, so the step may move in the same go; and nobody uses the old name for something else unseen."""
    m = M.rename(M.parse(SHOP["till.md"]), "Money brought", "Cash carried")[0]
    assert "\n# Log\n- formerly Money brought \u2192 Cash carried\n" in M.write(m)
    t = SHOP["till.md"]
    bring = t[t.index("### Bring"):t.index("### Hear")]
    apart = t.replace(bring, "").rstrip("\n") + "\n\n## The way to the bank\n\n- status: 7 Elaborate Scenarios\n\n" + bring.rstrip("\n") + "\n"      # the slice moves, and everything in it gets another name
    names = (("Bring the money to the bank", "Carry it"), ("Bring money", "Take it there"), ("Money brought", "Cash carried"))
    for a, b in names:
        apart = apart.replace(a, b)
    assert "gone, and the edit doesn't say so" in stops(SHOP, "till.md", apart)
    assert stops(SHOP, "till.md", apart + "\n# Log\n" + "".join(f"- formerly {a} \u2192 {b}\n" for a, b in names)) == ""
    files = {**SHOP, "till.md": M.write(m)}
    again = stops(files, "till.md", files["till.md"].replace("- spec A full bag\n", "- spec A thief\n  - when Bring money\n  - then Money brought\n- spec A full bag\n"))
    assert "the spec 'A thief' ends with 'Money brought', which has no place on the timeline; it is 'Cash carried' now" in again, again


# ---- as an agent meets it ------------------------------------------------
def test_a_save_that_stops_writes_nothing():
    b, was = board(SHOP)
    f, html = b / "till.md", b / "index.html"
    f.write_text(f.read_text().replace("  - from Money counted\n", "  - from Money conted\n").replace("    - ? Does a tip count?\n", ""))
    text, page = f.read_text(), html.read_text()
    err = cli("save", f, "--was", was / "till.md", ok=False)
    assert err.startswith("Nothing was saved: till.md and the board stay as they are.\n\n1 name leading nowhere:\n") and "did you mean 'Money counted'?" in err and "on 'Money taken'" in err
    assert f.read_text() == text and html.read_text() == page
    seen = cli("check", f, "--was", was / "till.md")                   # and `check` tells it beforehand
    assert err.split("\n\n", 1)[1].strip() in seen and "A save would stop here:" in seen
    f.write_text(text.replace("Money conted", "Money counted"))
    assert cli("save", f, "--was", was / "till.md", "--remove", "Does a tip count?").startswith("- note ? Does a tip count?") and html.read_text() != page


def test_the_copy_from_before_is_a_copy():
    b, was = board(SHOP)
    assert "this is till.md itself" in cli("save", b / "till.md", "--was", b / "till.md", ok=False)
    assert "--remove needs a value after it" in cli("save", b / "till.md", "--was", was / "till.md", "--remove", ok=False)
    f, late = b / "till.md", was / "late.md"
    f.write_text(f.read_text().replace("### Take the money [done]", "### Take the money [planned]"))
    late.write_text(f.read_text())                                    # made after the change: compared with that, nothing would ever be gone
    told_ = "late.md isn't the outline from before this change"
    assert told_ in cli("save", f, "--was", late, ok=False) and told_ in cli("check", f, "--was", late)
    assert "done \u2192 planned" in cli("save", f, "--was", was / "till.md")
    f.write_text(f.read_text().replace("### Hear from the bank [planned]", "### Hear from the bank [done]"))      # a warning is put right, and saved once more
    out = cli("save", f, "--was", was / "till.md")
    assert "Take the money: done \u2192 planned" in out and "Hear from the bank: planned \u2192 done" in out and f.read_text().split("# Log")[1].count("\n- ") == 1
    older = was / "older.md"
    older.write_text(f.read_text())
    f.write_text(f.read_text().replace("### Take the money [planned]", "### Take the money [in progress]"))
    cli("save", f, "--was", older)
    f.write_text((was / "till.md").read_text().replace("### Take the money [done]", "### Take the money [planned]"))      # work on a copy from two saves ago would undo what came since
    assert "isn't the outline from before this change" in cli("save", f, "--was", was / "till.md", ok=False)


# ---- past the gate -------------------------------------------------------
def test_every_change_past_the_gate_shows():
    """Whatever slip gets onto the board without a save, the outline has another fingerprint then. Line ends and blank lines are no change."""
    for text in (*SAMPLE.values(), *MADE_UP.values(), *SHOP.values()):
        mine = M.fingerprint(text)
        assert all(M.fingerprint(new) != mine for _, _, new in edits(text))
        assert mine == M.fingerprint(text.replace("\n", "\r\n")) == M.fingerprint(text.replace("\n\n", "\n \n\n") + "\n\n") and re.fullmatch("[0-9a-f]{8}", mine)
    b, was = board(SHOP)
    assert M.unsaved(b / "till.md") == [] and "last save" not in cli("check", b / "till.md", b / "books.md") + cli("brief", b / "index.html") + cli("show", b / "till.md", "Money taken")
    changed = (b / "till.md").read_text().replace("{amount: 20}", "{amount: 30}")
    (b / "till.md").write_text(changed)                               # nothing is broken by it, and yet nobody has looked
    line = "till.md isn't as its last save left it."
    for args in (("check", b / "till.md", b / "books.md"), ("brief", b / "index.html"), ("brief", b / "till.md"), ("show", b / "till.md", "Money taken"), ("notes", b / "till.md"), ("find", b / "till.md", b / "books.md", "Money")):
        assert cli(*args).count(line) == 1, args
    assert line in cli("page", was / "fresh", b / "till.md", b / "books.md", ok=False) and not (was / "fresh").exists()      # a page made anew would hide it
    shutil.copy(was / "till.md", b / "kept.md")
    assert "kept.md isn't" not in cli("brief", b / "kept.md")         # a copy kept beside it is none of the board's
    shutil.copy(b / "till.md", was / "copy.md")                       # an agent that doesn't know copies it as it stands, and makes a change of its own
    (b / "till.md").write_text(changed.replace("### Take the money [done]", "### Take the money [planned]"))
    assert "Or somebody changed till.md on the board without a save" in cli("save", b / "till.md", "--was", was / "copy.md", ok=False)
    out = cli("save", b / "till.md", "--was", was / "till.md")         # whoever still has the outline from before gets everything told
    assert "amount: 30" in out and "done \u2192 planned" in out and M.unsaved(b / "till.md") == []
    one = was / "one.html"
    cli("page", one, b / "till.md", b / "books.md")
    assert M.unsaved(one) == []
    one.write_text(one.read_text().replace("- spec One sale\n", "- spec Two sales\n"))
    assert M.unsaved(one) == ["Till"] and "one.html (Till) isn't as its last save left it." in cli("check", one)


def test_an_outline_that_nobody_has_as_it_was():
    """Somebody changed it on the board, and no copy from before is to be had. The names are checked as in a new outline, and the overview still knows what there was."""
    b, _ = board(SHOP)
    f, t = b / "till.md", (b / "till.md").read_text()
    assert "just as its last save left it" in cli("save", f, "--was", "unknown", ok=False)
    bring, spec = t[t.index("### Bring"):t.index("### Hear")], t[t.index("- spec Nothing"):t.index("### See")]
    f.write_text(t.replace(bring, "").replace(spec, "\n").replace("    - ? Does a tip count?\n", "").replace("  - then Sales of the day", "  - then Sales of a day"))
    err = cli("save", f, "--was", "unknown", ok=False)
    assert told(err) == ["Spec not tied to one element: 'One sale' in slice 'See the sales of a day' has no `when`, and 'Sales of a day' is no view of its slice",
                         "slice 'Bring the money to the bank', with 3 steps", "note '? Does a tip count? (Money taken)'", "2 of 4 specs"] and "Nobody has this outline as it was" in err, err
    assert "2 of 4 specs" in cli("check", f, "--was", "unknown")
    f.write_text(f.read_text().replace("  - then Sales of a day", "  - then Sales of the day"))
    out = cli("save", f, "--was", "unknown", "--remove", "Bring the money to the bank", "--remove", "a tip count", "--remove", "2 of 4 specs")
    assert out.startswith("checked after a change that was made without a save\n- slice 'Bring the money to the bank', with 3 steps\n") and "Tell the user." in out and "to look at" not in out.lower()      # nobody knows what else changed
    assert "checked after a change that was made without a save; - slice 'Bring" in f.read_text().split("# Log")[1] and M.unsaved(f) == []
    story = "# Till\n- project: Shop\n- people: Clerk\n- events: Till\n\n## Sell something\n\n- status: 3 The Story Board\n\n- screen Counter (Clerk) [Paid]\n  - event Money taken\n- event Receipt printed\n- screen Counter (Clerk): the change\n"
    cli("page", b / "early", (b / "early.md", (b / "early.md").write_text(story))[0])      # before there are slices, the steps are all there is
    g = b / "early" / "early.md"
    g.write_text(g.read_text().replace("- event Receipt printed\n", ""))
    assert told(cli("save", g, "--was", "unknown", ok=False)) == ["step 'Receipt printed'"] and "- step 'Receipt printed'" in cli("save", g, "--was", "unknown", "--remove", "Receipt printed")
    b2, _ = board({**SHOP, "till.md": SHOP["till.md"].replace("  - screen Counter (Clerk): amount [Paid]\n", "")})      # nor does anybody know which rules it broke already: those only warn
    (b2 / "till.md").write_text((b2 / "till.md").read_text().replace("Does a tip count?", "Does a tip count too?"))
    assert "- No trigger: command 'Take money' in slice 'Take the money'" in cli("save", b2 / "till.md", "--was", "unknown", "--remove", "a tip count?")
    (b / "new.md").write_text(BOOKS.replace("Books", "Archive"))
    assert "save a new one without `--was`" in cli("save", b / "new.md", "--was", "unknown", ok=False)


def test_a_big_board_remembers_by_numbers():
    """Its overview leaves out the longest domains' slices and notes. What it counted, it still counts."""
    m = M.parse(SHOP["till.md"])
    whole, short = M.piece(m, "till.md"), re.sub(r"\n  .*", "", M.piece(m, "till.md").split("\n\n")[0] + "\n\n")
    assert M.gone_since(whole, m) == [] == M.gone_since(short, m)
    t = SHOP["till.md"]
    less = M.parse(t[:t.index("### See the sales")].replace("    - ? Does a tip count?\n", ""))
    names = lambda p: [(kind, name) for kind, name, *_ in M.gone_since(p, less)]
    assert names(whole) == [("slice", "See the sales of a day"), ("slice", "Bring the money to the bank"), ("slice", "Hear from the bank"), ("note", "? Does a tip count? (Money taken)"), ("count", "2 of 4 specs")]
    assert names(short) == [("count", "2 of 4 specs"), ("count", "3 of 4 slices"), ("count", "1 of 1 questions")]
    assert M.gone_since(whole, M.parse(t.replace("## Sell something\n", "## Sell\n")))[0][:2] == ["workflow", "Sell something"]


def cuts(p):
    """All that a big board can leave of a domain's part of the overview, by how much room there is (model.fit): from the barest to the whole."""
    return M.uniq(M.fit([p], room)[0] for room in [*range(0, len(p), 5), len(p)])


def test_what_is_told_of_some_steps_only():
    """Of the steps that an overview leaves out, their number tells that one is gone. Each loss is told once: by its name, or in the number."""
    text = SAMPLE["restaurant.md"]
    parts, blocks = cuts(M.piece(M.parse(text), "restaurant.md")), re.split(r"(?=^##)", text, flags=re.M)
    says = lambda new, parts=parts: [[f"{kind} {name}" + f" with {len(inside)}" * bool(inside) for kind, name, _, inside in M.gone_since(p, M.parse(new)) if kind != "note"] for p in parts]
    slice_ = lambda name, n=0: [x for x in blocks if x.startswith(f"### {name} [")][n]
    first = [p.split("\n")[0] for p in parts]
    assert ["28 steps, " in l for l in first] == [False, True] * 3 + [True, False] and ["\n  \u25cf Open a restaurant, " in p for p in parts] == [False] * 2 + [True] * 6 and ["\nOpen:\n" in p for p in parts] == [False] * 4 + [True] * 4
    assert "\nPrepare an order (" in parts[6] and "\nOpen a restaurant and keep its menu (" not in parts[6]      # the longer one of its two workflows comes last

    odd = text.replace("# Restaurant\n", "# 3 steps to a pizza, 9 specs\n", 1)      # numbers in its name count nothing
    named = cuts(M.piece(M.parse(odd), "restaurant.md"))
    assert ["28 steps, " in p.split("\n")[0] for p in named] == [False, True] * 3 + [True, False] and says(odd, named) == [[]] * 8

    problem, off, spec, step = "count 1 of 8 problems", "slice Take the menu off", "count 1 of 10 specs", "count 2 of 28 steps"      # from its screen to the command, and on to the event
    assert says(text.replace(slice_("Take the menu off"), "")) == [[spec, "count 1 of 12 slices", problem], [step, spec, "count 1 of 12 slices", problem], [off, spec, problem], [off, step, spec, problem],
                                                                   [off, spec], [off, step, spec], [off, step, spec], [off + " with 1", spec]]
    both = text.replace("command MarkRestaurantOrderAsPreparedCommand", "command MarkItReady").replace(slice_("Change the menu"), "")
    assert says(both, parts[5:]) == [["slice Change the menu", step, spec], ["slice Change the menu", "step MarkRestaurantOrderAsPreparedCommand", spec], ["slice Change the menu with 2", "step MarkRestaurantOrderAsPreparedCommand", spec]]
    again = slice_("Take an order", 1)                                 # the screen and the command stand elsewhere as well, but not one before the other
    assert says(text.replace(again, re.sub(r"  - screen .*\n", "", again)), parts[4:]) == [[], ["count 1 of 28 steps"], [], []]
    assert says(text.replace(slice_("See the menus", 1), "\n"), parts[5:]) == [[], [], ["step See the menus again"]]      # one of its two places, and all that it shows stands elsewhere too
    assert says(text.replace(again, ""), parts[7:]) == [["step RestaurantOrderRejectedEvent"]]
    nothing = re.sub(r"^- (?:command|view|event|spec) .*\n(?:  .*\n)*", "", text, flags=re.M)
    assert [s[0] for s in says(nothing, parts[1:6:2])] == ["count 28 of 28 steps"] * 3 and says(text.replace("### Take the menu off [", "### Take the menu off \u2192 now ["), parts[5:6]) == [[]]      # with such a name nobody can count them


def styled(text, how):
    """This outline with every name in it written another way."""
    m = M.parse(text)
    names = M.addressed(m) - {m["region"]} - {t["caller"] for w in m["workflows"] for mo in w["moments"] for t in (mo.get("trigger"), mo.get("reader")) if t and t.get("caller")}
    walk = lambda x: {walk(k): walk(v) for k, v in x.items()} if isinstance(x, dict) else [walk(v) for v in x] if isinstance(x, list) else how.format(x) if x in names else x
    return M.write(walk(m))


WATCH = """# Desk
- people: Clerk
- events: Desk
- outside: Bank
## Watch the bank
### Keep an eye on it [done]
- event Money arrived (Bank)
- command Ring a bell
  - event Bell rung
### Open the door [done]
- view Bells to answer
  - from Bell rung
- command Open the door
  - processor Keep an eye on it reads Bells to answer
  - event Door opened
### Keep an eye on it [done]
- view What came
  - from Money arrived
  - screen Desk (Clerk)
### Keep an eye on it again [planned]
- view What came
  - from Door opened
  - screen Desk (Clerk)
"""                                                                   # an event told with the view it feeds, once they stand together; a processor called like the slice beside it; and a slice like the second place of another


def test_what_only_stands_elsewhere_now_is_not_gone():
    """A save stops at what is called gone. So nothing is that somebody only moved, parted, brought together or added to, in any part of an overview that a big board can leave, whatever is in the names:
    an overview puts them side by side with commas, colons and arrows of its own."""
    seen, restaurant = 0, SAMPLE["restaurant.md"]
    texts = {"as it is": restaurant, "with \u2699": SAMPLE["order.md"], "\u2699, for now": styled(SAMPLE["order.md"], "{}, for now"), "names that look alike": M.write(M.parse(WATCH)),
             "slices: at night": re.sub(r"^(### .*) \[", r"\1: at night [", restaurant, flags=re.M), "one name begins with another": restaurant.replace("### See the orders [", "### Take an order: the list ["),
             "a number of specs of its own": styled(SAMPLE["courier.md"], "{} \u00b7 2 specs")}
    for what, text in {**texts, **{how: styled(restaurant, how) for how in ("{}, for now", "{}: at night", "x: {}", "{}; or not", "{} \u2192 done", "[{}] list", "{} again")}}.items():
        parts = cuts(M.piece(M.parse(text), "x.md"))
        assert M.write(M.parse(text)) == text, what
        for edit, new in careful(text):
            m = M.parse(new)
            assert not any(M.gone_since(p, m) for p in (parts if what in texts else parts[-3:])), (what, edit, [M.gone_since(p, m) for p in parts])
            seen += 1
    assert seen > 900, seen


def steps_of(m):
    """What leads to what in a model, as (from, to), however an overview tells it: a screen or a caller to its command, that to its events, events to the view they feed, that to its screen or caller."""
    at = lambda t: next((t[k] for k in ("placeholder", "screen", "caller") if (t or {}).get(k)), None)
    out = {step for w in m["workflows"] for mo in w["moments"] for es in [[M.plain(e["name"]) for e in mo.get("events", [])]]
           for step in [(at(mo.get("trigger")), mo.get("command")), *((mo.get("command"), e) for e in es), *((M.plain(f), mo.get("view")) for f in mo.get("fed_by", [])), (mo.get("view"), at(mo.get("reader")))]}
    return {(a, b) for a, b in out if a and b}


def test_nothing_is_called_gone_that_stands_there():
    """Every careless edit, seen from every part of an overview that a big board can leave. What the outline has is looked up in its text (careless_edits.py), and what leads to what in the model."""
    seen, noticed = 0, collections.Counter()
    for text in (SAMPLE["restaurant.md"], SHOP["till.md"], MADE_UP["orders.md"]):
        parts, had = cuts(M.piece(M.parse(text), "x.md")), steps_of(M.parse(text))
        assert any(f", {len(had)} steps, " in p.split("\n")[0] for p in parts)      # as many as there are
        for what, to, new in edits(text):
            try:
                m = M.parse(new)
            except M.Bad:
                continue
            here, headings, lost = stands(new), re.findall(r"^##+ (.*?)(?: \[.*\])?$", new, re.M), len(had - steps_of(m))
            for i, p in enumerate(parts):
                gone = [t for kind, name, _, inside in M.gone_since(p, m) for t in [(kind, name), *(x[:2] for x in inside)]]
                assert not [t for t in gone if t[0] in ("workflow", "slice") and t[1] in headings or t[0] == "step" and t[1] in here], (what, to, i, gone)
                assert all(int(t[1].split()[0]) <= lost for t in gone if t[1].endswith(" steps")), (what, to, i, gone, lost)
                assert not gone or what != "slice swapped with the next", (to, i, gone)
                noticed[what, " steps, " in p.split("\n")[0]] += bool(gone)
                seen += 1
    assert seen > 4000 and all(noticed[what, some] for some in (False, True) for what in ("slice deleted", "command deleted", "event deleted", "view deleted")), (seen, noticed)


def test_places_that_came_together_in_another_order_lose_nothing():
    """A place with several steps is told in one line, and each of them counts for itself: whoever joins two places may put the steps of one between those of the other."""
    top, view = "# Till\n\n- people: Clerk\n- events: Till\n\n## Sell\n\n- status: 5 Identify Outputs\n\n### Sell it\n- command Sell\n  - event Sold\n  - event Returned\n\n", "- view {0}\n  - from {1}\n".format
    apart = top + "### See the day\n" + view("Sales", "Sold") + view("Sums", "Sold") + "\n### See the shelf\n" + view("Shelf", "Sold") + "\n### See the day\n" + view("Sales", "Returned")
    joined = top + "### See the day\n" + view("Sales", "Sold") + view("Sales", "Returned") + view("Sums", "Sold") + "\n### See the shelf\n" + view("Shelf", "Sold")
    told = M.piece(M.parse(apart), "till.md")
    assert "See the day: Sold \u21d2 Sales; Sold \u21d2 Sums\n" in told and not M.gone_since(told, M.parse(joined)), (told, M.gone_since(told, M.parse(joined)))
    assert [g[:2] for g in M.gone_since(told, M.parse(joined.replace(view("Sums", "Sold"), "")))] != []


def test_the_overview_says_what_does_not_add_up():
    """Left open on purpose, it stays open for everyone who reads the board."""
    b, was = board(SHOP)
    f = b / "till.md"
    f.write_text(f.read_text().replace("  - given Money taken\n  - when Bring", "  - given Money fetched\n  - when Bring"))
    cli("save", f, "--was", was / "till.md", "--open", "Money fetched")
    seen = M.overview_beside(f)
    assert "\n- ! doesn't add up: Money fetched (Unknown name)\n" in seen and seen.count("doesn't add up") == 1 and seen.count("\n- fingerprint: ") == 2


def test_nothing_is_made_from_a_file_with_lines_that_get_lost():
    d = pathlib.Path(tempfile.mkdtemp())
    (d / "till.md").write_text(SHOP["till.md"].replace("- outside: Bank\n", "- outside: Bank\n<!-- ask them -->\n"))
    (d / "books.md").write_text(SHOP["books.md"])
    before = (d / "till.md").read_text()
    for args in (("page", d / "b", d / "till.md", d / "books.md"), ("rename", d / "till.md", "Counter", "Cash desk")):
        assert "Nothing was written, for these lines wouldn't come through:\n- till.md, line 8: a comment" in cli(*args, ok=False)
    assert not (d / "b").exists() and (d / "till.md").read_text() == before
    drawn = subprocess.run([sys.executable, str(ROOT / "reference" / "layout.py"), str(d / "till.md"), "--report"], capture_output=True, text=True)
    assert drawn.returncode and "till.md, line 8" in drawn.stderr
    cli("convert", d / "till.md", "--out", d / "c")
    assert "till.md, not carried over as it was: line 8: a comment" in cli("convert", d / "till.md", "--out", d / "e") and "A save would stop here:\n- line 8: a comment" in cli("check", d / "till.md")


def test_a_newer_page_says_which_outlines_go_with_it():
    """The new overview has the fingerprints of the outlines as `page` writes them. One that lies on the board in another form would be called unchecked there."""
    b, was = board(SHOP)
    assert "publish" not in cli("page", was / "same", b / "till.md", b / "books.md") and "Nothing could tell" not in cli("page", was / "new", was / "till.md", was / "books.md")      # written by hand, never saved
    (b / "index.html").write_text(re.sub(r"^- fingerprint: .*\n", "", (b / "index.html").read_text(), flags=re.M))      # a board from before 0.48
    (b / "till.md").write_text((b / "till.md").read_text().replace("- people: Clerk, Manager\n", "-  people: Clerk, Manager\n"))
    assert "\nWritten in a tidier form, so publish it too, or the board will call it unchecked: till.md.\n" in cli("page", was / "newer", b / "till.md", b / "books.md")
    alone = was / "alone"
    alone.mkdir()
    cli("save", b / "till.md", "--was", was / "till.md")
    f = alone / "till.md"
    f.write_text((b / "till.md").read_text().replace("### Take the money [done]", "### Take the money [planned]") + "\n# Log\n- 2026-12-22 17:40: + slice Take the money\n")
    assert "\nNothing could tell whether somebody changed till.md without a save, or whether a newer version of the plugin made the board's page: the index.html of the last save isn't beside it." in cli("page", was / "x", f)
    f.write_text(f.read_text().replace("- project: Shop\n", "- project: Shop\n- replaces: The old Whiteboard\n"))
    assert "Nothing could tell" not in cli("page", was / "y", f)


def test_an_outline_is_read_the_same_on_every_computer():
    """On some, Python takes files for another encoding than UTF-8. Then a name with an accent would get another fingerprint than on the page, or stop the script."""
    names = {n: t.replace("Money taken", "Pieni\u0105dze przyj\u0119te \u2192 kasa").replace("Clerk", "Zo\u00eb") for n, t in SHOP.items()}
    b, was = board(names)
    other = {**os.environ, "PYTHONUTF8": "0", "PYTHONCOERCECLOCALE": "0", "LC_ALL": "C"}
    script = lambda *args, env=None: subprocess.run([sys.executable, str(ROOT / "reference" / "model.py"), *map(str, args)], capture_output=True, encoding="utf-8", env=env)
    ran = script("page", was / "there", b / "till.md", b / "books.md", env=other)
    assert ran.returncode == 0, ran.stderr
    script("page", was / "here", b / "till.md", b / "books.md")
    for name in ("index.html", "till.md", "books.md", "page.js"):
        assert (was / "there" / name).read_bytes() == (was / "here" / name).read_bytes(), name
    for args in (("brief", b / "index.html"), ("check", b / "till.md", b / "books.md"), ("show", b / "till.md", "Counter")):
        assert script(*args, env=other).stdout == script(*args).stdout != "", args
    (b / "till.md").write_text((b / "till.md").read_text().replace("### Take the money [done]", "### Take the money [planned]"))
    ran = script("save", b / "till.md", "--was", was / "till.md", env=other)
    assert ran.returncode == 0 and M.unsaved(b / "till.md") == [], ran.stderr


def test_a_page_says_when_a_name_leads_nowhere():
    d = pathlib.Path(tempfile.mkdtemp())
    (d / "till.md").write_text(SHOP["till.md"].replace("  - from Money counted\n", "  - from Money conted\n"))
    (d / "books.md").write_text(SHOP["books.md"])
    assert "\nTill: 1 name leading nowhere. `check` says which.\n" in cli("page", d / "b", d / "till.md", d / "books.md")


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
