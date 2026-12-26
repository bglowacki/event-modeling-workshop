#!/usr/bin/env python3
"""Before anything is published: would it leave an event model board with something broken, or that no save has let through?

Claude Code and Cowork run this before every call of a tool that publishes (hooks.json); chat runs no hooks. The call comes as JSON on the standard input. When it would do that, the
answer stops it, and tells Claude why and how to go on. Of anything that isn't an event model board it says nothing.

It judges no model: that is the save gate's work. It asks for the trace that every save leaves, the outline's fingerprint in the page's overview (reference/GATE.md -> A change past
the gate), and for what the folder knows that was opened for the edit: the version its files came with, and all that the save changed (reference/edit.py). For that it reads the files
the call names, what lies beside them and, when something is changed on the artifact itself, what this conversation has shown of it. What is on the board right now it can't see. It
writes nothing.
"""
import json
import pathlib
import re
import shlex
import sys

REFERENCE = pathlib.Path(__file__).resolve().parent.parent / "reference"
sys.path.insert(0, str(REFERENCE))
from model import PIECE, ahead, ahead_at, as_saved, behind, domain_of, held, is_outline, join_list, latest, outlines_in, overview_beside, told_of, uniq, update  # noqa: E402

DRAWS = ["page.css", "page.js"]                                       # what draws the board, beside index.html
CALLED = r'"title": ?"(?:Event model: |Demo: food delivery")'         # what a project's board is called, and the demo's (skills/demo/SKILL.md)
is_board = lambda html: held(html, "overview").startswith("# Event model")
script = lambda *args: "`" + " ".join(["python3", shlex.quote(str(REFERENCE / "model.py")), *args]) + "`"
opened = lambda file: bool(file) and (file.parent / ".before" / "index.html").is_file()
save = lambda file: script("save", shlex.quote(str(file.parent))) if opened(file) else script("save", shlex.quote(str(file)), "--was", "<the outline as the board still has it>")
OPEN = f"Get the outline and index.html from the artifact as files, and open them in a folder: {script('open', 'DIR', 'FILE...', '--version', '<the version they came with>')}. "
ELSE = "If this artifact is no event model board, send its own index.html along."
OFF = "Make the page again from the outlines that stay, and publish its index.html in the same call (PAGE.md -> Taking a domain off)."


class Call:
    """What a call would do to an artifact, whichever tool it is for."""

    def __init__(self, tool, given, cwd):
        self.put, self.off, self.edited = {}, [], []                  # {a path on the artifact: (the file here, its text)}, the paths it takes off, and those it changes there
        self.target, self.roots = given.get("slug") or given.get("url") or "", [cwd / (given.get("root") or ""), cwd]
        self.new, self.whole = False, False                           # it makes a new artifact; nothing stays there but what it names
        self.over = str(given.get("base_version") or "")              # the version it would replace
        if tool == "Artifact" and given.get("action", "publish") == "publish" and not (given.get("asset") or given.get("type") or given.get("type_url")):
            files = given.get("files") or {}
            self.take("index.html", given.get("file_path"))
            for there, here in files.items() if isinstance(files, dict) else [(f.get("as") or f.get("path"), f) if isinstance(f, dict) else (f, f) for f in files]:
                if here is None:
                    self.off.append(there)
                else:
                    self.take(there, here)
            self.edited = ["index.html"] if given.get("edits") else []
        elif tool == "publish_files":
            for f in given.get("files") or []:
                self.take(f.get("as"), f.get("path"))
            self.off, self.new = given.get("remove") or [], not given.get("slug")
            self.whole = self.new or given.get("mode") == "replace"
        elif tool == "publish_version":
            self.put["index.html"] = (None, given.get("content") or "")
        elif tool == "edit_version":
            self.edited = [given.get("path") or "index.html"]
        elif tool == "copy_file":
            self.edited = [f.get("as") or "" for f in [given, *(given.get("more_files") or [])]]

    def take(self, there, here):
        """A file for the artifact. Its text is None where it can't be read here, or is none to look into."""
        if isinstance(here, dict):                                    # with `artifact`, it is another artifact's file, copied there without coming here
            here = None if here.get("artifact") else here.get("file_path") or here.get("path") or here.get("local_file_path")
        if not isinstance(there, str):
            return
        file = next((f for f in (root / pathlib.Path(here).expanduser() for root in self.roots) if f.is_file()), None) if here else None
        self.put[there] = (file, file.read_text(encoding="utf-8", errors="replace") if file and file.suffix in (".md", ".html") else None)

    def outlines(self, seen=None):
        """The outlines it puts there, each with the overview that tells of it: the page's own, or else the one beside the file. An outline is what an overview names, or what is written like one."""
        for there, (file, text) in self.put.items():
            if text is not None and there.endswith(".md"):
                told = overview_beside(file) or "" if seen is None else seen
                if there in PIECE.findall(told) or is_outline(text):
                    yield there, file, text, told


