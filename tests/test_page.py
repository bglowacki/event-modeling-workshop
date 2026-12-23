#!/usr/bin/env python3
"""Tests of the page in a browser: nothing is cut off, every row of the Contents leads to its card, and no number in LIMITS gets worse. Run: python3 tests/test_page.py  (or pytest tests/).

They open the example and the made-up shop, walk through every domain of both, and print the numbers as a table. They need Playwright, and its Chromium or another Chrome that CHROME names:

    pip install playwright==1.65.3 && playwright install chromium

The page's typefaces come from Google Fonts. Where that can't be reached, FONTS names a folder with npm's copies, which are the same every time:

    npm install --prefix fonts @fontsource/barlow@5.3.1 @fontsource/barlow-semi-condensed@5.3.1
    FONTS=fonts/node_modules/@fontsource python3 tests/test_page.py

The limits were measured with these versions, and .github/workflows/test.yml has the same. With others, some numbers can differ a little.
"""
import atexit
import contextlib
import functools
import http.server
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import urllib.parse

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright = None

ROOT = pathlib.Path(__file__).resolve().parent.parent
FONTS = os.environ.get("FONTS") and pathlib.Path(os.environ["FONTS"]).resolve()
SIZES = ((1440, 900), (1920, 1080))

# What is to get better on the page, as it is today. Today's numbers are limits: a change may make them better, never worse. Whoever makes one better puts the new number here, up to its goal.
# "none" and "at most" want a number down, "all" and "at least" want it up. Where it depends on the window, there is a limit for each.
# The steps: 3 names that stay in view, 4 say to people what agents are told, 5 an overview of one timeline, 6 more room for the board, 7 contrast, marks and keyboard, 8 type and wording.
LIMITS = {  # what: (step, the limit at 1440 × 900, the one at 1920 × 1080, goal)
    "Timelines that open on one picked card or spec, with the rest faded": (3, 13, 13, "none"),
    "Timelines that open with no workflow or slice name in view": (3, 5, 3, "none"),
    "Steps of OrderPreparedEvent's journey with no such name in view": (3, 12, 5, "none"),
    "Timelines after whose Fit another opens smaller, at once or on the next visit": (3, 10, 9, "none"),
    "Open points that the example's Landscape counts": (4, 2, None, "all"),
    "Slices with something open whose panel says so": (4, 0, None, "all"),
    "Events whose panel says who stores and who reads them": (4, 0, None, "all"),
    "Boxes of the shop that say how many slices aren't built": (4, 0, None, "all"),
    "Slices, workflows, fields and other domains' cards that the search on Order finds": (4, 14, None, "all"),
    "Steps of RestaurantOrderPreparedEvent's journey with the title or the buttons out of view": (4, 13, 12, "none"),
    "Timelines with card titles under 8 px after Fit": (5, 9, 8, "none"),
    "The smallest card title after Fit": (5, 3.2, 3.8, "at least 11 px"),
    "Timelines with any text under 11 px after Fit": (5, 10, 9, "none"),
    "Timelines that Fit can't fit into the window": (5, 1, 0, "none"),
    "The board's share of the window's width, with the Contents and the panel open": (6, 54, 65, "at least 70%"),
    "The smallest text on the shop's Landscape": (6, 8.2, 13, "at least 11 px"),
    "The same once its panel is closed": (6, 8.2, 13, "at least 11 px"),
    "Contrast of the timeline's arrows, in light": (7, 2.0, None, "at least 3:1"),
    "Contrast of the timeline's arrows, in dark": (7, 2.7, None, "at least 3:1"),
    "Contrast of slice names while a card is lit, in light": (7, 2.2, None, "at least 4.5:1"),
    "Contrast of slice names while a card is lit, in dark": (7, 3.1, None, "at least 4.5:1"),
    "Contrast of the names of cards that fade, in light": (7, 1.2, None, "at least 3:1"),
    "Contrast of the names of cards that fade, in dark": (7, 1.3, None, "at least 3:1"),
    "Stops by Tab before the first box of the Landscape": (7, 48, None, "at most 10"),
    "Stops by Tab before the first card of Order": (7, 65, None, "at most 10"),
    "Places on Order's board where the focus can't be seen while a card is lit": (7, 46, None, "none"),
    "Steps that Enter alone walks from Next step": (7, 1, None, "all"),
    "Type sizes in the stylesheet": (8, 11, None, "at most 6"),
    "Corner radii in the stylesheet": (8, 10, None, "at most 4"),
}

