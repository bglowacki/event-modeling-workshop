#!/usr/bin/env python3
"""Tests for hooks/before_publish.py: which publishes it stops, and that it leaves everybody else's alone. Run: python3 tests/test_publish.py  (or pytest tests/)."""
import json
import pathlib
import re
import shlex
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "hooks"), str(ROOT / "reference"), str(ROOT / "tests")]
import before_publish as B  # noqa: E402
import model as M  # noqa: E402
from careless_edits import edits  # noqa: E402
from made_up_board import OUTLINES  # noqa: E402
from test_gate import SAMPLE, SHOP, cli  # noqa: E402

SERVER = "mcp__claude-artifacts__"
PAGE = ("index.html", "page.css", "page.js")
BOARD, REPORT = "11111111-2222-4333-8444-555555555555", "99999999-2222-4333-8444-555555555555"


def fresh():
    """A folder of its own, with a name that a command line has to quote."""
    d = pathlib.Path(tempfile.mkdtemp()) / "Anna's boards"
    d.mkdir()
    return d


def board(files=SHOP):
    """A folder with a board's files as they lie on the artifact, and one with the outlines as they were."""
    d = fresh()
    (d / "was").mkdir()
    for name, text in files.items():
        (d / "was" / name).write_text(text)
    cli("page", d / "b", *(d / "was" / n for n in files))
    return d / "b", d / "was"


def ask(tool, given, transcript=None, cwd="/", people=None):
    """What Claude Code would get back: the reason why a call is stopped, or an empty text. It is run as hooks.json says. `people` takes what it shows to the user."""
    command = json.loads((ROOT / "hooks" / "hooks.json").read_text())["hooks"]["PreToolUse"][0]["hooks"][0]["command"].replace("python3", f'"{sys.executable}"', 1)
    call = {"session_id": "s", "transcript_path": str(transcript or "/nowhere.jsonl"), "cwd": str(cwd), "hook_event_name": "PreToolUse", "tool_name": tool, "tool_input": given}
    ran = subprocess.run(command, shell=True, input=json.dumps(call), capture_output=True, text=True, env={"CLAUDE_PLUGIN_ROOT": str(ROOT), "PATH": "/usr/bin:/bin"})
    assert ran.returncode == 0 and not ran.stderr, ran.stderr
    if not ran.stdout:
        return ""
    said, shown = json.loads(ran.stdout)["hookSpecificOutput"], json.loads(ran.stdout).get("systemMessage")
    assert said["hookEventName"] == "PreToolUse" and said["permissionDecision"] == "deny"
    assert ("this plugin is older than the board" in said["permissionDecisionReason"]) == bool(shown)      # that alone the user has to hear from the plugin itself
    if people is not None:
        people.append(shown)
    return said["permissionDecisionReason"]


def put(folder, *names, slug=BOARD, people=None, **more):
    """A publish through the artifacts connector."""
    return ask(SERVER + "publish_files", {**({"slug": slug, "base_version": "1-a"} if slug else {"title": "Event model: Shop"}), "files": [{"as": n, "path": str(folder / n)} for n in names], **more}, people=people)


def told(why):
    """The lines that say what is wrong."""
    return [l[2:] for l in why.splitlines() if l.startswith("- ")]


UNSAVED = "till.md isn't as its last save left it, so nothing has checked what changed since."


# ---- what has to get through ---------------------------------------------
def test_the_right_way_gets_through():
    b, was = board()
    assert put(b, *PAGE, "till.md", "books.md", slug=None) == ""       # a new board
    (b / "till.md").write_text((b / "till.md").read_text().replace("### Take the money [done]", "### Take the money [planned]"))
    cli("save", b / "till.md", "--was", was / "till.md")
    assert put(b, "till.md", "index.html") == "" == put(b, "till.md", "books.md", "index.html")
    assert put(b, *PAGE) == "" == put(b, *PAGE, "till.md")            # a newer page
    cli("page", was / "less", b / "till.md")
    assert put(was / "less", "index.html", remove=["books.md"]) == "" == put(was / "less", *PAGE, "till.md", mode="replace")
    cli("page", was / "one.html", b / "till.md", b / "books.md")
    one = {"as": "index.html", "path": str(was / "one.html")}
    assert ask(SERVER + "publish_files", {"title": "Event model: Shop", "files": [one]}) == "" == ask(SERVER + "publish_version", {"title": "Event model: Shop", "content": (was / "one.html").read_text()})
    assert ask("Artifact", {"file_path": str(was / "one.html")}) == ""


