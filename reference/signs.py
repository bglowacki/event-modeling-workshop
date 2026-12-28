"""The signs before a name, on a board from before 0.73: until then `???` stood for three things, and since then for one (OUTLINE.md). `model.py signs` proposes what each card becomes, by whether
its slice is built, and changes nothing; `model.py sign` puts it into the outlines."""
import pathlib
import re

from model import ACTORS, ELEMENTS, all_names, count, join_list, listed, parse, plain, runs_of, slices_of, uniq

COMMIT = re.compile(r"[0-9a-f]{7,40}\+?")
WORDS = {"known": "", "unnamed": "~ ", "unknown": "??? "}
BECOMES = (("unnamed", "`~`, because the code does it and has no such name for it"), ("known", "no sign, because its slice says that it isn't built yet"),
           ("ask", "to ask about, because its slice is in progress or has no status: does the code do it already (`unnamed`), or not yet (`known`)?"), ("unknown", "`???` still, because nobody knows yet"))
from_code = lambda m: any(COMMIT.fullmatch(x) for w in m["workflows"] for x in re.split(r" \u00b7 |; ?", w.get("status") or ""))      # a workflow that was read out of code has the commit in its status


def proposed(m):
    """What each `???` of a domain that was read out of code becomes: {name: a word of BECOMES}. A card that stands in several slices is built when one of them is. What stands for whoever
    pulls a trigger is no part of the code that lacks a name, and a name that asks something says itself that nobody knows."""
    from gate import signs_in
    state, open_, who = {k: v["status"] for k, v in slices_of(m).items()}, {}, set()
    for w, sl, status, moments in runs_of(m):
        for mo in moments:
            for name in [n for n, sign in signs_in(mo) if sign == "placeholder"]:
                open_.setdefault(name, []).append(state.get((w["name"], sl), status))
            who |= {t["placeholder"] for t in (mo.get("trigger"), mo.get("reader")) if t and t.get("placeholder")}
    return {n: "unknown" if n in who or n.endswith("?") else "unnamed" if "done" in had else "known" if set(had) == {"planned"} else "ask" for n, had in open_.items()}


def signs(models, path):
    """The proposal in words, domain by domain, with the commands that carry it out."""
    out, todo = [], {}
    for m in models:
        found = proposed(m)
        if found and not from_code(m):
            out += [f"{m['region']} wasn't read out of code, so its `???` stay: {join_list(list(found))}.", ""]
        elif found:
            by = {word: [n for n, to in found.items() if to == word] for word, _ in BECOMES}
            out += [f"{m['region']}: {count(len(found), 'card')} with `???`"] + [f"- {why}: {join_list(by[word])}" for word, why in BECOMES if by[word]] + [""]
            for word in ("unnamed", "known"):
                todo.setdefault(word, []).extend(by[word])
    if not out:
        return f"Nothing in {listed([m['region'] for m in models])} has a `???`."
    said = [f"model.py sign {path} {' '.join(quoted(n) for n in uniq(names))} {word}" for word, names in todo.items() if names]
    out += ["An event among these that only says that a command was refused, after which all is as it was, becomes a scenario of that command instead: `then refused: <why>` (EXTRACTION.md -> Refusal).", ""] * bool(todo.get("unnamed"))
    return "\n".join(out + (["Nothing was changed. Show the user what each becomes, and when they agree:", *said] if said else ["So there is nothing to change by itself."]))


quoted = lambda name: '"' + re.sub(r'(["\\$`])', r"\\\1", name) + '"'      # for a shell


def sign(files, words):
    """Gives cards another sign, or none, wherever they have one: `words` are their names and at the end what they are. In a scenario and after `from` and `reads` a name stands without one. Nothing else in the files
    changes, and nothing at all when a name isn't there or has no sign. `files`: {path: text}. Returns the new texts, and in words what changed."""
    *names, word = words
    stop = lambda why: SystemExit(f"Nothing was changed. {why}")
    if word not in WORDS:
        raise stop(f"'{word}' says nothing of a card. The last word is one of: {', '.join(WORDS)}.")
    names, new, places = uniq(plain(n) for n in names), {}, {plain(n): {} for n in names}
    for file, text in files.items():
        known = sorted(all_names(parse(text)), key=len, reverse=True)
        lines = text.splitlines(keepends=True)
        for i, line in enumerate(lines):
            got = CARD.match(line)
            name = got and next((n for n in known if re.match(re.escape(n) + ENDS, got["rest"])), None)
            if name not in places or not got["sign"]:
                continue
            card = got["kind"] in (*ELEMENTS, *ACTORS)
            lines[i] = got["before"] + (WORDS[word] if card or word == "unknown" else "") + got["rest"] + line[got.end():]
            if card and lines[i] != line:
                places[name][file] = places[name].get(file, 0) + 1
            elif card:
                places[name].setdefault(file, 0)
        if "".join(lines) != text:
            new[file] = "".join(lines)
    lost = [n for n, at in places.items() if not at]
    if lost:
        raise stop(f"No card called {listed([repr(n) for n in lost])} has a sign here. To give one to a card that has none, write it before its name in the outline.")
    how = {"known": "no sign", "unnamed": "`~`", "unknown": "`???`"}[word]
    return new, [f"{n}: " + (f"now {how}, " + listed([f"{count(k, 'place')} in {pathlib.Path(f).name}" for f, k in at.items() if k], "and") if any(at.values()) else f"{how} already") + "." for n, at in places.items()]


CARD = re.compile(r"""(?P<before>\s*- (?P<kind>command|view|event|screen|caller|processor|given|when|then|from) (?:(?:event|command|view) (?="))?"?)(?P<sign>\?\?\? |~ )?(?P<rest>.*)""")
ENDS = r"""(?=\s*$|"| \{| \(|: | \[| reads | calls )"""
