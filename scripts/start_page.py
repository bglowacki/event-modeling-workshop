#!/usr/bin/env python3
"""What the start page shows of a board, taken from the real one: the three timelines and the Landscape of the example, as today's page draws them, and what the script answers when somebody wants to build a step.
It writes site/board.js, and into index.html the still pictures and that answer (between <!--still …--> and <!--brief-->). Nothing of it is placed or written by hand.
Run: python3 scripts/start_page.py  (after a change of the example or of how the page draws; tests/test_site.py says when it is due), and with --pictures the road without its movement and the picture for link previews, too.
It needs what tests/test_page.py needs."""
import functools
import html
import http.server
import json
import pathlib
import re
import sys
import threading

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tests"))
import test_demo as D  # noqa: E402
import test_page as T  # noqa: E402

READ = """() => {
  const B = document.querySelector('#board'), o = B.getBoundingClientRect(), k = o.width / B.offsetWidth, round = v => Math.round(v * 10) / 10;
  const at = q => [round((q.left - o.left) / k), round((q.top - o.top) / k), round(q.width / k), round(q.height / k)];
  const box = e => at(e.getBoundingClientRect()), css = e => getComputedStyle(e), clear = 'rgba(0, 0, 0, 0)';
  // each line of a text as it stands there: where it begins, its foot, its size and weight
  const lines = e => { const out = [], walk = document.createTreeWalker(e, NodeFilter.SHOW_TEXT), r = document.createRange();
    for (let n; (n = walk.nextNode());) { const s = css(n.parentElement), size = parseFloat(s.fontSize); let line = null;
      if (s.visibility === 'hidden' || !n.data.trim()) continue;
      for (let i = 0; i < n.data.length; i++) { r.setStart(n, i); r.setEnd(n, i + 1); const q = r.getClientRects()[0]; if (!q || !q.width) continue;
        const [x, y, , h] = at(q), foot = round(y + h / 2 + size * .4); if (!line || Math.abs(line[1] - foot) > 3) out.push(line = [x, foot, size, +s.fontWeight, '']); if (!line[4].trim()) line[0] = x; line[4] += n.data[i]; } }
    return out.filter(l => l[4].trim()); };
  const kinds = ['event', 'command', 'view', 'screen', 'processor', 'caller', 'question', 'problem', 'assumption', 'accepted'];
  const strips = e => [...e.querySelectorAll('*')].filter(x => css(x).backgroundColor !== clear).map(x => [...box(x), css(x).backgroundColor, parseFloat(css(x).borderRadius) || 0]);
  return { size: [B.offsetWidth, B.offsetHeight],
    bands: [...B.querySelectorAll('.band')].map(e => box(e)), lanes: [...B.querySelectorAll('.lane')].flatMap(lines),
    slices: [...document.querySelectorAll('#ruler .slice')].map(e => ({ at: box(e), text: lines(e) })),
    cards: [...B.querySelectorAll('.card')].map(e => ({ at: box(e), kind: kinds.find(c => e.classList.contains(c)), ghost: e.classList.contains('ghost'), mark: e.dataset.mark || '', open: e.dataset.open || '', parts: strips(e), text: lines(e) })),
    specs: [...B.querySelectorAll('.spec')].map(e => ({ at: box(e), parts: strips(e), text: lines(e) })),
    arrows: [...document.querySelectorAll('#base > path')].map(e => [e.getAttribute('d'), e.getAttribute('class')?.trim() || '']) };
}"""
LAND = """() => {
  const B = document.querySelector('#board'), o = B.getBoundingClientRect(), k = o.width / B.offsetWidth, round = v => Math.round(v * 10) / 10;
  const at = q => [round((q.left - o.left) / k), round((q.top - o.top) / k), round(q.width / k), round(q.height / k)], box = e => at(e.getBoundingClientRect()), css = e => getComputedStyle(e);
  const text = e => { const r = document.createRange(), n = [...e.childNodes].find(n => n.nodeType === 3 && n.data.trim()); r.selectNodeContents(n); const [x, y, w, h] = at(r.getBoundingClientRect()), size = parseFloat(css(e).fontSize); return [x, round(y + h / 2 + size * .4), size, +css(e).fontWeight, n.data.trim()]; };
  return { boxes: [...B.querySelectorAll('.box')].map(b => ({ at: box(b), name: text(b.querySelector('button')), lines: [...b.querySelectorAll('small')].map(e => [...text(e), e.classList.contains('late')]), flags: [...b.querySelectorAll('em')].map(e => [box(e), text(e)]), who: [...b.querySelectorAll('.who')].map(e => [box(e), text(e), e.classList.contains('late')]) })),
    arrows: [...B.querySelectorAll('path')].filter(p => p.getAttribute('marker-end')).map(p => [p.getAttribute('d'), p.getAttribute('class')]),
    counts: [...B.querySelectorAll('.sum')].map(e => [box(e), text(e.querySelector('span')), e.classList.contains('call') ? 'command' : 'event', e.querySelector('i') ? box(e.querySelector('i')) : null]) };
}"""


