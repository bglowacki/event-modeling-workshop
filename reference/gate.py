"""The gate: what stands in the way of a changed outline. `model.py save` asks here before it writes anything, and `model.py check` tells it beforehand.

Every name in an outline is a link: a view names the events that feed it, a spec the command it tries, an element its fields, another domain the event it takes in. Together
they are a graph. It is worked out from the text each time and stored nowhere, so it can't fall behind. An edit is let through when

- every line of the file comes through (parse in model.py collects the others, as `slips`),
- every name leads somewhere, and means one thing,
- nothing is gone that the edit doesn't name.

What was so before the edit stops nobody. MODEL.md -> The save gate says how to go on when it stops you; tests/test_gate.py has the careless edits it was made for.
"""
from collections import Counter
from difflib import SequenceMatcher

from model import ACTORS, ELEMENTS, FIELD, MARK, addressed, all_names, bare, count, ends, flow, former, join_list, key_of, kinds_in, links, loose_ends, meant, names_of, nearest, plain, runs_of, says, slices_of, taken_back, uniq, \
    usual_fields, with_name

UNCLEAR = ("Two under one name", "One thing, two names", "One system, two names")      # the rules about a name that leads somewhere, only not to one thing
keys = lambda lines: [k for k in map(key_of, lines) if k]
items = lambda spec: [x for part in ("given", "when", "then") for x in spec.get(part, [])]
elements = lambda mo: [(k, mo[k]) for k in ("command", "view") if mo.get(k)] + [("event", plain(e["name"])) for e in mo.get("events", [])]
actors = lambda mo: [(k, t[k], t) for t in (mo.get("trigger"), mo.get("reader")) if t for k in ACTORS if t.get(k)]


# ---- names that lead nowhere ---------------------------------------------
class Names:
    """Where every name of a model stands. `was`: names an edit changed, {from: to}; those that changed earlier stand in the model."""

    def __init__(self, m, was=None):
        self.m, self.was, self.specs = m, {**{a: bs[0] for a, bs in m.get("formerly", {}).items()}, **(was or {})}, m.get("specs", [])
        self.story = [(w["name"], mo) for w in m["workflows"] for mo in w["moments"]]
        self.first, self.slices = {}, {}                              # name -> {kind: the moment it first stands in}; (workflow, slice) -> its moments
        for i, (wf, mo) in enumerate(self.story):
            self.slices.setdefault((wf, mo.get("slice")), []).append(mo)
            for kind, name in elements(mo):
                self.first.setdefault(name, {}).setdefault(kind, i)
        self.known = {n for _, mo in self.story for n in names_of(mo)} | {plain(x["name"]) for s in self.specs for x in s["then"]}

    def hint(self, name):
        """What this name may be meant to be, as the end of a sentence; empty when nothing here is like it."""
        return f"; it is '{self.was[name]}' now" if name in self.was else meant(name, self.first)


def adrift(m, around=(), before=None, was=None):
    """Every name in an outline that leads nowhere, as (rule, the name, in words). `around`: what the board's other domains go by. After an edit, `before` is the model it started
    from: with it, and with the names it changed (`was`), a place the edit forgot shows, where the old name would otherwise pass for a new one."""
    names = Names(m, was)
    return uniq([*on_the_timeline(names, around), *in_specs(names, before), *in_sources(names, before), *in_the_log(names), *twice(names), *(nearly(names, before) if before else [])])


