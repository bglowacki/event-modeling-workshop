"""One edit of a board, from its files as they came to what goes back: `model.py open` and `model.py save <folder>`.

claude.ai takes any file, and of a publish it compares nothing but the version number that comes with it. Whoever looks up the newest number and sends files from before that wipes out
what somebody else changed meanwhile, and the board looks whole. So the folder itself knows what it came from:

    index.html, <domain>.md        the board as the edit leaves it
    tours.md                       the tours that the page holds, to be changed like an outline (tours.py). There is none while the board has none
    .before/                       the same files as they came, and `version`: the one they came with
    .before/edit/                  what the last save wrote: the edit, ready to publish
    .before/saves/                 the saves before that one, since the files came: any of them may be on the board by now
    .before/yours/                 the edit as it was before it was put on newer files

A save goes by `.before`, never by a copy that somebody had to think of making. It takes all that changed in the folder or nothing, and says what to publish over which version. When the
board has moved on, its files are opened into the same folder again, and the edit comes along (merge.py).
"""
import pathlib
import re
import shutil
import sys
import tempfile

import tours as T
from model import FRAME, PIECE, STEPS, UNKNOWN, WRAPPED, Bad, advised, as_read, as_saved, changes, count, domain_of, ends, fingerprint, guarded, held, join_list, listed, parse, save, slices_in, slices_of, slots, slug, spare, summary, told_of, uniq, with_tours

HOW = "Get index.html and the outlines from the board, and give them all, whatever the tool called its copies: `open {} FILE... --version <the version they came with>`"
LONG = 16000                                                          # characters, some 4,000 tokens: an outline longer than that is cheaper to ask than to read
INDEX = 6000                                                          # and what `open` lists of all that are so long, for an agent wants one of them
outline_like = lambda text: bool(domain_of(text) and (FRAME.search(text) or STEPS.search(text)))


# ---- an outline and its Log ----------------------------------------------
def parts(text):
    """An outline's own text, the entries of its Log, and the former names at the end of that."""
    own, *log = re.split(r"^# Log\s*$", text, maxsplit=1, flags=re.M)
    lines = [l for l in "".join(log).splitlines() if l.strip()]
    return own.rstrip("\n") + "\n", [l for l in lines if not l.startswith("- formerly ")], [l for l in lines if l.startswith("- formerly ")]


def joined(own, entries, names):
    return own.rstrip("\n") + "\n" + ("\n# Log\n" + "\n".join(entries + names) + "\n" if entries or names else "")


same = lambda a, b: fingerprint(parts(a)[0]) == fingerprint(parts(b)[0]) and parts(a)[2] == parts(b)[2]      # but for the entries a save writes into the Log
leads = lambda line, own: line.rpartition("\u2192 ")[2].strip().strip('"') in own      # a former name to something that stands there


def fresh(text, base="", saved=""):
    """An outline as an edit left it, without what an earlier save of the same edit wrote into its Log. A former name that this save had found, of something that is gone again, goes too."""
    own, _, names = parts(text)
    (_, entries, had), wrote = parts(base), parts(saved)[2]
    return joined(own, entries, [l for l in names if l in had or l not in wrote or leads(l, own)])


# ---- the folder ----------------------------------------------------------
class Folder:
    def __init__(self, path):
        self.path = pathlib.Path(path)
        self.before, self.edit = self.path / ".before", self.path / ".before" / "edit"
        self.saves = self.before / "saves"
        self.open = (self.before / "index.html").is_file()
        self.version = (self.before / "version").read_text(encoding="utf-8").strip() if (self.before / "version").is_file() else ""


def files_in(where):
    """A board's page and its outlines in a folder, by name. Other Markdown files are none of the board's."""
    page = (where / "index.html").read_text(encoding="utf-8") if (where / "index.html").is_file() else ""
    named = PIECE.findall(held(page, "overview"))
    texts = {f.name: f.read_text(encoding="utf-8") for f in sorted(where.glob("*.md"))} if where.is_dir() else {}
    return page, {n: t for n, t in texts.items() if n in named or outline_like(t)}


