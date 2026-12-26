#!/usr/bin/env python3
"""Tests of the start page (index.html and site/): what it says of the plugin and of the example is so, the board on it is today's, all that it offers can be done, and nobody is left out. Run: python3 tests/test_site.py  (or pytest tests/).

They need what tests/test_page.py needs. When one says that the page shows yesterday's board or answer, run python3 scripts/start_page.py, and with --pictures when the road or the whirl looks different, too."""
import contextlib
import html
import json
import pathlib
import re
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]
import start_page as S  # noqa: E402
import test_demo as D  # noqa: E402
import test_page as T  # noqa: E402

PAGE = (ROOT / "index.html").read_text(encoding="utf-8")
SITE = {f.relative_to(ROOT / "site").as_posix(): f for f in (ROOT / "site").rglob("*") if f.is_file()}
README, DEMO = ((ROOT / f).read_text(encoding="utf-8") for f in ("README.md", "skills/demo/SKILL.md"))
SIZES = ((1440, 900), (1920, 1080), (1366, 768), (820, 1180), (390, 844), (360, 640))
HOSTS = ("https://github.com/bglowacki/event-modeling-workshop", "https://github.com/fraktalio", "https://claude.ai/plugins", "https://eventmodeling.org/")
plain = lambda t: re.sub(r"\s+", " ", html.unescape(re.sub(r"<!--.*?-->|<[^>]+>", " ", re.sub(r"<wbr>", "", t)))).strip()
BOARD, WHERE = {}, {}


def board():
    """The example as the board's page draws it today, read once."""
    if not BOARD:
        BOARD.update(S.packed(S.read()))
    return BOARD


@contextlib.contextmanager
def page(size=SIZES[0], dark=False, still=False, script=True, link="", **more):
    """The start page in a window of its own, as on a first visit."""
    WHERE.setdefault("at", S.served())
    window, errors, asked = T.chrome().new_context(viewport={"width": size[0], "height": size[1]}, color_scheme="dark" if dark else "light", reduced_motion="reduce" if still else "no-preference", java_script_enabled=script, has_touch=size[0] < 500, **more), [], []
    try:
        p = window.new_page()
        p.asked = asked
        p.on("pageerror", lambda e: errors.append(str(e)))
        p.on("console", lambda m: m.type == "error" and errors.append(m.text))
        p.on("request", lambda r: asked.append(r.url))
        p.goto(WHERE["at"] + link)
        if script:
            p.wait_for_function("document.fonts.status === 'loaded' && window.Page && (Making === null || document.documentElement.classList.contains('drawn'))")
        yield p
        assert not errors, f"an error on the page: {errors[0]}"
    finally:
        window.close()


def told(js):
    """board.js, read as data."""
    text = js[js.index("{", js.index("const BOARD")):js.rindex("}") + 1]
    return json.loads(re.sub(r",(\s*[\]}])", r"\1", re.sub(r"(?m)^(\s*)(\w+):", r'\1"\2":', text)))


def unlike(a, b, at=""):
    """Where two readings differ, by more than the pixel that another browser may round otherwise."""
    if isinstance(a, dict) and isinstance(b, dict):
        return [f"{at}: {sorted(set(a) ^ set(b))}"] if set(a) != set(b) else [d for k in a for d in unlike(a[k], b[k], f"{at}.{k}")]
    if isinstance(a, list) and isinstance(b, list):
        return [f"{at}: {len(a)} and {len(b)}"] if len(a) != len(b) else [d for i, (x, y) in enumerate(zip(a, b)) for d in unlike(x, y, f"{at}[{i}]")]
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return [] if abs(a - b) <= 1.5 else [f"{at}: {a} and {b}"]
    return [] if a == b or isinstance(a, str) and isinstance(b, str) and alike(a, b) else [f"{at}: {a!r} and {b!r}"]


