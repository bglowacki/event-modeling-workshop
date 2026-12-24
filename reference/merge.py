"""Two edits of one outline, made at the same time from the same older one, put together: `carry`.

An outline is a tree: workflows under the domain, slices under them, then elements and scenarios, each with its lines. So the two are put together part by part, and never line by line: a
scenario that one side added to a slice stays in that slice, whatever the other side put after it. What only one side changed is as that side has it. Where both changed the same line
differently, or one changed what the other took out, no rule can say which is right. There the board's words stand, the edit's own are in a line after them (`YOURS`), and `parse`
has no meaning for that line: no save gets past it until somebody has settled it.
"""
import re
from difflib import SequenceMatcher

from gate import other_names
from model import YOURS, all_names, key_of, parse, rename_field, uniq, with_name, write

flat = lambda nodes: [l for line, under in nodes for l in (line, *flat(under))]
KIND = re.compile(r"(#+|>(?: \w[\w ]*:)?|- (?:\?|!|Assumed:|Accepted:|(?:project|language|replaces|people|system|events|outside|third parties|place|page|timeline|status):|then refused:|\w+))\s*(.*)")
PROSE = ("text", "- ?", "- !", "- Assumed:", "- Accepted:", "- spec", "- then refused:")      # and what begins with >: a sentence isn't put together from halves


def tree(text):
    """An outline's lines, each as [the line, [what stands under it]]."""
    top, above = [], []
    for line in filter(str.strip, text.splitlines()):
        depth = len(re.match("#*", line)[0]) or 4 + len(line) - len(line.lstrip())
        while above and above[-1][0] >= depth:
            above.pop()
        node = [line, []]
        (above[-1][1] if above else top).append(node)
        above.append((depth, node[1]))
    return top


def lines(nodes):
    return [l for line, under in nodes for l in ([""] * line.startswith("##") + [line] + lines(under))]


def key(line):
    """What kind of line it is, and what it is about: ("- event", "Tool rented"). A line that stands only once where it stands, such as `- people:`, is about nothing else."""
    kind, rest = (lambda found: found.groups() if found else ("text", ""))(KIND.match(line.strip()))
    if kind.endswith(":") and kind not in PROSE or kind in ("text", ">"):
        return kind, ""
    if kind in PROSE:
        return kind, rest
    return kind, (re.match(r'"(?:[^"\\]|\\.)*"', rest) or re.match(r".*?(?=$| \{| \[|: | \([^()]*\)| reads | calls )", rest))[0]


# ---- which part of one is which of the other -----------------------------
def alike(x, y):
    """How much two parts have in common, from 0 to 1: by their lines, or by its letters where each has only one."""
    a, b = flat([x]), flat([y])
    return SequenceMatcher(None, *((a[0], b[0]) if len(a) == len(b) == 1 else (a, b)), autojunk=False).ratio()


def matched(here, there, named=False):
    """The parts of two lists that are the same ones, as {place here: place there}: first what stands in both unchanged, then what goes by the same name, then, unless only `named` counts,
    what is of the same kind and most like it."""
    out = {}
    for i, j, size in SequenceMatcher(None, *(["\n".join(flat([n])) for n in nodes] for nodes in (here, there)), autojunk=False).get_matching_blocks():
        out.update((i + k, j + k) for k in range(size))
    for same, enough in ((key, 0), (lambda line: key(line)[0], .5))[:1 if named else 2]:
        pairs = [(alike(x, y), -i, -j) for i, x in enumerate(here) if i not in out for j, y in enumerate(there) if j not in out.values() and same(x[0]) == same(y[0])]
        for much, i, j in sorted(pairs, reverse=True):
            if much >= enough and -i not in out and -j not in out.values():
                out[-i] = -j
    return out


