"""Read a region's model back from a Whiteboard: the way back from what layout.py draws, in every version since 0.27.0.

`model.py convert` needs it for a region without a saved model, and layout.py to say what a person changed on a board. A card's colour says what it is, the lane
it stands in whose it is, its place from left to right when it happens; the arrows and lines say what belongs together.

What was never drawn doesn't come back: the project and the language, fields that no spec shows, which card of a slice a finding is about, a lane with nothing in
it, the fields of a screen that has a picture, and on a board drawn before 0.33.0 a screen's fields and actions past the fourth.
"""
import json
import pathlib
import re

from layout import COLORS, STATUS, gear_of

KIND = {COLORS[k]: k for k in ("command", "event", "view", "placeholder", "action", "problem", "question", "assumption", "summary")}      # the grey of a status row is an accepted smell's too
KIND.update(blue="command", orange="event", peach="event", green="view", gray="placeholder", pink="problem", yellow="question", purple="assumption")      # as a person picks them from the palette
FINDINGS = ("problem", "question", "assumption", "accepted")
DRAWN = re.compile(r"g[0-9a-f]{8}")                                   # the group layout.py gives every element of a region
# The words an agent writes around the regions: the legend's samples and headings, and the Landscape's.
AROUND = {"", "ui", "command", "event", "view", "processor", "problem", "question", "open question", "assumption", "placeholder", "status strip", "action", "reference copy", "legend", "event modeling",
          "extension (not event modeling", "landscape", "no crossings found"}
in_legend = lambda text: re.sub(r"^\W+|\W+$", "", text).lower() in AROUND
NEAR, COLUMN = 3, 60                                                  # two places this close are one; and two cards, one above the other


def documents(path):
    """The documents a tool saved from a board's database, as [{id, data, version}]: one a line, one file with a map of them, or a folder with a file for each. A model or a document
    on its own is one without an id."""
    path = pathlib.Path(path)
    if path.is_dir():
        return [{**d, "id": d.get("id") or f.stem} for f in sorted(path.rglob("*.json")) for d in documents(f)]
    text = path.read_text(encoding="utf-8")
    try:
        whole = json.loads(text)
    except ValueError:                                                # one document a line
        return [json.loads(l) for l in text.splitlines() if l.strip()]
    if isinstance(whole, list) or isinstance(whole.get("docs"), list):
        return whole if isinstance(whole, list) else whole["docs"]
    if isinstance(whole.get("data"), dict):
        return [whole]
    alone = "workflows" in whole or "model" in whole or isinstance(whole.get("type"), str) or isinstance(whole.get("order"), list)
    return [{"data": whole}] if alone else [{"id": i, "data": d} for i, d in whole.items() if isinstance(d, dict)]


def is_json(path):
    path = pathlib.Path(path)
    return path.is_dir() or path.suffix not in (".md", ".html") and path.read_text(encoding="utf-8").lstrip()[:1] in ("{", "[")


class El:
    """An element and its box. A text has no size of its own: it is where it starts."""

    def __init__(self, i, e, at):
        self.id, self.at, self.type, self.text = i, at, e["type"], str(e.get("text") or "").strip()
        self.x, self.y, self.w, self.h = (e.get(k) or 0 for k in "xywh")
        self.size, self.page, self.e, self.kind = e.get("size"), e.get("page") or "p1", e, None
        if self.type == "shape" and e.get("hollow"):
            self.kind = "ref" if e.get("stroke") == COLORS["event"] else "actor"
        elif self.type == "shape" and e.get("color") == COLORS["status"]:
            self.kind = "accepted" if self.text.startswith("Accepted:") else "status"
        elif self.type == "shape":
            self.kind = KIND.get(e.get("color", "green"))             # the board draws a block without a colour green

    cx, cy = property(lambda s: s.x + s.w / 2), property(lambda s: s.y + s.h / 2)
    x1, y1 = property(lambda s: s.x + s.w), property(lambda s: s.y + s.h)

    def holds(self, o, near=NEAR):
        return self.page == o.page and self.x - near <= o.cx <= self.x1 + near and self.y - near <= o.cy <= self.y1 + near