def alike(a, b):
    """Two texts with numbers in them, such as the way of an arrow."""
    number = r"-?\d+(?:\.\d+)?"
    x, y = ([float(v) for v in re.findall(number, t)] for t in (a, b))
    return re.sub(number, "#", a) == re.sub(number, "#", b) and all(abs(p - q) <= 1.5 for p, q in zip(x, y))


# ---- what it says -------------------------------------------------------------
def test_the_board_on_it_is_todays():
    differ = unlike(told(SITE["board.js"].read_text(encoding="utf-8")), board())
    assert not differ, f"{len(differ)} places, such as {differ[:3]}: run scripts/start_page.py"


def test_its_pictures_and_the_answer_are_todays():
    assert alike(S.filled(PAGE, board()), PAGE), "run scripts/start_page.py"
    for f in ("road-light.webp", "road-dark.webp", "swirl-light.webp", "swirl-dark.webp", "preview.png", "icon.svg"):
        assert f in SITE, f


def test_what_claude_finds_in_the_code_is_in_the_example():
    """The side of the seven steps that begins in the code: every number and every find in it."""
    says = {k: plain(re.search(rf'data-stop="{k}".*?by-code">(.*?)</div>', PAGE, re.S)[1]) for k in ("events", "screens", "commands", "views", "systems", "rules")}
    text, cards = (ROOT / "examples" / "order-demo" / "order.md").read_text(encoding="utf-8"), board()["order"]["cards"]
    events = [c for c in cards if c[4] == "event"]
    outside, commands = [c for c in events if c[1] > 700], [c for c in cards if c[4] == "command"]
    assert len(events) == 14 and "14 things" in says["events"] and len(outside) == 6 and "Six of the 14" in says["systems"]
    assert len(re.findall(r"^  - processor (?!.* calls )", text, re.M)) == 6 and len(commands) == 8 and "One button, and six requests" in says["commands"]
    assert "an order can be marked as paid, but nothing ever does it" in text and "marked as paid" in says["commands"]
    assert "a rejected order still shows as placed in the customer's list" in text and "still shows as placed in the customer's list" in says["views"]
    assert "page says: TODO" in text and "only says TODO" in says["screens"]
    assert len(board()["order"]["sheets"]) == 9 and "Nine rules" in says["rules"] and "no test covers a refusal" in text and "No test covers a refusal" in says["rules"]
    courier = (ROOT / "examples" / "order-demo" / "courier.md").read_text(encoding="utf-8")
    assert "- event ShipmentExpiredEvent (Courier)" in text and "ShipmentExpiredEvent" not in courier and any(mark for *_, mark in board()["land"]["counts"]), "the red mark that the page speaks of isn't there any more"


def test_what_it_says_of_the_plugin_is_in_the_repository():
    for command in re.findall(r'<code id="c\d">(.*?)</code>', PAGE):
        name = command.split()[0]
        assert command in README or name.startswith("/event-modeling-workshop:") and (ROOT / "skills" / name.split(":")[1] / "SKILL.md").is_file() or command.startswith("Let's model"), command
    assert re.search(r"what isn't built yet begins with \*let's model", DEMO, re.I)
    for name in re.findall(r"<small>([a-z-]+)(?:, drift)?</small>", PAGE):
        assert (ROOT / "skills" / name / "SKILL.md").is_file(), name
    figures = [int(v.replace(",", "")) for v in re.findall(r'<dd data-n="\d+">([\d,]+)</dd>', PAGE)]
    assert figures == [500, 1600, 3000, 41000] and all(f"{v:,}" in README for v in figures), "the README has other figures"
    assert [int(n) for n in re.findall(r'<dd data-n="(\d+)">', PAGE)] == [round(v / 500) for v in figures], "a heap has as many notes as its figure says"
    assert re.search(r"3 workflows?, 9 slices.{0,20}32 specs", README) and "9 steps and 32 rules" in PAGE
    assert "a quarter of an hour" in DEMO and len(D.ROWS) == 5 and "Five requests" in PAGE