def read():
    """The example as the page draws it today, light and at rest."""
    out = {}
    for domain in ("order", "restaurant", "courier"):
        with T.page("example", (1920, 1080), f"#{domain}") as p:
            p.evaluate("t.still()")
            out[domain] = p.evaluate(READ)
    with T.page("example", (1440, 900)) as p:
        p.evaluate("t.still()")
        out["land"] = p.evaluate(LAND)
    return out


COLOURS = {"255, 169, 77": "event", "116, 192, 252": "command", "140, 233, 154": "view", "153, 233, 242": "action", "255, 224, 102": "question", "247, 131, 172": "problem", "255, 255, 255": "ui", "194, 18, 26": "bad"}
short = lambda v: int(v) if float(v).is_integer() else v


def joined(lines, x, y):
    """The pieces of a name that stand behind one another are one text again, placed from the card's corner."""
    out = []
    for at, foot, size, weight, words in lines:
        last = out[-1] if out else None
        if last and [last[1], last[2], last[3]] == [round(foot - y, 1), size, weight]:
            last[4] += words
        else:
            out.append([round(at - x, 1), round(foot - y, 1), size, weight, words])
    return [[*map(short, l[:4]), l[4].strip()] for l in out]


def parts(strips, x, y):
    return [[*(short(round(v - o, 1)) for v, o in zip(p[:4], (x, y, 0, 0))), COLOURS[p[4].split("(")[1].split(")")[0]], short(p[5])] for p in strips]


def packed(got):
    """The same, as short as it can be said. Of Restaurant and Courier one never sees a word on the way, so theirs are left out."""
    out = {}
    for domain in ("order", "restaurant", "courier"):
        d, near = got[domain], domain == "order"
        out[domain] = {
            "size": d["size"], "bands": [[short(b[1]), short(b[3])] for b in (b for b in d["bands"])],
            "names": [[*map(short, l[:2]), l[4]] for l in d["lanes"]] if near else [],
            "slices": [[short(s["at"][0]), short(s["at"][2]), *(l[4] for l in s["text"])] for s in d["slices"]] if near else [],
            "cards": [[*map(short, c["at"]), c["kind"], int(c["ghost"]), joined(c["text"], *c["at"][:2]) if near else [], parts(c["parts"], *c["at"][:2]) if near else []] for c in d["cards"]],
            "sheets": [[*map(short, s["at"]), joined(s["text"], *s["at"][:2]) if near else [], parts(s["parts"], *s["at"][:2])] for s in d["specs"]],
            "arrows": [a for a, _ in d["arrows"]]}
    out["land"] = got["land"]
    return out


def written(board):
    """As JavaScript, with a line for each card, so that a change can be read."""
    say = lambda v: json.dumps(v, ensure_ascii=False, separators=(",", ":"))
    lines = ["/* The example's board as its page draws it: written by scripts/start_page.py, which reads it off the real one. Don't edit it: run the script again. */", "const BOARD = {"]
    for name, d in board.items():
        lines.append(f"  {name}: {{")
        for key, value in d.items():
            many = isinstance(value, list) and value and isinstance(value[0], (list, dict)) and key not in ("bands",)
            lines.append(f"    {key}: " + ("[\n" + "".join(f"      {say(v)},\n" for v in value) + "    ]," if many else say(value) + ","))
        lines.append("  },")
    return "\n".join([*lines, "};", ""])