# What the tests ask the page. When the page changes on purpose, some of it has to follow: it looks for the words "stored by" or "recorded by", "read by" or "nobody reads it", and "not built".
JS = r"""window.t = {
  state: () => eventModel.state(),
  async still() {                                                               // the page goes to a card in the next frame, and its names follow in the one after
    for (let n = 3; n--;) await new Promise(requestAnimationFrame);
    await Promise.allSettled(document.getAnimations().map(a => a.finished));
  },
  async lost() {                                                                // the typefaces it asks for that didn't come
    await Promise.allSettled([...document.fonts].map(f => f.load())); await document.fonts.ready; await t.still();
    const came = new Set([...document.fonts].filter(f => f.status === 'loaded').map(f => f.family.replace(/["']/g, '')));
    return new URL(document.querySelector('link[href*="fonts.googleapis.com"]').href).searchParams.getAll('family').map(f => f.split(':')[0]).filter(f => !came.has(f));
  },
  zoom: () => +document.querySelector('#board').style.transform.match(/scale\(([\d.]+)/)[1],
  stage: () => document.querySelector('#scroll').getBoundingClientRect(),
  within: (r, s) => r.left >= s.left - 1 && r.right <= s.right + 1 && r.top >= s.top - 1 && r.bottom <= s.bottom + 1,
  names() {                                                                     // workflow and slice names in view
    const s = t.stage(); return [...document.querySelectorAll('.chapter button,.slice')].filter(e => { const r = e.getBoundingClientRect(); return r.width && r.right > s.left + 4 && r.left < s.right - 4 && r.bottom > s.top + 4 && r.top < s.bottom - 4; }).length;
  },
  size: e => e.checkVisibility({ opacityProperty: true, visibilityProperty: true }) ? parseFloat(getComputedStyle(e).fontSize) * t.zoom() : 99,      // of its text, as drawn
  title: () => Math.min(...[...document.querySelectorAll('.card:not(.question,.problem,.assumption,.accepted)')].map(t.size)),
  small() { const w = document.createTreeWalker(document.querySelector('#board'), NodeFilter.SHOW_TEXT); let least = 99; while (w.nextNode()) if (w.currentNode.textContent.trim()) least = Math.min(least, t.size(w.currentNode.parentElement)); return least; },
  fits: () => [...document.querySelectorAll('.card,.spec,.slice,.chapter button')].every(e => t.within(e.getBoundingClientRect(), t.stage())),
  cut() {                                                                       // what nobody can get to: it sticks out of something that hides the rest and doesn't scroll
    const kinds = new Map(), kind = e => { if (!kinds.has(e)) { const o = getComputedStyle(e).overflow; kinds.set(e, /auto|scroll/.test(o) ? 'scrolls' : /hidden|clip/.test(o) ? 'hides' : ''); } return kinds.get(e); };
    const out = new Set([...document.body.querySelectorAll('*')].filter(e => {
      const r = e.getBoundingClientRect(); if (!r.width || !r.height || e.closest('svg')) return false;
      let by = e.parentElement; while (by && !kind(by)) by = by.parentElement;
      return by && kind(by) === 'hides' && !t.within(r, by.getBoundingClientRect());
    }));
    return [...out].filter(e => !out.has(e.parentElement)).map(e => e.innerText.trim().replace(/\s+/g, ' ').slice(0, 40)).sort((a, b) => !a - !b).map(s => s ? `“${s}”` : 'something without a name');
  },
  async rows(tab) {                                                             // every row of a list, clicked as a reader does it: [how many, what is wrong]
    const { regions } = t.state(), row = at => document.querySelector(`#list [data-at="${at}"]`), wrong = [];
    document.querySelector(`#list [data-tab=${tab}]`).click();
    const all = [...document.querySelectorAll('#list [data-at]')].map(b => b.dataset.at);
    for (const at of all) {
      const [i, kind, k] = at.split('|'), { g, m } = regions[i], thing = kind === 'journey' ? eventModel.journeysOf(g)[k] : g[kind + 's'][k], name = thing.name ?? thing.title, b = row(at);
      const own = { journey: () => [thing.start], slice: () => thing.cards, chapter: () => g.cards.filter(n => n.chapter === name), spec: () => g.cards.filter(n => thing.names.has(n.name)) }[kind]();      // the cards it may lead to
      const why = [];
      for (let n = 2; !b.offsetHeight && n--;) b.closest('details').querySelector('summary').click();      // a long list is folded
      b.scrollIntoView({ block: 'center' });
      const p = b.getBoundingClientRect();
      if (document.elementFromPoint(p.x + p.width / 2, p.y + p.height / 2)?.closest('[data-at]') !== b) why.push('nobody can click it');
      else {
        if (!b.textContent.includes(name)) why.push(`the row says “${b.textContent}”`);
        b.click(); await t.still();
        const cur = document.querySelector('.card.cur'), cut = t.cut();
        if (!own.some(n => n.dom === cur)) why.push(cur ? `leads to “${cur.innerText}”` : 'leads to no card');
        else if (!t.within(cur.getBoundingClientRect(), t.stage())) why.push('its card is out of view');
        if (!row(at).hasAttribute('aria-current')) why.push('the row isn’t marked');
        if (cut.length) why.push(`${cut.length} things are cut off, such as ${cut[0]}`);
      }
      if (why.length) wrong.push(`${m.region}, ${kind} “${name}”: ${why.join(', ')}`);
    }
    return [all.length, wrong];
  },
  rgb(c) { const x = Object.assign(document.createElement('canvas'), { width: 1, height: 1 }).getContext('2d'); x.fillStyle = c; x.fillRect(0, 0, 1, 1); return [...x.getImageData(0, 0, 1, 1).data].slice(0, 3); },
  colour: (e, p = 'color') => t.rgb(getComputedStyle(e)[p]),
  over: (top, under, o) => top.map((v, i) => v * o + under[i] * (1 - o)),
  contrast(a, b) { const lum = c => { const [r, g, b] = c.map(v => (v /= 255) <= .04045 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4); return .2126 * r + .7152 * g + .0722 * b; }, [x, y] = [lum(a), lum(b)].sort((p, q) => q - p); return (x + .05) / (y + .05); },      // WCAG 2
  arrows() { const band = t.colour(document.querySelector('.band'), 'backgroundColor'); return Math.min(...[...document.querySelectorAll('#base > path')].map(e => t.contrast(t.colour(e, 'stroke'), band))); },
  faint() {                                                                     // the faintest slice name, and the faintest name of a card, while a card is lit
    const ground = t.colour(document.body, 'backgroundColor'), band = t.colour(document.querySelector('.band'), 'backgroundColor'), least = (q, f) => Math.min(...[...document.querySelectorAll(q)].map(e => f(e, +getComputedStyle(e).opacity)));
    return [least('.slice', (e, o) => t.contrast(t.over(t.colour(e), ground, o), ground)), least('.card', (e, o) => t.contrast(t.over(t.colour(e), band, o), t.over(t.colour(e, 'backgroundColor'), band, o)))];
  },
};"""