def test_what_is_no_board_is_left_alone():
    d = fresh()
    (d / "index.html").write_text("<!DOCTYPE html><title>Event model: our plans</title><p>Not a board.</p>")
    (d / "notes.md").write_text("# Notes\n\n## Then\n\n- event sourcing\n- view the logs\n- command line\n")
    (d / "till.md").write_text(SHOP["till.md"])
    (d / "data.json").write_text("{}")
    for given in ({"slug": REPORT, "files": [{"as": n, "path": str(d / n)} for n in names]} for names in (["index.html"], ["index.html", "notes.md", "till.md"], ["notes.md"], ["data.json"], [])):
        assert ask(SERVER + "publish_files", given) == "" == ask(SERVER + "publish_files", {**given, "mode": "replace"}), given
    assert ask("Artifact", {"file_path": str(d / "index.html"), "files": {"till.md": str(d / "till.md")}, "edits": [{"old_text": "a", "new_text": "b"}]}) == ""
    assert ask("Artifact", {"file_path": str(d / "till.md")}) == ""   # an outline as a page of its own, on no board
    for action in ("list", "read", "status", "upload_asset"):
        assert ask("Artifact", {"action": action, "url": f"https://claude.ai/code/artifact/{BOARD}", "file_path": str(d / "till.md")}) == ""
    assert ask(SERVER + "publish_version", {"slug": REPORT, "content": (d / "index.html").read_text()}) == ""
    assert ask(SERVER + "edit_version", {"slug": REPORT, "edits": [{"old_text": "a", "new_text": "b"}]}) == ""
    assert ask("mcp__files__copy_file", {"source": "/a", "destination": "/b"}) == ""


def test_a_call_that_makes_no_sense_stops_nobody():
    b, _ = board()
    for tool, given in (("Artifact", {}), ("Artifact", {"file_path": "/nowhere/index.html"}), ("Artifact", {"file_path": str(b / "index.html"), "files": {"till.md": {"artifact": "https://claude.ai/artifact/x", "path": "till.md"}}}),
                        (SERVER + "publish_files", {}), (SERVER + "publish_files", {"slug": BOARD, "files": [{"as": "till.md", "path": str(b / "nowhere.md")}]}), (SERVER + "publish_version", {}), (SERVER + "copy_file", {})):
        assert ask(tool, given) == "", (tool, given)
    ran = subprocess.run([sys.executable, str(ROOT / "hooks" / "before_publish.py")], input=json.dumps({"tool_name": SERVER + "publish_files", "tool_input": {"files": "till.md"}}), capture_output=True, text=True)
    assert ran.returncode == 0 and "permissionDecision" not in ran.stdout and "couldn't look at what is about to be published" in json.loads(ran.stdout)["systemMessage"]


# ---- what doesn't --------------------------------------------------------
def test_an_outline_that_no_save_has_seen():
    """The answer says how to go on, and that works as it stands there."""
    b, was = board()
    (b / "till.md").write_text((b / "till.md").read_text().replace("### Take the money [done]", "### Take the money [planned]"))
    why = put(b, "till.md", "index.html")
    assert told(why) == [UNSAVED] == told(put(b, *PAGE, "till.md", "books.md", slug=None)) == told(put(b, "till.md"))
    command = re.search(r"Save it with `(.*?)`, and publish it and index.html in one call\.", why)[1].replace("<the outline as the board still has it>", shlex.quote(str(was / "till.md")))
    ran = subprocess.run(command.replace("python3", shlex.quote(sys.executable), 1), shell=True, capture_output=True, text=True)
    assert ran.returncode == 0 and "Take the money: done \u2192 planned" in ran.stdout, ran.stderr
    assert put(b, "till.md", "index.html") == ""
    (b / "till.md").write_text((b / "till.md").read_text().replace("[planned]", "[done]", 1))
    assert told(put(b, "till.md", "index.html")) == [UNSAVED]         # a word changed after the save is one too many
    page, place = re.search(r"How an outline gets onto the board: (.*) -> (.*)\.$", why).groups()
    assert f"\n## {place}\n" in pathlib.Path(page).read_text()


