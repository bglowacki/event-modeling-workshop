#!/usr/bin/env python3
"""Lay out one region of an event model for a Whiteboard.

The agent describes the model (what exists and how it connects) as JSON;
this script decides every position. Nothing here is Event Modeling: it only
draws the method's picture (time left to right, triggers on top, commands and
views in the middle, events at the bottom, in swimlanes) the same way each time.

    python3 layout.py model.json [--live live.json] [--out DIR] [--html FILE]
    python3 layout.py --group "<region name>"      print the region's group id (BOARD.md -> Reading the board cheaply)
    python3 layout.py --merge a.json b.json [--region NAME]      print one model made of several regions' models

--retire NAME  with --live: also remove everything drawn for the region NAME (one merged into this model).

model.json  see LAYOUT.md (next to this file) for the fields.
live.json   optional: the board's current elements, {"<id>": {element}, ...},
            as read from the live board. With it, the script reuses the ids of
            matching elements and emits only what changed, plus removals of
            elements it drew before that the model no longer has. Elements it
            did not draw (no region group) are never touched.
--out DIR   write ops-001.json, ops-002.json ... (at most 50 writes each,
            ready for db_write `ops`), order.json and report.json there.
            Without it, print one JSON object to stdout.

--html FILE write the same layout as one self-contained HTML page (the HTML board:
            for when no Whiteboard is available, or to look at a layout before writing it).

Coordinates are top-left, as a Whiteboard stores them.
"""
import hashlib
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

COL = 288          # one moment of time
CARD_W, CARD_H = 200, 64
LANE_PAD = 24      # inside a lane, top and bottom
LANE_GAP = 52      # between lanes (their titles stand 28 above)
SEG = 6400         # widest container the page draws reliably
NOTE_W, NOTE_H = 300, 64
GUTTER = 200       # left of the first column, where lane names sit
ONE_TIMELINE = 24  # columns: up to here a region's workflows share one timeline, past it each gets a block
BUS_LEVELS = 6     # levels that arrows into views travel on; views far apart can share one
COLORS = {"command": "#74C0FC", "event": "#FFA94D", "view": "#8CE99A",
          "placeholder": "#ADB5BD", "action": "#99E9F2", "problem": "#F783AC",
          "question": "#FFE066", "assumption": "#D0BFFF", "status": "#DEE2E6",
          "summary": "#FFFFFF", "accepted": "#DEE2E6"}


STATUS = {"planned": "\u25cb", "in progress": "\u25d0", "done": "\u25cf"}


def group_id(region):
    """The id every element of a region carries in `groups`; the same for a region name on every run."""
    return "g" + hashlib.sha1(region.encode()).hexdigest()[:8]