def joined(containers):
    """Lanes and frames. A wide one is drawn in pieces, the first with the name."""
    out = []
    for c in sorted(containers, key=lambda c: (c.page, c.y, c.x)):
        last = out[-1] if out else None
        if last and not c.text and (c.page, c.y, c.h) == (last.page, last.y, last.h) and abs(c.x - last.x1) <= NEAR:
            last.w += c.w
        else:
            out.append(c)
    return out


def regions(elements):
    """What layout.py drew on a board, region by region: {group id: {id: element}}, each with what a person added inside its frames; and the rest, people's sticky notes among it.
    Before 0.27.0 there was no script, and an agent placed the cards in the same notation: such a region has no group, and the id of its frame called Blueprint stands for it."""
    drawn, rest = {}, {}
    ends = lambda e: [e[k] for k in ("from", "to") if isinstance(e.get(k), str)] if e["type"] == "arrow" else []      # an end can be a point too
    for i, e in elements.items():
        g = next(filter(DRAWN.fullmatch, e.get("groups") or []), None)
        (drawn.setdefault(g, {}) if g else rest)[i] = e
    for own in drawn.values():
        frames = [El(i, e, 0) for i, e in own.items() if e["type"] == "container"]
        for i, e in list(rest.items()):
            if e["type"] not in ("note", "container", "arrow", "stroke") and any(f.holds(El(i, e, 0)) for f in frames):
                own[i] = rest.pop(i)
        for i, e in list(rest.items()):
            if len(ends(e)) == 2 and all(x in own for x in ends(e)):
                own[i] = rest.pop(i)
    frames = joined(El(i, e, 0) for i, e in rest.items() if e["type"] == "container")
    placed = [f for f in frames if f.text == "Blueprint" and any(e["type"] == "shape" and e.get("text") and El(i, e, 0).kind in ("command", "event") and f.holds(El(i, e, 0)) for i, e in rest.items())]
    boxes = {f.id: [f.x, f.y, f.x1, f.y1] for f in placed}
    for f in frames:                                                  # its specs and findings stand beside it or under it
        near = [b for b in placed if b.page == f.page and b.y <= f.y + COLUMN and b.x <= f.x + COLUMN]
        if f.text in ("Specs", "Findings") and near:
            box = boxes[min(near, key=lambda b: max(f.y - b.y1, 0) + max(f.x - b.x1, 0)).id]
            box[:] = min(box[0], f.x), min(box[1], f.y), max(box[2], f.x1), max(box[3], f.y1)
    for i, e in list(rest.items()) if placed else []:
        at = El(i, e, 0)
        x, y = e["from"] if e["type"] == "arrow" and isinstance(e.get("from"), list) else (at.cx, at.cy)
        under = [(max(boxes[f.id][1] - y, 0), f.id) for f in placed for left, _, right, foot in [boxes[f.id]] if f.page == at.page and y <= foot + NEAR and left - 4 * COLUMN <= x <= right + 4 * COLUMN]
        if e["type"] != "note" and (e["type"] != "arrow" or isinstance(e.get("from"), list)) and under:      # and its name and its rows above it
            drawn.setdefault(min(under)[1], {})[i] = rest.pop(i)
    for own in [drawn[g] for g in boxes if g in drawn]:
        for i, e in list(rest.items()):
            if any(x in own for x in ends(e)):
                own[i] = rest.pop(i)
    return drawn, rest


def bare(text):
    return re.sub(r"^\*+|\*+$", "", text.strip()).strip()


def in_rows(els, down="y", along="x", apart=15):
    """Row by row, each from left to right."""
    rows = []
    for e in sorted(els, key=lambda e: getattr(e, down)):
        if not rows or getattr(e, down) - getattr(rows[-1][0], down) > apart:
            rows.append([])
        rows[-1].append(e)
    return [e for row in rows for e in sorted(row, key=lambda e: getattr(e, along))]