def test_what_comes_of_a_sentence_is_what_the_script_says():
    answer = html.unescape(re.search(r"<!--brief-->(.*?)<!--/brief-->", PAGE, re.S)[1])
    assert 250 <= len(answer) // 4 <= 350 and "some 300 tokens" in PAGE, len(answer) // 4
    scene = plain(re.search(r'<div class="scene s-edit".*?</p>', PAGE, re.S)[0])
    for piece in ("CancelOrderCommand", "OrderCancelledEvent", "A placed order is cancelled", "An accepted order can't be cancelled", "refused: the restaurant has already accepted the order", *S.ASKED):
        assert piece in answer and piece in scene, piece
    # somebody takes the event off, and the script refuses: it names just what the page names
    d, _ = D.board()
    f = d / "board" / "order.md"
    text = f.read_text(encoding="utf-8")
    f.write_text(text.replace(next(l for l in text.splitlines(True) if l.startswith("  - event OrderAcceptedEvent")), ""), encoding="utf-8")
    said, no = D.script("save", d / "board", "--by", "somebody", ok=False), plain(re.search(r'<div class="no">(.*?)</div>', PAGE, re.S)[1])
    for word in ("Nothing was saved", "OrderModel", "See my orders", "AcceptOrderCommand", "Accept the order", "OrderAcceptedEvent.orderId"):
        assert word in said and word in no, word


def test_the_text_that_draws_itself_is_an_outline():
    """What stands in the field, and what its buttons write into it, the plugin's own script reads as well."""
    text = html.unescape(re.search(r"<textarea.*?>(.*?)</textarea>", PAGE, re.S)[1])
    more = re.findall(r"(?:cancel|rate): `(.*?)`", SITE["page.js"].read_text(encoding="utf-8"), re.S)
    assert len(more) == 2
    folder = pathlib.Path(tempfile.mkdtemp())
    (folder / "order.md").write_text("# Order\n\n- people: Customer\n- system: Order (system)\n- events: Order\n- place: 0 0\n\n## Order a meal\nA customer orders.\n\n- status: 7 Elaborate Scenarios\n\n" + text + "".join(m.replace("\\n", "\n") for m in more) + "\n", encoding="utf-8")
    said = D.script("show", folder / "order.md", "slice-rate-the-courier")
    assert "CourierRatedEvent" in said and "[planned]" in said, said


def test_every_link_leads_somewhere():
    ids = set(re.findall(r'\bid="([^"]+)"', PAGE))
    for link in re.findall(r'href="([^"]+)"', PAGE):
        if link.startswith("#"):
            assert link[1:] in ids, link
        elif link.startswith("https://bglowacki.github.io/event-modeling-workshop/"):
            continue
        elif "://" in link:
            assert link.startswith(HOSTS), f"{link} isn't one of the addresses that were looked at"
        else:
            assert (ROOT / link.split("#")[0]).is_file(), link
    for link in re.findall(r'(?:src|srcset|aria-controls|data-from)="([^"]+)"', PAGE):
        assert link in ids or (ROOT / link).is_file(), link


# ---- how it is ------------------------------------------------------------------
CUT = """() => { const out = [], w = innerWidth, seen = e => { const s = getComputedStyle(e), r = e.getBoundingClientRect(); return s.visibility !== 'hidden' && s.display !== 'none' && r.width > 1 && r.height > 1; };
  if (document.documentElement.scrollWidth > w) out.push(`the page is ${document.documentElement.scrollWidth} px wide`);
  for (const e of document.querySelectorAll('body *')) { if (!seen(e) || e.closest('.stage, .away, svg, .pile, .still')) continue; const own = [...e.childNodes].some(n => n.nodeType === 3 && n.data.trim()), s = getComputedStyle(e), r = e.getBoundingClientRect(), name = `${e.tagName} ${e.className} "${e.textContent.trim().slice(0, 40)}"`;
    if (own && (r.left < -1 || r.right > w + 1)) out.push(`${name} leaves the window`);
    if (own && !['auto', 'scroll'].includes(s.overflowX) && e.scrollWidth > e.clientWidth + 1 && s.display !== 'inline' && !e.matches('.lost, :has(.pile)')) out.push(`${name} is cut off: ${e.scrollWidth} in ${e.clientWidth}`);
    const box = own && e.closest('.scene, .pic, .paper'); if (box) { const b = box.getBoundingClientRect(); if (r.left < b.left - 1 || r.right > b.right + 1 || r.bottom > b.bottom + 1 || r.top < b.top - 1) if (!e.closest('.lost')) out.push(`${name} leaves its picture`); } }
  return out; }"""
