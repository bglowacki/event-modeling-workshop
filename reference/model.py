#!/usr/bin/env python3
"""Read and change an event model without loading all of it. The model is a Markdown outline (OUTLINE.md).

    python3 model.py brief BOARD [DOMAIN]...          what is on the board and what is going on, in every domain or in those: about a page each
    python3 model.py find BOARD TEXT                  every line that holds a text, and the slice it stands in
    python3 model.py show BOARD NAME...               one slice, workflow, element or spec, with what it needs from others and its lines in the file; by its name, one it had before, or its address on the page
    python3 model.py notes BOARD [KIND]...            what is unsettled. KIND: problem, question, assumption, placeholder or accepted; all of them without one. Also unnamed: what the code does without a name for it
    python3 model.py fields BOARD [NAME]...           where each field comes from, and which have no source, those on screens too; NAME is an element, a field, a screen or a slice
    python3 model.py template [PATTERN]               what a slice holds, to fill in: state change, state view, automation or translation; without a pattern, which one to take
    python3 model.py check BOARD [DOMAIN]...          warnings against the method's rules, and the ends without a match between the domains; with --observe, what to look into as well
    python3 model.py check FILE --was OLD             what changed in one outline since then, and what would stop a save
    python3 model.py open DIR FILE... [--version V]   a board's files, as they came from the artifact, whatever the copies are called: into DIR, under their own names, to ask them or to change them. A
                              copy of how they were stays with them. Of a long outline, cheaper to ask than to read, it lists the slices. When the board has changed meanwhile, the same again: an edit that is
                              in DIR is put on the newer files
    python3 model.py open DIR --published V           after a publish went through: what was saved in DIR is what the board has now, as version V
    python3 model.py check DIR                        of a DIR that `open` made: what a save of the edit in it would say; with no edit in it, what `check` says of any BOARD
    python3 model.py save DIR [--by WHO]              all outlines changed in DIR, or none of them, and what to publish then, over which version; --remove and --open as below
    python3 model.py save FILE --was OLD [--by WHO]   let the change through, tidy the file, add the change to its Log and to the overview in the page beside it
                              [--remove NAME]...      what is meant to go, whatever comes in its place: a thing that is gone and not named stops the save. Or a former name to forget
                              [--open NAME]...        a name that has to lead nowhere for now: one that leads nowhere since the change stops the save
    python3 model.py save FILE --was unknown          for an outline somebody changed without a save, when nobody has it as it was before that
    python3 model.py save FILE [--by WHO]             the same for a new domain, which joins the overview in the page beside it
    python3 model.py rename FILE OLD NEW              a name, everywhere it is used; the Log keeps the old one of what a link can lead to. Or a field's: Element.field on that element, a field alone wherever it is
    python3 model.py rename DIR OLD NEW               the same in all the outlines there, or in none: an event at both ends, a domain, a person or a system wherever the others name it
    python3 model.py mark DIR|FILE SLICE... STATE     what is built by now: planned, in progress or done, for these slices, each at every place where it stands. All of them, or none
    python3 model.py signs BOARD                      what each `???` of a domain read out of code becomes on a board from before 0.73; it changes nothing
    python3 model.py sign DIR|FILE NAME... WHAT       what stands before these cards from now on: unnamed (`~`), known (nothing) or unknown (`???`). All of them, or none
    python3 model.py convert FILE... [--out DIR]      the outline of a model kept as JSON, or of every region of a Whiteboard: from its saved model, or without one from its elements; printed, or a file each in DIR
    python3 model.py json FILE                        print the model as JSON, as layout.py takes it
    python3 model.py page DIR FILE... [--title T]     the board as a page, with each domain's outline beside it, ready to publish. Without a title it is called `Event model: <project>`, which is how a project's board is found
    python3 model.py page FILE.html FILE...           the same as one file, to open in a browser

FILE is a domain's outline (.md), a model as JSON, `event-models` as a Whiteboard's database gave it (a file, or a folder of them), or a board made as one .html file.
`save`, `rename`, `mark` and `sign` change outlines, and nothing else.
BOARD is one FILE, several, or a DIR with a board's files: the outlines that its index.html names, and new ones. An answer says what it couldn't look into. What isn't in the outlines
that were asked about is looked for in the others beside them that index.html names.
`brief index.html` prints the overview a page carries for agents: every domain at once.
With one file, `check` and `save` also compare it with the outlines beside it that the page's index.html names.
`tours.md` beside the outlines holds the tours written for a board (PAGE.md -> A tour). The page keeps them: `open` writes that file, and `save`, `check` and `page` take it along.
"""
import itertools
import json
import os
import pathlib
import re
import sys
import unicodedata
import zlib
from datetime import datetime

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from read_back import documents, is_json  # noqa: E402

VERSION = "0.75.3"                                                    # this plugin's, as plugin.json has it. A page names the version that made it, its overview the one that wrote it last, and an outline's Log each that saved it
MARK = {"planned": "\u25cb", "in progress": "\u25d0", "done": "\u25cf"}
NOTES = {"! ": "problem", "? ": "question", "Assumed:": "assumption", "Accepted:": "accepted"}
ONCE = ("project", "language", "replaces", "page", "timeline")
KEY = r"[\w.\[\]-]+"
FIELD = re.compile(rf"({KEY}):\s*(.*)$", re.S)
SIGNS = {"??? ": "placeholder", "~ ": "unnamed"}                      # before a name: nobody knows yet what it is; and: the code does it, but not under this name
sign_in = lambda name: next((s for s in SIGNS if name.startswith(s)), "")
plain = lambda name: name[len(sign_in(name)):]
signed = lambda name: {SIGNS[sign_in(name)]: True} if sign_in(name) else {}      # the sign of a name, as a model keeps it
sign_of = lambda x: next((s for s, k in SIGNS.items() if x.get(k)), "")      # and back
unsigned = lambda text: re.sub(r"(?<![^\s\[])(?:\?\?\?|~) ", "", text)      # a line of an overview without them
kind_of = lambda t: next((k for k in ("screen", "caller", "processor") if t.get(k)), t.get("kind", "screen"))      # who or what sends or reads there, also of a `???`, whose name stands under "placeholder"
gear_of = lambda t: t.get("processor") or (t["placeholder"] if t.get("kind") == "processor" and t.get("placeholder") else None)      # what an automation is called, also a `???`; None for anybody else
who_is = lambda t: t.get(kind_of(t)) or "??? " + t.get("placeholder", "")
uniq = lambda items: list(dict.fromkeys(items))
ARROW = r" \u2192(?: |$)"                                             # what stands between a former name and the one of now
YOURS = "- ? <<yours: {}>>"                                           # an edit's words where the board's stand in the same place (merge.py): a line without a meaning, so that no save gets past it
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


def former_in(text):
    """`Order taken \u2192 Order accepted` as the two names; two empty ones when it says something else."""
    try:
        was, rest, _ = take_name(text.strip(), [r" \u2192 "])
        now, left, _ = take_name(rest[2:].strip(), []) if rest.startswith("\u2192 ") else ("", "", False)
    except ValueError:                                                # a quote that isn't closed
        return "", ""
    return (was, now) if was and now and not left else ("", "")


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
    if merge(base, parts) != lines or len(less) > (len(lines) or 2) or less and lines == ["none"]:      # `{only none}`: there is nothing, however few fields that has
        parts = lines
        head = "only "
    else:
        head = ""
    safe = [p if split_fields(p) == [p] and "}" not in p else json.dumps(p, ensure_ascii=False) for p in parts]
    text = ", ".join(safe)
    if split_fields(text) != parts:
        text = ", ".join(json.dumps(p, ensure_ascii=False) for p in parts)
    return " {" + (head + text).strip() + "}"


def has_none(x, m):
    """Whether a scenario leaves out every field this thing has. A model from before 0.34 has an empty list where nobody filled them in, and none beside its elements."""
    return x.get("fields") == [] and plain(x["name"]) in m.get("fields", {})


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


NOT_A_WORD = {                                                        # what people and agents call things that the outline has another word for, or none
    "automation policy saga reactor worker job gear \u2699 service scheduler": "an automation is `processor <name> reads <to-do list>`, under the command it sends",
    "wireframe page ui mockup form dialog button": "that is `screen <name> (<person>): <field>, <field> [<button>]`",
    "readmodel read projection query list report todo to-do": "that is a `view`",
    "actor user person role trigger api": "who sends a command stands under it: `screen <name> (<person>)`, `caller <name>` or `processor <name> reads <view>`",
    "note question hotspot todo: comment decision": "a note starts with `? `, `! Gap: `, `Assumed: ` or `Accepted: `, and stands under what it is about",
    "scenario gwt test example given when then": "that is `spec <title>` at the margin, with `given`, `when` and `then` under it",
    "arrow link connection flow edge": "an arrow isn't written: it follows from what stands under what, and from `from <event>` and `reads <view>`",
    "journey storyline story": "a journey isn't written: the page follows the arrows",
    "slice step feature": "a slice is a heading: `### <name> [planned]`", "workflow chapter process": "a workflow is a heading: `## <name>`",
    "spec command view": "it stands at the margin, and what belongs to it stands under it",
    "external webhook translation": "what another system tells is `event <name> (<system>)`, with the system in `outside:` or `third parties:`",
}


MISREAD = {                                                           # a reading error -> the words that can stand there
    r"'(.+?)' is not one of command, view": ("command", "view", "event", "screen", "caller", "processor", "spec"),
    r"a spec has given, when and then, not '(.+?)'": ("given", "when", "then"),
    r"'(.+?)' can't stand here": ("from", "event", "screen", "caller", "processor"),
}


SLICE = re.compile(r"### (.*?)(?: \[(planned|in progress|done|[^\[\]]*)\])?$")      # a slice's heading: its name, its state
# What stands in the file in one piece, up to the next line of its rank or a higher one. A head is what a workflow says of itself, before its slices; 1 is the domain's name and its Log.
RANKS = {"head": 0, "workflow": 2, "slice": 3, "spec": 4, "fields": 5}


def advised(said):
    """A reading error with what to write instead under its lines. The page complains in the same words as `parse` (page.js), and only the script adds this."""
    def instead(line):
        if re.search(r"expected a heading.*: #{4,} ", line):
            return "a heading has one to three #: `##` a workflow, `###` a slice. A spec is a line under its slice: `- spec <title>`"
        if re.search(r"expected a heading.*: (\?|!|Assumed:|Accepted:) ", line):
            return "a note is a list line too: `- ? <question>`, `- Assumed: <what>`"
        word, words = next(((found[1], words) for sign, words in MISREAD.items() for found in [re.search(sign, line)] if found), ("", ()))
        low = word.lower().strip(":*_`")
        if low in words:
            return f"write it as `{low}`"
        return next((why for many, why in NOT_A_WORD.items() if low in many.split()), "") or meant(word, words)[2:] if word else ""
    return "\n".join(l for line in said.splitlines() for l in (line, "    " + instead(line)) if l.strip())


def parse(text, slips=None, at=None):
    """The model as layout.py takes it: workflows of moments, specs with their fields in full, findings; and `fields`, each element's usual ones, and `log`. Into `slips` goes, as
    (line, what), whatever the text says and the model can't hold or takes for something else: written back, the outline would have lost or changed it. Into `at`, as (line, rank, name),
    where things stand (RANKS): each heading, each line at the margin, which has a name only when it is a spec, and each element's fields."""
    m = {"region": "", "lanes": {"roles": [], "events": [], "external": []}, "workflows": [], "specs": [], "findings": [], "fields": {}, "log": [], "formerly": {}}
    wf = sl = moment = spec = actor = None
    level_of, bad, where, in_log = [], [], None, False
    lanes = m["lanes"]
    known = {"people": "roles", "events": "events", "outside": "external", "third parties": "third"}
    slip = lambda why, line=None: slips is not None and slips.append((line or n, why))
    stands = lambda rank, name=None: at is not None and at.append((n, rank, name))

    def braces(s):
        quoted = re.match(r'(?:(?:event|command|view) )?"(?:[^"\\]|\\.)*"', s)
        at = s.find(" {", quoted.end() if quoted else 0)
        return (s[:at], s[at + 2:-1]) if at >= 0 and s.endswith("}") else (s, None)

    def once(name, fields, line=None):
        keys = [k for k in map(key_of, fields) if k]
        for k in uniq(k for k in keys if keys.count(k) > 1):
            slip(f"'{name}' has the field '{k}' twice here, and one stays", line)
        source = ""
        for f in fields:                                              # `fee: 24 \u2190 due_day, daily_price`: the second would become a field of its own
            if source and re.fullmatch(KEY, f):
                slip(f"a comma ends a source, so '{f}' would be a field of '{name}'. When it belongs to the source, leave the comma out: `\u2190 {source} and {f}`", line)
            source = f.split(" \u2190 ", 1)[1] if " \u2190 " in f else source if re.fullmatch(KEY, f) else ""

    def declare(name, inner):
        if inner is not None:
            own = split_fields(inner)
            stands(RANKS["fields"], name)
            once(name, own)
            if sorted(m["fields"].get(name, own)) != sorted(own):
                slip(f"the fields of '{name}' stand at an earlier place already. They stand once: write them all there")
            m["fields"][name] = own

    def bracketed(name, quoted, what):                                # brackets that name no lane become a part of the name, and what stands there goes to another lane
        got = not quoted and re.search(r" \((.*)\)$", name)
        if got:
            slip(f"({got.group(1)}) is none of {what}. List it there, or put the whole name in double quotes when the brackets belong to it")

    def lane(rest, quoted, allowed, default):
        got = re.fullmatch(r"\((.*)\)", rest)
        return got.group(1) if got and (quoted or got.group(1) in allowed) else default

    def event(body):
        head, inner = braces(body)
        name, rest, quoted = take_name(head, [rf" \((?:{'|'.join(map(re.escape, lanes['events'] + lanes['external'])) or '.^'})\)$"])
        bracketed(name, quoted, "`events:`, `outside:` and `third parties:`")
        e = {"name": plain(name), "lane": lane(rest, quoted, lanes["events"] + lanes["external"], (lanes["events"] or [m["region"]])[0])}
        e.update(signed(name))
        declare(e["name"], inner)
        return e

    def who(kind, body):
        known = "|".join(map(re.escape, lanes["roles"] + [lanes.get("processors", "")])) or ".^"
        ends = [r": ", r" \[", rf" \((?:{known})\)"]
        if kind == "processor":
            ends += [r" reads ", r" calls "]
        name, rest, quoted = take_name(body, ends)
        bracketed(name, quoted, "`people:`")
        t = {"placeholder": plain(name), **({"kind": kind} if kind != "screen" else {})} if name.startswith("??? ") else {kind: plain(name), **signed(name)}
        role = re.match(rf"\(({known}|[^()]*)\)\s*", rest)             # a lane can have brackets of its own: Ordering (system)
        if role:
            t["role"], rest = role.group(1), rest[role.end():]
        for word in ("reads", "calls"):
            if rest.startswith(word + " "):
                t[word], rest, _ = take_name(rest[6:], [r": ", r" \[", r" calls "])
                t[word] = plain(t[word])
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
        return {"name": plain(name) if name.startswith("~ ") else name, "_kind": kind, "_with": inner, "_at": n}

    for n, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("<!--"):
            if line:
                slip("a comment doesn't stay in the file. Make it a note: `? \u2026` or `Assumed: \u2026`")
            continue
        try:
            if line.startswith("# "):
                stands(1)
                in_log = line == "# Log" and bool(m["region"])
                if not in_log and m["region"]:
                    raise Bad("a file holds one domain, and here starts another")
                if not in_log:
                    m["region"] = line[2:].strip()
                continue
            if not in_log and line.startswith(YOURS.split("{")[0]):
                slip("both sides of an edit changed this. The board's words stand, and yours are here. Settle it, and take this line out: " + line)
                continue
            if not in_log and re.search(r"<<[^<>]*>>", line):
                slip(f"a blank of the template is still there: {re.search(r'<<[^<>]*>>', line).group()}")
            if in_log:
                was, now = former_in(line[11:]) if line.startswith("- formerly ") else ("", "")
                if now:
                    m["formerly"][was] = uniq(m["formerly"].get(was, []) + [now])
                    continue
                if line.startswith("- formerly "):
                    slip("a former name says what it is called now: `- formerly <the old name> \u2192 <the new one>`")
                m["log"].append(line.lstrip("- "))
                continue
            if line.startswith("## "):
                wf = {"name": line[3:].strip(), "moments": []}
                stands(RANKS["workflow"], wf["name"])
                m["workflows"].append(wf)
                sl = moment = spec = where = None
                continue
            if line.startswith("### "):
                got = SLICE.match(line)
                if wf is None:
                    raise Bad("a slice (###) stands in a workflow (##)")
                sl, moment, spec, where = None if got.group(1) == LOOSE else {"slice": got.group(1).strip(), **({"status": got.group(2)} if got.group(2) else {})}, None, None, None
                stands(RANKS["slice"], sl and sl["slice"])
                if sl:
                    wf["moments"].append(dict(sl))                    # planned by name alone: a moment with nothing in it, until something stands there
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
            if not depth:
                stands(RANKS["spec"], body[5:] if body.startswith("spec ") else None)

            kind = next((k for p, k in NOTES.items() if body.startswith(p)), None)
            if kind:                                                  # a note is about the line it stands under
                f = {"kind": kind, "text": body}
                if depth and spec is not None:
                    slip("a note stands under a slice or an element. Under a scenario it would move" + (f" to '{where}'" if where else " to the slice"))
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
            if word == "formerly":
                raise Bad("a former name stands at the end of the file, under `# Log`")
            if wf is None:
                k, _, v = body.partition(": ")
                if k in ONCE and k in m or k == "system" and "processors" in lanes or k == "place" and "x" in m:
                    slip(f"a second `{k}:`, and one stays")
                if k in known:
                    lanes[known[k]] = uniq(lanes.get(known[k], []) + split_list(v))
                    third = lanes.get("third", [])                    # each has a lane for its events, as every outside system has, under those of `outside:`
                    lanes["external"] = uniq([l for l in lanes["external"] if l not in third] + third)
                elif k == "system":
                    lanes["processors"] = v
                elif k == "place":
                    m["x"], m["y"] = (int(p) for p in v.split())
                elif k in ONCE:
                    m[k] = v
                else:
                    raise Bad(f"'{k}' is not one of project, language, replaces, people, system, events, outside, third parties, place, page, timeline")
                continue
            if body.startswith("status: ") and sl is None:
                if wf.get("status"):
                    slip("a second status of this workflow, and one stays")
                wf["status"] = body[8:]
                continue
            if not rest:
                slip(f"`{word}` names nothing")
            if depth == 0:
                spec = actor = None
                if word in ("command", "view"):
                    head, inner = braces(rest)
                    head = json.loads(head) if head[:1] == '"' else head
                    where = plain(head)
                    moment = {**(sl or {}), word: where}
                    moment.update(signed(head))
                    declare(where, inner)
                elif word == "event":
                    moment = {**(sl or {}), "events": [event(rest)]}
                    where = moment["events"][0]["name"]
                elif word in ("screen", "caller", "processor"):
                    actor = who(word, rest)
                    moment = {**(sl or {}), "reader": actor}
                    where = actor.get(word) or actor.get("placeholder")
                elif word == "spec":
                    if sl is None:
                        raise Bad("a spec stands in a slice (###)")
                    spec = {"slice": sl["slice"], "_wf": wf["name"], "_at": n, "_end": None, "title": rest, "given": [], "when": [], "then": []}
                    m["specs"].append(spec)
                    continue
                else:
                    raise Bad(f"'{word}' is not one of command, view, event, screen, caller, processor, spec, or a note")
                if sl and wf["moments"][-1] == sl:
                    wf["moments"].pop()
                wf["moments"].append(moment)
                continue
            if spec is not None:
                if word not in ("given", "when", "then"):
                    raise Bad(f"a spec has given, when and then, not '{word}'")
                if word == "then":
                    end = "refused" if rest.startswith("refused") else "nothing" if rest in ("nothing", "no events") else "events"
                    if spec["_end"] and (spec["_end"] != end or end == "refused"):
                        slip("a scenario ends one way, and this one has ended already. Make it two scenarios")
                    spec["_end"] = end
                if word == "then" and rest.startswith("refused"):
                    spec["refused"] = rest[7:].lstrip(": ")
                    if not spec["refused"]:
                        slip("refused, but not why: `then refused: <why>`")
                elif rest not in ("nothing", "no events"):
                    spec[word].append(item(rest))
                continue
            if moment is None:
                raise Bad(f"'{word}' stands under a command, a view or a screen")
            if word == "image" and actor:
                src, _, size = rest.rpartition(" ")
                w, h = size.split("x")
                if actor.get("image"):
                    slip("a second image of this screen, and one stays")
                actor["image"] = {"src": src, "w": int(w), "h": int(h)}
            elif word in ("screen", "caller", "processor"):
                side = "reader" if moment.get("view") else "trigger"
                if moment.get(side) or "reader" in moment:
                    slip(f"{'this view is read' if side == 'reader' else 'this is sent'} by someone already, and a moment has one. For another, repeat the slice's heading with this moment and them")
                actor = who(word, rest)
                moment[side] = actor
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
                fed = json.loads(rest) if rest[:1] == '"' else plain(rest)
                if fed in moment.setdefault("fed_by", []):
                    slip(f"'{fed}' feeds this view already")
                moment["fed_by"].append(fed)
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
                kind, inner, at = x.pop("_kind"), x.pop("_with"), x.pop("_at")
                kind = kind or ("placeholder" if x["name"].startswith("??? ") else kinds.get(x["name"], "event"))
                if kind != "event":
                    x["kind"] = kind
                only = inner is not None and re.match(r"only(?: |$)", inner)
                parts, base = split_fields(inner[4:] if only else inner or ""), m["fields"].get(plain(x["name"]), [])
                once(x["name"], parts, at)
                for k in [p[1:] for p in parts if not only and re.fullmatch(rf"-{KEY}", p) and p[1:] not in map(key_of, base)]:
                    slip(f"'{x['name']}' has no field '{k}' to leave out" + meant(k, filter(None, map(key_of, base))), at)
                lines = parts if only else merge(base, parts)
                if lines or inner is not None and base:               # an empty list says that this scenario leaves them all out
                    x["fields"] = lines
        home, at = s.pop("_wf"), s.pop("_at")
        if not s.pop("_end"):
            slip(f"the scenario '{s['title']}' has no `then`. Say what comes of it: an event or a view, `then refused: <why>` or `then nothing`", at)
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


def flat(x, key=None):
    """A model with each text on one line and whole numbers, as an outline holds them; only a summary has lines. What was saved as JSON, or stands on a board, can have more."""
    if isinstance(x, dict):
        return {k: flat(v, k) for k, v in x.items() if k != "slice" or v}
    if isinstance(x, list):
        return [flat(v) for v in x]
    if isinstance(x, str) and "\n" in x and key != "summary":
        return " ".join(x.split())
    return round(x) if isinstance(x, float) else x


words_of = lambda note: re.sub(r"^(!|\?|Assumed:|Accepted:)\s*", "", note.strip())      # without the mark that says which kind it is