def board_in(where):
    """The names of the outlines that make up the board in a folder: those its page names, in the page's order, then new ones. And of those that are none of it, each being a second outline of a
    domain that the page has in another file here: somebody's copy."""
    page, texts = files_in(where)
    named = [n for n in PIECE.findall(held(page, "overview")) if n in texts]
    copies = [n for n in texts if n not in named and domain_of(texts[n]) in [domain_of(texts[k]) for k in named]]
    return named + [n for n in texts if n not in named + copies], copies


def put(where, page, outlines):
    where.mkdir(parents=True, exist_ok=True)
    (where / "index.html").write_text(page, encoding="utf-8")
    for name, text in outlines.items():
        (where / name).write_text(text, encoding="utf-8")


def tours_in(where, page):
    """The tours in an edit's folder: as they stand there, and whether they are others than this page has. Where there is no file of them, nobody has touched them."""
    text = (where / T.NAME).read_text(encoding="utf-8") if (where / T.NAME).is_file() else None
    return (T.tidy(held(page, "tours")), False) if text is None else (text, T.parse(text) != T.parse(held(page, "tours")))


def put_tours(where, text):
    (where / T.NAME).write_text(text, encoding="utf-8") if text else (where / T.NAME).unlink(missing_ok=True)


def clear(*folders):
    for where in folders:
        if where.is_dir():
            shutil.rmtree(where)


def made(version):
    """When claude.ai made a version, in seconds, as far as its number tells: 1798118541-b165."""
    return int((re.match(r"(\d{10})-", version) or [0, 0])[1])


# ---- opening it ----------------------------------------------------------
def came(files, known=""):
    """The board's page and its outlines, each under the name it has on the board, whatever a tool called its copy. `known`: the page that is there already, for an outline that comes later."""
    texts = {str(f): pathlib.Path(f).read_text(encoding="utf-8") for f in files if not str(f).endswith((".css", ".js"))}
    texts = {f: (WRAPPED.search(t) or [t] * 3)[2] for f, t in texts.items()}
    pages = [f for f, t in texts.items() if f.endswith(".html") or "<script" in t]
    if len(pages) > 1 or not pages and not known:
        sys.exit("The board's index.html has to be among these files, once: it says which outline is which." + ("" if pages else " A Whiteboard has none, and is changed as WHITEBOARD.md says."))
    page, out = texts.pop(pages[0]) if pages else known, {}
    if held(page, "model"):
        sys.exit(f"{pages[0]} is a whole board in one file. Take its outlines out with `convert {pages[0]} --out DIR`, save there what you change, and make the board again with `page`")
    if not held(page, "overview"):
        sys.exit(f"{pages[0]} has no overview for agents, so it is from before 0.41, or no board's page. `page` makes a new one from every domain's outline (PAGE.md -> A newer page)")
    for f, text in texts.items():
        if pathlib.Path(f).name == T.NAME:
            sys.exit(f"{f} is no file of the board: the page holds its tours. Open the others, then put your {T.NAME} into the folder")
        if not domain_of(text):
            sys.exit(f"{f} is neither the board's page nor an outline")
        name = (PIECE.match(told_of(held(page, "overview"), domain_of(text), pathlib.Path(f).name)) or ["", f"{slug(domain_of(text))}.md"])[1]
        if out.get(name, text) != text:
            sys.exit(f"Two of these files are the outline of '{domain_of(text)}'. Give the one that the board has now")
        out[name] = text
    return page, out


