#!/usr/bin/env python3
"""Read and change an event model without loading all of it. The model is a Markdown outline (MODEL.md).

    python3 model.py brief FILE...                    what is on the board and what is going on: about a page a domain
    python3 model.py find FILE... TEXT                every line that holds a text, and the slice it stands in
    python3 model.py show FILE NAME...                one slice, workflow, element or spec, with what it needs from others
    python3 model.py notes FILE [problem|question|assumption|accepted|placeholder]
    python3 model.py fields FILE [NAME]               where each field comes from, and which have no source; NAME is an element or a field
    python3 model.py check FILE [--was OLD] [--observe]   warnings against the method's rules; what changed; what to look into
    python3 model.py save FILE --was OLD [--by WHO]   check, tidy the file, add the change to its Log and to the overview in the page beside it
    python3 model.py save FILE [--by WHO]             the same for a new domain, which joins the overview in the page beside it
    python3 model.py rename FILE OLD NEW              a name, everywhere it is used
    python3 model.py convert FILE                     print the outline of a model kept as JSON, or of a Whiteboard's saved model
    python3 model.py json FILE                        print the model as JSON, as layout.py takes it
    python3 model.py page DIR FILE...                 the board as a page, with each domain's outline beside it, ready to publish
    python3 model.py page FILE.html FILE...           the same as one file, to open in a browser

FILE is a domain's outline (.md), a model as JSON, `event-models/<id>` as a Whiteboard's database gave it, or a board made as one .html file.
`brief index.html` prints the overview a page carries for agents: every domain at once.
"""
import json
import pathlib
import re
import sys
import unicodedata
from datetime import datetime

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
MARK = {"planned": "\u25cb", "in progress": "\u25d0", "done": "\u25cf"}
NOTES = {"! ": "problem", "? ": "question", "Assumed:": "assumption", "Accepted:": "accepted"}
ONCE = ("project", "language", "replaces", "page", "timeline")
KEY = r"[\w.\[\]-]+"
FIELD = re.compile(rf"({KEY}):\s*(.*)$", re.S)
plain = lambda name: name[4:] if name.startswith("??? ") else name
uniq = lambda items: list(dict.fromkeys(items))
LOOSE = "(not sliced yet)"                                            # the heading over elements that belong to no slice, once a workflow has slices
ascii_of = lambda s: "".join(c for c in unicodedata.normalize("NFKD", s.replace("\u0142", "l").replace("\u0141", "L")) if not unicodedata.combining(c))
slug = lambda s: re.sub(r"[^a-z0-9]+", "-", ascii_of(s).lower()).strip("-") or "region"


# ---- small pieces of the outline -----------------------------------------
def split_list(text):
    """`a, b, "c, d"` as a list. An entry in double quotes may hold anything."""
    out, rest = [], text.strip()
    while rest:
        if rest[0] == '"':
            value, end = json.JSONDecoder().raw_decode(rest)
            rest = rest[end:].lstrip(", ")
        else:
            value, _, rest = rest.partition(", ")
        out.append(value.strip())
        rest = rest.strip()
    return out


def split_quoted(text, end):
    """The text up to `end`, unless it is in quotes; what ended it, and the rest."""
    value = None
    if text[:1] == '"':
        value, at = json.JSONDecoder().raw_decode(text)
        text = text[at:]
    m = re.search(end, text)
    return (value if value is not None else text[:m.start()].strip() if m else text.strip()), m and m.group(), text[m.end():] if m else ""


def join_list(items, avoid=""):
    return ", ".join(json.dumps(i, ensure_ascii=False) if ", " in i or i[:1] == '"' or any(c in i for c in avoid) else i for i in items)


def take_name(text, ends):
    """A name at the start of `text`, up to the first of `ends` (or all of it), and what follows. In quotes, it may hold any of them."""
    if text[:1] == '"':
        name, end = json.JSONDecoder().raw_decode(text)
        return name, text[end:].strip(), True
    cut = min([m.start() for m in (re.search(e, text) for e in ends) if m] or [len(text)])
    return text[:cut].strip(), text[cut:].strip(), False


def quote(name, ends):
    return json.dumps(name, ensure_ascii=False) if name[:1] == '"' or any(re.search(e, name) for e in ends) else name


key_of = lambda line: (FIELD.match(line) or [None, None])[1]


def split_fields(text):
    """The entries between braces: `key: value`, `-key`, or a line in quotes. A value may hold commas."""
    out, rest = [], text.strip()
    while rest:
        if rest[0] == '"':
            value, end = json.JSONDecoder().raw_decode(rest)
            rest = rest[end:]
        else:
            m = re.search(rf', (?=-?{KEY}(?::|, |$)|")', rest)
            value, rest = (rest[:m.start()], rest[m.start():]) if m else (rest, "")
        out.append(value.strip())
        rest = rest.lstrip(", ")
    return out


def differ(base, lines):
    """What to write for an item: only how its fields differ from the element's usual ones."""
    if lines == base:
        return ""
    by_key = {key_of(b): b for b in base if key_of(b)}
    keys = {key_of(l) for l in lines}
    less = [f"-{k}" for k in by_key if k not in keys]
    parts = [l for l in lines if l not in base] + less
    if merge(base, parts) != lines or len(less) > len(lines):
        parts = lines
        head = "only "
    else:
        head = ""
    safe = [p if split_fields(p) == [p] and "}" not in p else json.dumps(p, ensure_ascii=False) for p in parts]
    text = ", ".join(safe)
    if split_fields(text) != parts:
        text = ", ".join(json.dumps(p, ensure_ascii=False) for p in parts)
    return " {" + (head + text).strip() + "}"


def merge(base, parts):
    """The fields of an item: the element's usual ones, with what the item says about them."""
    out = list(base)
    for p in parts:
        gone = p[1:] if re.fullmatch(rf"-{KEY}", p) else None
        k = gone or key_of(p)
        at = next((i for i, l in enumerate(out) if k and key_of(l) == k), None)
        if gone:
            if at is not None:
                del out[at]
        elif at is None:
            out.append(p)
        else:
            out[at] = p
    return out


# ---- outline -> model ----------------------------------------------------
class Bad(Exception):
    pass


