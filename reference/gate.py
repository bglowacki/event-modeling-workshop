"""The gate: what stands in the way of a changed outline. `model.py save` asks here before it writes anything, and `model.py check` tells it beforehand.

Every name in an outline is a link: a view names the events that feed it, a spec the command it tries, an element its fields, another domain the event it takes in. Together
they are a graph. It is worked out from the text each time and stored nowhere, so it can't fall behind. An edit is let through when

- every line of the file comes through (parse in model.py collects the others, as `slips`),
- every name leads somewhere, and means one thing,
- every slice it brings holds what its pattern needs, once its workflow has come to that step (layout.py has the rules, as `breaks`),
- nothing is gone that the edit doesn't name.

What was so before the edit stops nobody. GATE.md -> The save gate says how to go on when it stops you; tests/test_gate.py has the careless edits it was made for.
"""
import json
import re
from collections import Counter
from difflib import SequenceMatcher

from layout import Region, kept, only_shown, step_of
from model import ACTORS, AS, ELEMENTS, FIELD, MARK, Trail, addressed, all_names, bare, count, ends, flow, former, homes, join_list, key_of, kind_of, kinds_in, links, loose_ends, meant, names_of, nearest, plain, runs_of, says, slices_of, taken_back, third_parties, uniq, unsigned, \
    usual_fields, with_name, words_of, Writer

UNCLEAR = ("Two under one name", "One thing, two names", "One system, two names", "Unclear name", "Silent placeholder", "Unnamed, not built")      # the rules about a name that leads somewhere, only not to one thing
keys = lambda lines: [k for k in map(key_of, lines) if k]
items = lambda spec: [x for part in ("given", "when", "then") for x in spec.get(part, [])]
in_quotes = lambda names: ", ".join(f"'{n}'" for n in names)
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
    return uniq([*on_the_timeline(names, around), *in_specs(names, before), *in_sources(names, before), *in_the_log(names), *twice(names), *no_name(names), *unfounded(m, before), *(nearly(names, before) if before else [])])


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
                ticks = first is not None and (names.story[first][1].get("trigger") or {}).get("reads") == mo["view"]
                yield "No source" if first is None else "Implausible order", e, f"the view '{mo['view']}' {at} is fed by '{e}', which " + (
                    f"has no place on the timeline{names.hint(e)}" if first is None else "happens only later" + (f". It takes the row off the list, so it belongs in a spec of the list (`given {e}`, `then {mo['view']} {{only none}}`) and not in `from`" if ticks else ""))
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
    """`fee: 40 € <- Zone opened.yearly_fee`: where a field comes from, as someone wrote it down. Whatever isn't like a name here is something outside the model."""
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


KINDS = {"journey": "a journey isn't written: the page follows the arrows. This makes a slice", "workflow": "`##` makes a workflow, without the word", "chapter": "`##` makes a workflow, without the word",
         "slice": "`###` makes a slice, without the word", "spec": "a spec is a line under its slice, `- spec <title>`, and no heading", "scenario": "a spec is a line under its slice, `- spec <title>`, and no heading"}