def open_(folder, files=(), version=None, published=None):
    """The board's files in a folder, ready to be changed, beside a copy of how they are; and an edit that is in the folder already, put on them. In words: what is there now."""
    at = Folder(folder)
    if published:
        return go_on(at, published)
    (page_here, here), (page_before, base), (page_saved, saved) = files_in(at.path), files_in(at.before), files_in(at.edit)
    if not files and not page_here:
        sys.exit(f"There is no board in {folder}. {HOW.format(folder)}")
    page, outlines = came(files or [at.path / "index.html", *(at.path / n for n in here)], page_before)
    guarded(page, *outlines.values())
    if files and not at.open:
        spare(at.path, ["index.html", T.NAME, *outlines], files)
    seen, given = held(page, "overview"), [pathlib.Path(f).resolve() for f in files]
    inside = [n for n in outlines if n in here and (not files or (at.path / n).resolve() in given)]
    if at.open and not files and page in (page_before, page_saved):   # these are no new files
        changed = [n for n, t in here.items() if not same(t, base.get(n, ""))] + [T.NAME] * tours_in(at.path, page_before)[1]
        if version and at.version and version != at.version:
            sys.exit(f"The files in {folder} are still those that came with version {at.version}" + (", and your edit. " if changed else ". ") +
                     f"Another number doesn't make them newer: published over it, they would wipe out what changed meanwhile. {HOW.format(folder)}. After your own publish went through: `open {folder} --published {version}`")
        if version:
            (at.before / "version").write_text(version + "\n", encoding="utf-8")
        return [f"{folder} is open already" + (f", with version {version or at.version}" if version or at.version else "") + ". " + (f"Changed in it: {join_list(changed)}." if changed else "Nothing in it has changed.")]
    if not at.open and any(n in outlines and n not in inside and not same(t, outlines[n]) for n, t in here.items()):
        sys.exit(f"{folder} has other outlines of this board already, and nobody knows what they came from. Open the files in a fresh folder. An outline that you have changed by now can be copied over the one there, "
                 "when it was made from these very files")

    named, mine, as_board = PIECE.findall(seen), {}, lambda n: n in outlines and as_saved(seen, n, outlines[n]) is not False
    ours = [saved, *(files_in(d)[1] for d in (sorted(at.saves.iterdir()) if at.saves.is_dir() else []))]
    up = [n for n, t in outlines.items() if not same(t, base.get(n, "")) and any(n in s and same(s[n], t) for s in ours)]
    base.update({n: outlines[n] for n in up})                         # a save of this folder is on the board by now: the edit is what was changed since
    for n in uniq([*here, *saved]) if at.open else []:                # what the edit in the folder is: what is there, or what was saved there before the new files were put over it
        text = here.get(n)
        if text is None or as_board(n) and same(text, outlines[n]):
            text = saved.get(n)
        late = n not in base and text and as_saved(held(page_before, "overview"), n, text)      # a neighbour's outline that was put there later
        if text and not late and not same(text, base.get(n, "")) and not (as_board(n) and same(text, outlines[n])):
            mine[n] = text
    stale = [n for n in named if (n in inside and at.open or n not in outlines and n in base) and not as_saved(seen, n, outlines.get(n, base.get(n, "")))]      # from before, or the edit itself
    if stale:
        sys.exit(f"The board has changed, and {join_list(stale)} didn't come along. {HOW.format(folder)}")
    outlines = {**{n: t for n, t in base.items() if n in named and n not in outlines}, **outlines}      # as good as the board's, by its fingerprint
    off = [n for n in mine if n in base and n not in outlines]
    if off:
        sys.exit(f"Somebody has taken {join_list(off)} off the board, and your edit changes it. Nothing was written: tell the user")
    taken = [n for n in mine if n not in base and (n in outlines or n in named or domain_of(mine[n]) in map(domain_of, outlines.values()))]
    if taken:
        sys.exit(f"The board has got a {join_list(taken)} of its own meanwhile, and your edit brings another. Nothing was written: tell the user")
    new, clash, told = {}, [], []
    for n, text in mine.items():
        new[n] = text
        if n in base and not same(base[n], outlines[n]):
            readable(n, text, f"Your {n}"), readable(n, outlines[n], f"The board's {n}")
            from merge import carry
            own, places, names = carry(base[n], text, outlines[n])
            _, entries, former = parts(outlines[n])
            new[n] = joined(own, entries, former + [l for l in parts(text)[2] if l not in parts(base[n])[2] + former and leads(l, own)])
            told += [f"- on the board meanwhile, {n}: {short(base[n], outlines[n])}"] + [f"- {n}: {x}" for x in names]
            clash += [f"- {n}: {x}" for x in places]
        told.append(f"- your edit, {n}: {short(outlines[n], new[n]) if n in base else 'a new domain'}")
    theirs = T.parse(held(page, "tours"))[0]
    saves = [p for p in (page_saved, *(files_in(d)[0] for d in (sorted(at.saves.iterdir()) if at.saves.is_dir() else []))) if p]
    was_page = page if not at.open or theirs in [T.parse(held(p, "tours"))[0] for p in saves] else page_before      # what the edit of the tours started from; or what a save of this folder has put on the board by now
    tours, (my_tours, touched) = T.write(theirs), tours_in(at.path, was_page)
    if touched:
        joint, both = T.put_on(T.parse(held(was_page, "tours"))[0], T.parse(my_tours)[0], theirs)
        tours = T.write(joint)
        told.append(f"- your edit, {T.NAME}: " + ("; ".join(T.changes(theirs, joint)[0]) or "nothing that the board doesn't have"))
        clash += [f"- {T.NAME}: the tour '{t}'. Yours stands under the board's, with `<<yours: \u2026>>` around its title" for t in both]
    if mine or touched:
        clear(at.before / "yours")
        put(at.before / "yours", page_here, mine)                     # should the edit look wrong on the newer files, here it is as it was
        put_tours(at.before / "yours", my_tours)
    for n in base:
        if n not in outlines:                                         # a domain that is off the board by now
            (at.before / n).unlink()
            (at.path / n).unlink(missing_ok=True)
    if at.open and page == page_before and all(map(as_board, outlines)):
        version = version or at.version                               # an outline that came later, and by the page's fingerprint belongs to it
    clear(at.edit, at.saves)
    put(at.before, page, outlines)
    (at.before / "version").write_text((version or "") + "\n", encoding="utf-8")
    put(at.path, page, {**outlines, **new})
    put_tours(at.path, tours)
    moved = at.open and (page != page_before and not up or any(n in base and not same(t, base[n]) for n, t in outlines.items()))
    return said_open(folder, seen, outlines, version, moved, told, clash, theirs)