# ---- still pictures, for whoever wants less motion or has no script ----
n = lambda v: f"{v:.1f}".rstrip("0").rstrip(".")
look = lambda *kinds: " ".join(f"k-{k}" for k in " ".join(kinds).split())      # a class each, that needs to know nothing of what is around it: <use> copies the pieces without that
rect = lambda x, y, w, h, kind, r=6, more="": f'<rect x="{n(x)}" y="{n(y)}" width="{n(w)}" height="{n(h)}" rx="{n(r)}" class="{look(kind)}"{more}/>'
text = lambda x, y, size, weight, words, kind="": f'<text x="{n(x)}" y="{n(y)}" font-size="{n(size)}" font-weight="{weight}" class="{look("text", kind)}">{html.escape(words, quote=False)}</text>'
KIND = {"processor": "ui", "caller": "ui", "screen": "ui", "assumption": "question"}


def line(d, kind="line", head=9):
    """An arrow, and its head at the end."""
    at = [tuple(map(float, re.findall(r"-?[\d.]+", part))) for part in re.findall(r"[MLQHV][^MLQHV]+", d)]
    here, points = (0, 0), []
    for part, v in zip(re.findall(r"[MLQHV]", d), at):
        here = (v[0], here[1]) if part == "H" else (here[0], v[0]) if part == "V" else v[-2:]
        points.append(here)
    (x0, y0), (x, y) = points[-2:]
    dx, dy = (x > x0) - (x < x0), (y > y0) - (y < y0)
    if dx and dy:
        dx, dy = (dx, 0) if abs(x - x0) > abs(y - y0) else (0, dy)
    return f'<path d="{d}" class="{look("way", kind)}"/><path d="M{n(x + dx * 2)},{n(y + dy * 2)}l{n(-dx * head - dy * head * .42)},{n(-dy * head - dx * head * .42)}l{n(dy * head * .84)},{n(dx * head * .84)}z" class="{look("tip", kind)}"/>'


def note(c, words=True):
    x, y, w, h, kind, ghost, lines, strips = c
    out = rect(x, y, w, h, "ghost" if ghost else KIND.get(kind, kind) + (" edge" if KIND.get(kind) == "ui" else ""))
    return out + "".join(rect(x + a, y + b, c, d, k, r) for a, b, c, d, k, r in strips) + ("".join(text(x + a, y + b, s, z, t, "on") for a, b, s, z, t in lines) if words else "")


def svg(box, label, *parts):
    return f'<svg viewBox="{" ".join(map(n, box))}" role="img" aria-label="{html.escape(label)}">{"".join(parts)}</svg>'


def named(c):
    return "".join(words for *_, words in c[6]).replace(" ", "")