def test_every_careless_edit_past_the_save_is_stopped():
    n = 0
    for files in (SAMPLE, SHOP, {f"{k}.md": M.write(M.parse(t)) for k, t in OUTLINES.items()}):
        b, _ = board(files)
        for name, text in files.items():
            text = (b / name).read_text()
            call = B.Call("publish_files", {"slug": BOARD, "files": [{"as": x, "path": str(b / x)} for x in (name, "index.html")]}, pathlib.Path("/"))
            assert B.faults(call) == []
            for slip, to, new in edits(text):
                call.put[name] = (b / name, new)
                assert [what for what, _ in B.faults(call)] == [f"{name} isn't as its last save left it, so nothing has checked what changed since."], (name, slip, to)
                n += 1
    assert n > 1800


def test_a_big_board_is_looked_at_like_any_other():
    """Its overview leaves out steps in one domain, open points in another, names in a third. The trace of each save is there all the same."""
    text = SAMPLE["order.md"]
    for n, still in ((6, 6), (12, 4), (18, 0)):
        files = {f"d{i}.md": text.replace("# Order\n", f"# Domain {i}\n", 1) for i in range(n)}
        b, was = board(files)
        assert sum("\nOpen:\n" in p for p in M.cut(M.overview_beside(b / "x"))[2]) == still, n
        (b / "d1.md").write_text((b / "d1.md").read_text().replace("### Accept the order [done]", "### Accept the order [planned]"))
        assert told(put(b, "d1.md", "index.html")) == [UNSAVED.replace("till.md", "d1.md")]
        cli("save", b / "d1.md", "--was", was / "d1.md")
        assert put(b, "d1.md", "index.html") == "" == put(b, *PAGE, *files, slug=None)


def test_an_outline_and_its_overview_go_together():
    b, was = board()
    assert told(put(b, "till.md")) == ["index.html is missing. It holds what the save says of till.md, and without it the board would call the outline unchecked."]
    assert told(put(b, "index.html")) == ["index.html goes up alone. The save changed the outline too, and the board would call the old one unchecked."]
    alone = fresh()
    shutil.copy(b / "till.md", alone / "till.md")                     # got from the artifact without its index.html
    assert told(put(alone, "till.md")) == ["till.md is an event model's outline, and no index.html goes with it or lies beside it, so no save can have checked it."]
    (b / "new.md").write_text(SHOP["books.md"].replace("# Books", "# Archive"))
    why = put(b, "new.md", "index.html")
    assert told(why) == ["new.md is an outline that index.html doesn't tell of: no save has put it on the board."] and "--was <" not in why and f"save {shlex.quote(str(b / 'new.md'))}`" in why
    cli("save", b / "new.md")
    assert put(b, "new.md", "index.html") == ""
    given = {"slug": BOARD, "files": [{"as": "1f3a-till.md", "path": str(b / "till.md")}, {"as": "index.html", "path": str(b / "index.html")}]}      # a tool may name its copies differently
    assert told(ask(SERVER + "publish_files", given)) == ["1f3a-till.md would be a second file for a domain that the board keeps in till.md."]


def test_a_board_from_before_there_were_fingerprints():
    """The first save gives one to its own outline. The others have none yet, and nobody can say of them that they were checked."""
    b, was = board()
    (b / "index.html").write_text(re.sub(r"^- fingerprint: .*\n", "", (b / "index.html").read_text(), flags=re.M))
    assert told(put(b, "till.md", "index.html")) == ["index.html has no fingerprint of till.md. Since 0.48 every save leaves one, so none has looked at this outline."]
    (b / "till.md").write_text((b / "till.md").read_text().replace("### Take the money [done]", "### Take the money [planned]"))
    cli("save", b / "till.md", "--was", was / "till.md")
    assert put(b, "till.md", "index.html") == "" and "leave it out" in put(b, "till.md", "books.md", "index.html")