def parse(text):
    """The model as layout.py takes it: workflows of moments, specs with their fields in full, findings; and `fields`, each element's usual ones, and `log`."""
    m = {"region": "", "lanes": {"roles": [], "events": [], "external": []}, "workflows": [], "specs": [], "findings": [], "fields": {}, "log": []}
    wf = sl = moment = spec = actor = None
    level_of, bad, where, in_log = [], [], None, False
    lanes = m["lanes"]
    known = {"people": "roles", "events": "events", "outside": "external"}

    def braces(s):
        quoted = re.match(r'(?:(?:event|command|view) )?"(?:[^"\\]|\\.)*"', s)
        at = s.find(" {", quoted.end() if quoted else 0)
        return (s[:at], s[at + 2:-1]) if at >= 0 and s.endswith("}") else (s, None)

    def declare(name, inner):
        if inner is not None:
            m["fields"][name] = split_fields(inner)

    def lane(rest, quoted, allowed, default):
        got = re.fullmatch(r"\((.*)\)", rest)
        return got.group(1) if got and (quoted or got.group(1) in allowed) else default

    def event(body):
        head, inner = braces(body)
        name, rest, quoted = take_name(head, [rf" \((?:{'|'.join(map(re.escape, lanes['events'] + lanes['external'])) or '.^'})\)$"])
        e = {"name": plain(name), "lane": lane(rest, quoted, lanes["events"] + lanes["external"], (lanes["events"] or [m["region"]])[0])}
        if name.startswith("??? "):
            e["placeholder"] = True
        declare(e["name"], inner)
        return e

    def who(kind, body):
        ends = [r": ", r" \[", r" \((?:%s)\)" % ("|".join(map(re.escape, lanes["roles"] + [lanes.get("processors", "")])) or ".^")]
        if kind == "processor":
            ends += [r" reads ", r" calls "]
        name, rest, quoted = take_name(body, ends)
        t = {"placeholder" if name.startswith("??? ") else kind: plain(name)}
        role = re.match(r"\(([^()]*)\)\s*", rest)
        if role:
            t["role"], rest = role.group(1), rest[role.end():]
        for word in ("reads", "calls"):
            if rest.startswith(word + " "):
                t[word], rest, _ = take_name(rest[6:], [r": ", r" \[", r" calls "])
        fields, actions, rest = [], [], rest.lstrip(": ")
        while rest:                                                   # `field, "a field, in quotes" [Action] ["Another"]`
            if rest[0] == "[":
                a, _, rest = split_quoted(rest[1:], r"\]")
                actions.append(a)
            else:
                f, cut, rest = split_quoted(rest, r", | (?=\[)")
                fields.append(f)
            rest = rest.strip()
        return {**t, **({"fields": fields} if fields else {}), **({"actions": actions} if actions else {})}

    def item(body):
        head, inner = braces(body)
        kind, name = None, head.strip()
        for k in ("event", "command", "view"):
            if name.startswith(k + ' "'):
                kind, name = k, name[len(k) + 1:]
        if name[:1] == '"':
            name = json.loads(name)
        return {"name": name, "_kind": kind, "_with": inner}

    for n, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("<!--"):
            continue
        try:
            if line.startswith("# "):
                in_log = line == "# Log" and bool(m["region"])
                if not in_log:
                    m["region"] = line[2:].strip()
                continue
            if in_log:
                m["log"].append(line.lstrip("- "))
                continue
            if line.startswith("## "):
                wf = {"name": line[3:].strip(), "moments": []}
                m["workflows"].append(wf)
                sl = moment = spec = where = None
                continue
            if line.startswith("### "):
                got = re.match(r"### (.*?)(?: \[(planned|in progress|done|[^\[\]]*)\])?$", line)
                if wf is None:
                    raise Bad("a slice (###) stands in a workflow (##)")
                sl, moment, spec, where = None if got.group(1) == LOOSE else {"slice": got.group(1).strip(), **({"status": got.group(2)} if got.group(2) else {})}, None, None, None
                continue
            if line.startswith(">") and wf is not None:
                wf["summary"] = (wf["summary"] + "\n" if wf.get("summary") else "") + line[1:].strip()
                continue
            if not line.startswith("- "):
                if wf is not None and sl is None and not wf["moments"]:
                    wf["purpose"] = (wf["purpose"] + " " if wf.get("purpose") else "") + line
                    continue
                raise Bad("expected a heading, or a list line starting with '- '")
            indent, body = len(raw.expandtabs(4)) - len(raw.expandtabs(4).lstrip()), line[2:].strip()
            while level_of and level_of[-1] >= indent:
                level_of.pop()
            depth = len(level_of)
            level_of.append(indent)

            kind = next((k for p, k in NOTES.items() if body.startswith(p)), None)
            if kind:                                                  # a note is about the line it stands under
                f = {"kind": kind, "text": body}
                if wf is None:
                    m["findings"].append(f)
                elif depth and where:
                    m["findings"].append({**f, "on": where, "workflow": wf["name"]})
                elif sl:
                    m["findings"].append({**f, "slice": sl["slice"], "workflow": wf["name"]})
                else:
                    raise Bad("a note stands under the region, a slice or an element")
                continue
            word, _, rest = body.partition(" ")
            if wf is None:
                k, _, v = body.partition(": ")
                if k in known:
                    lanes[known[k]] += split_list(v)
                elif k == "system":
                    lanes["processors"] = v
                elif k == "place":
                    m["x"], m["y"] = (int(p) for p in v.split())
                elif k in ONCE:
                    m[k] = v
                else:
                    raise Bad(f"'{k}' is not one of project, language, replaces, people, system, events, outside, place, page, timeline")
                continue
            if body.startswith("status: ") and sl is None:
                wf["status"] = body[8:]
                continue
            if depth == 0:
                spec = actor = None
                if word in ("command", "view"):
                    head, inner = braces(rest)
                    head = json.loads(head) if head[:1] == '"' else head
                    where = plain(head)
                    moment = {**(sl or {}), word: where}
                    if head != where:
                        moment["placeholder"] = True
                    declare(where, inner)
                elif word == "event":
                    moment = {**({"slice": sl["slice"]} if sl else {}), "events": [event(rest)]}
                    where = moment["events"][0]["name"]
                elif word in ("screen", "caller", "processor"):
                    actor = who(word, rest)
                    moment = {**(sl or {}), "reader": actor}
                    where = actor.get(word) or actor.get("placeholder")
                elif word == "spec":
                    if sl is None:
                        raise Bad("a spec stands in a slice (###)")
                    spec = {"slice": sl["slice"], "_wf": wf["name"], "title": rest, "given": [], "when": [], "then": []}
                    m["specs"].append(spec)
                    continue
                else:
                    raise Bad(f"'{word}' is not one of command, view, event, screen, caller, processor, spec, or a note")
                wf["moments"].append(moment)
                continue
            if spec is not None:
                if word not in ("given", "when", "then"):
                    raise Bad(f"a spec has given, when and then, not '{word}'")
                if word == "then" and rest.startswith("refused"):
                    spec["refused"] = rest[7:].lstrip(": ")
                elif rest not in ("nothing", "no events"):
                    spec[word].append(item(rest))
                continue
            if moment is None:
                raise Bad(f"'{word}' stands under a command, a view or a screen")
            if word == "image" and actor:
                src, _, size = rest.rpartition(" ")
                w, h = size.split("x")
                actor["image"] = {"src": src, "w": int(w), "h": int(h)}
            elif word in ("screen", "caller", "processor"):
                actor = who(word, rest)
                moment["reader" if moment.get("view") else "trigger"] = actor
                where = actor.get(word) or actor.get("placeholder")
            elif word == "event":
                if moment.get("view"):
                    raise Bad("a view is fed with 'from', it stores no event")
                if "reader" in moment and "command" not in moment:    # a screen and the events it leads to, before there are commands
                    moment["trigger"] = moment.pop("reader")
                e = event(rest)
                moment.setdefault("events", []).append(e)
                where = e["name"]
            elif word == "from" and moment.get("view"):
                moment.setdefault("fed_by", []).append(json.loads(rest) if rest[:1] == '"' else plain(rest))
            else:
                raise Bad(f"'{word}' can't stand here: under a command a screen, caller or processor and its events; under a view 'from <event>' and who reads it")
        except (Bad, ValueError) as err:
            bad.append(f"line {n}: {err}: {line[:80]}")
    if not m["region"]:
        bad.insert(0, "line 1: the file starts with '# <region>'")
    if bad:
        raise Bad("\n".join(bad[:12]))

    kinds = kinds_in(m)
    twice = {s for s in {mo.get("slice") for w in m["workflows"] for mo in w["moments"]} if len({w["name"] for w in m["workflows"] for mo in w["moments"] if mo.get("slice") == s}) > 1}
    for s in m["specs"]:
        for part in ("given", "when", "then"):
            for x in s[part]:
                kind, inner = x.pop("_kind"), x.pop("_with")
                kind = kind or ("placeholder" if x["name"].startswith("??? ") else kinds.get(x["name"], "event"))
                if kind != "event":
                    x["kind"] = kind
                only = inner is not None and re.match(r"only(?: |$)", inner)
                parts = split_fields(inner[4:] if only else inner or "")
                lines = parts if only else merge(m["fields"].get(plain(x["name"]), []), parts)
                if lines:
                    x["fields"] = lines
        home = s.pop("_wf")
        if s["slice"] in twice:
            first = next(w["name"] for w in m["workflows"] for mo in w["moments"] if mo.get("slice") == s["slice"])
            if home != first:
                s["workflow"] = home
        s["side"] = "command" if s["when"] else "view"
    return {k: v for k, v in m.items() if v or k in ("workflows", "x", "y", "region", "lanes")}


# ---- model -> outline ----------------------------------------------------
def kinds_in(m):
    out = {}
    for w in m["workflows"]:
        for mo in w["moments"]:
            for k in ("command", "view"):
                if mo.get(k):
                    out[mo[k]] = k
            for e in mo.get("events", []):
                out.setdefault(plain(e["name"]), "event")
    return out