def no_name(names):
    """What stands where a name belongs and says something else: a kind before it, or an arrow in it."""
    for n in uniq([w["name"] for w in names.m["workflows"]] + [sl for _, sl in names.slices if sl]):
        kind = re.match(rf"({'|'.join(KINDS)})\s*:", n, re.I)
        if kind:
            yield "Unclear name", n, f"'{n}': {KINDS[kind[1].lower()]}"
    for n in names.first:
        if re.search(r"(?<=\s)[-=]+>(?=\s)", n):
            yield "Unclear name", n, f"'{n}': an arrow isn't written. It follows from what stands under what, and from `from <event>` and `reads <view>`"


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
    told = [(a, b) for a, bs in new.get("formerly", {}).items() for b in bs if b not in old.get("formerly", {}).get(a, []) and not meant_by(remove, "", a)]
    fits = lambda a, b: a in had and a not in names and (a not in has or a in [y for x, y in told if x != a]) and b in has and b not in had
    while step := next((t for t in told if fits(*t)), None):          # whichever is free by now: a name that one thing gave up may be another's in the same edit
        names[step[0]], old = step[1], with_name(old, *step)
        had = addressed(old)
    kinds = kinds_in(old), kinds_in(new)
    for a in [n for n in kinds[0] if n not in kinds[1] and not meant_by(remove, "", n)]:
        for b in [n for n in kinds[1] if n not in kinds[0] and kinds[1][n] == kinds[0][a]]:
            as_new = with_name(old, a, b, kinds[0][a])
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
    was, is_ = ({(s["title"], s["slice"]): w.spec(s)[1:] for s in m.get("specs", [])} for m in (old, new) for w in [Writer(m)])
    word_for_word = lambda t, c: t[0] == "spec" and was[t[1:]] == is_[c[1:]]      # when one scenario became two, this tells which of them it was
    lost, came, home = less(a, b), less(b, a), lambda t: next((now[k, t[2]] for k in within(t[0]) if (k, t[2]) in now), t[2])
    said = lambda t, c: c[1] in new.get("formerly", {}).get(t[1], []) and c[1] not in old.get("formerly", {}).get(t[1], [])      # the Log of this edit says so (`rename`)
    for t in [t for t in lost if not meant_by(remove, *t[:2])]:
        like = [c for c in came if kin(c[0]) == kin(t[0]) and c[2] == home(t) and (said(t, c) or word_for_word(t, c) or stands_for(old, t, new, c))]
        if like:
            c = max(like, key=lambda c: (said(t, c), word_for_word(t, c), alike(t[1], c[1])))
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
    fields, reads = lambda m, n: keys(m.get("fields", {}).get(n, [])), lambda m, n: [unsigned(f) for f in flows(m, n)]      # a ??? that has got its name is the same card
    for (kind, a, _), (other, b, _) in pairs:
        if kind in ("workflow", "slice", "spec", *ELEMENTS, *ACTORS) and (kin(kind), a) not in still:
            one = kind in ("workflow", "slice", "spec") or (kind == other or "placeholder" in (kind, other)) and (
                alike(bare(a), bare(b)) > .5 or fields(before, a) and fields(before, a) == fields(new, b) or reads(with_name(before, a, b, kind), b) == reads(new, b))
            (sure if one else unsure).append((kind, a, b))
    return uniq(sure), uniq(unsure)


def gone(old, new, names, remove=()):
    """What an edit took away, as [[kind, name, where, what went with it]], and what came in the place of something of its kind: as {old name: new name}, and as in_its_place has it.
    Neither is an event lost that its slice's scenarios still tell: an alternative outcome belongs there and not on the timeline (BOARD.md -> Scenarios). `old` and `names` are what
    `renamed` gives."""
    b, (lost, pairs, home) = things(new), in_its_place(old, new, remove)
    now = {t[1]: c[1] for t, c in pairs if t[1] not in all_names(new)}       # else only one of its places changed
    outcomes = {(plain(x["name"]), s["slice"]) for s in new.get("specs", []) if s["when"] for x in s["then"]}
    fields = {f"{n}.{k}" for n, ls in usual_fields({**new, "fields": {}}).items() for k in keys(ls)}
    lost = [t for t in lost if not (t[0] == "event" and (t[1], home(t)) in outcomes or t[0] == "field" and t[1] in fields)]
    fed, still = links(old)[1], {n for e in links(new)[1] for n in (e, names.get(e, e))}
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


# ---- what a slice holds --------------------------------------------------
def drawn(m, third=None):
    return Region(json.loads(json.dumps(m)), third=third).build()


def breaks(m, before=False, third=None):
    """The rules of the method that a model breaks, each as (by what one tells it from those of another version of the model, [the names in it], in words). `before`: as untraced has it.
    `third`: the systems that somebody else runs, as the board says now. An edit that only says so of one brings no mistake, so a model from before it is asked with the same."""
    out = [((rule, *names), names, f"{rule}: {said}") for rule, names, said in drawn(m, third).breaks]
    return out + [(("Untraced field", f"{v}.{k}"), [f"{v}.{k}", k, v], f"Untraced field: nothing that feeds the view '{v}' has the value of '{k}'. Write where it comes from: `{line} \u2190 <event>.<field>`, "
                   f"`\u2190 <how it is worked out>`, or `\u2190 ?` with a question") for v, k, line in untraced(m, before)]


def unfounded(m, before=None):
    """The signs before a name that nothing bears out, as the rules have it: `???` where nobody asks what it is, and `~`, which says that the code does it, where nothing with it is built. What was built `before`
    and is planned again hasn't got its sign from this edit."""
    asked = {f.get("on") or f.get("slice") for f in m.get("findings", []) if f.get("kind") == "question"}
    open_, ahead, built = {}, {}, {name for w in (before or {}).get("workflows", []) for mo in w["moments"] for name, sign in signs_in(mo) if sign == "unnamed"}
    for w, sl, status, moments in runs_of(m):
        at, status = sl or w["name"], next((v["status"] for k, v in slices_of(m).items() if k == (w["name"], sl)), status)
        for name, sign in [x for mo in moments for x in signs_in(mo)]:
            if sign == "placeholder" and not name.endswith("?") and not {name, sl} & asked:      # a name can be the question itself
                open_[name] = at
            elif sign == "unnamed" and status == "planned":
                ahead.setdefault(name, at)
            elif sign == "unnamed":
                built.add(name)
    return [("Silent placeholder", n, f"'{n}' in '{sl}' is `???`, and nothing asks what it is. Put the question under it (`? ...`), or take the `???` off when that is known") for n, sl in open_.items()] + \
           [("Unnamed, not built", n, f"'{n}' in '{sl}' is `~`, which says that the code does it without a name for it, and the slice is planned. Take the `~` off") for n, sl in ahead.items() if n not in built]