class Writer:
    def __init__(self, m):
        m = flat(m)
        self.m, self.fields, self.kinds = m, usual_fields(m), kinds_in(m)
        self.lanes = m["lanes"]
        self.told = set()                                             # elements whose fields are already written
        self.notes = [dict(f) for f in m.get("findings", []) if words_of(f["text"])]
        self.lost = []

    def note(self, f):
        head = next(p for p, k in NOTES.items() if k == f.get("kind", "problem"))
        return head.strip() + " " + words_of(f["text"])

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
        mark = sign_of(e) or sign_in(e["name"])
        if mark and text[:1] == '"':
            text, mark = json.dumps(mark + name, ensure_ascii=False), ""
        return f"event {mark}{text}" + ("" if e.get("lane", own) == own else f" ({e['lane']})") + self.braces(name)

    def who(self, t, pad, wf):
        kind = kind_of(t)
        name = t.get(kind) or t.get("placeholder", "")
        ends = [r": ", r" \[", r" \([^()]*\)", r" reads ", r" calls "]
        known = not t.get("role") or t["role"] in self.lanes.get("roles", []) + [self.lanes.get("processors")]
        label = sign_of(t) + name
        out = kind + " " + (quote(label, ends) if known else json.dumps(label, ensure_ascii=False))
        out += f" ({t['role']})" if t.get("role") else ""
        for w in ("reads", "calls"):
            out += f" {w} " + quote(t[w], [r": ", r" \[", r" calls "]) if t.get(w) else ""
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
            out.append(f"- {head} " + quote(sign_of(mo) + name, [r" \{"]) + self.braces(name))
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
        base = self.fields.get(plain(name), []) if plain(name) in self.kinds else []      # what only specs tell has no place on the timeline to write its fields once
        return text + (differ(base, x["fields"]) if x.get("fields") or has_none(x, self.m) else "")

    def spec(self, s):
        out = [f"- spec {s['title']}"]
        for part in ("given", "when", "then"):
            out += [f"  - {part} {self.item(x)}" for x in s.get(part, [])]
        if not s.get("then"):
            out.append(f"  - then refused: {s['refused']}" if s.get("refused") else "  - then nothing")
        return out

    def text(self):
        m, lanes, out = self.m, self.lanes, [f"# {self.m['region']}", ""]
        third = lanes.get("third", [])
        for key, value in (("project", m.get("project")), ("language", m.get("language")), ("replaces", m.get("replaces")), ("people", join_list(lanes.get("roles", []))), ("system", lanes.get("processors")),
                           ("events", join_list(lanes.get("events", []))), ("outside", join_list([l for l in lanes.get("external", []) if l not in third])), ("third parties", join_list(third)),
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
                body += ["", f"### {name}" + (f" [{status}]" if status else " []" if name.endswith("]") else "")]      # else its own brackets would be read as its status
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
        log = [f"- {l}" for l in m.get("log", [])] + [f"- formerly {quote(a, [ARROW])} \u2192 {quote(b, [])}" for a, bs in m.get("formerly", {}).items() for b in bs]
        log = ["", "# Log"] + log if log else []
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


# A page holds text for agents, the tours written for it, and in a one-file board the outlines, in script elements: people don't see them, a reader of the page's source does.
HOLDS = {i: re.compile(rf'(<script type="text/markdown" id="{i}">)(.*?)(</script>)', re.S) for i in ("overview", "model", "tours")}
shut = lambda text: text.replace("</", "<\\/").replace("<!--", "<\\!--")       # nothing in the text may end the element early
opened = lambda text: text.replace("<\\/", "</").replace("<\\!--", "<!--")
held = lambda html, i: opened((HOLDS[i].search(html) or [""] * 3)[2]).strip()
slots = lambda html: [i for i in HOLDS if HOLDS[i].search(html)]
with_tours = lambda html, text: HOLDS["tours"].sub(lambda g: f"{g[1]}\n{shut(text.strip())}\n{g[3]}" if text.strip() else g[1] + g[3], html, count=1)
WRAPPED = re.compile(r"<(untrusted-document-[\w-]+)>\n?(.*?)\n?</\1>", re.S)      # how a file of a board that others have written to comes, when it comes as text


OURS = tuple(map(int, VERSION.split(".")[:2]))                        # what a board goes by: a copy of the plugin with a lower number stops there. So the second number goes up only when a board holds something new, and any other release raises the third (test_model.py looks)
PAGE = (0, 73)                                                        # the version that last changed what the page shows: a board with an older page is offered the newer one


def stamps(html):
    """The versions of this plugin that a page names, as (0, 41): the one that made it, and the one that wrote its overview last. None where it says nothing: before 0.41.0."""
    made = re.search(r'<meta name="generator" content="event-modeling-workshop (\d+)\.(\d+)', html)
    return [made and tuple(map(int, made.groups())), wrote(held(html, "overview"))]


def wrote(seen):
    """The version that wrote an overview last."""
    found = re.search(r"Last written by event-modeling-workshop (\d+)\.(\d+)", seen.split("\n## ")[0])
    return found and tuple(map(int, found.groups()))


def fingerprint(text):
    """A short code worked out from an outline's text, whatever its line ends and blank lines. Every save leaves it in the overview, and the page works it out in the same way: an
    outline with another one was changed since, and no gate has seen the change."""
    lines = [re.sub(r"[ \t]+$", "", l) for l in re.split(r"\r?\n", text)]
    return f"{zlib.crc32(chr(10).join(filter(None, lines)).encode()):08x}"


# ---- a board that a later version of this plugin has written --------------
dotted = lambda version: ".".join(map(str, version))
latest = lambda found: max(filter(None, found), key=lambda a: a[0], default=None)      # of what `ahead` says of several; the first of them names the board, so a page goes before its outlines
ENTRY = re.compile(r"\d{4}-\d\d-\d\d \d\d:\d\d (?:(?:(?!: ).)* )?v(\d+)\.(\d+): ")      # an entry in a Log, `2026-12-26 19:08 event-model-edit v0.69: + slice Rate a dish`: since 0.69, it names the version that saved it


def ahead(text):
    """The version that has written a page or an outline, when it is a later one than this, and what the board or its domain is called; else None. An outline tells it in its Log, for it may come without
    the page."""
    log = re.split(r"^# Log\s*$", text, maxsplit=1, flags=re.M)[1:] if FRAME.search(text) or STEPS.search(text) else []
    found = [v for v in stamps(text) if v] or saved_by([l[2:] for l in "".join(log).splitlines()])
    return (max(found), domain_of(text)) if max(found, default=OURS) > OURS else None


def saved_by(log):
    """The versions that a Log names."""
    return [tuple(map(int, entry.groups())) for entry in map(ENTRY.match, log) if entry]


def ahead_at(paths):
    """The same for the files and folders that a command was given: a page, an outline and the page beside it, a folder of both, or the models that a Whiteboard keeps."""
    found = []
    for p in map(pathlib.Path, paths):
        page = p if p.suffix == ".html" else (p if p.is_dir() else p.parent) / "index.html"
        outlines = [*p.glob("*.md")] if p.is_dir() else [p] * (p.suffix == ".md")
        found += [ahead(f.read_text(encoding="utf-8", errors="replace")) for f in [page, *outlines] if f.is_file()]
        if not outlines and not page.is_file():
            try:
                found += [(v, m["region"]) for m in (saved(documents(p)) if is_json(p) else []) for v in saved_by(m.get("log", [])) if v > OURS]
            except (ValueError, AttributeError, TypeError, KeyError):      # no model: whoever reads it next says so
                pass
    return latest(found)


def update(home=HERE.parent):
    """How the user gets the newest version in the place of this copy. Its folder tells how it got here. An update anywhere else would leave it as it is, and of two plugins with one name the one that was
    installed in Claude Code hides the one from claude.ai."""
    if (home / "SKILL.md").is_file():
        return "this copy is a single skill that was uploaded to claude.ai and gets none, so remove it there under Customize > Skills, and add the plugin"
    if "/.gemini/config/plugins/" in home.as_posix():
        return "`agy plugin install https://github.com/bglowacki/event-modeling-workshop` in Antigravity"
    if "/.agents/plugins/" in home.as_posix():
        return "replace the workspace copy in `.agents/plugins/event-modeling-workshop` (or install globally with `agy plugin install https://github.com/bglowacki/event-modeling-workshop`)"
    at = re.search(r"/plugins/(?:cache/([^/]+)|synced)/", home.as_posix())
    code, web = f"`/plugin marketplace update {at and at[1] or 'event-modeling-workshop'}` in Claude Code", "*Check for updates* under Customize > Plugins on claude.ai"
    return f"{code}, or {web}, wherever it was added" if not at else code if at[1] else web


def behind(theirs):
    """That this plugin is older than a board, and what the user can do about it."""
    version, name = theirs
    return (f"'{name}'" if name else "This board") + f" was written by event-modeling-workshop {dotted(version)}, and this plugin is {VERSION}, an older one", \
        f"Tell the user that it needs an update: {update()}. (This copy is in {HERE.parent}.)"


def stop_behind(theirs):
    """An older version of this plugin would drop what a newer one has put on the board. So it stops, before anything is written."""
    if theirs:
        what, how = behind(theirs)
        sys.exit(f"{what}, which would drop what is new there. Nothing was changed.\n\n{how} Then do this again with the new copy's script, or in a new session. Until then leave the board as it is: "
                 "a change by hand, or its page made anew, would drop it just as well (PAGE.md -> An older plugin).")


def guard(*files):
    stop_behind(ahead_at(f for f in map(pathlib.Path, files) if f.exists()))


def spare(folder, names, given=()):
    """Stops before a file of the user's own is written over: a page that has no place for a model, what lies beside it, a Markdown file that is no outline. Claude says where a board goes, and nobody may
    have been asked about that. `given`: files that have been read as the board's by now."""
    from tours import NAME, parse as tours_of
    folder, given = pathlib.Path(folder), {pathlib.Path(g).resolve() for g in given}
    there = {n: (folder / n).read_text(encoding="utf-8", errors="replace") for n in {"index.html", *names} if (folder / n).is_file()}

    def ours(name, text):
        if name == NAME:
            return any(stops for _, stops in tours_of(text)[0])
        return domain_of(text) and (FRAME.search(text) or STEPS.search(text)) if name.endswith(".md") else slots(text if name.endswith(".html") else there.get("index.html", ""))
    theirs = [n for n in names if there.get(n, "").strip() and (folder / n).resolve() not in given and not ours(n, there[n])]
    if theirs:
        sys.exit(f"Nothing was written. {join_list(theirs)} in {folder} {'is' if len(theirs) == 1 else 'are'} no part of a board. Give a fresh folder, so that nothing of the user's is overwritten")


def guarded(*texts):
    stop_behind(latest(map(ahead, texts)))


def saved(docs):
    """The models among these documents: one as JSON, or the ones a Whiteboard keeps, a region each."""
    found = [d.get("data") or d for d in docs]
    return [m for m in (d.get("model", d) for d in found if isinstance(d, dict)) if isinstance(m, dict) and "workflows" in m]


outlines_in = lambda own: [t for t in re.split(r"^(?=# (?!Log\s*$))", own, flags=re.M) if t.strip()]      # the outlines in a board made as one file, each as text


def texts_in(path):
    """The outlines a file holds, as text: one, or several in a board made as one .html file."""
    text = pathlib.Path(path).read_text(encoding="utf-8")
    if not str(path).endswith(".html"):
        if WRAPPED.search(text):
            raise Bad(f"{path} came with tags around it, as some tools give a text that others have written to. `open <a fresh folder> FILE...` takes them off and gives each file its name. Then ask that folder")
        return [text]
    own = held(text, "model")
    if not own:
        sys.exit(f"{path} is the page; its outlines are the files beside it: " + (", ".join(PIECE.findall(held(text, "overview"))) or "none is named") + f". Give their folder: {pathlib.Path(path).parent}")
    return outlines_in(own)


def no_outline(folder):
    """What to say of a folder that holds no outline."""
    from edit import HOW
    named = PIECE.findall(overview_beside(pathlib.Path(folder) / "index.html") or "")
    return f"There is no outline in {'this folder' if str(folder) == '.' else folder}" + (f", only the page of a board with {join_list(named)}" if named else "") + f". {HOW.format(folder if named else '<a fresh folder>')}"


def load_all(path, slips=None):
    """The domains a file holds: one, or several in a board made as one .html file, or in what a Whiteboard's database keeps. `slips`: see parse."""
    if is_json(path):
        try:
            docs = [d for d in documents(path) if isinstance(d, dict) and isinstance(d.get("data") or {}, dict)]
        except (ValueError, AttributeError, TypeError):               # JSON of some other kind
            docs = []
        if not saved(docs):
            drawn = any((d.get("data") or {}).get("type") in ("shape", "text", "container", "arrow", "stroke", "image", "note", "table") for d in docs)
            sys.exit(f"{path} holds no model: these are a board's elements, and `convert` reads an outline back from them" if drawn else no_outline(path) if pathlib.Path(path).is_dir() else f"{path} holds no model")
        return [parse(write(m)) for m in saved(docs)]
    return [parse(t, slips) for t in texts_in(path)]


def together(models):
    """The domains of one board: each has a name of its own, because that is what the others call it."""
    twice = uniq(m["region"] for i, m in enumerate(models) if m["region"] in [x["region"] for x in models[:i]])
    if twice:
        sys.exit(f"Two outlines of one domain: {', '.join(twice)}. A copy kept for --was isn't one of the board's")
    return models


def load(path, slips=None):
    models = load_all(path, slips)
    if len(models) > 1:
        sys.exit(f"{path} holds several domains: " + ", ".join(m["region"] for m in models) + ". `convert {path} --out DIR` keeps each in a file of its own".replace("{path}", str(path)))
    return models[0]


def facts(m):
    """What a model says, fact by fact: to tell whether an outline holds all of it."""
    m = flat(m)
    out = {("workflow", w["name"], k, w[k]) for w in m["workflows"] for k in ("purpose", "status", "summary") if w.get(k)} | {(f.get("kind", "problem"), words_of(f["text"]) or f["text"]) for f in m.get("findings", [])}
    for w in m["workflows"]:
        for mo in w["moments"]:
            el, at = mo.get("command") or mo.get("view"), mo.get("slice")
            out |= {("in slice", n, at) for n in names_of(mo)} | {("stored by", plain(e["name"]), el, e.get("lane")) for e in mo.get("events", [])} | {("feeds", plain(e), el) for e in mo.get("fed_by", [])}
            for t in filter(None, (mo.get("trigger"), mo.get("reader"))):
                n = next((t[k] for k in ("screen", "caller", "processor", "placeholder") if t.get(k)), None)
                out |= {(k, n, t[k]) for k in ("role", "reads", "calls", "kind") if t.get(k)} | {(k, n, x) for k in ("fields", "actions") for x in t.get(k, [])}
    for s in m.get("specs", []):
        out |= {("spec", s["slice"], s["title"], part, plain(x["name"]), l) for part in ("given", "when", "then") for x in s.get(part, []) for l in [None, *x.get("fields", []), *["no fields"] * has_none(x, m)]}
        out |= {("spec", s["slice"], s["title"], "refused", s["refused"])} if s.get("refused") else set()
    kinds = kinds_in(m)                                               # the fields of something that isn't on the timeline have no place in an outline
    return out | {("field", n, l) for n, ls in m.get("fields", {}).items() if n in kinds for l in ls} | {("formerly", a, b) for a, bs in m.get("formerly", {}).items() for b in bs}


def written(m):
    """The outline of a model, and in words what of it the outline doesn't hold."""
    text = write(m)
    lost = sorted(facts(m) - facts(parse(text)), key=str)
    return text, "; ".join(" \u00b7 ".join(str(x) for x in f if x) for f in lost[:8]) + (f"; and {len(lost) - 8} more" if len(lost) > 8 else "")


def holds(m):
    """Whether an outline can say all that this model does. An event called `nothing` would read as none."""
    try:
        return not written(m)[1]
    except Bad:
        return False


def words(text):
    """Every word an outline says, without its Log and the words that are only its form."""
    text = re.sub(r"\\u([0-9a-fA-F]{4})", lambda g: chr(int(g[1], 16)), re.split(r"^# Log\s*$", text, flags=re.M)[0])
    return set(re.findall(r"\w+", re.sub(r"\\.", " ", text))) - set("no events nothing only not sliced yet".split())


def as_read(slips, name=""):
    """Text that wouldn't come through a save, in words."""
    return [f"{name}line {n}: {why}" for n, why in sorted(slips)]


def whole(paths):
    """[(file, model)] for every domain these files hold. A line that wouldn't come through stops it: whatever is made from such a file says less than the file does."""
    slips = {p: [] for p in paths}
    found = [(p, m) for p in paths for m in load_all(p, slips[p])]
    if any(slips.values()):
        sys.exit("\n".join(["Nothing was written, for these lines wouldn't come through:"] + [f"- {x}" for p in paths for x in as_read(slips[p], f"{pathlib.Path(p).name}, ")]))
    return found


def changeable(path):
    """The file, when it is an outline of its own. A page is made of outlines, and changed by changing them: those in it, or those beside it (texts_in)."""
    if str(path).endswith(".html"):
        texts_in(path)
        sys.exit(f"{pathlib.Path(path).name} is a whole board in one file. Take its outlines out with `convert {path} --out DIR`, save there what you change, and make the board again with `page`")
    return pathlib.Path(path)


def put(path, m, text=None):
    """The outline in its file. One that lost something isn't written: a thing the model says or, with the `text` it was read from, a word of that."""
    new, lost = written(m)
    lost = lost or text and ", ".join(sorted(words(text) - words(new)))
    if lost:
        sys.exit(f"{path} is as it was: writing it would lose {lost}. That is a mistake in model.py; change the file as text and report it")
    pathlib.Path(path).write_text(new, encoding="utf-8")


def convert(paths):
    """The outlines these files hold, as [(model, where it is from)], and what to know about them. A region of a Whiteboard comes from its saved model, and with the board's elements
    given too, what people changed by hand since is told. Only without a saved model is it read back from the elements (read_back.py). Give the board's order, `board/meta`, with them."""
    from layout import by_hand, group_id
    from read_back import El, in_legend, read_back, regions
    found, docs, notes = [], [], []

    def outline(m):                                                   # what doesn't come through is said, never dropped in silence
        text, lost = written(m)
        notes.extend([f"{m['region']}: not carried over as it was: {lost}"] if lost else [])
        return parse(text)
    for p in paths:
        if is_json(p):
            docs += documents(p)
        else:
            slips = []
            found += [(m, "") for m in load_all(p, slips)]
            notes += as_read(slips, f"{pathlib.Path(p).name}, not carried over as it was: ")
    found += [(outline(m), "from its saved model") for m in saved(docs)]
    known, data = {group_id(m["region"]) for m, _ in found}, [(d.get("id"), d.get("data") or {}) for d in docs]
    elements, order = {i: e for i, e in data if i and "type" in e}, next((e["order"] for _, e in data if isinstance(e.get("order"), list)), None)
    drawn, rest = regions(elements)
    by_script = lambda g: any(g in (e.get("groups") or []) for e in drawn[g].values())
    lacks = lambda m, left: [f"{m['region']}: on the board and not in the outline: {join_list(left)}"] if left else []
    for m in saved(docs):
        edits, own = by_hand(elements, order, m), drawn.get(group_id(m["region"]))
        notes += [f"{m['region']}: changed by hand on the board since, and not in the outline:", *(f"  {e}" for e in edits)] if edits else []
        notes += lacks(m, read_back(own, order)[1]) if own else []
    for g, own in drawn.items():
        if g in known:
            continue
        m, left, unsure = read_back(own, order)
        if m["region"] in [o["region"] for o, _ in found]:
            notes.append(f"{m['region']}: the board has two regions of this name; the second is here as {m['region']} (2)")
            m["region"] += " (2)"
        found.append((outline(m), "read back from its elements" + (f", because no saved model event-models/{g} was given" if by_script(g) else ", which an agent placed by hand: compare it with the board")))
        notes += [f"{m['region']}: {x}" for x in unsure] + lacks(m, left)
    words = lambda *kinds: list(dict.fromkeys(" ".join(e.text.split()) for e in (El(i, e, 0) for i, e in rest.items()) if e.text and (e.kind or e.type) in kinds))
    people, known = words("note"), {n for m, _ in found for n in kinds_in(m)}
    apart = [w for w in words("command", "event", "view", "placeholder", "problem", "question", "assumption", "accepted", "text", "shape") if plain(w) not in known and not in_legend(w)]
    if elements and not drawn:
        sys.exit("Nothing on this board was drawn by layout.py, nor placed in its notation: write its outline by hand (OUTLINE.md)")
    if not found:
        sys.exit("No model in " + ", ".join(map(str, paths)))
    notes += [f"Elsewhere on the board, so in no outline: {join_list(apart)}"] if apart else []
    return found, notes + ([f"Sticky notes people left on the board, not in any outline: {join_list(people)}"] if people else [])


# ---- what a command is asked about ---------------------------------------
def question_in(args, needs=False):
    """What a command is asked about, and its question: the arguments at the start that are files or folders here, and the rest. `needs`: there is always a question, so the last argument is
    one, whatever has its name here; None: there is never one, and what follows are domains of that board, so the files are only theirs. A folder without an outline that comes after something
    else is no board, but a name: somebody asks for `orders`, and here lies the code of that."""
    from edit import board_in
    n, last = next((i for i, a in enumerate(args) if not os.path.exists(a)), len(args)), len(args) - 1
    if 0 < last < n and (needs or needs is not None and os.path.isdir(args[last]) and not board_in(pathlib.Path(args[last]))[0]):
        n = last
    while needs is None and n > 1 and os.path.isdir(args[n - 1]) and not board_in(pathlib.Path(args[n - 1]))[0]:
        n -= 1
    file_like = [a for a in args[n:len(args) - (needs or 0)] if re.search(r"\.(md|html|json)$", a)]
    if needs is None and 0 < n < len(args) and not file_like:
        here = Around(args[:n]).mine
        named = {a: next(((f, m["region"]) for f, m in here if a.lower().lstrip("#") in [m["region"].lower(), *areas(m)]), None) for a in args[n:]}
        if all(named.values()):
            return uniq(f for f, _ in named.values()), uniq(r for _, r in named.values())
        sys.exit(f"'{next(a for a, x in named.items() if not x)}' is no domain in {join_list(args[:n])}. There are: {join_list(m['region'] for _, m in here)}.")
    if n == 0 and not re.search(r"[./\\]", args[0]):
        sys.exit(f"There is no file or folder '{args[0]}' here. First comes the board's folder or an outline, then what is asked.")
    if file_like or n == 0:
        sys.exit(f"There is no {[*args[:1] * (n == 0), *file_like][0]}")
    return args[:n], args[n:]


class Around:
    """The outlines a command is asked about, and what this computer knows around them.

    mine      [(file, model)]: those it is asked about, in the order they were given, a folder's in the order of its page
    rest      the same for the others on their board, which the page beside them names, as far as they are here
    board     what every domain shows at its edge (ends), in the board's order
    away      {domain: (its file, why nobody can look into it)}
    alone     nothing here tells what else is on the board
    folder    it was asked about whatever a folder holds. `copies`: the files there that are a second outline of a domain, `lost`: {file: why it can't be read}
    several   it was asked about more than one domain, even when only one of them is here: so each part of the answer says which domain it is about
    """

    def __init__(self, paths, slips=None, only=()):
        from edit import board_in
        self.mine, self.copies, self.lost, self.folder = [], [], {}, any(map(os.path.isdir, paths))
        for path in map(str, paths):
            names, copies = board_in(pathlib.Path(path)) if os.path.isdir(path) else ([], [])
            self.copies += copies
            for f in [str(pathlib.Path(path) / n) for n in names] or [path]:      # a folder without an outline may hold what a Whiteboard keeps, a file for each document (load_all)
                try:
                    self.mine += [(f, m) for m in load_all(f, None if slips is None else slips.setdefault(f, []))]
                except Bad as err:
                    self.lost[f] = err
        if not self.mine:
            raise Bad("\n".join(f"{pathlib.Path(f).name}, " * (self.folder or len(self.lost) > 1) + l for f, err in self.lost.items() for l in str(err).splitlines()))
        together([m for _, m in self.mine])
        self.rest, self.board, self.away, self.alone = beside(self.mine)
        if only:                                                      # of a file that holds several
            self.mine, others = ([x for x in self.mine if (x[1]["region"] in only) == asked] for asked in (True, False))
            self.rest += others
        for f in map(pathlib.Path, self.lost):                        # one that no page names
            if f.name not in [file for file, _ in self.away.values()]:
                self.away[domain_of(f.read_text(encoding="utf-8")) or f.name] = (f.name, "can't be read")
        self.several = len(self.mine) > 1 or self.folder and bool(self.away)

    def unread(self, what="looked into"):
        """What lies there or belongs to the board and wasn't looked into, in a line; empty when there is nothing."""
        name = lambda region, file: file if slug(region) == pathlib.Path(file).stem else f"{file} ({region})"
        gone, bad = ([name(r, file) for r, (file, why) in self.away.items() if why.startswith("can't") == broken] for broken in (False, True))
        says = "can't be read" + " (`check` says why)" * (what != "checked")
        why = ((gone, "isn't here", "aren't here"), (bad, says, says), (self.copies, "is a second outline of a domain", "are second outlines of a domain"))
        return " ".join(f"Not {what}, because {f'it {one}' if len(files) == 1 else f'they {many}'}: {join_list(files)}." for files, one, many in why if files)


quoted = lambda names: [f"'{n}'" for n in names]


def listed(names, word="or"):
    """Names in a sentence: `Order, Restaurant or Courier`."""
    return f"{', '.join(names[:-1])} {word} {names[-1]}" if len(names) > 1 else "".join(names)


# ---- reading it ----------------------------------------------------------
def flow(mo, slice_name=None):
    """A moment in one line: [screen] Command \u2192 Event, or Event \u21d2 View \u2192 [reader]."""
    def tag(t):
        name = kind_of(t) != "processor" and who_is(t)
        gear = "\u2699" if (t.get("processor") or "").lower() == (slice_name or "").lower() else "\u2699 " + "~ " * bool(t.get("unnamed")) + who_is(t)
        return (f"[{name}]" if name else gear) + (f" calls {t['calls']}" if t.get("calls") else "")
    events, own = ", ".join(sign_of(e) + e["name"] for e in mo.get("events", [])), sign_of(mo)
    if mo.get("view"):
        return f"{', '.join(mo.get('fed_by', []))} \u21d2 {own}{mo['view']}" + (f" \u2192 {tag(mo['reader'])}" if mo.get("reader") else "")
    if mo.get("command"):
        return (tag(mo["trigger"]) + " " if mo.get("trigger") else "") + own + mo["command"] + (f" \u2192 {events}" if events else "")
    who = mo.get("trigger") or mo.get("reader")
    return (tag(who) if who else "") + (" \u2192 " if who and events else "") + events


def flow_of(moments, name):
    """A slice in one line. An automation reads on: outside event \u21d2 to-do list \u2192 \u2699 Command \u2192 Event. So does one whose to-do list has a slice of its own, from the list on."""
    fed, out = {plain(e) for mo in moments for e in mo.get("fed_by", [])}, []
    for mo in moments:
        only = not any(mo.get(k) for k in ("command", "view", "trigger", "reader"))
        if only and all(plain(e["name"]) in fed for e in mo.get("events", [])):
            continue                                                  # it stands in front of the view it feeds
        step = flow(mo, name)
        reads = mo.get("command") and (mo.get("trigger") or {}).get("reads")
        if reads and out and out[-1].endswith(reads):
            out[-1] += " \u2192 " + step
        else:
            out.append(f"{reads} \u2192 {step}" if reads else step)      # the list has a slice of its own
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


def slices_in(m, w):
    """The slices of a workflow with their states, in a line."""
    return ", ".join(f"{MARK.get(v['status'], '')} {name}".strip() for (wf, name), v in slices_of(m).items() if wf == w["name"])


def summary(m):
    sl = slices_of(m)
    states = [f"{n} {s}" for s in ("done", "in progress", "planned") if (n := sum(1 for v in {k[1]: x["status"] for k, x in sl.items()}.values() if v == s))]
    kinds = [f.get("kind", "problem") for f in m.get("findings", [])]
    parts = [count(len(m["workflows"]), "workflow"), count(len({k[1] for k in sl}), "slice") + (f" ({', '.join(states)})" if states else ""), count(len(m.get("specs", [])), "spec")]
    return ", ".join(parts + [count(kinds.count(k), k) for k in ("problem", "question", "assumption") if k in kinds])


# ---- names that are nearly the same
bare = lambda name: re.sub(r"[\W_]+", "", name.lower())


def near(a, b):
    """Two names one slip of the pen apart: they differ in case, spaces or punctuation only, or in one letter more, less, other or swapped with the next. Two numbers are no slip,
    and of short words one letter makes another word: `date` and `rate`."""
    a, b = sorted((bare(a), bare(b)), key=len)
    if a == b:
        return True
    i = next((i for i, (c, d) in enumerate(zip(a, b)) if c != d), len(a))
    if len(a) < 3 or b[i].isdigit():
        return False
    return a[i:] == b[i + 1:] or len(a) == len(b) > 3 and (len(a) > 4 and a[i + 1:] == b[i + 1:] or a[i:i + 2] == b[i:i + 2][::-1] and a[i + 2:] == b[i + 2:])


def meant(name, names):
    """What someone who wrote this name may have meant, as the end of a sentence."""
    like = next((n for n in names if n != name and near(name, n)), None)
    return f"; did you mean '{like}'?" if like else ""


# ---- both ends of what crosses, from one domain to another or to a system without an outline here: a third party when an outline says so, else no more than *not modeled here*
AHEAD = {"planned": "\u25cb ", "in progress": "\u25d0 "}               # before what crosses, until the slice it stands in is done
ARROW_RULES = {"event": ("Event nobody sends", "Field nobody sends"), "call": ("Call nobody takes", "Call nobody makes")}      # the ends without a match that an arrow carries


def by_hand(m, t):
    """Who calls here, when that is one of `people:`, and so no system, whatever else has the name."""
    return next((n for n in (t.get("role"), t.get("caller")) if n in m["lanes"].get("roles", [])), None)


def ends(m):
    """What a domain shows at its edge. `names`: what others may call it, its own name first, then its parts'. `records`: the events it stores, those that only a
    scenario's outcome tells included, with the names of their fields; `stored`: where, as (slice, workflow, mark). `crosses`: (kind, the other's name, what, its fields'
    names, slice, workflow, mark). The kinds: an `event` taken in, a \u2699 that `calls`, an outside caller of a `command`, and one that reads a `view`. `people`: who works
    here, with each place they do, as (screen, slice, workflow, mark); a caller who is one of `people:` has no screen, so there it is the command or the view. `third`: the
    systems this outline says somebody else runs."""
    beside, told, status = m.get("fields", {}), usual_fields({**m, "fields": {}}), {k: v["status"] for k, v in slices_of(m).items()}
    keys = lambda n: uniq(k for k in map(key_of, beside.get(n, []) + told.get(n, [])) if k)       # a field may stand in a scenario only
    names = uniq([m["region"]] + [re.sub(r" \(from code\)$", "", l) for l in m["lanes"].get("events", [])])
    records, stored, crosses, people = {}, {}, [], {p: [] for p in m["lanes"].get("roles", [])}
    place = lambda sl, wf: (sl, wf, AHEAD.get(status.get((wf, sl)), ""))
    for w, sl, _, moments in runs_of(m):
        at = place(sl, w["name"])
        for mo in moments:
            for e in mo.get("events", []):
                if e.get("lane") in m["lanes"].get("external", []):
                    crosses.append(("event", e["lane"], ("??? " if e.get("placeholder") else "") + e["name"], keys(e["name"]), *at))
                else:
                    records[e["name"]] = keys(e["name"])
                    stored.setdefault(e["name"], []).append(at)
            for t in (mo.get("trigger") or {}, mo.get("reader") or {}):
                if t.get("calls"):
                    crosses.append(("calls", t["calls"], "\u2699 " + (gear_of(t) or "?"), [], *at))
                if t.get("caller"):                                   # before there are commands, its route has to do
                    kind, person = "view" if mo.get("view") else "command", by_hand(m, t)
                    what = mo.get(kind) or (t.get("fields") or ["?"])[0]
                    if person:                                        # who calls by hand is no system
                        people[person].append((what, *at))
                    else:
                        crosses.append((kind, t["caller"], what, [], *at))
                if t.get("role") not in (None, "", m["lanes"].get("processors")) and (t.get("screen") or t.get("placeholder") and kind_of(t) != "processor"):
                    people.setdefault(t["role"], []).append((who_is(t), *at))
    for s in m.get("specs", []):
        for x in s["then"] if s["when"] else []:
            records.setdefault(plain(x["name"]), keys(plain(x["name"])))
            stored.setdefault(plain(x["name"]), []).append(place(s["slice"], s.get("workflow") or next((wf for wf, sl in status if sl == s["slice"]), None)))
    return {"region": m["region"], "names": names, "records": records, "stored": {n: uniq(at) for n, at in stored.items()}, "crosses": [x for x in crosses if x[1] not in names],
            "people": {p: at for p, at in people.items() if at}, "third": m["lanes"].get("third", []), "commands": any(mo.get("command") for w in m["workflows"] for mo in w["moments"]), "model": m}


def homes(board):
    """Whose name each is: the domain that goes by it, its own name before another's part. Any other name is a system without an outline here."""
    home = {}
    for e in board:
        for n in e["names"][1:]:
            home.setdefault(n, e)
    return {**home, **{e["region"]: e for e in board}}


def third_parties(board):
    """The systems that somebody else runs, by any outline of the board: one that says so is enough. What has an outline here is a domain, whatever another calls it."""
    return {n for e in board for n in e["third"]} - {n for e in board for n in e["names"]}


def strangers(board):
    """The systems without an outline on the board that something crosses to or from: the third parties, which an outline names as such, and the others. Of those nobody
    has said what they are, so the board says no more than that they aren't modeled here."""
    known, third = {n for e in board for n in e["names"]}, third_parties(board)
    names = uniq(x[1] for e in board for x in e["crosses"] if x[1] not in known)
    return [n for n in names if n in third], [n for n in names if n not in third]


def loose_ends(board):
    """Every end that has no match in the other domain (GATE.md -> Between domains), each once: {rule, from, to, what, slice, of}, `of` being the event or call it is
    about, or {rule, names} for one system under two names. A name is the same on both ends or it doesn't match: nothing is guessed. A domain with no events, no fields or
    no commands yet isn't asked for them."""
    home, out, spelt = homes(board), {}, {}

    def loose(rule, a, b, what, sl, of=None):
        out.setdefault((rule, a["region"], b["region"], what), {"rule": rule, "from": a["region"], "to": b["region"], "what": what, "slice": sl, "of": of or what})
    for e in board:
        for kind, other, what, keys, sl, *_ in e["crosses"]:
            o = home.get(other)
            if o is None:
                continue
            back = {x[0] for x in o["crosses"] if home.get(x[1]) is e}
            if kind == "event" and o["records"]:
                sent = o["records"].get(plain(what))
                if sent is None:
                    loose("Event nobody sends", o, e, what, sl)
                elif any(o["records"].values()):
                    for k in keys:
                        if k not in sent:
                            loose("Field nobody sends", o, e, f"{plain(what)}.{k}", sl, what)
            elif kind == "calls" and o["commands"] and not back & {"command", "view"}:
                loose("Call nobody takes", e, o, what, sl)
            elif kind == "command" and o["commands"] and "calls" not in back:
                loose("Call nobody makes", o, e, what, sl)
            elif kind == "view":
                loose("Direct read", o, e, what, sl)
    outside = {x[1] for e in board for x in e["crosses"]}
    for e in board:
        for n in uniq(e["names"] + [x[1] for x in e["crosses"]]):
            spelt.setdefault(bare(n), {}).setdefault(n, []).append(e["region"])
    return list(out.values()) + [{"rule": "One system, two names", "names": by} for b, by in spelt.items() if b and len(by) > 1 and outside & set(by)]


def says(x):
    """An end without a match, in a sentence. The page says it in the same words."""
    if "names" in x:
        return f"{x['rule']}: " + ", ".join(f"'{n}' in {' and '.join(by)}" for n, by in x["names"].items())
    a, b, what, at = x["from"], x["to"], x["what"], f" in slice '{x['slice']}'" if x["slice"] else ""
    return f"{x['rule']}: " + {
        "Event nobody sends": f"{b} takes in '{what}'{at}, but {a} doesn't record it",
        "Field nobody sends": f"{b} knows '{what}'{at}, but {a} doesn't send it",
        "Call nobody takes": f"{a} calls {b}{at}, but nothing in {b} has {a} as its caller",
        "Call nobody makes": f"{b} has {a} as the caller of '{what}'{at}, but nothing in {a} calls {b}",
        "Direct read": f"{a} reads '{what}' straight from {b}{at}, and has no view of its own, fed by events from {b}"}[x["rule"]]


def arrows(board):
    """The arrows of the Landscape, as the page draws them; the tests compare the two. One for each two boxes, kind and direction: {kind, from, to, items}. An item is one
    event, or one call: {what, from, to, planned, off}. `from` and `to` are the places that name it at either end, as (name, slice, workflow, mark), none where no outline
    does; `planned`, whether an end that is known isn't built yet; `off`, its ends without a match, in words. No outline says which \u2699 sends which command of the other
    domain, so there are as many calls as the end that names more of them has, each with everything the other end names. Where both ends name several, `either` is the end
    of which nobody knows which it is."""
    home, off, ways, out = homes(board), loose_ends(board), {}, []
    for e in board:
        for kind, other, what, _, *at in e["crosses"]:
            o, name = home.get(other), plain(what)
            there = o["region"] if o else other
            a, b = (e["region"], there) if kind == "calls" else (there, e["region"])
            sent, taken, read = ways.setdefault(("event" if kind == "event" else "call", a, b), ({}, {}, {}))      # what each end names, and where; a domain's views that another reads stand apart
            (sent if kind == "calls" else read if kind == "view" and o else taken).setdefault(name, []).append((what, *at))
            if kind == "event" and o:
                sent[name] = [(what, *place) for place in o["stored"].get(name, [])]
    every = lambda end: [place for places in end.values() for place in places]
    ahead = lambda places: bool(places) and all(mark for *_, mark in places)       # built once is built
    for (kind, a, b), (sent, taken, read) in ways.items():
        if not sent and not taken:                                    # a view read directly is no arrow, but an end without a match
            continue
        taken, items = taken or read, []
        unsure = kind == "call" and len(uniq(every(sent))) > 1 and len(taken) > 1
        for name in taken if kind == "event" or len(taken) >= len(sent) else sent:
            start, end = uniq(sent.get(name, every(sent) if kind == "call" else [])), uniq(taken.get(name, every(taken)))
            items.append({"what": (end if name in taken else start)[0][0], "from": start, "to": end, "planned": ahead(start) or ahead(end),
                          "off": [says(x) for x in off if x["rule"] in ARROW_RULES[kind] and (x["from"], x["to"], plain(x["of"])) == (a, b, name)],
                          "either": unsure and ("from" if name in taken else "to")})
        out.append({"kind": kind, "from": a, "to": b, "items": items})
    return out


def nearest(x, board):
    """For an event nobody sends: the name its sender may have meant, when it has one that holds this name, is held by it, or differs in two letters at most."""
    def apart(a, b):
        row = list(range(len(b) + 1))
        for i, c in enumerate(a, 1):
            last, row[0] = row[0], i
            for j, d in enumerate(b, 1):
                last, row[j] = row[j], min(row[j] + 1, row[j - 1] + 1, last + (c != d))
        return row[-1]
    if x["rule"] != "Event nobody sends":
        return ""
    a = bare(plain(x["what"]))
    far = {n: 0 if bare(n) in a or a in bare(n) else apart(a, bare(n)) for e in board if e["region"] == x["from"] for n in e["records"] or ()}
    best = min(far, key=far.get, default=None)
    return f". The nearest it has is '{best}'" if best and far[best] <= 2 else ""


def crossings(e, known=None):
    """What crosses a domain's edge, a line for each neighbour and direction. The overview passes the names `known` on the board: of a system without an outline it only counts
    the events, workflow by workflow, and it leaves out another domain that reads a view of this one, because that is an end without a match."""
    lines = {}
    for kind, other, what, _, _, wf, mark in e["crosses"]:
        stranger = known is not None and other not in known
        if kind == "view" and known is not None and not stranger:
            continue
        way = f"{other} \u2192 {e['region']}" if kind == "event" else f"{e['region']} calls {other}" if kind == "calls" else f"{other} calls {e['region']}"
        seen = lines.setdefault(way, {}).setdefault(wf if kind == "event" and stranger else None, {})
        seen[what] = min(seen.get(what, mark), mark, key=len)          # built once is built
    out = []
    for way, flows in lines.items():
        said = [mark + what for what, mark in flows.pop(None, {}).items()]
        for wf, seen in flows.items():
            ahead = [f"{n} {mark.strip()}" for mark in AHEAD.values() if (n := list(seen.values()).count(mark))]
            said.append(f"{len(seen)} in {wf}" + (f" ({' '.join(ahead)})" if ahead else ""))
        out.append(f"{way}: {join_list(said)}")
    return out


def folk(e):
    """The people of a domain, each marked until something they use there is built."""
    return join_list([min((mark for *_, mark in at), key=len) + p for p, at in e["people"].items()])


LEGEND = "● done ◐ in progress ○ planned. [who] Command → Event; Event ⇒ View → [who reads it]. ??? unknown yet. ~ not named in code."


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
            out.append(f"  {MARK.get(status, '-')} " + ": ".join(filter(None, [name and name + (" again" if again else ""), flow_of(moments, name)])) + tail)
            seen.add(name)
    still = [f for f in m.get("findings", []) if f.get("kind") != "accepted"]
    return out + (["", "Open:"] + [f"  {f['text']}" + (f" ({f.get('on') or f.get('slice')})" if f.get("on") or f.get("slice") else "") for f in still] if still else [])


def brief(m, legend=True):
    part = lambda title, lines: ["", title] + [f"  {l}" for l in lines] if lines else []
    e = ends(m)
    return "\n".join([f"{m['region']}: {summary(m)}" + (f". Code: {m['language']}" if m.get("language") else "")] + ([f"People: {folk(e)}"] if e["people"] else []) +
                     ([f"Third parties: {join_list(e['third'])}"] if e["third"] else []) + [LEGEND] * legend + told(m) +
                     part("Crosses the edge:", crossings(e)) + part("Last changes:", m.get("log", [])[:5]))


def holding(m, text):
    """Every line of an outline that holds a text, as [(the slice it stands in, the line)]: names, fields, specs and notes alike."""
    low, at, hits = text.lower(), [m["region"]], []
    for l in write(m).splitlines():
        level = len(l) - len(l.lstrip("#")) if re.match(r"#{1,3} ", l) else 0
        title = l.lstrip("# ")
        if level:
            at = at[:1] + (["Log"] if l == "# Log" else at[1:2] + [title] if level == 3 else [title] if level == 2 else [])
        elif l.startswith("- "):                                      # inside a slice, a spec has its own name
            at = at[:3] + ([l[2:]] if l.startswith("- spec ") else [])
        if low in l.lower():
            i = l.lower().index(low)
            a, z = (0, 200) if i < 150 else (i - 60, i + 140)         # a long line is cut around the text
            hits.append((" \u203a ".join(at), "" if level or l[2:] == at[-1] else ("\u2026" if a else "") + l[a:z].strip(" -") + ("\u2026" if z < len(l) else "")))
    return hits


def spelled(models, text):
    """How else a name is written on the board: `delivery address` for a person, `deliveryAddress` in the code. In words, with how many lines more that are; empty for what is no name."""
    chars = re.sub(r"[\W_]+", "", text)
    if len(chars) < 4 or re.search(r"[^\w\s-]", text):
        return ""
    name = re.compile(r"(?:(?<![^\W_])|(?<=[^\W_A-Z])(?=[A-Z]))" + r"[\s_-]?".join(f"[{c.lower()}{c.upper()}]" for c in chars) + r"(?:(?![^\W_])|(?=[A-Z]))")      # whole words, also of `OrderPlacedEvent`
    lines = [found for m in models for l in write(m).splitlines() if text.lower() not in l.lower() and (found := name.findall(l))]
    return f"Spelled {listed([f'`{w}`' for w in uniq(w for found in lines for w in found)][:3])}: {count(len(lines), 'line')} more." if lines else ""


def find(around, text, most=40):
    """Every line that holds a text, under the slice it stands in, and where else on the board there are some. When the outlines asked about have none, the lines of the others. And the files
    that these lines are from."""
    here, there = ({m["region"]: hits for _, m in some if (hits := holding(m, text))} for some in (around.mine, around.rest))
    asked, others = ([m["region"] for _, m in some] for some in (around.mine, around.rest))
    left = " ".join(filter(None, [spelled([m for _, m in (*around.mine, *around.rest)], text), around.unread()]))
    tally, hits = lambda by: join_list(f"{r} {len(got)}" for r, got in by.items()), [x for got in (here or there).values() for x in got]
    files = uniq(f for f, m in (*around.mine, *around.rest) if m["region"] in asked or not here and m["region"] in there)
    if not hits:
        return f"Nothing in {listed(asked + others)} holds '{text}'." + f" {left}" * bool(left), files
    many, spread = count(len(hits), "line"), f" ({tally(here or there)})" * (len(here or there) > 1) + (f"; the first {most}:" if len(hits) > most else ":")
    out = [f"{many} with '{text}'{spread}" if here else f"Nothing in {listed(asked)} holds '{text}'. Elsewhere on the board {many} {'does' if len(hits) == 1 else 'do'}{spread}"]
    out += [x for p in uniq(p for p, _ in hits[:most]) for x in [p] + [f"  {l}" for q, l in hits[:most] if q == p and l]]
    more = f"Elsewhere on the board: {tally(there)}." if here and there else (f"None in {listed(others)}." if around.away else "Nowhere else on the board.") if here and others else ""
    return "\n".join(out + [" ".join(filter(None, [more, left]))] * bool(more or left)), files


KINDS = ("event", "command", "view", "screen", "caller", "processor", "spec", "slice", "workflow")      # what an address can name besides a domain (page.js: KINDS)
PARTLY = 6                                                            # from here on, a part of a name is enough: as it is, or by its letters


def reading(m, wanted):
    """What a name leads to in an outline, as (the way it was read, [(kind, name)]), by the strictest way that leads anywhere: exactly the name (0), one it had before (1), an address off the page
    or the same letters with the words split or joined (2 to 5), or a part of the name (PARTLY, and then by its letters). An address: `order--event-order-placed--place-an-order` (page.js: whereTo)."""
    triggers = [t for w in m["workflows"] for mo in w["moments"] for t in (mo.get("trigger"), mo.get("reader")) if t]
    everything = uniq([("slice", k[1]) for k in slices_of(m)] + [("workflow", w["name"]) for w in m["workflows"]] + [(k, n) for n, k in kinds_in(m).items()] +
                      [(kind_of(t), t[k]) for t in triggers for k in ("screen", "caller", "processor", "placeholder") if t.get(k)] + [("spec", s["title"]) for s in m.get("specs", [])])
    low, called = plain(wanted).lower(), {e: [e[1], *(a for a, bs in m.get("formerly", {}).items() if e[1] in bs)] for e in everything}      # its name, then those it had
    ways = [lambda e: e[1].lower() == low, lambda e: low in map(str.lower, called[e]), *(lambda e, way=way: any(means(wanted, e[0], n, *way) for n in called[e]) for way in readings(wanted)), lambda e: low in e[1].lower(),
            lambda e: len(bare(low)) > 3 and bare(low) in bare(e[1])]
    return next(((i, hits) for i, fits in enumerate(ways) if (hits := [e for e in everything if fits(e)])), (len(ways), []))


def areas(m):
    """How an address names a domain: by its name, or by one it had before (page.js: area)."""
    return [re.sub("^(?=comment-)", "the-", in_address(n)) for n in (m["region"], *(a for a, bs in m.get("formerly", {}).items() if m["region"] in bs))]


def not_here(region, file, why):
    """The end of a sentence on something in a domain whose outline nobody can look into."""
    return f"{region}, and {file} " + ("can't be read. `check` says why." if why.startswith("can't") else "isn't here. Get it from the board, and ask again.")


def at_home(wanted, mine, rest, away):
    """An address off the page names its domain first, and so does a place as `find` prints it. Either goes to that domain, whatever outline was asked about: the outlines to look into, the others,
    and what is left to look for."""
    path, everywhere = wanted.split(" \u203a "), [*mine, *rest]
    last = re.sub(rf" \[({'|'.join(MARK)})\]$", "", path[-1])         # a slice, as its heading has it
    first, *more = wanted.lower().lstrip("#").split("--")
    if len(path) > 1:
        home = [x for x in everywhere if x[1]["region"] == path[0]]
        return (home, [x for x in everywhere if x[1]["region"] != path[0]], last) if home else (mine, rest, last)
    if not more or more[0].split("-")[0] not in KINDS:
        return mine, rest, last
    for like in (str, letters):
        home = [x for x in everywhere if like(first) in map(like, areas(x[1]))]
        if home:
            return home, [x for x in everywhere if x[1] is not home[0][1]], "--".join(more)
        for region, (file, why) in away.items():
            if like(first) == like(in_address(region)):
                sys.exit(f"'{wanted}' leads into {not_here(region, file, why)}")
    return mine, rest, wanted


def no_card(wanted, outlines, away):
    """What to say of a name that stands on the board and on no card: a domain's, a person's or another system's. Empty when nobody has it."""
    low, models = plain(wanted).lower(), [m for _, m in outlines]
    whole = next((f"{m['region']}. `{f'brief {f}'.strip()}` says what is in it." for f, m in outlines if m["region"].lower() == low or wanted.startswith("#") and low[1:] in areas(m)), None) or \
        next((not_here(r, *gone) for r, gone in away.items() if r.lower() == low or wanted.startswith("#") and low[1:] == in_address(r)), None)
    people = [m["region"] for m in models if low in map(str.lower, m["lanes"].get("roles", []))]
    part = next((m["region"] for m in models if not whole and low in map(str.lower, ends(m)["names"][1:])), None)
    systems = [m["region"] for m in models if not whole and not part and low in map(str.lower, [*m["lanes"].get("external", []), *(x[1] for x in ends(m)["crosses"])])]
    return " ".join([f"'{wanted}' is the whole domain, {whole}"] * bool(whole) + [f"'{wanted}' is a part of {part}: `find` lists where it stands."] * bool(part) + [f"'{wanted}' is a person in {listed(people, 'and')}: `find` with '({wanted})' lists what they do."] * bool(people) +
                    [f"'{wanted}' is another system for {listed(systems, 'and')}: `find` lists where it stands."] * bool(systems))


def told_in(wanted, at):
    """Whether an address off the page, or the place of a spec as `find` prints it, says that something stands in this slice."""
    path, parts = wanted.split(" \u203a "), wanted.lower().lstrip("#").split("--")
    kind = lambda i: len(parts) > i and parts[i].split("-")[0] in KINDS
    said = re.sub(rf" \[({'|'.join(MARK)})\]$", "", path[-2]) if len(path) > 2 and path[-1].startswith("spec ") else next((parts[i + 1] for i in ((1,) if kind(1) else (0,)) if kind(i) and len(parts) > i + 1), "")
    return bool(said) and any(like(in_address(said)) == like(in_address(at)) for like in (str, letters))


def stands_in(m, kind, name):
    """The slices that something stands in."""
    if kind == "spec":
        return [s["slice"] for s in m.get("specs", []) if s["title"] == name]
    return uniq(mo["slice"] for w in m["workflows"] for mo in w["moments"] if mo.get("slice") and name in names_of(mo))


def where_is(wanted, mine, rest=(), away=None, look=reading):
    """What a name stands for in the outlines asked about, `mine`, or else in the `rest` of the board: [(file, model, kind, name)], an event's owner before those who take it in. The strictest
    reading counts that any of them has, and everyone who has it that way is there. A part of a name does only when nobody has it better. It says so when that is nothing, or several things in
    one outline."""
    whole = no_card(wanted, [*mine, *rest], away or {})               # nothing that a card says
    if whole and wanted.startswith("#") and wanted[1:].split("-")[0].lower() not in KINDS:
        sys.exit(whole)
    asked, (mine, rest, name) = wanted, at_home(wanted, mine, rest, away or {})
    seen, models = {m["region"]: look(m, name) for _, m in (*mine, *rest)}, [m for _, m in (*mine, *rest)]
    for partly, group in ((False, mine), (False, rest), (True, mine), (True, rest)):
        if partly and whole:
            sys.exit(whole)
        way = min((seen[m["region"]][0] for _, m in group if seen[m["region"]][1]), default=None)
        if way is None or (way >= PARTLY) != partly:
            continue
        found = [(f, m, seen[m["region"]][1]) for f, m in group if seen[m["region"]][0] == way and seen[m["region"]][1]]
        found = [(f, m, [h for h in hits if len(hits) > 1 and any(told_in(asked, at) for at in stands_in(m, *h))] or hits) for f, m, hits in found]      # of several, the one in the slice that an address names
        if any(len({n for _, n in hits}) > 1 for *_, hits in found):
            every, most, where = [(m["region"], k, n) for _, m, hits in found for k, n in hits], 12, len(mine) > 1 or group is rest
            said = [f"in {r}: " * where + "; ".join(f"{n} ({k})" for q, k, n in every[:most] if q == r) for r in uniq(r for r, *_ in every[:most])]
            sys.exit(f"'{asked}' could be{', ' if where else ': '}{'. Or '.join(said)}" + (f"; and {len(every) - most} more" if len(every) > most else ""))
        return sorted(((f, m, *hits[0]) for f, m, hits in found), key=lambda x: x[2] == "event" and x[3] not in ends(x[1])["records"])
    like, none = meant(asked, [n for m in models for n in addressed(m)]), f"Nothing in {listed([m['region'] for m in models])} is called '{asked}'"
    having_, lines = [m["region"] for m in models if look is reading and having(m, asked)[0] < PARTLY], sum(len(holding(m, asked)) for m in models)
    sys.exit(none + (like or "." if having_ or lines or "--" in asked else like or ", and no line holds it.") + (
        f" It is a field in {listed(having_, 'and')}: `fields` tells where that comes from and goes." if having_ else f" But {count(lines, 'line')} {'holds' if lines == 1 else 'hold'} it: `find` tells where." if lines else
        " `brief` lists the names."))


def match(m, wanted):
    """The one thing a name stands for in an outline: (kind, name)."""
    return where_is(wanted, [("", m)])[0][2:]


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
                reads.setdefault(t["reads"], []).append((who_is(t), name or w["name"]))
            if mo.get("view") and mo.get("reader"):
                reads.setdefault(mo["view"], []).append((who_is(mo["reader"]), name or w["name"]))
    return stored, feeds, reads


def taken(m, board):
    """Our events that other domains on the board take in: [(event, domain)]."""
    ours = ends(m)["names"]
    return uniq((plain(what), e["region"]) for e in board if e["region"] != m["region"] for kind, other, what, *_ in e["crosses"] if kind == "event" and other in ours)


def other_end(m, names, board):
    """Where these events, commands and processors of ours meet another domain on the board: [(ours, in words)]. Where one domain makes several calls and the other has several
    commands for them, no outline says which goes with which (arrows), and neither does this."""
    me, out = ends(m), [(what, f"taken in by another domain: {to}") for what, to in taken(m, board) if what in names]
    between = lambda a, b, kind: uniq((x[2], x[4], x[5]) for x in a["crosses"] if x[0] == kind and x[1] in b["names"])      # what one has for the other, each with its place
    for e in board:
        for kind, other, what, *_ in me["crosses"]:
            if e["region"] == me["region"] or other not in e["names"] or kind not in ("calls", "command") or what.replace("\u2699 ", "", 1) not in names:
                continue
            ours, (a, b) = kind == "calls", (me, e) if kind == "calls" else (e, me)
            calls, commands = between(a, b, "calls"), uniq(x[0] for x in between(b, a, "command") or between(b, a, "view"))
            theirs = commands if ours else uniq(x[0] for x in calls)
            unsure = len(calls) > 1 and len(commands) > 1 and len(theirs) > 1
            if theirs:
                some = ("one of " if ours else "one or more of ") * unsure
                out.append((what, f"{'taken' if ours else 'called'} by another domain: {e['region']}, {'with ' * ours}{some}{join_list(theirs)}{'; no outline says which' * unsure}"))
    return uniq(out)


def overview_beside(path):
    """What the page next to an outline tells agents, or None where there is no page."""
    html = pathlib.Path(path).parent / "index.html"
    return held(html.read_text(encoding="utf-8"), "overview") or None if html.exists() else None


def show(m, wanted, board=(), found=None):
    kind, name = found or match(m, wanted)
    return "\n\n".join(since_called(m, wanted, kind, name) + [shown(m, kind, name, board) if kind != "spec" else show_spec(m, name, wanted)])


def each(around, names, tell, look=reading):
    """What `tell` says of each of these names, (model, name, (kind, name)) -> text, under its domain's name when several outlines were asked about or it stands in another one; what was found, as
    where_is has it; and what to say of the names that lead nowhere."""
    out, every, lost, mine, left = [], [], [], [m for _, m in around.mine], around.unread()
    has = lambda models: f"{listed([m['region'] for m in models], 'and')} {'has' if len(models) == 1 else 'have'}"
    for wanted in names:
        try:
            found = where_is(wanted, around.mine, around.rest, around.away, look)
        except SystemExit as err:
            said = str(err)
            lost.append(said + ("." * (said[-1] not in ".?") + f" {left}") * bool(left and not any(file in said for file, _ in around.away.values())))
            continue
        away = not any(m is x for _, m, *_ in found for x in mine)
        too = no_card(wanted, around.mine, around.away) if around.several or away else ""
        if away and "--" not in wanted and " \u203a " not in wanted:   # an address says itself where it leads
            partly = uniq(n for m in mine for _, n in look(m, wanted)[1])
            out.append((too or f"{has(mine)} no '{wanted}'" + f", only {join_list(partly[:3])}" * bool(partly) + ".") + f" {has([m for _, m, *_ in found])}:")
            too = ""
        out += [f"# {m['region']}\n" * (away or around.several) + tell(m, wanted, (kind, name)) for _, m, kind, name in found] + [too] * bool(too)
        every += found
    return out, every, lost


def at_the_edge(m, kind, name):
    """Whether something could cross the domain's edge: an event, a call, what one leads to, or a slice with one of them."""
    mine = [mo for (_, sl), s in slices_of(m).items() if kind == "slice" and sl == name for run in s["runs"] for mo in run]
    return kind in ("event", "command", "view", "processor") or any(mo.get(k) for mo in mine for k in ("events", "command", "view")) or \
        any(gear_of(t or {}) for mo in mine for t in (mo.get("trigger"), mo.get("reader")))


def in_address(name):
    """A name as an address on the page has it (page.js: slug): small letters, digits and hyphens, and a code of its own for one in another script."""
    text = re.sub("[\u0300-\u036f]", "", unicodedata.normalize("NFKD", name.replace("\u0142", "l").replace("\u0141", "l"))).lower()
    left = re.sub(r"[^a-z0-9]+", "-", text).strip("-")
    return "-".join(filter(None, [left, fingerprint(text)])) if any(c.isalnum() and not c.isascii() for c in text) else left


letters = lambda a: re.sub(r"(\d)-(?=\d)", r"\1.", a).replace("-", "")      # an address's words by their letters alone. Between two digits a hyphen counts: 1.2 isn't 12


def readings(wanted):
    """The ways to take a name, or an address off the page, the strictest first: [(its parts, whether they count as they are)]. Without the number that tells two alike apart, too; and by the
    letters alone, because somebody who writes a name by hand may split `OrderPlaced`, or join what stands apart here (page.js: COMPARE)."""
    parts = [in_address(p) for p in wanted.lower().lstrip("#").split("--")]
    bare = [re.sub(r"-\d+$", "", p) for p in parts]
    return [(parts, True), (bare, True), (parts, False), (bare, False)]


def means(wanted, kind, name, parts, exactly):
    """Whether that name is meant, taken this way."""
    own, low = in_address(name), plain(wanted).lower()
    lows = [low] + [plain(low[len(kind) + 1:])] * low.startswith(f"{kind} ")      # `event Order placed`, as an outline writes it, does as well
    if exactly:
        return name.lower() in lows or bool(own) and f"{kind}-{own}" in parts
    return bool(own) and (letters(own) in [letters(in_address(l)) for l in lows] or letters(f"{kind}-{own}") in map(letters, parts))


def since_called(m, wanted, kind, name):
    """That something was asked for by a former name, in words."""
    before = [a for a, bs in m.get("formerly", {}).items() if name in bs]
    for way in readings(wanted):
        once = next((a for a in before if means(wanted, kind, a, *way)), None)
        if once or means(wanted, kind, name, *way):
            return [f"'{once}' is called '{name}' now."] if once and not means(wanted, kind, name, *way) else []
    return []


def shown(m, kind, name, board):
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
            lists = {}                                                # a to-do list may have a slice of its own: then it comes from there
            for w, sl, _, moments in runs_of(m):
                for mo in moments:
                    lists.setdefault(mo.get("view"), []).append(sl or w["name"])
            needs = uniq([plain(e) for mo in mine for e in mo.get("fed_by", [])] + [mo["trigger"]["reads"] for mo in mine if (mo.get("trigger") or {}).get("reads")] + [plain(x["name"]) for s in specs for x in s.get("given", [])])
            needs = [n for n in needs if n not in own]
            if needs:
                out += ["", "Needs, from other slices:"] + [f"- {n}{differ([], fields[n]) if fields.get(n) else ''} from slice {', '.join(uniq([s for _, s, _ in stored.get(n, [])] or lists.get(n, []))) or '??? (nothing stores it)'}" for n in needs]
            gears = {gear_of(t) for mo in mine for t in (mo.get("trigger") or {}, mo.get("reader") or {}) if t.get("calls") and gear_of(t)}
            used = [f"- {n} is {said}" for n, said in other_end(m, own | gears, board)]
            used += [f"- {e} is read by {named(feeds[e])}" for e in own if e and feeds.get(e)] + [f"- {v} is read by {named(reads[v])}" for v in own if v and reads.get(v) and any(s != name for _, s in reads[v])]
            out += ["", "Used by:"] + sorted(used) if used else []
            out += ["", f"On the timeline: after {order[i - 1] if i else 'the start'}, before {next((n for n in order[i + 1:] if n != name), 'the end')}."]
        return "\n".join(out)
    out = [f"{kind} {next(filter(None, [sign_of(e) for _, _, e in stored.get(name, [])] + [sign_of(mo) for w in m['workflows'] for mo in w['moments'] if mo.get(kind) == name]), '')}{name}{differ([], fields[name]) if fields.get(name) else ''}"]
    if kind == "event":
        out.append("lane: " + ", ".join(uniq(e.get("lane", "") for _, _, e in stored.get(name, []))))
        out.append("stored by: " + named([(a, s) for a, s, _ in stored.get(name, [])]))
        out.append("read by: " + (named(feeds[name]) if feeds.get(name) else "nothing on the timeline"))
    for w, sl, status, moments in runs_of(m):
        for mo in moments:
            if name in names_of(mo) and kind != "event":
                out.append(f"in slice {sl or w['name']}{f' [{status}]' if status else ''}: {flow(mo)}")
    out += [said for _, said in other_end(m, {name}, board)]
    where = {}
    for s in m.get("specs", []):
        for part in ("given", "when", "then"):
            if any(plain(x["name"]) == name for x in s.get(part, [])):
                where.setdefault(part, {}).setdefault(s["slice"], []).append(s["title"])
    out += [f"{part} in specs of: " + "; ".join(f"{sl} ({len(t)})" for sl, t in by.items()) for part, by in where.items()]
    return "\n".join(uniq(out) + [f"note: {f['text']}" for f in m.get("findings", []) if f.get("on") == name])


def places_in(path):
    """Where things stand in an outline's file, as the file is now: [(rank, name, its first line, its last)] (RANKS). Nothing where there is no such file: a board in one page, or a model kept as JSON."""
    if str(path).endswith(".html") or is_json(path):
        return []
    at, lines = [], pathlib.Path(path).read_text(encoding="utf-8").splitlines()
    parse("\n".join(lines), at=at)
    def last(i, rank):                                                # without the blank lines before what comes next
        n = next((n for n, r, _ in at[i + 1:] if r <= rank), len(lines) + 1) - 1
        return next(k for k in range(n, 0, -1) if lines[k - 1].strip())
    return [(rank, name, n, last(i, rank)) for i, (n, rank, name) in enumerate(at)] + [(RANKS["head"], name, n, last(i, RANKS["slice"])) for i, (n, rank, name) in enumerate(at) if rank == RANKS["workflow"]]


def lines_said(places):
    """`lines 88 to 104 and 131 to 134`."""
    said = [f"{first} to {last}" if last > first else str(first) for *_, first, last in places]
    return f"line{'s' * (len(said) > 1 or ' ' in said[0])} {listed(said, 'and')}"


def rests_on(m, name, board):
    """The scenarios that begin with an event of this slice, in other slices than those that read it: [(event, [slice])]. In another domain that takes it in too, with that domain's name."""
    moments = lambda o: [mo for w in o["workflows"] for mo in w["moments"]]
    given = lambda o, e: uniq(s["slice"] for s in o.get("specs", []) if e in [plain(x["name"]) for x in s.get("given", [])] and not any(mo.get("slice") == s["slice"] and e in map(plain, mo.get("fed_by", [])) for mo in moments(o)))
    events, away = uniq(plain(e["name"]) for mo in moments(m) if mo.get("slice") == name for e in mo.get("events", [])), taken(m, board)
    found = [(e, [n for n in given(m, e) if n != name] + [f"{n} ({o['region']})" for o in board if o["model"] and (e, o["region"]) in away for n in given(o["model"], e)]) for e in events]
    return [(e, names) for e, names in found if names]


def for_an_edit(path, m, wanted, kind, name, board=()):
    """What `show` adds for whoever changes what it has told, who then needn't read the file for it: the lines to read and to change. For a slice also whose scenarios rest on it, where the fields stand of what it
    shows again, for they stand only once, and what its workflow says of itself, which may no longer be true."""
    places = places_in(path)
    mine = [p for p in places if p[:2] == (RANKS.get(kind), name)]
    if kind == "spec":                                                # two slices can each have one of that title, as show_spec has it
        mine = [p for p in mine if any(r == RANKS["slice"] and first <= p[2] <= last and told_in(wanted, sl or "") for r, sl, first, last in places)] or mine
    if not mine:
        return ""
    here, more = lambda line: any(first <= line <= last for *_, first, last in mine), []
    if kind == "slice":
        rests = "; ".join(f"{e} in {listed(names, 'and')}" for e, names in rests_on(m, name, board))
        more += [f"Given in scenarios of other slices: {rests}."] * bool(rests)
        own, usual = uniq(n for w in m["workflows"] for mo in w["moments"] if mo.get("slice") == name for n in names_of({k: v for k, v in mo.items() if k in ("command", "view", "events")})), usual_fields(m)
        more += [f"The fields of {n} stand once, in line {line}:{differ([], usual[n])}." for rank, n, line, _ in places if rank == RANKS["fields"] and n in own and not here(line) and usual.get(n)]
        around = [line for rank, _, line, last in places if rank == RANKS["workflow"] and any(line < first <= last for *_, first, _ in mine)]
        heads = [p for p in places if p[0] == RANKS["head"] and p[2] in around and p[3] > p[2]]
        more += [f"What its workflow says of itself: {lines_said(heads)}."] if heads else []
    return "\n" * (1 + (kind != "slice")) + "\n".join([*more, f"In the file: {pathlib.Path(path).name}, {lines_said(mine)}."])


def show_spec(m, title, wanted=""):
    """A scenario, with the usual fields of what is in it. Two slices can each have one of that title: then the one that was asked for by its place, or both."""
    w, titled, out = Writer(m), [s for s in m["specs"] if s["title"] == title], []
    for s in [s for s in titled if told_in(wanted, s["slice"])] or titled:
        used = uniq(plain(x["name"]) for part in ("given", "when", "then") for x in s.get(part, []))
        out.append("\n".join([f"slice {s['slice']}"] + w.spec(s) + ["", "Fields:"] + [f"- {n}{differ([], w.fields[n])}" for n in used if w.fields.get(n)]))
    return "\n\n".join(out)


NOTED = {"problem": "Problems", "question": "Questions", "assumption": "Assumptions", "placeholder": "Placeholders (???)", "accepted": "Accepted smells", "unnamed": "Not named in the code (~)"}


def kinds_asked(words):
    """The kinds of notes somebody asks for, in the singular or the plural; all of them without a word."""
    asked = [w for w in re.split(r"[\s,|]+", " ".join(words).lower()) if w]
    odd = [w for w in asked if w not in NOTED and w not in [k + "s" for k in NOTED]]
    if odd:
        sys.exit(f"There is no kind of note called '{odd[0]}'. There are: {', '.join(NOTED)}. Without one, `notes` lists all that is open and accepted.")
    return [k for k in NOTED if (k in asked or k + "s" in asked if asked else k != "unnamed")]      # those with a `~` are built, so nothing about them is open


def noted(m, kind):
    """The notes of one kind: how many, and a line for each with what it is about. Whatever else than an event has no name in the code stands on one line."""
    if kind not in SIGNS.values():
        rows = [f["text"] + (f" ({f.get('on') or f.get('slice')})" if f.get("on") or f.get("slice") else "") for f in m.get("findings", []) if f.get("kind", "problem") == kind]
        return len(rows), rows
    moments = [(w, mo) for w in m["workflows"] for mo in w["moments"]]
    rows = uniq(f"{e['name']} ({mo.get('slice') or w['name']})" for w, mo in moments for e in mo.get("events", []) if e.get(kind))
    more = {k: uniq(mo[k] for _, mo in moments if mo.get(k) and mo.get(kind)) for k in ("command", "view")}
    who = [t for _, mo in moments for t in (mo.get("trigger"), mo.get("reader")) if t and t.get(kind)]
    more.update({k: uniq(plain(who_is(t)) for t in who if kind_of(t) == k) for k in ("screen", "caller", "processor")})
    said = "; ".join(f"{k}{'s' * (len(names) > 1)}: {join_list(names)}" for k, names in more.items() if names)
    return len(rows) + sum(map(len, more.values())), rows + [said] * bool(said)


def notes(models, kinds, several):
    """What is unsettled, by kind. Of several domains, first how much and in how many of them, then each with the kinds that any of them has, and at the end what nobody has."""
    found = {m["region"]: {k: noted(m, k) for k in kinds} for m in models}
    lines = lambda by, some: [l for k in some for l in (f"{NOTED[k]}: {by[k][0] or 'none'}", *(f"- {r}" for r in by[k][1]))]
    if not several:
        return "\n".join(lines(found[models[0]["region"]], kinds))
    one, many = (lambda k: {"accepted": "accepted smell", "unnamed": "unnamed card"}.get(k, k)), lambda ks, word: listed([f"{one(k)}s" for k in ks], word)
    sums = {k: sum(by[k][0] for by in found.values()) for k in kinds if any(by[k][0] for by in found.values())}
    some, bare_ = ([r for r, by in found.items() if any(n for n, _ in by.values()) == has] for has in (True, False))
    if not sums:
        return f"No {many(kinds, 'or') if len(kinds) < len(NOTED) else 'notes'} in {listed(list(found))}."
    out = [f"{count(sum(sums.values()), one(kinds[0]) if len(kinds) == 1 else 'note')} in {count(len(some), 'domain')}" + (f": {', '.join(count(n, one(k)) for k, n in sums.items())}" if len(kinds) > 1 else "") + "."]
    out += [l for r in some for l in ("", f"# {r}", *lines(found[r], sums))]
    none = [f"None: {', '.join(f'{one(k)}s' for k in kinds if k not in sums)}."] * (len(sums) < len(kinds)) + [f"None in {listed(bare_)}."] * bool(bare_)
    return "\n".join(out + [""] * bool(none) + none)


# ---- where each field comes from -----------------------------------------
class Trail:
    """The example values in the specs say it: a value is copied when the command, or an event given before it, holds the same field with the
    same value; renamed when only the value is the same; made from others when it contains theirs. What the examples can't show is written into
    the field: `requested_by: anna \u2190 signed-in user` (from outside the model), `fee: 40 \u20ac \u2190 Zone opened.yearly_fee`, `\u2190 ?` (nobody knows)."""

    def __init__(self, m):
        self.m, self.kinds, self.usual, every = m, kinds_in(m), {}, usual_fields(m)
        parse = lambda l: (key_of(l), *(FIELD.match(l).group(2).split(" \u2190 ", 1) + [None])[:2]) if key_of(l) else None
        for n, lines in every.items():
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
        own = lambda n: (n, [f for f in map(parse, every.get(n, [])) if f])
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


GUESS = "worked out from "                                             # how the trail puts it when it only guesses
no_fields = lambda names: listed(quoted(names), "and") + (" has" if len(names) == 1 else " have") + " no fields here yet"


def doubts(m, t):
    """What the trail takes for granted and nothing shows, as {(element, field): why}: a view's field, when nothing feeds the view or nothing records what does; and a command's, when no event
    before it has it, nor what sends it. A caller sends what it likes. And {(element, field): [what sends it]}, where that has no fields to compare with yet."""
    from gate import in_quotes, keys, spoken
    moments, why, blind = [mo for w in m["workflows"] for mo in w["moments"]], {}, {}
    there, feeds, senders = {plain(e["name"]) for mo in moments for e in mo.get("events", [])}, {}, {}
    for mo in moments:
        feeds.setdefault(mo.get("view"), []).extend(map(plain, mo.get("fed_by", [])))
        senders.setdefault(mo.get("command"), []).extend(filter(None, [mo.get("trigger")]))
    for el, k in [(el, k) for el, by in t.usual.items() for k in by]:
        source, kind, by = t.source.get((el, k), []), t.kinds.get(el), senders.get(el, [])
        if kind == "view" and source and all(s.startswith(GUESS) for s in source):
            lost = uniq(e for e in feeds.get(el, []) if e not in there)
            why.update({(el, k): f"nothing records {in_quotes(lost)}, which {'feeds' if len(lost) == 1 else 'feed'} it" if lost else "nothing feeds it"} if lost or source == [GUESS] else {})
        elif kind == "command" and not source and by and not any(s.get("caller") for s in by):
            screens, lists = uniq(s.get("screen") or s.get("placeholder") for s in by if kind_of(s) != "processor"), uniq(s["reads"] for s in by if s.get("reads"))
            has = [f.partition(": ")[0] for s in by for f in s.get("fields", [])] + [f for v in lists for f in t.usual.get(v, {})]
            if not has:
                blind[el, k] = screens + lists or [t.of(el, k)]
            elif not any(x and (x <= spoken(k) or spoken(k) <= x) for x in map(spoken, has)):
                why[el, k] = " and ".join([f"not on {in_quotes(screens)}"] * bool(screens) + [f"not in {in_quotes(lists)}"] * bool(lists))
    return why, blind


def unsourced(m, t):
    """The fields without a known source, a line for each, by what is wrong with them: nobody knows where they come from; it is only guessed; no example shows it; or they stand on a screen, and what that shows
    or sends has none like them. `fields` lists them, `check` says how many there are."""
    from gate import unlike
    every, on, (why, _) = [(el, k) for el, by in t.usual.items() for k in by], {}, doubts(m, t)
    for name, at, f in unlike(m):
        on.setdefault((name, f), []).append(at)
    view = lambda el: t.kinds.get(el) == "view"
    none = [f"- {el}.{k}: {why[el, k] + '.' if (el, k) in why else t.of(el, k)[2:]}" for el, k in every if t.of(el, k).startswith("? ") or view(el) and (el, k) in why]
    guessed = [f"- {el}.{k}: {t.of(el, k)}" for el, k in every if view(el) and (el, k) not in why and (s := t.source.get((el, k))) and all(x.startswith(GUESS) for x in s)]
    loose = [f"- {el}.{k}" + (f": {why[el, k]}" if (el, k) in why else "") for el, k in every if t.of(el, k) == "not traced" or not view(el) and (el, k) in why]
    return none, guessed, loose, [f"- {name}: {f} ({', '.join(uniq(at))})" for (name, f), at in on.items()]


def fields(m):
    """The fields whose source isn't known, and what was looked at for that."""
    from gate import on_screens
    t = Trail(m)
    (none, guessed, loose, strange), shown, (_, unsaid) = unsourced(m, t), on_screens(m), doubts(m, t)
    each_, blind = uniq(x[:1] + x[2:3] for x in shown), uniq(x[:1] + x[2:3] for x in shown if x[3] is None)
    n, some = sum(map(len, t.usual.values())), lambda fs, what: f"{count(len(fs), 'field')} {'of' if what == 'command' else 'on'} {count(len({name for name, _ in fs}), what)}"
    bare_ = uniq([el for x in shown if x[3] is None for el in x[4]] + [n for names in unsaid.values() for n in names])
    if not n and not each_:
        return "No fields yet."
    out = [f"{count(n, 'field')} on {count(len(t.usual), 'element')}" + f", and {some(each_, 'screen')}" * bool(each_) + "."]
    out += [f"Untraced field ({len(none)}):"] + none if none else []
    out += [f"Only guessed ({len(guessed)}): no example shows where the view has it from. Write it down, as `field: value \u2190 source`:"] + guessed if guessed else []
    out += [f"Not shown by the examples ({len(loose)}); write where they come from as `field: value \u2190 source`:"] + loose if loose else []
    out += [f"On a screen, and like no field of what it shows or sends there ({len(strange)}). Some may only have another name. What is missing belongs in the view or the command, "
            "or in a question under it:"] + strange if strange else []
    out += [f"Values that start inside the system ({len(t.born)}): fine for an id or a time, otherwise a source is missing"] + [f"- {el}.{k}" + (f" by {by}" if by else "") for (el, k), by in t.born.items()] if t.born else []
    out += [f"Not compared: {', and '.join([some(blind, 'screen')] * bool(blind) + [some(unsaid, 'command')] * bool(unsaid))}. " +
            (f"{no_fields(bare_)}." if bare_ else "No view or command stands there yet.")] if blind or unsaid else []
    told = len(none + guessed + loose + strange + blind) + len(unsaid) + len(t.born)
    return "\n".join(out + ["Every field has a source."] * (not told) + ["Every other field has a source."] * (0 < told < n + len(each_)))


def having(m, wanted):
    """Every place that has a field of this name, exactly so or else by the same letters: (the way it was read, [(element, field)], its places on screens as gate.on_screens has them). On a
    screen it is written for people, so `delivery address` there leads to every `deliveryAddress`."""
    from gate import on_screens
    usual, shown = {el: list(filter(None, map(key_of, ls))) for el, ls in usual_fields(m).items()}, [x for x in on_screens(m) if bare(wanted) and bare(x[2]) == bare(wanted)]
    exact, alike_ = ([(el, k) for el, ks in usual.items() for k in ks if like(wanted) and like(wanted) in (like(k), like(f"{el}.{k}"))] for like in (str.lower, bare))
    return (0 if exact or any(x[2].lower() == wanted.lower() for x in shown) else 4 if alike_ or shown else PARTLY), exact or alike_, shown


def field_reading(m, wanted):
    """The same as `reading`, for `fields`: a name can be a field's as well, alone or as `Order placed.address`. An element of exactly that name comes first."""
    way, hits = reading(m, wanted)
    hits = sorted(hits, key=lambda h: h[0] not in ELEMENTS)           # a slice or a workflow may have the name as well
    if hits and way == 0 and hits[0][0] in ELEMENTS:
        return way, hits
    there = having(m, wanted)
    return (there[0], [("field", wanted)]) if (there[1] or there[2]) and (there[0] <= way or not hits) else (way, hits)


def fields_of(m, wanted, found):
    """Where the fields come from and go that one name leads to: an element's, those of all that stands in a slice or a workflow, a screen's, or every field of that name."""
    from gate import on_screens
    (kind, name), t, shown = found, Trail(m), on_screens(m)
    why, blind = doubts(m, t)
    yet = lambda who, names: ", which has no fields here yet" if [who] == names else f", but {no_fields(names)}"
    source = lambda el, k: f"? {why[el, k]}" if (el, k) in why else t.of(el, k) + (yet(t.of(el, k), blind[el, k]) if (el, k) in blind else "")
    row = lambda el, k, called: f"- {called}: {t.usual[el][k]} \u2190 {source(el, k)}" + (f" \u2192 {', '.join(t.goes(el, k))}" if t.goes(el, k) else "")
    bare_ = lambda els: f"can't be compared, {no_fields(els)}" if els else "no view or command stands there yet"
    on = lambda x, called: f"- {called} ({x[1]}): " + (x[3] or ("like no field of what it shows or sends there" if x[3] == "" else bare_(x[4])))
    if kind == "field":
        _, there, seen = having(m, name)
        return "\n".join([row(el, k, f"{el}.{k}") for el, k in there] + [on(x, f"{x[2]} on {x[0]}") for x in seen])
    if kind in ("slice", "workflow"):
        moments = [mo for w, sl, _, mos in runs_of(m) if (sl if kind == "slice" else w["name"]) == name for mo in mos]
        els, at = uniq(n for mo in moments for n in [mo.get("command"), mo.get("view"), *(plain(e["name"]) for e in mo.get("events", []))] if n), {mo.get("slice") or name for mo in moments}
        parts = [[el, *(row(el, k, k) for k in t.usual[el])] for el in els if t.usual.get(el)] + [[who, *(on(x, x[2]) for x in shown if x[0] == who and x[1] in at)] for who in uniq(x[0] for x in shown if x[1] in at)]
        return "\n".join(since_called(m, wanted, kind, name) + [l for part in parts for l in part] or [name, "no fields yet"])
    rows = [on(x, x[2]) for x in shown if x[0] == name] if kind == "screen" else [row(name, k, k) for k in t.usual.get(name, {})] if kind in ELEMENTS else \
        [f"a {kind} has no fields of its own; `show` tells what is in it"]
    return "\n".join(since_called(m, wanted, kind, name) + [name] + (rows or ["no fields yet"]))


# ---- checking and changing it --------------------------------------------
def check(m, board=()):
    """Warnings against the method's rules (CHECKLIST.md), names that a spec or a view uses and nothing records, and what to look into. An event another domain on the board takes in counts as read."""
    from gate import adrift, to_look_into
    from layout import Region
    region, lost = Region(json.loads(json.dumps(m)), {n for n, _ in taken(m, board)}, third_parties(board or [ends(m)])).build(), "Scenarios are given events nothing in the region records: "
    loose = adrift(m, {n for e in board if e["region"] != m["region"] for n in e["names"]})
    unknown = {n for rule, n, _ in loose if rule == "Unknown name"}
    facts = [f for f in to_look_into(m, board, region) if not (f.startswith(lost) and set(f[len(lost):].split(", ")) <= unknown)]      # those the warnings name, each with its scenario
    return uniq(region.warnings + [f"{rule}: {said}" for rule, _, said in loose if rule not in DRAWN]), uniq(facts)


DRAWN = ("No source", "Implausible order", "No to-do list", "Unlisted lane", "Unknown status")      # what layout.py says itself, in words of its own


def changes(old, new, drawn=False, remove=()):
    """What changed between two versions of a model, in words. `drawn`: both were read back from a board, where a note only stands near what it is about. `remove`: what is gone by the
    edit's own word, so not renamed."""
    from gate import other_names, renamed
    first, names, (strict, old) = old, [] if drawn else other_names(old, new, remove)[0], renamed(old, new, remove)
    out = [f"renamed {a} \u2192 {b}" for a, b in strict.items()]
    for kind, a, b in [t for t in names if t[0]]:
        old = with_name(old, a, b, None if kind == "domain" and a not in all_names(new) else kind)
        out += [f"renamed {kind + ' ' if kind not in (*ELEMENTS, *ACTORS) else ''}{a} \u2192 {b}"] * (strict.get(a) != b)      # a slice changed together with its command is told once
    texts = lambda m: [*m["workflows"], *m.get("findings", [])]
    kept = {x[k] for x in texts(new) for k in PROSE if x.get(k)}
    for x, was in zip(texts(old), texts(first)):                      # a text that still says the old name didn't change
        x.update({k: was[k] for k in PROSE if was.get(k) in kept and x[k] not in kept})
    known = [(a, b) for m in (first, old) for a, bs in m.get("formerly", {}).items() for b in bs] + [t[1:] for t in names]
    out += [f"+ formerly {a} \u2192 {b}" for a, bs in new.get("formerly", {}).items() for b in bs if not drawn and (a, b) not in known]
    def compare(what, a, b, say=None):
        out.extend(f"- {what} {k}" for k in a if k not in b)
        out.extend(f"+ {what} {k}" for k in b if k not in a)
        for k in b:
            if k in a and a[k] != b[k]:
                out.append(f"~ {what} {k}: " + (say(a[k], b[k]) if say else "changed"))
    lanes = lambda m: {**m["lanes"], "processors": [p for p in [m["lanes"].get("processors")] if p], "external": [l for l in m["lanes"].get("external", []) if l not in m["lanes"].get("third", [])]}
    for key, word in (("roles", "people"), ("processors", "system"), ("events", "events"), ("external", "outside"), ("third", "third parties")):
        a, b = (lanes(m).get(key, []) for m in (old, new))
        out += [f"~ {word}: " + (", ".join([f"+ {l}" for l in b if l not in a] + [f"- {l}" for l in a if l not in b]) or "their order")] if a != b else []
    out += [f"~ {k}: {old.get(k) or 'none'} \u2192 {new.get(k) or 'none'}" for k in (("project",) if drawn else (*ONCE, "x", "y")) if old.get(k) != new.get(k)]
    compare("workflow", *({w["name"]: (w.get("purpose"), w.get("summary"), w.get("status")) for w in m["workflows"]} for m in (old, new)),
            lambda a, b: f"status {a[2]} \u2192 {b[2]}" if a[2] != b[2] else "text")
    bare = lambda mo: {k: v for k, v in mo.items() if k not in ("status", "slice")}
    homes = {k for m in (old, new) for k in slices_of(m)}
    several = [] if drawn else [n for w, n in homes if any(o == n and v != w for v, o in homes)]      # a slice that stands in more than one workflow
    def body(m):
        return {f"{name} ({w})" if name in several else name: (v["status"], [flow(mo) for r in v["runs"] for mo in r], [bare(mo) for r in v["runs"] for mo in r]) for (w, name), v in slices_of(m).items()}
    def loose(m, other):                                              # the first steps have no slices yet
        return {w["name"]: (None, [flow(mo) for mo in w["moments"] if not mo.get("slice")], [bare(mo) for mo in w["moments"] if not mo.get("slice")]) for w in m["workflows"] if w["name"] in [o["name"] for o in other["workflows"]]}
    def on_screens(a, b):                                             # the same steps, and a screen of theirs shows something else
        out, on = [], lambda t: [*t.get("fields", []), *(f"[{x}]" for x in t.get("actions", []))]
        for s, t in ((x.get(k) or {}, y.get(k) or {}) for x, y in zip(a, b) for k in ("trigger", "reader")):
            was, now = on(s), on(t)
            parts = [f"- {f}" for f in was if f not in now] + [f"+ {f}" for f in now if f not in was]
            out += [f"{t['screen']}: {', '.join(parts)}"] if t.get("screen") and parts else []
        return uniq(out) or ["screen or lane"]
    def slices(a, b):
        said = [f"{a[0] or 'no status'} \u2192 {b[0] or 'no status'}"] if a[0] != b[0] else []
        said += [f"now {'; '.join(l for l in b[1] if l not in a[1])}"] if set(b[1]) - set(a[1]) else ["order"] if a[1] != b[1] and sorted(a[1]) == sorted(b[1]) else ["lost a step"] if a[1] != b[1] else on_screens(a[2], b[2]) if a[2] != b[2] else []
        return ", ".join(said)
    compare("slice", body(old), body(new), slices)
    compare("steps not sliced yet in", loose(old, new), loose(new, old), slices)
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
    notes = [{}, {}]
    for m, on in zip((old, new), notes):
        for f in m.get("findings", []):
            on.setdefault(f["text"], []).append("" if drawn else f.get("on") or f.get("slice") or f.get("workflow") or "the domain")
    compare("note", *notes, lambda a, b: f"now on {join_list(b)}")
    if not out and not drawn:                                         # nothing passes without a word, whatever it is
        a, b = (Writer({**m, "log": []}).text().replace("\n# Log\n", "\n").splitlines() for m in (old, new))
        out = [f"~ line: {l.strip()}" for l in b if l not in a][:3] or ["~ order of the lines"] * (a != b)
    return out


DIRECT = r"^- ! Direct read \((.+?) \u2192 (.+?)\): (.*)$"            # in a Landscape: only the outline with the view tells of it (crossings), so without that nothing else does


def beside(mine):
    """What lies around these outlines, [(file, model)], as far as their folder holds it: the others on their board, [(file, model)], which the page beside them names; the edge of every domain, in the board's
    order, from its outline where that lies there under the name the overview gives it, else from what the overview tells; why an outline couldn't be read, {domain: (its file, the reason)}; and whether
    nothing there tells what else is on the board."""
    rest, board, away, known = [], [], {}, str(mine[0][0]).endswith(".html") or len(mine) > 1
    for where in uniq(pathlib.Path(f).parent for f, _ in mine):
        _, land, pieces = cut(overview_beside(where / "index.html") or "")
        there = {m["region"] for f, m in mine if pathlib.Path(f).parent != where} | {e["region"] for e in board}      # one board may lie in several folders
        at = {place(pieces, m, pathlib.Path(f).name)[0]: m for f, m in mine if pathlib.Path(f).parent == where}
        for i, p in enumerate(pieces):
            file = PIECE.match(p)
            if i in at:
                board.append(ends(at[i]))
            elif file and told_ends(p)["region"] not in there:
                try:
                    rest.append((str(where / file[1]), load(where / file[1])))
                    board.append(ends(rest[-1][1]))
                except (OSError, Bad) as err:
                    board.append(told_ends(p))
                    here = board[-1]["region"]
                    board[-1]["crosses"] += [("view", a, what, [], None, "", "") for a, b, names in re.findall(DIRECT, land, re.M) if b == here for what in split_list(names)]
                    away[here] = (file[1], "can't be read" if isinstance(err, Bad) else "isn't beside this file")
        known = known or bool(pieces)
    return rest, board + [ends(m) for _, m in mine if not any(e["model"] is m for e in board)], away, not known


def shared(e, o):
    """What lies between two domains, as the first one has it: what it says crosses, and those of its events that the other takes in, with their fields."""
    return [x[:4] for x in e["crosses"] if x[1] in o["names"]], [(x[2], e["records"].get(plain(x[2]))) for x in o["crosses"] if x[1] in e["names"] and e["records"]]


# ---- since the last save -------------------------------------------------
UNKNOWN = "unknown"                                                   # what an outline was before a change that nobody kept it from


def told_of(seen, region, file):
    """A domain's part of an overview, as its last save wrote it. Empty where there is none."""
    pieces = cut(seen)[2] if seen else []
    at = place(pieces, {"region": region}, file)[0]
    return "" if at is None else pieces[at]


domain_of = lambda text: (re.search(r"^# (.+?)\s*$", text, re.M) or [""] * 2)[1]      # from the outline's text, which may be too damaged to parse
FRAME = re.compile(r"^(?:- (?:project|language|people|events|outside|third parties|system): \S.*|- status: \d.*|### .+ \[(?:planned|in progress|done)\])$", re.M)
STEPS = re.compile(r"^(?:- (?:command|view|event|screen|spec)|  - (?:screen|caller|processor|event|from)) \S", re.M)
is_outline = lambda text: bool(domain_of(text) and FRAME.search(text)) and len(STEPS.findall(text)) > 1      # by its form: a damaged one doesn't parse, and is what to look for


def as_saved(seen, file, text):
    """Whether an outline is as its last save left it, by the overview. None when that can't say: it doesn't have the domain, or is from before 0.48."""
    left = told_print(told_of(seen, domain_of(text), file))
    return left == fingerprint(text) if left else None


def unsaved(path):
    """The domains in a file that aren't as their last save left them, by the fingerprints in the page beside it, or in the file itself when that is the whole board."""
    path = pathlib.Path(path)
    if is_json(path):
        return []
    seen, out = held(path.read_text(encoding="utf-8"), "overview") if path.suffix == ".html" else overview_beside(path), []
    for text in texts_in(path):
        file = (PIECE.match(told_of(seen, domain_of(text), path.name)) or [None, path.name])[1]
        if as_saved(seen, path.name, text) is False and (file == path.name or not (path.parent / file).exists()):      # a copy kept beside it is none of the board's
            out.append(domain_of(text))
    return out


def drawn_by(page):
    """The files with the outlines that a page draws: those beside it, as far as they are here, or the page itself when it holds them."""
    html = pathlib.Path(page).read_text(encoding="utf-8")
    return [page] if held(html, "model") else [f for f in (pathlib.Path(page).parent / n for n in PIECE.findall(held(html, "overview"))) if f.is_file()]


def past_the_gate(paths):
    """The same for several files, in words."""
    return [f"{pathlib.Path(p).name}{f' ({r})' if str(p).endswith('.html') else ''} isn't as its last save left it. Unless that is your own change, somebody made it without a save, and nothing has "
            "checked it (GATE.md -> A change past the gate)." for p in paths for r in unsaved(p)]


def parts_of(p):
    """A domain's part of an overview, piece by piece: its index lines, [a block for each workflow with the steps of its slices], what is open, and what changed before the last change. A big board
    leaves some of these out (fit), and what stands there is whole."""
    index, *flows = p.rstrip("\n").split("\n\n")
    before, still = (flows.pop() if flows and flows[-1].startswith(title + "\n") else "" for title in ("Before the last change:", "Open:"))
    return index, flows, still, before


laid = lambda index, flows, still="", before="": "\n\n".join(filter(None, [index, *flows, still, before])) + "\n\n"      # and put together again
counted = lambda index, what: int((re.search(rf"(\d+) {what}s?\b", re.split(r": (?=\d+ workflows?, )", index.split("\n")[0])[-1]) or [0, 0])[1])      # how many a domain has, by its first line


slices_told = lambda index: [n for l in index.splitlines() if l.startswith("  ") for n in re.split(r", (?:[\u25cb\u25d0\u25cf] )?", re.sub(r"^  (?:[\u25cb\u25d0\u25cf] )?", "", l))]
lines_told = lambda text: [unsigned(l) for l in re.findall(r"^  [\u25cb\u25d0\u25cf-] (.*?)(?: \u00b7 \d+ specs?)?$", text, re.M)]      # each slice's steps, without its state and how many specs it has
names_told = lambda line: [n for n in re.split(r"; | \u2192 | \u21d2 |, |: |(?<=\]) ", line) if n]      # one that holds a separator comes in pieces, but so it does before a change and after it
itself = lambda name: re.sub(r"( again| \u00b7 \d+ specs?)+$", "", name)      # without what stands behind it in some places only


def places_told(text, slices):
    """What an overview tells of each of these slices: {slice: [the steps at each of its places]}. `Pay: at night` may be one beside `Pay`, so the longest name that fits counts."""
    out = {name: [] for name in sorted(slices, key=len, reverse=True)}
    for line in lines_told(text):
        name = next((n for n in out if re.match(rf"{re.escape(n)}( again)?(: |$)", line) or itself(n) == itself(line)), None)
        if name:
            out[name].append([s for s in re.sub(r"^( again)?(: )?", "", line[len(name):]).split("; ") if s])
    return out


def steps_told(text, slices):
    """The steps that an overview tells, each as (from, to): from a screen to its command, from that to its event, from an event to a view and on to who reads it. A step reads the same in whatever slice it
    stands and whatever stands beside it, so none is missing when things only moved. That doesn't go for one that leads to a \u2699, nor for the name of what is behind it, so those don't count. None where the
    name of one of these `slices` can't be told from its steps. Their number stands on boards that another version reads: who counts otherwise has to call it something else, or steps would seem to be gone."""
    if any(re.search(r"; | \u2192 | \u21d2 |\] ", name) for name in slices):
        return None
    out = set()
    for step in [s for l in lines_told(text) for s in l.split("; ")]:
        first, *more = re.split(r" \u2192 | \u21d2 |(?<=\]) ", re.sub("\u2699.*?(?= \u2192 |$)", "\u2699", step))
        way = [part.split(", ") for part in [first.rsplit(": ", 1)[-1], *more]]      # the slice's name stands in front of the first
        out |= {(a, itself(b)) for one, two in zip(way, way[1:]) for a in one for b in two if a and b not in ("", "\u2699")}
    return out


def gone_since(p, m):
    """What a domain's part of an overview still tells and its outline no longer has, as gate.gone gives it: workflows, slices, steps and open notes by name, scenarios by their number,
    and so whatever a big board leaves out of the overview. It is all there is to go by when an outline was changed without a save and nobody has it as it was. A save stops at each of them, so
    what is called gone is gone: nothing that only stands elsewhere now, whatever its name holds."""
    (index, told_, still, _), flows, slices, notes = parts_of(p), [w["name"] for w in m["workflows"]], uniq(k[1] for k in slices_of(m)), m.get("findings", [])
    then, named, still = lambda what: counted(index, what), slices_told(index), still.splitlines()[1:]
    was, is_, moments = "\n\n".join(told_), "\n".join(told(m)), [mo for w in m["workflows"] for mo in w["moments"]]
    geared = [(mo, t["processor"]) for mo in moments for t in (mo.get("trigger"), mo.get("reader")) if t and t.get("processor")]      # these read otherwise in the slice that has the processor's name
    here = {itself(n) for l in lines_told(is_) + [unsigned(flow(mo, sl)) for mo, name in geared for sl in (None, name)] for n in names_told(l)}
    out = [("workflow", l[2:]) for l in [l for l in index.splitlines()[1:] if l.startswith("- ")][:then("workflow")] if l[2:] not in flows]
    out = [[kind, name, "", []] for kind, name in uniq(out + [("slice", n) for n in named if not any(n in o for o in slices)])]
    for line in filter(None, map(names_told, lines_told(was))):       # a slice that is gone took its steps with it
        host = next((t for t in out if t[:2] == ["slice", itself(line[0])]), None)
        lost = [["step", n, "", []] for n in uniq(line) if itself(n) not in here and not (host and itself(n) == host[1])]
        (host[3] if host else out).extend(lost)
    before_, now_ = (places_told(text, {*named, *slices}) for text in (was, is_))
    for name in [n for n in slices if len(before_[n]) > len(now_[n]) and [*map(itself, now_)].count(itself(n)) == 1]:      # one that stands there still, and at fewer places
        rest = "; ".join(s for steps in now_[name] for s in steps)    # when two of them only came together, all that they held is there
        if any(s not in rest and all(itself(n) in here for n in names_told(s)) for steps in before_[name] for s in steps):
            out.append(["step", f"{name} again", "", []])
    out += [["note", l.strip(), "", []] for l in still if not any(l.strip().startswith(f["text"]) for f in notes)]
    left = steps_told(is_, slices)
    now = {**({} if left is None else {"step": len(left | (steps_told(was, named) or set()))}), "spec": len(m.get("specs", [])), **({} if named or not then("slice") else {"slice": len(slices)}),      # of the steps, those that aren't told here
           **({} if still else {k: sum(f.get("kind", "problem") == k for f in notes) for k in ("problem", "question", "assumption")})}
    each_ = [t for i, t in enumerate(out) if t[:2] not in [o[:2] for o in out[:i]]]
    return each_ + [["count", f"{then(k) - n} of {then(k)} {k}s", "", []] for k, n in now.items() if then(k) > n]


FROM_MEMORY = "Nobody has this outline as it was, so what is gone is told from the overview of its last save: workflows, slices, their steps, open notes, and how many scenarios. Of a field, an arrow, or a step that stands elsewhere too, it knows nothing."


def before(path, new, seen, was):
    """The outline that a change was made on, with what of it only the overview still tells; and why `was` can't be that outline, in words, empty when it can."""
    p = told_of(seen, new["region"], path.name)
    left = told_print(p)
    if was == UNKNOWN:
        why = "" if p and left != fingerprint(path.read_text(encoding="utf-8")) else f"{path.name} is just as its last save left it, so there is nothing to look into." if p else "The board has no such domain yet: save a new one without `--was`."
        return None, [] if why else gone_since(p, new), why
    old, text = load(was), pathlib.Path(was).read_text(encoding="utf-8")
    last = (re.search(r"^- last change: (.*)$", p, re.M) or [""] * 2)[1]
    through = last and [l[:200] for l in new.get("log", [])[:1]] == [last] and new["log"][1:] == old.get("log", [])[:19]      # the file went through that save itself, and this is what it was before
    if not left or through or left in (fingerprint(text), fingerprint(write(old))):
        return old, [], ""
    return old, [], f"{pathlib.Path(was).name} isn't the outline from before this change: by the fingerprint on the board, the last save left {path.name} otherwise.\n" \
                    "- Either the copy was made after the change. Make it again from the board's own file.\n" \
                    f"- Or somebody changed {path.name} on the board without a save. See to that first (GATE.md -> A change past the gate)."


def save(path, was=None, who=None, remove=(), leave=(), idle=None, came=None):
    """The outline let through the gate, tidied and logged, and its own part of the page's overview brought up to date with the Landscape: no other domain's file is touched. Those
    beside it are read, to check both ends of what crosses. When something stands in the way, nothing is written. Last in the answer: the names this domain or a part of it went by
    until now, each with the domains that still call it so; what the change leaves to look at (gate.to_settle); and what may only have another name now (gate.other_names). `idle` takes
    the flags that name nothing here, when they may be meant for another outline of the same edit; `came` has the edges of those others as they were (gate.opened)."""
    from gate import called, gate, left_behind, other_names, to_settle
    path, slips = changeable(path), []
    guard(path)
    if was and pathlib.Path(was).resolve() == path.resolve():
        sys.exit(f"--was is the outline as you got it, in a copy made before the change; this is {path.name} itself")
    new, seen = load(path, slips), overview_beside(path)
    if not was and (seen is None or told_of(seen, new["region"], path.name)):
        sys.exit(f"What was it before? save {path} --was <the outline as you got it>" + (". Or `open` the board's files in a fresh folder, and change them there: it keeps how they came" if seen else
                 "; a new domain needs the board's index.html beside it, and a new board is made with `page` (PAGE.md -> Making it)"))
    (old, missed, stop), (_, board, away, _) = before(path, new, seen, was) if was else (None, None, ""), beside([(path, new)])
    stop = stop or gate(new, slips, board, old, remove, leave, missed, idle, came)
    if stop:
        sys.exit(f"Nothing was saved: {path.name} and the board stay as they are.\n\n{stop}" + (f"\n\n{FROM_MEMORY}" if missed else ""))
    pairs, unsure = other_names(old, new, remove) if old else ([], [])
    forget = taken_back(old or {}, new, remove)
    said = changes(old, new, remove=remove) + [f"- formerly {a}" for a in forget] if old else ["checked after a change that was made without a save"] + [f"- {called(t)}" for t in missed] if was else [f"+ domain {new['region']}"]
    if said:
        short = "; ".join(said) if len(said) < 4 or len("; ".join(said)) <= 240 else "; ".join(said[:3]) + f"; and {len(said) - 3} more"
        new["log"] = [f"{datetime.now():%Y-%m-%d %H:%M}" + (f" {who}" if who else "") + f" v{dotted(OURS)}: {short}"] + (old or (new if was else {})).get("log", [])[:19]
    new["formerly"] = former(new, [t[1:] for t in pairs], old, forget)
    put(path, new, None if is_json(path) else path.read_text(encoding="utf-8"))
    if seen is not None:
        html = path.parent / "index.html"
        html.write_text(tell(html.read_text(encoding="utf-8"), overview_with(seen, new, path.name, board, away, ends(old) if old else None)), encoding="utf-8")
    return said, new, board, away, seen is not None, left_behind(old, new, board), to_settle(old, new, board, remove) if old or not was else None, unsure


def all_names(m):
    """Everything in a model that goes by a name: the domain, its workflows, slices, elements and lanes, and what only specs tell."""
    return {m["region"]} | {n for w in m["workflows"] for mo in w["moments"] for n in names_of(mo) + [mo.get("slice")] if n} | {w["name"] for w in m["workflows"]} | \
        {l for v in m["lanes"].values() for l in (v if isinstance(v, list) else [v])} | {plain(x["name"]) for s in m.get("specs", []) for p in ("given", "when", "then") for x in s[p]}


PROSE = ("text", "purpose", "summary")                                # what people write in sentences: a name can stand in it
ELEMENTS, ACTORS = ("command", "view", "event"), ("screen", "caller", "processor", "placeholder")
HOLDS_NAME = {"domain": ("region",), "workflow": ("workflow",), "slice": ("slice",), "spec": ("title",), **{k: ("command", "view", "name", "fed_by", "reads", "on") for k in ELEMENTS}, **{k: (*ACTORS, "on") for k in ACTORS}}
AS = {"domain": ("region", "events", "lane"), "person": ("roles", "role", "caller"), "system": ("external", "third", "calls", "caller", "lane"),      # what a name can be besides a card's: with_name takes these too
      "card": ("command", "view", "name", "fed_by", "reads", "on", "slice", "workflow", "title", "screen", "processor", "placeholder")}


def with_name(m, old, new, kind=None):
    """A model in which something goes by another name, wherever it is used, in notes and in written sources too. `kind`: only what is of that kind, where something else may have the
    name as well. A slice mostly shares one with its processor, and often with its command. One of `AS`: only what the name stands for there, and no sentence, because nobody can tell
    which of the two that means."""
    longer = sorted((n for n in all_names(m) if old in n and n != old), key=len, reverse=True)
    whole = re.compile("|".join([re.escape(n) for n in longer] + [rf"(?<!\w){re.escape(old)}(?!\w)"]))
    source, keys, card = re.compile(rf"( \u2190 ){re.escape(old)}(?=\.|$)"), kind if isinstance(kind, tuple) else HOLDS_NAME.get(kind), kind in (None, AS["card"], *ELEMENTS)
    def walk(x, key=None):
        if isinstance(x, dict):                                       # a workflow's own name stands under the same key as an event's
            theirs = kind == AS["system"] and by_hand(m, x)
            return {(new if k == old and key == "fields" and card else k): v if theirs and k == "caller" else walk(v, "workflow" if k == "name" and "moments" in x else k) for k, v in x.items()}
        if isinstance(x, list):
            return [walk(v, key) for v in x]
        if isinstance(x, str) and key not in ("log", "kind"):
            y = source.sub(lambda g: g[1] + new, x) if card else x
            if key in PROSE and not isinstance(kind, tuple):
                return whole.sub(lambda g: new if g.group() == old else g.group(), x)
            return y if keys and key not in keys else new if x == old else "??? " + new if x == "??? " + old else y
        return x
    return walk(m)


KEPT = 100                                                            # so many former names an outline keeps, the newest


def addressed(m):
    """The names that the addresses on a page are made of: the domain's, its workflows', slices' and specs', and whatever stands on a card."""
    return {m["region"]} | {n for w in m["workflows"] for n in [w["name"], *(n for mo in w["moments"] for n in names_of(mo) + [mo.get("slice")] if n)]} | {s["title"] for s in m.get("specs", [])}


def former(m, names=(), old=None, forget=()):
    """What a model's things went by before, as {former name: [what they are called now]}, the newest first: a link with an old name still leads there. `names`: what an edit changed,
    as [(from, to)]. `old`: the model it started from, whose former names no edit of the file loses; `forget` takes one out. What is gone takes its former names with it."""
    here, now, out = addressed(m), {}, {}
    known = addressed(old) | {b for bs in old.get("formerly", {}).values() for b in bs} if old else set()
    for a, b in names:
        now.setdefault(a, []).append(b)
    before = [(a, b) for x in (m, old or {}) for a, bs in x.get("formerly", {}).items() for b in bs]
    for a, b in [*names, *before]:
        for b in ([b] if b in here else []) + (now.get(b, []) if (a, b) not in names or b not in here else []) or [b]:       # its name may have changed again, for one of the things that had it or for all; or it was free for this one
            if a != b and a not in forget and (b in here or b not in known) and b not in out.get(a, []) and sum(map(len, out.values())) < KEPT:      # a name that nobody knows stays, for the gate to tell
                out.setdefault(a, []).append(b)
    return out


def taken_back(old, new, remove):
    """The former names that `--remove` takes out. One that something had until this very edit is not meant: that is gone itself."""
    went = addressed(old) - addressed(new) if old else set()
    return [a for a in {**old.get("formerly", {}), **new.get("formerly", {})} if a.lower() in [r.lower() for r in remove] and a not in went]


def perhaps(unsure):
    """What may only have another name since an edit. The script can't tell, but whoever made the edit can."""
    lines = [f"- formerly {quote(a, [ARROW])} \u2192 {quote(b, [])}" for _, a, b in unsure]
    return ["Something else stands in the place of what is gone here, so a link to that says it is gone. If one is only called otherwise now, put its line at the end of the file, under `# Log`, and save again:\n" + "\n".join(lines)] if lines else []


def places(old, new):
    """In how many lines of an outline a name changed, without the old one that is written down under `# Log`. A model has some names more than once where the outline has them once."""
    return sum(a != b for a, b in zip(*(write({**m, "log": [], "formerly": {}}).splitlines() for m in (old, new))))


def told_already(m, old, new, at=None):
    """That a slice, `at` or any with a scenario of the old title, has one of the new title; empty when none does."""
    titled = lambda title: [s["slice"] for s in m.get("specs", []) if s["title"] == title and at in (None, s["slice"])]
    return "".join(f"the slice '{sl}' has a spec '{new}' already" for sl in [sl for sl in titled(old) if sl in titled(new)][:1])


def rename(m, old, new):
    """A name, everywhere it is used: elements, slices, workflows, lanes, specs, notes and sources. Or a spec's title, or a field's: `Order placed.address` on that element, `address` on all that have it.
    And in how many places."""
    names, titles = all_names(m) | {x[1] for x in ends(m)["crosses"]}, {s["title"] for s in m.get("specs", [])}      # a system may stand after `calls` alone
    if old not in names | titles:
        now = rename_field(m, old, new) or sys.exit(f"Nothing is called '{old}'" + "".join(f"; did you mean '{n}'?" for n in sorted(names | titles) if old.lower() in n.lower())[:300])
    elif old in names and new in names:
        sys.exit(f"'{new}' is already a name in this model; two things under one name would become one")
    elif old not in names and told_already(m, old, new):
        sys.exit(told_already(m, old, new))
    else:
        now = with_name(m, old, new, None if old in names else "spec")
        now = {**now, "formerly": former(now, [(old, new)])} if old in addressed(m) else now
    return now, places(m, now)


told_fields = lambda m: [(plain(x["name"]), x["fields"]) for s in m.get("specs", []) for part in ("given", "when", "then") for x in s[part] if x.get("fields")]


def field_in(m, name):
    """What has a field of this name, `Order placed.address` or `address` alone, beside its card or in a scenario: (the element it names, all that have it, the field's own name)."""
    usual, told = usual_fields(m), told_fields(m)
    uses = lambda n, k: k in map(key_of, usual[n]) or any(n == x and k in map(key_of, lines) for x, lines in told)      # a scenario can still have the old name when the card has the new one
    el = max((n for n in usual if name.startswith(n + ".") and uses(n, name[len(n) + 1:])), key=len, default=None)
    k = name[len(el) + 1:] if el else name
    return el, [el] if el else [n for n in usual if uses(n, k)], k


def rename_spec(m, old, new, at):
    """The same for the scenario of one slice, where another slice has one of that title as well."""
    now = {**m, "specs": [{**s, "title": new} if s["title"] == old and s["slice"] == at else s for s in m["specs"]]}
    return {**now, "formerly": former(now, [(old, new)])}, places(m, now)


def rename_field(m, old, new):
    """The same for a field: beside its element, in every spec and in the sources that name it. None when nothing has such a field."""
    m = json.loads(json.dumps(m))
    usual, told, (el, own, k) = usual_fields(m), told_fields(m), field_in(m, old)
    has, new = lambda n, k: k in map(key_of, usual[n]), new[len(el) + 1:] if el and new.startswith(el + ".") else new
    if not own:
        return None
    if not re.fullmatch(KEY, new):
        sys.exit(f"'{new}' can't be a field's name: it has letters, digits, `_`, `-`, `.` and `[]`, and no spaces")
    if any(has(n, k) and has(n, new) for n in own):
        sys.exit(f"'{next(n for n in own if has(n, k) and has(n, new))}' has a field '{new}' already; two fields under one name would become one")
    for n, lines in told:
        if n in own and not has(n, k) and k in map(key_of, lines):    # what the scenario gives stands beside the card's usual value, and takes its place now
            lines[:] = [l for l in lines if key_of(l) != new or l not in usual[n]]
    sources = {f"{n}.{k}": f"{n}.{new}" for n in own} | ({} if el else {k: new})
    for n, lines in [*m.get("fields", {}).items(), *told]:
        for i, l in enumerate(lines):
            value, arrow, src = (re.sub(rf"^{re.escape(k)}(?=:)", new, l) if n in own else l).partition(" \u2190 ")
            lines[i] = value + arrow + sources.get(src, src)
    return m


def bearers(models, board, name):
    """What goes by a name on a board, one thing at a time, as {is: in words, call: how to name this one alone, kind, of: whose it is, at: {domain: as what it has the name there (AS)}}. What crosses is one
    thing wherever it stands: an event where it is recorded and where it is taken in from there, a domain in all that name it, a person or another system in every outline."""
    from gate import things
    edge, home, out, regions, takes = {e["region"]: e for e in board}, homes(board), [], [m["region"] for m in models], {}
    link, them = lambda region, kind: f"{in_address(region)}--{kind}-{in_address(name)}", lambda names: listed(names, "and")
    owner = home.get(name, {}).get("region")
    using = [r for r in regions if r != owner and (any(x[1] == name for x in edge[r]["crosses"]) or name in edge[r]["model"]["lanes"].get("external", []))]      # as a system beyond their edge
    if owner or using:
        out.append({"is": f"the domain {name}" if owner == name else f"a part of {owner}" if owner else f"another system for {them(using)}", "call": "#" + in_address(name) if owner == name else f"system {name}",
                    "kind": "system", "of": owner, "at": {**({owner: "domain"} if owner in regions else {}), **dict.fromkeys(using, "system")}})
    people = [r for r in regions if name in edge[r]["people"] or name in edge[r]["model"]["lanes"].get("roles", [])]
    out += [{"is": f"a person in {them(people)}", "call": f"person {name}", "kind": "person", "of": None, "at": dict.fromkeys(people, "person")}] if people else []
    for r in regions:                                                 # {who an event of this name is said to come from: who takes it in from there}
        for kind, other, what, *_ in edge[r]["crosses"]:
            if kind == "event" and plain(what) == name:
                takes[home[other]["region"] if other in home else other] = uniq(takes.get(home[other]["region"] if other in home else other, []) + [r])
    stores = [r for r in regions if name in edge[r]["records"]]
    for of in uniq(stores + list(takes)):
        by, users = [of] * (of in stores), takes.get(of, [])
        out.append({"is": f"an event of {of}" + f" (taken in by {them(users)})" * bool(users), "call": link((by + users)[0], "event"), "kind": "event", "of": of, "at": dict.fromkeys(by + users, "card")})
    for m in models:                                                  # what else has it in one outline is one thing there: a slice mostly shares its name with its processor
        r = m["region"]
        kinds = uniq(k for k, n, _ in things(m) if n == name and k in KINDS and not (k == "caller" and r in using + people))
        slices = uniq(s["slice"] for s in m.get("specs", []) if s["title"] == name)
        if kinds == ["spec"] and len(slices) > 1:                     # each slice's scenario is one of its own
            out += [{"is": f"a spec of the slice '{sl}' in {r}", "call": f"{link(r, 'spec')}--{in_address(sl)}", "kind": "spec", "of": r, "in": sl, "at": {r: "card"}} for sl in slices]
        elif not any(x["at"].get(r) == "card" for x in out) and (kinds or name in all_names(m) and not any(r in x["at"] for x in out)):
            out.append({"is": f"{them([f'a {k}' for k in kinds]) or 'a name'} in {r}", "call": link(r, kinds[0]) if kinds else "", "kind": "card", "of": r, "at": {r: "card"}})
    return out


def fields_named(models, board, name):
    """The same for a field: one thing on an event that crosses, in all that have the event, and else one in each outline that has it."""
    out, left, has = [], {}, {m["region"]: field_in(m, name) for m in models}
    for r, (_, own, k) in has.items():
        for el in own:
            ends_ = [x for x in next((x["at"] for x in bearers(models, board, el) if x["kind"] == "event" and r in x["at"]), {}) if el in has[x][1]]
            if len(ends_) < 2:
                left[r] = "field"
            elif not any(x["call"] == f"{el}.{k}" and r in x["at"] for x in out):
                out.append({"is": f"a field of the event '{el}' in {listed(ends_, 'and')}", "call": f"{el}.{k}", "kind": "field", "of": r, "at": dict.fromkeys(ends_, "field")})
    return out + [{"is": f"a field in {r}" + " beside that" * any(r in x["at"] for x in out), "call": "", "kind": "field", "of": r, "at": {r: "field"}} for r in left]


CODE = " (from code)"                                                  # after a part's name, as the code has it: other outlines leave that out


def thing_named(around, old):
    """What is meant by a name on a board: (the name itself, all that goes by it, and what of that is meant). `person <name>`, `system <name>`, `event <name>` and the like, and the address of a link name one alone."""
    models, name, (word, _, rest) = [m for _, m in around.mine], old, old.partition(" ")
    every = found = bearers(models, around.board, old)
    if old.endswith(CODE) and homes(around.board).get(old[:-len(CODE)], {}).get("region", old[:-len(CODE)]) != old[:-len(CODE)]:
        name = old[:-len(CODE)]
        every = found = bearers(models, around.board, name)
    elif not every and word in ("person", "system") and rest:
        name, every = rest, bearers(models, around.board, rest)
        found = [x for x in every if x["kind"] == word]
    elif not every and (old.startswith("#") or "--" in old or " \u203a " in old or word in KINDS and rest):
        domain = next((r for r, names in [*((m["region"], areas(m)) for m in models), *((r, [in_address(r)]) for r in around.away)] if old.lstrip("#").lower() in names), None)
        at, name = (domain, domain) if domain else [(m["region"], n) for _, m, _, n in where_is(old, around.mine, (), around.away)][0]
        every = bearers(models, around.board, name)
        found = [x for x in every if (x["kind"] == "system" if domain else x["at"].get(at) == "card")]
        found = [x for x in found if x["kind"] == "spec" and told_in(old, x["in"])] or found
    return name, every, found or fields_named(models, around.board, name)


def on_the_page(e, name, thing, home):
    """Whether the page says that a domain has a name for the same thing. That is all there is to go by when its outline isn't here."""
    kind, whose = thing["kind"], lambda other: home.get(other, {"region": other})["region"]
    of_it = lambda way, other, what, *_: kind != "event" and other == name or kind != "system" and way == "event" and plain(what) == name and thing["of"] in (None, whose(other))
    return kind in ("person", None) and name in e["people"] or kind in ("system", "event", None) and (e["region"] == thing["of"] or name in e["names"] + e["third"] or any(of_it(*x) for x in e["crosses"]))


def whose(board, name):
    """Who goes by a name on a board, as [(what, in words)]: a domain or a part of one, another system, a person. As far as the page knows, also where an outline isn't here."""
    owner, lanes = homes(board).get(name, {}).get("region"), lambda e, key: e["model"]["lanes"].get(key, []) if e["model"] else []
    using = [e["region"] for e in board if not owner and (any(x[1] == name for x in e["crosses"]) or name in [*e["third"], *lanes(e, "external")])]
    people = [e["region"] for e in board if name in [*e["people"], *lanes(e, "roles")]]
    return [("domain", f"a name of the domain {owner}")] * bool(owner) + [("system", f"another system for {listed(using, 'and')}")] * bool(using) + [("person", f"a person in {listed(people, 'and')}")] * bool(people)


def new_name(new):
    """A new name as it goes into an outline, or why it can't be one."""
    if not new.strip() or new.strip().startswith(("???", "~ ")):
        sys.exit(f"'{new}' can't be a name" + (": `~` marks what the code has none for" if new.strip()[:1] == "~" else ": `???` marks what has none yet") * bool(new.strip()) + ".")
    return new.strip()


NO_NAME = "'{}' can't be a name: in an outline it would read as something else.".format


def rename_all(folder, old, new):
    """The same as `rename` in the outlines of a whole board, wherever the thing stands or nowhere. In words: what was changed, or what stands in the way."""
    slips, stop = {}, lambda why: sys.exit(f"Nothing was changed. {why}")
    around = Around([folder], slips)
    files, models, home = {m["region"]: pathlib.Path(f) for f, m in around.mine}, {m["region"]: m for _, m in around.mine}, homes(around.board)
    if not all(f.suffix == ".md" for f in files.values()):
        sys.exit(no_outline(folder))
    if around.lost:
        stop(f"{join_list(pathlib.Path(f).name for f in around.lost)} can't be read, so nobody knows whether '{old}' stands there too. `check {folder}` says why.")
    try:
        new, (name, every, found) = new_name(new), thing_named(around, old)
    except SystemExit as err:
        stop(err)
    if len(found) > 1:
        ways = [f'`rename {folder} "{x["call"]}" "{new}"`' if x["call"] else f'`rename {files[x["of"]]} "{name}" "{new}"`' for x in found]
        stop(f"'{name}' is {listed([x['is'] for x in found], 'and')}. Say which one is meant: {listed(ways)}.")
    thing = found[0] if found else {"kind": None, "of": None, "at": {}}
    coded = thing["kind"] == "system" and thing["of"] not in (None, name) and new.endswith(CODE)
    new = new[:-len(CODE)] if coded else new                          # that stands in the part's own outline alone
    there = [e["region"] for e in around.board if e["region"] in around.away and on_the_page(e, name, thing, home)]
    if there:
        has, isnt, them = ("has", "isn't", "it") if len(there) == 1 else ("have", "aren't", "them")
        stop(f"By the page, {listed([around.away[r][0] for r in there], 'and')} {has} '{name}' too, and {isnt} here. Get {them} from the board, `open {folder} FILE...` puts {them} beside the others, and do this again.")
    if not found:
        since = next((bs for m in models.values() for a, bs in m.get("formerly", {}).items() if a.lower() == old.lower()), [])
        if since:
            stop(f"'{old}' is called {listed(quoted(since), 'and')} now.")
        names = sorted({n for m in models.values() for n in all_names(m) | {s["title"] for s in m.get("specs", [])}})
        like = meant(old, names) or "".join(f"; did you mean '{n}'?" for n in names if old.lower() in n.lower())[:300]
        stop(f"Nothing in {listed(list(models))} is called '{old}'{like or '.'}" + f" {around.unread()}" * bool(around.away))
    what = "domain" if thing["kind"] == "system" and thing["of"] else thing["kind"]
    has = whose(around.board, new) if what in ("domain", "system", "person") else []
    if [k for k, _ in has] not in ([], [what]) or what == "domain" and has:      # two people, or two other systems, may turn out to be one; nothing else does
        stop(f"'{new}' is {listed([said for _, said in has], 'and')} already.")
    changed = {}
    for r, as_ in thing["at"].items():
        m, here = models[r], [x for x in every if r in x["at"]]
        if [x["kind"] for x in here].count("event") > 1:
            stop(f"{r} has two events called '{name}', {listed([x['is'] for x in here], 'and')}, and no line says which of them a view or a scenario means. Change that outline by hand, and the others with `rename FILE`.")
        lane = next((l for l in m["lanes"].get("events", []) if l == name + CODE and as_ == "domain" and thing["of"] != name), name)
        now = new + CODE * (lane != name or coded and as_ == "domain")
        try:
            if thing["kind"] == "spec" and told_already(m, name, new, thing["in"]):
                sys.exit(told_already(m, name, new, thing["in"]))
            changed[r] = rename_spec(m, name, new, thing["in"]) if thing["kind"] == "spec" else rename_one(m, lane, now, as_) if len({x["at"][r] for x in here}) > 1 else rename(m, lane, now)
        except SystemExit as err:
            stop(f"{files[r].name}: {err}")
        if slips[str(files[r])]:
            stop(f"{files[r].name} has lines that wouldn't come through. `check {folder}` says which.")
        if not holds(changed[r][0]):
            stop(NO_NAME(new))
    for r, (m, _) in changed.items():
        put(files[r], m)
    said = [f"{name} \u2192 {new}: " + ", ".join(f"{count(n, 'place')} in {files[r].name}" for r, (_, n) in changed.items()) + "."]
    said += [f"'{new}' was {has[0][1]}. They are one from now on, and no rename can part them again."] if has else []
    since = lambda x: x["is"].replace(f" in {name}", f" in {new}") if thing["kind"] == "system" and thing["of"] == name else x["is"]      # the domain that the others are in has the new name as well
    too = [since(x) for x in every if x is not thing and x["at"].keys() & thing["at"].keys()] if thing["kind"] != "field" else []
    if too:
        said.append(f"'{name}' goes on being {listed(too, 'and')}, so sentences there that say it are as they were: they may mean either.")
    else:
        rest = [(changed.get(r) or [m])[0] for r, m in models.items() if thing["kind"] != "field" and not any(r in x["at"] for x in every if x is not thing)]
        left = [l for m in rest for l in write({**m, "log": [], "formerly": {}}).splitlines() if re.search(rf"(?<!\w){re.escape(name)}(?!\w)", l)]
        said += [f'It is left in {count(len(left), "line")}, in a sentence or another name: `find {folder} "{name}"`.'] if left else []
    return " ".join([*said, around.unread()]).strip()


def rename_one(m, old, new, as_):
    """The same as `rename` for one of two things that have the name in this outline: only where it stands for that one (AS), and in no sentence."""
    if new in all_names(m):
        sys.exit(f"'{new}' is already a name in this model; two things under one name would become one")
    now = with_name(m, old, new, AS[as_])
    now = {**now, "formerly": former(now, [(old, new)])} if new in addressed(now) and (as_ == "card" or old not in addressed(now)) else now
    return now, places(m, now)


# ---- what is built by now ------------------------------------------------
def slice_named(around, wanted):
    """The one slice that a name stands for, in the outlines that were asked about: (its file, its name, what to know of that name). `show` may take a name for what it could be; who changes something must not.
    So a part of a slice's name isn't enough, and what is called so itself is meant before it. When no slice is, it stops, and says what the name stands for, or what could be meant."""
    ways = {}
    def look(m, name):                                                # of the things that have it in the same way the slices, for only they can be meant
        ways[m["region"]], hits = reading(m, name)
        return ways[m["region"]], [h for h in hits if h[0] == "slice"] or hits
    try:
        found = where_is(wanted, around.mine, around.rest, around.away, look)
    except SystemExit as err:
        sys.exit(f"{err}{'.' * (str(err)[-1] not in '.?')} {around.unread()}".strip())
    found = [x for x in found if x[2] == "slice"] or found
    file, m, kind, name = found[0]
    if kind != "slice":                                               # its slices are what can have a state
        own = uniq(sl for w, sl in slices_of(m) if w == name) if kind == "workflow" else uniq(stands_in(m, kind, name))
        what = f"a{'n' * (kind == 'event')} {kind}" if name.lower() == wanted.lower() else f"the {kind} {name}"
        sys.exit(no_card(wanted, [*around.mine, *around.rest], around.away) or f"'{wanted}' is {what} in {m['region']}, and only a slice has a state." + f" Its slice{'s' * (len(own) > 1)}: {join_list(own)}." * bool(own))
    if ways[m["region"]] >= PARTLY:
        whole_ = [f"'{n}' in {x['region']}" for _, x, _, n in found]
        sys.exit(f"'{wanted}' is only a part of a name: {listed(whole_, 'and')}. To change something, give all of it.")
    asked = [x for x in found if any(x[1] is m for _, m in around.mine)]
    if not asked:
        sys.exit(f"'{wanted}' is a slice of {listed([m['region'] for _, m, *_ in found], 'and')}, in {listed([pathlib.Path(f).name for f, *_ in found], 'and')}.")
    if len(asked) > 1:
        sys.exit(f"'{wanted}' is a slice in {listed([m['region'] for _, m, *_ in asked], 'and')}. Say which one is meant: {listed([f'`{areas(m)[0]}--slice-{in_address(name)}`' for _, m, _, name in asked])}.")
    file, m, kind, name = asked[0]
    known = since_called(m, wanted, kind, name)
    for region, (gone, why) in around.away.items():                   # what the overview has of an outline that nobody can look into
        if re.search(rf"^  (?:.*, )?(?:[\u25cb\u25d0\u25cf] )?{re.escape(name)}(?:, |$)", parts_of(told_of(overview_beside(file), region, gone))[0], re.M):
            known.append(f"{region} has a slice '{name}' too, which stays as it is, for {gone} " + ("can't be read." if why.startswith("can't") else "isn't here."))
    return file, name, known


def mark(path, words):
    """How far slices are built: `words` are their names and at the end a state, which each of them gets in every heading it has. Nothing else in the files changes, and nothing at all when a name isn't clear.
    In words: what each slice was and what it is, and at how many places."""
    n, state = next(((n, s) for n in (1, 2) for s in MARK if len(words) > n and bare(" ".join(words[-n:])) == bare(s)), (0, None))
    stop = lambda why: sys.exit(f"Nothing was changed. {why}")
    if not state:
        stop(f"'{words[-1]}' is no state. The last word says what the slices are now: {listed(list(MARK))}.")
    around, todo, out, new = Around([changeable(path)]), {}, [], {}
    if any(is_json(f) for f, _ in around.mine):
        stop(f"{path} holds models as JSON, and no outline. `convert` makes one of each.")
    for wanted in words[:-n]:
        try:
            file, name, known = slice_named(around, wanted)
        except SystemExit as err:
            stop(err)
        todo.setdefault(file, {})[name] = known
    for file, names in todo.items():
        with open(file, encoding="utf-8", newline="") as f:           # its line ends stay as they are, too
            at, lines, was = [], f.read().splitlines(keepends=True), {name: [] for name in names}
        parse("".join(lines), at=at)
        for i, name in ((i - 1, name) for i, rank, name in at if rank == RANKS["slice"] and name in names):
            was[name].append(SLICE.match(lines[i].strip())[2] or "no state")
            lines[i] = f"### {name} [{state}]" + lines[i][len(lines[i].rstrip("\r\n")):]
        for name, had in was.items():
            how = f"{state} already" if uniq(had) == [state] else f"{' and '.join(uniq(had))} \u2192 {state}"
            out += [*names[name], f"{name}: {how}, {count(len(had), 'place')} in {pathlib.Path(file).name}."]
        if any(uniq(had) != [state] for had in was.values()):
            new[file] = "".join(lines)
    for file, text in new.items():
        with open(file, "w", encoding="utf-8", newline="") as f:
            f.write(text)
    folder = in_edit(path)
    return "\n".join(out + [f"`save {folder} --by <skill>` checks that and says what to publish."] * bool(new and folder and (folder / ".before" / "index.html").is_file()))


def put_signs(path, words):
    """What stands before the names of cards, in the files: signs.sign has what it does."""
    from signs import sign
    mine = Around([changeable(path)]).mine
    if any(is_json(f) for f, _ in mine):
        sys.exit(f"Nothing was changed. {path} holds models as JSON, and no outline. `convert` makes one of each.")
    files = {}
    for f, _ in mine:
        with open(f, encoding="utf-8", newline="") as file:           # its line ends stay as they are
            files[f] = file.read()
    new, said = sign(files, words)
    for f, text in new.items():
        with open(f, "w", encoding="utf-8", newline="") as file:
            file.write(text)
    folder = in_edit(path)
    return "\n".join(said + [f"`save {folder} --by <skill>` checks that and says what to publish."] * bool(new and folder and (folder / ".before" / "index.html").is_file()))


# ---- the board as a page -------------------------------------------------
LIMIT = 13500                                                         # characters: an overview stays under 4,000 tokens, with 20 domains as with three
PIECE = re.compile(r"^## \[.*\]\(([^()]+\.md)\)", re.M)


def piece(m, file=None, known=(), left=None):
    """One domain in the overview: its index lines, then after an empty line every slice in a line and what is open. It rests on this domain's outline alone, and on which outside names are domains on the board.
    `left`: the fingerprint its last save left, when this isn't one."""
    from gate import adrift
    e, off = ends(m), uniq(f"{n} ({rule})" for rule, n, _ in adrift(m, known))
    out = [f"## [{m['region']}]({file}): {summary(m)}" if file else f"## {m['region']}: {summary(m)}"]
    for w in m["workflows"]:
        out += [f"- {w['name']}"] + [f"  {slices_in(m, w)}"] * bool(slices_in(m, w))
    out += [f"- people: {folk(e)}"] if e["people"] else []
    out += [f"- parts: {join_list(e['names'][1:])}"] if e["names"][1:] else []
    out += [f"- third parties: {join_list(e['third'])}"] if e["third"] else []
    out += [f"- {c}" for c in crossings(e, known)] + ([f"- ! doesn't add up: {join_list(off)}"] if off else []) + [f"- last change: {l[:200]}" for l in m.get("log", [])[:1]]
    out += [f"- fingerprint: {c}" for c in [fingerprint(Writer(m).text()) if left is None else left] if c]
    before = [f"  {l[:200]}" for l in m.get("log", [])[1:4]]
    return "\n".join(out + told(m) + (["", "Before the last change:"] + before if before else [])) + "\n\n"


def told_print(p):
    """The fingerprint in a domain's part of an overview; none before 0.48."""
    return (re.search(r"^- fingerprint: (\w+)$", p, re.M) or [""] * 2)[1]


def told_ends(p):
    """What a domain's part of an overview tells of its edge: its names, its third parties and what crosses, the events of a system without an outline `counted` only. What it
    records, and with which fields, only its outline says."""
    region, index = re.match(r"## \[(.*)\]\(", p)[1], p.split("\n\n")[0]
    r, listed, crosses = re.escape(region), lambda what: split_list((re.search(rf"^- {what}: (.*)$", index, re.M) or ["", ""])[1]), []
    for kind, line in (("event", rf"^- (.+?) \u2192 {r}: (.*)$"), ("calls", rf"^- {r} (?:calls|\u2192) (.+?): (.*)$"), ("command", rf"^- (.+?) calls {r}: (.*)$")):
        crosses += [("counted" if re.match(r"\d+ in ", what) else kind, other, re.sub(r"^[\u25cb\u25d0] ", "", what), [], None, "", "") for other, names in re.findall(line, index, re.M) for what in split_list(names)]
    people = {re.sub(r"^[\u25cb\u25d0] ", "", p): [] for p in listed("people")}
    return {"region": region, "names": [region] + listed("parts"), "third": listed("third parties"), "records": None, "stored": {}, "crosses": crosses, "people": people, "commands": None, "model": None}


def landscape(board, kept=(), unsure=()):
    """The top of the overview: the domains, the third parties, what isn't modeled here, and every end without a match. From an earlier overview: `kept`, what this board can't
    tell for want of an outline, and `unsure`, the pairs of domains that nobody could check."""
    (third, bare), off = strangers(board), {}
    for rule, a, b, what in [*kept, *((x["rule"], x["from"], x["to"], x["what"]) for x in loose_ends(board) if "from" in x)]:
        off.setdefault(f"{rule} ({a} \u2192 {b})", {})[what] = 1
    two = [says(x) for x in loose_ends(board) if "names" in x]
    n = sum(map(len, off.values())) + len(two)
    beyond = [f"{count(len(third), 'third party', 'third parties')}: {join_list(third)}."] * bool(third) + [f"{len(bare)} not modeled here: {join_list(bare)}."] * bool(bare)
    out = ["## Landscape", " ".join([f"{count(len(board), 'domain')}: {join_list([e['region'] for e in board])}."] + (beyond or ["No third parties."]))]
    out += [f"{count(n, 'end')} without a match:"] + [f"- ! {where}: {join_list(list(what))}" for where, what in off.items()] + [f"- ! {x}" for x in two] if n else ["Every end matches."] if len(board) > 1 and not unsure else []
    return "\n".join(out + ([f"- Not checked: {join_list([f'{a} with {b}' for a, b in unsure])}"] if unsure else [])) + "\n\n"


def with_steps(index, n):
    """A domain's index lines with how many steps it has in all, or without that. Where some aren't told, nobody then takes the others for everything, and one that goes without a save is missed (gone_since)."""
    return re.sub(r"(: \d+ workflows?, \d+ slices?(?: \([^()]*\))?)(, \d+ steps?)?", lambda g: g[1] + f", {count(n, 'step')}" * bool(n), index, count=1)


def fit(pieces, room, mine=None):
    """On a big board not everything has room. What always stays: the workflows' names, the people, what crosses, and the numbers. Then comes what is needed most, as long as it fits: the names of a domain's
    slices; what is open there, all of it; how many steps it has, when some won't be told; those steps, a workflow at a time; and what changed before the last change. Of each the domain just changed comes
    first, then the shortest, so that most domains have it, and the longest domain is the last to get its steps. What finds no room has no say in what else stays: so the same save made again changes nothing."""
    if sum(map(len, pieces)) <= room:
        return pieces
    had = list(map(parts_of, pieces))
    names = [with_steps(index, 0) for index, *_ in had]
    there = [(re.sub(r"\n  .*", "", index), [], "", "") for index in names]
    room -= sum(len(laid(*t)) for t in there)
    first = lambda length: sorted(range(len(had)), key=lambda i: (i != mine, length(i)))
    def put(i, *part):                                                # in the place of what stands there of this domain, if that has room
        nonlocal room
        more = len(laid(*part)) - len(laid(*there[i]))
        if more <= room:
            there[i], room = part, room - more
    for i in first(lambda i: len(names[i]) - len(there[i][0])):
        put(i, names[i], [], "", "")
    for i in first(lambda i: len(had[i][2])):
        put(i, there[i][0], [], had[i][2], "")
    for i in first(lambda i: 0):                                      # where some are missing already, the number stands there, or nobody knows it any more
        n = counted(had[i][0], "step") or len(had[i][1]) == counted(names[i], "workflow") and len(steps_told("\n\n".join(had[i][1]), slices_told(names[i])) or ())
        put(i, with_steps(there[i][0], n), [], there[i][2], "")
    flows = [(i != mine, len(laid(*there[i])) + sum(map(len, by[:n + 1])), i, f) for i, h in enumerate(had) if with_steps(there[i][0], 0) == names[i] for by in [sorted(h[1], key=len)] for n, f in enumerate(by)]
    for *_, i, f in sorted(flows):                                    # so the longest workflow of the domain that is the longest at that moment comes last
        index, some, still, _ = there[i]
        some = [x for x in had[i][1] if x in some or x == f]
        put(i, with_steps(index, 0) if len(some) == counted(index, "workflow") else index, some, still, "")
    for i in first(lambda i: len(laid(*there[i])) + len(had[i][3])):
        put(i, *there[i][:3], had[i][3])
    return [laid(*t) for t in there]


def head(project, files=True):
    """What an overview says about itself. It says how things are and asks for nothing: a careful agent takes no orders from a page."""
    where = "one Markdown file per domain, named below and stored beside this page" if files else "stored in this file, in the element `model`"
    return f"# Event model: {project}\nAn Event Modeling board, as text for agents; people see it drawn. The page draws the outlines: {where}. An outline holds everything about its domain: `##` a workflow, `###` a slice [status], " \
           "under it the command or view with its events, fields in braces, then every Given/When/Then spec and note. This overview is made from the outlines at each save; where they differ, the outline counts. " \
           "A fingerprint is worked out from the outline's text: an outline with another one was changed without a save, and nothing has checked it. " \
           f"A list here is complete; steps, open points or slices left out are in the domain's file. Last written by event-modeling-workshop {VERSION}; no older one can save here.\n" + LEGEND + \
           " A \u2192 B: the events B takes in from A. A calls B: with \u2699 what calls in A, without it what is called in B.\n\n"


def overview(models, files=None):
    """What a page tells agents: the Landscape, then every domain."""
    project, board = next((m["project"] for m in models if m.get("project")), models[0]["region"]), [ends(m) for m in models]
    top, known = head(project, files) + landscape(board), {n for e in board for n in e["names"]}
    return top + "".join(fit([piece(m, f, known) for m, f in zip(models, files or [None] * len(models))], LIMIT - len(top)))


def cut(seen):
    """An overview in its head, its Landscape (none before 0.36.0) and a piece per domain."""
    first, *pieces = re.split(r"^(?=## )", seen.strip() + "\n", flags=re.M)
    land = pieces.pop(0) if pieces and pieces[0].startswith("## Landscape\n") else ""
    return first, land, [p.rstrip("\n") + "\n\n" for p in pieces]


def place(pieces, m, file):
    """Which piece is this domain's, and its file: by the file's name, or by the domain's own when the copy was saved under another."""
    files = [(PIECE.match(p) or [None] * 2)[1] for p in pieces]
    at = files.index(file) if file in files else next((i for i, p in enumerate(pieces) if p.startswith((f"## [{m['region']}](", f"## {m['region']}: "))), None)
    return at, files[at] if at is not None else file


# Whose outline shows that an end has no match. Without it, an overview keeps what it said before.
SHOWN_BY = {"Event nobody sends": ("from",), "Field nobody sends": ("from", "to"), "Call nobody takes": ("to",), "Call nobody makes": ("from",), "Direct read": ("to",)}


def overview_with(seen, m, file, board, away, old=None):
    """The overview with this domain and the Landscape brought up to date, and every other domain's part as it was. `old`: this domain's edge before the change."""
    first, land, pieces = cut(seen)
    at, file = place(pieces, m, file)
    if at is None:
        at = len(pieces)
        pieces.append(piece(m, file))
    known, by, me = {n for e in board for n in e["names"]}, {e["region"]: e for e in board}, ends(m)
    pieces[at] = piece(m, file, known)
    for i, p in enumerate(pieces):                                    # a system that has joined the board: its events go by their names, wherever an outline is here to tell them
        told = told_ends(p) if PIECE.match(p) else {"region": None, "crosses": []}
        if by.get(told["region"], me)["model"] and any(kind == "counted" and other in known for kind, other, *_ in told["crosses"]):
            pieces[i] = piece(by[told["region"]]["model"], PIECE.match(p)[1], known, told_print(p))
    named = lambda e: {n for x in e["crosses"] for n in [plain(x[2])] + [f"{plain(x[2])}.{k}" for k in x[3]]}
    still = lambda e, what: e["region"] in away or plain(what) in named(e)     # a domain that no longer names it has settled it
    kept = [(rule, a, b, what) for rule, a, b, names in re.findall(r"^- ! (.+?) \((.+?) \u2192 (.+?)\): (.*)$", land, re.M) for what in split_list(names)
            if a in by and b in by and any({"from": a, "to": b}[k] in away for k in SHOWN_BY.get(rule, ())) and still(by[a if rule == "Call nobody takes" else b], what)]
    pairs = [(a, b) for i, a in enumerate(by) for b in list(by)[i + 1:] if a in away or b in away]
    before = split_list((re.search(r"^- Not checked: (.*)$", land, re.M) or ["", ""])[1])
    meet = lambda a, b: any(shared(x, y) != ([], []) for x, y in ((by[a], by[b]), (by[b], by[a])))
    moved = lambda o: not old or shared(old, by[o]) != shared(me, by[o])
    unsure = [(a, b) for a, b in pairs if meet(a, b) and (not land or f"{a} with {b}" in before or m["region"] in (a, b) and moved(b if a == m["region"] else a))]
    top = head(re.sub(r"^# Event model: ", "", first.split("\n")[0])) + landscape(board, kept, unsure)
    return top + "".join(fit(pieces, LIMIT - len(top), at))


def tell(html, text):
    """The page with this overview in it."""
    return HOLDS["overview"].sub(lambda g: f"{g[1]}\n{shut(text.strip())}\n{g[3]}", html, count=1)


def page(target, paths, tours=(), title=None):
    """The board, ready to publish; or, when the target is an .html file, one file that needs nothing beside it. Its files, and what to know about the outlines they came from. `tours`: files of tours
    that were named, beside those that lie with the outlines. `title`: what the page is called, when it isn't a project's board."""
    import tours as T
    guard(target, *paths)                                             # first of all: what a newer version has put into an outline would look like a mistake here
    target, found, past = pathlib.Path(target), whole(paths), past_the_gate(paths)
    if past:
        sys.exit("\n".join(["Nothing was written: a new page would hide that."] + past))
    models, tours = [m for _, m in found], T.beside([*paths, *tours])
    names = [pathlib.Path(p).name if str(p).endswith(".md") else f"{slug(m['region'])}.md" for p, m in found]     # an outline keeps its file's name
    if len(set(names)) < len(names):
        sys.exit("Every domain needs a file name of its own: " + ", ".join(names))
    together(models)
    parts = {n: (HERE / "page" / n).read_text(encoding="utf-8") for n in ("index.html", "page.css", "page.js")}
    alone = target.suffix == ".html"
    spare(*((target.parent, [target.name]) if alone else (target, [*parts, *names])), paths)
    text = overview(models, None if alone else names)
    parts["index.html"] = parts["index.html"].replace('content="event-modeling-workshop"', f'content="event-modeling-workshop {VERSION}"', 1)
    called = (title or text.splitlines()[0][2:]).replace("&", "&amp;").replace("<", "&lt;")
    html = tell(with_tours(parts["index.html"], tours), text).replace("<title>Event model</title>", f"<title>{called}</title>", 1)
    if alone:
        html = html.replace('<link rel="stylesheet" href="page.css">', f"<style>\n{parts['page.css']}</style>")
        html = HOLDS["model"].sub(lambda g: g[1] + "\n" + shut("\n".join(write(m) for m in models)) + g[3], html, count=1)
        target.write_text(html.replace('<script src="page.js"></script>', f"<script>\n{parts['page.js']}</script>"), encoding="utf-8")
        return [str(target)], [T.taken(tours, models)] * bool(tours)
    files = {**parts, "index.html": html, **{n: write(m) for n, m in zip(names, models)}}
    own, said, them = [(p, n, m) for (p, m), n in zip(found, names) if str(p).endswith(".md")], [], lambda ns: "it" if len(ns) == 1 else "them"
    paged = {p for p, _, _ in own if overview_beside(p)}              # these come from a page, and its overview would have told of a change without a save
    anew = [n for p, n, _ in own if p in paged and fingerprint(pathlib.Path(p).read_text(encoding="utf-8")) != fingerprint(files[n])]
    blind = [n for p, n, m in own if p not in paged and m.get("log") and not m.get("replaces")]
    if anew:
        said.append(f"Written in a tidier form, so publish {them(anew)} too, or the board will call {them(anew)} unchecked: {', '.join(anew)}.")
    if blind:
        said.append(f"Nothing could tell whether somebody changed {join_list(blind)} without a save, or whether a newer version of the plugin made the board's page: the index.html of the last save isn't beside {them(blind)}. From a page, get that too and do this again.")
    target.mkdir(parents=True, exist_ok=True)
    for name, text in files.items():
        (target / name).write_text(text, encoding="utf-8")
    return [str(target / n) for n in files], said + [T.taken(tours, models)] * bool(tours)


def matched(board, away, mine, unread=None):
    """Both ends of what crosses, in words, for these domains on a board, with the neighbours they couldn't be checked against; or, when all of the board was asked for, what of it wasn't there (`unread`)."""
    asked = {m["region"] for m in mine}
    off = [x for x in loose_ends(board) if asked & {x.get("from"), x.get("to"), *(r for by in x.get("names", {}).values() for r in by)}]
    near = [o["region"] for o in board if o["region"] in away and any(any(shared(ends(m), o)) for m in mine)]
    out = [f"{count(len(off), 'end')} without a match in the other domain:"] + [f"- {says(x)}{nearest(x, board)}" for x in off] if off else ["Every end matches."] if len(board) > 1 and not near and not unread else []
    why = lambda n: " ".join(away[n])
    left = unread if unread is not None else f"Not checked against {', '.join(f'{n} ({why(n)})' for n in near)}." if near else ""
    out += [""] * bool(off and left) + [left] * bool(left)
    return "\n".join(["", *out, ""]) if out else ""


def template(wanted):
    """One pattern's template from TEMPLATES.md, or which one to take."""
    head, *parts = (HERE / "TEMPLATES.md").read_text(encoding="utf-8").split("\n## ")
    parts, low = {p.split("\n", 1)[0]: p.split("\n", 1)[1].strip() for p in parts}, " ".join(wanted).lower().replace("-", " ").strip()
    found = [n for n in parts if low and (low == n.lower() or low in n.lower().split())]
    if low and len(found) != 1:
        sys.exit(f"There is no template '{low}'. There are: {join_list(n.lower() for n in parts)}")
    return parts[found[0]] if found else head[head.index("| What"):].strip() + "\n\nTake one with: model.py template " + " | ".join(n.lower() for n in parts)


def usage(what):
    """The lines of the help that are about one command, and what FILE is."""
    lines = __doc__.strip().splitlines()
    mine = [i for i, l in enumerate(lines) if l.startswith(f"    python3 model.py {what} ")]
    return "\n".join([l for i in mine for l in [lines[i], *itertools.takewhile(lambda l: l.startswith("     "), lines[i + 1:])]] + ["", *itertools.dropwhile(lambda l: not l.startswith("FILE "), lines)]) if mine else __doc__.strip()


def asked(lines):
    """What a change leaves to look at, as `check` and `save` tell it. None: nobody knows what changed."""
    return "" if lines is None else "\nTo look at, though nothing here stops a save:\n" + "\n".join(f"- {l}" for l in lines) + "\n" if lines else "\nNothing more to look at.\n"


warned = lambda ws: "\n".join([f"{count(len(ws), 'warning')}:"] + [f"- {w}" for w in ws]) if ws else "No warnings."


def said_of(path, gave, title="", was=None):
    """What a save did and leaves to do, in words. `title` where several outlines are saved together."""
    (said, m, board, away, indexed, left, asks, unsure), page_ = gave, pathlib.Path(path).parent / "index.html"
    out = [f"{title}:"] * bool(title) + ["\n".join(said or ["Nothing changed."]) + "\n\n" + warned(check(m, board)[0]) + "\n" + matched(board, away, [m]) + asked(asks)]
    out += [f"{FROM_MEMORY} Tell the user.\n"] if was == UNKNOWN else []
    if not indexed:
        out.append("The page beside it is from an older version and has no overview for agents: `page` makes a new one from every domain's outline.\n" if page_.exists() else
                   "No index.html beside it: on a page, get it too and save again, or the overview it carries for agents falls behind.\n")
    out += [f"'{name}' is no name here any more, but {join_list(others)} still {'use' if len(others) > 1 else 'uses'} it, so there it means no domain now. Change it there too: `outside:`, `calls` and `caller`.\n" for name, others in left]
    out += [l + "\n" for l in perhaps(unsure)]
    made = stamps(page_.read_text(encoding="utf-8"))[0] if indexed else OURS
    if (made or (0, 0)) < PAGE:
        out.append(f"The board's page is from {f'{made[0]}.{made[1]}' if made else 'before 0.41'}, and this is {VERSION}. Offer the user the newer page; the outlines stay as they are (PAGE.md -> A newer page).\n")
        if m["lanes"].get("third") and (made or (0, 0)) < (0, 46):
            out.append("Don't publish this outline without the newer page: the one there can't read `third parties:`, and would leave the domain out.\n")
        if (made or (0, 0)) < (0, 73) and any(noted(m, "unnamed")):
            out.append("Don't publish this outline without the newer page: the one there takes a `~` for a part of the name.\n")
        from signs import from_code, proposed
        if (made or (0, 0)) < (0, 73) and from_code(m) and set(proposed(m).values()) - {"unknown"}:
            out.append("Since 0.73, `???` says only that nobody knows yet. `signs` proposes what those here become (PAGE.md -> A newer page).\n")
    return "\n".join(out).rstrip("\n")


def answer(what, args):
    """What a command says that only reads; the files its answer comes from; and what to say of the names that lead nowhere."""
    paths, question = question_in(args, {"brief": None, "find": True, "show": True}.get(what, False))
    if what == "brief":
        said, files = [], []
        for p in paths:
            if p.endswith(".html") and not question:
                said.append(held(pathlib.Path(p).read_text(encoding="utf-8"), "overview") or f"{p} has no overview for agents: it is no board's page, or one from before 0.41.")
                files += drawn_by(p)
                continue
            around = Around([p]) if os.path.isdir(p) else None
            for f, m in [(f, m) for f, m in (around.mine if around else [(p, m) for m in load_all(p)]) if not question or m["region"] in question]:
                said.append(brief(m, not files))
                files.append(f)
            said += [around.unread()] * bool(around and around.unread()) if around else []
        return "\n\n".join(said), files, []
    kinds, around = kinds_asked(question) if what == "notes" else None, Around(paths)
    files, models, lost = [f for f, _ in around.mine], [m for _, m in around.mine], []
    if what == "find":
        return *find(around, " ".join(question)), []
    if what == "notes":
        said = [notes(models, kinds, around.several)]
    elif question:
        file = lambda m: next(f for f, x in (*around.mine, *around.rest) if x is m)
        tell, look = (lambda m, wanted, found: show(m, wanted, around.board, found) + for_an_edit(file(m), m, wanted, *found, around.board), reading) if what == "show" else (fields_of, field_reading)
        said, found, lost = each(around, question, tell, look)
        files = uniq(files + [f for f, *_ in found])
        if what == "show" and around.alone and any(at_the_edge(*x[1:]) for x in found):
            said[-1] += "\nThe board's index.html isn't beside it, so nobody can tell from here which other domains take it in, send it or call it."
    else:
        said = ["\n\n".join(f"{m['region']}: " * around.several + fields(m) for m in models)]
    return "\n\n".join(said + [around.unread()] * bool(said and around.folder and around.unread())), files, lost


def checked(paths, was=None, remove=(), leave=(), observe=False, only=(), tours=()):
    """What `check` says of these outlines (`only` of these domains, when a file holds more) as they are or, with `was`, of what changed in one since then; their files; and those that can't be read."""
    from gate import gate, other_names, to_settle
    import tours as T
    slips = {}
    around = Around(paths, slips, only)
    models, board, first = [m for _, m in around.mine], around.board, around.mine[0][0]
    if was and len(models) > 1:
        sys.exit("--was goes with one domain")
    path, old, missed, stop, out, facts = pathlib.Path(first), None, [], "", [], {}
    seen = overview_beside(path)
    done = was and was != UNKNOWN and as_saved(seen, path.name, path.read_text(encoding="utf-8"))      # then only what changed since that copy is asked
    if was:
        old, missed, stop = before(path, models[0], seen, was) if not done else (load(was), [], "")
    for m in models:
        names, unsure = other_names(old, m, remove) if old else ([], [])
        warnings, facts[m["region"]] = check({**m, "formerly": former(m, [t[1:] for t in names], old, taken_back(old, m, remove))} if old else m, board)      # with the former names a save will write
        out += (changes(old, m, remove=remove) or ["Nothing changed."]) + [""] + [l + "\n" for l in perhaps(unsure)] if old else []
        out.append(f"{m['region']}: {warned(warnings)[0].lower()}{warned(warnings)[1:]}" if around.several else warned(warnings))
        out += ["", "To look into, not errors:", *(f"- {f}" for f in facts[m["region"]])] + [""] * (m is not models[-1]) if observe and facts[m["region"]] else []
    more = more_to_know(around, {} if was else facts, observe)
    out += ([""] if observe and out[-1].startswith("- ") else []) + [more] if more else []
    text = "\n".join(out) + "\n" + matched(board, around.away, models, around.unread("checked") if around.folder else None) + asked(to_settle(old, models[0], board, remove) if old else None)
    tours = "" if was or only else T.wrong(T.beside([*paths, *tours]), [m for _, m in (*around.mine, *around.rest)], around.away)
    text += f"\n{tours}\n" * bool(tours)
    slipped = [f"- {x}" for f in slips for x in as_read(slips[f], f"{pathlib.Path(f).name}, " * (len(slips) > 1))]
    stop = stop or (gate(models[0], slips[first], board, old, remove, leave, missed) if was and not done else "\n".join(slipped))
    text += f"\nA save would stop here:\n{stop}\n" if stop else ""
    return text + (f"\n{FROM_MEMORY}\n" if was == UNKNOWN else ""), [] if was else [f for f, _ in around.mine], [f"{pathlib.Path(f).name} can't be read:\n{advised(str(err))}" for f, err in around.lost.items()]


def more_to_know(around, facts, observe):
    """In a line: that only this outline was checked, when nothing here tells of others; and how much the script knows of a whole outline that `check` hasn't listed."""
    gaps = {m["region"]: sum(map(len, unsourced(m, Trail(m)))) for _, m in around.mine} if facts else {}
    by = lambda n: (": " + ", ".join(f"{r} {k}" for r, k in n.items() if k)) * (len(n) > 1)
    look = {} if observe else {r: len(fs) for r, fs in facts.items()}
    more = [f"{count(sum(look.values()), 'thing')} to look into (`--observe`{by(look)})"] * any(look.values()) + [f"{count(sum(gaps.values()), 'field')} without a known source (`fields`{by(gaps)})"] * any(gaps.values())
    return " ".join([f"Only {around.mine[0][1]['region']} was checked: the board's index.html isn't beside it."] * around.alone + [f"More to know: {', '.join(more)}."] * bool(more))


CHANGES, ASKS = ("rename", "mark", "sign", "convert"), ("brief", "find", "show", "notes", "fields", "check", "json", "signs")      # the first stop at a later version's board here; `open`, `save` and `page` do so by themselves


def in_edit(path):
    """The folder that holds one edit of a board (edit.py): the path itself, or where a file lies that came with others. None for a file by itself."""
    path = pathlib.Path(path)
    return path if path.is_dir() else path.parent if (path.parent / ".before" / "index.html").is_file() else None


def main(argv):
    if len(argv) > 1 and (argv[1] in ("help", "--help", "-h") or any(a in ("--help", "-h") for a in argv[2:])):
        return print(usage(argv[2] if argv[1] == "help" and len(argv) > 2 else argv[1]))
    if len(argv) > 1 and argv[1] == "template":
        return print(template(argv[2:]))
    def flag(name):
        if name in argv:
            i = argv.index(name)
            if len(argv) < i + 2:
                sys.exit(f"{name} needs a value after it")
            value = argv[i + 1]
            del argv[i:i + 2]
            return value
    def every(name):
        return [flag(name) for _ in range(argv.count(name))]
    was, who, out, version, published, title, remove, leave, observe = *map(flag, ("--was", "--by", "--out", "--version", "--published", "--title")), every("--remove"), every("--open"), "--observe" in argv
    argv = [a for a in argv if a != "--observe"]
    if len(argv) < 3:
        sys.exit(__doc__)
    if argv[1] == "open":
        from edit import open_
        return print("\n".join(open_(argv[2], argv[3:], version, published)))
    tours = [a for a in argv[2:] if pathlib.Path(a).name == "tours.md"]      # `board/*.md` names the board's tours too, and they are no outline
    argv = [str(pathlib.Path(a).parent) if a in tours and i == 2 else a for i, a in enumerate(argv) if i == 2 or a not in tours]
    what, path, rest = argv[1], argv[2], argv[3:]
    theirs = ahead_at(a for a in argv[2:] if os.path.exists(a)) if what in (*CHANGES, *ASKS) else None
    if theirs and what in CHANGES:
        stop_behind(theirs)
    if theirs:                                                        # said first, for what comes may be a mistake that is none, or that nothing here has such a name
        print("{}, so what is new there may be missing here, or be called wrong. {}\n".format(*behind(theirs)), file=sys.stderr if what == "json" else sys.stdout, flush=True)
    edited, opened_ = in_edit(path), os.path.isdir(path) and (pathlib.Path(path) / ".before" / "index.html").is_file()
    if edited and was not in (None, UNKNOWN) and (what == "save" or what == "check" and opened_):
        sys.exit(f"{edited} keeps how its files came, so it needs no --was. " + (f"`save {edited}` takes all that changed in it" if what == "save" else "To compare one outline with another copy: `check FILE --was COPY`"))
    if edited and what == "save":
        from edit import save_all
        return print("\n".join(save_all(edited, said_of, who, remove, leave, was)))
    read, problems = [], []
    if what in ("find", "show") and rest or what in ("brief", "notes", "fields"):
        said, read, problems = answer(what, argv[2:])
        print(said, end="\n" * bool(said), flush=True)
    elif what == "check":
        from edit import same, save_all, unchanged
        paths, only = question_in(argv[2:], None)
        path = paths[0]
        if opened_ and paths == argv[2:3] and not theirs:             # what a save of that edit would say; and when there is none, what `check` says of any other folder
            said, was = save_all(path, said_of, who, remove, leave, was, True), None
            print("\n".join(said))
            if said != unchanged(path) and not observe:
                return
            print("" if said == unchanged(path) else "\nThe whole of it, as it is now:\n")
        elif edited and len(paths) == 1 and not was and (edited / ".before" / pathlib.Path(path).name).is_file():      # the same for one file of it
            came = edited / ".before" / pathlib.Path(path).name
            if same(*(f.read_text(encoding="utf-8") for f in (came, pathlib.Path(path)))):
                print(*unchanged(path), end="\n\n")
            else:
                was = str(came)
        said, read, problems = checked(paths, was, remove, leave, observe, only, tours)
        print(said, end="", flush=True)
    elif what == "save":
        print(said_of(path, save(path, was, who, remove, leave), "", was))
    elif what == "rename" and len(rest) == 2 and os.path.isdir(path):
        print(rename_all(path, *rest))
    elif what == "rename" and len(rest) == 2:
        whole([changeable(path)])
        old, new = rest[0], new_name(rest[1])
        m, n = rename(load(path), old, new)
        if not holds(m):
            sys.exit(NO_NAME(new))
        put(path, m)
        print(f"{old} \u2192 {new}: {count(n, 'place')}")
    elif what == "mark" and len(rest) > 1:
        print(mark(path, rest))
    elif what == "signs":
        from signs import signs
        around = Around([path, *rest])
        print("\n\n".join([signs([m for _, m in around.mine], path)] + [around.unread()] * bool(around.folder and around.unread())))
    elif what == "sign" and len(rest) > 1:
        print(put_signs(path, rest))
    elif what == "convert":
        found, notes_ = convert(argv[2:])
        together([m for m, _ in found])
        if out:
            from tours import NAME, beside as tours_beside, parse as tours_of, told as told_tour
            tours = tours_beside([a for a in argv[2:] if a.endswith(".html")])
            files = [pathlib.Path(out) / f"{slug(m['region'])}.md" for m, _ in found]
            there = [f.name for i, f in enumerate([*files, *[pathlib.Path(out) / NAME] * bool(tours)]) if f.exists() or f in files[:i]]
            if there:
                sys.exit(f"{', '.join(there)}: already in {out}; give a fresh folder, so that nothing is overwritten")
            pathlib.Path(out).mkdir(parents=True, exist_ok=True)
            for f, (m, how) in zip(files, found):
                f.write_text(write(m), encoding="utf-8")
                print(f"{f}: {m['region']}" + (f", {how}" if how else "") + f"; {summary(m)}")
            if tours:
                (pathlib.Path(out) / NAME).write_text(tours, encoding="utf-8")
                print(f"{pathlib.Path(out) / NAME}: {listed([told_tour(t) for t in tours_of(tours)[0]], 'and')}")
        else:
            print("\n".join(write(m) for m, _ in found), end="")
            notes_ = [f"{m['region']}: {how}" for m, how in found if how.startswith("read")] + notes_
        if notes_:
            print("\n".join(notes_), file=sys.stdout if out else sys.stderr)
    elif what == "json":
        print(json.dumps(load(path), indent=1, ensure_ascii=False))
    elif what == "page" and rest:
        files, told_too = page(path, rest, tours, title)
        print("\n".join(files + [f"\n{x}" for x in told_too]))
        from gate import adrift
        board = [ends(m) for p in rest for m in load_all(p)]
        for e in board:
            lost = adrift(e["model"], {n for o in board if o is not e for n in o["names"]})
            if lost:
                print(f"\n{e['region']}: {count(len(lost), 'name')} leading nowhere. `check` says which.")
        bare = strangers(board)[1]
        if bare:
            print(f"\nNot modeled here: {join_list(bare)}. That is all the Landscape says of a name no outline explains: name the ones somebody else runs in `third parties:`, "
                  "and a person who calls without a screen in `people:` (CHECKLIST.md -> Unexplained name).")
    else:
        known = [l.split()[2] for l in __doc__.splitlines() if l.startswith("    python3 model.py ")]
        sys.exit(f"`{what}` needs more than that:\n\n{usage(what)}" if what in known else f"There is no `{what}`" + (meant(what, known) or ". Slices, cards and specs are lines of the outline: `template` prints what one holds, and `save` checks it.") + " `--help` lists all there is.")
    for line in past_the_gate(read):                                  # whoever reads an outline that no save has checked should know that
        print("\n" + line)
    if problems:
        sys.exit("\n".join(problems))


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):                           # an outline is UTF-8, whatever this computer's own encoding is
        stream.reconfigure(encoding="utf-8")
    try:
        main(sys.argv)
    except Bad as err:
        sys.exit(f"The outline can't be read:\n{advised(str(err))}")
    except (FileNotFoundError, IsADirectoryError) as err:
        sys.exit(f"{err.filename} is a folder: name the files in it" if isinstance(err, IsADirectoryError) else f"There is no {err.filename}")
    except UnicodeDecodeError:
        sys.exit("One of these files is no text in UTF-8, so it can't be an outline or a page.")
    except BrokenPipeError:                                           # `| head` has read enough
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