# ---- the browser and the boards ----------------------------------------------
def browser():
    if sync_playwright:
        return True
    print("     (no Playwright here: the page wasn't opened)")


@functools.lru_cache(maxsize=None)
def chrome():
    pw = sync_playwright().start()
    atexit.register(pw.stop)
    path = os.environ.get("CHROME")
    return pw.chromium.launch(executable_path=path) if path else pw.chromium.launch(channel="chromium")      # the whole browser, not the smaller one that Playwright takes by itself


@functools.lru_cache(maxsize=None)
def folder():
    """Both boards, drawn by the page as it is now: the example in one file, the shop with its outlines beside it."""
    d = pathlib.Path(tempfile.mkdtemp())
    atexit.register(shutil.rmtree, d, True)
    run = lambda *args: subprocess.run([sys.executable, *map(str, args)], check=True, stdout=subprocess.DEVNULL)
    (d / "example").mkdir()
    run(ROOT / "reference" / "model.py", "page", d / "example" / "index.html", *(ROOT / "examples" / "order-demo" / f"{n}.md" for n in ("order", "restaurant", "courier")))
    run(ROOT / "tests" / "made_up_board.py", d / "shop")
    return d


@functools.lru_cache(maxsize=None)
def address():
    quiet = type("Quiet", (http.server.SimpleHTTPRequestHandler,), {"log_message": lambda *args: None})
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(quiet, directory=str(folder())))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{server.server_port}"