def go_on(at, version):
    """After a publish went through: what was saved is what the board has now, and the next change starts from that."""
    (_, base), (page_saved, saved) = files_in(at.before), files_in(at.edit)
    if not page_saved:
        sys.exit(f"Nothing that was saved in {at.path} is waiting to be published" + (f". {HOW.format(at.path)}" if not at.open else ""))
    if version == at.version:
        sys.exit(f"{version} is the version these files came with. A publish that went through gives a new one")
    if 0 < made(version) < (at.edit / "index.html").stat().st_mtime - 2:      # somebody else's publish, or that of an earlier save: with the last save as its content, a change would be gone
        sys.exit(f"By this computer's clock, {version} is older than the last save in {at.path}, so it can't be that save. Get the board's files again, and `open {at.path} FILE... --version {version}`: whatever of yours is there already is found, and "
                 "the rest is put on it")
    put(at.before, page_saved, {**base, **saved})
    (at.before / "version").write_text(version + "\n", encoding="utf-8")
    clear(at.edit, at.saves)
    changed = [n for n, t in files_in(at.path)[1].items() if not same(t, {**base, **saved}.get(n, ""))] + [T.NAME] * tours_in(at.path, page_saved)[1]
    return [f"{at.path} is as the board is now, version {version}, and ready for the next change." + (f" Changed since that save: {join_list(changed)}." if changed else "")]


def readable(name, text, whose):
    """Both sides have to come through whole before anything is put together."""
    slips, said = [], ""
    try:
        parse(text, slips)
    except Bad as err:
        said = advised(str(err))
    said = said or "\n".join(f"- {x}" for x in as_read(slips))
    if said:
        sys.exit(f"{whose} can't be read as it is, so your edit can't be put on the board's newer one. Nothing was written. " +
                 ("Put this right, and open the files again:\n" if whose.startswith("Your") else "Somebody changed it there without a save. Tell the user:\n") + said)


def read(text):
    """An outline's model, or None when it can't be read."""
    try:
        return parse(text)
    except Bad:
        return None