# ---- putting them together -----------------------------------------------
class Both:
    """What two edits made of one tree. `clash`: the places where both changed the same, in words."""

    def __init__(self):
        self.clash = []

    def yours(self, line, words, why):
        """The line that keeps the edit's own words where the board's stand."""
        self.clash.append(why)
        return [re.match(r"\s*", line)[0] * (not line.startswith("#")) + YOURS.format(words), []]

    def parts(self, was, mine, his):
        """The parts under one line."""
        my_place, his_place = matched(was, mine), matched(was, his)
        out = {}                                                      # what stands there in the end: {(whose, its place there): the part}
        for i, old in enumerate(was):
            m, h = (new[at[i]] if i in at else None for new, at in ((mine, my_place), (his, his_place)))
            if m and h:
                out["both", i] = self.part(old, m, h)
            elif m and brings(old, m):                                # when it only took something out of what is gone, both sides agree
                out["both", i] = self.yours(old[0], added(old, m) + f", in {short(old[0])}, which is off the board by now", f"the board has taken out {short(old[0])}, and you changed it")
            elif h and brings(old, h):
                out["both", i] = [h[0], [self.yours(h[0], "taken out", f"you took out {short(old[0])}, and the board has changed it: {added(old, h)}"), *h[1]]]
        out.update({("his", k): n for k, n in enumerate(his) if k not in his_place.values()})
        out.update({("mine", j): n for j, n in enumerate(mine) if j not in my_place.values()})
        at = [[x for x in out if x[0] == whose] for whose in ("his", "mine")]
        for k, j in matched(*([out[x] for x in side] for side in at), named=True).items():      # both put in the same
            x, y = at[0][k], at[1][j]
            if out[x] == out[y]:
                del out[y]
            elif out[x][1] or out[y][1]:
                out[y] = [out[y][0], [self.yours(out[y][0], "this is another one of that name", f"both sides put in {short(out[y][0])}, and not the same"), *out[y][1]]]
            else:
                out[x] = [out[x][0], [self.yours(out[x][0], out.pop(y)[0].strip(), f"the board has {out[x][0].strip()}, and your edit another of that kind")]]
        order = [[("both", {v: k for k, v in place.items()}[n]) if n in place.values() else (whose, n) for n in range(len(new))] for whose, new, place in (("his", his, his_place), ("mine", mine, my_place))]
        moved = [(lambda ns: ns != sorted(ns))([n for whose, n in side if whose == "both"]) for side in order]
        if moved[1] and not moved[0]:
            order.reverse()
        there = [x for x in order[0] if x in out]
        for n, x in enumerate(order[1]):                              # what the other side put in goes after what it stood after there; of two at one place the board's comes first
            if x in out and x not in there:
                after = next((there.index(y) + 1 for y in reversed(order[1][:n]) if y in there), 0)
                while x[0] == "mine" and after < len(there) and there[after][0] == "his":
                    after += 1
                there.insert(after, x)
        return sorted((out[x] for x in there), key=lambda n: n[0].startswith("#"))      # a line after a heading would be about that

    def part(self, was, mine, his):
        """One line that both sides still have, with all under it."""
        line, clash = one_line(was[0], mine[0], his[0])
        kept = [self.yours(line, mine[0].strip(), f"the board has {his[0].strip()}, and your edit {mine[0].strip()}")] if clash else []
        return [line, kept + self.parts(was[1], mine[1], his[1])]


def one_line(was, mine, his):
    """A line that both sides may have changed, and whether they can't be put together. A list, of fields for example, can take something from each."""
    if mine in (was, his) or his == was:
        return his if mine == was else mine, False
    if key(was)[0] in PROSE or was.startswith(">"):
        return his, True
    a, b, c = ([x for x in re.split(r"(, | \{|\}| \[|\])", l) if x] for l in (was, mine, his))
    left, out, at = [hunks(a, c), hunks(a, b)], [], 0
    while any(left):
        side = min((s for s in left if s), key=lambda s: s[0][:2])
        lo, hi, new = side.pop(0)
        other = left[0] if side is left[1] else left[1]
        if other and (other[0][0] < hi and other[0][1] > lo or other[0][:2] == (lo, hi)):
            _, end, too = other.pop(0)
            if (end, too) != (hi, new):
                ends = lambda x: (x[0] == ", ", x[-1] == ", ", x[0] == " [" and not was.startswith("#")) if x else ()
                if lo != hi or not any(p and q for p, q in zip(ends(new), ends(too))) or {f.split(": ")[0] for f in new} & {f.split(": ")[0] for f in too} - {", ", " [", "]"}:
                    return his, True
                new = too + new if side is left[1] else new + too     # the board's first
        out += a[at:lo] + new
        at = hi
    return "".join(out + a[at:]), False


def hunks(a, b):
    return [(i, j, b[k:l]) for tag, i, j, k, l in SequenceMatcher(None, a, b, autojunk=False).get_opcodes() if tag != "equal"]