def in_time(els):
    """Column by column, each from top to bottom."""
    return in_rows(els, "x", "y", COLUMN)


def named(text):
    """A card's name, and what the sign before it says, as a model keeps it: `???` and `~`."""
    name = " ".join(bare(text).split())
    return (name[4:], {"placeholder": True}) if name.startswith("??? ") else (name[2:], {"unnamed": True}) if name.startswith("~ ") else (name, {})


class Drawing:
    def __init__(self, elements, order=()):
        place = {i: n for n, i in enumerate(order or [])}             # the board's own order is the order they were drawn in; without it, their numbers are
        number = lambda i: int(i[1:]) if i[1:].isdigit() else 0
        els = sorted((El(i, e, place.get(i, len(place) + number(i))) for i, e in elements.items() if e.get("type")), key=lambda e: e.at)
        of = lambda *types: [e for e in els if e.type in types]
        self.shapes, self.texts, self.images = of("shape"), of("text"), of("image")
        self.others = [e for e in els if e.type not in ("container", "shape", "text", "image", "arrow", "stroke")]      # a table, a link, a page of its own
        self.used, self.ordered, self.unsure = set(), bool(order), []
        self.scripted = any(DRAWN.fullmatch(g) for e in elements.values() for g in e.get("groups") or [])
        self.bands = joined(of("container"))
        self.into, self.out, self.drops, self.axes = {}, {}, {}, []   # arrows: card to card, or from a point on a line down into a card
        for a in of("arrow"):
            start, end = a.e.get("from"), a.e.get("to")
            if isinstance(start, str) and isinstance(end, str):
                self.into.setdefault(end, []).append(start)
                self.out.setdefault(start, []).append(end)
            elif isinstance(end, str) and isinstance(start, list):
                self.drops.setdefault(end, []).append((start, a.at))
            elif isinstance(start, list) and str(a.e.get("label") or "").startswith("time"):
                self.axes.append(start)
        self.level, self.upright, self.bars = [], [], []              # lines: (left end, right end, height, place in the order), and (across, top, bottom, place)
        for s in of("stroke"):
            dx, dy = (s.e.get("points") or [0, 0, 0, 0])[-2:]
            if s.e.get("color") == COLORS["slice"] and s.e.get("points"):
                self.bars.append(s)
            elif abs(dy) <= NEAR:
                self.level.append((min(s.x, s.x + dx), max(s.x, s.x + dx), s.y, s.at))
            elif abs(dx) <= NEAR:
                self.upright.append((s.x, min(s.y, s.y + dy), max(s.y, s.y + dy), s.at))

    # ---- lines -----------------------------------------------------------
    def rail(self, card):
        """The level line that a card's arrow comes down from, or rises from."""
        for (px, py), at in self.drops.get(card.id, []):
            level = [r for r in self.level if abs(r[2] - py) <= NEAR]
            near = [r for r in level if r[0] - NEAR <= px <= r[1] + NEAR]
            if not near and card.kind != "event":                     # up to 0.38.0, a view's could start past its arrow, at the second reference copy
                near = [r for r in level if r[0] > px and r[3] < at]
            if near:                                                  # it ends at its arrow, unless something feeds it from both sides; and it was drawn just before
                return min(near, key=lambda r: (min(abs(r[0] - px), abs(r[1] - px)) > NEAR, r[3] > at, abs(at - r[3])))
        return None

    def fed_by(self, view, events):
        """The events that feed a view, from left to right: by an arrow each, or by lines that rise to one rail."""
        got = [e for e in events if e.id in self.into.get(view.id, [])]
        rail = self.rail(view)
        if rail:
            left, right, y, at = rail
            same = [r for r in self.level if abs(r[2] - y) <= NEAR]
            for x, top, foot, drawn in self.upright:
                if abs(top - y) > NEAR or not left - NEAR <= x <= right + NEAR:
                    continue
                over = [r for r in same if r[0] - NEAR <= x <= r[1] + NEAR]
                if len(over) > 1 and not self.ordered:
                    self.unsure.append(named(view.text)[0])
                if min(over, key=lambda r: (r[3] < drawn, abs(r[3] - drawn))) is not rail:
                    continue                                          # two rails on one level: a line is drawn just before its own
                aside = lambda e: max(e.x - x, x - e.x1, 0)           # a card that was dragged a little left its line where it was
                under = [e for e in events if aside(e) <= 40 and e.cy > top]
                if under:
                    got.append(min(under, key=lambda e: (aside(e), abs(e.y - foot))))
        return in_time(dict.fromkeys(got))

    # ---- the region ------------------------------------------------------
    def read(self):
        """The model as layout.py takes it."""
        blueprint = next((b for b in self.bands if b.text == "Blueprint"), None)
        titles = [t for t in self.texts if t.size == "title" and (not blueprint or t.y < blueprint.y1)]
        if not self.scripted:                                         # an agent could write a region's name in another size
            titles = [t for t in self.texts if t.size in ("title", "huge", "large") and (not blueprint or t.y < blueprint.y) and bare(t.text) not in ("Blueprint", "Landscape", "Legend")]
        title = max((t for t in titles if bare(t.text)), key=lambda t: t.y, default=None)      # the board's own title stands higher
        m = {"region": bare(re.sub(r"^Event model: ", "", title.text)) if title else "Region", "x": title.x if title else 0, "y": title.y if title else 0,
             "lanes": {"roles": [], "events": [], "external": []}, "workflows": [], "specs": [], "findings": []}
        self.m, self.flows, self.stored, self.seen, self.screens, self.upper, self.lower = m, {}, [], [], [], [], []
        self.used |= {title.id} if title else set()
        blocks = []
        if not self.axes and blueprint:                               # placed by hand, the axis may be missing: it runs over the commands and the views
            row = [s.y for s in self.shapes if s.kind in ("command", "view") and blueprint.holds(s)]
            self.axes = [[blueprint.x + NEAR, min(row) - 30]] if row else []
        for x, y in sorted(self.axes, key=lambda a: a[1]):
            around = [b for b in self.bands if b.x <= x <= b.x1 and b.y <= y <= b.y1]
            blocks.append((min(around, key=lambda b: b.h, default=None), y))
        frames = [f for f, _ in blocks if f]
        self.index([s for s in self.shapes if not any(f.holds(s) for f in frames)], frames)
        for frame, axis in blocks:
            if frame:
                self.block(frame, axis)
        self.areas()
        self.lanes()
        pages = {s.e.get("page") for s in self.shapes}
        if len(pages) == 1 and None not in pages:
            m["page"] = pages.pop()
        if len(blocks) > 1:
            m["timeline"] = "blocks"
        m["workflows"] = [{k: v for k, v in w.items() if v or k == "moments"} for w in self.flows.values()]
        for k in ("specs", "findings"):                               # in blocks, what belongs to a slice of two workflows is drawn in both
            m[k] = [x for n, x in enumerate(m[k]) if not any({**x, "workflow": 0} == {**y, "workflow": 0} for y in m[k][:n])]
        return m

    def flow(self, name):
        return self.flows.setdefault(name, {"name": name, "purpose": "", "status": "", "summary": "", "moments": []})

    def index(self, shapes, frames):
        """Above the timeline: a row for each workflow, with the step it has reached and its summary, and the findings about the whole domain."""
        rows = sorted((s for s in shapes if s.kind == "status" and re.match(r"\*\*\s*[^*\s]", s.text)), key=lambda s: s.y)
        for r in rows:
            name, _, purpose = r.text[2:].partition("**")
            r.flow = self.flow(name.strip())
            r.flow["purpose"] = " ".join(purpose.lstrip(" \u00b7\n").split())
            self.used.add(r.id)
        for s in shapes:                                              # a summary can be taller than its row
            row = next((r for r in rows if s is not r and s.kind in ("status", "summary") and (r.y - NEAR <= s.cy <= r.y1 + NEAR or abs(r.y - s.y) <= 15)), None)
            if row and s not in rows:
                row.flow["status" if s.kind == "status" else "summary"] = s.text
                self.used.add(s.id)
        top = min((f.y for f in frames), default=float("inf"))
        for s in in_rows(shapes):
            if s.kind in FINDINGS and s.cy < top and (self.scripted or s.text.startswith(("! ", "? ", "Assumed", "Accepted"))):      # on a whole board, the legend has one of each
                self.m["findings"].append({"kind": s.kind, "text": s.text})
                self.used.add(s.id)

    def block(self, frame, axis):
        """One time axis: its slices, its cards, and what stands under them."""
        inside = [s for s in self.shapes if frame.holds(s)]
        texts = [t for t in self.texts if frame.holds(t)]
        bands = [b for b in self.bands if b is not frame and frame.holds(b)]
        floor = min([b.y for b in bands if b.text in ("Specs", "Findings")] + [frame.y1])
        framed = [b for b in bands if b.text and b.y < axis < b.y1]   # a frame around a slice, which only a board placed by hand can have
        lanes = [b for b in bands if b.text and b.cy < floor and b not in framed]
        upper, lower = [b for b in lanes if b.cy < axis], [b for b in lanes if b.cy > axis]
        self.upper.append([b.text for b in upper])
        self.lower.append([b.text for b in lower])
        first = min([b.y for b in upper] + [axis])
        middle = min([b.y for b in lower] + [floor])                  # between the axis and here stand the commands and the views
        lane = lambda e, among: min(among, key=lambda b: max(b.y - e.cy, e.cy - b.y1, 0), default=None)      # the one it stands in, or the nearest

        texts = [t for t in texts if bare(t.text)]
        heads = sorted((t for t in texts if t.size == "large"), key=lambda t: t.x)
        names = [bare(t.text) for t in heads] or list(self.flows)[:1] or [self.m["region"]]
        chapter = lambda x: names[max([i for i, t in enumerate(heads) if t.x <= x], default=0)]
        slices = [{"name": b.text, "status": None, "x": b.x, "to": b.x1} for b in framed]
        titled = [t for t in texts if t.y < first and t.size not in ("large", "title") and (t.text.startswith("**") or not self.scripted) and bare(t.text) not in [b.text for b in framed]]
        for t in sorted(titled, key=lambda t: t.x):
            words = t.text.split("\n")
            mark = STATUS_OF.get(words[-1][:1]) if len(words) > 1 else None
            bar = next((b for b in self.bars if frame.holds(b) and abs(b.x - t.x) <= NEAR), None)
            slices.append({"name": " ".join(bare(" ".join(words[:-1] if mark else words)).split()), "status": mark, "x": t.x, "to": bar and bar.x + bar.e["points"][-2]})
        self.used |= {t.id for t in heads} | {t.id for t in titled}
        slices.sort(key=lambda s: s["x"])
        for s, after in zip(slices, slices[1:] + [None]):
            s["to"] = s["to"] if s["to"] is not None else after["x"] - 1 if after else float("inf")
        slice_at = lambda x: next((s for s in reversed(slices) if s["x"] - NEAR <= x <= s["to"] + NEAR), None)
        state = lambda s: {"slice": s["name"], **({"status": s["status"]} if s["status"] else {})}

        cards = [s for s in inside if s.cy < floor and s.text and s.kind in ("command", "event", "view", "placeholder", "ref")]
        commands = sorted((s for s in cards if s.kind == "command"), key=lambda s: s.x)
        views = sorted((s for s in cards if s.kind == "view" or s.kind == "placeholder" and axis < s.cy < middle), key=lambda s: s.x)
        events = in_time(s for s in cards if s.kind == "event" or s.kind == "placeholder" and s.cy >= middle)
        copies = [s for s in cards if s.kind == "ref"]                # of another workflow's events
        actors = sorted((s for s in inside if s.cy < floor and (s.kind == "actor" or s.kind == "placeholder" and s.cy < axis)), key=lambda s: s.x)
        above = lambda a: lane(a, upper) if a.cy < axis else next((b for b in upper for under in [lane(a, lower)] if under and b.text == under.text), None)      # 0.33.0 to 0.38.0 drew a caller among its own events
        who = {a.id: self.actor(a, above(a), texts) for a in actors}
        self.used |= {s.id for s in cards + actors}
        called = lambda e: named(e.text.split("\n")[0] if e.kind == "ref" else e.text)

        def recorded(e):
            on, (name, sign) = lane(e, lower), called(e)
            self.seen.append((on.text if on else self.m["region"], chapter(e.cx)))
            return {"name": name, "lane": self.seen[-1][0], **sign}

        owner = {}                                                    # event -> the command that stores it
        for e in events:
            rail = self.rail(e)
            by = [c for c in commands if c.id in self.into.get(e.id, [])] or ([c for c in commands if abs(c.cx - rail[0]) <= COLUMN] if rail else []) or \
                 ([] if self.into.get(e.id) else [c for c in commands if abs(c.cx - e.cx) <= COLUMN])
            if by:
                owner[e.id] = by[0].id
        moments, sent = [], set()
        for c in commands:
            name, sign = called(c)
            mo = {"command": name, **sign}
            t = next((a for a in actors if c.id in self.out.get(a.id, [])), None)
            if t:
                sent.add(t.id)
                mo["trigger"] = who[t.id]
                read = next((v for v in views if t.id in self.out.get(v.id, [])), None)
                if read:
                    mo["trigger"]["reads"] = called(read)[0]
            mo["events"] = [recorded(e) for e in events if owner.get(e.id) == c.id]
            self.stored += [e["lane"] for e in mo["events"]]
            moments.append((c, mo))
        readers = set()
        for v in views:
            name, sign = called(v)
            mo = {"view": name, **sign, "fed_by": [called(e)[0] for e in self.fed_by(v, events + copies)]}
            read = [a for a in actors if a.id in self.out.get(v.id, []) and a.id not in sent]
            readers |= {a.id for a in read}
            read = [a for a in read if not any(gear_of(o["trigger"]) and gear_of(o["trigger"]) == gear_of(who[a.id]) and o["trigger"].get("reads") == name for _, o in moments if o.get("trigger"))]
            if read:                                                  # before 0.33.0 a processor stood over its to-do list too
                mo["reader"] = who[read[0].id]
            moments.append((v, mo))
        alone = [e for e in events if e.id not in owner]
        for a in actors:
            if a.id not in sent | readers:                            # not connected yet: a screen that leads to an event, or only shows something
                led = next((e for e in alone if abs(e.cx - a.cx) <= COLUMN), None)
                moments.append((a, {"trigger": who[a.id], "events": [recorded(led)]} if led else {"reader": who[a.id]}))
                alone = [e for e in alone if e is not led]
        moments += [(e, {"events": [recorded(e)]}) for e in alone]

        moments.sort(key=lambda p: p[0].cx)
        fed, filled, told = {}, set(), []                             # told: (workflow, how far right, moment)
        for card, mo in moments:
            s = slice_at(card.cx)
            if s:
                filled.add(id(s))
            if mo.get("view"):                                        # one that comes back is drawn with what is new to it since; when that is nothing, it shows what it did
                mo["fed_by"] = mo["fed_by"] or fed.get(mo["view"], [])
                fed[mo["view"]] = list(dict.fromkeys(fed.get(mo["view"], []) + mo["fed_by"]))
            told.append((chapter(card.cx), card.cx, {**(state(s) if s else {}), **{k: v for k, v in mo.items() if v}}))
        told += [(chapter(s["x"]), s["x"], state(s)) for s in slices if id(s) not in filled]      # planned by name alone
        for n in names:
            self.flow(n)
        for n, _, mo in sorted(told, key=lambda t: t[1]):
            self.flow(n)["moments"].append(mo)

        def about(x):
            s = slice_at(x)
            if s:
                return {"slice": s["name"], "workflow": chapter(x)}
            card, mo = min(moments, key=lambda p: abs(p[0].cx - x), default=(None, {}))
            on = mo.get("command") or mo.get("view") or next((e["name"] for e in mo.get("events", [])), None) or next((v for t in (mo.get("trigger"), mo.get("reader")) if t for k, v in t.items() if k in ("screen", "caller", "processor")), None)
            return {"on": on, "workflow": chapter(x)} if on else {}
        for s in in_rows(inside):
            if s.kind == "summary":
                self.flow(chapter(s.cx))["summary"] = s.text
                self.used.add(s.id)
            elif s.kind in FINDINGS:
                self.m["findings"].append({"kind": s.kind, "text": s.text, **about(s.cx)})
                self.used.add(s.id)
        def home(x):                                                  # a spec is always a slice's: the one over it, or the nearest
            s = slice_at(x) or min(slices, key=lambda s: max(s["x"] - x, x - s["to"]), default=None)
            return s and {"slice": s["name"], "workflow": chapter(s["x"])}
        for b in bands:
            if b.text == "Specs":
                self.specs([t for t in texts if b.holds(t)], [s for s in inside if b.holds(s)], lambda head: home(head.x + (head.e.get("wrap") or 240) / 2))

    def actor(self, a, lane, texts):
        """Who sends a command or reads a view: a screen, a caller, a processor, or nobody knows who."""
        words = a.text
        if a.kind == "actor" and not words:                           # a screen is a frame with its words, its picture and its buttons in it
            text = min((t for t in texts if abs(t.x - a.x) <= COLUMN and abs(t.y - a.y) <= COLUMN), key=lambda t: abs(t.x - a.x - 10) + abs(t.y - a.y - 10), default=None)
            words = text.text if text else ""
            self.used |= {text.id} if text else set()
        first, *more = words.split("\n")
        name, sign = named(first) if bare(first) else ("no name", {"placeholder": True})
        if name.startswith("\u2699"):
            name, sign = named(name[1:])
            t = {"placeholder": name, "kind": "processor"} if "placeholder" in sign else {"processor": name, **sign}
            calls = next((l[6:] for l in more if l.startswith("calls ")), None)
            t.update({"calls": calls} if calls else {})
        elif "placeholder" in sign:
            t = {"placeholder": name}
        else:
            own = lane is not None and lane.text == name
            t = {"caller" if own or a.text and a.e.get("textAlign") != "left" else "screen": name, **sign}
            t.update({"fields": [l for l in more if l]} if [l for l in more if l] else {})
        acts = [s for s in self.shapes if s.kind == "action" and a.holds(s, 30)]
        self.used |= {s.id for s in acts}
        t.update({"actions": [s.text for s in in_rows(acts)]} if acts else {})
        picture = next((i for i in self.images if a.holds(i, 30)), None)
        if picture:
            t["image"] = {"src": picture.e.get("src", ""), "w": picture.w, "h": picture.h}
            self.used.add(picture.id)
        if lane is not None:
            self.screens.append((lane, t))
        return t

    def specs(self, texts, shapes, home):
        """Specs stand under their slice, one below the other: a head, then each part with its cards."""
        heads = in_rows(t for t in texts if re.match(r"\*\w+ side\*\n", t.text) and home(t))
        for h in heads:
            end = min([t.y for t in heads if t.y > h.y and abs(t.x - h.x) <= NEAR], default=float("inf"))
            mine = [t for t in texts if h.y < t.y < end and -NEAR <= t.x - h.x <= 80] + [s for s in shapes if h.y < s.cy < end and -COLUMN <= s.cx - h.x <= 264]
            mine.sort(key=lambda e: e.cy)                             # a card can start as high as the word beside it
            sp = {**home(h), "side": h.text[1:].split(" ")[0], "title": " ".join(bare(h.text.split("\n", 1)[1]).split()), "given": [], "when": [], "then": []}
            part = "given"
            for e in mine:
                if e.type == "text" and e.text in ("given", "when", "then"):
                    part = e.text
                elif e.type == "text" and e.text.startswith("refused"):
                    sp["refused"] = e.text[7:].lstrip(": ")
                elif e.type == "shape" and e.text:
                    name, *fields = e.text.split("\n")
                    kind = "placeholder" if "placeholder" in named(name)[1] else e.kind      # up to 0.71.0 its colour said so too
                    sp[part].append({"name": bare(name), **({"kind": kind} if kind != "event" else {}), **({"fields": fields} if fields else {})})
            self.m["specs"].append(sp)
            self.used |= {h.id} | {e.id for e in mine}

    def areas(self):
        """Before 0.29.0 the specs and the findings had an area of their own, each under the name of its slice."""
        for band in self.bands:
            inner = [b for b in self.bands if b is not band and band.holds(b)]
            texts, shapes = ([e for e in group if band.holds(e) and e.id not in self.used] for group in (self.texts, self.shapes))
            if band.text == "Specs" and inner:
                for b in inner:
                    self.specs([t for t in texts if b.holds(t)], [s for s in shapes if b.holds(s)], lambda h, b=b: b.text and {"slice": b.text})
            elif band.text == "Findings":
                heads = sorted((t for t in texts if t.text.startswith("**")), key=lambda t: t.y)
                for s in shapes:
                    over = [bare(t.text) for t in heads if t.y < s.y]
                    if s.kind in FINDINGS and over:
                        self.m["findings"].append({"kind": s.kind, "text": s.text, **({"slice": over[-1]} if over[-1] != self.m["region"] else {})})
                        self.used |= {s.id} | {t.id for t in heads}

    def lanes(self):
        """Whose each lane is. People's stand above the axis, with the system's own; below it, a lane is another system's when no command stores an event there."""
        lanes, gears = self.m["lanes"], [lane.text for lane, t in self.screens if gear_of(t)]
        guests = [lane.text for lane, t in self.screens if "caller" in t and lane.text != t["caller"]]
        system = max(dict.fromkeys(gears or guests), key=(gears or guests).count, default=None)
        for lane, t in self.screens:
            if lane.text not in (system, t.get("caller")):
                t["role"] = lane.text
        if system and system != "System":                             # what layout.py calls it when nobody else does
            lanes["processors"] = system
        roles = {t.get("role") for _, t in self.screens}
        def order(want, blocks):                                      # from top to bottom, though no block has to show them all
            out = []
            for block in blocks:
                for i, l in enumerate(block):
                    if l in want and l not in out:
                        out.insert(next((out.index(x) for x in block[i + 1:] if x in out), len(out)), l)
            return out
        lanes["roles"] = order(roles - {None}, self.upper)
        reached = {n: re.match(r"\s*([0-7])\b", w["status"]) for n, w in self.flows.items()}
        known = any(mo.get("command") for w in self.flows.values() for mo in w["moments"])      # before there are commands, no lane says whose it is
        other = {l for l, flow in self.seen if l not in self.stored and (known or reached[flow] and int(reached[flow][1]) >= 4)}
        self.untold = not known and not other and len({l for l, _ in self.seen}) > 1
        lanes["events"], lanes["external"] = order({l for l, _ in self.seen} - other, self.lower), order(other, self.lower)

    def left(self):
        """What stands on the board and isn't in the model, in words."""
        return [e.text.split("\n")[0] for e in self.shapes + self.texts if e.id not in self.used and e.text and not in_legend(e.text)] + [f"a picture{': ' + e.e['alt'] if e.e.get('alt') else ''}" for e in self.images if e.id not in self.used] + [f"a {e.type}" for e in self.others]


STATUS_OF = {mark: word for word, mark in STATUS.items()}


def read_back(elements, order=()):
    """One region's model from its elements, {id: element}; the texts that found no place in it; and what the drawing doesn't settle, in words."""
    d = Drawing(elements, order)
    m = d.read()
    unsure = [f"lines cross on the way into {', '.join(dict.fromkeys(d.unsure))}; give board/meta too, whose order says which event feeds which view"] if d.unsure else []
    unsure += ["until there are commands, the drawing doesn't say which lanes are other systems': move those to `outside:`, or to `third parties:` when somebody else runs one"] if d.untold else []
    return m, d.left(), unsure
