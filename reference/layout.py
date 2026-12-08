#!/usr/bin/env python3
"""Lay out one region of an event model for a Whiteboard.

The agent describes the model (what exists and how it connects) as JSON;
this script decides every position. Nothing here is Event Modeling: it only
draws the method's picture (time left to right, triggers on top, commands and
views in the middle, events at the bottom, in swimlanes) the same way each time.

    python3 layout.py model.json [--live live.json] [--out DIR]

model.json  see LAYOUT.md (next to this file) for the fields.
live.json   optional: the board's current elements, {"<id>": {element}, ...},
            as read from the live board. With it, the script reuses the ids of
            matching elements and emits only what changed, plus removals of
            elements it drew before that the model no longer has. Elements it
            did not draw (no region group) are never touched.
--out DIR   write ops-001.json, ops-002.json ... (at most 50 writes each,
            ready for db_write `ops`), order.json and report.json there.
            Without it, print one JSON object to stdout.

Coordinates are top-left, as a Whiteboard stores them.
"""
import hashlib
import json
import pathlib
import sys

COL = 264          # one moment of time
CARD_W, CARD_H = 200, 64
STACK_GAP = 10     # between a command's stacked events
LANE_PAD = 24      # inside a lane, top and bottom
LANE_GAP = 52      # between lanes (their titles stand 28 above)
SEG = 6400         # widest container the page draws reliably
SPEC_W, SPEC_GAP, SPECS_PER_ROW = 300, 40, 6
NOTE_W, NOTE_H, NOTES_PER_ROW = 300, 64, 4
AREA_GAP = 400
COLORS = {"command": "#74C0FC", "event": "#FFA94D", "view": "#8CE99A",
          "placeholder": "#ADB5BD", "action": "#99E9F2", "problem": "#F783AC",
          "question": "#FFE066", "assumption": "#D0BFFF", "status": "#DEE2E6",
          "summary": "#FFFFFF"}


def lines_h(text, per_line=18, pad=28, minimum=CARD_H):
    return max(minimum, pad + per_line * (text.count("\n") + 1))