LATER = f"{M.OURS[0]}.{M.OURS[1] + 1}"
OLDER = f"'Event model: Shop' was written by event-modeling-workshop {LATER}, and this plugin is {M.VERSION}, an older one"


def by_a_later_version(folder):
    """This board as the next version of the plugin would have left it, as far as this one can tell."""
    page = folder / "index.html"
    text = page.read_text()
    page.write_text(text.replace(f"event-modeling-workshop {M.VERSION}", f"event-modeling-workshop {LATER}.0"))
    assert page.read_text().count(f"event-modeling-workshop {LATER}.0") == 2
    return folder


def test_an_older_plugin_keeps_off_a_newer_board():
    """Whoever works around the script's stop and changes the outline by hand comes by here. Until 0.68 such a board wasn't looked at."""
    b = by_a_later_version(board()[0])
    was, page = (b / "till.md").read_text(), (b / "index.html").read_text()
    (b / "till.md").write_text(was.replace("### Take the money [done]", "### Take the money [planned]"))
    people = []
    for why in (put(b, "till.md", "index.html", people=people), put(b, "till.md", people=people), put(b, *PAGE, "till.md", "books.md", people=people)):
        assert why.startswith(f"Not published: this plugin is older than the board.\n- {UNSAVED}\n\n{OLDER}. Tell the user that it needs an update: "), why
        assert "Save it with" not in why and "How an outline gets onto" not in why and "leave the board as it is, and don't look for another way in (PAGE.md -> An older plugin)." in why
    assert len(people) == 3 and len(set(people)) == 1 and people[0].startswith(f"{OLDER}, so nothing was published. To update it: ") and "`/plugin marketplace update event-modeling-workshop`" in people[0], people
    assert put(b, "index.html", remove=["books.md"]).startswith("Not published: this plugin is older")      # whatever else would break there
    one = ask(SERVER + "publish_version", {"slug": BOARD, "content": page})
    assert OLDER in one and told(one) == ["This sends the board's page as text, without the outline it was saved with."]
    (b / "index.html").write_text(page.replace("fingerprint: ", "seal: "))      # it may leave other traces of a save, which this one doesn't know: then it can't tell
    (b / "till.md").write_text(was)
    assert OLDER in put(b, "till.md", "index.html") and OLDER in put(b, "till.md")


def test_a_save_of_a_newer_version_goes_through():
    """Two copies of the plugin may be at hand, and the hook of the older one looks at what the newer one saved."""
    b = by_a_later_version(board()[0])
    assert put(b, "till.md", "index.html") == "" == put(b, "till.md", "books.md", "index.html")
    assert put(b, *PAGE) == "" == put(b, *PAGE, "till.md", "books.md", slug=None)


def test_an_outline_that_a_newer_version_saved_tells_it_too():
    b, _ = board()
    f = b / "till.md"
    f.write_text(f.read_text().rstrip("\n") + f"\n\n# Log\n- 2026-12-26 19:08 event-model-edit v{LATER}: ~ slice Take the money: planned \u2192 done\n")
    people = []
    assert "'Till' was written by" in put(b, "till.md", "index.html", people=people) and people[0].startswith(f"'Till' was written by event-modeling-workshop {LATER}, ")


def test_nothing_the_board_needs_goes_missing():
    b, was = board()
    assert told(put(b, "till.md", "index.html", slug=None)) == ["This makes a new artifact without page.css, page.js, books.md."]      # the slug was forgotten, or half the files
    assert told(put(b, "till.md", "index.html", mode="replace")) == ["With the mode `replace`, page.css, page.js, books.md would be gone from the board."]
    assert told(put(b, "index.html", "page.css")) == ["page.js is missing: a page has two files that draw it, and both belong to its index.html."]
    assert told(put(b, "index.html", remove=["books.md"])) == ["The overview in index.html still names books.md, which this takes off."]


