#!/usr/bin/env python3
"""Tests for reference/layout.py. Run: python3 tests/test_layout.py  (or pytest tests/)."""
import copy
import json
import pathlib
import random
import re
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
LAYOUT = ROOT / "reference" / "layout.py"
sys.path[:0] = [str(ROOT / "reference"), str(ROOT / "tests")]
from layout import merge  # noqa: E402
from made_up_board import OUTLINES  # noqa: E402
from model import OURS, load, parse, write  # noqa: E402
from read_back import read_back, regions  # noqa: E402

SAMPLES = {n: load(ROOT / "examples" / "order-demo" / f"{n}.md") for n in ("order", "restaurant", "courier")}
EXAMPLE = SAMPLES["order"]
# One small region as the script of four older versions drew it, each in its own way: {version: {elements, order}}. ORDERING is what it says.
OLD = json.loads((ROOT / "tests" / "old_boards.json").read_text())
ORDERING = (ROOT / "tests" / "old_boards.md").read_text()


class Board:
    """Stands in for the artifact server: documents with versions, and its rules for writing them."""

    def __init__(self, docs=None):
        self.docs = {p: (v, 1) for p, v in (docs or {}).items()}       # path -> (data, version)

    def write(self, ops):
        for op in ops:                                                 # one refused write refuses the call
            have = self.docs.get(op["path"])
            assert op.get("ifVersion") == (have and have[1]), f"refused: {op['op']} {op['path']} with {op.get('ifVersion')}, board has {have and have[1]}"
            assert op["op"] != "update" or have, op["path"]
        for op in ops:
            data, version = self.docs.get(op["path"], ({}, 0))
            if op["op"] == "delete":
                del self.docs[op["path"]]
                continue
            new = dict(op["data"]) if op["op"] == "set" else {**data, **op["data"]}
            self.docs[op["path"]] = ({k: v for k, v in new.items() if v != {"__delete__": True}}, version + 1)
        return self

    def save(self, folder):
        """The reads a run starts from, as the server saves them to files: one document a line."""
        out = []
        for name, want in (("elements", "elements/"), ("meta", "board/meta"), ("saved", "event-models/")):
            lines = [json.dumps({"notice": "data", "id": p.split("/")[1], "data": d, "version": v}) for p, (d, v) in sorted(self.docs.items()) if p.startswith(want)]
            if lines:
                (folder / f"{name}.txt").write_text("\n".join(lines))
                out.append(str(folder / f"{name}.txt"))
        return out

    @property
    def els(self):
        return {p.split("/")[1]: d for p, (d, _) in self.docs.items() if p.startswith("elements/")}


def run(model, live=None, more=()):
    """One run of the script; `live` is a Board, or a plain {id: element} map."""
    with tempfile.TemporaryDirectory() as d:
        d = pathlib.Path(d)
        (d / "m.json").write_text(json.dumps(model))
        args = [sys.executable, str(LAYOUT), str(d / "m.json"), *more]
        if isinstance(live, Board):
            args += ["--live", *live.save(d)]
        elif live is not None:
            (d / "live.json").write_text(json.dumps(live))
            args += ["--live", str(d / "live.json")]
        out = subprocess.run(args, capture_output=True, text=True)
        assert out.returncode == 0, out.stderr
        res = json.loads(out.stdout)
        return res


def apply(ops):
    """The elements a first run puts on an empty board."""
    return Board().write(ops).els


def tiny(**over):
    m = {"region": "Shop", "lanes": {"roles": ["Buyer"], "processors": "Shop (system)", "events": ["Shop"], "external": ["Bank"]},
         "workflows": [{"name": "Buy", "moments": [
             {"slice": "Add item", "command": "AddItem", "trigger": {"screen": "Cart", "role": "Buyer", "actions": ["Add"]},
              "events": [{"name": "ItemAdded", "lane": "Shop"}]},
             {"slice": "See cart", "view": "CartItems", "fed_by": ["ItemAdded"], "reader": {"screen": "Cart", "role": "Buyer"}}]}]}
    m.update(over)
    return m


def test_example_is_clean():
    r = run(EXAMPLE)["report"]
    assert r["warnings"] == [], r["warnings"]
    assert r["budget"] == "ok" and r["elements_in_region"] < 640
    assert r["slices"] == {"done": 10, "in progress": 2}
    assert any("OrderModel" in o for o in r["observations"])


def test_rerun_changes_nothing_and_spares_other_elements():
    board = Board().write(run(EXAMPLE)["ops"])
    board.write([{"op": "set", "path": "elements/e9999", "data": {"type": "note", "x": -900, "y": 1, "w": 9, "h": 9, "text": "a person's note"}},
                 {"op": "update", "path": "board/meta", "data": {"order": ["e9999"] + board.docs["board/meta"][0]["order"]}, "ifVersion": 1}])
    res = run(EXAMPLE, board)
    assert res["ops"] == [], res["ops"][:3]
    assert res["report"]["elements_on_board_after"] == len(board.els)
    order = board.docs["board/meta"][0]["order"]
    assert order[0] == "e9999" and board.els[order[1]]["type"] in ("container", "text")


def test_model_change_is_incremental():
    board = Board().write(run(EXAMPLE)["ops"])
    m = copy.deepcopy(EXAMPLE)
    m["findings"] = m["findings"][1:]
    m["workflows"][0]["moments"][0]["command"] = "PlaceOrder"
    res = run(m, board)
    kinds = [op["op"] for op in res["ops"]]
    assert "delete" in kinds and "set" in kinds
    assert len(res["ops"]) < 40, len(res["ops"])
    assert run(m, board.write(res["ops"]))["ops"] == []                 # every write carried the version the board asks for


def test_a_new_column_moves_what_stands_after_it_and_no_more():
    board = Board().write(run(EXAMPLE)["ops"])
    m = copy.deepcopy(EXAMPLE)
    m["workflows"][0]["moments"].insert(-1, {"slice": "Rate the meal", "command": "RateMeal", "trigger": {"screen": "Orders", "role": "Customer"},
                                             "events": [{"name": "MealRated", "lane": "Order (from code)"}]})
    res = run(m, board)
    assert res["report"]["removed"] == 0 and res["report"]["added"] <= 8 and res["report"]["changed"] <= 40, res["report"]
    assert run(m, board.write(res["ops"]))["ops"] == []


def test_fields_an_older_layout_set_are_deleted_once():
    board = Board().write(run(tiny())["ops"])
    arrow = next(p for p, (d, _) in board.docs.items() if d.get("type") == "arrow" and isinstance(d.get("from"), str))
    card = next(p for p, (d, _) in board.docs.items() if d.get("text") == "AddItem")
    board.write([{"op": "update", "path": arrow, "data": {"bends": ["v", 9]}, "ifVersion": 1}, {"op": "update", "path": card, "data": {"size": "small"}, "ifVersion": 1}])
    res = run(tiny(), board)
    assert {o["path"]: o["data"] for o in res["ops"]} == {arrow: {"bends": {"__delete__": True}}, card: {"size": {"__delete__": True}}}
    assert run(tiny(), board.write(res["ops"]))["ops"] == []


def test_every_event_has_its_own_moment():
    m = tiny()
    m["workflows"][0]["moments"][0]["events"].append({"name": "CartOpened", "lane": "Shop"})
    els = apply(run(m)["ops"])
    xs = {e["text"]: e["x"] for e in els.values() if e.get("color") == "#FFA94D"}
    assert xs["ItemAdded"] < xs["CartOpened"]


