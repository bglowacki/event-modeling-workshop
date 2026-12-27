#!/usr/bin/env python3
"""Lay out one region of an event model for a Whiteboard.

The agent describes the model (what exists and how it connects) as JSON;
this script decides every position. Nothing here is Event Modeling: it only
draws the method's picture (time left to right, triggers on top, commands and
views in the middle, events at the bottom, in swimlanes) the same way each time.

    python3 layout.py MODEL [--live FILE...] [--out DIR] [--retire NAME]
    python3 layout.py MODEL --report               only check the model: print the report, write nothing
    python3 layout.py --model saved.txt            print the model (as JSON) out of the board's saved-model document
    python3 layout.py --group "<region name>"      print the region's group id (WHITEBOARD.md -> Reading it cheaply)
    python3 layout.py --merge MODEL MODEL [--region NAME]        print one model (as JSON) made of several regions' models

MODEL         a region's outline, `<domain>.md` (OUTLINE.md), or the same model as JSON (`model.py json` prints it).
--live FILE.. the live board, as the artifact server saves it to a file (one JSON object per line:
              id, data, version): all of `elements`, `board/meta`, and the saved model if there is one.
              A folder with one JSON file a document, or {"<id>": {element}, ...}, works too, without the
              versions a board asks for on each update and delete. With it, the script reuses the ids of
              matching elements and writes only what changed, and removes elements it drew before that the
              model no longer has. Elements it did not draw (no region group) are never touched.
              With the saved model there too, `by_hand` in the report says what people changed on the board.
--out DIR     write what the board needs there: files-001.json ... with docs/ (for a tool that writes documents
              from files) and deletes-001.json ..., or the same writes as ops-001.json ... (for one that takes
              them in the call), and report.json. Without it, print one JSON object to stdout.
--retire NAME with --live: also remove everything drawn for the region NAME (one merged into this model).

Coordinates are top-left, as a Whiteboard stores them.
"""
import hashlib
import json
import math
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

GAP = 88           # between the cards of two neighbouring moments
CARD_WIDTHS = range(200, 401, 40)      # a region uses the narrowest in which none of its names is broken
CARD_H = 64
LANE_PAD = 24      # inside a lane, top and bottom
LANE_GAP = 52      # between lanes (their titles stand 28 above)
SEG = 6400         # widest container the page draws reliably (it stops at 8,000)
NOTE_W = 300       # a note about the whole domain
GUTTER = 200       # left of the first column, where lane names sit
BUS_LEVELS = 6     # levels that arrows into views travel on; views far apart can share one
MAX_ELEMENTS, SPLIT_AT = 3000, 2400    # what a Whiteboard holds, and where the report proposes a split
MAX_OPS, MAX_CALL, MAX_FILES_CALL = 50, 60_000, 900_000    # one write: documents, and bytes in the call or in files
STATUS = {"planned": "\u25cb", "in progress": "\u25d0", "done": "\u25cf"}
COLORS = {"command": "#74C0FC", "event": "#FFA94D", "view": "#8CE99A",
          "placeholder": "#ADB5BD", "action": "#99E9F2", "problem": "#F783AC",
          "question": "#FFE066", "assumption": "#D0BFFF", "status": "#DEE2E6",
          "summary": "#FFFFFF", "accepted": "#DEE2E6", "slice": "#ADB5BD"}

# How the Whiteboard page sets text: small is 14 px, a line is 1.35 times that, a card keeps 6% clear on every side
# and cuts off the lines that don't fit. Widths of the characters 32-126 at 14 px, measured on the page.
LINE = 18.9
W14 = dict(zip(map(chr, range(32, 127)), (
    3.9, 4.0, 6.9, 9.0, 8.4, 14.2, 9.9, 4.0, 5.9, 5.9, 7.8, 8.4, 4.0, 6.3, 4.0, 5.3, 8.9, 5.9, 8.8, 8.6, 9.3, 8.6, 8.6, 8.1, 8.6,
    8.6, 4.0, 4.0, 8.4, 8.4, 8.4, 7.7, 12.6, 10.3, 9.4, 10.6, 10.3, 8.7, 8.4, 11.1, 10.6, 4.0, 7.7, 9.6, 8.0, 12.5, 10.6, 11.4,
    8.8, 11.4, 9.2, 8.4, 8.5, 10.4, 10.3, 14.3, 9.4, 9.3, 9.0, 5.9, 5.3, 5.9, 8.4, 7.4, 7.0, 7.6, 8.7, 8.0, 8.7, 8.2, 5.6, 8.7,
    8.2, 3.5, 3.5, 7.8, 3.5, 12.1, 8.2, 8.4, 8.7, 8.7, 5.6, 7.2, 5.6, 8.1, 7.7, 11.4, 7.8, 7.9, 6.9, 5.9, 4.0, 5.9, 8.4)))


def group_id(region):
    """The id every element of a region carries in `groups`; the same for a region name on every run."""
    return "g" + hashlib.sha1(region.encode()).hexdigest()[:8]


def text_w(text, px=14):
    """How wide the page sets this text (a little generous: bold is up to 3% wider)."""
    return sum(W14.get(c, 9.0) for c in text) * px / 14 * 1.03


def line_count(text, room, px=14):
    """How many lines the page needs for this text in `room`: words wrap, a word too long for a line is broken."""
    n = 0
    for line in re.sub(r"\*+", "", text).split("\n"):
        n, left = n + 1, room
        for word in line.split(" "):
            w = text_w(word, px)
            if w > left and left < room:
                n, left = n + 1, room
            while w > room:
                n, w = n + 1, w - room
            left -= w + text_w(" ", px)
    return n


def card_h(text, room, minimum=0):
    """A card as tall as its text needs, so the page never cuts it."""
    return max(minimum, math.ceil(line_count(text, room) * LINE / 0.88 / 4) * 4 + 12)


def side_of(sp):
    """Which side a spec is about, in the words the board uses (PICTURE.md -> Specs). A view's is `view` in an outline, and `query` in a model saved before there were outlines."""
    return "command" if sp.get("side", "command") == "command" else "query"


def step_of(wf):
    """The step a workflow has reached: the number its status starts with. It decides which checks apply yet."""
    m = re.match(r"\s*([0-7])\b", str(wf.get("status", "")))
    return int(m.group(1)) if m else 7


def names_in(mo):
    """Every name a finding or spec can point at in a moment."""
    t = [mo.get("trigger") or {}, mo.get("reader") or {}]
    return ({mo.get("slice"), mo.get("command"), mo.get("view")} | {e["name"] for e in mo.get("events", [])} |
            {x.get(k) for x in t for k in ("screen", "processor", "caller")}) - {None}


gear_of = lambda t: t.get("processor") or (t["placeholder"] if t.get("kind") == "processor" and t.get("placeholder") else None)      # as in model.py
plain = lambda name: re.sub(r"^(?:\?\?\?|~) ", "", name)
sign_of = lambda x: "??? " if x.get("placeholder") else "~ " if x.get("unnamed") else ""                      # without the mark of a placeholder


def only_shown(m):
    """The views that only show what another system says, and so need no scenario (CHECKLIST.md -> Missing spec). One that a processor works through is its to-do list, and needs one."""
    moments, shown = [mo for wf in m["workflows"] for mo in wf["moments"]], {}
    recorded = lambda outside: {plain(e["name"]) for mo in moments for e in mo.get("events", []) if (e["lane"] in m["lanes"].get("external", [])) == outside}
    lists = {(mo.get("trigger") or {}).get("reads") for mo in moments} | {mo.get("view") for mo in moments if gear_of(mo.get("reader") or {})}
    theirs = recorded(True) - recorded(False)
    for mo in moments:
        shown.setdefault(mo.get("view"), set()).update(map(plain, mo.get("fed_by", [])))
    return {v for v, events in shown.items() if v and events and events <= theirs and v not in lists}