def on_the_timeline(names, around):
    m, lanes = names.m, names.m["lanes"]
    people, parts = lanes.get("roles", []) + [lanes.get("processors")], [None, m["region"]] + lanes.get("events", []) + lanes.get("external", [])
    systems = uniq(lanes.get("external", []) + lanes.get("roles", []) + list(around))
    for i, (wf, mo) in enumerate(names.story):
        at = f"in slice '{mo['slice']}'" if mo.get("slice") else f"in '{wf}'"
        for e in map(plain, mo.get("fed_by", [])):
            first = names.first.get(e, {}).get("event")
            if e not in names.known:
                yield "Unknown name", e, f"the view '{mo['view']}' is fed by '{e}', which nothing records{names.hint(e)}"
            elif first is None or first > i:
                yield "No source" if first is None else "Implausible order", e, f"the view '{mo['view']}' {at} is fed by '{e}', which " + (f"has no place on the timeline{names.hint(e)}" if first is None else "happens only later")
        for e in mo.get("events", []):
            if e.get("lane") not in parts:
                yield "Unlisted lane", e["lane"], f"'{e['name']}' {at} stands in the lane '{e['lane']}', which no line at the top lists"
        for kind, who, t in actors(mo):
            if t.get("role") and t["role"] not in people:
                yield "Unlisted lane", t["role"], f"'{who}' {at} stands in the lane '{t['role']}', which no line at the top lists"
            first = names.first.get(t.get("reads"), {}).get("view")
            if t.get("reads") and (first is None or first > i):
                yield "No to-do list", t["reads"], f"'{who}' {at} reads '{t['reads']}', which " + (f"is no view here{names.hint(t['reads'])}" if first is None else "comes only later")
            for word, n in (("calls", t.get("calls")), ("is called by", t.get("caller"))):      # a system nobody has named before is fine, unless it is nearly one that somebody has
                if n and n not in systems and meant(n, systems):
                    yield "Unknown name", n, f"'{who if word == 'calls' else mo.get('command') or mo.get('view') or wf}' {at} {word} '{n}'{meant(n, systems)}"
        if mo.get("status") and mo["status"] not in MARK:
            yield "Unknown status", mo["status"], f"'{mo['status']}' {at} is none of planned, in progress and done"


def in_specs(names, before):
    m, declared = names.m, names.m.get("fields", {})
    rows = {FIELD.match(l).group(2) for ls in [*usual_fields(m).values(), *(x.get("fields", []) for s in names.specs for x in items(s))] for l in ls if key_of(l)}      # "s-1: revoked" is a row of a list, not a field
    had = usual_fields(before) if before else {}
    told = {(s["slice"], s["title"], plain(x["name"])): x.get("fields", []) for s in (before or {}).get("specs", []) for x in items(s)}
    for s in names.specs:
        who, asks, tells = f"the spec '{s['title']}'", [plain(x["name"]) for x in s["when"]], [plain(x["name"]) for x in s["then"]]
        for x in s["given"] + s["when"]:
            if plain(x["name"]) not in names.known:
                yield "Unknown name", plain(x["name"]), f"{who} uses '{x['name']}', which nothing records{names.hint(plain(x['name']))}"
        for n in tells if asks else []:                               # an outcome may well stand in its scenario alone, but not under a name that is nearly another's or was one until now
            if n not in names.first and names.hint(n):
                yield "Unknown name", n, f"{who} ends with '{n}', which has no place on the timeline{names.hint(n)}"
        why = apart(s, asks, tells, names)
        if why:
            yield "Spec not tied to one element", s["title"], f"'{s['title']}' in slice '{s['slice']}' {why}"
        for x in items(s):
            n, lines = plain(x["name"]), x.get("fields", [])
            own = keys(declared.get(n, []))
            for l in [l for l in lines if own and key_of(l) and key_of(l) not in own and key_of(l) not in rows]:
                k, value = l.split(":", 1)
                once = [key_of(o) for o in told.get((s["slice"], s["title"], n), []) if key_of(o) and key_of(o) not in keys(lines) and o.split(":", 1)[1] == value]
                if meant(k, own) or once or k in keys(had.get(n, [])):       # any other is a field that this scenario alone tells
                    yield "Unknown field", f"{n}.{k}", f"{who} gives '{n}' a field '{k}', which it doesn't have" + (meant(k, own) or (f"; it was '{once[0]}' until now" if once else ""))