def usual_fields(m):
    """Each element's fields with an example value, once: as declared, else every field its specs give it, with the value they use most."""
    items = [x for s in m.get("specs", []) for part in ("given", "when", "then") for x in s.get(part, []) if x.get("fields")]
    values = {FIELD.match(l).group(2) for x in items for l in x["fields"] if key_of(l)}
    out = {}
    for x in items:
        for l in x["fields"]:
            if key_of(l) and key_of(l) not in values:                 # "s-1: revoked" is a row of a list, not a field
                out.setdefault(plain(x["name"]), {}).setdefault(key_of(l), []).append(l)
    return {**{n: [max(uniq(ls), key=ls.count) for ls in by.values()] for n, by in out.items()}, **m.get("fields", {})}


def runs_of(m):
    """The timeline cut at every change of slice: [(workflow, slice or None, status, [moments])]."""
    out = []
    for w in m["workflows"]:
        last = None
        for mo in w["moments"]:
            if last is None or mo.get("slice") != last[1]:
                last = [w, mo.get("slice"), None, []]
                out.append(last)
            last[3].append(mo)
            last[2] = last[2] or mo.get("status")
    return out


def names_of(mo):
    out = [mo.get("command"), mo.get("view")] + [plain(e["name"]) for e in mo.get("events", [])]
    for t in (mo.get("trigger"), mo.get("reader")):
        out += [t.get(k) for k in ("screen", "caller", "processor", "placeholder")] if t else []
    return [n for n in out if n]


class Writer:
    def __init__(self, m):
        self.m, self.fields, self.kinds = m, usual_fields(m), kinds_in(m)
        self.lanes = m["lanes"]
        self.told = set()                                             # elements whose fields are already written
        self.notes = [dict(f) for f in m.get("findings", [])]
        self.lost = []

    def note(self, f):
        text = f["text"]
        head = next(p for p, k in NOTES.items() if k == f.get("kind", "problem"))
        return text if text.startswith(head.strip()) else head + (" " if head.endswith(":") else "") + text

    def under(self, name, wf, pad):
        """The notes about an element, taken where it first stands."""
        mine = [f for f in self.notes if f.get("on") == name and f.get("workflow", wf) == wf]
        self.notes = [f for f in self.notes if f not in mine]
        return [f"{pad}- {self.note(f)}" for f in mine]

    def braces(self, name):
        if name in self.told or not self.fields.get(name):
            return ""
        self.told.add(name)
        return differ([], self.fields[name])

    def event(self, e):
        lanes = self.lanes.get("events", []) + self.lanes.get("external", [])
        name, own = plain(e["name"]), (self.lanes.get("events") or [self.m["region"]])[0]
        odd = e.get("lane", own) not in lanes and e.get("lane", own) != own
        text = json.dumps(name, ensure_ascii=False) if odd else quote(name, [r" \{", r" \([^()]*\)$"])
        mark = "??? " if e.get("placeholder") or e["name"].startswith("??? ") else ""
        if mark and text[:1] == '"':
            text, mark = json.dumps("??? " + name, ensure_ascii=False), ""
        return f"event {mark}{text}" + ("" if e.get("lane", own) == own else f" ({e['lane']})") + self.braces(name)

    def who(self, t, pad, wf):
        kind = next((k for k in ("screen", "caller", "processor") if t.get(k)), "screen")
        name = t.get(kind) or t.get("placeholder", "")
        ends = [r": ", r" \[", r" \([^()]*\)", r" reads ", r" calls "]
        known = not t.get("role") or t["role"] in self.lanes.get("roles", []) + [self.lanes.get("processors")]
        label = ("??? " if t.get("placeholder") else "") + name
        out = kind + " " + (quote(label, ends) if known else json.dumps(label, ensure_ascii=False))
        out += f" ({t['role']})" if t.get("role") else ""
        for w in ("reads", "calls"):
            out += f" {w} {quote(t[w], [r': ', ' calls '])}" if t.get(w) else ""
        out += ": " + join_list(t["fields"], '[]') if t.get("fields") else ""
        out += "".join(" [" + (json.dumps(a, ensure_ascii=False) if any(c in a for c in '[]"') else a) + "]" for a in t.get("actions", []))
        lines = [f"{pad}- {out}"]
        if t.get("image"):
            i = t["image"]
            lines.append(f"{pad}  - image {i['src']} {i.get('w', 16)}x{i.get('h', 10)}")
        return lines + self.under(name, wf, pad + "  ")

    def moment(self, mo, wf):
        out, t, r = [], mo.get("trigger"), mo.get("reader")
        head = "command" if mo.get("command") else "view" if mo.get("view") else None
        events = mo.get("events", [])
        if head:
            name = mo[head]
            out.append(f"- {head} " + quote(("??? " if mo.get("placeholder") else "") + name, [r" \{"]) + self.braces(name))
            out += self.under(name, wf, "  ")
            for ev in mo.get("fed_by", []):
                out.append(f"  - from {plain(ev)}")
            for a in (t, r):
                out += self.who(a, "  ", wf) if a else []
            pad = "  "
        elif t or r:
            out += self.who(t or r, "", wf)
            pad = "  "
        else:
            pad = ""
        for e in events:
            out += [f"{pad}- {self.event(e)}"] + self.under(plain(e["name"]), wf, pad + "  ")
        return out

    def item(self, x):
        name, kind = x["name"], x.get("kind", "event")
        known = "placeholder" if name.startswith("??? ") else self.kinds.get(name, "event")
        text = f'{kind} {json.dumps(name, ensure_ascii=False)}' if kind != known and kind != "placeholder" else quote(name, [r" \{"])
        base = self.fields.get(plain(name), [])
        return text + (differ(base, x["fields"]) if x.get("fields") else "")

    def spec(self, s):
        out = [f"- spec {s['title']}"]
        for part in ("given", "when", "then"):
            out += [f"  - {part} {self.item(x)}" for x in s.get(part, [])]
        if not s.get("then"):
            out.append(f"  - then refused: {s['refused']}" if s.get("refused") else "  - then nothing")
        return out

    def text(self):
        m, lanes, out = self.m, self.lanes, [f"# {self.m['region']}", ""]
        for key, value in (("project", m.get("project")), ("language", m.get("language")), ("replaces", m.get("replaces")), ("people", join_list(lanes.get("roles", []))), ("system", lanes.get("processors")),
                           ("events", join_list(lanes.get("events", []))), ("outside", join_list(lanes.get("external", []))),
                           ("place", f"{m['x']} {m['y']}" if "x" in m and "y" in m else None), ("page", m.get("page")), ("timeline", m.get("timeline"))):
            out += [f"- {key}: {value}"] if value else []
        names = {w["name"]: {n for mo in w["moments"] for n in names_of(mo) + [mo.get("slice")]} for w in m["workflows"]}
        for f in list(self.notes):                                    # about the whole region, or about something the model doesn't have
            about = f.get("on") or f.get("slice")
            if not about or not any(about in names[w] for w in names if f.get("workflow", w) == w):
                out.append(f"- {self.note(f)}")
                self.notes.remove(f)
                self.lost += [f"note on '{about}', which the model doesn't have"] if about else []
        left, body = [dict(s) for s in m.get("specs", [])], []
        last = None
        for wf, name, status, moments in runs_of(m):
            if wf is not last:
                for w in m["workflows"][m["workflows"].index(last) + 1 if last else 0:m["workflows"].index(wf)]:
                    body += self.workflow(w)
                body, last = body + self.workflow(wf), wf
            if name:
                body += ["", f"### {name}" + (f" [{status}]" if status else "")]
                mine = [f for f in self.notes if f.get("slice") == name and not f.get("on") and f.get("workflow", wf["name"]) == wf["name"]]
                self.notes = [f for f in self.notes if f not in mine]
                body += [f"- {self.note(f)}" for f in mine]
            else:
                body += ["", f"### {LOOSE}"] if any(mo.get("slice") for mo in wf["moments"][:wf["moments"].index(moments[0])]) else [""]
            for mo in moments:
                body += self.moment(mo, wf["name"])
            mine = [s for s in left if s["slice"] == name and s.get("workflow", wf["name"]) == wf["name"]] if name else []
            left = [s for s in left if s not in mine]
            for s in mine:
                body += self.spec(s)
        for w in m["workflows"][m["workflows"].index(last) + 1 if last else 0:]:
            body += self.workflow(w)
        self.lost += [f"spec '{s['title']}' of the slice '{s['slice']}', which the model doesn't have" for s in left]
        log = ["", "# Log"] + [f"- {l}" for l in m["log"]] if m.get("log") else []
        return "\n".join(out + body + log) + "\n"

    @staticmethod
    def workflow(w):
        out = ["", f"## {w['name']}"] + ([w["purpose"]] if w.get("purpose") else [])
        out += ["", f"- status: {w['status']}"] if w.get("status") else []
        return out + ([""] + [f"> {l}" for l in w["summary"].split("\n")] if w.get("summary") else [])