def typefaces(route):
    """What Google Fonts would send, from npm's copies: a stylesheet with the families and weights that the page asks for, and the files it names."""
    url = urllib.parse.urlsplit(route.request.url)
    if url.path != "/css2":
        return route.fulfill(path=FONTS / url.path.lstrip("/"), headers={"Access-Control-Allow-Origin": "*"})
    css = ""
    for family in urllib.parse.parse_qs(url.query)["family"]:          # "Barlow Semi Condensed:wght@500;600;700"
        name, weights = family.split(":wght@")
        name = name.lower().replace(" ", "-")
        css += "".join((FONTS / name / f"{w}.css").read_text(encoding="utf-8").replace("./files/", f"/{name}/files/") for w in weights.split(";"))
    route.fulfill(content_type="text/css", body=css)


def drawn(p):
    p.wait_for_function("!!document.querySelector('#board')?.children.length")
    lost = p.evaluate("t.lost()")
    assert not lost, f"The page's typefaces didn't come: {', '.join(lost)}. Without them the numbers mean nothing. The top of tests/test_page.py says how to have them here"


@contextlib.contextmanager
def page(board, size=SIZES[0], link="", dark=False):
    """A board in a window of its own, as on a first visit."""
    window, errors = chrome().new_context(viewport={"width": size[0], "height": size[1]}, color_scheme="dark" if dark else "light", reduced_motion="reduce"), []
    try:
        if FONTS:
            window.route(re.compile(r"^https://fonts\.googleapis\.com/"), typefaces)
        window.add_init_script(JS)
        p = window.new_page()
        p.on("pageerror", lambda e: errors.append(str(e)))
        p.goto(f"{address()}/{board}/{link}")
        drawn(p)
        yield p
        assert not errors, f"an error on the page of the {board}: {errors[0]}"
    finally:
        window.close()


def enter(p, domain):
    """From the Landscape into a domain, as a reader goes: its box, then *Open timeline*."""
    p.evaluate("name => [...document.querySelectorAll('.box > button')].find(b => b.innerText.split('\\n')[0] === name).click()", domain)
    p.click("[data-do=open]")
    p.evaluate("t.still()")


# ---- what is measured --------------------------------------------------------
# Each number comes with how to say it. It is rounded as it is said, so what nobody would see is no change.
px = lambda v: (round(v, 1), f"{v:.1f} px")
percent = lambda v: (round(100 * v), f"{v:.0%}")
ratio = lambda v: (round(v, 1), f"{v:.1f}:1")
plain = lambda n: (n, str(n))


def of(n, total, more=""):
    assert total, "nothing was looked at"                               # or a mark that got another name would pass for a goal reached
    return n, f"{n} of {total}{more}"


@functools.lru_cache(maxsize=None)
def timelines(size):
    """Every domain, opened from the Landscape on a first visit, then fitted; and how another opens after that, at once and on the next visit."""
    seen = []
    for board in ("example", "shop"):
        with page(board, size) as p:
            domains = p.evaluate("t.state().regions.map(r => r.m.region)")
        for domain in domains:
            other = domains[0 if domain != domains[0] else 1]
            with page(board, size) as p:
                enter(p, domain)
                x = p.evaluate("({ picked: !!t.state().now?.shape, blank: !t.names(), first: t.zoom() })")
                x.update(domain=domain, cut={"as it opens from the Landscape": p.evaluate("t.cut()")})
                p.keyboard.press("Escape")
                p.click("#fit")
                p.evaluate("t.still()")
                x.update(p.evaluate("({ title: t.title(), least: t.small(), fits: t.fits() })"))
                x["cut"]["after Fit"] = p.evaluate("t.cut()")
                p.click("#up")
                x["cut"]["back on the Landscape"] = p.evaluate("t.cut()")
                enter(p, other)
                x["after"] = p.evaluate("t.zoom()")
                p.goto(f"{address()}/{board}/")
                drawn(p)
                enter(p, other)
                x["after"] = min(x["after"], p.evaluate("t.zoom()"))
            seen.append(x)
    return seen