def test_a_board_in_one_file():
    b, was = board()
    one = was / "one.html"
    cli("page", one, b / "till.md", b / "books.md")
    one.write_text(one.read_text().replace("- spec One sale\n", "- spec Two sales\n"))
    line = ["The outline of 'Till' in this board isn't as its last save left it, so nothing has checked what changed since."]
    assert told(ask("Artifact", {"file_path": str(one)})) == line == told(ask(SERVER + "publish_version", {"slug": BOARD, "content": one.read_text()}))
    cli("page", one, b / "till.md", b / "books.md")                   # the way on: from the board as it was
    cli("convert", one, "--out", was / "out")
    f = was / "out" / "till.md"
    f.write_text(f.read_text().replace("- spec One sale\n", "- spec Two sales\n"))
    assert "renamed spec One sale \u2192 Two sales" in cli("save", f, "--was", b / "till.md")
    cli("page", one, f, was / "out" / "books.md")
    assert ask("Artifact", {"file_path": str(one)}) == ""
    text = one.read_text()
    assert "is a whole board in one file" in cli("save", one, "--was", was / "till.md", ok=False) and "is a whole board in one file" in cli("rename", one, "Till", "Counter", ok=False) and one.read_text() == text


def test_a_page_sent_as_text():
    b, _ = board()
    assert told(ask(SERVER + "publish_version", {"slug": BOARD, "content": (b / "index.html").read_text()})) == ["This sends the board's page as text, without the outline it was saved with."]


# ---- Claude Code's own tool ----------------------------------------------
def test_the_artifact_tool():
    """It publishes a page by `file_path`, and the files beside it as {path there: path here}."""
    b, was = board()
    url = f"https://claude.ai/code/artifact/{BOARD}"
    good = {"file_path": str(b / "index.html"), "files": {"till.md": str(b / "till.md")}, "url": url}
    assert ask("Artifact", good) == "" == ask("Artifact", {**good, "action": "publish"})
    assert ask("Artifact", {"file_path": "index.html", "files": {"till.md": "till.md"}, "url": url}, cwd=b) == "" == ask("Artifact", {"file_path": "b/index.html", "files": {"till.md": "till.md"}, "root": "b"}, cwd=b.parent)
    assert ask("Artifact", {"file_path": str(b / "index.html"), "files": ["till.md", "books.md"], "root": str(b)}) == "" == ask("Artifact", {"file_path": str(b / "index.html"), "files": {"till.md": {"path": str(b / "till.md")}}})
    assert told(ask("Artifact", {"file_path": str(b / "index.html"), "url": url})) == ["index.html goes up alone. The save changed the outline too, and the board would call the old one unchecked."]
    assert told(ask("Artifact", {**good, "edits": [{"old_text": "Till", "new_text": "Counter"}]})) == ["The `edits` would change the board's page past the script that writes it."]
    shown = talk(json.dumps({"slug": BOARD, "title": "Event model: Shop", "url": url}))
    assert told(ask("Artifact", {"file_path": str(b / "till.md"), "url": url}, shown)) == ["This would put an outline in the place of the board's page."]
    assert ask("Artifact", {"file_path": str(b / "till.md"), "url": url}) == "" == ask("Artifact", {"file_path": str(b / "till.md")}, shown)      # as a page of its own it may be read anywhere
    assert told(ask("Artifact", {**good, "files": {"till.md": str(b / "till.md"), "books.md": None}})) == ["The overview in index.html still names books.md, which this takes off."]
    (b / "till.md").write_text((b / "till.md").read_text().replace("### Take the money [done]", "### Take the money [planned]"))
    for call in (good, {"file_path": "index.html", "files": {"till.md": "till.md"}}, {"file_path": "index.html", "files": ["till.md"]}, {"file_path": "index.html", "files": [{"path": "till.md"}]}, {"file_path": "index.html", "files": {"till.md": {"path": "till.md", "type": "text/markdown"}}}):
        assert told(ask("Artifact", call, cwd=b)) == [UNSAVED], call


# ---- changed on the artifact itself --------------------------------------
def talk(*turns):
    """The record of a conversation, as Claude Code keeps it: what the person wrote, then a line for each of these. A line is an answer of a tool, as one text or several, or a list of answers."""
    f, answer = fresh() / "talk.jsonl", lambda a: {"type": "tool_result", "tool_use_id": "t", "content": [{"type": "text", "text": x} for x in ([a] if isinstance(a, str) else a)]}
    said = [f"Look at {BOARD}. " + json.dumps({"slug": BOARD, "title": "Event model: Shop"})] + [[*map(answer, turn if isinstance(turn, list) else [turn])] for turn in turns]
    f.write_text("".join(json.dumps({"type": "user", "message": {"role": "user", "content": c}}) + "\n" for c in said))
    return f