def write(m):
    w = Writer(m)
    text = w.text()
    for l in w.lost:
        sys.stderr.write(f"left out: {l}\n")
    return text


# A page holds text for agents, and in a one-file board the outlines, in script elements: people don't see them, a reader of the page's source does.
HOLDS = {i: re.compile(rf'(<script type="text/markdown" id="{i}">)(.*?)(</script>)', re.S) for i in ("overview", "model")}
shut = lambda text: text.replace("</", "<\\/").replace("<!--", "<\\!--")       # nothing in the text may end the element early
opened = lambda text: text.replace("<\\/", "</").replace("<\\!--", "<!--")
held = lambda html, i: opened((HOLDS[i].search(html) or [""] * 3)[2]).strip()


def load_all(path):
    """The domains a file holds: one, or several in a board made as one .html file."""
    text = pathlib.Path(path).read_text()
    if not str(path).endswith(".html"):
        return [load(path)]
    own = held(text, "model")
    if not own:
        sys.exit(f"{path} is the page; its outlines are the files beside it: " + (", ".join(PIECE.findall(held(text, "overview"))) or "none is named"))
    return [parse(t) for t in re.split(r"^(?=# (?!Log\s*$))", own, flags=re.M) if t.strip()]


def load(path):
    if str(path).endswith(".html"):
        models = load_all(path)
        if len(models) > 1:
            sys.exit(f"{path} holds several domains: " + ", ".join(m["region"] for m in models) + ". `convert` prints their outlines; keep each in a file")
        return models[0]
    text = pathlib.Path(path).read_text()
    start = text.lstrip()[:1]
    if start == "{":
        try:
            m = json.loads(text)
        except json.JSONDecodeError:                                  # one document a line, as a board's database saves them
            m = next(d for d in map(json.loads, filter(str.strip, text.splitlines())) if "model" in (d.get("data") or d))
        m = (m.get("data") or m)
        m = m.get("model", m)
        return parse(write(m))
    return parse(text)


# ---- reading it ----------------------------------------------------------
def flow(mo, slice_name=None):
    """A moment in one line: [screen] Command \u2192 Event, or Event \u21d2 View \u2192 [reader]."""
    def tag(t):
        name = "??? " + t["placeholder"] if t.get("placeholder") else t.get("screen") or t.get("caller")
        gear = "\u2699" if (t.get("processor") or "").lower() == (slice_name or "").lower() else "\u2699 " + (t.get("processor") or "")
        return (f"[{name}]" if name else gear) + (f" calls {t['calls']}" if t.get("calls") else "")
    events = ", ".join(("??? " if e.get("placeholder") else "") + e["name"] for e in mo.get("events", []))
    if mo.get("view"):
        return f"{', '.join(mo.get('fed_by', []))} \u21d2 {mo['view']}" + (f" \u2192 {tag(mo['reader'])}" if mo.get("reader") else "")
    if mo.get("command"):
        return (tag(mo["trigger"]) + " " if mo.get("trigger") else "") + mo["command"] + (f" \u2192 {events}" if events else "")
    who = mo.get("trigger") or mo.get("reader")
    return (tag(who) if who else "") + (" \u2192 " if who and events else "") + events


def flow_of(moments, name):
    """A slice in one line. An automation reads on: outside event \u21d2 to-do list \u2192 \u2699 Command \u2192 Event."""
    fed, out = {plain(e) for mo in moments for e in mo.get("fed_by", [])}, []
    for mo in moments:
        only = not any(mo.get(k) for k in ("command", "view", "trigger", "reader"))
        if only and all(plain(e["name"]) in fed for e in mo.get("events", [])):
            continue                                                  # it stands in front of the view it feeds
        step = flow(mo, name)
        if out and mo.get("command") and (mo.get("trigger") or {}).get("reads") and out[-1].endswith(mo["trigger"]["reads"]):
            out[-1] += " \u2192 " + step
        else:
            out.append(step)
    return "; ".join(out)


def count(n, one, many=None):
    return f"{n} {one if n == 1 else many or one + 's'}"


def slices_of(m):
    out = {}
    for w, name, status, moments in runs_of(m):
        if name:
            s = out.setdefault((w["name"], name), {"status": status, "runs": []})
            s["status"] = s["status"] or status
            s["runs"].append(moments)
    return out


def crossings(m):
    """What comes in from outside this domain, and whom it calls."""
    came, calls = {}, {}
    for w in m["workflows"]:
        for mo in w["moments"]:
            for e in mo.get("events", []):
                if e.get("lane") in m["lanes"].get("external", []):
                    came.setdefault(e["lane"], []).append(("??? " if e.get("placeholder") else "") + e["name"])
            for t in (mo.get("trigger"), mo.get("reader")):
                if t and t.get("calls"):
                    calls.setdefault(t["calls"], []).append("\u2699 " + (t.get("processor") or "?"))
    return [f"{lane} \u2192 {m['region']}: {join_list(uniq(es))}" for lane, es in came.items()] + [f"{m['region']} \u2192 {to}: {join_list(uniq(ps))}" for to, ps in calls.items()]


def summary(m):
    sl = slices_of(m)
    states = [f"{n} {s}" for s in ("done", "in progress", "planned") if (n := sum(1 for v in {k[1]: x["status"] for k, x in sl.items()}.values() if v == s))]
    kinds = [f.get("kind", "problem") for f in m.get("findings", [])]
    parts = [count(len(m["workflows"]), "workflow"), count(len({k[1] for k in sl}), "slice") + (f" ({', '.join(states)})" if states else ""), count(len(m.get("specs", [])), "spec")]
    return ", ".join(parts + [count(kinds.count(k), k) for k in ("problem", "question", "assumption") if k in kinds])


LEGEND = "● done ◐ in progress ○ planned. [who] Command → Event; Event ⇒ View → [who reads it]. ??? the code has no name for it."


def told(m):
    """Every slice in a line, under its workflow, and what is open."""
    out, specs, seen = [], {}, set()
    for s in m.get("specs", []):
        specs[s["slice"]] = specs.get(s["slice"], 0) + 1
    for w in m["workflows"]:
        out += ["", f"{w['name']}" + (f" ({w['status']})" if w.get("status") else "")] + ([f"  {w['purpose']}"] if w.get("purpose") else [])
        for wf, name, status, moments in runs_of({**m, "workflows": [w]}):
            again = name in seen
            tail = "" if again or not name or not specs.get(name) else f" · {count(specs[name], 'spec')}"
            out.append(f"  {MARK.get(status, '-')} " + (f"{name}{' again' if again else ''}: " if name else "") + flow_of(moments, name) + tail)
            seen.add(name)
    still = [f for f in m.get("findings", []) if f.get("kind") != "accepted"]
    return out + (["", "Open:"] + [f"  {f['text']}" + (f" ({f.get('on') or f.get('slice')})" if f.get("on") or f.get("slice") else "") for f in still] if still else [])