def slices_since(old, new, remove=()):
    """The slices that an edit gave another name, {from: to}."""
    from gate import other_names
    here = {n for _, n in slices_of(new)}
    return {a: b for kind, a, b in other_names(old, new, remove)[0] if kind in ("", "slice") and a not in here and b in here}


def short(a, b, most=5):
    """What changed from one outline to another, in a line."""
    try:
        said = changes(parse(parts(a)[0]), parse(parts(b)[0]))
    except Bad:
        return "it can't be read as it is. `check` says where"
    return ("; ".join(said[:most]) + (f"; and {len(said) - most} more" if len(said) > most else "")) or "nothing that the model tells apart"


def indexes(folder, models, outlines):
    """What is in the long outlines, for whoever doesn't read them: what stands at the top of each, for no slice tells that, and its slices. Of as many as there is room for, the shortest first, and of the others
    how long they are, and what to ask."""
    long, said = {n: f"{round(len(outlines[n]) / 4, -2):,.0f} tokens" for n in models}, {}
    for n, m in models.items():
        top = [l.strip() for l in re.split(r"^\s*## ", outlines[n], maxsplit=1, flags=re.M)[0].splitlines() if re.match(r"\s*- (?:people:|outside:|third parties:|[?!] |Assumed:|Accepted:)", l)]
        said[n] = "\n".join([f"\n{n} has some {long[n]}, so it is cheaper to ask than to read." + " At its top stands:" * bool(top), *top, "Its slices, workflow by workflow (\u25cf done, \u25d0 in progress, \u25cb planned):",
                             *(f"- {w['name']}" + f": {slices_in(m, w)}" * bool(slices_in(m, w)) for w in m["workflows"])])
    here, room = [], INDEX - 40 * len(said)                           # each may have to be named among the others
    for n in sorted(said, key=lambda n: len(said[n])):
        if len(said[n]) < room:
            here, room = [*here, n], room - len(said[n]) - 1
    rest = [f"{n} ({long[n]})" for n in said if n not in here]
    return [said[n] for n in said if n in here] + [f"\n{'Also long' if here else 'Long'}, and cheaper to ask than to read: {listed(rest, 'and')}. `brief {folder} <domain>` lists the slices of one."] * bool(rest)


def said_open(folder, seen, outlines, version, moved, told, clash, tours=()):
    title, out = (re.match(r"# (.*)", seen) or ["", "The board"])[1], []
    if told:
        out += [("The board has changed. " if moved else "") + f"{folder} has it as it is now" + (f", version {version}," if version else "") + " with your edit on it:", *told]
        if clash:
            out += ["", f"{count(len(clash), 'place')} where both sides changed the same. The board's words stand there, and under them yours, in a line `- ? <<yours: \u2026>>`. "
                    "Which of the two holds, the user decides: ask. When nobody can be asked, leave the board's words, put yours into a question there, and say so in your report. Then take that line out: no save gets past it.", *clash]
        out += ["", "Read what came meanwhile, and whether your edit still says what it should."] if moved else []
    else:
        out.append(f"{title}" + (f", version {version}," if version else "") + f" is in {folder}:")
        models = {n: read(text) for n, text in outlines.items()}
        out += [f"- {n}: {domain_of(outlines[n])}, " + (summary(m) if m else "which can't be read as it is. `check` says why") for n, m in models.items()]
        out += [f"- {T.NAME}: {listed([T.told(t) for t in tours], 'and')}. No part of the model (PAGE.md -> A tour)"] if tours else []
        out += indexes(folder, {n: m for n, m in models.items() if m and len(outlines[n]) > LONG}, outlines)
    past = [n for n, t in outlines.items() if as_saved(seen, n, t) is False]
    if past:
        out += ["", f"{join_list(past)} {'is not' if len(past) == 1 else 'are not'} as the last save left {'it' if len(past) == 1 else 'them'}. Did you write the file out by hand, or change it already? Then get it from the board "
                "again. Otherwise somebody changed it there without a save, and that comes before your own change (GATE.md -> A change past the gate)."]
    missing = [n for n in PIECE.findall(seen) if n not in outlines]
    if missing:
        out += ["", f"Not here: {join_list(missing)}. Get those too that your change touches, or that take in what it changes: `open {folder} FILE...` puts them beside the others."]
    first = "" if version else f" `open {folder} --version <theirs>` first, so that no publish goes over a newer board, then"
    return out + ["", f"Ask it: `show`, `find`, `notes`. Or change its outlines:{first} `save {folder} --by <skill>` " + ("checks that and " if version else "") + "says what to publish."]