def stills(board):
    """The seven steps, each as the beginning of the timeline with what is on it by then, and the three systems. The pieces stand in the page once, and every picture uses them."""
    o, land, wide = board["order"], board["land"], 1230
    near = [(i, c) for i, c in enumerate(o["cards"]) if c[0] < wide]
    events = [(i, c) for i, c in enumerate(o["cards"]) if c[4] == "event"]
    ours, line_y = 700, 613.2
    group = lambda name, *parts: f'<g id="p-{name}">{"".join(parts)}</g>'
    # an arrow belongs to the later of the two notes that it connects
    order = {"screen": 0, "command": 1, "processor": 1, "view": 2}
    hit = lambda x, y: next((c for _, c in near if c[0] - 12 < x < c[0] + c[2] + 12 and c[1] - 12 < y < c[1] + c[3] + 12), None)
    ways = {"commands": [], "views": [], "systems": []}
    for d in o["arrows"]:
        at = [tuple(map(float, re.findall(r"-?[\d.]+", part))) for part in re.findall(r"[MLQHV][^MLQHV]+", d)]
        here = first = at[0]
        for part, v in zip(re.findall(r"[MLQHV]", d), at):
            here = (v[0], here[1]) if part == "H" else (here[0], v[0]) if part == "V" else v[-2:]
        two = hit(*first), hit(*here)
        if None not in two:
            far = any(c[4] == "event" and c[1] > ours for c in two)
            ways["systems" if far else "views" if any(c[4] == "view" for c in two) else "commands"].append(line(d, head=12))
    kinds = lambda *k: [note(c) for _, c in near if c[4] in k]
    outside = [(i, c) for i, c in near if c[4] == "event" and c[1] > ours]
    parts = svg((0, 0, 1, 1), "", *(f'<g id="e{n}">{note([0, 0, *c[2:]])}</g>' for n, (_, c) in enumerate(events)), group("lanes", *(rect(0, y, wide, h, "band", 0) for y, h in o["bands"][:7]), *(text(x - 7, y, 14, 500, w, "soft") for x, y, w in o["names"][:7])),
                group("floor", rect(0, 0, wide, 800, "band", 14)), group("time", f'<path d="M20,690H{wide - 24}" class="k-way k-ink"/><path d="M{wide - 6},690l-26,-12v24z" class="k-tip k-ink"/>'), group("ours", *(note(c) for _, c in near if c[4] == "event" and c[1] < ours)),
                group("line", *(note([c[0], line_y + 18.6 - c[3] / 2, *c[2:]]) for _, c in outside)), group("theirs", *(note(c) for _, c in outside)), group("screens", *kinds("screen")), group("commands", *kinds("command", "processor"), *ways["commands"]), group("views", *kinds("view"), *ways["views"]), group("ends", *ways["systems"]),
                group("rules", rect(0, 931.4, wide, 153.5, "band", 0), rect(0, 1090.9, wide, 294.9, "band", 0), *(note(c) for _, c in near if c[4] in ("problem", "question")), *(rect(x, y, w, h, "ground edge") + "".join(rect(x + a, y + b, c, d, k, r) for a, b, c, d, k, r in strips) + "".join(text(x + a, y + b, s, z, words, "on" if any(q < b < q + r + 2 for _, q, _, r, *_ in strips) else "") for a, b, s, z, words in lines) for x, y, w, h, lines, strips in o["sheets"] if x < wide))).replace('role="img" aria-label=""', 'class="away" aria-hidden="true"')
    use = lambda *names: "".join(f'<use href="#{name}"/>' for name in names)
    spot = [2, 9, 6, 12, 0, 7, 4, 10, 13, 1, 11, 5, 8, 3]
    heap = "".join(f'<use href="#e{n}" transform="translate({40 + s // 3 * 236 + s % 3 * 24} {90 + s % 3 * 190 + s // 3 % 2 * 54}) rotate({(n * 37) % 19 - 9})"/>' for n, s in enumerate(spot[:len(events)]))
    base, high = ["p-floor", "p-time", "p-ours", "p-line"], (0, 0, wide, 800)
    out = {"parts": parts, "events": svg((0, 0, wide, 660), "Fourteen orange notes, one for everything that can happen, lie about without an order.", use("p-floor"), heap),
           "plot": svg(high, "The orange notes stand in one line, from left to right.", use(*base)), "screens": svg(high, "Above them stand two white screens.", use(*base, "p-screens")),
           "commands": svg(high, "Blue notes lead from the screens to the orange notes.", use(*base, "p-screens", "p-commands")), "views": svg(high, "Green and grey notes lead from the orange notes back to the screens.", use(*base, "p-screens", "p-commands", "p-views")),
           "systems": svg(high, "Every system has a lane, and the notes that come from elsewhere have moved into theirs.", use("p-lanes", "p-ours", "p-theirs", "p-screens", "p-commands", "p-views", "p-ends")),
           "rules": svg((0, 0, wide, 1386), "Below, every step has its rules, and there are questions in yellow and pink.", use("p-lanes", "p-ours", "p-theirs", "p-screens", "p-commands", "p-views", "p-ends", "p-rules"))}
    boxes = land["boxes"]
    x0, y0 = min(b["at"][0] for b in boxes) - 4, min(b["at"][1] for b in boxes) - 4
    x1, y1 = max(b["at"][0] + b["at"][2] for b in boxes) + 4, max(b["at"][1] + b["at"][3] for b in boxes) + 4
    inside = []
    for b in boxes:
        inside += [rect(*b["at"], "band edge", 9), text(*b["name"]), *(text(*s[:5], "" if s[5] else "soft") for s in b["lines"])]
        inside += [rect(*r, "problem", 4) + text(*s, "on") for r, s in b["flags"]]
        inside += [rect(*r, "ground edge", 15, ' stroke-dasharray="4 3"' if late else "") + text(*s) + f'<circle cx="{n(r[0] + 16)}" cy="{n(r[1] + r[3] / 2 - 3.6)}" r="2.9" class="k-soft"/>' + rect(r[0] + 10, r[1] + r[3] / 2 + .6, 12, 5.6, "soft", 2.8) for r, s, late in b["who"]]
    sums = [rect(r[0] - 2.5, r[1] - 2.5, r[2] + 5, r[3] + 5, "ground", 17) + rect(*r, kind, 15) + text(*s, "on") + (rect(*mark, "bad", 9) + text(mark[0] + mark[2] / 2 - 1.8, mark[1] + mark[3] / 2 + 4.6, 13, 700, "!", "white") if mark else "") for r, s, kind, mark in land["counts"]]
    out["land"] = svg((x0, y0, x1 - x0, y1 - y0), "Three boxes, Courier, Restaurant and Order, with arrows between them. One arrow has a red mark.", *inside, *(line(d, "called" if kind == "call" else "sent", 8) for d, kind in land["arrows"]), *sums)
    return out