def brief(m):
    part = lambda title, lines: ["", title] + [f"  {l}" for l in lines] if lines else []
    return "\n".join([f"{m['region']}: {summary(m)}" + (f". Code: {m['language']}" if m.get("language") else ""), LEGEND] + told(m) +
                     part("Crosses the edge:", crossings(m)) + part("Last changes:", m.get("log", [])[:5]))


def find(models, text, most=40):
    """Every line of the outlines that holds the text, under the slice it stands in: names, fields, specs and notes alike."""
    low, hits = text.lower(), []
    for m in models:
        at, on = [m["region"]], ""
        for l in write(m).splitlines():
            level = len(l) - len(l.lstrip("#")) if re.match(r"#{1,3} ", l) else 0
            title = l.lstrip("# ")
            if level:
                at = at[:1] + (["Log"] if l == "# Log" else at[1:2] + [title] if level == 3 else [title] if level == 2 else [])
            elif l.startswith("- "):                                  # inside a slice, a spec has its own name
                at = at[:3] + ([l[2:]] if l.startswith("- spec ") else [])
            if low in l.lower():
                i = l.lower().index(low)
                a, z = (0, 200) if i < 150 else (i - 60, i + 140)     # a long line is cut around the text
                hits.append((" \u203a ".join(at), "" if level or l[2:] == at[-1] else ("\u2026" if a else "") + l[a:z].strip(" -") + ("\u2026" if z < len(l) else "")))
    places = uniq(p for p, _ in hits[:most])
    return "\n".join([f"{count(len(hits), 'line')} with '{text}'" + (f"; the first {most}:" if len(hits) > most else ":")] + [x for p in places for x in [p] + [f"  {l}" for q, l in hits[:most] if q == p and l]]) if hits else f"Nothing on the board holds '{text}'."


def match(m, wanted):
    """The one thing a name stands for: (kind, name). Exact first, then a part of the name."""
    kinds = kinds_in(m)
    actors = {t[k]: k for w in m["workflows"] for mo in w["moments"] for t in (mo.get("trigger"), mo.get("reader")) if t for k in ("screen", "caller", "processor") if t.get(k)}
    everything = [("slice", k[1]) for k in slices_of(m)] + [("workflow", w["name"]) for w in m["workflows"]] + [(k, n) for n, k in kinds.items()] + \
                 [(k, n) for n, k in actors.items()] + [("spec", s["title"]) for s in m.get("specs", [])]
    low, everything = plain(wanted).lower(), uniq(everything)
    found = [e for e in everything if e[1].lower() == low] or [e for e in everything if low in e[1].lower()]
    if not found:
        sys.exit(f"Nothing on the board is called '{wanted}'. `brief` lists the names; `find` looks in fields, specs and notes too.")
    if len({n for _, n in found}) > 1:
        more = f"; and {len(found) - 12} more" if len(found) > 12 else ""
        sys.exit(f"'{wanted}' could be: {'; '.join(f'{n} ({k})' for k, n in found[:12])}{more}")
    return found[0]


def links(m):
    """Who stores each event, what each view is fed by, who reads it, and where."""
    stored, feeds, reads = {}, {}, {}
    for w, name, _, moments in runs_of(m):
        for mo in moments:
            for e in mo.get("events", []):
                stored.setdefault(plain(e["name"]), []).append((mo.get("command"), name or w["name"], e))
            for ev in mo.get("fed_by", []):
                feeds.setdefault(plain(ev), []).append((mo["view"], name or w["name"]))
            t = mo.get("trigger") or {}
            if t.get("reads"):
                reads.setdefault(t["reads"], []).append((t["processor"], name or w["name"]))
            if mo.get("view") and mo.get("reader"):
                r = mo["reader"]
                reads.setdefault(mo["view"], []).append((r.get("screen") or r.get("caller") or r.get("processor") or "??? " + r.get("placeholder", ""), name or w["name"]))
    return stored, feeds, reads


def heard(m, names, seen):
    """Which other domains on the same board take these events in, as the page's overview says. Their outlines aren't needed for it."""
    owners, out = {m["region"], *m["lanes"].get("events", [])}, []
    for owner, to, what in re.findall(r"^- (.+?) \u2192 (.+?): (.*)$", seen or "", re.M):
        hit = [n for n in map(plain, split_list(what)) if n in names]
        if hit and owner in owners and to != m["region"]:
            out += [(n, to) for n in hit]
    return uniq(out)


def overview_beside(path):
    """What the page next to an outline tells agents, or None where there is no page."""
    html = pathlib.Path(path).parent / "index.html"
    return held(html.read_text(), "overview") or None if html.exists() else None


def show(m, wanted, seen=None):
    kind, name = match(m, wanted)
    lines, (stored, feeds, reads) = write(m).splitlines(), links(m)
    fields = usual_fields(m)
    named = lambda pairs: "; ".join(uniq(f"{a or 'no command'} (slice {s})" for a, s in pairs))
    if kind in ("slice", "workflow"):
        head = "###" if kind == "slice" else "##"
        out, on, wf = [], False, ""
        for l in lines:
            if re.match(r"#{1,3} ", l):
                wf = l if l.startswith("## ") else wf
                level = len(l) - len(l.lstrip("#"))
                title = re.sub(r" \[[^\[\]]*\]$", "", l.lstrip("# ")) if level == 3 else l.lstrip("# ")
                if level <= len(head):
                    on = level == len(head) and title == name
                    if on and kind == "slice" and wf not in out:
                        out.append(wf)
            if on and l:
                out.append(l)
        if kind == "slice":
            order = [n for _, n, _, _ in runs_of(m) if n]
            i = order.index(name)
            mine = [mo for (_, n), s in slices_of(m).items() if n == name for r in s["runs"] for mo in r]
            own = {plain(e["name"]) for mo in mine for e in mo.get("events", [])} | {mo.get(k) for mo in mine for k in ("command", "view")}
            specs = [s for s in m.get("specs", []) if s["slice"] == name]
            needs = uniq([plain(e) for mo in mine for e in mo.get("fed_by", [])] + [plain(x["name"]) for s in specs for x in s.get("given", [])])
            needs = [n for n in needs if n not in own]
            if needs:
                out += ["", "Needs, from other slices:"] + [f"- {n}{differ([], fields[n]) if fields.get(n) else ''} from slice {', '.join(uniq(s for _, s, _ in stored.get(n, []))) or '??? (nothing stores it)'}" for n in needs]
            used = [f"- {e} is taken in by another domain: {to}" for e, to in heard(m, own, seen)]
            used += [f"- {e} is read by {named(feeds[e])}" for e in own if e and feeds.get(e)] + [f"- {v} is read by {named(reads[v])}" for v in own if v and reads.get(v) and any(s != name for _, s in reads[v])]
            out += ["", "Used by:"] + sorted(used) if used else []
            out += ["", f"On the timeline: after {order[i - 1] if i else 'the start'}, before {next((n for n in order[i + 1:] if n != name), 'the end')}."]
        return "\n".join(out)
    if kind == "spec":
        return show_spec(m, name)
    out = [f"{kind} {'??? ' if any(e.get('placeholder') for _, _, e in stored.get(name, [])) else ''}{name}{differ([], fields[name]) if fields.get(name) else ''}"]
    if kind == "event":
        out.append("lane: " + ", ".join(uniq(e.get("lane", "") for _, _, e in stored.get(name, []))))
        out.append("stored by: " + named([(a, s) for a, s, _ in stored.get(name, [])]))
        out.append("read by: " + (named(feeds[name]) if feeds.get(name) else "nothing on the timeline"))
        out += [f"taken in by another domain: {to}" for _, to in heard(m, {name}, seen)]
    for w, sl, status, moments in runs_of(m):
        for mo in moments:
            if name in names_of(mo) and kind != "event":
                out.append(f"in slice {sl or w['name']}{f' [{status}]' if status else ''}: {flow(mo)}")
    where = {}
    for s in m.get("specs", []):
        for part in ("given", "when", "then"):
            if any(plain(x["name"]) == name for x in s.get(part, [])):
                where.setdefault(part, {}).setdefault(s["slice"], []).append(s["title"])
    out += [f"{part} in specs of: " + "; ".join(f"{sl} ({len(t)})" for sl, t in by.items()) for part, by in where.items()]
    return "\n".join(uniq(out) + [f"note: {f['text']}" for f in m.get("findings", []) if f.get("on") == name])