def kept(m):
    """The events that are to stay though nothing reads them: an `Accepted:` note stands under such a one, or begins with its name, as it has to for an outcome that only a scenario tells."""
    notes = [f for f in m.get("findings", []) if f.get("kind") == "accepted"]
    return {plain(n) for f in notes for n in (f.get("on"), re.sub(r"^Accepted:\s*", "", f["text"]).split(" \u00b7 ")[0]) if n}


CARD_KIND = re.compile(r"(commands?|events?|views?|read[ -]?models?|quer(y|ies)|screens?|ui|wireframes?|processors?|automations?|to-?do[ -]?lists?)", re.I)      # what no lane is called after


def one_event_each(moments):
    """Events with nothing else to them (brainstormed, or arriving from outside) each get a moment of their own."""
    out = []
    for mo in moments:
        alone = len(mo.get("events", [])) > 1 and not any(mo.get(k) for k in ("command", "view", "trigger", "reader"))
        out += [{**mo, "events": [e]} for e in mo["events"]] if alone else [mo]
    return out


class Region:
    def __init__(self, model, taken=(), third=None):
        self.m = {**model, "workflows": [{**wf, "moments": one_event_each(wf["moments"])} for wf in model["workflows"]]}
        self.x0, self.y0 = model.get("x", 0), model.get("y", 0)
        self.group = group_id(model["region"])
        self.els = []          # (key, element) in back-to-front order
        self.warnings, self.observations = [], []
        self.breaks = []                                              # those of the warnings that the save gate goes by: (rule, the names in it, in words)
        self.told = set()                                             # what an observation says has no scenario, or that nothing reads it: gate.py knows both too, and says neither again
        self.taken = set(taken)                                       # events of ours that another domain takes in: they are read, though not here
        self.third = set(self.m["lanes"].get("third", []) if third is None else third)      # the systems that somebody else runs: by any outline of the board, or without one by this
        self.cards = {}        # key -> element, for arrows
        names = [n for wf in model["workflows"] for mo in wf["moments"] for n in names_in(mo) - {mo.get("slice")}]
        need = max([text_w(w) for n in names for w in n.split()] or [0]) / 0.88
        self.card_w = next((w for w in CARD_WIDTHS if w >= need), CARD_WIDTHS[-1])
        self.card_h = max([card_h("??? " + n, self.card_w * 0.88, CARD_H) for n in names] or [CARD_H])
        self.col = self.card_w + GAP

    def warn(self, rule, names, said, ready=True):
        """A rule of the method that the model breaks. `ready`: whether its workflow has come to the step from which the rule counts; until then it is a model in the making, and no
        change is held up for it (gate.py). A name that leads nowhere is only a warning here: gate.adrift has those, name by name."""
        self.warnings.append(f"{rule}: {said}")
        if ready:
            self.breaks.append((rule, [n for n in names if n], said))

    # ---- element helpers -------------------------------------------------
    def add(self, key, el):
        el["groups"] = [self.group]
        if self.m.get("page"):
            el["page"] = self.m["page"]
        self.els.append((key, el))
        self.cards[key] = el
        return key

    def shape(self, key, x, y, w, h, text, color=None, kind="rounded", **kw):
        el = {"type": "shape", "kind": kind, "x": x, "y": y, "w": w, "h": h, "text": text}
        if "size" not in kw and text and (line_count(text, w * 0.88, 15) > 2 or max(text_w(t, 15) for t in text.split()) > w * 0.88):
            el["size"] = "small"                                      # a long name still fits its card, unbroken
        if color:
            el["color"] = color
        else:
            el.update(hollow=True, stroke="ink")
        el.update(kw)
        return self.add(key, el)

    def note(self, key, x, y, w, h, text, kind):
        return self.shape(key, x, y, w, h, text, COLORS[kind], size="small", textAlign="left")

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

    def line(self, key, x1, y1, x2, y2, color="ink", width=2):
        """A plain straight line: part of a route the script draws itself, or the bar over a slice."""
        self.add(key, {"type": "stroke", "x": x1, "y": y1, "points": [0, 0, x2 - x1, y2 - y1], "color": color, "width": width})

    def drop(self, key, x, y, target, to_side):
        """A short straight arrow from a point on a rail into a card."""
        self.add(key, {"type": "arrow", "from": [x, y], "to": target, "toSide": to_side})

    # ---- the model, read -------------------------------------------------
    def runs(self, wf, report=False):
        """Cut a workflow's moments into slices as they appear on the timeline.

        Neighbouring moments under one slice name are one slice drawn over several columns: an automation or a
        translation with its to-do list and its command [CS]. A run holds at most one command and one view. The list
        may as well be a slice of its own [WEM: 7]; gate.py says so when a model has it both ways.
        """
        out = []
        for mo in wf["moments"]:
            name, last = mo.get("slice"), out[-1] if out else None
            kind = "command" if mo.get("command") else "view" if mo.get("view") else None
            join = last and name and last["slice"] == name and last["wf"] == mo.get("_wf", wf["name"]) and not (kind and last.get(kind))
            if join and kind and last.get("view" if kind == "command" else "command"):
                t = mo.get("trigger") or {}
                if not (kind == "command" and gear_of(t) and t.get("reads") == last["view"]):
                    join = False
                    if report:
                        self.warn("Two slices under one name", [name], f"'{name}' has the view '{mo.get('view') or last['view']}' and the command "
                                  f"'{mo.get('command') or last['command']}', and no processor joins them; name each for what it does", step_of(wf) >= 4)
            if not join:
                last = {"slice": name, "wf": mo.get("_wf", wf["name"]), "moments": [], "status": None}
                out.append(last)
            last["moments"].append(mo)
            if kind:
                last[kind] = mo[kind]
            last["status"] = last["status"] or mo.get("status")
        return out

    def check_model(self):
        """What the method's rules say about the model as a whole, whatever its layout."""
        seen, cmd_slices = {}, {}
        for wf in self.m["workflows"]:
            for r in self.runs(wf, report=True):
                for kind in ("command", "view"):
                    if r["slice"] and r.get(kind):
                        seen.setdefault((wf["name"], r["slice"], kind), set()).add(r[kind])
                if r.get("command"):
                    cmd_slices.setdefault(r["command"], set()).add(r["slice"])
        steps = {wf["name"]: step_of(wf) for wf in self.m["workflows"]}
        for (w, slc, kind), els in sorted(seen.items()):
            if len(els) > 1:
                self.warn("Several state changes in one slice", [slc], f"'{slc}' has the {kind}s {', '.join(sorted(els))}", steps[w] >= 4)
        for cmd, slices in sorted(cmd_slices.items()):
            if len(slices - {None}) > 1:
                self.warn("Split step", [cmd], f"command '{cmd}' is drawn as the slices {', '.join(sorted(slices - {None}))}; a later use is the same slice repeated")
        self.check_outside()
        self.check_specs()
        for kind in ("specs", "findings"):                            # nothing the model says may vanish from the board
            for item in self.m.get(kind, []):
                if (item.get("slice") or item.get("on") or kind == "specs") and not any(self.holds(item, mo, wf["name"]) for wf in self.m["workflows"] for mo in wf["moments"]):
                    self.warnings.append(f"Not drawn: a {kind[:-1]} names '{item.get('slice') or item.get('on')}', which the model doesn't have: \"{item.get('title') or item.get('text')}\"")

    def check_outside(self):
        """What comes from a third party: through a translation, one system at a time. The method has other domains of ours as swimlanes of one blueprint, so a rule may rest on their events
        (gate.py points it out). And lanes that are called after who or what is in them."""
        lanes, home = self.m["lanes"], {}
        for wf in self.m["workflows"]:
            for mo in wf["moments"]:
                for e in mo.get("events", []):
                    home.setdefault(e["name"], set()).add(e["lane"])
        theirs = {n: sorted(at)[0] for n, at in home.items() if at <= self.third}      # an event of ours may well be called like theirs
        for sp in self.m.get("specs", []):
            if side_of(sp) == "command":
                for x in sp.get("given", []):
                    n = plain(x["name"])
                    if x.get("kind", "event") == "event" and n in theirs:
                        self.warn("Missing translation", [n, sp["title"]], f"the spec '{sp['title']}' in slice '{sp['slice']}' has '{n}' of {theirs[n]} as a given; a rule of ours rests on an event of ours, so take theirs in "
                                  "first: their event, a to-do list, a processor, a command, our event")
        feeds, listed = {}, set()
        for wf in self.m["workflows"]:
            for mo in wf["moments"]:
                if mo.get("view"):
                    feeds.setdefault(mo["view"], []).extend(plain(e) for e in mo.get("fed_by", []))
                listed |= {t.get("reads") for t in [mo.get("trigger") or {}]} | ({mo.get("view")} if gear_of(mo.get("reader") or {}) else set())
        for view, fed in feeds.items():
            systems = sorted({theirs[e] for e in fed if e in theirs})
            if len(systems) > 1 and (view in listed or all(e in theirs for e in fed)):
                self.warn("Two sources in one translation", [view], f"the view '{view}' takes in events of {' and '.join(systems)}; the view of a translation reads one third party")
        for lane in lanes.get("roles", []) + lanes.get("events", []) + lanes.get("external", []):
            if CARD_KIND.fullmatch(lane) and lane != self.m["region"]:
                self.warn("Lane by card type", [lane], f"the lane '{lane}' is called after a kind of card; name the people, the system or the part it holds")

    def check_specs(self):
        """The form of a scenario. A command's is given events, or the to-do list its processor reads, and ends with events; a view's is given events. That each is about the one command or view
        of its slice, gate.apart sees to."""
        kinds = {}
        for wf in self.m["workflows"]:
            for mo in wf["moments"]:
                for t in (mo.get("trigger") or {}, mo.get("reader") or {}, mo):
                    for k in ("screen", "caller", "processor", "command", "view"):
                        if t.get(k):
                            kinds.setdefault(plain(t[k]), []).append(k)
                for e in mo.get("events", []):
                    kinds.setdefault(plain(e["name"]), []).append("event")
        for sp in self.m.get("specs", []):
            command = side_of(sp) == "command"
            for part, fits, why in (("given", ("event", "view") if command else ("event",), "a scenario is given what happened before, as events" + (", and an automation's its to-do list" if command else "")),
                                    ("then", ("event",), "a command's scenario ends with the events it stores")):
                for x in sp.get(part, []) if command or part == "given" else []:
                    n = plain(x["name"])
                    if kinds.get(n) and not set(fits) & set(kinds[n]):
                        self.warn("Wrong spec form", [n, sp["title"]], f"the spec '{sp['title']}' in slice '{sp['slice']}' {'is given' if part == 'given' else 'ends with'} '{n}', a {kinds[n][0]}; {why}")

    @staticmethod
    def holds(item, mo, wf_name):
        if item.get("workflow", wf_name) != wf_name:
            return False
        return mo.get("slice") == item["slice"] if item.get("slice") else item.get("on") in names_in(mo)

    # ---- one timeline ----------------------------------------------------
    def workflow(self, wf, top, merged=False):
        """Draw one block: one workflow, or (merged) every workflow of the region on one timeline. Returns its bottom edge."""
        lanes, name = self.m["lanes"], wf["name"]
        CARD_W, CARD_H, COL = self.card_w, self.card_h, self.col
        moments = wf["moments"]
        K = lambda *parts: "|".join((name,) + tuple(str(p) for p in parts))
        wf_of = lambda mo: mo.get("_wf", name)
        steps = {w["name"]: step_of(w) for w in self.m["workflows"]}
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

        # the slices, as they appear: which columns each covers
        runs, c = self.runs(wf), 0
        first = {}                                                    # (workflow, slice) -> its first appearance
        for r in runs:
            r["col"], r["n"] = c, sum(span(mo) for mo in r["moments"])
            c += r["n"]
            r["first"] = r["slice"] is None or first.setdefault((r["wf"], r["slice"]), r) is r

        def trig_text(t):
            if t.get("placeholder"):                                  # an automation has its gear, also when nobody knows which it is
                gear = t.get("kind") == "processor"
                return "⚙ " * gear + "??? " + t["placeholder"] + (f"\ncalls {t['calls']}" if gear and t.get("calls") else "")
            if t.get("processor"):
                return "⚙ " + sign_of(t) + t["processor"] + (f"\ncalls {t['calls']}" if t.get("calls") else "")
            return "**" + sign_of(t) + (t.get("screen") or t.get("caller") or "") + "**" + "".join("\n" + f for f in t.get("fields", []) if not t.get("image"))
        TRIG_W = CARD_W + 20
        pic_h = lambda t: round(CARD_W * t["image"].get("h", 10) / t["image"].get("w", 16)) + 8 if t.get("image") else 0
        def trig_h(t):
            acts = len(t.get("actions", []))
            return max(64, 12 + math.ceil(line_count(trig_text(t), CARD_W) * LINE) + 12 + pic_h(t) + 30 * acts)
        lane_of = lambda t: t.get("role") or t.get("caller") or proc  # whoever uses the system has a lane of their own

        role_h = {}
        for mo in moments:
            for t in (mo.get("trigger"), mo.get("reader")):
                if t:
                    role_h[lane_of(t)] = max(role_h.get(lane_of(t), 0), trig_h(t))
        callers = {t["caller"] for mo in moments for t in (mo.get("trigger"), mo.get("reader")) if t and t.get("caller") and not t.get("role")}
        top_lanes = [r for r in lanes.get("roles", []) if r in role_h]
        top_lanes += sorted(callers - set(top_lanes))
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

        # specs and findings sit under the slice (or, before slices exist, the element) they belong to
        for r in runs:
            r["specs"], r["notes"] = [], []
        def place(item, kind):
            for r in runs:
                if any(self.holds(item, mo, r["wf"]) for mo in r["moments"]):
                    return r[kind].append(item)
        for sp in self.m.get("specs", []):
            place(sp, "specs")
        for n in self.m.get("findings", []):
            if n.get("slice") or n.get("on"):
                place(n, "notes")
        NOTE_ROOM, SPEC_W = CARD_W + 40 - 36, CARD_W + 40
        note_h = lambda n: card_h(n["text"], NOTE_ROOM, 64)

        # vertical positions
        y = top
        head_y = y
        sum_h = card_h(wf["summary"], 560 - 36) if wf.get("summary") else 0
        chapters = []                                                # merged: (workflow, first column, columns)
        for r in runs:
            if not chapters or chapters[-1][0] != r["wf"]:
                chapters.append([r["wf"], r["col"], 0])
            chapters[-1][2] += r["n"]
        if merged:
            y += max(line_count(w, max(80, n * COL - 24), 28) for w, _, n in chapters) * 38 + 20
        else:
            y += 60 + (sum_h + 20 if sum_h else 0)
        slice_y = y
        for r in runs:                                               # another system's event is no work of ours: it has no state
            told = [e["lane"] in external for mo in r["moments"] for e in mo.get("events", [])]
            if told and all(told) and not (r.get("command") or r.get("view")):
                r["status"] = None
        slice_text = lambda r: f"**{r['slice']}**" + (f"\n{STATUS[r['status']]} {r['status']}" if r["status"] in STATUS else "")
        named = [r for r in runs if r["slice"]]
        y += math.ceil(max([line_count(slice_text(r), r["n"] * COL - 40) for r in named] or [0]) * LINE) + 14
        bar_y = y - 8
        lane_y, ev_y = {}, {}                                        # a system that calls us and sends us events has a lane of its name above and one below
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
            y += LANE_GAP; ev_y[l] = y; y += CARD_H + 2 * LANE_PAD
        lanes_bottom = y
        rows = lambda items, k: [items[i:i + k] for i in range(0, len(items), k)]
        spec_top = notes_top = None
        if any(r["notes"] for r in runs):                            # findings first: short, and what a reader should see
            y += LANE_GAP; notes_top = y
            y += max(sum(max(map(note_h, row)) + 10 for row in rows(r["notes"], r["n"])) for r in runs) + 2 * LANE_PAD
        notes_bottom = y
        if any(r["specs"] for r in runs):
            y += LANE_GAP; spec_top = y
            y += max(sum(max(self.spec_h(sp, SPEC_W) for sp in row) + 24 for row in rows(r["specs"], r["n"])) for r in runs) + 2 * LANE_PAD
        bottom = y + 24

        # frames first (they lie behind)
        self.band(K("frame"), self.x0, top - 16, width, bottom - top + 16, "")
        for l in top_lanes:
            self.band(K("lane", l), self.x0 + 12, lane_y[l], width - 24, role_h[l] + 2 * LANE_PAD, l)
        for l in ev_lanes:
            self.band(K("events", l), self.x0 + 12, ev_y[l], width - 24, CARD_H + 2 * LANE_PAD, l)
        if spec_top:
            self.band(K("specs"), self.x0 + 12, spec_top, width - 24, bottom - 24 - spec_top, "Specs")
        if notes_top:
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

        last_event, last_view, col = {}, {}, 0
        for ri, r in enumerate(runs):
            if r["slice"]:                                           # its name over a bar as wide as the slice
                x = x_of(r["col"])
                self.text(K("slice", ri), x, slice_y, slice_text(r), "small", wrap=r["n"] * COL - 40)
                self.line(K("slice", ri, "bar"), x, bar_y, x_of(r["col"] + r["n"] - 1) + CARD_W, bar_y, COLORS["slice"], 3)
                if r["status"] and r["status"] not in STATUS:
                    self.warnings.append(f"Unknown status '{r['status']}' on slice '{r['slice']}' (use planned, in progress or done)")
                elif r["status"] and r["first"]:
                    self.status_count[r["status"]] = self.status_count.get(r["status"], 0) + 1
            for mi, mo in enumerate(r["moments"]):
                self.moment(mo, r, f"{ri}.{mi}", col, dict(
                    K=K, name=name, step=steps.get(r["wf"], 7), x_of=x_of, lane_y=lane_y, ev_y=ev_y, lane_of=lane_of, trig_text=trig_text, trig_h=trig_h,
                    TRIG_W=TRIG_W, pic_h=pic_h, mid_y=mid_y, bus_y0=bus_y0, view_cols=view_cols, refs_of=refs_of, local=local,
                    external=external, last_event=last_event, last_view=last_view))
                col += span(mo)
            cy = (spec_top or 0) + LANE_PAD
            for ro, row in enumerate(rows(r["specs"], r["n"])):      # side by side under the slice's columns
                for k, sp in enumerate(row):
                    self.spec(K("spec", ri, ro, k), x_of(r["col"] + k) - 20, cy, sp, SPEC_W)
                cy += max(self.spec_h(sp, SPEC_W) for sp in row) + 24
            ny = (notes_top or 0) + LANE_PAD
            for ro, row in enumerate(rows(r["notes"], r["n"])):
                rh = max(map(note_h, row))                           # a row is as tall as its longest finding
                for k, n in enumerate(row):
                    self.note(K("note", ri, ro, k), x_of(r["col"] + k) - 20, ny, CARD_W + 40, rh, n["text"], n.get("kind", "problem"))
                ny += rh + 10
        return bottom

    def moment(self, mo, r, tag, col, c):
        """One moment: a command with its trigger and events, a view with its reader, a screen not yet connected, or outside events."""
        K, x_of, lane_y, ev_y, mid_y, CARD_W, CARD_H = c["K"], c["x_of"], c["lane_y"], c["ev_y"], c["mid_y"], self.card_w, self.card_h
        x, where = x_of(col), f"in slice '{r['slice']}'" if r["slice"] else f"in '{r['wf']}'"
        last_event, last_view, events = c["last_event"], c["last_view"], mo.get("events", [])

        def trigger_card(t, role_key):
            top, h, label = lane_y[c["lane_of"](t)] + LANE_PAD, c["trig_h"](t), c["trig_text"](t)
            if not t.get("screen"):
                return self.shape(K(role_key, tag), x - 10, top, c["TRIG_W"], h, label, None, "rect", size="small")
            key = self.shape(K(role_key, tag), x - 10, top, c["TRIG_W"], h, "", None, "rect")      # a frame: words, picture, buttons
            self.text(K(role_key, tag, "words"), x, top + 10, label, "small", wrap=CARD_W)
            acts = t.get("actions", [])
            if t.get("image"):
                self.add(K(role_key, tag, "picture"), {"type": "image", "x": x, "y": top + 14 + math.ceil(line_count(label, CARD_W) * LINE), "w": CARD_W,
                                                       "h": c["pic_h"](t) - 8, "src": t["image"]["src"], "alt": f"Screenshot: {t['screen']}"})
            for i, a in enumerate(acts):                              # one button per row, so labels never wrap
                self.shape(K("action", tag, role_key, a), x, top + h - 30 * (len(acts) - i) - 4, CARD_W, 24, a, COLORS["action"], "pill", size="small")
            return key

        if mo.get("command"):
            cmd = self.shape(K("command", tag), x, mid_y, CARD_W, CARD_H, sign_of(mo) + mo["command"], COLORS["command"])
            t = mo.get("trigger")
            if t:
                tk = trigger_card(t, "trigger")
                self.arrow(tk, cmd, "bottom", "top")
                if t.get("reads"):
                    src = last_view.get(t["reads"])
                    if src:
                        self.arrow(src[1], tk, "top", "left")
                    else:
                        self.warnings.append(f"No to-do list: '{gear_of(t)}' {where} reads view '{t['reads']}', which no earlier moment of the workflow draws")
                elif gear_of(t) and c["step"] >= 5:
                    self.warn("No to-do list", [gear_of(t), mo["command"]], f"processor '{gear_of(t)}' {where} reads no view")
            else:
                self.warn("No trigger", [mo["command"]], f"command '{mo['command']}' {where}", c["step"] >= 4)
            if not events:
                self.warn("Broken chain", [mo["command"]], f"command '{mo['command']}' {where} has no event", c["step"] >= 4)
        elif mo.get("view"):
            view = self.shape(K("view", tag), x, mid_y, CARD_W, CARD_H, sign_of(mo) + mo["view"],
                              COLORS["view"], **({"size": "small"} if sign_of(mo) else {}))
            self.readers.setdefault(mo["view"], set()).add((r["wf"], r["slice"]))
            prev = last_view.get(mo["view"], (-1, None))[0]
            level = c["view_cols"].index(col) % BUS_LEVELS
            rail_y = c["bus_y0"] + 12 * level                      # this view's own level
            tap = CARD_W // 2 - 16 - 14 * level                    # where its lines leave an event, right of centre
            taps, fed = [], 0
            refs = c["refs_of"](mo)
            for i, ev in enumerate(refs):                             # facts recorded in another workflow
                wf_from, lane = self.home[ev]
                rk = self.add(K("ref", tag, ev), {"type": "shape", "kind": "rounded", "x": x_of(col + i),
                                                   "y": ev_y[lane] + LANE_PAD, "w": CARD_W, "h": CARD_H,
                                                   "hollow": True, "stroke": COLORS["event"], "size": "small",
                                                   "text": f"{ev}\n*from {wf_from}*"})
                if i == 0:
                    self.arrow(rk, view, "top", "bottom")
                else:
                    taps.append((K("ref", tag, ev), x_of(col + i) + CARD_W // 2, ev_y[lane] + LANE_PAD))
                fed += 1
            for ev in mo.get("fed_by", []):
                if ev in refs:
                    continue
                src = last_event.get(ev)
                if not src:
                    self.warnings.append(f"Implausible order: view '{mo['view']}' {where} is fed by '{ev}', which no earlier moment records" if ev in c["local"]
                                         else f"No source: view '{mo['view']}' {where} is fed by '{ev}', which no workflow records")
                    continue
                if src[0] < prev:
                    continue                                          # already shown feeding the earlier occurrence
                fed += 1
                taps.append((src[1], self.cards[src[1]]["x"] + CARD_W // 2 + tap, self.cards[src[1]]["y"]))
            if taps:                                                  # one rail per view: stubs up from the events, one arrow in
                vx = x + CARD_W // 2
                for k, tx, ty in taps:
                    self.line(K("feed", tag, k), tx, ty, tx, rail_y)
                self.line(K("feed", tag, "rail"), min([vx] + [t[1] for t in taps]), rail_y, max([vx] + [t[1] for t in taps]), rail_y)
                self.drop(K("feed", tag, "in"), vx, rail_y, view, "bottom")
            if not fed and prev < 0:
                self.warn("No source", [mo["view"]], f"view '{mo['view']}' {where} has no feeding event", c["step"] >= 5 and not mo.get("fed_by"))
            last_view[mo["view"]] = (col, view)
            t = mo.get("reader")
            if t and (gear_of(t), mo["view"]) not in self.senders:       # a processor is drawn once, over the command it sends
                self.arrow(view, trigger_card(t, "reader"), "top", "bottom")
                if gear_of(t) and not t.get("calls") and c["step"] >= 5:
                    self.warn("Broken chain", [gear_of(t), mo["view"]], f"processor '{gear_of(t)}' {where} sends no command; draw it as the next moment, "
                              "or name the domain of yours that it calls (`calls`), where the command stands")
                elif gear_of(t) and t.get("calls") in self.third and c["step"] >= 5:
                    from model import Writer
                    sent = Writer(self.m).who({**{k: t[k] for k in ("processor", "placeholder", "kind", "unnamed") if k in t}, "reads": mo["view"], "calls": t["calls"]}, "", r["wf"])[0][2:]      # as an outline has it, with quotes where a name needs them
                    self.warn("Broken chain", [gear_of(t), mo["view"]], f"processor '{gear_of(t)}' {where} calls {t['calls']}, a third party, and no command says what it asks for; draw that as the next moment, "
                              f"with `{sent}` and the event it ends with under it")
        else:                                                         # before inputs and outputs are identified, or events from outside
            for role_key in ("trigger", "reader"):
                if mo.get(role_key):
                    trigger_card(mo[role_key], role_key)
            if c["step"] >= 5 and (mo.get("reader") or {}).get("screen"):
                self.warn("Screen without view", [mo["reader"]["screen"]], f"'{mo['reader']['screen']}' {where} shows data no view provides")
            if c["step"] >= 4 and not all(e["lane"] in c["external"] for e in events):
                self.warn("Broken chain", [e["name"] for e in events], f"{', '.join(e['name'] for e in events)} {where}: our events, but no command stores them")

        for i, e in enumerate(events):                                # each event at its own moment
            key = self.shape(K("event", tag, e["name"]), x_of(col + i), ev_y[e["lane"]] + LANE_PAD, CARD_W, CARD_H,
                             sign_of(e) + e["name"], COLORS["event"])
            last_event[e["name"]] = (col + i, key)
            if mo.get("command"):
                if i == 0:
                    self.arrow(K("command", tag), key, "bottom", "top")     # straight down
                else:                                                       # a rail under the command, a straight drop each
                    self.drop(K("fan", tag, e["name"]), x_of(col + i) + CARD_W // 2, mid_y + CARD_H + 16, key, "top")
        if mo.get("command") and len(events) > 1:
            self.line(K("fan", tag, "rail"), x + CARD_W // 2, mid_y + CARD_H + 16, x_of(col + len(events) - 1) + CARD_W // 2, mid_y + CARD_H + 16)

    # ---- a spec ----------------------------------------------------------
    @staticmethod
    def spec_parts(sp):
        """(label, items, the words that stand in for no items) for each part a spec has."""
        nothing = f"refused: {sp['refused']}" if sp.get("refused") else "unchanged" if side_of(sp) == "query" else "no events"
        return [(p, sp.get(p, []), nothing if p == "then" else "no events") for p in ("given", "when", "then") if p != "when" or sp.get("when")]

    @staticmethod
    def spec_item(item):
        return "**" + item["name"] + "**" + "".join("\n" + str(f) for f in item.get("fields", []))

    @staticmethod
    def spec_head(sp):
        return f"*{side_of(sp)} side*\n**{sp['title']}**"

    def kind_in_spec(self, item):
        """The colour of a spec's card: a `???` has the one of the card it names, or an event's."""
        kind, moments = item.get("kind", "event"), [mo for w in self.m["workflows"] for mo in w["moments"]]
        return next((k for mo in moments for k in ("command", "view") if mo.get(k) == plain(item["name"])), "event") if kind == "placeholder" else kind

    def spec_h(self, sp, w):
        h = line_count(self.spec_head(sp), w) * LINE + 14
        for _, items, nothing in self.spec_parts(sp):
            h += 22 + (sum(card_h(self.spec_item(i), w - 12 - 36, 44) + 8 for i in items) or line_count(nothing, w - 12) * LINE + 10)
        return math.ceil(h) + 12

    def spec(self, key, x, y, sp, w):
        self.text(key + "|head", x, y, self.spec_head(sp), "small", wrap=w)
        cy = y + math.ceil(line_count(self.spec_head(sp), w) * LINE) + 14
        for part, items, nothing in self.spec_parts(sp):
            self.text(f"{key}|{part}", x, cy, part, "small")
            cy += 22
            if not items:
                self.text(f"{key}|{part}|none", x + 12, cy, nothing, "small", wrap=w - 12)
                cy += math.ceil(line_count(nothing, w - 12) * LINE) + 10
            for i, item in enumerate(items):
                h = card_h(self.spec_item(item), w - 12 - 36, 44)
                self.note(f"{key}|{part}|{i}", x + 12, cy, w - 12, h, self.spec_item(item), self.kind_in_spec(item))
                cy += h + 8

    # ---- the whole region ------------------------------------------------
    def header(self):
        """Region title, workflow index and domain-wide findings; returns where the first block starts."""
        y = self.y0
        self.text("region", self.x0, y, self.m["region"], "title")
        y += 90
        step_w = max([420] + [math.ceil(text_w(str(wf.get("status", ""))) / 0.86 / 20) * 20 for wf in self.m["workflows"]])
        for wf in self.m["workflows"]:
            words = f"**{wf['name']}**\n{wf.get('purpose', '')}".strip()
            row = card_h(words, 900 - 36, 52)
            self.shape(f"status|{wf['name']}|name", self.x0, y, 900, row, words, COLORS["status"], "rounded", size="small", textAlign="left")
            if wf.get("status"):
                self.shape(f"status|{wf['name']}|step", self.x0 + 916, y + 8, step_w, 36, wf["status"], COLORS["status"], "pill", size="small")
            if self.one and wf.get("summary"):                       # on one timeline the summary card sits by its index row
                sh = card_h(wf["summary"], 560 - 36)
                self.shape(f"{wf['name']}|summary", self.x0 + 932 + step_w, y, 560, sh, wf["summary"],
                           COLORS["summary"], "rect", size="small", textAlign="left")
                row = max(row, sh)
            y += row + 10
        wide = [n for n in self.m.get("findings", []) if not n.get("slice") and not n.get("on")]
        wide_h = max([card_h(n["text"], NOTE_W - 36, CARD_H) for n in wide] or [CARD_H])
        for k, n in enumerate(wide):
            self.note(f"note|region|{k}", self.x0 + (k % 4) * (NOTE_W + 16), y + 16 + (k // 4) * (wide_h + 10), NOTE_W, wide_h, n["text"], n.get("kind", "question"))
        return y + (16 + ((len(wide) + 3) // 4) * (wide_h + 10) if wide else 0) + 80

    def build(self):
        self.readers, self.status_count = {}, {}
        self.home, self.senders = {}, set()                          # event -> (workflow, lane) that records it first; (processor, its list)
        wfs = self.m["workflows"]
        for wf in wfs:
            for mo in wf["moments"]:
                t = mo.get("trigger") or {}
                if mo.get("command") and gear_of(t):
                    self.senders.add((gear_of(t), t.get("reads")))
                for e in mo.get("events", []):
                    self.home.setdefault(e["name"], (wf["name"], e["lane"]))
        self.check_model()
        self.columns = sum(max(1, len(mo.get("events", []))) for wf in wfs for mo in wf["moments"])
        want = self.m.get("timeline", "one")
        if want not in ("one", "blocks"):
            self.warnings.append(f"Unknown timeline '{want}' (use one or blocks)")
            want = "one"
        self.one = want == "one" and len(wfs) > 1
        self.timeline = ("one timeline" if want == "one" else "a block per workflow") + f" ({self.columns} columns)"
        y = self.header()
        begun = [wf for wf in wfs if wf["moments"]]                  # a survey lists workflows that have nothing in them yet
        if self.one and begun:
            self.workflow({"name": self.m["region"], "moments": [dict(mo, _wf=wf["name"]) for wf in begun for mo in wf["moments"]]}, y, merged=True)
        else:
            for wf in begun:
                y = self.workflow(wf, y) + 160
        self.observations = self.observe()
        return self

    def observe(self):
        """Facts for event-model-smells and the reviewer to look into: never errors by themselves. What a rule excepts isn't put forward."""
        out, made_by, due, external = [], {}, set(), set(self.m["lanes"].get("external", []))
        specs = self.m.get("specs", [])
        read = {plain(e) for wf in self.m["workflows"] for mo in wf["moments"] for e in mo.get("fed_by", [])} | self.taken
        element = lambda mo: mo.get("command") or mo.get("view")
        specs_of = lambda mo, wf: [sp for sp in specs if self.holds(sp, mo, wf["name"]) and side_of(sp) == ("command" if mo.get("command") else "query")]
        told = {element(mo) for wf in self.m["workflows"] for mo in wf["moments"] if element(mo) and specs_of(mo, wf)} | only_shown(self.m)
        for wf in self.m["workflows"]:
            bare = []
            for mo in wf["moments"]:
                own = specs_of(mo, wf)
                if element(mo) and element(mo) not in told and element(mo) not in bare:
                    bare.append(element(mo))
                if not mo.get("command"):
                    continue
                names = [e["name"] for e in mo.get("events", [])]
                thens = [{plain(i["name"]) for i in sp.get("then", []) if i.get("kind", "event") != "view"} for sp in own]
                for e in set(names).union(*thens):                    # the outcomes only its scenarios show count too
                    made_by.setdefault(e, set()).add(mo["command"])
                    due |= {e} if step_of(wf) >= 5 else set()
                apart = [n for n in names[1:] if n not in read and any(n in t for t in thens) and any(names[0] in t for t in thens) and not any(n in t and names[0] in t for t in thens)]
                if apart:
                    out.append(f"Command '{mo['command']}': {', '.join(apart)} never appear in a scenario together with {names[0]}. "
                               "Alternative outcomes belong in the specs; the timeline shows one path. "
                               "One that only says that the command was refused is no event: `then refused: <why>`")
            if step_of(wf) >= 7 and bare:
                self.told.update(bare)
                out.append(f"No scenario yet in '{wf['name']}': {', '.join(bare)}")
        given = {plain(i["name"]) for sp in specs for i in sp.get("given", []) if i.get("kind", "event") != "view"}
        known = set(self.home) | set(made_by)
        lost = sorted(given - {plain(n) for n in known})
        if lost:
            out.append(f"Scenarios are given events nothing in the region records: {', '.join(lost)}")
        out += [f"Event '{e}' is stored by several commands: {', '.join(sorted(c))}" for e, c in sorted(made_by.items()) if len(c) > 1]
        out += [f"View '{v}' is read in several slices: {', '.join(sorted(str(s) for _, s in r))}" for v, r in sorted(self.readers.items()) if len({s for _, s in r}) > 1]
        read |= given | kept(self.m)
        idle = sorted(e for e in due if e not in read and self.home.get(e, ("", ""))[1] not in external)
        if idle:
            self.told.update(idle)
            out.append(f"No view and no scenario's given reads: {', '.join(idle)}")
        return out


def merge(models, region=None):
    """One model out of several regions' models: the first gives the place, lanes are joined, workflows follow each other."""
    from model import former
    out = json.loads(json.dumps(models[0]))
    out["region"] = region or out["region"]
    for m in models[1:]:
        for k in ("roles", "events", "external") + ("third",) * ("third" in m["lanes"]):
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
        if m.get("fields"):
            out["fields"] = {**m["fields"], **out.get("fields", {})}
        if m.get("log"):
            out["log"] = sorted(out.get("log", []) + m["log"], reverse=True)[:20]
    was = [(m["region"], out["region"]) for m in models] + [(a, b) for m in models for a, bs in m.get("formerly", {}).items() for b in bs]
    out["formerly"] = former({k: v for k, v in out.items() if k != "formerly"}, was)      # what links to these regions and to what they renamed are called now
    ours = set(out["lanes"].get("events", []))                       # a lane that was outside one model can be inside the joined one
    for k in ("external",) + ("third",) * ("third" in out["lanes"]):
        out["lanes"][k] = [l for l in out["lanes"].get(k, []) if l not in ours]
    return out


# ---- the live board ------------------------------------------------------
class Live:
    """What the board holds now: its elements, their versions, its order and the saved model."""

    def __init__(self, files, group):
        from read_back import documents
        self.els, self.versions, self.order, self.meta_version, self.model, self.model_version = {}, {}, None, None, None, None
        for f in files:
            for row in documents(f):
                doc, data = row.get("id", ""), row.get("data") or {}
                if "type" in data:
                    self.els[doc], self.versions[doc] = data, row.get("version")
                elif "order" in data:
                    self.order, self.meta_version = data["order"], row.get("version")
                elif "model" in data and doc == group:
                    self.model, self.model_version = data["model"], row.get("version")


def by_hand(elements, order, model):
    """What people changed on the board since the script last drew this saved model, in words; None when its region isn't there. The board is read back, and so is the saved model as
    this version draws it; then the two are compared. So what a newer version only places or sizes differently doesn't count, nor does a card moved a little."""
    from model import changes, kinds_in, parse, write
    from read_back import read_back, regions
    mine = regions(elements)[0].get(group_id(model["region"]))
    if not mine:
        return None
    model = json.loads(json.dumps(model))
    if "timeline" not in model and len([e for e in mine.values() if e["type"] == "arrow" and e.get("label") == "time"]) > 1:
        model["timeline"] = "blocks"
    region = Region(model).build()
    was, now = read_back(dict(region.els), [k for k, _ in region.els])[0], read_back(mine, order or [])[0]
    moments = lambda m: [((wf["name"], mo.get("slice")), mo) for wf in m["workflows"] for mo in wf["moments"]]
    if any(name for (_, name), _ in moments(now)) and not any(e["type"] == "stroke" and e.get("color") == COLORS["slice"] for e in mine.values()):
        state = {at: mo["status"] for at, mo in reversed(moments(model)) if mo.get("status") in STATUS}
        for at, mo in moments(was):                                   # drawn before 0.33.0: no bar over a slice, less of what stands in it, and a status for another system's event too
            mo.update({"status": state[at]} if at in state else {})
            for t in (mo.get("trigger") or {}, mo.get("reader") or {}):
                t.pop("calls", None)
                t.update({k: t[k][:4] for k in ("fields", "actions") if t.get(k)})
        for sp in was["specs"]:
            sp.pop("refused", None)
    if "processors" not in was["lanes"] or "processors" not in now["lanes"]:      # before 0.33.0 a caller stood in the system's lane, so its name was there without a processor too
        was["lanes"].pop("processors", None), now["lanes"].pop("processors", None)
    shown = {at for at, mo in moments(now) if mo.get("status")}
    for at, mo in moments(was):                                       # up to 0.38.0, a slice with nothing in it yet was drawn without its status
        if at not in shown and not mo.keys() - {"slice", "status"}:
            mo.pop("status", None)
    before = {at: mo.get("status") for at, mo in reversed(moments(was))}
    other = {at: mo.get("status") for at, mo in moments(now) if at in before and mo.get("status") != before[at]}      # changed at one of the places where the slice stands
    for at, mo in moments(now):
        mo.update({"status": other[at]} if other.get(at) else {})
    was, now = parse(write(was)), parse(write(now))
    said, before, after = changes(was, now, drawn=True), kinds_in(was), kinds_in(now)
    names = [f"- {k} {n}" for n, k in before.items() if n not in after and f"renamed {n} \u2192 " not in "\n".join(said)]
    names += [f"+ {k} {n}" for n, k in after.items() if n not in before and not any(s.startswith("renamed ") and s.endswith(f" \u2192 {n}") for s in said)]
    return names + said


STALE = ("size", "wrap", "textAlign", "bends", "fromSide", "toSide")    # fields an earlier layout may have set and this one doesn't


def signature(el, name_of):
    """What makes two elements 'the same thing' across runs, wherever they stand."""
    if el["type"] == "arrow":
        return ("arrow", *(name_of(el[end]) if isinstance(el[end], str) else "pt" for end in ("from", "to")))
    return (el["type"], el.get("kind"), el.get("color"), el.get("src", ""), el.get("text", ""))


def pair(new, old, spot, sign_new, sign_old):
    """Which live element each new one is: of those that are the same thing, the one on the same spot, then the rest in reading order."""
    pool, out = {}, {}
    for i, e in old.items():
        pool.setdefault(sign_old(e), []).append(i)
    again = []
    for key, el in new:
        cands = pool.get(sign_new(el), [])
        hit = next((i for i in cands if spot(old[i]) == spot(el)), None)
        if hit:
            cands.remove(hit)
            out[key] = hit
        else:
            again.append((key, el))
    order = lambda e: str(spot(e)) if e["type"] == "arrow" else (e["x"], e["y"])
    for c in pool.values():
        c.sort(key=lambda i: order(old[i]))
    for key, el in sorted(again, key=lambda k: (k[1]["type"] == "arrow", str(order(k[1])) if k[1]["type"] == "arrow" else order(k[1]))):
        cands = pool.get(sign_new(el), [])
        if cands:
            out[key] = cands.pop(0)
    return out


def reconcile(region, live):
    """Give computed elements ids: reuse a live element's id when it is the same thing."""
    mine = {i: e for i, e in live.els.items() if region.group in e.get("groups", [])}
    nums = [int(i[1:]) for i in live.els if i[:1] == "e" and i[1:].isdigit()]
    next_id = max(nums + [region.m.get("start_id", 1) - 1]) + 1
    ids, ops, order = {}, [], []
    flat = lambda e: (e["x"], e["y"], e.get("w"), e.get("h"), tuple(e.get("points", ())))
    ends = lambda e: tuple(ids.get(e[end], e[end]) if isinstance(e[end], str) else tuple(e[end]) for end in ("from", "to"))
    name_new = lambda k: signature(region.cards[k], str)
    name_old = lambda i: signature(live.els[i], str) if i in live.els and live.els[i]["type"] != "arrow" else i
    for arrows, spot in ((False, flat), (True, ends)):   # non-arrows first, so arrows can name ids
        new = [(k, e) for k, e in region.els if (e["type"] == "arrow") is arrows]
        ids.update(pair(new, {i: e for i, e in mine.items() if (e["type"] == "arrow") is arrows}, spot,
                        lambda e: signature(e, name_new), lambda e: signature(e, name_old)))
        for key, _ in new:
            if key not in ids:
                ids[key] = f"e{next_id}"
                next_id += 1
    added = changed = 0
    def op(kind, i, **kw):
        ops.append({"op": kind, "path": f"elements/{i}", **kw, **({"ifVersion": live.versions[i]} if live.versions.get(i) else {})})
    for key, el in region.els:
        out = dict(el)
        if out["type"] == "arrow":
            for end in ("from", "to"):
                if isinstance(out[end], str):
                    out[end] = ids[out[end]]
        i = ids[key]
        order.append(i)
        if i in live.els:
            diff = {k: v for k, v in out.items() if live.els[i].get(k) != v}
            diff.update({k: {"__delete__": True} for k in STALE if k in live.els[i] and k not in out})
            if diff:
                op("update", i, data=diff)
                changed += 1
        else:
            op("set", i, data=out)
            added += 1
    gone = [i for i in mine if i not in set(order)]
    for i in gone:
        op("delete", i)
    others = [i for i in live.els if i not in mine]
    total = len(others) + len(region.els)
    report = {"elements_in_region": len(region.els), "elements_on_board_after": total,
              "added": added, "changed": changed, "removed": len(gone), "warnings": region.warnings,
              "observations": region.observations, "slices": region.status_count, "timeline": region.timeline,
              "budget": budget(total)}
    return ops, order, others, report


def budget(total):
    return (f"over {MAX_ELEMENTS}: split before writing" if total > MAX_ELEMENTS else
            f"past {SPLIT_AT}: propose a split" if total > SPLIT_AT else "ok")


def overlaps(region, live):
    """What the region would now cover that isn't its own: regions are placed by hand and grow."""
    def box(els):
        b = [(e["x"], e["y"], e["x"] + e.get("w", 0), e["y"] + e.get("h", 0)) for e in els if e["type"] in ("shape", "container", "image", "text")]
        return b and (min(v[0] for v in b), min(v[1] for v in b), max(v[2] for v in b), max(v[3] for v in b))
    mine = box([e for _, e in region.els])
    page = region.m.get("page") or "p1"
    hit = {}
    for e in live.els.values():
        if region.group in e.get("groups", []) or "x" not in e or (e.get("page") or "p1") != page:
            continue
        if e["x"] < mine[2] and e["x"] + e.get("w", 1) > mine[0] and e["y"] < mine[3] and e["y"] + e.get("h", 1) > mine[1]:
            hit.setdefault((e.get("groups") or [""])[0], []).append(e)
    names = {(e.get("groups") or [""])[0]: e["text"] for e in live.els.values() if e.get("type") == "text" and e.get("size") == "title"}
    return [f"{len(v)} elements of {names.get(g, 'something drawn by hand')!r}" if g else f"{len(v)} elements drawn by hand" for g, v in hit.items()]


def batches(items, size_of, limit):
    """Cut writes into calls the board takes: at most MAX_OPS documents and `limit` bytes each."""
    out, size = [], 0
    for it in items:
        n = size_of(it)
        if not out or len(out[-1]) >= MAX_OPS or size + n > limit:
            out.append([])
            size = 0
        out[-1].append(it)
        size += n
    return out


def write_out(out, ops, report):
    """The writes as files: from files (docs/ + files-*.json, then deletes-*.json), or in the call (ops-*.json)."""
    out = out.resolve()
    olds = [*out.glob("ops-*.json"), *out.glob("files-*.json"), *out.glob("deletes-*.json"), *(out / "docs").glob("*.json")]
    if olds and not (out / "report.json").is_file():
        sys.exit(f"Nothing was written: {out} has JSON files that no earlier run left there. Give --out a fresh folder")
    for old in olds:
        old.unlink()                                                  # an earlier run's writes must never be sent again
    (out / "docs").mkdir(parents=True, exist_ok=True)
    dump = lambda v: json.dumps(v, ensure_ascii=False)
    files = []
    for o in ops:
        if o["op"] != "delete":
            f = out / "docs" / (o["path"].replace("/", "_") + ".json")
            f.write_text(dump(o["data"]), encoding="utf-8")
            files.append({"op": o["op"], "path": o["path"], "file_path": str(f), **({"ifVersion": o["ifVersion"]} if "ifVersion" in o else {})})
    for name, items, size_of, limit in (("files", files, lambda o: pathlib.Path(o["file_path"]).stat().st_size, MAX_FILES_CALL),
                                        ("deletes", [o for o in ops if o["op"] == "delete"], lambda o: len(dump(o)), MAX_CALL),
                                        ("ops", ops, lambda o: len(dump(o).encode()), MAX_CALL)):
        for n, batch in enumerate(batches(items, size_of, limit), 1):
            (out / f"{name}-{n:03d}.json").write_text(dump(batch), encoding="utf-8")
    big = [o["path"] for o in ops if len(dump(o).encode()) > MAX_CALL]
    if big:
        report["only_from_files"] = big                              # too large to send in a call
    (out / "report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")


def read_model(path):
    """A region's outline, or the same model as JSON."""
    if str(path).endswith(".md"):
        from model import load, whole
        whole([path])
        return load(path)
    return json.loads(pathlib.Path(path).read_text(encoding="utf-8"))


def args_after(argv, flag):
    """The values that follow a flag, up to the next one."""
    if flag not in argv:
        return []
    rest = argv[argv.index(flag) + 1:]
    return rest[:next((i for i, a in enumerate(rest) if a.startswith("--")), len(rest))]


def main(argv):
    if len(argv) < 2:
        sys.exit(__doc__)
    if argv[1] == "--group":                                         # the id to filter a region's elements by
        print(group_id(argv[2]))
        return
    if argv[1] == "--model":                                         # the model out of the saved document
        from model import saved
        from read_back import documents
        found = saved(documents(argv[2]))
        if len(found) != 1:
            sys.exit(f"{argv[2]} holds {len(found) or 'no'} saved models" + (f": {', '.join(m['region'] for m in found)}. `model.py convert {argv[2]} --out DIR` writes an outline for each" if found else ""))
        print(json.dumps(found[0], indent=1, ensure_ascii=False))
        return
    if argv[1] == "--merge":                                         # several regions' models into one
        name = (args_after(argv, "--region") or [None])[0]
        print(json.dumps(merge([read_model(f) for f in args_after(argv, "--merge")], name), indent=1, ensure_ascii=False))
        return
    from model import guard
    guard(argv[1], *args_after(argv, "--live"))                       # what an older version of this script doesn't know would be gone from the saved model, and a Whiteboard keeps no earlier one
    model = read_model(argv[1])
    group = group_id(model["region"])
    live = Live(args_after(argv, "--live"), group)
    drawn = [e for e in live.els.values() if group in e.get("groups", [])]
    pages = {e.get("page") for e in drawn}
    if "page" not in model and len(pages) == 1 and None not in pages:
        model["page"] = pages.pop()                                   # someone moved the region to a page of its own: follow it
    if "timeline" not in model and len([e for e in drawn if e["type"] == "arrow" and e.get("label") == "time"]) > 1:
        model["timeline"] = "blocks"                                  # drawn as blocks before: stays so until the user asks
    region = Region(model).build()
    ops, order, others, report = reconcile(region, live)
    for old in args_after(argv, "--retire"):                         # a region merged into this one: its drawing goes
        gone = [i for i, e in live.els.items() if group_id(old) in e.get("groups", []) and region.group not in e.get("groups", [])]
        ops += [{"op": "delete", "path": f"elements/{i}", **({"ifVersion": live.versions[i]} if live.versions.get(i) else {})} for i in gone]
        others = [i for i in others if i not in gone]
        live.els = {i: e for i, e in live.els.items() if i not in gone}
        report["removed"] += len(gone)
        report["elements_on_board_after"] -= len(gone)
        report["budget"] = budget(report["elements_on_board_after"])
    hit = overlaps(region, live)
    if hit:
        report["warnings"].append(f"Overlap: the region would cover {', '.join(hit)}; give it a free place with x and y")
    pinned = lambda v: {"ifVersion": v} if v else {}
    rest = [i for i in live.order or [] if i in others] + [i for i in others if i not in (live.order or [])]
    if not live.els:
        ops.append({"op": "set", "path": "board/meta", "data": {"v": 1, "title": f"Event model: {model.get('project') or model['region']}", "order": order},
                    **pinned(live.meta_version)})
    elif live.order is None:
        report["order"] = "board/meta was not in --live, so its order is not written: read it too"
    elif rest + order != live.order:
        ops.append({"op": "update", "path": "board/meta", "data": {"order": rest + order}, **pinned(live.meta_version)})
    if model != live.model:
        ops.append({"op": "set", "path": f"event-models/{region.group}", "data": {"region": model["region"], "model": model}, **pinned(live.model_version)})
    if live.model and drawn:
        try:
            report["by_hand"] = by_hand(live.els, live.order, live.model)
        except Exception as err:                                      # people can put anything on a board, and none of it may keep the region from being drawn
            report["by_hand"] = [f"can't be told ({type(err).__name__}: {err}): look at the board before you write"]
    if live.els and not any(live.versions.values()):
        report["versions"] = "the live listing had none: a board that wants ifVersion on each write will refuse updates and deletes"
    result = {"report": report, "order_of_region": order, "ops": ops}
    if "--report" in argv:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    elif "--out" in argv:
        write_out(pathlib.Path(argv[argv.index("--out") + 1]), ops, report)
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    main(sys.argv)
