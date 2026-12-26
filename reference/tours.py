"""Written tours: a few stops about one system, each an address on the board and what to say there, for a new colleague or a meeting (PAGE.md -> A tour).

    ## How a meal gets to the customer
    - order--screen-orders--place-an-order: It starts with a customer.
    - restaurant--event-restaurantorderpreparedevent: The kitchen is done, and Order hears of it.

A tour is no part of the model: it stands beside it, and no outline knows of it. The board keeps its tours in the page itself (model.HOLDS), so nothing that is published can leave them behind.
Whoever changes the board finds them in its folder as `tours.md`: `open` writes that file, and `save` takes what is changed there back into the page.
"""
import pathlib
import re

import model as M
from model import KINDS, PARTLY, areas, count, held, in_address, letters, listed, reading, uniq

NAME = "tours.md"
LANDSCAPE = "landscape"                                               # the one address that names no domain and no card
TITLE, STOP = re.compile(r"## +(.*\S)\s*$"), re.compile(r"- +(\S+?):(?: +(.*\S))?\s*$")
YOURS = "<<yours: {}>>"                                               # around the title of an edit's tour, where the board's has changed too: no save gets past it
ROOM = 150                                                            # characters: what a stop says has two lines under the board, and on a phone it takes room from that


# ---- the file ------------------------------------------------------------
def parse(text):
    """The tours in a text, [(title, [(address, words)])], and what in it can't stay as it is, [(line, why)]."""
    tours, slips = [], []
    for n, line in enumerate(text.splitlines(), 1):
        said, title, stop = line.strip(), TITLE.match(line), STOP.match(line)
        if title:
            slips += [(n, f"a second tour is called '{title[1]}'")] if any(title[1].lower() == t.lower() for t, _ in tours) else []
            tours.append((title[1], []))
        elif said and not tours:
            slips.append((n, "a tour begins with its title, `## <title>`"))
        elif stop:
            slips += [] if stop[2] else [(n, "this stop says nothing: `- <address>: <what to say there>`")]
            tours[-1][1].append((stop[1].rpartition("#")[2].lower(), stop[2] or ""))      # of a whole link the address
        elif said and line[0] in " \t" and tours[-1][1]:             # its words go on
            tours[-1][1][-1] = (tours[-1][1][-1][0], f"{tours[-1][1][-1][1]} {said}".strip())
        elif said:
            slips.append((n, "neither a title, `## <title>`, nor a stop, `- <address>: <what to say there>`"))
    return tours, slips + [(0, f"'{t}' has no stops") for t, stops in tours if not stops]


def write(tours):
    return "\n".join(f"## {title}\n" + "".join(f"- {address}: {words}\n" for address, words in stops) for title, stops in tours)


tidy = lambda text: write(parse(text or "")[0])
told = lambda tour: f"'{tour[0]}', {count(len(tour[1]), 'stop')}"


def beside(paths):
    """The tours that go with these outlines, as text: from a `tours.md` beside them, or from the page that they came with, or are in."""
    found = []
    for path in uniq(p if p.suffix == ".html" else p if p.is_dir() else p.parent for p in map(pathlib.Path, paths)):
        file, html = path / NAME, path if path.suffix == ".html" else path / "index.html"
        text = file.read_text(encoding="utf-8") if file.is_file() else held(html.read_text(encoding="utf-8"), "tours") if html.is_file() else ""
        found += [t for t in parse(text)[0] if t not in found]
    return write(found)


# ---- where a stop leads --------------------------------------------------
def leads(address, models):
    """What an address leads to on the page: (the domain, kind, name), the last two empty for a domain itself. None when that is nothing (page.js: whereTo)."""
    first, *more = address.split("--")
    kind = lambda part: part.split("-")[0] in KINDS
    home = next((found for like in (str, letters) if (found := [m for m in models if like(first) in map(like, areas(m))])), [])
    if address == LANDSCAPE or home and not more:
        return (home[0]["region"] if home else ""), "", ""
    for among, wanted in [(home, "--".join(more))] * bool(home and more and kind(more[0])) + [(models, address)] * (kind(first) and (len(models) == 1 or not home)):
        for m in among:
            way, hits = reading(m, wanted)
            if hits and way < PARTLY:
                return m["region"], *hits[0]
    return None


def astray(tours, models, away=()):
    """The stops that lead nowhere, and those into a domain whose outline isn't here (`away`), so nobody can tell: each as (title, which stop, address)."""
    lost, unsure = [], []
    for title, stops in tours:
        for n, (address, _) in enumerate(stops, 1):
            if not leads(address, models):
                (unsure if any(like(address.split("--")[0]) == like(in_address(r)) for r in away for like in (str, letters)) else lost).append((title, n, address))
    return lost, unsure


where = lambda at: f"'{at[0]}', stop {at[1]}: `{at[2]}`"


def wrong(text, models, away=()):
    """What `check` says of a board's tours: what in them leads nowhere, or wouldn't come through a save. Empty when nothing is wrong."""
    tours, slips = parse(text)
    lost, _ = astray(tours, models, away)
    return "\n".join([f"{count(len(lost), 'stop')} of a tour lead{'s' * (len(lost) == 1)} nowhere (PAGE.md -> A tour):", *(f"- {where(at)}" for at in lost)] * bool(lost) + [f"- {NAME}, line {n}: {why}" if n else f"- {NAME}: {why}" for n, why in slips])