def apart(s, asks, tells, names):
    """Why a spec isn't about the one command or view of its slice, in words. Empty when it is, or when its slice is planned by name alone."""
    mine = [mo for (wf, sl), moments in names.slices.items() if sl == s["slice"] and s.get("workflow", wf) == wf for mo in moments]
    commands, views = ([mo[k] for mo in mine if mo.get(k)] for k in ("command", "view"))
    other = [n for n in asks if n not in commands and n in names.known]
    if not commands and not views:
        return ""
    if asks:
        return f"is about '{other[0]}', which is no command of its slice" if other else f"is about several commands, {join_list(uniq(asks))}" if len(set(asks)) > 1 else ""
    if s.get("refused"):
        return "refuses, but has no `when`"
    if tells and not set(tells) & set(views):
        return f"has no `when`, and '{tells[0]}' is no view of its slice"
    return "" if views else "has no `when`, and its slice has no view"


def in_sources(names, before):
    """`branch: main <- Repository added.default_branch`: where a field comes from, as someone wrote it down. Whatever isn't like a name here is something outside the model."""
    m, usual = names.m, usual_fields(names.m)
    written = [(n, l) for n, ls in m.get("fields", {}).items() for l in ls] + [(plain(x["name"]), l) for s in names.specs for x in items(s) for l in x.get("fields", [])]
    for n, l in uniq((n, l) for n, l in written if key_of(l) and " \u2190 " in l):
        src = l.split(" \u2190 ", 1)[1]
        el, stem = max((e for e in {**names.first, **usual} if src == e or src.startswith(e + ".")), key=len, default=None), src if src in names.was else src.rpartition(".")[0]
        if el and src != el and el in usual and src[len(el) + 1:] not in keys(usual[el]):
            yield "Unknown field", src, f"'{n}.{key_of(l)}' comes from '{src}', a field that '{el}' doesn't have" + (f"; it is '{names.was[src]}' now" if src in names.was else meant(src[len(el) + 1:], keys(usual[el])))
        elif not el and stem and (names.hint(stem) or before and stem in kinds_in(before)):
            yield "Unknown name", stem, f"'{n}.{key_of(l)}' comes from '{src}', which the model doesn't have{names.hint(stem)}"


def in_the_log(names):
    """`- formerly Order taken \u2192 Order accepted`: what something is called now is a name on the board."""
    here = addressed(names.m)
    yield from (("Unknown name", b, f"by the Log, '{a}' is called '{b}' now, and nothing here is{meant(b, here)}") for a, bs in names.m.get("formerly", {}).items() for b in bs if b not in here)


def twice(names):
    """One name for two things: no other line can say which of them it means."""
    for n, kinds in names.first.items():
        if len(kinds) > 1:
            yield "Two under one name", n, f"'{n}' is " + " and ".join(("an " if k == "event" else "a ") + k for k in kinds)
    flows, specs = Counter(w["name"] for w in names.m["workflows"]), Counter((s["title"], s["slice"], s.get("workflow")) for s in names.specs)
    yield from (("Two under one name", n, f"two workflows are called '{n}'") for n, times in flows.items() if times > 1)
    yield from (("Two under one name", n, f"two specs of slice '{sl}' are called '{n}'") for (n, sl, _), times in specs.items() if times > 1)


def nearly(names, before):
    """A new name that is almost one that stands there: most likely the same thing, which comes again. Which of the two is new, only an edit shows. An outside system's event and the
    one we make of it may well be alike: they stand in two lanes."""
    lane = lambda n, i: next((e.get("lane") for e in names.story[i][1].get("events", []) if plain(e["name"]) == n), None)
    there, slices = kinds_in(before), [sl for _, sl in slices_of(before)]
    for n, kinds in names.first.items():
        for kind, i in kinds.items() if n not in there else []:
            like = meant(n, [o for o, at in names.first.items() if kind in at and (o in there or at[kind] < i) and lane(o, at[kind]) == lane(n, i)])
            if like:
                yield "One thing, two names", n, f"the {kind} '{n}'" + (f" in slice '{names.story[i][1]['slice']}'" if names.story[i][1].get("slice") else "") + f" is new{like}"
    now = uniq(sl for _, sl in names.slices if sl)
    for n in [n for n in now if n not in slices]:
        like = meant(n, [o for o in slices if o in now])
        if like:
            yield "One thing, two names", n, f"the slice '{n}' is new{like}"