FAINT = """() => { const out = [], canvas = document.createElement('canvas').getContext('2d', { willReadFrequently: true }), rgb = (c, under) => { canvas.fillStyle = under ? `rgb(${under})` : '#fff'; canvas.fillRect(0, 0, 1, 1); canvas.fillStyle = c; canvas.fillRect(0, 0, 1, 1); return [...canvas.getImageData(0, 0, 1, 1).data].slice(0, 3); };
  const light = c => { const [r, g, b] = c.map(v => (v /= 255) <= .04045 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4); return .2126 * r + .7152 * g + .0722 * b; }, clear = c => /, 0\\)$|transparent|\\/ 0\\)$/.test(c);
  const ground = e => { const over = []; for (let x = e; x; x = x.parentElement) { const c = getComputedStyle(x).backgroundColor; if (!clear(c)) over.unshift(c); } return over.reduce((u, c) => rgb(c, u), [255, 255, 255]); };
  for (const e of document.querySelectorAll('body *')) { const s = getComputedStyle(e), r = e.getBoundingClientRect(); if (![...e.childNodes].some(n => n.nodeType === 3 && n.data.trim()) || s.visibility === 'hidden' || !r.width || e.closest('.away, svg, .old, #past, [hidden]')) continue;
    let o = 1; for (let x = e; x && !x.closest('.stop, #flag'); x = x.parentElement) o *= +getComputedStyle(x).opacity; const g = ground(e), t = rgb(s.color, g).map((v, i) => g[i] + (v - g[i]) * o), [a, b] = [light(t), light(g)].sort((p, q) => q - p), c = (a + .05) / (b + .05); if (c < 4.5) out.push(`${c.toFixed(1)}:1 ${e.tagName} ${e.className} "${e.textContent.trim().slice(0, 30)}"`); }
  return [...new Set(out)]; }"""


def each_scene(p, look):
    """The page with every one of its sentences open in turn, and with more in the text."""
    found = look()
    for i in range(1, p.locator(".say").count()):
        p.evaluate("i => document.querySelectorAll('.say h3 button')[i].click()", i)
        found += look()
    p.evaluate("for (const w of ['cancel', 'rate', 'cut']) document.querySelector(`[data-write=${w}]`).click()")
    return found + look()


def test_nothing_is_cut_off():
    for size in SIZES:
        with page(size, still=True) as p:
            wrong = each_scene(p, lambda: p.evaluate(CUT))
            assert not wrong, (size, sorted(set(wrong))[:6])


def test_every_word_can_be_read():
    for dark in (False, True):
        for size in (SIZES[0], SIZES[4]):
            with page(size, dark=dark, still=True) as p:
                wrong = each_scene(p, lambda: p.evaluate(FAINT))
                assert not wrong, (size, "dark" if dark else "light", sorted(set(wrong))[:8])
                small = p.evaluate("[...document.querySelectorAll('body *')].filter(e => [...e.childNodes].some(n => n.nodeType === 3 && n.data.trim()) && !e.closest('svg, .away') && parseFloat(getComputedStyle(e).fontSize) < 13).map(e => `${getComputedStyle(e).fontSize} ${e.className} ${e.textContent.slice(0, 30)}`)")
                assert not small, (size, small[:6])