def test_reference_copy_for_another_workflows_event():
    m = tiny()
    m["workflows"].append({"name": "Report", "moments": [{"slice": "Sales", "view": "SalesReport", "fed_by": ["ItemAdded"]}]})
    m["timeline"] = "blocks"
    res = run(m)
    assert res["report"]["warnings"] == []
    refs = [e for e in apply(res["ops"]).values() if e.get("hollow") and e.get("stroke") == "#FFA94D"]
    assert len(refs) == 1 and "from Buy" in refs[0]["text"]


def test_method_checks():
    m = tiny()
    mo = m["workflows"][0]["moments"]
    mo[0].pop("trigger")
    mo[1]["fed_by"] = ["NeverRecorded"]
    mo.append({"slice": "Charge", "command": "Charge", "trigger": {"processor": "Charge the card"}, "events": []})
    mo.insert(0, {"slice": "Early", "view": "Early", "fed_by": ["ItemAdded"]})
    w = " | ".join(run(m)["report"]["warnings"])
    for rule in ("No trigger", "No source", "No to-do list", "Broken chain", "Implausible order"):
        assert rule in w, (rule, w)


def test_observations_for_smells():
    m = tiny()
    mo = m["workflows"][0]["moments"]
    mo.append({"slice": "Import items", "command": "ImportItems", "trigger": {"caller": "Importer"}, "events": [{"name": "ItemAdded", "lane": "Shop"}]})
    mo.append({"slice": "Check out", "view": "CartItems", "fed_by": ["ItemAdded"], "reader": {"screen": "Checkout", "role": "Buyer"}})
    obs = " | ".join(run(m)["report"]["observations"])
    assert "stored by several commands" in obs and "read in several slices" in obs


def test_a_view_that_has_a_scenario_is_not_said_to_have_none():
    none_yet = lambda m: next((o for o in run(m)["report"]["observations"] if o.startswith("No scenario yet in ")), "")
    assert "OrderModel" not in none_yet(EXAMPLE) and "Orders awaiting a restaurant order" in none_yet(EXAMPLE)
    for word in ("view", "query"):                                     # an outline's word for a view's side, and the one a model saved before 0.34.0 has
        m = tiny(specs=[{"slice": "See cart", "side": word, "title": "An empty cart", "given": [{"name": "ItemAdded"}], "then": []}])
        assert none_yet(m) == "No scenario yet in 'Buy': AddItem", none_yet(m)
        texts = [e.get("text") for e in apply(run(m)["ops"]).values()]
        assert "*query side*\n**An empty cart**" in texts and "unchanged" in texts      # and it is drawn as PICTURE.md says


def test_wide_frames_are_cut_into_segments():
    m = tiny()
    m["workflows"][0]["moments"] = [{"slice": f"S{i}", "command": f"C{i}", "trigger": {"caller": "x"},
                                     "events": [{"name": f"E{i}", "lane": "Shop"}]} for i in range(30)]
    els = apply(run(m)["ops"])
    assert max(e["w"] for e in els.values() if e["type"] == "container") <= 6400


def test_budget_is_reported():
    m = tiny()
    m["workflows"][0]["moments"] = [{"slice": f"S{i}", "command": f"C{i}", "trigger": {"caller": "x"},
                                     "events": [{"name": f"E{i}", "lane": "Shop"}]} for i in range(230)]
    assert run(m)["report"]["budget"] == "ok"                           # a Whiteboard holds 3,000 now
    other = {f"e{i}": {"type": "shape", "x": -5000, "y": i, "w": 1, "h": 1, "text": ""} for i in range(1, 1300)}
    assert run(m, other)["report"]["budget"].startswith("past 2400")
    other |= {f"e{i}": {"type": "shape", "x": -5000, "y": i, "w": 1, "h": 1, "text": ""} for i in range(1300, 2300)}
    assert run(m, other)["report"]["budget"].startswith("over 3000")


def test_specs_and_notes_spread_under_a_wide_slice():
    m = tiny()
    mo = m["workflows"][0]["moments"][0]
    mo["events"] += [{"name": f"E{i}", "lane": "Shop"} for i in range(5)]
    m["specs"] = [{"slice": "Add item", "side": "command", "title": f"Case {i}", "given": [],
                   "when": [{"kind": "command", "name": "AddItem"}], "then": [{"name": "ItemAdded"}]} for i in range(6)]
    m["findings"] = [{"slice": "Add item", "kind": "problem", "text": f"! Gap: {i}"} for i in range(6)]
    els = apply(run(m)["ops"])
    heads = [e for e in els.values() if e["type"] == "text" and "Case " in e.get("text", "")]
    assert len({e["y"] for e in heads}) == 1 and len({e["x"] for e in heads}) == 6       # one row, six columns
    notes = [e for e in els.values() if e.get("color") == "#F783AC"]
    assert len({e["y"] for e in notes}) == 1
    assert max(e["y"] for e in notes) < min(e["y"] for e in heads)                        # findings above specs


def test_action_pills_stay_inside_their_screen():
    m = tiny()
    m["workflows"][0]["moments"][0]["trigger"]["actions"] = ["Send", "Attach screenshot", "Starter idea"]
    els = apply(run(m)["ops"])
    frame = next(e for e in els.values() if e.get("hollow") and e.get("kind") == "rect" and e["h"] > 100)
    for pill in (e for e in els.values() if e.get("kind") == "pill" and e.get("color") == "#99E9F2"):
        assert frame["x"] <= pill["x"] and pill["x"] + pill["w"] <= frame["x"] + frame["w"]
        assert frame["y"] <= pill["y"] and pill["y"] + pill["h"] <= frame["y"] + frame["h"]


def test_routes_are_straight_lines_the_script_draws():
    m = tiny()
    mo = m["workflows"][0]["moments"]
    mo[0]["events"] += [{"name": "A", "lane": "Shop"}, {"name": "B", "lane": "Shop"}]
    mo[1]["fed_by"] = ["ItemAdded", "A", "B"]
    els = apply(run(m)["ops"])
    arrows = [e for e in els.values() if e["type"] == "arrow"]
    assert not any("bends" in a for a in arrows)
    for a in arrows:                                   # every arrow that ends on a card from a point is vertical
        if isinstance(a["from"], list) and isinstance(a["to"], str):
            t = els[a["to"]]
            assert a["from"][0] == t["x"] + t["w"] / 2, a
    strokes = [e for e in els.values() if e["type"] == "stroke"]
    assert strokes and all(0 in (s["points"][2], s["points"][3]) for s in strokes)      # horizontal or vertical only
    cmd = next(e for e in els.values() if e.get("text") == "AddItem")
    from_cmd = [a for a in arrows if a["from"] == next(i for i, e in els.items() if e is cmd)]
    assert len(from_cmd) == 1                          # one line leaves the command, however many events it stores