# ---- what an edit took away ----------------------------------------------
same = lambda a, b: a.lower() == b.lower()
meant_by = lambda remove, kind, name: any(same(name, r) or kind in ("spec", "note") and len(r) > 5 and r.lower() in name.lower() for r in remove)      # a scenario or a note goes by a part of its text too
flows = lambda m, n: [flow(mo) for w in m["workflows"] for mo in w["moments"] if n in names_of(mo)]      # the moments a name stands in, as they read


def renamed(old, new, remove=()):
    """The names an edit only changed, {from: to}: what its Log says, as `rename` writes it down, and one that went and one that came in the same places. And the older model as it
    reads with them. Never one that `--remove` names: that is gone, whatever came in its place."""
    names, had, has = {}, addressed(old), addressed(new)
    for a, b in [(a, b) for a, bs in new.get("formerly", {}).items() for b in bs if b not in old.get("formerly", {}).get(a, [])]:
        if a in had and a not in {*has, *names} and b in has and b not in had and not meant_by(remove, "", a):
            names[a], old = b, with_name(old, a, b)[0]
    kinds = kinds_in(old), kinds_in(new)
    for a in [n for n in kinds[0] if n not in kinds[1] and not meant_by(remove, "", n)]:
        for b in [n for n in kinds[1] if n not in kinds[0] and kinds[1][n] == kinds[0][a]]:
            as_new = with_name(old, a, b, kinds[0][a])[0]
            if flows(as_new, b) == flows(new, b):
                names[a], old = b, as_new
                break
    return names, old


def things(m):
    """What a model holds, piece by piece, as (kind, name, where it stands). What holds others comes before them."""
    out = []
    for w in m["workflows"]:
        out += [("workflow", w["name"], "")] + [(k, f"{k} of {w['name']}", w["name"]) for k in ("purpose", "status", "summary") if w.get(k)]
    runs = [(name or w["name"], moments) for w, name, _, moments in runs_of(m)]
    out += [("slice", name, w["name"]) for w, name, _, _ in runs_of(m) if name]
    out += [(kind, name, at) for at, moments in runs for mo in moments for kind, name in [*elements(mo), *(a[:2] for a in actors(mo))]]
    out += [("image", t["image"]["src"], who) for _, moments in runs for mo in moments for _, who, t in actors(mo) if t.get("image")]
    out += [("spec", s["title"], s["slice"]) for s in m.get("specs", [])] + [("note", f["text"], f.get("on") or f.get("slice") or "") for f in m.get("findings", [])]
    return out + [("field", name, n) for name, n, _ in own_fields(m)]


def own_fields(m):
    """The fields that stand beside their elements, each as (`Order placed.address`, its element, its example)."""
    return [(f"{n}.{key_of(l)}", n, l.partition(": ")[2]) if key_of(l) else (f"{n}: {l}", n, l) for n, ls in m.get("fields", {}).items() for l in ls]


def holds(m, kind, name):
    """What stands in a workflow or a slice, by name."""
    moments = [mo for w in m["workflows"] for mo in w["moments"] if (w["name"] if kind == "workflow" else mo.get("slice")) == name]
    return {n for mo in moments for n in names_of(mo)} | {mo["slice"] for mo in moments if kind == "workflow" and mo.get("slice")} | {s["title"] for s in m.get("specs", []) if kind == "slice" and s["slice"] == name}


alike = lambda a, b: SequenceMatcher(None, a, b).ratio()
kin = lambda kind: "actor" if kind in ACTORS else kind