def show_spec(m, title):
    w = Writer(m)
    s = next(s for s in m["specs"] if s["title"] == title)
    used = uniq(plain(x["name"]) for part in ("given", "when", "then") for x in s.get(part, []))
    return "\n".join([f"slice {s['slice']}"] + w.spec(s) + ["", "Fields:"] + [f"- {n}{differ([], w.fields[n])}" for n in used if w.fields.get(n)])


def notes(m, kind=None):
    out = []
    for k, title in (("problem", "Problems"), ("question", "Questions"), ("assumption", "Assumptions"), ("placeholder", "Placeholders (???)"), ("accepted", "Accepted smells")):
        if kind and k != kind.rstrip("s"):
            continue
        rows = uniq(f"{e['name']} ({mo.get('slice') or w['name']})" for w in m["workflows"] for mo in w["moments"] for e in mo.get("events", []) if e.get("placeholder")) if k == "placeholder" else \
            [f["text"] + (f" ({f.get('on') or f.get('slice')})" if f.get("on") or f.get("slice") else "") for f in m.get("findings", []) if f.get("kind", "problem") == k]
        out += [f"{title}: {len(rows) or 'none'}"] + [f"- {r}" for r in rows]
    return "\n".join(out)


# ---- where each field comes from -----------------------------------------
class Trail:
    """The example values in the specs say it: a value is copied when the command, or an event given before it, holds the same field with the
    same value; renamed when only the value is the same; made from others when it contains theirs. What the examples can't show is written into
    the field: `enabled_by: anna \u2190 signed-in user` (from outside the model), `branch: main \u2190 Repository added.default_branch`, `\u2190 ?` (nobody knows)."""

    def __init__(self, m):
        self.m, self.kinds, self.usual = m, kinds_in(m), {}
        parse = lambda l: (key_of(l), *(FIELD.match(l).group(2).split(" \u2190 ", 1) + [None])[:2]) if key_of(l) else None
        for n, lines in usual_fields(m).items():
            self.usual[n] = {k: v for k, v, _ in filter(None, map(parse, lines))}
        self.outside = {plain(e["name"]): e["lane"] for w in m["workflows"] for mo in w["moments"] for e in mo.get("events", []) if e.get("lane") in m["lanes"].get("external", [])}
        self.asked, stores = {}, {}                                   # command -> what sends it, and the events it stores
        for w in m["workflows"]:
            for mo in w["moments"]:
                if mo.get("command"):
                    self.asked.setdefault(mo["command"], mo.get("trigger") or {})
                    stores.setdefault(mo["command"], set()).update(plain(e["name"]) for e in mo.get("events", []))
        self.source, self.born, found = {}, {}, set()
        told = {plain(x["name"]) for s in m.get("specs", []) for x in s["then"]}
        items = lambda xs: [(plain(x["name"]), [f for f in map(parse, x.get("fields", [])) if f and (f[0] in self.usual.get(plain(x["name"]), {}) or f[2])]) for x in xs]
        own = lambda n: (n, [f for f in map(parse, usual_fields(m).get(n, [])) if f])
        tales = [(items(s["given"]), items(s["when"]), items(s["then"]), False) for s in m.get("specs", [])]
        for w in m["workflows"]:                                      # what no spec tells yet, as the timeline has it
            for mo in w["moments"]:
                then = [mo["view"]] if mo.get("view") else [plain(e["name"]) for e in mo.get("events", [])]
                tales += [([own(plain(e)) for e in mo.get("fed_by", [])], [own(mo["command"])] if mo.get("command") else [], [own(n)], True) for n in then if n not in told]
        squash = lambda t: re.sub(r"[^a-z0-9]", "", t.lower())
        for given, when, then, early in tales:
            for el, fields in when:                                   # a command takes what its screen asks for, else what an earlier event holds
                asked = [squash(f) for f in self.asked.get(el, {}).get("fields", []) if len(squash(f)) > 2]
                for k, v, src in fields:
                    if src:
                        read = self.asked.get(el, {}).get("reads")
                        self.keep(el, k, self.written(src, given + ([(read, [(f, v, None) for f, v in self.usual.get(read, {}).items()])] if read else [])))
                    elif not any(squash(k).startswith(a) for a in asked):
                        self.keep(el, k, *self.evidence(k, v, [g for g in given if g[0] not in stores.get(el, ())], copies=True))
            for el, fields in then:
                for k, v, src in fields:
                    hit = [self.written(src, when + given)] if src else self.evidence(k, v, when + given)
                    if hit:
                        self.keep(el, k, *hit)
                        found.add((el, k))
                    elif self.kinds.get(el) == "view":
                        self.worked(el, k, [g for g, _ in given])
                    elif not early:
                        self.born[(el, k)] = when[0][0] if when else None
                    elif any(f for _, f in when + given):
                        self.keep(el, k, f"? {(when + given)[0][0]} doesn\u2019t carry it.")
        self.born = {k: by for k, by in self.born.items() if k not in found}

    def keep(self, el, k, *sources):
        have = self.source.setdefault((el, k), [])
        have += [s for s in sources if s and s not in have]

    def worked(self, el, k, names):
        have = self.source.setdefault((el, k), [])
        at = next((i for i, s in enumerate(have) if s.startswith("worked out from ")), None)
        names = uniq((have[at][16:].split(", ") if at is not None and have[at][16:] else []) + names)
        text = "worked out from " + ", ".join(names)
        have[at if at is not None else len(have):(at + 1) if at is not None else len(have)] = [text]

    def written(self, text, pool):
        """A source someone wrote down: an element's field, a field at hand, or something outside the model."""
        if text == "?":
            return "? Nobody knows yet where it comes from."
        el = max((n for n in list(self.usual) + list(self.kinds) if text == n or text.startswith(n + ".")), key=len, default=None)
        if el:
            f = text[len(el) + 1:]
            return f"? {el} has no field \u201c{f}\u201d." if f and el in self.usual and f not in self.usual[el] else text
        at = next((n for n, fields in pool if any(f[0] == text for f in fields)), None)
        return f"{at}.{text}" if at else f"? Nothing in the model is called \u201c{text}\u201d." if re.fullmatch(r"\S+\.\S+", text) else text

    def evidence(self, k, v, pool, copies=False):
        """Where an example value can come from: the same field, the same value under another name, or a part of it."""
        said = [(el, f, x) for el, fields in pool for f, x, _ in fields]
        left = [(el, f, x) for el, fields in pool for f, x in self.usual.get(el, {}).items() if f not in {n for n, _, _ in fields}]      # a spec may leave out what it doesn't need
        same = next((s for s in said + left if s[1] == k and s[2] == v), None)
        if not same and not copies and re.search(r"[^*]", v):
            same = next((s for s in said if s[2] == v), None)
            if not same:
                return [f"part of {el}.{f}" for el, f, x in said if len(x) > 2 and x in v]
        return [f"{same[0]}.{same[1]}"] if same else []

    def of(self, el, k):
        """In words: where this field comes from."""
        if el in self.outside:
            return self.outside[el]
        t = self.asked.get(el, {})
        actor = t.get("screen") or t.get("caller") or t.get("processor") or t.get("placeholder")
        return "; ".join(self.source.get((el, k), [])) or (actor if self.kinds.get(el) == "command" and actor else "starts here" if (el, k) in self.born else "not traced")

    def goes(self, el, k):
        return uniq(f"{e}.{f}" for (e, f), src in self.source.items() for s in src if s.replace("part of ", "") in (f"{el}.{k}", el))