brings = lambda old, new: set(flat([new])) - set(flat([old]))
short = lambda line: "`" + " ".join(key(line)).strip().rstrip(":") + "`"


def added(old, new):
    """What an edit put into a part, or took out of it, in a line."""
    was, now = flat([old]), flat([new])
    more, less = [l.strip() for l in now if l not in was], [l.strip() for l in was if l not in now]
    return " / ".join(more) or "without " + " / ".join(less)


# ---- names that one side changed -----------------------------------------
def other_fields(old, new):
    """The fields that an edit gave another name, as [(element, from, to)], told by their example, which stayed. An element of None: all that had such a field have it under the new name."""
    out, value = [], lambda l: l.split(": ", 1)[-1].partition(" \u2190 ")[0]
    keys = lambda m, el: [key_of(l) for l in m.get("fields", {}).get(el, []) if key_of(l)]
    for el in old.get("fields", {}):
        gone, came = ({key_of(l): value(l) for l in a.get("fields", {}).get(el, []) if key_of(l) and key_of(l) not in keys(b, el)} for a, b in ((old, new), (new, old)))
        for k, v in gone.items():
            like = [c for c, x in came.items() if x == v]
            out += [(el, k, like[0])] if len(like) == 1 and list(gone.values()).count(v) == 1 else []
    all_ = [(k, c) for k, c in uniq(t[1:] for t in out) if not any(k in keys(new, el) for el in new.get("fields", {})) and len({t[2] for t in out if t[1] == k}) == 1]
    return [(None, k, c) for k, c in all_] + [t for t in out if t[1:] not in all_]


def with_field(m, el, old, new):
    try:
        return (rename_field(m, f"{el}.{old}" if el else old, new) or (m,))[0]
    except SystemExit:                                                # there is one of that name already, and the lines will tell
        return m


# ---- the whole outline ---------------------------------------------------
def carry(base, mine, theirs):
    """An edit of `base` put on what the board has in its place by now: the outline, the places where both sides changed the same, and what became of names that both changed, in words. A
    name that only one side changed is changed in the other's words first, so that what is new there calls things as they are called now."""
    b, m, t = (parse(x) for x in (base, mine, theirs))
    ours, board, told, two = other_names(b, m)[0], other_names(b, t)[0], [], Both()
    marks = []
    fits = lambda kind, other: not kind or not other or kind == other
    for kind, a, c in board:
        if c in all_names(m) and c not in all_names(b) and not any(x[1:] == (a, c) for x in ours):
            marks += [two.yours("#", f"another '{c}'", f"'{a}' is called '{c}' on the board by now, and your edit brings a '{c}' of its own. Under one name they are one thing: give yours another")]
        b, m = with_name(b, a, c, kind or None)[0], with_name(m, a, c, kind or None)[0]
    for kind, a, c in ours:
        now = next((d for k, x, d in board if x == a and fits(kind, k)), None)
        if now is None and c in all_names(t) and c not in all_names(b):
            now = a
            told.append(f"'{a}' keeps its name, and isn't called '{c}' as in your edit: the board has a '{c}' of its own by now")
        elif now not in (None, c):
            told.append(f"'{a}' is called '{now}' on the board by now, and '{c}' in your edit. The board's name stands")
        if now is None:
            b, t = with_name(b, a, c, kind or None)[0], with_name(t, a, c, kind or None)[0]
        elif now != c:
            m = with_name(m, c, now, kind or None)[0]
    ours, board = other_fields(b, m), other_fields(b, t)
    differs = lambda one, others: any(one[1] == k and one[2] != c and (None in (one[0], el) or one[0] == el) for el, k, c in others)      # then their lines differ, and somebody has to settle it
    for f in [f for f in board if not differs(f, ours)]:
        b, m = with_field(b, *f), with_field(m, *f)
    for f in [f for f in ours if not differs(f, board)]:
        b, t = with_field(b, *f), with_field(t, *f)
    own = lambda x: write({**x, "log": [], "formerly": {}})
    whole = two.parts(*(tree(own(x)) for x in (b, m, t)))
    whole[0][1][:0] = marks
    text = "\n".join(lines(whole)).strip("\n") + "\n"
    return text if two.clash else own(parse(text)), two.clash, told