def stands_for(old, t, new, c):
    """Whether a thing that came is the one that went, under another name. Where there is one of its kind, as a slice's command or its screen, it is; of scenarios, notes and fields there are
    many, so one of them has to say the same as before or go by nearly the same name."""
    kind, name = t[0], lambda x: x[1][len(x[2]) + 1:] if x[0] == "field" else x[1]
    if kind in ("workflow", "slice"):                                 # it still holds most of what it held; one that is planned by name alone has only its name
        had, has = holds(old, *t[:2]), holds(new, *c[:2])
        if had:
            return 2 * len(had & has) >= len(had)
    elif kind == "spec":
        told = lambda m, x: next([s.get(k) for k in ("given", "when", "then", "refused")] for s in m["specs"] if (s["title"], s["slice"]) == x[1:3])
        if told(old, t) == told(new, c):
            return True
    elif kind == "field":
        example = lambda m, x: next(e for name, n, e in own_fields(m) if (name, n) == x[1:3])
        if example(old, t) == example(new, c):
            return True
    elif kind != "note":
        return True
    return alike(name(t), name(c)) > .5


def less(a, b):
    """The things of a that b lacks. Each is looked for in its own place first, then anywhere: what only moved is no loss."""
    same, left, away, out = Counter(b), Counter(t[:2] for t in b), [], []
    for t in a:
        if same[t]:
            same[t] -= 1
            left[t[:2]] -= 1
        else:
            away.append(t)
    for t in away:
        if left[t[:2]] > 0:
            left[t[:2]] -= 1
        else:
            out.append(t)
    return out


PLACES = ("workflow", "slice")                                        # a slice, its processor and a workflow may well have one name, so what stands in them is looked for by kind too
within = lambda kind: ("workflow",) if kind in ("slice", "purpose", "status", "summary") else ("card",) if kind in ("field", "image") else ("card", "slice") if kind == "note" else ("slice", "workflow")


def in_its_place(old, new, remove=()):
    """What an edit took away, and what of it something of its kind came in the place of, as [(what went, what came)]: that is a change, no loss, unless `remove` names it. And, for
    any of them, what the place it stood in is called now."""
    a, b, now, pairs = things(old), things(new), {}, []
    lost, came, home = less(a, b), less(b, a), lambda t: next((now[k, t[2]] for k in within(t[0]) if (k, t[2]) in now), t[2])
    for t in [t for t in lost if not meant_by(remove, *t[:2])]:
        like = [c for c in came if kin(c[0]) == kin(t[0]) and c[2] == home(t) and stands_for(old, t, new, c)]
        if like:
            c = max(like, key=lambda c: alike(t[1], c[1]))
            lost.remove(t)
            came.remove(c)
            now[t[0] if t[0] in PLACES else "card", t[1]] = c[1]
            pairs.append((t, c))
    return lost, pairs, home


def other_names(old, new, remove=()):
    """What has another name on the board since an edit, as [(kind, from, to)]: first what is the same thing by all signs, then what may as well be another thing in its place."""
    names, before = renamed(old, new, remove)
    return told_apart(names, before, new, in_its_place(before, new, remove)[1])


def told_apart(names, before, new, pairs):
    """The same from what `renamed` and `in_its_place` found. A link to the old name is to lead to the new one, so a doubt counts: better that it says the thing is gone than that it
    leads to another."""
    sure, unsure, still = [("", a, b) for a, b in names.items()], [], {(kin(kind), n) for kind, n, _ in things(new)}
    sure += [("domain", before["region"], new["region"])] if before["region"] != new["region"] else []
    fields, reads = lambda m, n: keys(m.get("fields", {}).get(n, [])), lambda m, n: [f.replace("??? ", "") for f in flows(m, n)]      # a ??? that has got its name is the same card
    for (kind, a, _), (other, b, _) in pairs:
        if kind in ("workflow", "slice", "spec", *ELEMENTS, *ACTORS) and (kin(kind), a) not in still:
            one = kind in ("workflow", "slice", "spec") or (kind == other or "placeholder" in (kind, other)) and (
                alike(bare(a), bare(b)) > .5 or fields(before, a) and fields(before, a) == fields(new, b) or reads(with_name(before, a, b, kind)[0], b) == reads(new, b))
            (sure if one else unsure).append((kind, a, b))
    return uniq(sure), uniq(unsure)