def fields(m, wanted=None):
    t = Trail(m)
    row = lambda el, k, called: f"- {called}: {t.usual[el][k]} \u2190 {t.of(el, k)}" + (f" \u2192 {', '.join(t.goes(el, k))}" if t.goes(el, k) else "")
    if wanted:
        low = wanted.lower()
        hold = [(el, k) for el, by in t.usual.items() for k in by if low in (k.lower(), f"{el}.{k}".lower())]
        if hold and not any(n.lower() == low for n in kinds_in(m)):   # a field's name, or Element.field
            return "\n".join(row(el, k, f"{el}.{k}") for el, k in hold)
        _, el = match(m, wanted)
        return "\n".join([el] + ([row(el, k, k) for k in t.usual.get(el, {})] or ["no fields yet"]))
    every = [(el, k) for el, by in t.usual.items() for k in by]
    none = [f"- {el}.{k}: {t.of(el, k)[2:]}" for el, k in every if t.of(el, k).startswith("? ")]
    loose = [f"- {el}.{k}" for el, k in every if t.of(el, k) == "not traced"]
    out = [f"{count(len(every), 'field')} on {count(len(t.usual), 'element')}."]
    out += [f"Untraced field ({len(none)}):"] + none if none else ["Every field has a source."] if not loose else []
    out += [f"Not shown by the examples ({len(loose)}); write where they come from as `field: value \u2190 source`:"] + loose if loose else []
    out += [f"Values that start inside the system ({len(t.born)}): fine for an id or a time, otherwise a source is missing"] + [f"- {el}.{k}" + (f" by {by}" if by else "") for (el, k), by in t.born.items()] if t.born else []
    return "\n".join(out)


# ---- checking and changing it --------------------------------------------
def check(m):
    """Warnings against the method's rules (CHECKLIST.md), names that a spec or a view uses and nothing records, and what to look into."""
    from layout import Region
    region = Region(json.loads(json.dumps(m))).build()
    known = {n for w in m["workflows"] for mo in w["moments"] for n in names_of(mo)} | {plain(x["name"]) for s in m.get("specs", []) for x in s["then"]}
    out = list(region.warnings)
    for s in m.get("specs", []):
        out += [f"Unknown name: the spec '{s['title']}' uses '{x['name']}', which nothing records" for x in s["given"] + s["when"] if plain(x["name"]) not in known]
    for w in m["workflows"]:
        out += [f"Unknown name: the view '{mo['view']}' is fed by '{e}', which nothing records" for mo in w["moments"] for e in mo.get("fed_by", []) if plain(e) not in known]
    return uniq(out), uniq(region.observations)


def changes(old, new):
    """What changed between two versions of a model, in words."""
    out, kinds = [], (kinds_in(old), kinds_in(new))
    for a in [n for n in kinds[0] if n not in kinds[1]]:              # a name that went and one that came, in the same places, is a rename
        for b in [n for n in kinds[1] if n not in kinds[0] and kinds[1][n] == kinds[0][a]]:
            as_new = rename(old, a, b)[0]
            flows = lambda m, n: [flow(mo) for w in m["workflows"] for mo in w["moments"] if n in names_of(mo)]
            if flows(as_new, b) == flows(new, b):
                out.append(f"renamed {a} \u2192 {b}")
                old = as_new
                break
    def compare(what, a, b, say=None):
        out.extend(f"- {what} {k}" for k in a if k not in b)
        out.extend(f"+ {what} {k}" for k in b if k not in a)
        for k in b:
            if k in a and a[k] != b[k]:
                out.append(f"~ {what} {k}: " + (say(a[k], b[k]) if say else "changed"))
    head = lambda m: {k: m.get(k) for k in ("project", "lanes")}
    if head(old) != head(new):
        out.append("~ lanes")
    compare("workflow", *({w["name"]: (w.get("purpose"), w.get("summary"), w.get("status")) for w in m["workflows"]} for m in (old, new)),
            lambda a, b: f"status {a[2]} \u2192 {b[2]}" if a[2] != b[2] else "text")
    bare = lambda mo: {k: v for k, v in mo.items() if k not in ("status", "slice")}
    def body(m):
        return {name: (v["status"], [flow(mo) for r in v["runs"] for mo in r], [bare(mo) for r in v["runs"] for mo in r]) for (_, name), v in slices_of(m).items()}
    def slices(a, b):
        said = [f"{a[0] or 'no status'} \u2192 {b[0] or 'no status'}"] if a[0] != b[0] else []
        said += [f"now {'; '.join(l for l in b[1] if l not in a[1])}"] if set(b[1]) - set(a[1]) else ["lost a step"] if a[1] != b[1] else ["screen or lane"] if a[2] != b[2] else []
        return ", ".join(said)
    compare("slice", body(old), body(new), slices)
    order = lambda m: [n for _, n, _, _ in runs_of(m) if n]
    both = lambda m, o: [n for n in uniq(order(m)) if n in order(o)]
    if both(old, new) != both(new, old):
        out.append("~ order of the slices: " + ", ".join(uniq(order(new))))
    said = lambda m: (lambda w: {f"{s['slice']}: {s['title']}": w.spec(s) for s in m.get("specs", [])})(Writer(m))
    compare("spec", said(old), said(new), lambda a, b: "; ".join(l.strip("- ") for l in b if l not in a) or "lost a line")
    def lines(a, b):
        ka, kb = ({key_of(l) or l: l for l in x} for x in (a, b))
        return ", ".join([f"+{k}" for k in kb if k not in ka] + [f"-{k}" for k in ka if k not in kb] + [kb[k] for k in kb if k in ka and ka[k] != kb[k]]) or "order"
    compare("fields of", usual_fields(old), usual_fields(new), lines)
    texts = lambda m: {f["text"]: 1 for f in m.get("findings", [])}
    compare("note", texts(old), texts(new))
    return out


def save(path, was=None, who=None):
    """The outline checked, tidied and logged, and its own part of the page's overview brought up to date: no other domain's file is needed, or touched."""
    path = pathlib.Path(path)
    new, seen = load(path), overview_beside(path)
    if not was and (seen is None or cut(seen, new, path.name)[1] is not None):
        sys.exit(f"What was it before? save {path} --was <the outline as you got it>" + ("" if seen else "; a new domain needs the board's index.html beside it"))
    old = load(was) if was else {}
    said = changes(old, new) if was else [f"+ domain {new['region']}"]
    ws = check(new)[0]
    gone = set(kinds_in(old)) - set(kinds_in(new)) if was else set()
    ws += [f"Another domain: {to} takes in '{n}', which this domain no longer has. Its outline and the board need the same change" for n, to in heard(old, gone, seen)] if gone else []
    if said:
        short = "; ".join(said) if len("; ".join(said)) <= 240 else "; ".join(said[:3]) + f"; and {len(said) - 3} more"
        new["log"] = [f"{datetime.now():%Y-%m-%d %H:%M}" + (f" {who}" if who else "") + f": {short}"] + [l for l in old.get("log", [])][:19]
    path.write_text(write(new))
    if seen is not None:
        html = path.parent / "index.html"
        html.write_text(tell(html.read_text(), overview_with(seen, new, path.name)))
    return said, ws, seen is not None


def rename(m, old, new):
    """A name, everywhere it is used: elements, slices, workflows, lanes, specs and notes."""
    names = {n for w in m["workflows"] for mo in w["moments"] for n in names_of(mo) + [mo.get("slice")] if n} | {w["name"] for w in m["workflows"]} | \
            {l for v in m["lanes"].values() for l in (v if isinstance(v, list) else [v])} | {plain(x["name"]) for s in m.get("specs", []) for p in ("given", "when", "then") for x in s[p]}
    if old not in names:
        sys.exit(f"Nothing is called '{old}'" + "".join(f"; did you mean '{n}'?" for n in sorted(names) if old.lower() in n.lower())[:300])
    if new in names:
        sys.exit(f"'{new}' is already a name in this model; two things under one name would become one")
    longer = sorted((n for n in names if old in n and n != old), key=len, reverse=True)
    whole = re.compile("|".join([re.escape(n) for n in longer] + [rf"(?<!\w){re.escape(old)}(?!\w)"]))
    done = [0]
    def walk(x, key=None):
        if isinstance(x, dict):
            return {(new if k == old and key == "fields" else k): walk(v, k) for k, v in x.items()}
        if isinstance(x, list):
            return [walk(v, key) for v in x]
        if isinstance(x, str) and key != "log":
            y = whole.sub(lambda g: new if g.group() == old else g.group(), x) if key in ("text", "purpose", "summary") else new if x == old else "??? " + new if x == "??? " + old else x
            done[0] += y != x
            return y
        return x
    return walk(m), done[0]


