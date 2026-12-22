#!/usr/bin/env python3
"""Tests for reference/layout.py. Run: python3 tests/test_layout.py  (or pytest tests/)."""
import copy
import json
import pathlib
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
LAYOUT = ROOT / "reference" / "layout.py"
sys.path.insert(0, str(ROOT / "reference"))
from model import load  # noqa: E402

EXAMPLE = load(ROOT / "examples" / "order-demo" / "order.md")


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
        assert "*query side*\n**An empty cart**" in texts and "unchanged" in texts      # and it is drawn as BOARD.md says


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
    for kind in ("problem", "question", "assumption", "accepted", "placeholder"):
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


def test_an_automation_is_one_slice():
    res = run(automation("Charge"))
    heads = [e for e in apply(res["ops"]).values() if e["type"] == "text" and e["text"].startswith("**Charge**")]
    assert res["report"]["warnings"] == [] and res["report"]["slices"] == {"planned": 1} and len(heads) == 1
    assert "Split step: the to-do list 'OrdersToCharge'" in " ".join(run(automation("Orders to charge"))["report"]["warnings"])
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
        f.write_text(json.dumps(automation("Orders to charge")))
        out = subprocess.run([sys.executable, str(LAYOUT), str(f), "--report"], capture_output=True, text=True, check=True).stdout
        assert "Split step" in json.loads(out)["warnings"][0] and list(pathlib.Path(d).iterdir()) == [f]


def test_a_refusal_says_why():
    m = tiny()
    m["specs"] = [{"slice": "Add item", "side": "command", "title": "Sold out", "given": [{"name": "ItemAdded"}],
                   "when": [{"kind": "command", "name": "AddItem"}], "then": [], "refused": "the item is sold out"}]
    assert "refused: the item is sold out" in [e.get("text") for e in apply(run(m)["ops"]).values()]


def test_text_always_fits_its_card():
    sys.path.insert(0, str(ROOT / "reference"))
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
        assert by_call and all(len(b) <= 50 and len(json.dumps(b)) < 64_000 for kind in ("ops", "files", "deletes") for b in load(kind))
        key = lambda o: o["path"]
        assert sorted(by_file + [o for b in load("deletes") for o in b], key=key) == sorted(by_call, key=key)   # nothing left of the first run
        assert run(m, board.write(by_call))["ops"] == []
        saved = pathlib.Path(board.save(d)[-1])
        out = subprocess.run([sys.executable, str(LAYOUT), "--model", str(saved)], capture_output=True, text=True, check=True).stdout
        assert json.loads(out) == m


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