def signs_in(mo):
    """What stands in a moment with a sign before its name, as (name, "placeholder" or "unnamed")."""
    of = lambda x, name: [(name, k) for k in ("placeholder", "unnamed") if x.get(k)]
    return [hit for x, name in [(mo, mo.get("command") or mo.get("view")), *((e, plain(e["name"])) for e in mo.get("events", [])), *((t, name) for _, name, t in actors(mo))] if name for hit in of(x, name)]


def untraced(m, before=False):
    """The fields of views that no example shows the source of and nobody wrote one down for, as (view, field, its line). Whether a value is worked out from others only a person can say.
    A view that is fed by a name that leads nowhere has that to put right first. Then what its fields lacked all along may show: so `before` an edit, those count as well."""
    there, late = {plain(e["name"]) for w in m["workflows"] for mo in w["moments"] for e in mo.get("events", [])}, {}
    for w in m["workflows"]:
        for mo in w["moments"]:
            if mo.get("view") and step_of(w) >= 5:
                late.setdefault(mo["view"], []).extend(plain(e) in there for e in mo.get("fed_by", []))
    t, guess = Trail(m), ("worked out from ", "? ") if before else "worked out from "
    return [(v, k, f"{k}: {t.usual[v][k]}") for (v, k), src in t.source.items() if late.get(v) and (before or all(late[v])) and k in t.usual.get(v, {}) and src and all(x.startswith(guess) for x in src)]


SAME = {w: one for one, many in (("state", "status"), ("amount", "sum total"), ("address", "street city postcode")) for w in many.split()}      # a screen's word for what a field calls otherwise


def spoken(name):
    """The words of a field's name, whatever its spelling: `line items`, `lineItems` and `line_items` have the same two."""
    apart = "".join(" " * (c.isupper() and not before.isupper()) + c for before, c in zip(" " + name, name))
    return {re.sub(r"(?<=..)(ie)?s$", lambda g: "y" * bool(g[1]), SAME.get(w, w)) for w in re.findall(r"[^\W_]+", apart.lower())}


def on_screens(m):
    """Every field that a screen shows or asks for, as (the screen, its slice, the field, the `Element.field` it is like, the elements there that have no fields yet). It is like one
    when all the words of one are in the other: `id` and `restaurantId`. By the method, what a screen shows comes from a view, and what somebody types in goes into the command. So it
    is compared with the command it sends there or the view it stands under, and with every view that the same screen reads elsewhere here. The fourth is empty when it is like none of
    their fields, and None when none of them has any, so that nobody can tell."""
    usual, reads, out = {n: keys(ls) for n, ls in usual_fields(m).items()}, {}, []
    there = [(mo, mo.get("slice") or w["name"], t, name) for w in m["workflows"] for mo in w["moments"] for _, name, t in actors(mo) if kind_of(t) == "screen"]
    for mo, _, _, name in there:
        reads.setdefault(name, []).extend(filter(None, [mo.get("view")]))
    for mo, at, t, name in there:
        near = uniq(filter(None, [mo.get("command"), mo.get("view"), *reads[name]]))
        known = [(f"{el}.{k}", spoken(k)) for el in near for k in usual.get(el, [])]
        for f in t.get("fields", []):
            said = spoken(f.partition(": ")[0])
            like = sorted((len(said ^ has), i, field) for i, (field, has) in enumerate(known) if said and (said <= has or has <= said))
            out.append((name, at, f, like[0][2] if like else "" if known else None, tuple(el for el in near if not usual.get(el))))
    return uniq(out)


unlike = lambda m: [x[:3] for x in on_screens(m) if x[3] == ""]       # the fields of screens that nothing there seems to have