def faults(call, transcript=None):
    """What a call would break on a board or leave unchecked there, each as (what, what to do instead). None for a board that comes from a save, nor for whatever isn't a board. A later version of this
    plugin may save a board while this one looks on, for two copies can be at hand: that goes through like any other save. All else on its board is an edit past it, and this plugin has no way to do it right."""
    found, theirs = broken(call, transcript), later(call)
    return [(what, f"{behind(theirs)[0]}. {behind(theirs)[1]} Until then leave the board as it is, and don't look for another way in (PAGE.md -> An older plugin).") for what, _ in found] if theirs else found


def later(call):
    """The later version of this plugin that has written the board a call is for, by the files it brings and the page that lies beside them; and the board's name."""
    return latest([ahead_at(file for file, text in call.put.values() if file and text), *(ahead(text) for file, text in call.put.values() if text and not file)])


def broken(call, transcript):
    html = call.put.get("index.html", (None, ""))[1]
    if html == "":
        return [*page_stays(call, transcript)]
    if html and is_board(html):
        return [*page_changes(call, html)]
    if html and is_outline(html) and known_board(call.target, transcript):
        return [("This would put an outline in the place of the board's page.", "Give index.html as `file_path`, and the outline in `files`.")]
    return []


def page_stays(call, transcript):
    """A call that leaves the artifact's index.html as it is, so whatever it changes, the overview doesn't tell."""
    found = [*call.outlines()]
    for there, file, text, seen in found:
        if not seen:
            yield (f"{there} is an event model's outline, and no index.html goes with it or lies beside it, so no save can have checked it.",
                   f"Get the board's index.html from the artifact into the same folder, save the outline there with {save(file)}, and publish both in one call. {ELSE}")
        elif as_saved(seen, there, text):
            yield f"index.html is missing. It holds what the save says of {there}, and without it the board would call the outline unchecked.", f"Publish both in one call. {ELSE}"
        else:
            yield f"{there} isn't as its last save left it, so nothing has checked what changed since.", f"Save it with {save(file)}, and publish it and index.html in one call. {ELSE}"
    touched = [f for f in call.off + call.edited if f in ("index.html", *DRAWS) or f.endswith(".md")]
    outlines = all(f.endswith(".md") for f in touched)
    if found or not touched or not known_board(call.target, transcript, by_title=outlines):
        return
    if call.off:
        yield f"This takes {join_list(touched)} off the board and leaves its index.html, which goes on naming what is gone.", OFF
    elif outlines:
        yield (f"This changes {join_list(touched)} on the board itself, where nothing checks it.",
               f"{OPEN}Change it there, save it with {script('save', 'DIR')}, and publish what that names in one call.")
    else:
        yield ("This changes the board's page by hand. `model.py save` writes what agents read there and `model.py page` all the rest, so the next one would undo it.",
               "Change the outline and save it. If the page itself is wrong, tell the user.")


def page_changes(call, html):
    """A call that brings a board's index.html, and with it the overview that the last save or `model.py page` wrote."""
    seen, inside = held(html, "overview"), outlines_in(held(html, "model"))
    named, drawn = PIECE.findall(seen), [f for f in DRAWS if f in call.put]
    for there, file, text, _ in call.outlines(seen):
        saved, told = as_saved(seen, there, text), told_of(seen, domain_of(text), there)
        kept = PIECE.match(told)
        if saved is False:
            yield f"{there} isn't as its last save left it, so nothing has checked what changed since.", f"Save it with {save(file)}, and publish it and index.html in one call."
        elif saved is None and told:
            yield (f"index.html has no fingerprint of {there}. Since 0.48 every save leaves one, so none has looked at this outline.",
                   f"If you didn't change it, leave it out of the call. If you did, save it with {save(file)}, and publish both in one call.")
        elif saved is None:
            yield f"{there} is an outline that index.html doesn't tell of: no save has put it on the board.", f"Save it beside the board's index.html, without `--was`: {script('save', shlex.quote(str(file)))}. Then publish both in one call."
        elif kept and kept[1] != there:
            yield f"{there} would be a second file for a domain that the board keeps in {kept[1]}.", f"Publish it as {kept[1]}."
    for text in inside:
        if not as_saved(seen, "", text):
            yield (f"The outline of '{domain_of(text)[:60]}' in this board isn't as its last save left it, so nothing has checked what changed since.",
                   f"Take the outlines out of the board as the artifact still has it, with {script('convert', '<the board>', '--out', 'DIR')}, change and save them there, and make the board again with `model.py page`.")
    if call.edited:
        yield "The `edits` would change the board's page past the script that writes it.", "Publish the page as `model.py save` or `model.py page` left it."
    if inside:                                                        # a board in one file needs nothing beside it
        return
    if not call.put["index.html"][0]:
        yield "This sends the board's page as text, without the outline it was saved with.", "Publish the files as the save left them, the outline and index.html, in one call of `publish_files`."
        return
    yield from one_edit(call, call.put["index.html"][0])
    missing = [f for f in (*DRAWS, *named) if f not in call.put] if call.whole else [f for f in DRAWS if f not in drawn] if drawn else []
    if missing and call.new:
        yield f"This makes a new artifact without {join_list(missing)}.", "To change the board there is, give its `slug`. For a new one, publish every file that `model.py page` wrote."
    elif missing and call.whole:
        yield f"With the mode `replace`, {join_list(missing)} would be gone from the board.", "Leave `mode` out: then the other files stay."
    elif missing:
        yield f"{join_list(missing)} is missing: a page has two files that draw it, and both belong to its index.html.", "Publish index.html, page.css and page.js in one call."
    if set(call.off) & set(named):
        yield f"The overview in index.html still names {join_list([f for f in call.off if f in named])}, which this takes off.", OFF
    edit = call.put["index.html"][0].parent / ".before" / "edit"
    of_tours = (edit / "index.html").is_file() and not any(edit.glob("*.md"))      # what the last save there changed is only the board's tours, and the page holds those (reference/tours.py)
    if not drawn and not call.off and not call.whole and not of_tours and not any(f.endswith(".md") for f in call.put):
        yield "index.html goes up alone. The save changed the outline too, and the board would call the old one unchecked.", "Publish the outline you saved in the same call."