@functools.lru_cache(maxsize=None)
def by_window(size):
    """The numbers that depend on the window."""
    n, seen = {}, timelines(size)
    small, tight = [x["after"] for x in seen if x["after"] < x["first"] - .01], [x["domain"] for x in seen if not x["fits"]]
    count = lambda fits, more="": of(sum(map(bool, map(fits, seen))), len(seen), more)
    n["Timelines that open on one picked card or spec, with the rest faded"] = count(lambda x: x["picked"])
    n["Timelines that open with no workflow or slice name in view"] = count(lambda x: x["blank"])
    n["Timelines after whose Fit another opens smaller, at once or on the next visit"] = of(len(small), len(seen), f", down to {min(small):.0%}" if small else "")
    n["Timelines with card titles under 8 px after Fit"] = count(lambda x: x["title"] < 8)
    n["The smallest card title after Fit"] = px(min(x["title"] for x in seen))
    n["Timelines with any text under 11 px after Fit"] = count(lambda x: x["least"] < 11)
    n["Timelines that Fit can't fit into the window"] = of(len(tight), len(seen), f" ({', '.join(tight)})" if tight else "")

    with page("example", size, "#order--event-orderpreparedevent") as p:
        while p.evaluate("t.state().now.i"):
            p.keyboard.press("ArrowLeft")
        steps, lost = p.evaluate("t.state().now.shape.steps.length"), 0
        for _ in range(steps):
            p.evaluate("t.still()")
            lost += not p.evaluate("t.names()")
            p.keyboard.press("ArrowRight")
        n["Steps of OrderPreparedEvent's journey with no such name in view"] = of(lost, steps)
    with page("example", size, "#restaurant--event-restaurantorderpreparedevent") as p:
        n["The board's share of the window's width, with the Contents and the panel open"] = percent(p.evaluate("t.stage().width / innerWidth"))
        steps, lost = p.evaluate("t.state().now.shape.steps.length"), 0
        while p.evaluate("t.state().now.i + 1") < steps:
            p.keyboard.press("ArrowRight")
            p.evaluate("t.still()")
            lost += not p.evaluate("['h2', '[data-do=next]'].every(q => t.within(document.querySelector('#panel ' + q).getBoundingClientRect(), document.querySelector('#panel').getBoundingClientRect()))")
        n["Steps of RestaurantOrderPreparedEvent's journey with the title or the buttons out of view"] = of(lost, steps)
    with page("shop", size) as p:
        n["The smallest text on the shop's Landscape"] = px(p.evaluate("t.small()"))
        p.click("#panel [data-do=close]")
        p.evaluate("t.still()")
        n["The same once its panel is closed"] = px(p.evaluate("t.small()"))
    return n