def test_an_edit_on_the_board_itself():
    """No file shows what it is about. That the artifact is a board, the conversation has shown: nobody can edit a text without having read it."""
    link, (b, _) = "https://claude.ai/artifact/AbCdEfGhIjKlMnOpQrStUv", board()
    entry = lambda slug, title, **more: json.dumps({"slug": slug, "title": title, **more}, separators=(",", ":"))
    edit = lambda slug=BOARD, **more: {"slug": slug, "base_version": "1-a", "edits": [{"old_text": "Order placed", "new_text": "Order taken"}], **more}
    seen = {"its title": talk(entry(BOARD, "Event model: Shop", url=link)),
            "a list": talk('{"artifacts":[' + entry(REPORT, "Status report") + "," + entry(BOARD, "Event model: Shop", url=link) + "]}"),
            "its head": talk(entry(BOARD, "<untrusted-document-ab12>Event model: Shop</untrusted-document-ab12>", total_lines=114)),
            "the demo's title": talk(entry(BOARD, "Demo: food delivery", url=link)),      # it isn't called as a project's board is (skills/demo/SKILL.md)
            "its files": talk(json.dumps({"files": [{"path": p, "size": 1} for p in ("till.md", *PAGE)], "slug": BOARD})),
            "its page's text": talk((json.dumps({"path": "index.html", "slug": BOARD}), "<untrusted-document-ab12>" + (b / "index.html").read_text()[:400])),
            "its outline": talk((json.dumps({"path": "till.md", "slug": BOARD}), "<untrusted-document-ab12>" + SHOP["till.md"] + "</untrusted-document-ab12>")),
            "two answers at once": talk([entry(REPORT, "Status report"), (json.dumps({"path": "till.md", "slug": BOARD}), SHOP["till.md"])])}
    for how, record in seen.items():
        why = ask(SERVER + "edit_version", edit(path="till.md"), record)
        assert told(why) == ["This changes till.md on the board itself, where nothing checks it."] and "model.py open DIR FILE... --version" in why.replace("'", "") and "save DIR" in why, how
        by_hand = told(ask(SERVER + "edit_version", edit(), record))    # many a page may be called so: whoever edits it has seen what it is
        assert by_hand == ([] if how in ("its title", "the demo's title", "a list", "its head") else ["This changes the board's page by hand. `model.py save` writes what agents read there and `model.py page` all the rest, so the next one would undo it."]), how
        assert told(ask(SERVER + "publish_files", {"slug": BOARD, "files": [], "remove": ["till.md"]}, record)) == ["This takes till.md off the board and leaves its index.html, which goes on naming what is gone."]
        assert told(ask(SERVER + "copy_file", {"slug": BOARD, "from_slug": REPORT, "from_path": "a.md", "as": "till.md"}, record)) == ["This changes till.md on the board itself, where nothing checks it."]
        for other in (edit(REPORT), edit(REPORT, path="till.md"), edit(path="picture.svg")):
            assert ask(SERVER + "edit_version", other, record) == "", (how, other)
    assert told(ask(SERVER + "edit_version", edit(link, path="till.md"), seen["its title"])) == ["This changes till.md on the board itself, where nothing checks it."]
    whiteboard = talk('{"artifacts":[' + entry(BOARD, "Event model: Shop", type_slug="b4ef", type_title="Whiteboard") + "]}")
    for record in (talk(), whiteboard, talk(entry(BOARD, "Our plans")), talk(entry(BOARD, "Demo: our shop")), None):      # what people write proves nothing, and a Whiteboard has no outline to edit
        assert ask(SERVER + "edit_version", edit(path="till.md"), record) == ""