# ---- saving it -----------------------------------------------------------
unchanged = lambda where: [f"Nothing in {where} has changed since {'its files' if pathlib.Path(where).is_dir() else 'it'} came."]


def save_all(folder, report, who=None, remove=(), leave=(), was=None, dry=False):
    """Every outline that an edit changed through the gate, each compared with how it came, or none of them; and what to publish. `report` puts one save in words (model.said_of). `dry`:
    only what a save would say. It is made anew each time from the files as they came, so a second save of one edit still leaves one entry in the Log."""
    at = Folder(folder)
    if not at.open:
        sys.exit(f"Nobody has opened {folder}, so nothing here says what the board had before. {HOW.format(folder)}")
    (page, base), (page_here, now), (page_saved, saved) = files_in(at.before), files_in(at.path), files_in(at.edit)
    guarded(page)
    seen, stop = held(page, "overview"), lambda why: sys.exit(f"Nothing was saved: {why}")
    if page_here not in (page, page_saved):
        stop(f"index.html in {folder} is neither as it came nor as a save left it. When you got the board's files again, open them: `open {folder} --version <theirs>`. When you made a newer page, publish that "
             "first, with all its files, and open the board again.")
    named = PIECE.findall(seen)
    now = {n: t for n, t in now.items() if n in base or n in named or not as_saved(seen, n, t)}      # without a copy that somebody made of what came
    base.update({n: t for n, t in now.items() if n not in base and as_saved(seen, n, t)})      # a neighbour's outline that was put there later
    late = [n for n in now if n not in base and n in named]
    if late:
        stop(f"{join_list(late)} came into {folder} after it was opened and isn't as the board has it, so nobody knows what it was. Get it from the board again, `open {folder} FILE`, and make your change then.")
    if [n for n in base if n not in now]:
        stop(f"{join_list([n for n in base if n not in now])} is gone from {folder}. To take a domain off the board: PAGE.md -> Taking a domain off")
    copy = next((n for n in now if n not in base and domain_of(now[n]) in map(domain_of, base.values())), None)
    if copy:
        stop(f"{copy} is a second outline of '{domain_of(now[copy])}'. Take it out of {folder}: how the files came is kept there without it")
    past = [n for n in base if as_saved(seen, n, base[n]) is False]
    todo = [n for n in uniq(named + sorted(now)) if n in now and (not same(now[n], base.get(n, "")) or n in past and was == UNKNOWN)]
    if [n for n in todo if n in past] and was != UNKNOWN:
        stop(f"{join_list([n for n in todo if n in past])} came otherwise than its last save left it, so somebody changed it on the board without a save. See to that first (GATE.md -> A change past the gate).")
    tours, touched = tours_in(at.path, page)
    if not todo and not touched:
        return unchanged(folder)
    if touched and "tours" not in slots(page):
        stop(f"the board's page is from before 0.66 and has no place for {T.NAME}. Make a newer one first (PAGE.md -> A newer page), then open the board again and write the tour")
    done, stops, spare = [], [], []
    with tempfile.TemporaryDirectory() as t:
        work = pathlib.Path(t)
        put(work, page, {n: text if n in past or n not in todo else fresh(text, base.get(n, ""), saved.get(n, "")) for n, text in now.items()})
        came = {n: (is_["region"], (ends(was_), slices_since(was_, is_, remove))) for n in todo if n in base for was_, is_ in [map(read, (base[n], now[n]))] if was_ and is_}
        for n in todo:
            idle, others = [], dict(at_edge for k, at_edge in came.items() if k != n)
            try:
                done.append((n, save(work / n, UNKNOWN if n in past else str(at.before / n) if n in base else None, who, remove, leave, idle, others)))
            except SystemExit as err:
                stops.append((n, re.sub(r"^Nothing was saved: .*\n\n", "", str(err))))
            except Bad as err:
                stops.append((n, f"The outline can't be read:\n{advised(str(err))}"))
            spare.append(idle)
        flag = lambda said: said.split('": ')[0]                      # with several outlines in one edit, each flag is meant for one of them
        had, here = T.parse(held(page, "tours"))[0], [m for n in now for m in [read((work / n).read_text(encoding="utf-8"))] if m]
        away = [r for r, n in re.findall(r"^## \[(.*)\]\(([^()]+\.md)\)", seen, re.M) if n not in now]
        why = T.gate(had, tours, here, away, remove) if touched else ""
        stops += [(T.NAME, why)] if why else []
        if not todo:
            spare = [[f'{a} "{x}": there is nothing of that name in the tours that this edit takes off' for a, xs in (("--remove", remove), ("--open", leave)) for x in xs]]
        off = [f'--remove "{t}"'.lower() for t in T.changes(had, T.parse(tours)[0])[1]] if touched else []
        idle = [f for f in spare[0] if all(flag(f) in map(flag, s) for s in spare) and f"{flag(f)}\"".lower() not in off] if not stops else []
        if idle:
            stops.append(("", "\n".join(["Named for nothing:", *(f"- {f}" for f in idle), "", "Take that out, and save again."])))
        if stops:
            sys.exit(("A save would stop here:" if dry else f"Nothing was saved: {folder} and the board stay as they are.") + "\n\n" + "\n\n".join((f"{n}\n" if n and len(todo) + touched > 1 else "") + why for n, why in stops))
        out = [report(work / n, gave, n if len(todo) > 1 else "", UNKNOWN if n in past else None) for n, gave in done]
        new, fresh_page, as_it_was = T.parse(tours)[0], (work / "index.html").read_text(encoding="utf-8"), [m for m in map(read, {**now, **base}.values()) if m]
        if touched:
            fresh_page = with_tours(fresh_page, T.write(new))
            out.append("\n\n".join(filter(None, [f"{T.NAME}:\n" * bool(todo) + "\n".join(T.changes(had, new)[0]), T.lengthy(had, new)])))
        out += [x for x in [T.outdated(had, new, as_it_was, here)] if x]
        off = [T.where(at) for at in T.astray(new, here, away)[0] if T.leads(at[2], as_it_was)]
        out += [f"A tour leads nowhere since this change. That stops no save, but take the stop out, or point it somewhere else, in {T.NAME}:\n" + "\n".join(f"- {x}" for x in off)] if off else []
        strays = [f.name for f in sorted(at.path.glob("*.md")) if f.name != T.NAME and not outline_like(f.read_text(encoding="utf-8")) and f.name not in now]
        out += [f"No outline, so nobody has looked at it: {join_list(strays)}."] if strays else []
        if dry:
            return ["\n\n".join(out)]
        if at.edit.is_dir():
            at.saves.mkdir(exist_ok=True)
            at.edit.rename(at.saves / f"{len(list(at.saves.iterdir())):04}")
        put(at.edit, fresh_page, {n: (work / n).read_text(encoding="utf-8") for n in todo})
    put(at.path, *files_in(at.edit))
    put_tours(at.path, T.write(new))
    return ["\n\n".join(out), "", *to_publish(at, todo, done[0][1][1]["region"] if done else "A tour")]


def to_publish(at, todo, region):
    """What goes back to the board, over which version, and what then."""
    return ["To publish, in one call, to the artifact these files came from:", *(f"- {n}: {(at.path / n).resolve()}" for n in ["index.html", *todo]),
            f"- base version: {at.version or 'the one these files came with, never a newer one'}", f"- label: what this brings, in a few words of yours: `{region}: \u2026`",
            f"When it went through: `open {at.path} --published <its new version>`, before the next change.",
            f"When it is refused, the board has changed meanwhile. These files over the newer version would wipe that out. Get the board's files again, and `open {at.path} FILE... --version <theirs>` puts your edit on them."]