def one_edit(call, html):
    """What the folder says that these files were opened in: they belong together, and over one version of the board only."""
    before, dir_ = html.parent / ".before", shlex.quote(str(html.parent))
    came = (before / "version").read_text(encoding="utf-8").strip() if (before / "version").is_file() else ""
    if came and call.over and call.over != came:
        yield (f"These files came with version {came} of the board, and this would put them over {call.over}. Whatever changed in between would be gone.",
               f"If {call.over} is what your own last publish from this folder gave, say so first: {script('open', dir_, '--published', call.over)}. Otherwise somebody else changed the board: get its files again, "
               f"and {script('open', dir_, 'FILE...', '--version', call.over)} puts your edit on them. Then save, and publish.")
    left = [f.name for f in sorted((before / "edit").glob("*.md")) if f.name not in call.put]
    if left and any(f.endswith(".md") for f in call.put):
        yield f"The save changed {join_list(left)} too, and this leaves it out: the board would call the old one unchecked.", "Publish all the files that the save named, in one call."


def known_board(target, transcript, by_title=True):
    """Whether this conversation has shown an artifact to be a board. Whoever changes a text there has read it, and the answer gave its page, an outline or the list of its files; or only
    the title, which every board has (BOARD.md -> Finding it), but other pages may have too. Only answers of tools count, each by itself; in one that lists artifacts, each entry."""
    ids = re.findall(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}|[0-9A-Za-z]{20,}", target)
    if not ids or not transcript or not pathlib.Path(transcript).is_file():
        return False
    texts = lambda x: [re.sub(r"</?untrusted-document-\w+>", "", x)] if isinstance(x, str) else [t for y in (x.values() if isinstance(x, dict) else x if isinstance(x, list) else []) for t in texts(y)]
    files = lambda t: all(re.search(rf'"path": ?"{f}"', t) for f in (*map(re.escape, DRAWS), r"[^\"]+\.md"))
    with open(transcript, encoding="utf-8", errors="replace") as lines:
        for line in lines:
            for answer in map(texts, answers(line) if ids[-1] in line and '"tool_result"' in line else []):
                about = [t for t in answer if ids[-1] in t]
                if about and not any('"artifacts"' in t for t in about) and any(files(t) or 'content="event-modeling-workshop' in t or is_outline(t) for t in answer):
                    return True
                entries = [t[t.rfind("{", 0, m.start()) + 1:].split("}")[0] for t in about for m in re.finditer(re.escape(ids[-1]), t)] if by_title else []
                if any(re.search(CALLED, e) and '"type_slug"' not in e for e in entries):
                    return True
    return False


def answers(line):
    """The answers of tools in one line of a conversation's record."""
    try:
        said = json.loads(line)["message"]["content"]
    except (ValueError, KeyError, TypeError):                         # a line of another kind, or one that is still being written
        return []
    return [x for x in said if isinstance(x, dict) and x.get("type") == "tool_result"] if isinstance(said, list) else []


def main():
    given = json.load(sys.stdin.buffer)
    try:
        call = Call(given["tool_name"].split("__")[-1], given.get("tool_input") or {}, pathlib.Path(given.get("cwd") or "."))
        out = faults(call, given.get("transcript_path"))
        theirs = later(call) if out else None
    except (Exception, SystemExit) as err:                            # a mistake in here must not keep anybody from publishing
        print(json.dumps({"systemMessage": f"event-modeling-workshop couldn't look at what is about to be published ({type(err).__name__}: {str(err)[:200]}). "
                                           "If it goes on an event model board, the board itself says when nobody has checked an outline."}))
        return
    if out:
        why = ["Not published: " + ("this plugin is older than the board." if theirs else "it would leave an event model board with something broken or unchecked."), *(f"- {what}" for what, _ in out), "",
               *uniq(how for _, how in out), *([] if theirs else ["", f"How an outline gets onto the board: {REFERENCE / 'MODEL.md'} -> Changing it."])]
        people = {"systemMessage": f"{behind(theirs)[0]}, so nothing was published. To update it: {update()}."} if theirs else {}      # Claude Code shows this to the user, and the reason to Claude
        print(json.dumps({**people, "hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": "\n".join(why)}}))


if __name__ == "__main__":
    main()