def test_it_asks_nobody_else_and_keeps_nothing():
    with page() as p:
        for at in range(0, 21):
            p.evaluate("t => scrollTo(0, t * (document.documentElement.scrollHeight - innerHeight))", at / 20)
            p.wait_for_timeout(40)
        p.wait_for_timeout(300)
        host = WHERE["at"].rsplit("/", 1)[0]
        assert all(u.startswith((host, "data:", "blob:")) for u in p.asked), [u for u in p.asked if not u.startswith(host)][:3]
        assert not p.context.cookies() and p.evaluate("localStorage.length") == 0 and p.evaluate("Object.keys(sessionStorage).join()") in ("", "visit")
        weight = sum(SITE[u[len(host) + 6:]].stat().st_size for u in set(p.asked) if u.startswith(host + "/site/")) + len(PAGE.encode())
        assert weight < 420_000, f"{weight // 1000} KB to load"


# ---- how a model is made ------------------------------------------------------------
def go(p, v):
    """To a moment of it, as somebody who scrolls gets there."""
    p.evaluate("v => scrollTo({ top: Making.place(v), behavior: 'instant' })", v)
    p.wait_for_function("v => Math.abs(Making.at - v) < .004", arg=v)
    p.wait_for_timeout(40)


SHOWN = "() => Object.fromEntries([...document.querySelectorAll('.stage [data-stop]')].map(e => [e.dataset.stop, +getComputedStyle(e).opacity]))"


def test_seven_steps_make_the_model():
    """Each step has its words, alone, and brings its own notes. After the last, every note stands where the board has it."""
    with page() as p:
        beats, start, steps = p.evaluate("[Making.BEATS, Making.START, Making.STEPS]")
        assert steps == ["events", "plot", "screens", "commands", "views", "systems", "rules"] and p.locator(".ticks a").count() == 7
        here = lambda: p.evaluate("Making.notes.map((n, i) => { const at = Making.lies(i); return [n.step, Math.abs(at[0]) + Math.abs(at[1]) + Math.abs(at[2]) < 1.5]; })")
        for i, step in enumerate(steps):
            go(p, start[step] + beats[step] * .98)
            seen = p.evaluate(SHOWN)
            assert seen[step] > .95 and sum(seen.values()) < seen[step] + .05, (step, seen)
            assert p.locator(".ticks [aria-current=step]").get_attribute("href") == f"#step-{step}"
            down = {s for s, there in here() if there}
            assert down <= set(steps[:i + 1]) - ({"events"} if step == "events" else set()), (step, down)
        assert all(there for _, there in here()), "a note isn't in its place"
        go(p, start["dive"] + beats["dive"])
        assert p.evaluate("document.documentElement.classList.contains('deep')")
        for at in range(0, 141):                                       # and nowhere on the way does anything break
            p.evaluate("v => Making.draw(v)", at / 140 * p.evaluate("Making.WHOLE"))


def test_one_can_begin_in_the_head_or_in_the_code():
    with page() as p:
        go(p, p.evaluate("Making.START.plot + Making.BEATS.plot * .98"))
        words = lambda: p.evaluate("[...document.querySelectorAll('[data-stop=plot] .talk')].filter(e => e.offsetWidth).map(e => e.innerText)")
        head = words()
        p.evaluate("document.querySelector('.switch [data-way=code]').click()")
        assert len(head) == 2 and any("You" in w for w in head) and len(words()) == 1 and words() != head
        assert p.locator(".switch [data-way=code]").get_attribute("aria-pressed") == "true" and p.locator(".switch [data-way=head]").get_attribute("aria-pressed") == "false"