def gone(old, new, names, remove=()):
    """What an edit took away, as [[kind, name, where, what went with it]], and what came in the place of something of its kind: as {old name: new name}, and as in_its_place has it.
    Neither is an event lost that its slice's scenarios still tell: an alternative outcome belongs there and not on the timeline (BOARD.md -> Blueprint). `old` and `names` are what
    `renamed` gives."""
    b, (lost, pairs, home) = things(new), in_its_place(old, new, remove)
    now = {t[1]: c[1] for t, c in pairs if t[1] not in all_names(new)}       # else only one of its places changed
    outcomes = {(plain(x["name"]), s["slice"]) for s in new.get("specs", []) if s["when"] for x in s["then"]}
    fields = {f"{n}.{k}" for n, ls in usual_fields({**new, "fields": {}}).items() for k in keys(ls)}
    lost = [t for t in lost if not (t[0] == "event" and (t[1], home(t)) in outcomes or t[0] == "field" and t[1] in fields)]
    fed, still = links(old)[1], {names.get(e, e) for e in links(new)[1]}
    lost += [("arrow", f"{e} \u21d2 {views[0][0]}", views[0][0]) for e, views in fed.items() if e not in still and kinds_in(new).get(e) == "event"]      # nothing reads the event any more
    lost = [t for t in lost if t[0] != "slice" or t[1] not in [x[1] for x in b if x[0] == "slice"] or any(x[2] == t[1] for x in lost)]      # a slice that comes again may stand beside itself now
    out = []
    for t in lost:
        host = next((h for h in out if t[2] and t[2] in [h[1]] + [x[1] for x in h[3]]), None)
        if host:
            host[3].append(t)
        elif list(t) not in [h[:3] for h in out]:
            out.append([*t, []])
    return out, now, pairs


# ---- the gate ------------------------------------------------------------
def left_behind(old, new, board):
    """The names this domain or a part of it went by until an edit, each with the domains that still call it so."""
    names = [n for n in ends(old)["names"] if n not in ends(new)["names"]] if old else []
    return [(n, users) for n in names if (users := [e["region"] for e in board if e["model"] is not new and n in {x[1] for x in e["crosses"]}])]


def opened(old, new, board, slices):
    """The ends without a match that are open since an edit, as ([the names they go by], in words). `slices`: those it gave another name, {from: to}."""
    me, name = lambda region: new["region"] if region == old["region"] else region, lambda what: plain(what.replace("\u2699 ", "", 1))
    between = lambda x: (x["rule"], me(x.get("from")), me(x.get("to")))
    key = lambda x: (*between(x), name(x["what"]) if "what" in x else tuple(sorted(x["names"])))
    before, after, left = loose_ends([ends(old) if e["model"] is new else e for e in board]), loose_ends(board), left_behind(old, new, board)
    known, still = set(map(key, before)), set(map(key, after))
    closed = [(*between(x), slices.get(x.get("slice"), x.get("slice"))) for x in before if key(x) not in still]
    out, off = [([n], f"'{n}' is no name here any more, but {join_list(who)} still {'use' if len(who) > 1 else 'uses'} it: `outside:`, `calls` or `caller`") for n, who in left], {e for _, who in left for e in who}
    for x in after:
        at = (*between(x), x.get("slice"))
        if at in closed and key(x) not in known:                      # the end that was open there, under another name
            closed.remove(at)
        elif key(x) not in known and not off & {x.get("from"), x.get("to")}:      # who doesn't know our new name can match nothing of ours: said once above
            out.append(([name(x["what"])] if "what" in x else list(x["names"]), says(x) + nearest(x, board)))
    return out


