#!/usr/bin/env python3
"""What the start page shows of a model, made from a real one: site/permits.md, the small model that comes into being there.
It writes into index.html the board (with the step in which each note comes), the text that draws itself, and what the plugin's own script answers when somebody asks about that model, each between two comments that name it. It also makes site/permits.html, the board as the plugin draws it.
Run: python3 scripts/start_page.py  (after a change of site/permits.md or of the board's page; tests/test_site.py says when it is due), and with --picture the one for link previews, too. Only that needs a browser (tests/test_page.py says how to get it)."""
import functools
import html
import http.server
import json
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import threading

ROOT = pathlib.Path(__file__).resolve().parent.parent
MODEL, OUTLINE, SITE = ROOT / "reference" / "model.py", ROOT / "site" / "permits.md", ROOT / "site"

# When a note comes: the steps of the making, as site/making.js counts them.
SAY, EVENTS, PLOT, SCREENS, COMMANDS, VIEWS, SYSTEMS, RULES = range(8)
RULE = "One request at a time"                                         # the one that the talk comes to

# "Residents can give a permit back", as event-model-edit would write it down, and where it goes.
GIVE_BACK = """### Give a permit back [planned]
- ? Is the space free at once, or at the end of the month?
- ? Does she get some of her money back?
- command Give permit back {permit: p-7}
  - screen My permit (Resident): answer [Give it back]
  - event Permit given back {permit: p-7}
- spec A resident gives her permit back
  - given Permit granted
  - when Give permit back
  - then Permit given back
- spec Only a permit that was granted can be given back
  - given Permit refused
  - when Give permit back
  - then refused: there is nothing to give back
"""


def script(*args, ok=True):
    done = subprocess.run([sys.executable, str(MODEL), *map(str, args)], capture_output=True, text=True)
    assert (done.returncode == 0) == ok, (args, done.stdout[-900:], done.stderr[-900:])
    return done.stdout + done.stderr


say = lambda t: html.escape(t, quote=False)
key = lambda *t: "b-" + "-".join(re.sub(r"[^a-z]+", "-", p.lower()).strip("-") for p in t)


def board():
    """The model as notes, each with its column, its lane and its step, and the arrows between them."""
    m = json.loads(script("json", OUTLINE))
    lanes = {**{r: 2 + i for i, r in enumerate(m["lanes"]["roles"])}, "asked": 2 + len(m["lanes"]["roles"])}
    for name in [*m["lanes"]["events"], *m["lanes"]["external"]]:
        lanes[name] = max(lanes.values()) + 1
    notes, arrows, first = [], [], {}
    for c, moment in enumerate(m["workflows"][0]["moments"], 1):
        ours = [e for e in moment.get("events", []) if e["lane"] in m["lanes"]["events"]]
        for e in moment.get("events", []):
            notes.append(dict(id=key(e["name"]), kind="event", text=e["name"], c=c, r=lanes[e["lane"]], step=EVENTS, away=e not in ours and e["lane"].split()[-1].capitalize()))
        what = moment.get("command") or moment.get("view")
        if not what:
            continue
        asked = "command" in moment
        notes.append(dict(id=key(what, "" if asked else "list").rstrip("-"), kind="command" if asked else "view", text=what, c=c, r=lanes["asked"], step=COMMANDS if asked else VIEWS))
        screen = moment.get("trigger" if asked else "reader")
        again = screen["screen"] in first                              # the same screen once more, with the button that is pressed now
        notes.append(dict(id=key(screen["screen"], *(screen["actions"][:1] if again else [])), kind="screen", text=screen["screen"], c=c, r=lanes[screen["role"]], step=COMMANDS if again else SCREENS, fields=screen.get("fields", []), actions=screen.get("actions", [])))
        first[screen["screen"]] = 1
        it, at = notes[-2]["id"], notes[-1]["id"]
        arrows += [(at, it), *((it, key(e["name"])) for e in ours)] if asked else [*((key(e), it) for e in moment["fed_by"]), (it, at)]
    return m, lanes, notes, arrows