def taken(text, models):
    """What `page` says of the tours that it has put into a new page."""
    return f"In the page too: {listed([f'the tour {told(t)}' for t in parse(text)[0]], 'and')}. `open` gives them out again as {NAME}." + "".join(f"\n{x}" for x in [wrong(text, models)] if x)


# ---- an edit of them -----------------------------------------------------
def changes(old, new):
    """What an edit did to the tours, line by line, and the titles that are gone. One whose stops are all there under another title has a new name."""
    was, now = dict(old), dict(new)
    gone, came = [t for t in was if t not in now], [t for t in now if t not in was]
    renamed = {a: b for a in gone for b in came if was[a] == now[b]}
    said = [f"~ tour '{a}' \u2192 '{b}'" for a, b in renamed.items()] + [f"- tour '{t}'" for t in gone if t not in renamed]
    for t in now:
        if t not in was and t not in renamed.values():
            said.append(f"+ tour {told((t, now[t]))}")
        elif t in was and was[t] != now[t]:
            said.append(f"~ tour {told((t, now[t]))}")
    return said or ["~ the order of the tours"] * (old != new), [t for t in gone if t not in renamed]


def round_about(address, models):
    """The slice around what an address leads to, as its outline has it, with its state, notes and specs; for a card in several, the one that the address names, or the first. None for a domain or a workflow, where something always changes."""
    region, kind, name = leads(address, models) or ("", "", "")
    m = next((m for m in models if m["region"] == region), None)
    if not m or kind in ("", "workflow"):
        return None
    slices = [name] if kind == "slice" else M.stands_in(m, kind, name)
    slices = [s for s in slices if any(M.told_in(address, n) for n in (s, *(a for a, bs in m.get("formerly", {}).items() if s in bs)))] or slices
    return [part.rstrip() for part in re.split(r"^(?=#{1,3} )", M.write(m), flags=re.M) if slices and (M.SLICE.match(part.split("\n", 1)[0]) or [""] * 2)[1] == slices[0]]


def outdated(old, new, before, models):
    """Where an edit has changed what a stop leads to, and not what it says there: that may no longer be true. In words, empty when there is none."""
    said, names = {(t, stop) for t, stops in old for stop in stops}, [(a, b) for m in models for a, bs in m.get("formerly", {}).items() for b in bs if b not in next((x.get("formerly", {}).get(a, []) for x in before if x["region"] == m["region"]), [])]
    def differs(address):                                             # and not only by a name that the same edit has changed
        was, now = round_about(address, before), round_about(address, models)
        for a, b in names:
            was = was and [part.replace(a, b) for part in was]
        return was and now and was != now
    found = [f"- '{t}', stop {n}, at `{address}`: {words}" for t, stops in new for n, (address, words) in enumerate(stops, 1) if (t, (address, words)) in said and differs(address)]
    return "A tour speaks of what this changes. That stops no save, but is it still true?\n" + "\n".join(found) if found else ""


def lengthy(old, new):
    """What an edit says at too great length, in a line; empty when all of it is short."""
    long = [f"'{t}', stop {n} ({len(words)} characters)" for t, stops in new for n, (_, words) in enumerate(stops, 1) if len(words) > ROOM and stops != dict(old).get(t)]
    return f"Longer than the two lines that a stop has under the board, {ROOM} characters, so people will skip it: {listed(long, 'and')}." if long else ""


def gate(old, text, models, away=(), remove=()):
    """Why these tours can't be saved, in words; empty when they can. As with an outline: every line comes through, every name leads somewhere, and what is gone is meant to go."""
    new, slips = parse(text)
    before = [(title, address) for title, _, address in astray(old, models, away)[0]]      # these led nowhere already, or do so because of what the same edit has done to an outline: a save says so, and goes on
    lost = [at for at in astray(new, models, away)[0] if (at[0], at[2]) not in before]
    both, gone = [t for t, _ in new if t.startswith(YOURS.split("{")[0])], [t for t in changes(old, new)[1] if t.lower() not in [r.lower() for r in remove]]
    parts = ((slips, "that wouldn't come through:", [f"line {n}: {why}" if n else why for n, why in slips]),
             (both, "that the board has changed too. The board's stands there as well: keep one of the two, or make one of both, with the title that it had:", both),
             (lost, "leading nowhere. `show` tells what an address leads to:", [where(at) for at in lost]),
             (gone, "gone, and the edit doesn't say so. When that is meant: " + " ".join(f'--remove "{t}"' for t in gone), gone))
    return "\n\n".join(f"{count(len(found), what)} {why}\n" + "\n".join(f"- {x}" for x in said) for (found, why, said), what in zip(parts, ("line", "tour", "stop", "tour")) if found)


def put_on(base, mine, theirs):
    """An edit of the tours on those that the board has by now, tour by tour, and the titles of those that both have changed. Of these both stay, the edit's with YOURS around its title."""
    was, edit, board, out, both = dict(base), dict(mine), dict(theirs), [], []
    for title, stops in theirs:
        if title in was and was[title] == stops:                      # as it was: the edit has the say, also when it took it off
            out += [(title, edit[title])] if title in edit else []
        else:
            out.append((title, stops))
            if title in edit and edit[title] not in (stops, was.get(title)):
                out.append((YOURS.format(title), edit[title]))
                both.append(title)
    for title, stops in mine:
        if title not in board and was.get(title) != stops:           # new, or changed here and taken off there
            out.append((YOURS.format(title) if title in was else title, stops))
            both += [title] if title in was else []
    return out, both
