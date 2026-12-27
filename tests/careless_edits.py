"""Careless edits, for the tests of the gate: every place in an outline where one slip breaks it or takes something out of it, one slip at a time. And whether an edit did harm,
worked out from the texts alone: this file knows how an outline is written (reference/OUTLINE.md) and nothing of the plugin's code, so the two can't be wrong in the same way.
"""
import functools
import re

NAME = r'(?:"(?P<q>[^"]+)"|(?P<n>.+?))'
POINTS = {                                                            # where a line names something that stands elsewhere
    "a typo after `from`, `given`, `when` or `then`": rf"\s+- (?:from|given|when|then) (?!refused|nothing|no events){NAME}(?= \{{|$)",
    "a typo after `reads`": rf"\s+- processor .*? reads {NAME}(?= calls |$)",
    "a typo after `calls`": rf"\s+- processor .* calls {NAME}$",
    "a typo in who calls": rf"\s+- caller {NAME}(?=: |$)",
    "a typo in whose screen it is": r"\s*- screen .*? \((?P<n>[^()]+)\)(?=:| \[|$)",
    "a typo in whose event it is": r"\s*- event .*? \((?P<n>[^()]+)\)(?= \{|$)",
    "a typo in the status": r"### .* \[(?P<n>[a-z ]+)\]$",
}
STANDS = re.compile(rf"\s*- (?P<kind>event|command|view) {NAME}(?P<lane> \([^()]*\))?(?= \{{|$)")
KEY = r"[A-Za-z_][\w.\[\]-]*"
plain = lambda name: name[4:] if name.startswith("??? ") else name
named = lambda g: plain(g["q"] or g["n"])
indent = lambda line: len(line) - len(line.lstrip())