def wrapped(text, chars):
    """How many lines the page will need for this text in a box that fits about `chars` characters a line."""
    return sum(max(1, -(-len(line) // chars)) for line in text.split("\n"))


def lines_h(text, per_line=18, pad=28, minimum=CARD_H, chars=10 ** 6):
    return max(minimum, pad + per_line * wrapped(text, chars))


NOTE_CHARS, WORD_CHARS = 30, 26      # characters a line: in a finding card, in a screen's words


def note_h(text):
    return lines_h(text, 17, 22, NOTE_H, NOTE_CHARS)       # as tall as its text, so the page never cuts it


class Region:
    def __init__(self, model):
        self.m = model
        self.x0, self.y0 = model.get("x", 0), model.get("y", 0)
        self.group = group_id(model["region"])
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
        if h == CARD_H and "\n" not in text and len(text) > 19:
            el["size"] = "small"                                      # long class names still fit their card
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

    def arrow(self, a, b, from_side, to_side):
        self.add(f"arrow|{a}|{b}", {"type": "arrow", "from": a, "to": b, "fromSide": from_side, "toSide": to_side})

    def line(self, key, x1, y1, x2, y2):
        """A plain straight line: part of a route the script draws itself."""
        self.add(key, {"type": "stroke", "x": x1, "y": y1, "points": [0, 0, x2 - x1, y2 - y1], "color": "ink", "width": 2})

    def drop(self, key, x, y, target, to_side):
        """A short straight arrow from a point on a rail into a card."""
        self.add(key, {"type": "arrow", "from": [x, y], "to": target, "toSide": to_side})

    # ---- one workflow, one block ---------------------------------------------
    def workflow(self, wf, top, merged=False):
        """Draw one block: one workflow, or (merged) every workflow of the region on one timeline. Returns its bottom edge."""
        lanes, name = self.m["lanes"], wf["name"]
        moments = wf["moments"]
        K = lambda *parts: "|".join((name,) + parts)
        wf_of = lambda mo: mo.get("_wf", name)
        sk = lambda mo: (wf_of(mo), mo["slice"])                      # a slice is its workflow's
        proc = lanes.get("processors", "System")
        external = lanes.get("external", [])

        # which feeding events come from another workflow: they are drawn here as references
        local = {e["name"] for mo in moments for e in mo.get("events", [])}
        def refs_of(mo):
            return [ev for ev in mo.get("fed_by", []) if ev not in local and ev in self.home]
        span = lambda mo: max(1, len(mo.get("events", [])), len(refs_of(mo)))
        ncol = sum(span(mo) for mo in moments) or 1
        width = GUTTER + 40 + ncol * COL
        x_of = lambda c: self.x0 + GUTTER + c * COL + (COL - CARD_W) // 2   # the gutter keeps lane names clear of the first column

        def trig_text(t):
            body = "**" + (t.get("screen") or t.get("processor") or t.get("caller") or t.get("placeholder", "")) + "**"
            if t.get("fields"):
                body += "\n" + "\n".join(t["fields"][:4])
            return body
        trig_h = lambda t: lines_h(trig_text(t), chars=WORD_CHARS) + 30 * len(t.get("actions", [])[:4]) + (6 if t.get("actions") else 0)

        role_h = {}
        for mo in moments:
            for t in (mo.get("trigger"), mo.get("reader")):
                if t:
                    lane = t.get("role") or proc
                    role_h[lane] = max(role_h.get(lane, 0), trig_h(t))
        top_lanes = [r for r in lanes.get("roles", []) if r in role_h]
        if proc in role_h and proc not in top_lanes:
            top_lanes.append(proc)
        for lane in role_h:
            if lane not in top_lanes:
                self.warnings.append(f"Lane '{lane}' is used but not listed in lanes.roles")
                top_lanes.append(lane)
        ev_lanes, used = lanes.get("events", []) + external, set()
        for mo in moments:
            for e in mo.get("events", []):
                used.add(e["lane"])
            for ev in refs_of(mo):
                used.add(self.home[ev][1])
        for l in sorted(used - set(ev_lanes)):
            self.warnings.append(f"Event lane '{l}' is not listed in lanes.events or lanes.external")
            ev_lanes = ev_lanes + [l]
        ev_lanes = [l for l in ev_lanes if l in used]            # no empty lanes

        # specs and notes sit under the slice they belong to
        specs, notes = {}, {}
        def home_slice(item):                                        # the first moment of the slice it names
            for mo in moments:
                if mo["slice"] == item.get("slice") and item.get("workflow", wf_of(mo)) == wf_of(mo):
                    return sk(mo)
        for sp in self.m.get("specs", []):
            if home_slice(sp):
                specs.setdefault(home_slice(sp), []).append(sp)
        for n in self.m.get("findings", []):
            if n.get("slice") and home_slice(n):
                notes.setdefault(home_slice(n), []).append(n)

        def spec_h(sp):
            h = 64
            for part in ("given", "when", "then"):
                if part == "when" and not sp.get("when"):
                    continue
                items = sp.get(part, [])
                h += 22 + (sum(lines_h("x" + "\n" * len(i.get("fields", [])), 17, 24, 44) + 8 for i in items) or 28)
            return h + 12

        # vertical positions
        y = top
        head_y = y
        sum_h = lines_h(wf.get("summary", ""), 18, 24, 0) if wf.get("summary") else 0
        chapters, c = [], 0                                          # merged: (workflow, first column, columns)
        for mo in moments:
            if not chapters or chapters[-1][0] != wf_of(mo):
                chapters.append([wf_of(mo), c, 0])
            chapters[-1][2] += span(mo); c += span(mo)
        if merged:
            y += max(wrapped(w, max(8, (n * COL - 24) // 15)) for w, _, n in chapters) * 34 + 24
        else:
            y += 60 + sum_h + 20
        slice_y = y; y += 44
        lane_y = {}
        for l in top_lanes:
            y += LANE_GAP; lane_y[l] = y; y += role_h[l] + 2 * LANE_PAD
        y += 30; axis_y = y; y += 30
        mid_y = y; y += CARD_H
        view_cols, c = [], 0
        for mo in moments:
            if mo.get("view"):
                view_cols.append(c)
            c += span(mo)
        bus_y0 = y + 44
        y = bus_y0 + 12 * min(max(1, len(view_cols)), BUS_LEVELS) + 8
        for l in ev_lanes:
            y += LANE_GAP; lane_y[l] = y; y += CARD_H + 2 * LANE_PAD
        lanes_bottom = y
        width_of = {}                                                # columns a slice spans at its first appearance
        for mo in moments:
            width_of.setdefault(sk(mo), span(mo))
        rows = lambda items, k: [items[i:i + k] for i in range(0, len(items), k)]
        spec_top = notes_top = None
        if notes:                                                    # findings first: short, and what a reader should see
            y += LANE_GAP; notes_top = y
            row_hs = lambda ns, k: [max(note_h(n["text"]) for n in row) for row in rows(ns, k)]
            y += max(sum(h + 10 for h in row_hs(ns, width_of[sl])) for sl, ns in notes.items()) + 2 * LANE_PAD
        notes_bottom = y
        if specs:
            y += LANE_GAP; spec_top = y
            y += max(sum(max(spec_h(sp) for sp in row) + 24 for row in rows(sps, width_of[sl])) for sl, sps in specs.items()) + 2 * LANE_PAD
        bottom = y + 24

        # frames first (they lie behind)
        self.band(K("frame"), self.x0, top - 16, width, bottom - top + 16, "")
        for l in top_lanes:
            self.band(K("lane", l), self.x0 + 12, lane_y[l], width - 24, role_h[l] + 2 * LANE_PAD, l)
        for l in ev_lanes:
            self.band(K("lane", l), self.x0 + 12, lane_y[l], width - 24, CARD_H + 2 * LANE_PAD, l)
        if specs:
            self.band(K("specs"), self.x0 + 12, spec_top, width - 24, bottom - 24 - spec_top, "Specs")
        if notes:
            self.band(K("findings"), self.x0 + 12, notes_top, width - 24, notes_bottom - notes_top, "Findings")
        self.add(K("axis"), {"type": "arrow", "from": [self.x0 + 24, axis_y],
                             "to": [self.x0 + width - 24, axis_y], "label": "time"})
        if merged:                                                   # one timeline: each workflow is a stretch of it
            for w, c0, n in chapters:
                edge = self.x0 + GUTTER + c0 * COL
                self.text(K("heading", w), edge + 12, head_y, w, "large", wrap=n * COL - 24)
                if c0:
                    self.line(K("chapter", w), edge, head_y, edge, lanes_bottom)
        else:
            self.text(K("heading"), self.x0 + 24, head_y, name, "large")
        if wf.get("summary") and not merged:
            self.shape(K("summary"), self.x0 + 24, head_y + 52, 560, sum_h, wf["summary"],
                       COLORS["summary"], "rect", size="small", textAlign="left")

        last_event, last_view, seen, col = {}, {}, {}, 0
        for mo in moments:
            x = x_of(col)
            n = seen[sk(mo)] = seen.get(sk(mo), 0) + 1
            tag = (wf_of(mo) + "/" if merged else "") + f"{mo['slice']}#{n}"
            st = mo.get("status")
            if st and st not in STATUS:
                self.warnings.append(f"Unknown status '{st}' on slice '{mo['slice']}' (use planned, in progress or done)")
            self.text(K("slice", tag), x, slice_y, f"**{mo['slice']}**" + (f"\n{STATUS[st]} {st}" if st in STATUS else ""), "small", wrap=COL - 24)
            if st in STATUS and n == 1:
                self.status_count[st] = self.status_count.get(st, 0) + 1

            def trigger_card(t, role_key):
                lane = t.get("role") or proc
                label = trig_text(t) if not t.get("processor") else "⚙ " + t["processor"]
                h = trig_h(t)
                if t.get("placeholder"):                              # nobody is known to do this
                    return self.shape(K(role_key, tag), x - 10, lane_y[lane] + LANE_PAD, CARD_W + 20, h,
                                      "??? " + t["placeholder"], COLORS["placeholder"], size="small")
                if t.get("screen"):                                   # a frame, its words at the top, its buttons at the bottom
                    key = self.shape(K(role_key, tag), x - 10, lane_y[lane] + LANE_PAD, CARD_W + 20, h, "", None, "rect")
                    self.text(K(role_key, tag, "words"), x, lane_y[lane] + LANE_PAD + 8, label, "small", wrap=CARD_W)
                else:
                    key = self.shape(K(role_key, tag), x - 10, lane_y[lane] + LANE_PAD, CARD_W + 20, h, label, None, "rect", size="small")
                acts = t.get("actions", [])[:4]
                for i, a in enumerate(acts):                          # one button per row, so labels never wrap
                    self.shape(K("action", tag, role_key, a), x, lane_y[lane] + LANE_PAD + h - 30 * (len(acts) - i) - 2,
                               CARD_W, 24, a, COLORS["action"], "pill", size="small")
                return key

            if mo.get("command"):
                cmd = self.shape(K("command", tag), x, mid_y, CARD_W, CARD_H, mo["command"], COLORS["command"])
                t = mo.get("trigger")
                if t:
                    tk = trigger_card(t, "trigger")
                    self.arrow(tk, cmd, "bottom", "top")
                    if t.get("reads"):
                        src = last_view.get(t["reads"])
                        if src:
                            self.arrow(src[1], tk, "top", "left")
                        else:
                            self.warnings.append(f"No to-do list: '{t.get('processor')}' in '{name}' reads view '{t['reads']}', which no earlier moment of the workflow draws")
                    elif t.get("processor") and not t.get("placeholder"):
                        self.warnings.append(f"No to-do list: processor '{t['processor']}' in '{name}' reads no view")
                else:
                    self.warnings.append(f"No trigger: command '{mo['command']}' in slice '{mo['slice']}'")
                if not mo.get("events"):
                    self.warnings.append(f"Broken chain: command '{mo['command']}' in slice '{mo['slice']}' has no event")
            elif mo.get("view"):
                vph = mo.get("placeholder")
                view = self.shape(K("view", tag), x, mid_y, CARD_W, CARD_H, ("??? " if vph else "") + mo["view"],
                                  COLORS["placeholder" if vph else "view"], **({"size": "small"} if vph else {}))
                self.readers.setdefault(mo["view"], set()).add(sk(mo))
                prev = last_view.get(mo["view"], (-1, None))[0]
                level = view_cols.index(col) % BUS_LEVELS
                rail_y = bus_y0 + 12 * level                           # this view's own level
                tap = CARD_W // 2 - 16 - 14 * level                     # where its lines leave an event, right of centre
                taps, fed = [], 0
                for i, ev in enumerate(refs_of(mo)):                # facts recorded in another workflow
                    wf_from, lane = self.home[ev]
                    rk = self.add(K("ref", tag, ev), {"type": "shape", "kind": "rounded", "x": x_of(col + i),
                                                       "y": lane_y[lane] + LANE_PAD, "w": CARD_W, "h": CARD_H,
                                                       "hollow": True, "stroke": COLORS["event"], "size": "small",
                                                       "text": f"{ev}\n*from {wf_from}*"})
                    if i == 0:
                        self.arrow(rk, view, "top", "bottom")
                    else:
                        taps.append((K("ref", tag, ev), x_of(col + i) + CARD_W // 2, lane_y[lane] + LANE_PAD))
                    fed += 1
                for ev in mo.get("fed_by", []):
                    if ev in refs_of(mo):
                        continue
                    src = last_event.get(ev)
                    if not src:
                        self.warnings.append(f"Implausible order: view '{mo['view']}' in slice '{mo['slice']}' is fed by '{ev}', which no earlier moment records" if ev in local
                                             else f"No source: view '{mo['view']}' in slice '{mo['slice']}' is fed by '{ev}', which no workflow records")
                        continue
                    if src[0] < prev:
                        continue                                      # already shown feeding the earlier occurrence
                    fed += 1
                    taps.append((src[1], self.cards[src[1]]["x"] + CARD_W // 2 + tap, self.cards[src[1]]["y"]))
                if taps:                                              # one rail per view: stubs up from the events, one arrow in
                    vx = x + CARD_W // 2
                    for k, tx, ty in taps:
                        self.line(K("feed", tag, k), tx, ty, tx, rail_y)
                    self.line(K("feed", tag, "rail"), min(t[1] for t in taps), rail_y, max(vx, max(t[1] for t in taps)), rail_y)
                    self.drop(K("feed", tag, "in"), vx, rail_y, view, "bottom")
                if not fed and prev < 0:
                    self.warnings.append(f"No source: view '{mo['view']}' in slice '{mo['slice']}' has no feeding event")
                last_view[mo["view"]] = (col, view)
                if mo.get("reader"):
                    self.arrow(view, trigger_card(mo["reader"], "reader"), "top", "bottom")
            elif not all(e["lane"] in external for e in mo.get("events", [])):
                self.warnings.append(f"Broken chain: slice '{mo['slice']}' has our events but no command")

            for i, e in enumerate(mo.get("events", [])):             # each event at its own moment
                ph = e.get("placeholder")
                key = self.shape(K("event", tag, e["name"]), x_of(col + i), lane_y[e["lane"]] + LANE_PAD, CARD_W, CARD_H,
                                 ("??? " if ph else "") + e["name"], COLORS["placeholder" if ph else "event"])
                last_event[e["name"]] = (col + i, key)
                if mo.get("command"):
                    if i == 0:
                        self.arrow(K("command", tag), key, "bottom", "top")     # straight down
                    else:                                                       # a rail under the command, a straight drop each
                        self.drop(K("fan", tag, e["name"]), x_of(col + i) + CARD_W // 2, mid_y + CARD_H + 16, key, "top")
                    self.made_by.setdefault(e["name"], set()).add(mo["command"])
            if mo.get("command") and len(mo.get("events", [])) > 1:
                self.line(K("fan", tag, "rail"), x + CARD_W // 2, mid_y + CARD_H + 16,
                          x_of(col + len(mo["events"]) - 1) + CARD_W // 2, mid_y + CARD_H + 16)

            if n == 1:                                               # specs and notes under the slice's first appearance
                cy = (spec_top or 0) + LANE_PAD
                for row in rows(specs.get(sk(mo), []), span(mo)):   # side by side under the slice's columns
                    for k, sp in enumerate(row):
                        self.spec(K("spec", tag, sp["title"]), x_of(col + k) - 20, cy, sp)
                    cy += max(spec_h(sp) for sp in row) + 24
                ny = (notes_top or 0) + LANE_PAD
                for row in rows(notes.get(sk(mo), []), span(mo)):
                    rh = max(note_h(n["text"]) for n in row)             # a row is as tall as its longest finding
                    for k, note in enumerate(row):
                        self.shape(K("note", tag, note["text"]), x_of(col + k) - 20, ny, CARD_W + 40, rh,
                                   note["text"], COLORS[note.get("kind", "problem")], size="small", textAlign="left")
                    ny += rh + 10
            col += span(mo)
        return bottom

    def spec(self, key, x, y, sp):
        w = CARD_W + 40
        self.text(key + "|head", x, y, f"*{sp.get('side', 'command')} side*\n**{sp['title']}**", "small", wrap=w)
        cy = y + 56
        for part in ("given", "when", "then"):
            if part == "when" and not sp.get("when"):
                continue
            self.text(f"{key}|{part}", x, cy, part, "small")
            cy += 22
            items = sp.get(part, [])
            if not items:
                self.text(f"{key}|{part}|none", x + 12, cy, "unchanged" if part == "then" and sp.get("side") == "query" else "no events", "small")
                cy += 28
            for i, item in enumerate(items):
                text = "**" + item["name"] + "**" + "".join("\n" + f for f in item.get("fields", []))
                h = lines_h(text, 17, 24, 44)
                self.shape(f"{key}|{part}|{i}", x + 12, cy, w - 12, h, text, COLORS[item.get("kind", "event")], size="small", textAlign="left")
                cy += h + 8
        return cy

    def header(self):
        """Region title, workflow index and domain-wide notes; returns where the first block starts."""
        y = self.y0
        self.text("region", self.x0, y, self.m["region"], "title")
        y += 90
        for wf in self.m["workflows"]:
            self.shape(f"status|{wf['name']}|name", self.x0, y, 900, 52, f"**{wf['name']}**\n{wf.get('purpose', '')}",
                       COLORS["status"], "rounded", size="small", textAlign="left")
            if wf.get("status"):
                self.shape(f"status|{wf['name']}|step", self.x0 + 916, y + 8, 420, 36, wf["status"], COLORS["status"], "pill", size="small")
            row = 62
            if self.one and wf.get("summary"):                       # on one timeline the summary card sits by its index row
                sh = lines_h(wf["summary"], 18, 24, 0)
                self.shape(f"{wf['name']}|summary", self.x0 + 1352, y, 560, sh, wf["summary"],
                           COLORS["summary"], "rect", size="small", textAlign="left")
                row = max(row, sh + 10)
            y += row
        wide = [n for n in self.m.get("findings", []) if not n.get("slice")]
        wide_h = max([lines_h(n["text"], 17, 22, NOTE_H, 38) for n in wide] or [NOTE_H])
        for k, n in enumerate(wide):
            self.shape(f"note|region|{n['text']}", self.x0 + (k % 4) * (NOTE_W + 16), y + 16 + (k // 4) * (wide_h + 10),
                       NOTE_W, wide_h, n["text"], COLORS[n.get("kind", "question")], size="small", textAlign="left")
        return y + (16 + ((len(wide) + 3) // 4) * (wide_h + 10) if wide else 0) + 80

    def build(self):
        self.made_by, self.readers, self.status_count = {}, {}, {}
        self.home = {}                                               # event -> (workflow, lane) that records it first
        for wf in self.m["workflows"]:
            for mo in wf["moments"]:
                for e in mo.get("events", []):
                    self.home.setdefault(e["name"], (wf["name"], e["lane"]))
        wfs = self.m["workflows"]
        self.columns = sum(max(1, len(mo.get("events", []))) for wf in wfs for mo in wf["moments"])
        want = self.m.get("timeline", "one" if self.columns <= ONE_TIMELINE else "blocks")
        if want not in ("one", "blocks"):
            self.warnings.append(f"Unknown timeline '{want}' (use one or blocks)")
            want = "blocks"
        self.one = want == "one" and len(wfs) > 1
        self.timeline = ("one timeline" if want == "one" else "a block per workflow") + f" ({self.columns} columns" + (
            ", set in the model)" if "timeline" in self.m else f", limit {ONE_TIMELINE})")
        y = self.header()
        if self.one:
            y = self.workflow({"name": self.m["region"],
                               "moments": [dict(mo, _wf=wf["name"]) for wf in wfs for mo in wf["moments"]]}, y, merged=True) + 160
        else:
            for wf in wfs:
                y = self.workflow(wf, y) + 160
        alts = []                                                    # outcomes of one command that no scenario shows together
        for wf in wfs:
            for mo in wf["moments"]:
                names = [e["name"] for e in mo.get("events", [])]
                thens = [{i["name"].replace("??? ", "") for i in sp.get("then", [])} for sp in self.m.get("specs", [])
                         if sp.get("slice") == mo["slice"] and sp.get("workflow", wf["name"]) == wf["name"] and sp.get("side", "command") == "command"]
                if mo.get("command") and len(names) > 1 and thens:
                    seen_in = lambda n: [t for t in thens if n in t]
                    apart = [n for n in names[1:] if seen_in(n) and seen_in(names[0]) and not any(names[0] in t for t in seen_in(n))]
                    if apart:
                        alts.append(f"Command '{mo['command']}': {', '.join(apart)} never appear in a scenario together with {names[0]}. "
                                    "Alternative outcomes belong in the specs; the timeline shows one path")
        self.observations = alts + (
            [f"Event '{e}' is stored by several commands: {', '.join(sorted(c))}" for e, c in sorted(self.made_by.items()) if len(c) > 1] +
            [f"View '{v}' is read in several slices: {', '.join(sorted(s for _, s in r))}" for v, r in sorted(self.readers.items()) if len({s for _, s in r}) > 1])
        return self


def merge(models, region=None):
    """One model out of several regions' models: the first gives the place, lanes are joined, workflows follow each other."""
    out = json.loads(json.dumps(models[0]))
    out["region"] = region or out["region"]
    for m in models[1:]:
        for k in ("roles", "events", "external"):
            out["lanes"][k] = out["lanes"].get(k, []) + [l for l in m["lanes"].get(k, []) if l not in out["lanes"].get(k, [])]
        if m["lanes"].get("processors", out["lanes"].get("processors")) != out["lanes"].get("processors"):
            sys.stderr.write(f"merge: processors lane '{m['lanes']['processors']}' differs from '{out['lanes'].get('processors')}'; "
                             "kept the first, rename the triggers that use the other\n")
        have = {w["name"] for w in out["workflows"]}
        for w in m["workflows"]:
            if w["name"] in have:
                sys.exit(f"merge: workflow '{w['name']}' is in both models; rename one or merge their moments by hand")
            out["workflows"].append(w)
        for k in ("specs", "findings"):
            out[k] = out.get(k, []) + [i for i in m.get(k, []) if i not in out.get(k, [])]
    return out


def signature(el, name_of):
    """What makes two elements 'the same thing' across runs."""
    if el["type"] == "arrow":
        f, t = el["from"], el["to"]
        return ("arrow", name_of(f) if isinstance(f, str) else "pt", name_of(t) if isinstance(t, str) else "pt")
    if el["type"] == "stroke":
        return ("stroke", el["x"], el["y"], tuple(el["points"]))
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
            for gone_field in ("bends", "fromSide"):               # fields an earlier layout set and this one doesn't
                if out["type"] == "arrow" and gone_field in live[i] and gone_field not in out:
                    diff[gone_field] = None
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
              "observations": region.observations, "slices": region.status_count, "timeline": region.timeline,
              "budget": "over 800: split before writing" if len(others) + len(region.els) > 800
                        else "past 640: propose a split" if len(others) + len(region.els) > 640 else "ok"}
    return ops, order, others, report


def main(argv):
    if len(argv) < 2:
        sys.exit(__doc__)
    if argv[1] == "--group":                                         # the id to filter a region's elements by
        print(group_id(argv[2]))
        return
    if argv[1] == "--merge":                                         # several regions' models into one
        rest = argv[2:]
        name = rest[rest.index("--region") + 1] if "--region" in rest else None
        files = [a for i, a in enumerate(rest) if a != "--region" and (i == 0 or rest[i - 1] != "--region")]
        print(json.dumps(merge([json.loads(pathlib.Path(f).read_text()) for f in files], name), indent=1, ensure_ascii=False))
        return
    model = json.loads(pathlib.Path(argv[1]).read_text())
    live = json.loads(pathlib.Path(argv[argv.index("--live") + 1]).read_text()) if "--live" in argv else {}
    region = Region(model).build()
    ops, order, others, report = reconcile(region, live)
    retired = [argv[i + 1] for i, a in enumerate(argv) if a == "--retire"]
    for old in retired:                                              # a region merged into this one: its drawing goes
        gone = [i for i, e in live.items() if group_id(old) in e.get("groups", []) and region.group not in e.get("groups", [])]
        ops += [{"op": "delete", "path": f"elements/{i}"} for i in gone]
        report["removed"] += len(gone)
        report["elements_on_board_after"] -= len(gone)
    model_doc = {"path": f"event-models/{region.group}", "data": {"region": model["region"], "model": model}}
    result = {"report": report, "order_of_region": order, "ops": ops, "model_doc": model_doc}
    if "--html" in argv:
        from render_html import render_html
        ids = dict(zip((k for k, _ in region.els), order))
        final = {}
        for key, el in region.els:
            e = dict(el)
            if e["type"] == "arrow":
                for end in ("from", "to"):
                    if isinstance(e[end], str):
                        e[end] = ids[e[end]]
            final[ids[key]] = e
        pathlib.Path(argv[argv.index("--html") + 1]).write_text(
            render_html(final, "Event model: " + model["region"], model, COLORS["placeholder"]))
    if "--out" in argv:
        out = pathlib.Path(argv[argv.index("--out") + 1])
        out.mkdir(parents=True, exist_ok=True)
        for n in range(0, len(ops), 50):
            (out / f"ops-{n // 50 + 1:03d}.json").write_text(json.dumps(ops[n:n + 50], ensure_ascii=False))
        (out / "order.json").write_text(json.dumps(order))
        (out / "model-doc.json").write_text(json.dumps(model_doc, ensure_ascii=False))
        (out / "report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False))
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main(sys.argv)