@functools.lru_cache(maxsize=None)
def anywhere():
    """The numbers that are the same in every window."""
    n = {}
    with page("example") as p:
        n["Open points that the example's Landscape counts"] = of(*p.evaluate("""() => { const { regions } = t.state();
          return [parseInt(document.querySelector('#points').innerText), regions.reduce((n, r) => n + r.T.gaps.length + r.g.broken.length + [...r.g.cards, ...r.g.wide].filter(c => ['question', 'problem'].includes(c.kind)).length, eventModel.looseEnds(regions.map(r => r.e)).length)]; }"""))
        n["Slices with something open whose panel says so"] = of(*p.evaluate("""() => { let told = 0, all = 0;
          for (const b of document.querySelectorAll('#list [data-at*="|slice|"]')) { b.click(); const { g, now } = t.state(), open = g.cards.filter(q => ['problem', 'question'].includes(q.kind) && (now.shape.steps.includes(q.about) || q.of?.name === now.slice));
            if (open.length) { all++; told += open.every(q => document.querySelector('#panel').textContent.includes(q.name.slice(4, 34))); } } return [told, all]; }"""))
    with page("example", link="#order--event-orderpreparedevent") as p:
        n["Slices, workflows, fields and other domains' cards that the search on Order finds"] = of(*p.evaluate("""() => { const all = { slices: new Set(), workflows: new Set(), fields: new Set(), cards: new Set() }, find = document.querySelector('#find');
          for (const { m, g, T } of t.state().regions) { g.slices.forEach(s => all.slices.add(s.name)); g.chapters.forEach(c => all.workflows.add(c.name)); Object.values(T.F).forEach(f => [...f.keys()].forEach(k => all.fields.add(k))); if (m.region !== 'Order') g.cards.filter(c => c.lane !== 'Findings').forEach(c => all.cards.add(c.name)); }
          const names = Object.values(all).flatMap(s => [...s]); return [names.filter(q => { find.value = q; find.dispatchEvent(new Event('input')); return !!document.querySelector('#hits button:not(:disabled)'); }).length, names.length]; }"""))
        p.keyboard.press("Escape")
        events, told = p.evaluate("t.state().regions.flatMap((r, i) => r.g.cards.filter(c => c.kind === 'event' && !r.g.outside.has(c.lane)).map(c => [String(i), c.id]))"), 0
        for i, card in events:
            if p.input_value("#region") != i:
                p.select_option("#region", i)
            p.evaluate("id => document.getElementById(id).click()", card)
            told += p.evaluate("[/stored by|recorded by/i, /read by|nobody reads it/i].every(w => w.test(document.querySelector('#panel').innerText))")
        n["Events whose panel says who stores and who reads them"] = of(told, len(events))
    with page("shop") as p:
        n["Boxes of the shop that say how many slices aren't built"] = of(*p.evaluate(r"""() => { const says = name => [...document.querySelectorAll('.box')].find(b => b.innerText.split('\n')[0] === name).innerText;
          const ahead = t.state().regions.map(r => [r.m.region, new Set(r.g.slices.filter(s => s.status !== 'done').map(s => s.name)).size]).filter(([, n]) => n);
          return [ahead.filter(([name, n]) => RegExp(`\\b${n}\\b\\D*not built`).test(says(name))).length, ahead.length]; }"""))

    for dark, mode in ((False, "light"), (True, "dark")):
        with page("example", link="#order", dark=dark) as p:
            n[f"Contrast of the timeline's arrows, in {mode}"] = ratio(p.evaluate("t.arrows()"))
        with page("example", link="#order--event-orderplacedevent", dark=dark) as p:
            n[f"Contrast of slice names while a card is lit, in {mode}"], n[f"Contrast of the names of cards that fade, in {mode}"] = map(ratio, p.evaluate("t.faint()"))

    def stops(p, goal):
        """How often Tab has to be pressed to get there."""
        for k in range(200):
            if p.evaluate("q => !!document.activeElement.closest(q)", goal):
                return k
            p.keyboard.press("Tab")
        raise AssertionError(f"Tab doesn't come to {goal}")

    with page("example") as p:
        n["Stops by Tab before the first box of the Landscape"] = plain(stops(p, ".box") - 1)
        enter(p, "Order")
        p.keyboard.press("Escape")
        p.focus("#toc")                                                 # the first stop of all
        n["Stops by Tab before the first card of Order"] = plain(stops(p, ".card"))
    with page("example", link="#order--event-orderplacedevent") as p:
        p.keyboard.press("Shift")                                       # from the keyboard, so that the focus is drawn
        n["Places on Order's board where the focus can't be seen while a card is lit"] = of(*p.evaluate("""() => { const all = [...document.querySelectorAll('.chapter button,.slice,.card,.spec')];
          return [all.filter(e => { e.focus({ preventScroll: true }); const s = getComputedStyle(e); return s.outlineStyle !== 'solid' || parseFloat(s.outlineWidth) < 2 || s.opacity < .9; }).length, all.length]; }"""))
        p.focus("[data-do=next]")
        start, last = p.evaluate("[t.state().now.i, t.state().now.shape.steps.length - 1]")
        for _ in range(last - start):
            p.keyboard.press("Enter")
        n["Steps that Enter alone walks from Next step"] = of(p.evaluate("t.state().now.i") - start, last - start)

    css = (ROOT / "reference" / "page" / "page.css").read_text(encoding="utf-8")
    n["Type sizes in the stylesheet"] = plain(len(set(re.findall(r"(?:font-size:|font:(?:\d+ )?)([\d.]+)px", css))))
    n["Corner radii in the stylesheet"] = plain(len(set(re.findall(r"border-radius:\s*([^;}]+)", css))))
    return n