def typo(name):
    """The same with a letter missing in the middle."""
    lead, name = name[:-len(plain(name))], plain(name)
    i = next((i for i in range(max(1, len(name) // 2), len(name)) if name[i].isalpha()), len(name) - 1)
    return lead + name[:i] + name[i + 1:]


def model_lines(lines):
    """Where the model itself starts and ends: after the lines at the top, before the Log."""
    return next((i for i, l in enumerate(lines) if l.startswith("## ")), len(lines)), next((i for i, l in enumerate(lines) if l == "# Log"), len(lines))


def edits(text):
    """Each as (what was done, to what, the text it leaves)."""
    lines = text.split("\n")
    first, last = model_lines(lines)
    end = lambda i, over: next((j for j in range(i + 1, len(lines)) if over(lines[j])), len(lines))
    section = lambda i: end(i, lambda l: re.match(rf"#{{1,{len(lines[i].split(' ')[0])}}} ", l))
    under = lambda i: end(i, lambda l: not l.strip() or indent(l) <= indent(lines[i]))
    put = lambda i, j, *new: "\n".join(lines[:i] + list(new) + lines[j:])
    slices, specs = ([i for i in range(first, last) if lines[i].startswith(mark)] for mark in ("### ", "- spec "))
    slice_name = lambda i: re.sub(r" \[[^\]]*\]$", "", lines[i][4:])
    where = [(g["kind"], g["lane"], named(g)) for g in map(STANDS.match, lines[first:last]) if g] + [slice_name(i) for i in slices]
    declared = {k for l in lines[first:last] if STANDS.match(l) for k in re.findall(rf"[{{ ]({KEY}): ", l)}

    for i in range(first, last):
        line = lines[i]
        within = lambda a, b, new: put(i, i + 1, line[:a] + new + line[b:])
        for what, points in POINTS.items():
            g = re.match(points, line)
            if g:
                a, b = g.span("q" if g.groupdict().get("q") else "n")
                yield what, line[a:b], within(a, b, typo(line[a:b]))
        if re.match(r"\s+- (given|when|then) .*\{", line):
            for g in re.finditer(rf"(?<=[{{ ])-?({KEY})(?=: |[,}}])", line[line.index("{"):]):
                a, b = (line.index("{") + x for x in g.span(1))
                if g[0][0] == "-" or g[1] in declared and line[b] == ":":
                    yield "a typo in a spec's field", g[1], within(a, b, typo(g[1]))
        g = STANDS.match(line)
        if g:
            yield f"{g['kind']} deleted", named(g), put(i, under(i))
            b = g.end("q" if g["q"] else "n")
            yield f"{g['kind']} renamed where it stands", named(g), within(b, b, " anew")
            if where.count((g["kind"], g["lane"], named(g))) > 1:
                a = g.start("q" if g["q"] else "n")
                yield "a typo at one place of several", named(g), within(a, b, typo(line[a:b]))
            for f in re.finditer(rf"(?<=[{{ ])({KEY}): .*?(?=, {KEY}: |\}}$)", line[g.end():]):
                a, b = (g.end() + x for x in f.span())
                yield "field renamed beside its element", f[1], within(a, a + len(f[1]), f[1] + "_new")
                yield "field deleted beside its element", f[1], within(a, b, "").replace(" {}", "").replace("{, ", "{").replace(", , ", ", ").replace(", }", "}")
        if line.strip():
            yield "the rest of the file cut off", f"line {i + 1}", put(i, len(lines), "")
        if line.startswith("## "):
            yield "workflow deleted", line[3:], put(i, section(i))
            yield "a workflow's heading lost", line[3:], put(i, i + 1)

    for i in slices:
        j, name = section(i), slice_name(i)
        if where.count(name) > 1:
            yield "a typo at one place of several", name, put(i, i + 1, lines[i].replace(name, typo(name)))
        yield "slice deleted", lines[i][4:], put(i, j)
        if j in slices:
            yield "slice swapped with the next", lines[i][4:], put(i, section(j), *lines[j:section(j)], *lines[i:j])
    for i in specs:
        j, title = under(i), lines[i][7:]
        yield "spec deleted", title, put(i, j)
        home = max(s for s in slices if s < i)
        other = next((s for s in slices if s != home and any(STANDS.match(l) and l.startswith(("- command", "- view")) for l in lines[s:section(s)])), None)
        if other is not None:
            rest, at = lines[:i] + lines[j:], other + 1 - (j - i) * (other > i)
            yield "spec moved to another slice", title, "\n".join(rest[:at] + lines[i:j] + rest[at:])
        for k in range(i + 1, j):
            word = lines[k].split()[1]
            if word == "when" or word == "then" and sum(l.split()[1] == "then" for l in lines[i + 1:j]) == 1:
                yield f"spec without its `{word}`", title, put(k, k + 1)


def careful(text):
    """Edits that take nothing out, however they look, each as (what was done, the text it leaves): things moved, brought together or parted, another state, something new."""
    top, *flows = [re.split(r"^(?=### )", flow, flags=re.M) for flow in re.split(r"^(?=## )", text, flags=re.M)]
    put = lambda flows: "".join(b.rstrip("\n") + "\n\n" for flow in [top, *flows] for b in flow)
    title = lambda block: re.match(r"### (.*?)(?: \[[^\]]*\])?\n", block)[1]
    new = "### Do something wholly new [planned]\n- command Do a new thing\n  - event New thing done\n"
    for i in range(len(flows) - 1):
        yield "workflows swapped", put([*flows[:i], flows[i + 1], flows[i], *flows[i + 2:]])
    yield "every state another", re.sub(r"^(### .*) \[(planned|in progress|done)\]$", lambda g: f"{g[1]} [{'done' if g[2] == 'planned' else 'planned'}]", text, flags=re.M)
    yield "no states", re.sub(r"^(### .*[^\]]) \[(planned|in progress|done)\]$", r"\1", text, flags=re.M)
    yield "every placeholder settled", re.sub(r"^(\s*- \w+ )\?\?\? ", r"\1", text, flags=re.M)
    yield "no purposes", re.sub(r"^(## .*\n)\w.*\n", r"\1", text, flags=re.M)
    for w, flow in enumerate(flows):
        here = lambda *blocks: put([*flows[:w], [flow[0], *blocks], *flows[w + 1:]])
        for i, block in list(enumerate(flow))[1:]:
            others, name = flow[1:i] + flow[i + 1:], title(block)
            yield "slice moved to the front", here(block, *others)
            yield "slice moved to the end", here(*others, block)
            for o in [o for o in range(len(flows)) if o != w]:
                yield "slice moved to another workflow", put([[*f, block] if n == o else [flow[0], *others] if n == w else f for n, f in enumerate(flows)])
            for k in [k for k, b in enumerate(others) if title(b) == name]:
                yield "two places beside each other", here(*others[:k + 1], block, *others[k + 1:])
                yield "two places made one", here(*others[:k], others[k].rstrip("\n") + "\n" + block.split("\n", 1)[1], *others[k + 1:])
            yield "a scenario and a question more", here(*flow[1:i], block.rstrip("\n") + f"\n- ? Is '{i}' so?\n- spec One more, and new\n  - given nothing\n", *flow[i + 1:])
            steps = [g.start() for g in re.finditer(r"^- (?:command|view|event) ", block, re.M)]
            for at in steps[1:]:
                yield "another slice in between", here(*flow[1:i], block[:at], new, block.split("\n", 1)[0] + "\n" + block[at:], *flow[i + 1:])
            for n, at in enumerate(steps):                            # with what belongs to it, but not the scenarios
                step = re.match(r"- .*\n(?:  .*\n)*", block[at:])[0]
                for j in {i - 1, i + 1} & {*range(1, len(flow))}:
                    head, rest = flow[j].split("\n", 1)
                    blocks = [*flow[1:]]
                    blocks[i - 1], blocks[j - 1] = block.replace(step, "", 1), f"{head}\n{step}{rest}"
                    yield "a step moved to the slice beside it", here(*blocks)


@functools.lru_cache(maxsize=64)
def pointers(text):
    """Every name at a place that points at something: (from, given, when, then or reads, the name, its slice, its line)."""
    out, sl, lines = [], None, text.split("\n")
    first, last = model_lines(lines)
    for i in range(first, last):
        if lines[i].startswith("### "):
            sl = lines[i]
        for where in list(POINTS.values())[:2]:
            g = re.match(where, lines[i])
            if g:
                out.append(("reads" if " reads " in where else lines[i].split()[1], named(g), sl, i))
    return out


@functools.lru_cache(maxsize=64)
def stands(text):
    """Where each name stands on the timeline: {name: [(command, view or event, its line, its lane)]}."""
    out, lines = {}, text.split("\n")
    for i in range(*model_lines(lines)):
        g = STANDS.match(lines[i])
        if g:
            out.setdefault(named(g), []).append((g["kind"], i, (g["lane"] or "")[2:-1]))
    return out


def dangling(files):
    """Whatever on the board points at nothing on a timeline. A `given` may be an outcome that only a scenario's `then` tells; an event taken in from another domain has to stand there."""
    out, there, parts = set(), {n: stands(t) for n, t in files.items()}, {}
    told = {n: {x for word, x, *_ in pointers(t) if word == "then"} for n, t in files.items()}
    for n, t in files.items():
        listed = re.search(r"^- events: (.*)$", t, re.M)
        parts.update({p: n for p in [re.match(r"# (.*)", t)[1]] + (listed[1].split(", ") if listed else [])})
    for n, t in files.items():
        out |= {(n, word, x) for word, x, *_ in pointers(t) if x not in there[n] and not (word == "given" and x in told[n])}
        out |= {(n, "taken in", x) for x, places in there[n].items() for kind, _, lane in places if parts.get(lane, n) != n and x not in there[parts[lane]] and x not in told[parts[lane]]}
    return out


def backwards(text):
    """What a view or a to-do list uses before it happened."""
    where = stands(text)
    return {(word, x, sl) for word, x, sl, i in pointers(text) if word in ("from", "reads") and x in where and all(at > i for _, at, _ in where[x])}


def unsound(text):
    """What no slice can be: one with two commands or two views under its name, in all its places of a workflow, and a command that stores nothing."""
    out, held, wf, sl, lines = set(), {}, None, None, text.split("\n")
    for i in range(*model_lines(lines)):
        if lines[i].startswith("## "):
            wf = lines[i]
        if lines[i].startswith("### "):
            sl = re.sub(r" \[[^\]]*\]$", "", lines[i])
        g = STANDS.match(lines[i])
        if g and g["kind"] != "event" and not indent(lines[i]):
            held.setdefault((wf, sl, g["kind"]), set()).add(named(g))
            below = next((j for j in range(i + 1, len(lines)) if not lines[j].strip() or not indent(lines[j])), len(lines))
            if g["kind"] == "command" and not any(l.lstrip().startswith("- event ") for l in lines[i:below]):
                out.add(("stores nothing", named(g)))
    return out | {(sl, kind) for (_, sl, kind), names in held.items() if len(names) > 1}


def harmful(files, name, what, to, new):
    """Whether an edit of one of a board's files left something that points at nothing, says what it can't mean, or is gone. The others are sound: nobody needs what they changed."""
    old, after = files[name], {**files, name: new}
    lines = old.split("\n")
    at = next(i for i, (a, b) in enumerate(zip(lines, new.split("\n") + [""] * len(lines))) if a != b)
    broken = bool(dangling(after) - dangling(files) or backwards(new) - backwards(old) or unsound(new) - unsound(old))
    if what == "slice swapped with the next" or what.endswith("renamed where it stands"):
        return broken
    if what == "event deleted" and not broken:                        # its slice's scenarios may still tell it: then it became an alternative outcome
        home = next((l for l in reversed(lines[:at]) if l.startswith("### ")), None)
        return ("then", to, home) not in {p[:3] for p in pointers(new)}
    if what == "field renamed beside its element":                    # the specs name it, or another domain that takes the event in
        el, uses = named(STANDS.match(lines[at])), re.compile(rf"[{{ ]-?{re.escape(to)}[:,}}]")
        copies = [l for n, t in files.items() if n != name for l in t.split("\n") if STANDS.match(l) and named(STANDS.match(l)) == el]
        return any(uses.search(l) for l in copies + [lines[i] for word, x, _, i in pointers(old) if x == el and word in ("given", "when", "then")])
    return True