def test_it_plays_by_itself_until_somebody_moves():
    with page(link="#step-views") as p:                                    # and a link to a step leads to its moment
        p.wait_for_function("Making.at > Making.START.views && Making.at < Making.START.systems")
    with page() as p:
        p.click("#play")
        p.wait_for_function("scrollY > 60")
        assert p.locator("#play").inner_text().strip() == "Stop"
        p.mouse.wheel(0, 40)
        p.wait_for_timeout(200)
        at = p.evaluate("scrollY")
        p.wait_for_timeout(300)
        assert abs(p.evaluate("scrollY") - at) < 2 and p.locator("#play").inner_text().strip() == "Watch one being made"
        p.click(".hop")
        assert abs(p.evaluate("document.querySelector('#say').getBoundingClientRect().top") - 58) < 3


def test_the_keyboard_gets_everywhere():
    with page() as p:
        reached = []
        for _ in range(90):
            p.keyboard.press("Tab")
            p.wait_for_timeout(15)
            e = p.evaluate("""() => { const e = document.activeElement; if (!e || e === document.body) return null; const r = e.getBoundingClientRect(), s = getComputedStyle(e); let o = 1; for (let x = e; x; x = x.parentElement) o *= +getComputedStyle(x).opacity;
              return [e.id === 'text' ? 'text' : e.innerText.trim().slice(0, 40), r.top > -1 && r.bottom < innerHeight + 1 || r.height > innerHeight * .5, s.outlineStyle !== 'none' && parseFloat(s.outlineWidth) >= 2, o]; }""")
            if not e:
                break
            reached.append(e)
        names = [n for n, *_ in reached]
        for name in ("In my code", "Watch one being made", "“Does Order smell?”", "text", "Write: cancel an order", "Copy", "See it on GitHub"):
            assert name in names, (name, names)
        p.wait_for_timeout(200)
        assert all(there and ring for _, there, ring, _ in reached), [n for n, there, ring, _ in reached if not (there and ring)]


# ---- what one can do below it --------------------------------------------------------
def test_each_sentence_shows_what_comes_of_it():
    for size in (SIZES[0], SIZES[4]):
        with page(size, still=True) as p:
            for i in range(p.locator(".say").count()):
                if i or size[0] < 1000 and not p.locator(".say.on").count():
                    p.locator(".say h3 button").nth(i).click()
                state = p.evaluate("[...document.querySelectorAll('.say')].map(e => [e.querySelector('button').getAttribute('aria-expanded'), getComputedStyle(e.querySelector('.out')).visibility === 'visible' && e.querySelector('.scene').offsetHeight > 200])")
                assert [s == ["true", True] for s in state] == [k == i for k in range(len(state))], (size, i, state)


def test_a_note_that_others_need_goes_back():
    with page() as p:
        p.evaluate("document.querySelectorAll('.say h3 button')[1].click()")
        note = p.locator("#u-evt")
        note.scroll_into_view_if_needed()
        p.wait_for_timeout(3200)                                         # it shows by itself what one can do
        p.evaluate("document.querySelector('.s-pull').classList.remove('refused')")
        was = note.bounding_box()
        p.mouse.move(was["x"] + 40, was["y"] + 15)
        p.mouse.down()
        p.mouse.move(was["x"] + 120, was["y"] + 150, steps=8)
        far = note.bounding_box()
        assert far["y"] - was["y"] > 60
        p.mouse.up()
        assert p.locator(".s-pull .no").is_visible()
        p.wait_for_timeout(1800)
        back = note.bounding_box()
        assert abs(back["x"] - was["x"]) < 1 and abs(back["y"] - was["y"]) < 1


