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
EXAMPLE = json.loads((ROOT / "examples" / "order-demo" / "model.json").read_text())


def run(model, live=None, html=False):
    with tempfile.TemporaryDirectory() as d:
        d = pathlib.Path(d)
        (d / "m.json").write_text(json.dumps(model))
        args = [sys.executable, str(LAYOUT), str(d / "m.json")]
        if live is not None:
            (d / "live.json").write_text(json.dumps(live))
            args += ["--live", str(d / "live.json")]
        if html:
            args += ["--html", str(d / "b.html")]
        out = subprocess.run(args, capture_output=True, text=True)
        assert out.returncode == 0, out.stderr
        res = json.loads(out.stdout)
        if html:
            res["html"] = (d / "b.html").read_text()
        return res


def apply(ops, live=None):
    live = dict(live or {})
    for op in ops:
        i = op["path"].split("/")[1]
        if op["op"] == "set":
            live[i] = op["data"]
        elif op["op"] == "update":
            live[i] = {**live[i], **op["data"]}
        else:
            del live[i]
    return live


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
    assert r["slices"] == {"done": 22, "planned": 1, "in progress": 1}
    assert any("OrderModel" in o for o in r["observations"])


def test_rerun_changes_nothing_and_spares_other_elements():
    live = apply(run(EXAMPLE)["ops"])
    live["e9999"] = {"type": "shape", "kind": "rounded", "x": 1, "y": 1, "w": 9, "h": 9, "text": "a person's note"}
    res = run(EXAMPLE, live)
    assert res["ops"] == []
    assert res["report"]["elements_on_board_after"] == len(live)


def test_model_change_is_incremental():
    live = apply(run(EXAMPLE)["ops"])
    m = copy.deepcopy(EXAMPLE)
    m["findings"] = m["findings"][1:]
    m["workflows"][0]["moments"][0]["command"] = "PlaceOrder"
    res = run(m, live)
    kinds = [op["op"] for op in res["ops"]]
    assert "delete" in kinds and "set" in kinds
    assert len(res["ops"]) < 40, len(res["ops"])
    assert run(m, apply(res["ops"], live))["ops"] == []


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
    assert run(m)["report"]["budget"].startswith("over 800")


def test_html_board_carries_the_model():
    html = run(EXAMPLE, html=True)["html"]
    assert html.startswith("<!DOCTYPE html>") and "PlaceOrderCommand" in html and 'id="model"' in html
    assert "http://" not in html.replace("http://www.w3.org", "")       # self-contained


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
    assert note["h"] >= 22 + 17 * (len(long) // 30)                     # tall enough that the page does not cut it
    lanes = [e for e in els.values() if e["type"] == "container" and e.get("text") in ("Shop", "Customer")]
    cards = [e for e in els.values() if e["type"] == "shape" and e.get("text") in ("AddItem", "ItemAdded")]
    assert min(c["x"] for c in cards) >= min(l["x"] for l in lanes) + 200  # lane names have a gutter of their own


def test_board_doc_lists_the_fills_the_script_draws():
    sys.path.insert(0, str(ROOT / "reference"))
    import layout
    doc = (ROOT / "reference" / "BOARD.md").read_text()
    section = doc[doc.index("## Notes area"):doc.index("## Legend")]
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
    big = tiny()
    big["workflows"][0]["moments"][0]["events"] = [{"name": f"E{i}", "lane": "Shop"} for i in range(30)]
    big["workflows"][0]["moments"][1]["fed_by"] = ["E0"]
    big["workflows"].append(two_workflows()["workflows"][1])
    big["workflows"][1]["moments"][1]["fed_by"] = ["ItemRated"]
    assert run(big)["report"]["timeline"].startswith("a block per workflow")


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
    old = apply(run(b)["ops"])
    with tempfile.TemporaryDirectory() as d:
        d = pathlib.Path(d)
        (d / "a.json").write_text(json.dumps(a)); (d / "b.json").write_text(json.dumps(b))
        merged = json.loads(subprocess.run([sys.executable, str(LAYOUT), "--merge", str(d / "a.json"), str(d / "b.json")],
                                           capture_output=True, text=True, check=True).stdout)
        assert [w["name"] for w in merged["workflows"]] == ["Buy", "Rate"] and merged["lanes"]["roles"] == ["Buyer", "Seller"]
        assert merged["region"] == "Shop"
        (d / "m.json").write_text(json.dumps(merged)); (d / "live.json").write_text(json.dumps(old))
        res = json.loads(subprocess.run([sys.executable, str(LAYOUT), str(d / "m.json"), "--live", str(d / "live.json"), "--retire", "Ratings"],
                                        capture_output=True, text=True, check=True).stdout)
    after = apply(res["ops"], old)
    assert not [e for e in after.values() if "Ratings" != "Shop" and e.get("groups") == old[next(iter(old))]["groups"]]   # the old region is gone
    assert res["model_doc"]["path"].startswith("event-models/g") and res["model_doc"]["data"]["model"] == merged
    again = run(res["model_doc"]["data"]["model"], after)                                   # the saved model redraws the same board
    assert again["report"]["added"] == again["report"]["changed"] == again["report"]["removed"] == 0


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