def called(t):
    """A thing that is gone, in words, with what went with it."""
    kind, name, where, inside = t
    if kind == "count":
        return name
    said = f"the {name}" if kind in ("purpose", "status", "summary") else f"{kind} '{name}'"
    said += f" on '{where}'" if where and kind == "note" else f" in '{where}'" if where and kind in ("slice", "spec", *ELEMENTS, *ACTORS) else ""
    return said + (", with " + ", ".join(count(n, k) for k, n in Counter(x[0] for x in inside).items()) if inside else "")


def gate(new, slips, board, old=None, remove=(), leave=(), missed=()):
    """What stands in the way of a save, in words; empty when nothing does. `old` is the model before the edit, none for a new domain. `remove` names what is meant to go, `leave`
    what is to stay so for now. `missed`: what is known to be gone though nobody has the model from before (model.gone_since)."""
    if [e["region"] for e in board].count(new["region"]) > 1:
        return f"The board has a domain '{new['region']}' already, in another file. Is this the outline that belongs here?"
    around, taken, now_called = {n for e in board if e["model"] is not new for n in e["names"]}, taken_back(old or {}, new, remove), new.get("formerly", {})
    if old:
        names, before = renamed(old, new, remove)
        lost, now, pairs = gone(before, new, names, remove)
        now_called = former(new, [t[1:] for t in told_apart(names, before, new, pairs)[0]], old, taken)      # as the save will write them
        was = {**{a: b for a, b in now.items() if b not in Names(before).known}, **names}
        slices = {**{a: b for a, b in names.items() if a not in [n for _, n in slices_of(new)]}, **{t[1]: c[1] for t, c in pairs if t[0] == "slice"}}
        there, loose = Counter((rule, n) for rule, n, _ in adrift(before, around)), opened(old, new, board, slices)
    else:
        lost, before, was, there, loose = list(missed), None, {}, Counter(), []
    for rule, n, said in adrift({**new, "formerly": now_called}, around, before, was):
        if there[rule, n]:
            there[rule, n] -= 1
        else:
            loose.append(([n], f"{rule}: {said}"))

    idle, going = [], []
    for r in remove:                                                  # a thing by its name; a scenario or a note also by a part of its text that no other has
        hit = [t for t in lost if same(t[1], r)] or [t for t in lost if meant_by([r], *t[:2])]
        if len(hit) == 1 or hit and same(hit[0][1], r):
            going += hit
        elif r.lower() not in [n.lower() for n in taken]:
            idle.append(f'--remove "{r}": ' + (f"{len(hit)} things have that in them; name each" if hit else "it went with something else; name that" if any(same(r, x[1]) for t in lost for x in t[3]) else "nothing of that name is gone"))
    idle += [f'--open "{o}": nothing is open under that name' for o in leave if not any(same(o, n) for ns, _ in loose for n in ns)]
    loose, lost = [x for x in loose if not any(same(o, n) for o in leave for n in x[0])], [t for t in lost if t not in going]
    vague, out = [said for _, said in loose if said.startswith(UNCLEAR)], []
    for title, lines in ((f"{count(len(slips), 'line')} of the file wouldn't come through:", [f"line {n}: {why}" for n, why in sorted(slips)]),
                         (f"{count(len(loose) - len(vague), 'name')} leading nowhere:", [said for _, said in loose if said not in vague]), (f"{count(len(vague), 'name')} not clear:", vague),
                         (f"{count(len(lost), 'thing')} gone, and the edit doesn't say so:", [called(t) for t in lost]), ("Named for nothing:", idle)):
        out += [title] + [f"- {l}" for l in lines] if lines else []
    said = ['`--remove "<name>"` for each thing that is to go'] * bool(lost) + [f'`--open "<name>"` for a name that is to stay so for now ({join_list(uniq(ns[0] for ns, _ in loose))})'] * bool(loose)
    return "\n".join(out + ["", "Put that right, here or in the outline at the other end, and save again." + (f" What was meant, name: {', and '.join(said)}." if said else "")]) if out else ""