def does(m):
    """What each slice does, by the look of it: what stands in it and how many fields that has, and what its scenarios are about. Words don't count. A step whose screen, button or reason is told
    otherwise does what it did, and so does one whose event got another name (`renamed` has put that right before)."""
    out = {}
    for _, mo in Names(m).story:
        who = [(kind_of(t), t.get("role"), t.get("reads"), t.get("calls"), len(t.get("fields", [])), len(t.get("actions", []))) for _, _, t in actors(mo)]
        out.setdefault(mo.get("slice"), []).append(([(k, n, len(keys(m.get("fields", {}).get(n, [])))) for k, n in elements(mo)], sorted(map(plain, mo.get("fed_by", []))), who))
    for s in m.get("specs", []):
        out.setdefault(s["slice"], []).append(([[plain(x["name"]) for x in s[part]] for part in ("given", "when", "then")], bool(s.get("refused"))))
    return {sl: sorted(map(repr, held)) for sl, held in out.items()}


def at_odds(m):
    """Scenarios that say otherwise than the arrows, each as (what kind, its title, in words, the event, who stores that): given an event that never reaches the view they are about, or
    ending with one that only another command stores. The names are all right, so no other rule sees it."""
    moments, feeds, stores, off, first, last, out = [mo for w in m["workflows"] for mo in w["moments"]], {}, {}, {}, {}, {}, []
    for i, mo in enumerate(moments):
        events = {plain(e["name"]) for e in mo.get("events", [])}
        first.update((e, i) for e in events if e not in first)
        if mo.get("view"):
            feeds.setdefault(mo["view"], set()).update(map(plain, mo.get("fed_by", [])))
            last[mo["view"]] = i
        if mo.get("command"):
            stores.setdefault(mo["command"], set()).update(events)
            off.setdefault((mo.get("trigger") or {}).get("reads"), set()).update(events)      # what a to-do list's own command stores takes the row off again
    for s in m.get("specs", []):
        given, when, then = ([plain(x["name"]) for x in s[part]] for part in ("given", "when", "then"))
        for v in [] if when else [v for v in then if v in feeds] or uniq(mo["view"] for mo in moments if not then and mo.get("view") and mo.get("slice") == s["slice"]):
            out += [("given", s["title"], f"'{s['title']}' is given '{e}', and no arrow leads from there to '{v}'", e, []) for e in given
                    if e in first and e not in feeds[v] and not (v in off and (e in off[v] or first[e] > last[v]))]
        for e in then if when and when[0] in stores else []:
            others = [c for c, es in stores.items() if e in es]
            out += [("then", s["title"], f"'{s['title']}' ends with '{e}', and on the timeline only {in_quotes(others)} stores that", e, others)] if others and when[0] not in others else []
    return out


def ways(m):
    """How the automations of a model are drawn, as {True: the slices that hold the to-do list and its command, False: those whose list has a slice of its own}. The method has both (PATTERNS.md ->
    Slices). One whose list a screen or another automation reads as well doesn't count: that list has to stand alone."""
    moments, reads, out = [mo for w in m["workflows"] if step_of(w) >= 5 for mo in w["moments"]], links(m)[2], {True: [], False: []}
    for mo in moments:
        v = mo.get("command") and (mo.get("trigger") or {}).get("reads")
        at = {x.get("slice") for x in moments if v and x.get("view") == v}
        if at and mo.get("slice") and len(set(reads.get(v, []))) == 1 and mo["slice"] not in out[mo["slice"] in at]:
            out[mo["slice"] in at].append(mo["slice"])
    return out


def rests(m, third):
    """The rules of a model that rest on an event of another domain of ours, as {that domain: [(the scenario, the event)]}. A third party's event is none of these: that takes a translation (layout.py)."""
    external, home, out = set(m["lanes"].get("external", [])) - set(third), {}, {}
    for w in m["workflows"]:
        for mo in w["moments"]:
            for e in mo.get("events", []):
                home.setdefault(plain(e["name"]), []).append(e["lane"])
    for s in m.get("specs", []):
        for n in uniq(plain(x["name"]) for x in s["given"]) if s["when"] else []:
            if home.get(n) and set(home[n]) <= external:              # an event of ours may well be called like theirs
                out.setdefault(home[n][0], []).append((s["title"], n))
    return out