def test_the_picture_follows_the_text():
    with page(still=True) as p:
        names = lambda: p.evaluate("[...document.querySelectorAll('.pic .n')].map(e => e.firstChild.data.replaceAll('\\u200b', ''))")
        lost = lambda: p.evaluate("[...document.querySelectorAll('.pic .lost b')].map(e => e.textContent).sort()")
        assert sorted(names()) == ["OrderModel", "OrderPlacedEvent", "Orders", "Orders", "PlaceOrderCommand"] and p.locator(".pic .wires g path").count() == 4 and not lost()
        p.click("[data-write=cancel]")
        assert "CancelOrderCommand" in names() and "OrderCancelledEvent" in names() and "planned" in p.locator(".pic").inner_text()
        p.click("[data-write=cut]")
        assert "OrderPlacedEvent" not in names() and lost() == ["no event", "no source"]
        p.fill("#text", "### Pay\n- command Pay\n  - screen Till [Pay]\n  - event Paid")
        assert sorted(names()) == ["Paid", "Pay", "Till"] and not lost()
        p.fill("#text", "what <b>nobody</b> can read")
        assert names() == []
        p.click("[data-write=back]")
        assert len(names()) == 5


def test_copy_takes_what_stands_there():
    with page(still=True, permissions=["clipboard-read", "clipboard-write"]) as p:
        p.evaluate("[...document.querySelectorAll('.say h3 button')].at(-1).click()")
        for b in p.locator(".copy").all():
            b.click()
            p.wait_for_timeout(30)
            assert b.inner_text() == "Copied" and p.evaluate("navigator.clipboard.readText()") == p.evaluate("id => document.getElementById(id).textContent", b.get_attribute("data-from")), b.get_attribute("data-from")


def test_the_visit_is_drawn_as_it_went():
    with page(still=True) as p:
        tale = lambda: p.evaluate("[...document.querySelectorAll('.s-visit .r3:not(.later)')].map(e => e.textContent)")
        assert tale() == ["PageOpened"] and p.locator("#count").is_hidden()
        p.evaluate("document.querySelectorAll('.say h3 button')[1].click()")
        p.click(".tug")
        p.click("[data-write=rate]")
        assert tale() == ["PageOpened", "SentenceTried", "refused: others need it", "TextChanged"] and p.locator("#count").inner_text() == "4"
        p.reload()
        p.wait_for_function("window.Page")
        assert len(tale()) == 4, "a reload keeps it"
        assert p.locator(".s-visit .later").count() == 2 and p.locator(".s-visit .screen a").get_attribute("href") == "#add"


# ---- for everybody ----------------------------------------------------------------------
def test_without_movement_every_step_has_its_picture():
    for size in (SIZES[0], SIZES[4], (844, 390)):                      # a phone held sideways is too low for the movement
        with page(size, still=size[1] > 460) as p:
            assert not p.evaluate("document.documentElement.classList.contains('moves')") and not p.locator(".stage canvas").is_visible() and not p.locator("#play").is_visible()
            pictures = p.evaluate("[...document.querySelectorAll('.stop .still')].map(e => [e.offsetWidth, e.offsetHeight, e.firstElementChild?.tagName])")
            assert len(pictures) == 9 and all(w > 150 and h > 90 for w, h, _ in pictures), pictures


def test_without_a_script_all_of_it_can_be_read():
    with page(script=False) as p:
        for part in re.findall(r"<(?:h1|h2|h3|h4|p|li|dt|b)[ >].*?(?=</|<br>)", re.sub(r"<!--still.*?<!--/still-->", "", PAGE, flags=re.S), re.S):
            words = plain(part)
            if len(words) > 3 and "Your visit" not in words and "visit so far" not in words and "stays in this browser" not in words:
                assert p.get_by_text(words[:30], exact=False).first.is_visible(), words
        assert p.locator(".by-head").first.is_visible() and p.locator(".by-code").first.is_visible() and p.locator("#brief").is_visible() and not p.locator("#play").is_visible()


if __name__ == "__main__":
    failed, only = 0, sys.argv[1:]
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn) and (not only or any(o in name for o in only)):
            try:
                fn()
                print("ok  ", name, flush=True)
            except AssertionError as err:
                failed += 1
                print("FAIL", name, str(err)[:2500], flush=True)
    sys.exit(1 if failed else 0)