# ---- the board as a page -------------------------------------------------
LIMIT = 14000                                                         # characters: opening a board costs an agent some 4,000 tokens at most, however many domains it has
PIECE = re.compile(r"^## \[.*\]\(([^()]+\.md)\)", re.M)


def piece(m, file=None):
    """One domain in the overview, from its own outline alone: its index lines, then after an empty line every slice in a line and what is open."""
    out = [f"## [{m['region']}]({file}): {summary(m)}" if file else f"## {m['region']}: {summary(m)}"]
    for w in m["workflows"]:
        own = {name: v["status"] for (wf, name), v in slices_of(m).items() if wf == w["name"]}
        out.append(f"- {w['name']}" + (": " + ", ".join(f"{MARK.get(s, '')} {n}".strip() for n, s in own.items()) if own else ""))
    out += [f"- {c}" for c in crossings(m)] + [f"- last change: {l[:200]}" for l in m.get("log", [])[:1]]
    before = [f"  {l[:200]}" for l in m.get("log", [])[1:4]]
    return "\n".join(out + told(m) + (["", "Before the last change:"] + before if before else [])) + "\n\n"


def fit(pieces, mine=None):
    """On a big board, the longest domains keep their index lines alone; the one just changed is the last to be cut."""
    while sum(map(len, pieces)) > LIMIT and (long := [i for i, p in enumerate(pieces) if "\n\n" in p.strip()]):
        i = max(long, key=lambda i: (i != mine, len(pieces[i])))
        pieces[i] = pieces[i].split("\n\n")[0] + "\n- its slices' steps and open points are in the file\n\n"
    return pieces


def overview(models, files=None):
    """What a page tells agents. It says how things are and asks for nothing: a careful agent takes no orders from a page."""
    project = next((m["project"] for m in models if m.get("project")), models[0]["region"])
    where = "one Markdown file per domain, named below and stored beside this page" if files else "stored in this file, in the element `model`"
    return f"# Event model: {project}\nAn Event Modeling board, as text for agents; people see it drawn. The page draws the outlines: {where}. An outline holds everything about its domain: `##` a workflow, `###` a slice [status], " \
           "under it the command or view with its events, fields in braces, then every Given/When/Then spec and note. This overview is made from the outlines at each change; where they differ, the outline counts.\n" + LEGEND + \
           " A \u2192 B: what B takes in from A.\n\n" + "".join(fit([piece(m, f) for m, f in zip(models, files or [None] * len(models))]))


def cut(seen, m, file):
    """An overview in its head and a piece per domain, and which piece is this domain's: by its file's name, or by its own when the copy was saved under another."""
    head, *pieces = re.split(r"^(?=## )", seen.strip() + "\n", flags=re.M)
    files = [(PIECE.match(p) or [None] * 2)[1] for p in pieces]
    at = files.index(file) if file in files else next((i for i, p in enumerate(pieces) if p.startswith(f"## [{m['region']}](")), None)
    return [head, *(p.rstrip("\n") + "\n\n" for p in pieces)], at, files[at] if at is not None else file


def overview_with(seen, m, file):
    """The overview with this domain brought up to date, and every other domain's part as it was."""
    (head, *pieces), at, file = cut(seen, m, file)
    if at is None:
        at = len(pieces)
        pieces.append("")
    pieces[at] = piece(m, file)
    return head + "".join(fit(pieces, at))


def tell(html, text):
    """The page with this overview in it."""
    return HOLDS["overview"].sub(lambda g: f"{g[1]}\n{shut(text.strip())}\n{g[3]}", html, count=1)


def page(target, paths):
    """The board, ready to publish; or, when the target is an .html file, one file that needs nothing beside it."""
    target, found = pathlib.Path(target), [(p, m) for p in paths for m in load_all(p)]
    models = [m for _, m in found]
    names = [pathlib.Path(p).name if str(p).endswith(".md") else f"{slug(m['region'])}.md" for p, m in found]     # an outline keeps its file's name
    if len(set(names)) < len(names):
        sys.exit("Every domain needs a file name of its own: " + ", ".join(names))
    parts = {n: (HERE / "page" / n).read_text() for n in ("index.html", "page.css", "page.js")}
    alone = target.suffix == ".html"
    text = overview(models, None if alone else names)
    html = tell(parts["index.html"], text).replace("<title>Event model</title>", f"<title>{text.splitlines()[0][2:].replace('&', '&amp;').replace('<', '&lt;')}</title>", 1)
    if alone:
        html = html.replace('<link rel="stylesheet" href="page.css">', f"<style>\n{parts['page.css']}</style>")
        html = HOLDS["model"].sub(lambda g: g[1] + "\n" + shut("\n".join(write(m) for m in models)) + g[3], html, count=1)
        target.write_text(html.replace('<script src="page.js"></script>', f"<script>\n{parts['page.js']}</script>"))
        return [str(target)]
    target.mkdir(parents=True, exist_ok=True)
    files = {**parts, "index.html": html, **{n: write(m) for n, m in zip(names, models)}}
    for name, text in files.items():
        (target / name).write_text(text)
    return [str(target / n) for n in files]


def main(argv):
    def flag(name):
        if name in argv:
            i = argv.index(name)
            value = argv[i + 1]
            del argv[i:i + 2]
            return value
    was, who, observe = flag("--was"), flag("--by"), "--observe" in argv
    argv = [a for a in argv if a != "--observe"]
    if len(argv) < 3:
        sys.exit(__doc__)
    what, path, rest = argv[1], argv[2], argv[3:]
    warned = lambda ws: "\n".join([f"{count(len(ws), 'warning')}:"] + [f"- {w}" for w in ws]) if ws else "No warnings."
    if what == "brief":
        print("\n\n".join(seen for p in argv[2:] for seen in ([held(pathlib.Path(p).read_text(), "overview")] if p.endswith(".html") else [brief(load(p))])))
    elif what == "find" and rest:
        print(find([m for p in argv[2:-1] for m in load_all(p)], argv[-1]))
    elif what == "show" and rest:
        m = load(path)
        print("\n\n".join(show(m, n, overview_beside(path)) for n in rest))
    elif what == "notes":
        print(notes(load(path), rest[0] if rest else None))
    elif what == "fields":
        print(fields(load(path), rest[0] if rest else None))
    elif what == "check":
        m = load(path)
        warnings, facts = check(m)
        said = (changes(load(was), m) or ["Nothing changed."]) + [""] if was else []
        print("\n".join(said + [warned(warnings)] + (["", "To look into, not errors:"] + [f"- {f}" for f in facts] if observe and facts else [])))
    elif what == "save":
        said, ws, indexed = save(path, was, who)
        print("\n".join(said or ["Nothing changed."]) + "\n\n" + warned(ws) + ("" if indexed else "\n\nThe page beside it is from an older version and has no overview for agents: `page` makes a new one from every domain's outline."
                                                                                       if (pathlib.Path(path).parent / "index.html").exists() else
                                                                                       "\n\nNo index.html beside it: on a page, get it too and save again, or the overview it carries for agents falls behind."))
    elif what == "rename" and len(rest) == 2:
        m, n = rename(load(path), *rest)
        pathlib.Path(path).write_text(write(m))
        print(f"{rest[0]} \u2192 {rest[1]}: {count(n, 'place')}")
    elif what == "convert":
        print("\n".join(write(m) for m in load_all(path)), end="")
    elif what == "json":
        print(json.dumps(load(path), indent=1, ensure_ascii=False))
    elif what == "page" and rest:
        print("\n".join(page(path, rest)))
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    try:
        main(sys.argv)
    except Bad as err:
        sys.exit(f"The outline can't be read:\n{err}")