def taken_out(before, new):
    """What an edit took out of things that are still there, or put something else for, in words. `before` has the names of now; what is gone altogether, the edit has named."""
    here, out, less = all_names(new), [], lambda a, b: list((Counter(a) - Counter(b)).elements())
    def lost(what, how, gone, came):
        return [f"{what} {how} {', '.join(gone)}" + (f", but {', '.join(came)}" if came else "")] if gone else []
    specs = [{(s["slice"], s["title"]): s for s in m.get("specs", [])} for m in (before, new)]
    end = lambda s: "a refusal" if s.get("refused") else "nothing" if not s["then"] else in_quotes(plain(x["name"]) for x in s["then"])
    for k, s in specs[1].items():
        was = specs[0].get(k, s)
        for part, how in (("given", "is no longer given"), ("when", "no longer tries")):
            a, b = ([plain(x["name"]) for x in x_[part]] for x_ in (was, s))
            out += lost(f"'{k[1]}'", how, [in_quotes([n]) for n in less(a, b) if n in here], [in_quotes([n]) for n in less(b, a)])
        if end(was) != end(s) and (not was["then"] or less([plain(x["name"]) for x in was["then"]], [plain(x["name"]) for x in s["then"]])):
            out.append(f"'{k[1]}' ends with {end(s)}, and did with {end(was)}")
    seen = [{}, {}]                                                   # {(slice, element, screen): the places it stands in}: a slice can come several times
    for m, places in zip((before, new), seen):
        for w, mo, t in ((w, mo, t) for w in m["workflows"] for mo in w["moments"] for k, _, t in actors(mo) if k == "screen"):
            places.setdefault((mo.get("slice") or w["name"], mo.get("command") or mo.get("view"), t["screen"]), []).append(t)
    on = lambda t: [*t.get("fields", []), *(f"[{a}]" for a in t.get("actions", []))]
    for (at, el, name), places in seen[1].items():
        for was, t in zip(seen[0].get((at, el, name), []), places) if len(seen[0].get((at, el, name), [])) == len(places) else []:
            out += lost(f"the screen '{name}' in '{at}'", "no longer has", less(on(was), on(t)), less(on(t), on(was)))
            out += [f"the screen '{name}' in '{at}' is for {t.get('role') or 'nobody'}, and was for {was['role']}"] if was.get("role") and was["role"] != t.get("role") else []
    fed = [uniq((mo["view"], mo.get("slice") or w["name"], plain(e)) for w in m["workflows"] for mo in w["moments"] if mo.get("view") for e in mo.get("fed_by", [])) for m in (before, new)]
    stands = {(mo["view"], mo.get("slice") or w["name"]) for w in new["workflows"] for mo in w["moments"] if mo.get("view")}
    return uniq(out) + [f"'{v}' in '{at}' no longer takes in '{e}'" for v, at, e in fed[0] if (v, at, e) not in fed[1] and (v, at) in stands and e in here]


def to_settle(old, new, board=(), remove=()):
    """What an edit leaves to look at, in words: nothing that has to be wrong, so it stops nobody. `old` is the model before the edit, none for a new domain."""
    return [said for lines in leaves(old, new, board, remove).values() for said in lines]


def to_look_into(m, board, region):
    """The same for a whole outline, as if it had just come, after what layout.py observes in it (`region`). What both know is said once, and what `fields` lists is left to that."""
    twice = [f"Event '{e}' is stored by several commands: " for kind, _, _, e, by in at_odds(m) if kind == "then" and len(by) == 1]      # only by such a scenario, which is named itself
    return [o for o in region.observations if not o.startswith(tuple(twice))] + \
        [said for what, lines in leaves(None, m, board, told=region.told).items() if what not in ("starts inside", "on a screen") for said in lines]