class Region:
    def __init__(self, model):
        self.m = model
        self.x0, self.y0 = model.get("x", 0), model.get("y", 0)
        self.group = "g" + hashlib.sha1(model["region"].encode()).hexdigest()[:8]
        self.els = []          # (key, element) in back-to-front order
        self.warnings = []
        self.cards = {}        # key -> element, for arrows

    # ---- element helpers -------------------------------------------------
    def add(self, key, el):
        el["groups"] = [self.group]
        self.els.append((key, el))
        self.cards[key] = el
        return key

    def shape(self, key, x, y, w, h, text, color=None, kind="rounded", **kw):
        el = {"type": "shape", "kind": kind, "x": x, "y": y, "w": w, "h": h, "text": text}
        if color:
            el["color"] = color
        else:
            el.update(hollow=True, stroke="ink")
        el.update(kw)
        return self.add(key, el)

    def text(self, key, x, y, text, size="body", **kw):
        return self.add(key, dict({"type": "text", "x": x, "y": y, "text": text, "size": size}, **kw))

    def band(self, key, x, y, w, h, title):
        """A container, cut into segments the page can draw."""
        n, left = 0, w
        while left > 0:
            seg = min(SEG, left)
            self.add(f"{key}#{n}", {"type": "container", "x": x + n * SEG, "y": y,
                                    "w": seg, "h": h, "text": title if n == 0 else ""})
            left -= seg
            n += 1

    def arrow(self, a, b, from_side, to_side, bends=None):
        el = {"type": "arrow", "from": a, "to": b}
        if bends:
            el["bends"] = bends
        else:
            el.update(fromSide=from_side, toSide=to_side)
        self.add(f"arrow|{a}|{b}", el)

    # ---- the blueprint ----------------------------------------------------
    def blueprint(self):
        m, lanes = self.m, self.m["lanes"]
        moments = [(wf, mo) for wf in m["workflows"] for mo in wf["moments"]]
        if not moments:
            return self.x0, self.y0
        ncol = len(moments)
        width = 80 + ncol * COL
        x_of = lambda c: self.x0 + 40 + c * COL + (COL - CARD_W) // 2

        # heights
        def trig_text(t):
            body = "**" + (t.get("screen") or t.get("processor") or t.get("caller", "")) + "**"
            if t.get("fields"):
                body += "\n" + "\n".join(t["fields"][:4])
            return body

        def trig_h(t):
            h = lines_h(trig_text(t))
            return h + (34 if t.get("actions") else 0)

        role_h = {}
        for _, mo in moments:
            for t in (mo.get("trigger"), mo.get("reader")):
                if not t:
                    continue
                lane = t.get("role") or lanes.get("processors", "System")
                role_h[lane] = max(role_h.get(lane, 0), trig_h(t))
        top_lanes = [r for r in lanes.get("roles", []) if r in role_h]
        proc = lanes.get("processors", "System")
        if proc in role_h and proc not in top_lanes:
            top_lanes.append(proc)
        for lane in role_h:
            if lane not in top_lanes:
                self.warnings.append(f"Lane '{lane}' is used but not listed in lanes.roles")
                top_lanes.append(lane)

        ev_lanes = [l for l in lanes.get("events", []) + lanes.get("external", [])]
        stack = {l: 0 for l in ev_lanes}
        for _, mo in moments:
            per = {}
            for e in mo.get("events", []):
                per[e["lane"]] = per.get(e["lane"], 0) + 1
            for l, n in per.items():
                if l not in stack:
                    self.warnings.append(f"Event lane '{l}' is not listed in lanes.events or lanes.external")
                    stack[l] = 0
                    ev_lanes.append(l)
                stack[l] = max(stack[l], n)
        ev_lanes = [l for l in ev_lanes if stack[l]]          # no empty lanes

        # vertical positions
        y = self.y0
        head_y = y; y += 70                                   # workflow headings and summary cards
        max_summary = max([lines_h(wf.get("summary", ""), 18, 24, 0) for wf in m["workflows"]] + [0])
        y += max_summary + 16
        slice_y = y; y += 40
        lane_y = {}
        for l in top_lanes:
            y += LANE_GAP
            lane_y[l] = y
            y += role_h[l] + 2 * LANE_PAD
        y += 30
        axis_y = y; y += 30
        mid_y = y; y += CARD_H
        far_views = [i for i, (_, mo) in enumerate(moments) if mo.get("view")]
        bus_y0 = y + 16
        y = bus_y0 + 12 * max(1, len(far_views)) + 8
        for l in ev_lanes:
            y += LANE_GAP
            lane_y[l] = y
            y += stack[l] * (CARD_H + STACK_GAP) - STACK_GAP + 2 * LANE_PAD
        bottom = y + 24

        # frames first (they lie behind)
        self.band("area|blueprint", self.x0, self.y0 - 60, width, bottom - self.y0 + 60, "Blueprint")
        for l in top_lanes:
            self.band(f"lane|{l}", self.x0 + 12, lane_y[l], width - 24, role_h[l] + 2 * LANE_PAD, l)
        for l in ev_lanes:
            self.band(f"lane|{l}", self.x0 + 12, lane_y[l],
                      width - 24, stack[l] * (CARD_H + STACK_GAP) - STACK_GAP + 2 * LANE_PAD, l)
        self.add("axis", {"type": "arrow", "from": [self.x0 + 24, axis_y],
                          "to": [self.x0 + width - 24, axis_y], "label": "time"})

        # cards, column by column
        last_event, last_view, seen = {}, {}, {}
        col = 0
        for wf in m["workflows"]:
            wx = x_of(col)
            self.text(f"wf|{wf['name']}", wx, head_y, wf["name"], "large")
            if wf.get("summary"):
                self.shape(f"summary|{wf['name']}", wx, head_y + 54, 520, lines_h(wf["summary"], 18, 24, 0),
                           wf["summary"], COLORS["summary"], "rect", size="small", textAlign="left")
            for mo in wf["moments"]:
                x = x_of(col)
                name = mo.get("command") or mo.get("view")
                n = seen[(mo["slice"])] = seen.get(mo["slice"], 0) + 1
                tag = f"{mo['slice']}#{n}"
                self.text(f"slice|{tag}", x, slice_y, f"**{mo['slice']}**", "small", wrap=COL - 24)

                def trigger_card(t, role_key):
                    lane = t.get("role") or proc
                    label = trig_text(t) if not t.get("processor") else "⚙ " + t["processor"]
                    h = trig_h(t)
                    key = self.shape(f"{role_key}|{tag}", x - 10, lane_y[lane] + LANE_PAD, CARD_W + 20, h,
                                     label, None, "rect", size="small", textAlign="left" if t.get("screen") else "center")
                    acts = t.get("actions", [])
                    if acts:
                        pw = max(48, (CARD_W - 8 * (len(acts) - 1)) // len(acts))
                        for i, a in enumerate(acts[:3]):
                            self.shape(f"action|{tag}|{role_key}|{a}", x + i * (pw + 8), lane_y[lane] + LANE_PAD + h - 32,
                                       pw, 24, a, COLORS["action"], "pill", size="small")
                    return key

                if mo.get("command"):
                    cmd = self.shape(f"command|{tag}", x, mid_y, CARD_W, CARD_H, mo["command"], COLORS["command"])
                    t = mo.get("trigger")
                    if t:
                        tk = trigger_card(t, "trigger")
                        self.arrow(tk, cmd, "bottom", "top")
                        if t.get("reads"):
                            src = last_view.get(t["reads"])
                            if src:
                                self.arrow(src[1], tk, "top", "left")
                            else:
                                self.warnings.append(f"No to-do list: '{t.get('processor')}' reads view '{t['reads']}', which no earlier moment draws")
                        elif t.get("processor"):
                            self.warnings.append(f"No to-do list: processor '{t['processor']}' reads no view")
                    else:
                        self.warnings.append(f"No trigger: command '{mo['command']}' in slice '{mo['slice']}'")
                    if not mo.get("events"):
                        self.warnings.append(f"Broken chain: command '{mo['command']}' in slice '{mo['slice']}' has no event")
                elif mo.get("view"):
                    view = self.shape(f"view|{tag}", x, mid_y, CARD_W, CARD_H, mo["view"], COLORS["view"])
                    prev = last_view.get(mo["view"], (-1, None))[0]
                    level = far_views.index(col)
                    fed = 0
                    for ev in mo.get("fed_by", []):
                        src = last_event.get(ev)
                        if not src:
                            self.warnings.append(f"Implausible order: view '{mo['view']}' in slice '{mo['slice']}' is fed by '{ev}', which no earlier moment records")
                            continue
                        if src[0] < prev:
                            continue                      # already shown feeding the earlier occurrence
                        fed += 1
                        bus = bus_y0 + 12 * level - (mid_y + CARD_H // 2)
                        self.arrow(src[1], view, "right", "bottom", ["h", CARD_W // 2 + 16, bus])
                    if not fed and prev < 0:
                        self.warnings.append(f"No source: view '{mo['view']}' in slice '{mo['slice']}' has no feeding event")
                    last_view[mo["view"]] = (col, view)
                    r = mo.get("reader")
                    if r:
                        rk = trigger_card(r, "reader")
                        self.arrow(view, rk, "top", "bottom")
                elif not all(e["lane"] in lanes.get("external", []) for e in mo.get("events", [])):
                    self.warnings.append(f"Broken chain: slice '{mo['slice']}' has our events but no command")

                # events, stacked per lane under their command
                per, first = {}, True
                for e in mo.get("events", []):
                    i = per[e["lane"]] = per.get(e["lane"], 0) + 1
                    ph = e.get("placeholder")
                    key = self.shape(f"event|{tag}|{e['name']}", x, lane_y[e["lane"]] + LANE_PAD + (i - 1) * (CARD_H + STACK_GAP),
                                     CARD_W, CARD_H, ("??? " if ph else "") + e["name"],
                                     COLORS["placeholder" if ph else "event"])
                    last_event[e["name"]] = (col, key)
                    if mo.get("command") and first:
                        self.arrow(f"command|{tag}", key, "bottom", "top")   # one arrow to the stack
                        first = False
                col += 1
        return self.x0 + width, bottom

    # ---- specs and findings ------------------------------------------------
    def spec_card(self, key, x, y, item):
        text = "**" + item["name"] + "**" + "".join("\n" + f for f in item.get("fields", []))
        h = lines_h(text, 17, 24, 44)
        self.shape(key, x, y, SPEC_W - 80, h, text, COLORS[item.get("kind", "event")],
                   size="small", textAlign="left")
        return h

    def specs(self, left, top):
        specs = self.m.get("specs", [])
        if not specs:
            return left, top, top
        # measure
        def height(s):
            h = 70
            for part in ("given", "when", "then"):
                items = s.get(part, [])
                h += 26 + (sum(lines_h("x" + "\n" * len(i.get("fields", [])), 17, 24, 44) + 8 for i in items) or 30)
            return h + 16
        rows = [specs[i:i + SPECS_PER_ROW] for i in range(0, len(specs), SPECS_PER_ROW)]
        row_h = [max(height(s) for s in row) for row in rows]
        w = 48 + min(len(specs), SPECS_PER_ROW) * (SPEC_W + SPEC_GAP)
        h = 60 + sum(rh + LANE_GAP for rh in row_h)
        self.band("area|specs", left, top - 60, w, h + 60, "Specs")
        y = top
        for r, row in enumerate(rows):
            y += LANE_GAP
            for c, s in enumerate(row):
                x = left + 24 + c * (SPEC_W + SPEC_GAP)
                key = f"spec|{s['slice']}|{s['title']}"
                self.add(key, {"type": "container", "x": x, "y": y, "w": SPEC_W, "h": row_h[r], "text": s["slice"]})
                self.text(key + "|head", x + 12, y + 10, f"*{s.get('side', 'command')} side*\n{s['title']}", "small", wrap=SPEC_W - 24)
                cy = y + 70
                for part in ("given", "when", "then"):
                    if part == "when" and not s.get("when"):
                        continue
                    self.text(f"{key}|{part}", x + 12, cy, part, "small")
                    cy += 4
                    items = s.get(part, [])
                    if not items:
                        self.text(f"{key}|{part}|none", x + 70, cy, "no events" if part != "then" or s.get("side") != "query" else "unchanged", "small")
                        cy += 30
                    for i, item in enumerate(items):
                        cy += self.spec_card(f"{key}|{part}|{i}", x + 68, cy, item) + 8
                    cy += 22
            y += row_h[r]
        return left + w, top + h, top + h

    def findings(self, left, top):
        notes = self.m.get("findings", [])
        if not notes:
            return
        groups = {}
        for n in notes:
            groups.setdefault(n.get("slice") or self.m["region"], []).append(n)
        w = 48 + NOTES_PER_ROW * (NOTE_W + 16)
        h = 40 + sum(44 + ((len(g) + NOTES_PER_ROW - 1) // NOTES_PER_ROW) * (NOTE_H + 12) for g in groups.values())
        self.band("area|findings", left, top, w, h, "Findings")
        y = top + 24
        for name, g in groups.items():
            self.text(f"findings|{name}", left + 24, y, f"**{name}**", "body")
            y += 36
            for i, n in enumerate(g):
                self.shape(f"note|{name}|{n['text']}", left + 24 + (i % NOTES_PER_ROW) * (NOTE_W + 16),
                           y + (i // NOTES_PER_ROW) * (NOTE_H + 12), NOTE_W, NOTE_H, n["text"],
                           COLORS[n.get("kind", "problem")], size="small", textAlign="left")
            y += ((len(g) + NOTES_PER_ROW - 1) // NOTES_PER_ROW) * (NOTE_H + 12) + 8

    def status(self):
        y = self.y0 - 140 - 44 * len(self.m["workflows"])
        self.text("region", self.x0, y - 70, self.m["region"], "title")
        for i, wf in enumerate(self.m["workflows"]):
            self.shape(f"status|{wf['name']}|name", self.x0, y + i * 44, 560, 36,
                       f"**{wf['name']}** · {wf.get('purpose', '')}", COLORS["status"], "pill", size="small", textAlign="left")
            if wf.get("status"):
                self.shape(f"status|{wf['name']}|step", self.x0 + 576, y + i * 44, 420, 36,
                           wf["status"], COLORS["status"], "pill", size="small")

    def build(self):
        self.status()
        right, bottom = self.blueprint()
        _, _, spec_bottom = self.specs(right + AREA_GAP, self.y0)
        self.findings(right + AREA_GAP, spec_bottom + 120)
        return self


def signature(el, name_of):
    """What makes two elements 'the same thing' across runs."""
    if el["type"] == "arrow":
        f, t = el["from"], el["to"]
        return ("arrow", name_of(f) if isinstance(f, str) else "pt", name_of(t) if isinstance(t, str) else "pt")
    return (el["type"], el.get("kind"), el.get("color"), el.get("text", ""))


def reconcile(region, live):
    """Give computed elements ids: reuse a live element's id when it is the same thing."""
    mine = {i: e for i, e in live.items() if region.group in e.get("groups", [])}
    nums = [int(i[1:]) for i in live if i[:1] == "e" and i[1:].isdigit()]
    next_id = max(nums + [region.m.get("start_id", 1) - 1]) + 1
    pool = {}
    sig_live = lambda e: signature(e, lambda i: signature(live[i], str) if i in live and live[i]["type"] != "arrow" else i)
    for i, e in mine.items():
        pool.setdefault(sig_live(e), []).append(i)
    ids, ops, order = {}, [], []
    sig_new = lambda e: signature(e, lambda k: signature(region.cards[k], str))
    for key, el in region.els:                       # non-arrows first, so arrows can name ids
        if el["type"] == "arrow":
            continue
        cands = pool.get(sig_new(el), [])
        if cands:
            ids[key] = cands.pop(0)
        else:
            ids[key] = f"e{next_id}"
            next_id += 1
    for key, el in region.els:
        if el["type"] != "arrow":
            continue
        cands = pool.get(sig_new(el), [])
        if cands:
            ids[key] = cands.pop(0)
        else:
            ids[key] = f"e{next_id}"
            next_id += 1
    added = changed = 0
    for key, el in region.els:
        out = dict(el)
        if out["type"] == "arrow":
            for end in ("from", "to"):
                if isinstance(out[end], str):
                    out[end] = ids[out[end]]
        i = ids[key]
        order.append(i)
        if i in live:
            diff = {k: v for k, v in out.items() if live[i].get(k) != v}
            if out["type"] == "arrow" and "bends" in live[i] and "bends" not in out:
                diff["bends"] = None
            if diff:
                ops.append({"op": "update", "path": f"elements/{i}", "data": diff})
                changed += 1
        else:
            ops.append({"op": "set", "path": f"elements/{i}", "data": out})
            added += 1
    gone = [i for c in pool.values() for i in c]
    for i in gone:
        ops.append({"op": "delete", "path": f"elements/{i}"})
    others = [i for i in live if i not in mine]
    report = {"elements_in_region": len(region.els), "elements_on_board_after": len(others) + len(region.els),
              "added": added, "changed": changed, "removed": len(gone), "warnings": region.warnings,
              "budget": "over 800: split before writing" if len(others) + len(region.els) > 800
                        else "past 640: propose a split" if len(others) + len(region.els) > 640 else "ok"}
    return ops, order, others, report


def main(argv):
    if len(argv) < 2:
        sys.exit(__doc__)
    model = json.loads(pathlib.Path(argv[1]).read_text())
    live = json.loads(pathlib.Path(argv[argv.index("--live") + 1]).read_text()) if "--live" in argv else {}
    region = Region(model).build()
    ops, order, others, report = reconcile(region, live)
    result = {"report": report, "order_of_region": order, "ops": ops}
    if "--out" in argv:
        out = pathlib.Path(argv[argv.index("--out") + 1])
        out.mkdir(parents=True, exist_ok=True)
        for n in range(0, len(ops), 50):
            (out / f"ops-{n // 50 + 1:03d}.json").write_text(json.dumps(ops[n:n + 50], ensure_ascii=False))
        (out / "order.json").write_text(json.dumps(order))
        (out / "report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False))
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main(sys.argv)