# ---- a folder that was opened for the edit -------------------------------
def test_files_go_over_the_version_they_came_with():
    """The version number is all that claude.ai compares. The newest one, with files from before, would wipe out what somebody else changed."""
    b, _ = board()
    d = fresh() / "mine"
    cli("open", d, *(b / n for n in ("index.html", "till.md", "books.md")), "--version", "1-a")
    text = (d / "till.md").read_text()
    (d / "till.md").write_text(text.replace("- ? Does a tip count?", "- ? Does a tip count? And who gets it?"))
    why = put(d, "index.html", "till.md")                             # not saved yet: the way to do that is the folder's
    assert told(why) == [UNSAVED] and f"save {shlex.quote(str(d))}`" in why and "--was" not in why
    cli("save", d)
    assert put(d, "index.html", "till.md") == "" == put(d, "index.html", "till.md", base_version="")
    why = put(d, "index.html", "till.md", base_version="2-b")
    assert told(why) == ["These files came with version 1-a of the board, and this would put them over 2-b. Whatever changed in between would be gone."]
    assert f"open {shlex.quote(str(d))} --published 2-b`" in why and f"open {shlex.quote(str(d))} FILE... --version 2-b`" in why
    cli("open", d, "--published", "2-b")                              # a number that tells no time, so nobody can say that it is an older one
    assert put(d, "index.html", "till.md", base_version="2-b") == ""
    e = fresh() / "no version"                                        # nobody said which one it was
    cli("open", e, *(b / n for n in ("index.html", "till.md")))
    assert put(e, "index.html", "till.md", base_version="2-b") == ""


def test_an_edit_goes_up_whole():
    b, _ = board()
    d = fresh() / "mine"
    cli("open", d, *(b / n for n in ("index.html", "till.md", "books.md")), "--version", "1-a")
    for name in ("till.md", "books.md"):
        (d / name).write_text((d / name).read_text().replace("- people: ", "- people: Auditor, "))
    cli("save", d)
    assert told(put(d, "index.html", "till.md")) == ["The save changed books.md too, and this leaves it out: the board would call the old one unchecked."]
    assert put(d, "index.html", "till.md", "books.md") == ""
    assert told(put(d, "index.html")) == ["index.html goes up alone. The save changed the outline too, and the board would call the old one unchecked."]


# ---- how it is hooked up -------------------------------------------------
def test_it_is_asked_before_whatever_publishes():
    hooks = json.loads((ROOT / "hooks" / "hooks.json").read_text())["hooks"]
    assert list(hooks) == ["PreToolUse"] and len(hooks["PreToolUse"]) == 1
    asked = lambda tool: bool(re.search(hooks["PreToolUse"][0]["matcher"], tool))
    assert all(map(asked, ("Artifact", *(SERVER + t for t in ("publish_files", "publish_version", "edit_version", "copy_file")), "mcp__claude_ai_Artifacts__publish_files")))
    assert not any(map(asked, ("Bash", "Edit", "ArtifactComments", *(SERVER + t for t in ("read_file", "get_artifact", "list_files", "db_write", "publish_files_later")))))


def test_the_reviewer_can_only_read():
    """Its tools are named one by one, so that no tool it wasn't meant to have gets in, whatever a session offers."""
    claude = (ROOT / ".claude-plugin" / "agents" / "event-model-reviewer.md").read_text().split("---")[1]
    assert set(re.search(r"^tools: (.*)$", claude, re.M)[1].split(", ")) == {"Read", "Grep", "Glob", "Bash", "PowerShell"} and "disallowedTools" not in claude
    assert json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text())["agents"] == ["./.claude-plugin/agents/event-model-reviewer.md"]
    agy = (ROOT / "agents" / "event-model-reviewer.md").read_text().split("---")[1]
    tools = set(re.findall(r"^  - (\S+)$", agy.split("\ntools:\n", 1)[1], re.M))
    assert tools == {"read_file", "run_command"} and "inheritMcp: false" in agy


if __name__ == "__main__":
    failed = 0
    for name, test in sorted(globals().items()):
        if name.startswith("test_"):
            try:
                test()
                print("ok  ", name)
            except AssertionError as err:
                failed += 1
                print("FAIL", name, "\n    ", str(err)[:1500])
    sys.exit(1 if failed else 0)