def leaves(old, new, board=(), remove=(), told=()):
    """What an edit leaves to look at, as {what it is about: [in words]}. `told`: the names of what was called without a spec, or read by nothing, already."""
    before = renamed(old, new, remove)[1] if old else {"workflows": [], "lanes": {}}
    for key, as_ in (("roles", "person"), ("external", "system")):    # under another name, a person or a system still does what it did
        was_, is_ = (x["lanes"].get(key, []) for x in (before, new))
        for a, b in [(a, b) for a, b in zip(was_, is_) if len(was_) == len(is_) and a not in is_ and b not in was_]:
            before = with_name(before, a, b, AS[as_])
    moments, had = [(w, mo) for w in new["workflows"] for mo in w["moments"]], kinds_in(before)
    ours = {plain(e["name"]) for _, mo in moments for e in mo.get("events", []) if e["lane"] not in new["lanes"].get("external", [])}
    status = lambda m: {sl: uniq(mo.get("status") for w in m["workflows"] for mo in w["moments"] if mo.get("slice") == sl and mo.get("status")) for _, sl in slices_of(m) if sl}
    was, now, act, out = status(before), status(new), (does(before), does(new)), {}
    done = [sl for sl, st in now.items() if "done" in st and "done" in was.get(sl, []) and act[0][sl] != act[1][sl]]
    out["still done"] = [f"Does something else now, and still done: {join_list(done)}. Where the code doesn't have that yet, `[planned]` is right, at every place of the slice (`mark`)"] if done else []
    mixed = [sl for sl, st in now.items() if len(st) > 1 and len(was.get(sl, [])) < 2]
    out["two states"] = [f"Two states for one slice: {join_list(mixed)}. Give it the same at every place"] if mixed else []
    tried = {plain(x["name"]) for s in new.get("specs", []) for x in s["when"]} | {plain(x["name"]) for s in new.get("specs", []) if not s["when"] for x in s["then"]}
    lists = {s["slice"] for s in new.get("specs", []) if not s["when"]}      # a view whose only spec ends with nothing
    simple = only_shown(new)
    bare_ = uniq(n for w, mo in moments if step_of(w) >= 7 for kind, n in elements(mo) if kind != "event" and n not in had and n not in tried and n not in simple and not (kind == "view" and mo.get("slice") in lists))
    out["no spec"] = [f"No spec yet: {join_list(names)}"] if (names := [n for n in bare_ if n not in told]) else []
    given = {(plain(x["name"]), n) for s in new.get("specs", []) if not s["when"] for x in s["given"] for n in [plain(y["name"]) for y in s["then"]] or [s["slice"]]}
    feeds = lambda m: uniq((plain(e), mo["view"], mo.get("slice")) for w in m["workflows"] if step_of(w) >= 7 for mo in w["moments"] if mo.get("view") for e in mo.get("fed_by", []))
    fed = {f[:2] for f in feeds(before)}
    silent = uniq(f"'{e}' to '{v}'" for e, v, sl in feeds(new) if (e, v) not in fed and v not in bare_ and v not in simple and not {(e, v), (e, sl)} & given)
    out["feeds"] = [f"No spec says what an event does to the view it feeds: {join_list(silent)}"] if silent else []
    we = ends(new)["names"]                                           # once: a long board has thousands of crossings
    read = {plain(e) for _, mo in moments for e in mo.get("fed_by", [])} | {plain(x["name"]) for s in new.get("specs", []) for x in s["given"]} | {plain(x[2]) for e in board if e["model"] is not new for x in e["crosses"] if x[1] in we} | kept(new)
    idle = uniq(n for w, mo in moments if step_of(w) >= 5 for kind, n in elements(mo) if kind == "event" and n in ours and n not in had and n not in read and n not in told)
    out["nothing reads"] = [f"Nothing reads it yet, no view, no scenario's `given` and no other domain: {join_list(idle)}"] if idle else []
    seen_by = {mo["view"] for _, mo in moments if mo.get("view") and mo.get("reader")} | {(mo.get("trigger") or {}).get("reads") for _, mo in moments}
    alone = uniq(mo["view"] for w, mo in moments if step_of(w) >= 5 and mo.get("view") and mo["view"] not in had and mo["view"] not in seen_by)
    out["nobody reads"] = [f"Nobody reads the view: {join_list(alone)}. Add the screen, the caller or the processor under it"] if alone else []
    acts = lambda m: {(t[k], a) for w in m["workflows"] if step_of(w) >= 4 for mo in w["moments"] for k, _, t in actors(mo) if kind_of(t) == "screen" for a in t.get("actions", [])}
    sends = {a for _, mo in moments if mo.get("command") for a in (mo.get("trigger") or {}).get("actions", [])}
    loose = sorted((s, a) for s, a in acts(new) - acts(before) if a not in sends)
    out["buttons"] = ["A button that sends no command: " + ", ".join(f"[{a}] on {s}" for s, a in loose) + ". Right when it only opens, shows or prints something"] if loose else []
    asks, asked = (uniq((name, f) for name, _, f in unlike(m)) for m in (new, before))
    odd = [f"'{f}' on {name}" for name, f in asks if (name, f) not in asked]
    out["on a screen"] = [f"On a screen, and like no field of what it shows or sends there: {join_list(odd)}. What is missing belongs in the view or the command. Right when it only has another name here"] if odd else []
    odd, stood = at_odds(new), Counter(t[2] for t in at_odds(before))
    odd = [t[2] for t in odd if not stood[t[2]]]
    out["differ"] = [f"The scenarios and the arrows differ: {'; '.join(odd)}. One of the two is wrong, or an outcome is missing under its command"] if odd else []
    both, was_both = ways(new), ways(before)
    out["two ways"] = [f"Automations are drawn in two ways: in {in_quotes(both[True][:3])} the to-do list and the command are one slice, and in {in_quotes(both[False][:3])} the list has a slice of its own. "
                       "Both are right. One way throughout is easier to read"] if all(both.values()) and not all(was_both.values()) else []
    third, home = third_parties(board or [ends(new)]), homes(board)
    leans, leant = rests(new, third), rests(before, third)
    out["rests on another"] = [f"A rule rests on an event of {x}: '{on[0][0]}' is given '{on[0][1]}'" + (f", and {count(len(on) - 1, 'other')}" if len(on) > 1 else "") + (
        ". Right between two parts of one system. Where many rules do that, one domain with a swimlane for each part tells the story better (PAGE.md -> Merging domains)" if x in home else
        f". {x} has no outline here. Right when it is a part of your own system. When somebody else runs it, it belongs in `third parties:`, and its event is taken in first (`model.py template translation`)")
        for x, on in leans.items() if x not in leant]
    changed = taken_out(before, new) if old else []
    out["taken out"] = [f"Taken out of what stood there: {'; '.join(changed[:6])}" + (f"; and {len(changed) - 6} more" if len(changed) > 6 else "") + ". Right when that was asked for. Otherwise put it back"] if changed else []
    born = Trail(new).born
    fresh = [f"{n}.{k}" for n, k in born if n in ours and f"{n}.{k}" not in {f for f, *_ in own_fields(before)}]
    out["starts inside"] = [f"Starts inside the system: {join_list(fresh)}. Right for an id or a time; anything else comes from the command, or needs its source"] if fresh else []
    who, cards = {n: k for _, mo in moments for k, n, _ in actors(mo)}, kinds_in(new)
    there, long = {f["text"] for f in before.get("findings", [])}, lambda text: len(re.sub(r"^\w+: ", "", words_of(text)).split())      # `! Gap: ` is no part of the sentence
    out["notes"] = [f"A note of {long(f['text'])} words, and it has at most 15: '{' '.join(f['text'].split()[:6])}\u2026'" for f in new.get("findings", []) if f["text"] not in there and long(f["text"]) > 15]
    out["notes"] += [f"A note on '{n}' stands where that name comes first, and both a {cards[n]} and a {who[n]} have it: call one of them something else" for n in
            uniq(f.get("on") for f in new.get("findings", []) if f["text"] not in there) if n in who and n in cards]
    return out