def worse(now, limit, goal):
    return now > limit if goal.startswith(("none", "at most")) else now < limit


def report():
    """The numbers as a table, and those that got worse."""
    assert {*by_window(SIZES[0]), *anywhere()} == set(LIMITS), "every number has a limit, and every limit a number"
    rows, bad = [("Step", "What", *(f"{w} × {h}" for w, h in SIZES), "Goal")], []
    for what, (step, *limits, goal) in LIMITS.items():
        cells = []
        for limit, found in zip(limits, [by_window(size) for size in SIZES] if limits[1] is not None else [anywhere()]):
            now, text = found[what]
            if now != limit:
                text += f", {'worse' if worse(now, limit, goal) else 'better'} than {limit}"
            if worse(now, limit, goal):
                bad.append(f"{what}: {text}")
            cells.append(text)
        rows.append((str(step), what, *(cells + [""])[:2], goal))
    wide = [max(len(r[i]) for r in rows) for i in range(5)]
    line = lambda r: "| " + " | ".join(c.ljust(w) for c, w in zip(r, wide)) + " |"
    return "\n".join([line(rows[0]), "|" + "|".join("-" * (w + 2) for w in wide) + "|", *map(line, rows[1:])]), bad


# ---- the tests ---------------------------------------------------------------
def test_nothing_is_cut_off():
    """Whatever the page draws is in view or can be scrolled to: on every timeline as it opens and after Fit, and on the Landscape one comes back to."""
    if not browser():
        return
    bad = [f"{x['domain']} at {w} × {h}, {when}: {len(cut)}, such as {', '.join(cut[:2])}" for w, h in SIZES for x in timelines((w, h)) for when, cut in x["cut"].items() if cut]
    assert not bad, f"Cut off in {len(bad)} places. " + "; ".join(bad[:4])


def test_every_row_of_the_contents_leads_to_its_card():
    if not browser():
        return
    tried, bad = 0, []
    for size in SIZES:
        for board, tabs in (("example", ("workflows", "journeys", "specs")), ("shop", ("workflows", "journeys"))):      # the shop has no specs
            with page(board, size) as p:
                for tab in tabs:
                    rows, wrong = p.evaluate("tab => t.rows(tab)", tab)
                    assert rows, f"no {tab} in the Contents of the {board}"
                    tried, bad = tried + rows, bad + [f"{size[0]} × {size[1]}, {w}" for w in wrong]
    print(f"     ({tried} clicks on a row)")
    assert not bad, f"{len(bad)} of {tried}: " + "; ".join(bad[:4])


def test_no_number_gets_worse():
    if not browser():
        return
    table, bad = report()
    print(f"\n{table}\n")
    if os.environ.get("GITHUB_STEP_SUMMARY"):                           # on GitHub, the run's own page shows it too
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write(f"{table}\n")
    assert not bad, "Worse than the limit: " + "; ".join(bad)


def test_the_fault_of_0_42_0_is_noticed():
    """A timeline opened from the Landscape kept the Landscape's height, and what hung below it was cut off. Every test passed, and the next release had to put it right."""
    if not browser():
        return
    text, line = (folder() / "example" / "index.html").read_text(encoding="utf-8"), "{ width: '', height: '', gridTemplateColumns"
    assert text.count(line) == 1, "draw() in page.js has changed: put the fault back in another way"
    (folder() / "faulty").mkdir()
    (folder() / "faulty" / "index.html").write_text(text.replace(line, "{ width: '', gridTemplateColumns"), encoding="utf-8")
    for size in SIZES:
        with page("faulty", size) as p:
            enter(p, "Order")
            assert p.evaluate("t.cut()"), size


def test_the_example_is_drawn_by_this_page():
    """The tests here draw the example anew. The one that people open has to be the same."""
    assert (folder() / "example" / "index.html").read_bytes() == (ROOT / "examples" / "order-demo" / "board.html").read_bytes(), "board.html was made by another page than this one: examples/README.md has the command that makes it again"


if __name__ == "__main__":
    if not sync_playwright:
        sys.exit(f"There is no Playwright here.\n\n{__doc__}")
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