def test_cards_grow_with_their_text():
    m = tiny()
    long = "! Gap: " + "a reply that fails is lost and nothing records that it happened " * 3
    m["findings"] = [{"slice": m["workflows"][0]["moments"][0]["slice"], "kind": "problem", "text": long},
                     {"slice": m["workflows"][0]["moments"][0]["slice"], "kind": "question", "text": "? short"}]
    els = apply(run(m)["ops"])
    note = next(e for e in els.values() if e.get("text") == long)
    assert note["h"] * 0.88 >= 18.9 * (len(long) // 30)                 # tall enough that the page does not cut it
    lanes = [e for e in els.values() if e["type"] == "container" and e.get("text") in ("Shop", "Customer")]
    cards = [e for e in els.values() if e["type"] == "shape" and e.get("text") in ("AddItem", "ItemAdded")]
    assert min(c["x"] for c in cards) >= min(l["x"] for l in lanes) + 200  # lane names have a gutter of their own


def test_board_doc_lists_the_fills_the_script_draws():
    sys.path.insert(0, str(ROOT / "reference"))
    import layout
    doc = (ROOT / "reference" / "BOARD.md").read_text()
    section = doc[doc.index("## Findings"):doc.index("## Hygiene")]
    for kind in ("problem", "question", "assumption", "accepted"):
        assert layout.COLORS[kind] in section, kind
    printed = subprocess.run([sys.executable, str(LAYOUT), "--group", "Shop"], capture_output=True, text=True).stdout.strip()
    els = apply(run(tiny())["ops"])
    groups = {g for e in els.values() for g in e.get("groups", [])}
    assert printed == layout.group_id("Shop") and (tiny()["region"] != "Shop" or groups == {printed})


def two_workflows():
    m = tiny()
    m["workflows"].append({"name": "Rate", "summary": "Starts: a buyer rates.", "moments": [
        {"slice": "Rate item", "command": "RateItem", "trigger": {"screen": "Cart", "role": "Buyer"},
         "events": [{"name": "ItemRated", "lane": "Shop"}]},
        {"slice": "See ratings", "view": "Ratings", "fed_by": ["ItemAdded", "ItemRated"]}]})
    return m


def test_small_region_is_one_timeline():
    m = two_workflows()
    res = run(m)
    els = apply(res["ops"])
    assert res["report"]["warnings"] == [] and res["report"]["timeline"].startswith("one timeline")
    assert len([e for e in els.values() if e["type"] == "arrow" and e.get("label") == "time"]) == 1     # one axis
    assert not [e for e in els.values() if e.get("hollow") and e.get("stroke") == "#FFA94D"]            # no reference copies
    x = lambda text: next(e["x"] for e in els.values() if e.get("text") == text)
    assert x("AddItem") < x("CartItems") < x("RateItem") < x("Ratings")                                # the story continues
    heads = [e["text"] for e in els.values() if e["type"] == "text" and e.get("size") == "large"]
    assert heads == ["Buy", "Rate"]
    m["timeline"] = "blocks"
    blocks = run(m)
    assert blocks["report"]["timeline"].startswith("a block per workflow")
    assert len([e for e in apply(blocks["ops"]).values() if e["type"] == "arrow" and e.get("label") == "time"]) == 2
    big = two_workflows()
    big["workflows"][0]["moments"] += [{"slice": f"S{i}", "command": f"C{i}", "trigger": {"caller": "x"}, "events": [{"name": f"E{i}", "lane": "Shop"}]} for i in range(60)]
    assert run(big)["report"]["timeline"].startswith("one timeline")     # however long: the method has no limit


def test_a_region_drawn_as_blocks_stays_so_until_asked():
    m = two_workflows()
    m["timeline"] = "blocks"
    board = Board().write(run(m)["ops"])
    del m["timeline"], board.docs[next(p for p in board.docs if p.startswith("event-models/"))]
    res = run(m, board)
    assert res["report"]["timeline"].startswith("a block per workflow") and not [o for o in res["ops"] if o["path"].startswith("elements/")]
    m["timeline"] = "one"
    assert run(m, board)["report"]["timeline"].startswith("one timeline")


def test_alternative_outcomes_are_pointed_out():
    m = tiny()
    m["workflows"][0]["moments"][0]["events"].append({"name": "ItemRefused", "lane": "Shop"})
    ev = lambda n: {"name": n, "kind": "event"}
    m["specs"] = [{"slice": "Add item", "title": "added", "when": [{"name": "AddItem", "kind": "command"}], "then": [ev("ItemAdded")]},
                  {"slice": "Add item", "title": "refused", "when": [{"name": "AddItem", "kind": "command"}], "then": [ev("ItemRefused")]}]
    obs = run(m)["report"]["observations"]
    assert any("ItemRefused" in o and "Alternative outcomes" in o for o in obs), obs
    m["specs"][0]["then"].append(ev("ItemRefused"))
    assert not any("Alternative outcomes" in o for o in run(m)["report"]["observations"])


def test_merge_retire_and_saved_model():
    a, b = tiny(), tiny()
    b["region"] = "Ratings"
    b["workflows"] = two_workflows()["workflows"][1:]
    b["workflows"][0]["moments"][1]["fed_by"] = ["ItemRated"]
    b["lanes"]["roles"] = ["Buyer", "Seller"]
    board = Board().write(run(b)["ops"])
    old = next(iter(board.els.values()))["groups"]
    with tempfile.TemporaryDirectory() as d:
        d = pathlib.Path(d)
        (d / "a.json").write_text(json.dumps(a)); (d / "b.json").write_text(json.dumps(b))
        merged = json.loads(subprocess.run([sys.executable, str(LAYOUT), "--merge", str(d / "a.json"), str(d / "b.json")],
                                           capture_output=True, text=True, check=True).stdout)
    assert [w["name"] for w in merged["workflows"]] == ["Buy", "Rate"] and merged["lanes"]["roles"] == ["Buyer", "Seller"]
    assert merged["region"] == "Shop"
    res = run(merged, board, more=["--retire", "Ratings"])
    assert res["report"]["warnings"] == [], res["report"]["warnings"]                       # the retired drawing is no longer in the way
    board.write(res["ops"])
    assert not [e for e in board.els.values() if e.get("groups") == old]                    # the old region is gone
    saved = next(d for p, (d, _) in board.docs.items() if p.startswith("event-models/g") and d["region"] == "Shop")
    assert saved["model"] == merged and run(saved["model"], board)["ops"] == []             # the saved model redraws the same board
    b["lanes"]["events"], a["lanes"]["external"] = ["Ratings"], ["Bank", "Ratings"]         # a part once outside is inside the joined region
    with tempfile.TemporaryDirectory() as d:
        d = pathlib.Path(d)
        (d / "a.json").write_text(json.dumps(a)); (d / "b.json").write_text(json.dumps(b))
        out = json.loads(subprocess.run([sys.executable, str(LAYOUT), "--merge", str(d / "a.json"), str(d / "b.json"), "--region", "Shopping"],
                                        capture_output=True, text=True, check=True).stdout)
    assert out["region"] == "Shopping" and out["lanes"]["events"] == ["Shop", "Ratings"] and out["lanes"]["external"] == ["Bank"]


def at_step(n, *moments):
    m = tiny()
    m["workflows"][0].update(status=f"{n} step · 2026-12-22", moments=list(moments))
    return m


def test_a_survey_draws_the_workflow_index_alone():
    m = two_workflows()
    for wf in m["workflows"]:
        wf.update(moments=[], status="0 Survey · 2026-12-22", purpose="Something people do.")
    res = run(m)
    assert res["report"]["warnings"] == [] and not [e for e in apply(res["ops"]).values() if e["type"] in ("container", "arrow")]
    m["workflows"][1]["moments"] = two_workflows()["workflows"][1]["moments"][:1]            # then one of them is begun
    assert run(m)["report"]["warnings"] == [] and run(m)["report"]["elements_in_region"] > res["report"]["elements_in_region"]


def test_the_first_steps_can_be_drawn():
    screen = {"screen": "Cart", "role": "Buyer", "fields": ["items"], "actions": ["Add"]}
    added = [{"name": "ItemAdded", "lane": "Shop"}]
    brainstorm = at_step(1, {"events": added + [{"name": "OrderPlaced", "lane": "Shop"}]}, {"events": [{"name": "PaymentSettled", "lane": "Bank"}]})
    brainstorm["findings"] = [{"on": "OrderPlaced", "kind": "question", "text": "? Can an empty cart be ordered?"}]
    res = run(brainstorm)
    els = apply(res["ops"])
    find = lambda text: next(e for e in els.values() if e.get("text") == text)
    assert res["report"]["warnings"] == [] and res["report"]["slices"] == {}
    assert abs(find("? Can an empty cart be ordered?")["x"] - find("OrderPlaced")["x"]) <= 20         # under the event it is about
    story = run(at_step(3, {"trigger": screen, "events": added}, {"reader": {"screen": "Order status", "role": "Buyer"}}))
    words = [e["text"] for e in apply(story["ops"]).values() if e["type"] == "text"]
    assert story["report"]["warnings"] == [] and "**Cart**\nitems" in words and "**Order status**" in words
    inputs = at_step(4, {"slice": "Add item", "command": "AddItem", "trigger": screen, "events": added},
                     {"slice": "Charge", "command": "Charge", "trigger": {"processor": "Charge the card"}, "events": [{"name": "CardCharged", "lane": "Shop"}]})
    assert run(inputs)["report"]["warnings"] == []                        # its to-do list comes with the outputs
    inputs["workflows"][0]["status"] = "5 Identify Outputs"
    assert "No to-do list" in " ".join(run(inputs)["report"]["warnings"])
    assert "Broken chain" in " ".join(run(at_step(4, {"events": added}))["report"]["warnings"])


def automation(list_slice):
    m = tiny()
    m["workflows"][0]["moments"] += [
        {"slice": list_slice, "view": "OrdersToCharge", "fed_by": ["ItemAdded"], "status": "planned"},
        {"slice": "Charge", "command": "Charge", "trigger": {"processor": "Charge the card", "reads": "OrdersToCharge"},
         "events": [{"name": "CardCharged", "lane": "Shop"}]}]
    return m


def test_an_automation_is_one_slice_or_two():
    res = run(automation("Charge"))
    heads = [e for e in apply(res["ops"]).values() if e["type"] == "text" and e["text"].startswith("**Charge**")]
    assert res["report"]["warnings"] == [] and res["report"]["slices"] == {"planned": 1} and len(heads) == 1
    two = run(automation("Orders to charge"))                             # the to-do list has a slice of its own
    heads = [e["text"].split("**")[1] for e in apply(two["ops"]).values() if e["type"] == "text" and re.match(r"\*\*(Orders to c|C)harge\*\*", e["text"])]
    assert two["report"]["warnings"] == [] and sorted(heads) == ["Charge", "Orders to charge"]
    m = tiny()
    m["workflows"][0]["moments"][1]["slice"] = "Add item"                 # a screen's view and a command are two slices
    assert "Two slices under one name" in " ".join(run(m)["report"]["warnings"])
    m = tiny()
    m["workflows"][0]["moments"].append({**m["workflows"][0]["moments"][0], "slice": "Add another item"})
    assert "Split step: command 'AddItem'" in " ".join(run(m)["report"]["warnings"])


def test_a_processor_calls_someone():
    m = tiny()
    call = {"slice": "Settle", "view": "OrdersToSettle", "fed_by": ["ItemAdded"], "reader": {"processor": "Settle with the bank"}}
    m["workflows"][0]["moments"].append(call)
    assert "sends no command" in " ".join(run(m)["report"]["warnings"])
    call["reader"]["calls"] = "Bank"
    res = run(m)
    assert res["report"]["warnings"] == [] and "⚙ Settle with the bank\ncalls Bank" in [e.get("text") for e in apply(res["ops"]).values()]
    m["lanes"]["third"] = ["Bank"]                                        # what we ask somebody else's system for is a command
    assert "calls Bank, a third party, and no command says what it asks for" in " ".join(run(m)["report"]["warnings"])
    del call["reader"]
    m["workflows"][0]["moments"].append({"slice": "Settle", "command": "SettleOrder", "trigger": {"processor": "Settle with the bank", "reads": "OrdersToSettle", "calls": "Bank"}, "events": [{"name": "SettlementRequested", "lane": "Shop"}]})
    assert run(m)["report"]["warnings"] == []


def test_whoever_uses_the_system_has_a_lane():
    m = tiny()
    m["workflows"][0]["moments"].append({"slice": "Read the cart", "view": "CartFeed", "fed_by": ["ItemAdded"], "reader": {"caller": "Partner shop", "fields": ["GET /cart"]}})
    res = run(m)
    assert res["report"]["warnings"] == [] and "Partner shop" in [e.get("text") for e in apply(res["ops"]).values() if e["type"] == "container"]


def test_nothing_in_the_model_is_dropped_silently():
    m = tiny()
    m["findings"] = [{"slice": "Ad item", "kind": "problem", "text": "! Gap: typo in the slice"}]
    m["specs"] = [{"slice": "Nowhere", "title": "lost", "then": []}]
    w = " | ".join(run(m)["report"]["warnings"])
    assert "Not drawn: a finding names 'Ad item'" in w and "Not drawn: a spec names 'Nowhere'" in w


def test_report_only_checks_the_model():
    with tempfile.TemporaryDirectory() as d:
        f = pathlib.Path(d) / "m.json"
        m = tiny()
        m["workflows"][0]["moments"].append({**m["workflows"][0]["moments"][0], "slice": "Add another item"})
        f.write_text(json.dumps(m))
        out = subprocess.run([sys.executable, str(LAYOUT), str(f), "--report"], capture_output=True, text=True, check=True).stdout
        assert "Split step" in json.loads(out)["warnings"][0] and list(pathlib.Path(d).iterdir()) == [f]


def test_a_refusal_says_why():
    m = tiny()
    m["specs"] = [{"slice": "Add item", "side": "command", "title": "Sold out", "given": [{"name": "ItemAdded"}],
                   "when": [{"kind": "command", "name": "AddItem"}], "then": [], "refused": "the item is sold out"}]
    assert "refused: the item is sold out" in [e.get("text") for e in apply(run(m)["ops"]).values()]


def test_text_always_fits_its_card():
    import layout
    m = copy.deepcopy(EXAMPLE)
    m["workflows"][0]["moments"][0]["command"] = "MarkEveryOutstandingOrderAsCollected"
    m["specs"][0]["then"][0]["fields"].append("note: " + "please leave it with the neighbours at number fourteen " * 2)
    for e in apply(run(m)["ops"]).values():
        if e["type"] == "shape" and e["text"]:
            px = 14 if e.get("size") == "small" else 15
            room = e["w"] - 32 if e.get("textAlign") == "left" else e["w"] * 0.88
            if e["kind"] != "pill":
                assert layout.line_count(e["text"], room, px) * px * 1.35 <= e["h"] * 0.88 + 1, e
            if e.get("color") in ("#74C0FC", "#FFA94D", "#8CE99A"):         # no name is broken in the middle
                assert max(layout.text_w(w, px) for w in e["text"].split("\n")[0].split()) <= room + 1, e


def test_outcomes_shown_only_in_scenarios_count():
    m = automation("Charge")
    then = lambda n: [{"name": n}]
    m["specs"] = [{"slice": s, "title": t, "when": [{"kind": "command", "name": c}], "then": then(e)} for s, c, t, e in (
        ("Add item", "AddItem", "added", "ItemAdded"), ("Add item", "AddItem", "refused", "ItemRefused"), ("Charge", "Charge", "refused too", "ItemRefused"))]
    m["specs"][0]["given"] = [{"name": "ShopOpened"}]
    obs = " | ".join(run(m)["report"]["observations"])
    assert "Event 'ItemRefused' is stored by several commands: AddItem, Charge" in obs
    assert "No view and no scenario's given reads: CardCharged, ItemRefused" in obs
    assert "events nothing in the region records: ShopOpened" in obs and "No scenario yet in 'Buy': CartItems, OrdersToCharge" in obs


def test_the_region_follows_its_page_and_keeps_its_ground():
    m = tiny(page="p2")
    board = Board().write(run(m)["ops"])
    assert {e["page"] for e in board.els.values()} == {"p2"}
    assert not [o for o in run(tiny(), board)["ops"] if o["path"].startswith("elements/")]  # a region someone moved to a page stays there
    other = {"e900": {"type": "text", "x": 0, "y": 0, "text": "Payments", "size": "title", "groups": ["gother"]},
             "e901": {"type": "shape", "x": 40, "y": 300, "w": 50, "h": 50, "text": "", "groups": ["gother"]}}
    assert "Overlap: the region would cover 2 elements of 'Payments'" in " ".join(run(tiny(), other)["report"]["warnings"])
    assert not run(tiny(y=5000), other)["report"]["warnings"]


def test_a_screenshot_stands_in_its_wireframe():
    m = tiny()
    m["workflows"][0]["moments"][0]["trigger"]["image"] = {"src": "_blob/abc", "w": 1440, "h": 900}
    els = apply(run(m)["ops"])
    pic = next(e for e in els.values() if e["type"] == "image")
    frame = next(e for e in els.values() if e.get("kind") == "rect" and e["x"] < pic["x"] < e["x"] + e["w"])
    pill = next(e for e in els.values() if e.get("kind") == "pill" and e.get("text") == "Add")
    assert pic["src"] == "_blob/abc" and frame["y"] < pic["y"] and pic["y"] + pic["h"] <= pill["y"] and pill["y"] + pill["h"] <= frame["y"] + frame["h"]


def test_writes_come_as_files_the_board_takes():
    board = Board().write(run(EXAMPLE)["ops"])
    m = copy.deepcopy(EXAMPLE)
    del m["workflows"][0]["moments"][-1], m["findings"][-3]
    with tempfile.TemporaryDirectory() as d:
        d = pathlib.Path(d)
        for model, live in ((EXAMPLE, None), (m, board)):
            (d / "m.json").write_text(json.dumps(model))
            args = [sys.executable, str(LAYOUT), str(d / "m.json"), "--out", str(d / "ops")] + (["--live", *live.save(d)] if live else [])
            subprocess.run(args, capture_output=True, text=True, check=True)
        load = lambda kind: [json.loads(f.read_text()) for f in sorted((d / "ops").glob(f"{kind}-*.json"))]
        by_call = [o for b in load("ops") for o in b]
        by_file = [{**{k: v for k, v in o.items() if k != "file_path"}, "data": json.loads(pathlib.Path(o["file_path"]).read_text())} for b in load("files") for o in b]
        (d / "app" / "docs").mkdir(parents=True)
        (d / "app" / "docs" / "api.json").write_text("{}")             # the user's own, in a folder that no run has filled
        wrong = subprocess.run([sys.executable, str(LAYOUT), str(d / "m.json"), "--out", str(d / "app")], capture_output=True, text=True)
        assert wrong.returncode and "Give --out a fresh folder" in wrong.stderr and [f.name for f in (d / "app").rglob("*")] == ["docs", "api.json"], wrong
        assert by_call and all(len(b) <= 50 and len(json.dumps(b)) < 64_000 for kind in ("ops", "files", "deletes") for b in load(kind))
        key = lambda o: o["path"]
        assert sorted(by_file + [o for b in load("deletes") for o in b], key=key) == sorted(by_call, key=key)   # nothing left of the first run
        assert run(m, board.write(by_call))["ops"] == []
        saved = pathlib.Path(board.save(d)[-1])
        out = subprocess.run([sys.executable, str(LAYOUT), "--model", str(saved)], capture_output=True, text=True, check=True).stdout
        assert json.loads(out) == m


def test_two_lanes_of_one_name_are_two():
    m = tiny()                                                         # the bank calls us, and sends us an event too
    m["workflows"][0]["moments"] += [{"slice": "Take a payment", "command": "TakePayment", "trigger": {"caller": "Bank", "fields": ["POST /payments"]}, "events": [{"name": "PaymentTaken", "lane": "Shop"}]},
                                     {"slice": "The bank refuses", "events": [{"name": "PaymentRefused", "lane": "Bank"}]}]
    els = apply(run(m)["ops"])
    at = lambda text: next(e["y"] for e in els.values() if e["type"] == "shape" and e["text"].startswith(text))
    assert at("**Bank**") < at("TakePayment") < at("PaymentRefused")
    assert len([e for e in els.values() if e["type"] == "container" and e["text"] == "Bank"]) == 2


def test_a_line_from_a_reference_copy_reaches_its_view():
    m = two_workflows()
    m["timeline"] = "blocks"
    m["workflows"][0]["moments"][0]["events"].append({"name": "CartOpened", "lane": "Shop"})
    m["workflows"][1]["moments"].append({"slice": "See what sells", "view": "Bestsellers", "fed_by": ["ItemAdded", "CartOpened"], "reader": {"screen": "Report", "role": "Buyer"}})
    els = apply(run(m)["ops"])
    view = next(i for i, e in els.items() if e.get("text") == "Bestsellers")
    x, y = next(e["from"] for e in els.values() if e["type"] == "arrow" and e["to"] == view and isinstance(e["from"], list))
    rail = next(e for e in els.values() if e["type"] == "stroke" and e["y"] == y and e["points"][3] == 0)
    copy_ = next(e for e in els.values() if e.get("text", "").startswith("CartOpened\n*from"))
    assert rail["x"] <= x and rail["x"] + rail["points"][2] == copy_["x"] + copy_["w"] // 2


def test_a_slice_with_nothing_in_it_yet_has_its_column():
    m = tiny()
    m["workflows"][0]["moments"].insert(1, {"slice": "Pay", "status": "planned"})
    m["findings"] = [{"slice": "Pay", "kind": "question", "text": "? By card only?"}]
    res = run(m)
    els = apply(res["ops"])
    at = lambda text: next(e["x"] for e in els.values() if e.get("text", "").startswith(text))
    assert res["report"]["warnings"] == [] and res["report"]["slices"] == {"planned": 1}
    assert at("AddItem") < at("**Pay**\n\u25cb planned") < at("CartItems") and abs(at("**Pay**") - at("? By card only?")) <= 20


# ---- reading a drawing back ----------------------------------------------
def said(m):
    """What a model says, in an order of its own: a drawing doesn't hold which event of a view, or which finding, was written first."""
    m = copy.deepcopy(m)
    for k in ("project", "language", "log", "fields"):
        m.pop(k, None)
    m["findings"] = sorted(m.get("findings", []), key=lambda f: f["text"])
    for w in m["workflows"]:
        for mo in w["moments"]:
            mo.update({"fed_by": sorted(mo["fed_by"])} if mo.get("fed_by") else {})
    return write(parse(write(m)))


def as_drawn(m):
    """The model, less what a Whiteboard never shows: a lane with nothing in it, which card a finding is about, the events a view was fed by when it stood there before, a status for another system's event, who runs that system."""
    m = parse(write(copy.deepcopy(m)))
    moments = [(w["name"], mo) for w in m["workflows"] for mo in w["moments"]]
    lanes, used = m["lanes"], {e["lane"] for _, mo in moments for e in mo.get("events", [])}
    lanes.update({k: [l for l in lanes[k] if l in used] for k in ("events", "external")})
    lanes.pop("third", None)
    lanes["roles"] = [l for l in lanes["roles"] if any(t.get("role") == l for _, mo in moments for t in (mo.get("trigger"), mo.get("reader")) if t)]
    home = {n: (w, mo["slice"]) for w, mo in reversed(moments) if mo.get("slice") for n in [mo.get("command"), mo.get("view"), *(e["name"] for e in mo.get("events", []))] + [t.get(k) for t in (mo.get("trigger"), mo.get("reader")) if t for k in ("screen", "caller", "processor")]}
    for f in m.get("findings", []):
        if f.get("on") and f["on"] in home:
            f["workflow"], f["slice"] = home[f.pop("on")]
    when, last, fed = {}, {}, {}
    for n, (_, mo) in enumerate(moments):
        when.update({e["name"]: n for e in mo.get("events", [])})
        if mo.get("view"):
            mo["fed_by"] = [e for e in mo.get("fed_by", []) if when.get(e, n) >= last.get(mo["view"], -1)] or fed.get(mo["view"], [])
            fed[mo["view"]], last[mo["view"]] = list(dict.fromkeys(fed.get(mo["view"], []) + mo["fed_by"])), n
        elif not mo.get("command") and mo.get("events") and all(e["lane"] in lanes["external"] for e in mo["events"]):
            mo.pop("status", None)
    m["lanes"].pop("processors", None) if not any("processor" in (*t, t.get("kind")) for _, mo in moments for t in (mo.get("trigger"), mo.get("reader")) if t) else None
    return m


def drawing(model):
    """What a first run puts on an empty board, and the order the board keeps."""
    board = Board().write(run(model)["ops"])
    return board.els, board.docs["board/meta"][0]["order"]


# Two blocks that each show other lanes, slices with nothing in them yet, and more specs in a slice than stand side by side.
DEPOT = """# Depot
- people: Clerk
- events: Yard, Store, Office
- timeline: blocks

## Take in

### Announce a delivery [planned]

### Take in a delivery
- command Take in a delivery
  - screen Gate (Clerk)
  - event Delivery taken in (Yard)
  - event Invoice filed (Office)
""" + "".join(f"- spec Case {n}\n  - when Take in a delivery\n  - then Delivery taken in\n" for n in "abcde") + """
### Send a delivery back [planned]
- ? Who pays for it?

### See what was taken in
- view Deliveries
  - from Delivery taken in
  - screen Gate (Clerk)

## Put away

### Put a delivery away
- command Put a delivery away
  - screen Shelves (Clerk)
  - event Delivery put away (Store)
  - event Shelf list filed (Office)
"""


def test_every_sample_is_read_back_from_its_drawing():
    for name, m in {**SAMPLES, **{n: parse(t) for n, t in {**OUTLINES, "depot": DEPOT}.items()}}.items():
        els, order = drawing({"x": 0, "y": 0, **m})
        (group, own), = regions(els)[0].items()
        back, left, unsure = read_back(own, order)
        assert said(back) == said({"x": 0, "y": 0, **as_drawn(m)}) and left == unsure == [], name
        names = random.Random(name).sample(sorted(own), len(own))     # after many changes the numbers say nothing, and the board's order still does
        new = dict(zip(sorted(own), names))
        mixed = {new[i]: {k: new.get(v, v) if k in ("from", "to") and isinstance(v, str) else v for k, v in e.items()} for i, e in own.items()}
        assert said(read_back(mixed, [new[i] for i in order if i in new])[0]) == said(back), name


UNSETTLED = """# Desk

- people: Clerk
- system: Desk (system)
- events: Desk
- outside: Bank

## Pay out

### Agree to a claim [done]
- command Agree to claim
  - screen Claims (Clerk): claim [Agree]
  - event Claim agreed

### Pay out a claim [planned]
- view ??? Claims to pay
  - from Claim agreed
- command ??? Pay it
  - processor ??? Somebody has to pay reads Claims to pay calls Bank
  - event ??? Claim paid
- spec It is paid
  - given Claim agreed
  - when ??? Pay it
  - then ??? Claim paid

### Look into it [planned]
- screen ??? Who looks into it? (Clerk)
"""


NAMELESS = """# Desk

- people: Clerk
- system: Desk (system)
- events: Desk

## Pay out

### Agree to a claim [done]
- command Agree to claim
  - screen Claims (Clerk): claim [Agree]
  - event Claim agreed

### Pay out a claim [done]
- view ~ Claims to pay
  - from Claim agreed
- command ~ Pay it
  - processor ~ Pay what is due reads Claims to pay
  - event ~ Claim paid
- spec It is paid
  - given Claim agreed
  - when Pay it
  - then Claim paid
"""


def test_what_the_code_has_no_name_for_is_read_back():
    m = parse(NAMELESS)
    els, order = drawing({"x": 0, "y": 0, **m})
    assert {e["text"].strip("*") for e in els.values() if e["type"] == "shape" and "~ " in e.get("text", "")} == {"~ Claims to pay", "~ Pay it", "~ Claim paid", "\u2699 ~ Pay what is due"}
    (group, own), = regions(els)[0].items()
    back, left, unsure = read_back(own, order)
    assert left == unsure == [] and said(back) == said({"x": 0, "y": 0, **as_drawn(m)})


def test_a_placeholder_has_the_colour_of_its_kind():
    """Nothing but its `???` tells it from any other card, so a chain that is whole looks whole. A board drawn up to 0.71.0 had them grey, and reads the same."""
    m = parse(UNSETTLED)
    els, order = drawing({"x": 0, "y": 0, **m})
    cards = {(e["text"].split("\n")[0].strip("*"), e.get("color")) for e in els.values() if e["type"] == "shape" and "??? " in e.get("text", "")}
    import layout
    c = layout.COLORS
    assert cards == {("??? Claims to pay", c["view"]), ("??? Pay it", c["command"]), ("??? Claim paid", c["event"]), ("\u2699 ??? Somebody has to pay", None), ("??? Who looks into it?", None)}, cards
    grey = {i: {**{k: v for k, v in e.items() if k not in ("hollow", "stroke")}, "color": c["placeholder"], "text": e["text"].replace("\u2699 ", "").replace("\ncalls Bank", "")} if e["type"] == "shape" and "??? " in e.get("text", "") and "Pay it" not in e["text"] else e for i, e in els.items()}
    told = lambda m: [(mo.get("command") or mo.get("view"), mo.get("placeholder"), [(e["name"], e.get("placeholder")) for e in mo.get("events", [])], (mo.get("trigger") or mo.get("reader") or {}).get("placeholder")) for w in m["workflows"] for mo in w["moments"]]
    for drawn in (els, grey):
        (group, own), = regions(drawn)[0].items()
        back, left, unsure = read_back(own, order)
        assert left == unsure == [] and told(back) == told(m), (left, unsure, told(back))
        if drawn is els:                                              # in grey, nothing told an automation from a screen
            assert said(back) == said({"x": 0, "y": 0, **as_drawn(m)})


def test_joined_regions_keep_who_runs_what():
    a, b, plain = tiny(), tiny(), tiny()
    a["lanes"].update(external=["Ratings", "Bank"], third=["Bank"])
    b["lanes"].update(events=["Ratings"], external=["Bank", "Post"], third=["Bank", "Post"])
    b["workflows"] = plain["workflows"] = []
    lanes = merge([a, b])["lanes"]
    assert lanes["external"] == ["Bank", "Post"] == lanes["third"], lanes      # what was outside one of them is inside now
    assert "third" not in merge([tiny(), plain])["lanes"]


def test_a_picture_belongs_to_its_screen():
    m = tiny()
    m["workflows"][0]["moments"][0]["trigger"]["image"] = {"src": "_blob/abc", "w": 1440, "h": 900}
    els, order = drawing(m)
    back, left, _ = read_back(els, order)
    first, second = back["workflows"][0]["moments"]
    picture = first["trigger"]["image"]
    assert picture["src"] == "_blob/abc" and round(picture["w"] / picture["h"], 1) == 1.6 and "image" not in second["reader"] and left == []


def test_the_drawings_of_older_versions_are_read_back():
    for version, board in OLD.items():
        (group, own), = regions(board["elements"])[0].items()
        back, left, unsure = read_back(own, board["order"])
        want = ORDERING
        if version in ("0.27.1", "0.29.0"):                            # a slice had no status yet
            want = want.replace(" [done]", "").replace(" [planned]", "")
        if version == "0.27.1":                                        # and the region's name stood above its place
            back["y"] = 60
        if version in ("0.29.0", "0.31.0"):
            want = want.replace("- place: 40 60\n", "- place: 40 60\n- timeline: blocks\n")
        assert write(parse(write(back))) == want and left == unsure == [], version


def by_an_agent(name, y, first, size="title"):
    """A region as an agent placed it by hand before 0.27.0, in the same notation: no group, and nothing quite in line. Its ids start at `first`."""
    rnd, els = random.Random(first), OLD["0.27.1"]["elements"]
    end = lambda v: f"e{int(v[1:]) + first}" if isinstance(v, str) else [v[0], v[1] + y]
    out = {end(i): {k: end(v) if k in ("from", "to") else v + y if k == "y" else v for k, v in e.items() if k != "groups"} for i, e in els.items()}
    for e in out.values():
        if e["type"] == "shape":
            e.update(x=e["x"] + rnd.randint(-8, 8), y=e["y"] + rnd.randint(-8, 8))
        elif e["type"] == "text" and e["text"] in ("Ordering", "**Ordering**"):            # over the region, and over the findings about all of it
            e.update(text=e["text"].replace("Ordering", name), **({"size": size} if e["size"] == "title" else {}))
    return out


def test_a_board_from_before_the_script_is_tried():
    around = {"e900": {"type": "text", "x": 0, "y": -900, "text": "Event model: Shop", "size": "title"}, "e901": {"type": "shape", "kind": "rounded", "x": 0, "y": -700, "w": 140, "h": 50, "text": "Problem", "color": "#F783AC", "size": "small"},
              "e902": {"type": "arrow", "from": [0, -600], "to": [90, -600]}, "e903": {"type": "note", "x": 60, "y": -600, "w": 200, "h": 200, "text": "Ask Anna"}}      # a title, a legend, a line between two points, a sticky note
    one, two = by_an_agent("Ordering", 0, 1000), by_an_agent("Kitchen", 4000, 2000, "large")
    drawn = {f"e{int(i[1:]) + 3000}": {k: f"e{int(v[1:]) + 3000}" if k in ("from", "to") and isinstance(v, str) else v for k, v in e.items()} for i, e in OLD["0.32.0"]["elements"].items()}
    want = ORDERING.replace(" [done]", "").replace(" [planned]", "")
    for board, names in (({**around, **one}, ["Ordering"]), ({**around, **one, **two}, ["Ordering", "Kitchen"]), ({**two, **drawn}, ["Kitchen", "Ordering"])):      # alone, with a second one below, and below one the script drew
        found, rest = regions(copy.deepcopy(board))
        assert [i for i in rest if i != "e902"] == ["e903"] * (board.keys() >= around.keys())
        for name, own in zip(sorted(names), sorted(found.values(), key=lambda own: read_back(own)[0]["region"])):
            back, left, _ = read_back(own)
            assert back["region"] == name and left == ["Event model: Shop"] * ("e900" in own)
            if not own.keys() & drawn.keys():
                assert said({**back, "x": 40, "y": 60}) == said(parse(want.replace("# Ordering", f"# {name}", 1)))
    assert regions({"e1": {"type": "shape", "color": "peach", "x": 0, "y": 0, "w": 9, "h": 9, "text": "Order placed"}})[0] == {}      # any other board is nobody's region
    with tempfile.TemporaryDirectory() as d:                           # the script drew it again somewhere else, and the old one was left there
        (pathlib.Path(d) / "els.json").write_text(json.dumps({**by_an_agent("Ordering", 4000, 1000), **drawn}))
        out = subprocess.run([sys.executable, str(ROOT / "reference" / "model.py"), "convert", f"{d}/els.json", "--out", f"{d}/o"], capture_output=True, text=True, check=True).stdout
        assert "the board has two regions of this name; the second is here as Ordering (2)\n" in out and "ordering-2.md: Ordering (2), read back from its elements, which an agent placed by hand: compare it with the board;" in out


def test_lines_that_cross_without_the_boards_order_are_said():
    far = tiny()
    far["workflows"][0]["moments"] = [mo for i in range(9) for mo in (
        {"slice": f"Do {i}", "command": f"Do{i}", "trigger": {"screen": "Page", "role": "Buyer"}, "events": [{"name": f"Done{i}", "lane": "Shop"}]},
        {"slice": f"See {i}", "view": f"Seen{i}", "fed_by": [f"Done{j}" for j in range(i, -1, -2)], "reader": {"screen": "List", "role": "Buyer"}})]
    els, order = drawing(far)
    assert said(read_back(els, order)[0]) == said({"x": 0, "y": 0, **as_drawn(far)}) and read_back(els, order)[2] == []      # its rails share a level, and the order tells them apart
    assert "give board/meta too" in read_back(els)[2][0]


def edits(m, board, change):
    """What the report says after `change` was made by hand on the elements."""
    els = board.els
    change(els)
    for i, e in els.items():
        board.docs[f"elements/{i}"] = (e, board.docs.get(f"elements/{i}", (0, 1))[1])
    for p in [p for p in board.docs if p.startswith("elements/") and p.split("/")[1] not in els]:
        del board.docs[p]
    return run(m, board)["report"]["by_hand"]


def test_the_report_says_what_people_changed_and_nothing_else():
    old = lambda: Board({**{f"elements/{i}": copy.deepcopy(e) for i, e in OLD["0.32.0"]["elements"].items()}, "board/meta": {"v": 1, "title": "x", "order": OLD["0.32.0"]["order"]}, "event-models/" + next(iter(regions(OLD["0.32.0"]["elements"])[0])): {"region": "Ordering", "model": parse(ORDERING)}})
    new = lambda: Board().write(run(parse(ORDERING))["ops"])
    find = lambda els, text: next(i for i, e in els.items() if e.get("text", "").startswith(text) and e["type"] in ("shape", "text"))
    def drag(els):
        for i in ("Place order", "Order placed", "**Menu**", "? Who is told?", "My orders", "Ordering"):
            els[find(els, i)].update(x=els[find(els, i)]["x"] + 17.25, y=els[find(els, i)]["y"] - 12.5)
        els[find(els, "Order accepted")]["x"] -= 70                    # so far that its line to the view no longer touches it
    for board in (old, new):
        m = parse(ORDERING)
        assert run(m, board())["report"]["by_hand"] == [] == edits(m, board(), drag)      # drawn by another version, or a card dragged a little
        assert run(m, old())["report"]["changed"] > 40
        assert edits(m, board(), lambda els: els[find(els, "Order taken")].update(text="Order accepted by the kitchen"))[0] == "renamed Order taken \u2192 Order accepted by the kitchen"
        assert edits(m, board(), lambda els: els.pop(find(els, "Fee charged")))[0] == "- event Fee charged"
        lane = lambda els: next(e for e in els.values() if e["type"] == "container" and e["text"] == "Billing")
        put = lambda **e: lambda els: els.update(e999={"x": lane(els)["x"] + 700, "y": lane(els)["y"] + 20, **e})
        for orange in ("#FFA94D", "orange"):                           # as the script writes it, and as a person picks it
            assert "+ event Fee waived" in edits(m, board(), put(type="shape", kind="rounded", color=orange, w=200, h=64, text="Fee waived"))
        assert edits(m, board(), put(type="text", text="Ask the bank")) == []      # no change of the model: it stays where it is, as a sticky note does
        assert edits(m, board(), lambda els: els[find(els, "**Accept the order**")].update(text="**Accept the order**\n\u25cf done")) == ["~ slice Accept the order: planned \u2192 done"]
        assert edits(m, board(), lambda els: els[find(els, "? Who is told?")].update(text="? Who is told, and how?")) == ["- note ? Who is told?", "+ note ? Who is told, and how?"]
    assert "by_hand" not in run(tiny())["report"]                      # nothing was there before
    odd = edits(parse(ORDERING), new(), lambda els: els.update(e999={"type": "shape", "x": 0, "y": 0, "w": 9, "h": 9, "color": ["red"]}))
    assert odd[0].startswith("can't be told (")                        # what a board holds can stop this list, never the drawing


def test_the_report_compares_like_with_like():
    m = two_workflows()
    blocks = Board().write(run({**m, "timeline": "blocks"})["ops"])     # 0.32.0 could draw blocks without the model saying so
    for p, (d, v) in blocks.docs.items():
        if p.startswith("event-models/"):
            blocks.docs[p] = ({**d, "model": {k: x for k, x in d["model"].items() if k != "timeline"}}, v)
    assert run(m, blocks)["report"]["by_hand"] == []
    m = tiny()
    m["workflows"][0]["moments"].append({"slice": "Pay", "status": "planned"})
    no_status = lambda els: next(e for e in els.values() if e.get("text", "").startswith("**Pay**")).update(text="**Pay**")
    assert edits(m, Board().write(run(m)["ops"]), no_status) == []       # up to 0.38.0, a slice with nothing in it yet was drawn like that
    m = tiny()
    m["workflows"][0]["moments"] = [{**mo, "status": "planned"} for mo in m["workflows"][0]["moments"]]
    m["workflows"][0]["moments"].append({"slice": "Pay", "status": "planned", "command": "Pay", "trigger": {"screen": "Till", "role": "Buyer"}, "events": [{"name": "Paid", "lane": "Shop"}]})
    m["workflows"][0]["moments"].append({**m["workflows"][0]["moments"][1], "fed_by": ["Paid"]})
    def done(els):                                                     # a slice that comes back has its status over each place; someone changed the last one
        titles = sorted((e for e in els.values() if e["type"] == "text" and e["text"].startswith(f"**{m['workflows'][0]['moments'][1]['slice']}**")), key=lambda e: e["x"])
        assert len(titles) == 2
        titles[1]["text"] = titles[1]["text"].replace("\u25cb planned", "\u25cf done")
    assert edits(m, Board().write(run(m)["ops"]), done) == [f"~ slice {m['workflows'][0]['moments'][1]['slice']}: planned \u2192 done"]


def test_an_older_version_leaves_a_newer_whiteboard_alone():
    """A Whiteboard keeps a model of each region, and no earlier one. The Log in it says which version of the plugin has saved it."""
    model = ROOT / "reference" / "model.py"
    for minor, stops in ((OURS[1], False), (OURS[1] + 1, True)):
        board = Board().write(run(tiny())["ops"])
        path = next(p for p in board.docs if p.startswith("event-models/"))
        board.docs[path] = ({"region": "Shop", "model": tiny(log=[f"2026-12-26 19:08 event-model-edit v{OURS[0]}.{minor}: + slice See cart"])}, 1)
        with tempfile.TemporaryDirectory() as d:
            d = pathlib.Path(d)
            live = board.save(d)
            (d / "shop.md").write_text(write(parse(write(tiny()))))
            ask = lambda *args: subprocess.run([sys.executable, *map(str, args)], capture_output=True, text=True)
            for args in ((LAYOUT, d / "shop.md", "--live", *live, "--out", d / "ops"), (model, "convert", *live, "--out", d / "outlines")):
                got = ask(*args)
                said = got.stderr.startswith(f"'Shop' was written by event-modeling-workshop {OURS[0]}.{minor}, and this plugin is ") and "Nothing was changed." in got.stderr
                assert (got.returncode != 0) == stops == said and (d / args[-1]).exists() != stops, (args[1], got.stderr or got.stdout)
            got = ask(model, "brief", next(f for f in live if "saved" in f))
            assert not got.returncode and got.stdout.startswith("'Shop' was written by ") == stops and "\nShop: 1 workflow, 2 slices" in "\n" + got.stdout, got.stdout


def test_one_saved_model_is_one():
    with tempfile.TemporaryDirectory() as d:
        f = pathlib.Path(d) / "saved.txt"
        f.write_text("\n".join(json.dumps({"id": r, "data": {"region": r, "model": tiny(region=r)}, "version": 1}) for r in ("Shop", "Till")))
        out = subprocess.run([sys.executable, str(LAYOUT), "--model", str(f)], capture_output=True, text=True)
        assert out.returncode and "holds 2 saved models: Shop, Till. `model.py convert" in out.stderr


if __name__ == "__main__":
    failed = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_"):
            try:
                fn()
                print("ok  ", name)
            except AssertionError as e:
                failed += 1
                print("FAIL", name, e)
    sys.exit(1 if failed else 0)