# ---- the gate ------------------------------------------------------------
def left_behind(old, new, board):
    """The names this domain or a part of it went by until an edit, each with the domains that still call it so."""
    names = [n for n in ends(old)["names"] if n not in ends(new)["names"]] if old else []
    return [(n, users) for n in names if (users := [e["region"] for e in board if e["model"] is not new and n in {x[1] for x in e["crosses"]}])]


def opened(old, new, board, slices, came=None):
    """The ends of this domain without a match that are open since an edit, as ([the names they go by], in words). `slices`: those it gave another name, {from: to}. `came`: what the same edit
    changed besides, as {what the domain is called now: (its edge as it came, its slices with another name)}: what was open then is found only with the names of then."""
    came = {**(came or {}), new["region"]: (ends(old), slices)}
    now, name = {e["region"]: region for region, (e, _) in came.items()}, lambda what: plain(what.replace("\u2699 ", "", 1))
    between = lambda x, called={}: (x["rule"], *(called.get(x.get(end), x.get(end)) for end in ("from", "to")))
    key = lambda x, called={}: (*between(x, called), name(x["what"]) if "what" in x else tuple(sorted(x["names"])))
    before, after, left = loose_ends([came[e["region"]][0] if e["region"] in came else e for e in board]), loose_ends(board), left_behind(old, new, board)
    known, still = {key(x, now) for x in before}, set(map(key, after))
    told_by = lambda x: came.get(between(x, now)[1 if x["rule"] == "Call nobody takes" else 2], ({}, {}))[1]      # whose slice it is said to stand in
    closed = [(*between(x, now), told_by(x).get(x.get("slice"), x.get("slice"))) for x in before if key(x, now) not in still]
    out, off = [([n], f"'{n}' is no name here any more, but {join_list(who)} still {'use' if len(who) > 1 else 'uses'} it: `outside:`, `calls` or `caller`") for n, who in left], {e for _, who in left for e in who}
    for x in after:
        if new["region"] not in (x.get("from"), x.get("to"), *(r for by in x.get("names", {}).values() for r in by)):
            continue                                                  # between two others, who are asked themselves when the edit changed them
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