# ---- what Claude has to go by, when somebody wants to build the cancelling ----
ASKED = ["Should Restaurant be told, so that nobody prepares a cancelled order?", "The restaurant accepts at once: should customers have longer to cancel?"]      # what the demo left open when it was tried


def brief():
    """The demo's second and fifth request: the new step is brought onto the example, and the script is asked for it."""
    was, before = D.CANCEL, re.search(r"^- \? .+\n", D.CANCEL, re.M)[0]
    D.CANCEL = was.replace(before, "".join(f"- ? {q}\n" for q in ASKED))
    try:
        folder, _ = D.board()
        D.cancelled(folder)
        return D.script("show", folder / "board", "slice-cancel-the-order").strip()
    finally:
        D.CANCEL = was


def filled(page, board):
    """index.html with today's pictures and today's answer in it."""
    for name, picture in stills(board).items():
        page, times = re.subn(rf"(<!--still {name}-->).*?(<!--/still-->)", lambda m: m[1] + picture + m[2], page, flags=re.S)
        assert times == 1, name
    page, times = re.subn(r"(<!--brief-->).*?(<!--/brief-->)", lambda m: m[1] + html.escape(brief(), quote=False) + m[2], page, flags=re.S)
    assert times == 1
    return page


# ---- pictures that only a browser can take ----
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def served():
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(ROOT)))
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{s.server_port}/index.html"


def pictures():
    import io
    from PIL import Image
    where, site = served(), ROOT / "site"
    for mode in ("light", "dark"):
        with T.chrome().new_context(viewport={"width": 1600, "height": 958}, color_scheme=mode) as window:
            p = window.new_page()
            p.goto(where)
            p.wait_for_function("document.documentElement.classList.contains('drawn')")
            p.add_style_tag(content=".bar,.guide,.ticks,.stop,.stop *{visibility:hidden!important}")
            p.evaluate("Making.draw(Making.START.check + Making.BEATS.check * .36)")
            Image.open(io.BytesIO(p.screenshot(clip={"x": 0, "y": 58, "width": 1600, "height": 900}))).convert("RGB").save(site / f"road-{mode}.webp", quality=82, method=6)
        with T.chrome().new_context(viewport={"width": 1440, "height": 900}, color_scheme=mode) as window:      # the first screen's right half
            p = window.new_page()
            p.goto(where)
            p.wait_for_function("document.documentElement.classList.contains('drawn')")
            p.add_style_tag(content=".bar,.guide,.ticks,#flag,.stop,.stop *{visibility:hidden!important}")
            p.evaluate("Making.draw(0, Making.born + 47000)")
            Image.open(io.BytesIO(p.screenshot(clip={"x": 680, "y": 58, "width": 760, "height": 842}))).convert("RGB").save(site / f"swirl-{mode}.webp", quality=82, method=6)
    with T.chrome().new_context(viewport={"width": 1200, "height": 630}, color_scheme="light") as window:
        p = window.new_page()
        p.goto(where)
        p.wait_for_function("document.documentElement.classList.contains('drawn')")
        p.add_style_tag(content="nav,.bar .btn,#count,.guide,.do{display:none!important}#flag{padding-bottom:40px!important}#flag>div{max-width:620px!important}#flag h1{font-size:92px!important}#flag .lead{font-size:26px!important}")
        p.evaluate("Making.draw(0, Making.born + 47000)")
        p.screenshot(path=str(site / "preview.png"))
    for f in ("road-light.webp", "road-dark.webp", "swirl-light.webp", "swirl-dark.webp", "preview.png"):
        print(f"site/{f}: {(site / f).stat().st_size // 1024} KB")


if __name__ == "__main__":
    board = packed(read())
    script = written(board)
    (ROOT / "site" / "board.js").write_text(script, encoding="utf-8")
    page = filled((ROOT / "index.html").read_text(encoding="utf-8"), board)
    (ROOT / "index.html").write_text(page, encoding="utf-8")
    print(f"site/board.js: {len(script) // 1024} KB, index.html: {len(page) // 1024} KB")
    if "--pictures" in sys.argv:
        pictures()