def board_html():
    m, lanes, notes, arrows = board()
    when = {**{r: SCREENS for r in m["lanes"]["roles"]}, "asked": COMMANDS, **{e: PLOT for e in m["lanes"]["events"]}, **{e: SYSTEMS for e in m["lanes"]["external"]}}
    out = [f'<h3 class="title" id="b-title" data-from="{SAY}">{say(m["workflows"][0]["name"])}</h3><i class="time" data-from="{PLOT}" aria-hidden="true"></i>']
    tall = {m["lanes"]["roles"][0]: ("l-screens", "Screens"), "asked": ("l-asked", "Commands, views"), m["lanes"]["events"][0]: ("l-events", "Events")}      # upright, time runs down, and these three stand beside one another
    for name, r in lanes.items():
        cls, upright = tall.get(name, ("", ""))
        out.append(f'<div class="{f"lane {cls}".strip()}" style="--r:{r}" data-from="{when[name]}"' + (f' data-tall="{upright}"' if upright else "") + f'><b>{say("Commands and views" if name == "asked" else name)}</b></div>')
    out += [f'<div class="lane last" style="--r:{max(lanes.values()) + 1}" data-from="{RULES}"><b>Rules and questions</b></div>']
    for n in notes:
        inside = f'<b>{say(n["text"])}</b>' + "".join(f'<span data-f="{say(f)}">{say(f)}</span>' for f in n.get("fields", [])) + "".join(f"<em>{say(a)}</em>" for a in n.get("actions", []))
        inside += f'<small class="whose">{say(n["away"])}</small>' if n.get("away") else ""      # whose it is, where there is no lane to say it
        out.append(f'<div class="n {n["kind"]}" id="{n["id"]}" style="--c:{n["c"]};--r:{n["r"]}" data-from="{n["step"]}">{inside}</div>')
    rule = next(s for s in m["specs"] if s["title"] == RULE)
    lines = [("event", "Given " + g["name"]) for g in rule["given"]] + [("command", "When " + w["name"]) for w in rule["when"]] + [("", "Then refused: " + rule["refused"])]
    out.append(f'<div class="rule" id="b-rule" data-from="{RULES}"><b>{say(rule["title"])}</b>' + "".join(f'<u class="{k}">{say(t)}</u>' if k else f"<u>{say(t)}</u>" for k, t in lines) + "</div>")
    out.append(f'<div class="n ask" id="b-question" data-from="{RULES}">{say(m["findings"][0]["text"])}</div>')
    return f'<div class="board" role="group" aria-label="The board" data-wires="{html.escape(" ".join(f"{a}>{b}" for a, b in arrows))}">' + "\n      ".join(["", *out]) + "\n    </div>"


def opened():
    """The model in a folder of its own, as an edit has it."""
    d = pathlib.Path(tempfile.mkdtemp())
    script("page", d / "made", OUTLINE)
    script("open", d / "board", *sorted((d / "made").glob("*.md")), d / "made" / "index.html", "--version", "1798000000-abcd")
    return d / "board"


def given_back():
    """The model once somebody has said: residents can give a permit back."""
    d = opened()
    f = d / OUTLINE.name
    text = f.read_text(encoding="utf-8").rstrip("\n") + "\n\n" + GIVE_BACK
    f.write_text(text, encoding="utf-8")
    script("save", d, "--by", "event-model-edit")
    return d


def brief():
    """What Claude has to go by when somebody wants to build that."""
    return script("show", given_back(), "slice-give-a-permit-back").strip()


def refused():
    """What the script says when somebody takes Permit granted off, and nothing else."""
    d = opened()
    f = d / OUTLINE.name
    f.write_text(re.sub(r"(?m)^  - event Permit granted .*\n", "", f.read_text(encoding="utf-8")), encoding="utf-8")
    return script("save", d, "--by", "somebody", ok=False)


def start():
    """How the outline begins, without its example values and rules: that much can be taken in at a glance."""
    slices = re.split(r"(?m)^(?=### )", OUTLINE.read_text(encoding="utf-8"))[1:3]
    lines = [re.sub(r" \{.*?\}$", "", l) for s in slices for l in re.split(r"(?m)^- spec ", s)[0].rstrip().splitlines() + [""]]
    return "\n".join(lines).strip()


def filled(page):
    """index.html with today's board and today's answers in it."""
    for name, what in (("board", board_html()), ("text", say(start())), ("brief", say(brief()))):
        page, times = re.subn(rf"(<!--{name}-->|(?<=<textarea id=\"{name}\" spellcheck=\"false\" autocapitalize=\"off\" autocomplete=\"off\" autocorrect=\"off\" rows=\"12\">)).*?(<!--/{name}-->|(?=</textarea>))", lambda m: m[1] + what + m[2], page, flags=re.S)
        assert times == 1, (name, times)
    return page


# ---- the picture that a link shows -----------------------------------------------
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def served():
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(ROOT)))
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{s.server_port}/index.html"


def picture():
    sys.path.insert(0, str(ROOT / "tests"))
    import test_page as T
    with T.chrome().new_context(viewport={"width": 1500, "height": 788}, device_scale_factor=.8, color_scheme="light", reduced_motion="reduce") as window:      # 1200 × 630, as the ones who show it ask for
        p = window.new_page()
        p.goto(served())
        p.wait_for_function("document.documentElement.classList.contains('ready')")
        p.add_style_tag(content="nav,.bar .btn,#flag .do{display:none!important}")
        p.wait_for_timeout(300)
        p.screenshot(path=str(SITE / "preview.png"))
    print(f"site/preview.png: {(SITE / 'preview.png').stat().st_size // 1024} KB")


if __name__ == "__main__":
    page = filled((ROOT / "index.html").read_text(encoding="utf-8"))
    (ROOT / "index.html").write_text(page, encoding="utf-8")
    made = pathlib.Path(tempfile.mkdtemp()) / "permits.html"
    script("page", made, OUTLINE)
    shutil.copy(made, SITE / "permits.html")
    print(f"index.html: {len(page) // 1024} KB, site/permits.html: {made.stat().st_size // 1024} KB")
    if "--picture" in sys.argv:
        picture()