def gate(new, slips, board, old=None, remove=(), leave=(), missed=None, spare=None, came=None):
    """What stands in the way of a save, in words; empty when nothing does. `old` is the model before the edit, none for a new domain. `remove` names what is meant to go, `leave`
    what is to stay so for now. `missed`: what is known to be gone though nobody has the model from before (model.gone_since). Then nobody knows either which of the rules it broke
    already, so those only show as warnings. `spare` takes the flags that name nothing here, in place of a complaint: with several outlines in one edit, each flag is meant for one. `came`: see
    opened."""
    if [e["region"] for e in board].count(new["region"]) > 1:
        return f"The board has a domain '{new['region']}' already, in another file. Is this the outline that belongs here?"
    around, taken, now_called = {n for e in board if e["model"] is not new for n in e["names"]}, taken_back(old or {}, new, remove), new.get("formerly", {})
    if old:
        names, before = renamed(old, new, remove)
        lost, now, pairs = gone(before, new, names, remove)
        now_called = former(new, [t[1:] for t in told_apart(names, before, new, pairs)[0]], old, taken)      # as the save will write them
        was = {**{a: b for a, b in now.items() if b not in Names(before).known}, **names}
        slices = {**{a: b for a, b in names.items() if a not in [n for _, n in slices_of(new)]}, **{t[1]: c[1] for t, c in pairs if t[0] == "slice"}}
        there, loose = Counter((rule, n) for rule, n, _ in adrift(before, around)), opened(old, new, board, slices, came)
    else:
        lost, before, was, there, loose = list(missed or []), None, {}, Counter(), []
    for rule, n, said in adrift({**new, "formerly": now_called}, around, before, was):
        if there[rule, n]:
            there[rule, n] -= 1
        else:
            loose.append(([n], f"{rule}: {said}"))
    third = third_parties(board)
    broken, stood, now_a = [], [key for key, *_ in breaks(before, True, third)] if before else [], {}
    for t, c in pairs if before else []:                              # a slice and its processor may have had one name, and each got another
        now_a.setdefault(t[1], {t[1]}).add(c[1])
    for key, ns, said in breaks(new, third=third) if before or missed is None else []:
        same_one = next((k for k in stood if k[0] == key[0] and len(k) == len(key) and all(b in now_a.get(a, {a}) for a, b in zip(k[1:], key[1:]))), None)
        if same_one:                                                  # it was so before, maybe under its old name
            stood.remove(same_one)
        else:
            broken.append((ns, said))

    idle, going = [], []
    for r in remove:                                                  # a thing by its name; a scenario or a note also by a part of its text that no other has
        hit = [t for t in lost if same(t[1], r)] or [t for t in lost if meant_by([r], *t[:2])]
        if len(hit) == 1 or hit and same(hit[0][1], r):
            going += hit
        elif r.lower() not in [n.lower() for n in taken]:
            idle.append(f'--remove "{r}": ' + (f"{len(hit)} things have that in them; name each" if hit else "it went with something else; name that" if any(same(r, x[1]) for t in lost for x in t[3]) else "nothing of that name is gone"))
    idle += [f'--open "{o}": nothing is open under that name' for o in leave if not any(same(o, n) for ns, _ in loose + broken for n in ns)]
    loose, broken = ([x for x in xs if not any(same(o, n) for o in leave for n in x[0])] for xs in (loose, broken))
    if spare is not None:
        spare += idle
        idle = []
    lost = [t for t in lost if t not in going]
    vague, out = [said for _, said in loose if said.startswith(UNCLEAR)], []
    for title, lines in ((f"{count(len(slips), 'line')} of the file wouldn't come through:", [f"line {n}: {why}" for n, why in sorted(slips)]),
                         (f"{count(len(loose) - len(vague), 'name')} leading nowhere:", [said for _, said in loose if said not in vague]), (f"{count(len(vague), 'name')} not clear:", vague),
                         (f"{count(len(broken), 'thing')} that a slice lacks or can't hold:", [said for _, said in broken]),
                         (f"{count(len(lost), 'thing')} gone, and the edit doesn't say so:", [called(t) for t in lost]), ("Named for nothing:", idle)):
        out += [title] + [f"- {l}" for l in lines] if lines else []
    said = ['`--remove "<name>"` for each thing that is to go'] * bool(lost) + [f'`--open "<name>"` for a name that is to stay so for now ({join_list(uniq(ns[0] for ns, _ in loose + broken))})'] * bool(loose or broken)
    unknown = " A part that nobody can name yet stands there as `??? <what is missing>`, with a question." if broken else ""
    own = lambda m, n: set(keys(m.get("fields", {}).get(n, [])))
    others = uniq(k for kind, _, n, _ in lost if kind == "field" and before for k in own(new, n) - own(before, n))
    unknown += f" When {join_list(others)} is one of these fields under another name, `rename` it first, with its old example, and change that afterwards." if others else ""
    return "\n".join(out + ["", "Put that right, here or in the outline at the other end, and save again." + unknown + (f" What was meant, name: {', and '.join(said)}." if said else "")]) if out else ""
