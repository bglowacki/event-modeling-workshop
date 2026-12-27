#!/usr/bin/env python3
"""Tests of the start page (index.html and site/): what it says of the plugin is so, the small model that comes into being on it holds, what somebody says there becomes the note that it says, all that it offers can be done, and nobody is left out. Run: python3 tests/test_site.py  (or pytest tests/).

They need what tests/test_page.py needs. When one says that the page shows yesterday's board or answer, run python3 scripts/start_page.py, and with --picture when the first screen looks different, too."""
import contextlib
import html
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
README, DEMO, MODEL = ((ROOT / f).read_text(encoding="utf-8") for f in ("README.md", "skills/demo/SKILL.md", "site/permits.md"))
SIZES = ((1440, 900), (1920, 1080), (1366, 650), (1024, 768), (820, 1180), (390, 844), (390, 664), (360, 640), (1100, 620), (900, 640))      # 390 × 664: a phone with its browser's bars; the last two: the page beside something else
COMPUTER, PHONE = SIZES[0], SIZES[6]
HOSTS = ("https://github.com/bglowacki/event-modeling-workshop", "https://claude.ai/plugins", "https://eventmodeling.org/")
STEPS = ["hold", "say", "events", "plot", "screens", "commands", "views", "systems", "rules", "check", "done"]
plain = lambda t: re.sub(r"\s+", " ", html.unescape(re.sub(r"<!--.*?-->|<[^>]+>", " ", re.sub(r"<wbr>", "", t)))).strip()
without_version = lambda t: re.sub(r"\b\d+\.\d+\.\d+\b", "", t)
WHERE = {}


@contextlib.contextmanager
def page(size=COMPUTER, dark=False, still=False, script=True, link="", fails=(), **more):
    """The start page in a window of its own, as on a first visit. fails: files that don't get there."""
    WHERE.setdefault("at", S.served())
    window, errors, asked = T.chrome().new_context(viewport={"width": size[0], "height": size[1]}, color_scheme="dark" if dark else "light", reduced_motion="reduce" if still else "no-preference", java_script_enabled=script, has_touch=size[0] < 500, **more), [], []
    try:
        p = window.new_page()
        p.asked = asked
        p.on("pageerror", lambda e: errors.append(str(e)))
        p.on("console", lambda m: m.type == "error" and not (fails and "Failed to load" in m.text) and errors.append(m.text))
        p.on("request", lambda r: asked.append(r.url))
        for f in fails:
            p.route(f"**/{f}", lambda r: r.abort())
        p.goto(WHERE["at"] + link)
        if script:
            p.wait_for_function("document.fonts.status === 'loaded' && window.Page" + ("" if fails else " && document.documentElement.classList.contains('ready')"))
        yield p
        assert not errors, f"an error on the page: {errors[0]}"
    finally:
        window.close()


# ---- what it says -------------------------------------------------------------
def test_its_board_and_its_answer_are_todays():
    assert S.filled(PAGE) == PAGE, "run scripts/start_page.py"
    made = pathlib.Path(tempfile.mkdtemp()) / "permits.html"
    S.script("page", made, S.OUTLINE)
    assert without_version(made.read_text(encoding="utf-8")) == without_version(SITE["permits.html"].read_text(encoding="utf-8")), "site/permits.html was made by another page than this one: run scripts/start_page.py"
    assert "preview.png" in SITE and "icon.svg" in SITE


def test_the_small_model_holds():
    """What comes into being there is a model that the plugin itself has nothing to say against. The car that nobody asks for it would find, as Claude does there."""
    assert "No warnings." in S.script("check", S.OUTLINE) and "Every field has a source." in S.script("fields", S.OUTLINE)
    folder = pathlib.Path(tempfile.mkdtemp())
    before = MODEL.replace("name, address, car [Ask for it]", "name, address [Ask for it]")
    before = re.sub(r"(?m)^(- command Request permit|  - event Permit requested) (\{.*?), car: KR 4711\}$", r"\1 \2}", before)
    assert before.count("car") == MODEL.count("car") - 3
    (folder / "permits.md").write_text(before, encoding="utf-8")
    said = S.script("fields", folder / "permits.md")
    assert "Every field has a source." not in said and "car" in said, said
    assert "He sees a car on his list. Nobody ever asked for one." in plain(PAGE) and "The list shows a car. No form ever asks for one." in plain(PAGE)
    # "Does it smell?": nothing in it ever stops a grant
    specs = [s for s in S.board()[0]["specs"] if [w["name"] for w in s["when"]] == ["Grant permit"]]
    assert specs and not any(s.get("refused") for s in specs) and "Nothing ever stops Grant permit" in plain(PAGE) and "No way to fail" in (ROOT / "reference" / "SMELLS.md").read_text(encoding="utf-8")


def test_what_is_said_becomes_the_notes():
    """In both talks every note of the board is named by some words, in the step in which it comes, and in its colour."""
    notes = {i: (kind, int(step)) for kind, i, step in re.findall(r'<div class="(?:n )?(\w+)" id="(b-[\w-]+)"[^>]*? data-from="(\d)"', PAGE)}
    assert len(notes) == len(S.board()[2]) + 2 == 16, sorted(notes)
    for way in ("head", "code"):
        named = {}
        for level, step in enumerate(STEPS[1:]):
            told = "".join(re.findall(rf'<div class="way by-{way}">(.*?)</div>', re.search(rf'<article [^>]*data-stop="{step}".*?</article>', PAGE, re.S)[0], re.S))
            for kind, ids in re.findall(r'<mark class="(\w+)" data-to="([^"]+)">', told):
                for i in ids.split():
                    if kind in ("title", "car"):
                        assert (step, i) in (("say", "b-title"), ("check", "car")), (way, step, i)
                    elif i in named:
                        assert (step, i) == ("systems", "b-address-confirmed"), (way, step, i)      # the one that turns out to be somebody else's
                    else:
                        named[i] = level
                        assert level == notes[i][1] and (kind == notes[i][0] or i == ids.split()[-1] and notes[i][0] == "screen" or (kind, i) == ("screen", "b-rule")), (way, step, i)
        assert set(named) == set(notes), (way, sorted(set(notes) - set(named)))


def test_what_it_says_of_the_plugin_is_in_the_repository():
    for command in re.findall(r'<code id="c\d">(.*?)</code>', PAGE):
        name = command.split()[0]
        assert command in README or name.startswith("/event-modeling-workshop:") and (ROOT / "skills" / name.split(":")[1] / "SKILL.md").is_file() or command.startswith("Let's model"), command
    assert re.search(r"what isn't built yet begins with \*let's model", DEMO, re.I)
    for name in re.findall(r"<small>([a-z-]+)(?:, drift)?</small>", PAGE):
        assert (ROOT / "skills" / name / "SKILL.md").is_file(), name
    steps = re.findall(r'<a href="#step-\w+"><span>(.*?)</span></a>', PAGE)
    stages = "".join(f.read_text(encoding="utf-8") for f in (ROOT / "skills").rglob("*.md"))
    assert len(steps) == 7 and all(re.search(re.escape(s).replace("'", "['’]"), stages, re.I) for s in steps), "a step has another name in the skills"
    figures = [int(v.replace(",", "")) for v in re.findall(r'<dd data-n="\d+">([\d,]+)</dd>', PAGE)]
    assert figures == [500, 1600, 3000, 41000] and all(f"{v:,}" in README for v in figures), "the README has other figures"
    assert [int(n) for n in re.findall(r'<dd data-n="(\d+)">', PAGE)] == [round(v / 500) for v in figures], "a heap has as many notes as its figure says"
    assert re.search(r"3 workflows?, 9 slices.{0,20}32 specs", README) and "9 steps and 32 rules" in PAGE
    assert "a quarter of an hour" in DEMO and len(D.ROWS) == 5 and "Five requests" in PAGE


def test_what_comes_of_a_sentence_is_what_the_script_says():
    answer = html.unescape(re.search(r"<!--brief-->(.*?)<!--/brief-->", PAGE, re.S)[1])
    assert 170 <= len(answer) // 4 <= 240 and "some 200 tokens" in PAGE, len(answer) // 4
    scene = plain(re.search(r'<div class="scene s-edit".*?</p>', PAGE, re.S)[0])
    for line in S.GIVE_BACK.splitlines():
        words = re.sub(r"^\s*- (?:\? |command |event |spec |given |when |then )?|\s*\{.*$", "", line)
        if not line.startswith("###") and "screen" not in line:
            assert words in answer and words in scene, words
    # somebody takes the event off, and the script refuses: it names just what the page names
    said, no = S.refused(), plain(re.search(r'<div class="no">(.*?)</div>', PAGE, re.S)[1])
    for word in ("Nothing was saved", "My permit", "is fed by", "Grant permit", "has no event", "Permit granted.permit"):
        assert word in said and word in no, word


def test_the_text_that_draws_itself_is_an_outline():
    """What stands in the field, and what its buttons write into it, the plugin's own script reads as well."""
    text = html.unescape(re.search(r"<textarea.*?>(.*?)</textarea>", PAGE, re.S)[1])
    more = re.findall(r"(?:grant|back): `(.*?)`", SITE["page.js"].read_text(encoding="utf-8"), re.S)
    assert len(more) == 2 and text == S.start()
    folder = pathlib.Path(tempfile.mkdtemp())
    (folder / "permits.md").write_text(MODEL.split("### Ask for a permit")[0] + text + "".join(m.replace("\\n", "\n") for m in more) + "\n", encoding="utf-8")
    said = S.script("show", folder / "permits.md", "slice-give-a-permit-back")
    assert "Permit given back" in said and "[planned]" in said, said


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
        assert link in ids or re.fullmatch(r"\d", link) or (ROOT / link).is_file(), link


# ---- how it is ------------------------------------------------------------------
CUT = """() => { const out = [], w = innerWidth, seen = e => { const s = getComputedStyle(e), r = e.getBoundingClientRect(); return s.visibility !== 'hidden' && s.display !== 'none' && r.width > 1 && r.height > 1; };
  if (document.documentElement.scrollWidth > w) out.push(`the page is ${document.documentElement.scrollWidth} px wide`);
  for (const e of document.querySelectorAll('body *')) { if (!seen(e) || e.closest('.stage, svg, .pile')) continue; const own = [...e.childNodes].some(n => n.nodeType === 3 && n.data.trim()), rolls = e.closest('.pic')?.scrollWidth > e.closest('.pic')?.clientWidth, s = getComputedStyle(e), r = e.getBoundingClientRect(), name = `${e.tagName} ${e.className} "${e.textContent.trim().slice(0, 40)}"`;
    if (own && !rolls && (r.left < -1 || r.right > w + 1)) out.push(`${name} leaves the window`);
    if (own && !['auto', 'scroll'].includes(s.overflowX) && e.scrollWidth > e.clientWidth + 1 && s.display !== 'inline' && !e.matches('.lost, :has(.pile)')) out.push(`${name} is cut off: ${e.scrollWidth} in ${e.clientWidth}`);
    const box = own && !rolls && e.closest('.scene, .pic, .paper'); if (box) { const b = box.getBoundingClientRect(); if (r.left < b.left - 1 || r.right > b.right + 1 || r.bottom > b.bottom + 1 || r.top < b.top - 1) if (!e.closest('.lost')) out.push(`${name} leaves its picture`); } }
  return out; }"""
FAINT = """() => { const out = [], canvas = document.createElement('canvas').getContext('2d', { willReadFrequently: true }), rgb = (c, under) => { canvas.fillStyle = under ? `rgb(${under})` : '#fff'; canvas.fillRect(0, 0, 1, 1); canvas.fillStyle = c; canvas.fillRect(0, 0, 1, 1); return [...canvas.getImageData(0, 0, 1, 1).data].slice(0, 3); };
  const light = c => { const [r, g, b] = c.map(v => (v /= 255) <= .04045 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4); return .2126 * r + .7152 * g + .0722 * b; }, clear = c => /, 0\\)$|transparent|\\/ 0\\)$/.test(c);
  const ground = e => { const over = []; for (let x = e; x; x = x.parentElement) { const c = getComputedStyle(x).backgroundColor; if (!clear(c)) over.unshift(c); } return over.reduce((u, c) => rgb(c, u), [255, 255, 255]); };
  for (const e of document.querySelectorAll('body *')) { const s = getComputedStyle(e), r = e.getBoundingClientRect(); if (![...e.childNodes].some(n => n.nodeType === 3 && n.data.trim()) || s.visibility === 'hidden' || !r.width || e.closest('svg, #past, [hidden], .lift')) continue;
    let o = 1; for (let x = e; x && !x.matches('.tells'); x = x.parentElement) o *= +getComputedStyle(x).opacity; const g = ground(e), t = rgb(s.color, g).map((v, i) => g[i] + (v - g[i]) * o), [a, b] = [light(t), light(g)].sort((p, q) => q - p), c = (a + .05) / (b + .05); if (c < 4.5) out.push(`${c.toFixed(1)}:1 ${e.tagName} ${e.className} "${e.textContent.trim().slice(0, 30)}"`); }
  return [...new Set(out)]; }"""


def each_scene(p, look):
    """The page with every one of its sentences open in turn, and with more in the text."""
    found = look()
    for i in range(1, p.locator(".say").count()):
        p.evaluate("i => document.querySelectorAll('.say h3 button')[i].click()", i)
        found += look()
    p.evaluate("for (const w of ['grant', 'back', 'cut']) document.querySelector(`[data-write=${w}]`).click()")
    return found + look()


def test_nothing_is_cut_off():
    for size in SIZES:
        with page(size, still=True) as p:
            wrong = each_scene(p, lambda: p.evaluate(CUT))
            assert not wrong, (size, sorted(set(wrong))[:6])


def test_every_word_can_be_read():
    for dark in (False, True):
        for size in (COMPUTER, PHONE):
            with page(size, dark=dark, still=True) as p:
                wrong = each_scene(p, lambda: p.evaluate(FAINT))
                assert not wrong, (size, "dark" if dark else "light", sorted(set(wrong))[:8])
                small = p.evaluate("[...document.querySelectorAll('body *')].filter(e => [...e.childNodes].some(n => n.nodeType === 3 && n.data.trim()) && !e.closest('svg') && parseFloat(getComputedStyle(e).fontSize) < 13).map(e => `${getComputedStyle(e).fontSize} ${e.className} ${e.textContent.slice(0, 30)}`)")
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
        assert weight < 300_000, f"{weight // 1000} KB to load"


# ---- how a model is made ------------------------------------------------------------
def go(p, step):
    """To a step, as somebody who scrolls gets there."""
    k = STEPS.index(step)
    p.evaluate("k => scrollTo({ top: Making.place(k), behavior: 'instant' })", k)
    p.wait_for_function("k => Making.at === k", arg=k)


SEEN = "() => [...document.querySelectorAll('.board [id^=b-]')].filter(e => getComputedStyle(e).visibility === 'visible' && !e.matches('.title')).map(e => e.id)"
FITS = """() => { const out = [], R = e => e.getBoundingClientRect(), stage = R(document.querySelector('.stage')), board = document.querySelector('.board'), b = R(board), step = document.querySelector('.stage').dataset.step, name = e => `${e.id || e.className || e.tagName} "${e.textContent.trim().slice(0, 24)}"`;
  const over = (a, b, m = 1.5) => a.left < b.right - m && b.left < a.right - m && a.top < b.bottom - m && b.top < a.bottom - m, guide = [...document.querySelectorAll('.guide > *, .ticks a')].filter(e => getComputedStyle(e).visibility === 'visible');
  for (const w of document.querySelectorAll('.tells.on :is(h1, h2, p, .switch, .do, pre)')) { const r = R(w); if (!w.offsetWidth) continue; if (r.top < stage.top - 1 || r.bottom > innerHeight + 1 || r.left < -1 || r.right > innerWidth + 1) out.push(`${name(w)} leaves the window`); if (w.scrollWidth > w.clientWidth + 1) out.push(`${name(w)} is wider than its box`); if (guide.some(g => over(r, R(g)))) out.push(`${name(w)} lies under the buttons`); if (step !== 'hold' && over(r, b)) out.push(`${name(w)} lies on the board`); }
  if (step === 'hold') return out; const notes = [...board.querySelectorAll('.n[id], .rule, .title')].filter(e => getComputedStyle(e).visibility === 'visible');
  for (const n of notes) { const r = R(n), words = document.createRange(); words.selectNodeContents(n); const t = words.getBoundingClientRect(); if (r.top < b.top || r.bottom > b.bottom + .5 || r.left < b.left || r.right > b.right) out.push(`${name(n)} leaves the board`); if (step !== 'events' && !n.matches('.title') && (t.right > r.right + .5 || t.bottom > r.bottom + 1)) out.push(`the words of ${name(n)} leave it`); for (const m of notes) if (n.compareDocumentPosition(m) & 4 && over(r, R(m))) out.push(`${name(n)} covers ${name(m)}`); }
  return out; }"""


def test_step_by_step_the_board_fills():
    """Each step has its words, alone, and brings its own notes. The board as a whole, and every note that was there, stays where it is."""
    for size in (COMPUTER, PHONE):
        with page(size) as p:
            assert p.evaluate("Making.STEPS") == STEPS and p.locator(".ticks a").count() == 7
            step_of, was, where = p.evaluate("Object.fromEntries([...document.querySelectorAll('.board [id^=b-]:not(.title)')].map(e => [e.id, +e.dataset.from]))"), set(), {}
            assert set(p.evaluate(SEEN)) == set(step_of), "the first screen has all of it"
            for k, step in enumerate(STEPS[1:], 1):
                go(p, step)
                p.evaluate("document.getAnimations().forEach(a => { try { a.finish(); } catch { a.cancel(); } })")
                now, shown = set(p.evaluate(SEEN)), p.evaluate("[...document.querySelectorAll('.tells')].filter(e => +getComputedStyle(e).opacity > .5).map(e => e.dataset.stop)")
                assert shown == [step] and now == {i for i, s in step_of.items() if s < k} and was <= now, (size, step, shown, now)
                current = p.locator(".ticks [aria-current=step]")
                assert current.count() == (step in STEPS[2:9]) and (not current.count() or current.get_attribute("href") == f"#step-{step}")
                at = p.evaluate("[...document.querySelectorAll('.board, .board .n[id]:not(#b-parking-permit), .board .rule')].map(e => [e.id, e.offsetLeft, e.offsetTop, e.offsetWidth])")      # the form grows by the car
                assert all(where.get(i, a) == a for i, *a in at), (size, step, [(i, where[i], a) for i, *a in at if where.get(i, a) != a][:3])
                where.update({i: a for i, *a in at if size == COMPUTER})
                was = now
            assert p.evaluate("[...document.querySelectorAll('.board .n[id]')].every(e => e.style.transform === '')") and len(p.evaluate("Making.links(Making.at)")) == len(S.board()[3]), "after the last step every note is in its place, with all arrows"


def test_whatever_flies_comes_down():
    """Both talks from beginning to end, as fast as anybody can scroll and then with time for one step: nothing breaks, and nothing stays in the air."""
    for way in ("head", "code"):
        with page() as p:
            p.evaluate("w => document.querySelector(`.switch [data-way=${w}]`).click()", way)
            for step in [*STEPS, *reversed(STEPS), *STEPS[:6]]:
                go(p, step)
                p.wait_for_timeout(30)
            assert p.locator(".sky > *").count() == 0 or p.evaluate("Making.busy") > 0
            p.wait_for_function("!document.querySelector('.sky').children.length && !document.querySelector('.stage').getAnimations({ subtree: true }).length", timeout=20000)
            assert p.evaluate("[...document.querySelectorAll('.board .wires g path')].every(e => e.hasAttribute('marker-end') && !e.style.strokeDasharray)")


def test_there_is_time_to_read():
    """Whoever lets it play can read every line, and follow every word to the board: a second for twenty letters, and never two words at once."""
    with page(PHONE) as p:
        for way in ("head", "code"):
            p.evaluate("w => document.querySelector(`.switch [data-way=${w}]`).click()", way)
            for step in STEPS[1:-1]:
                go(p, step)
                letters, time, leave = p.evaluate("""w => [[...document.querySelectorAll(`.tells.on .by-${w} > *`)].map(e => e.textContent.replace(/\\s+/g, ' ')).join(' ').length, Making.busy, [...document.querySelectorAll('.lift')].map(e => e.getAnimations()[0].effect.getTiming().delay)]""", way)
                assert time >= letters * 50, (way, step, letters, round(time))
                assert all(b - a >= 1000 for a, b in zip(leave, leave[1:])), (way, step, [round(d) for d in leave])


def test_everything_fits_in_every_step():
    for size in SIZES:
        with page(size, still=True) as p:
            for way in ("head", "code"):
                p.evaluate("w => document.querySelector(`.switch [data-way=${w}]`).click()", way)
                for step in STEPS:
                    p.evaluate("k => scrollTo({ top: k ? Making.place(k) : 0, behavior: 'instant' })", STEPS.index(step))
                    p.wait_for_function("k => Making.at === k", arg=STEPS.index(step))
                    wrong = p.evaluate(FITS)
                    assert not wrong, (size, way, step, wrong[:4])


def test_one_can_begin_with_something_new_or_with_code():
    with page() as p:
        go(p, "plot")
        words = lambda: p.evaluate("[...document.querySelectorAll('[data-stop=plot] .way > *')].filter(e => e.offsetWidth).map(e => e.innerText)")
        head = words()
        p.evaluate("document.querySelector('.switch [data-way=code]').click()")
        code = words()
        assert len(head) == len(code) == 2 and "You" in head[1] and "permits.py" in code[0] and "Claude" in code[1]
        assert p.locator(".switch [data-way=code]").get_attribute("aria-pressed") == "true" and p.locator(".switch [data-way=head]").get_attribute("aria-pressed") == "false"


def test_it_goes_on_by_itself_until_somebody_moves():
    with page(link="#step-views") as p:                                    # and a link to a step leads to it
        p.wait_for_function("Making.at === Making.STEPS.indexOf('views')")
    with page() as p:
        p.click("#play")
        p.wait_for_function("Making.at === 1")
        assert p.locator("#go").get_attribute("aria-pressed") == "true"
        p.wait_for_function("Making.at === 2", timeout=20000)
        p.mouse.move(700, 500)
        p.mouse.wheel(0, 10)
        p.wait_for_function("document.querySelector('#go').getAttribute('aria-pressed') === 'false'")
        p.click("#next")
        p.wait_for_function("Making.at === 3")
        p.click(".hop")
        p.wait_for_function("Math.abs(document.querySelector('#say').getBoundingClientRect().top - 58) < 3")


def test_a_turn_of_the_wheel_leads_to_the_next_step():
    """And comes to rest there, instead of rushing past three of them. From the last one on nothing holds anybody back."""
    with page() as p:
        p.mouse.move(700, 500)
        for k in (1, 2):
            for _ in range(3):
                p.mouse.wheel(0, 100)
                p.wait_for_timeout(30)
            p.wait_for_function("k => Making.at === k && Math.abs(scrollY - Making.place(k)) < 2", arg=k, timeout=8000)
        go(p, "done")
        p.wait_for_function("getComputedStyle(document.documentElement).scrollSnapType === 'none'")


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
        for name in ("Code", "Watch one being made", "Open this board", "“Does it smell?”", "text", "Write: grant a permit", "Copy", "See it on GitHub"):
            assert name in names, (name, names)
        p.wait_for_timeout(200)
        assert all(there and ring for _, there, ring, _ in reached), [n for n, there, ring, _ in reached if not (there and ring)]


# ---- what one can do below it --------------------------------------------------------
def test_each_sentence_shows_what_comes_of_it():
    for size in (COMPUTER, PHONE):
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
        names = lambda: sorted(p.evaluate("[...document.querySelectorAll('.pic .n')].map(e => e.firstChild.data.replaceAll('\\u200b', ''))"))
        lost = lambda: p.evaluate("[...document.querySelectorAll('.pic .lost b')].map(e => e.textContent).sort()")
        first = ["Address confirmed", "Open requests", "Open requests", "Parking permit", "Permit requested", "Request permit"]
        assert names() == first and p.locator(".pic .wires g path").count() == 5 and not lost()
        p.click("[data-write=grant]")
        p.click("[data-write=back]")
        assert {"Grant permit", "Permit granted", "Give permit back", "Permit given back"} <= set(names()) and "planned" in p.locator(".pic").inner_text()
        p.click("[data-write=cut]")
        assert "Permit requested" not in names() and lost() == ["no event", "no source"]
        p.fill("#text", "### Pay\n- command Pay\n  - screen Till [Pay]\n  - event Paid")
        assert names() == ["Paid", "Pay", "Till"] and not lost()
        p.fill("#text", "what <b>nobody</b> can read")
        assert names() == []
        p.click("[data-write=over]")
        assert names() == first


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
        assert tale() == ["Page opened"]
        p.evaluate("document.querySelectorAll('.say h3 button')[1].click()")
        p.click(".tug")
        p.click("[data-write=back]")
        assert tale() == ["Page opened", "Sentence tried", "refused: others need it", "Text changed"]
        p.reload()
        p.wait_for_function("window.Page")
        assert len(tale()) == 4, "a reload keeps it"
        assert p.locator(".s-visit .later").count() == 2 and p.locator(".s-visit .screen a").get_attribute("href") == "#add"


# ---- for everybody ----------------------------------------------------------------------
def test_less_motion_means_none():
    with page(still=True) as p:
        for step in STEPS[1:]:
            go(p, step)
            p.wait_for_timeout(20)
            assert not p.evaluate("document.querySelector('.stage').getAnimations({ subtree: true }).length") and not p.locator(".sky > *").count(), step


def test_without_the_stage_all_of_it_stands_there():
    """A phone held sideways is too low for it, and a script may not get there: then the whole board comes first, and all that is said stands below it."""
    for more in (dict(size=(844, 390)), dict(fails=("making.js",))):
        with page(**more) as p:
            assert not p.evaluate("document.documentElement.classList.contains('moves')") and not p.locator("#play").is_visible() and not p.locator("#go").is_visible()
            assert len(p.evaluate(SEEN)) == 16 and all(e.is_visible() for e in p.locator(".tells h2").all())
            tops = p.evaluate("[...document.querySelectorAll('.board, .tells h2')].map(e => e.getBoundingClientRect().top)")
            assert tops == sorted(tops) and tops[-1] > tops[0] + 500


def test_without_a_script_all_of_it_can_be_read():
    with page(script=False) as p:
        for part in re.findall(r"<(?:h1|h2|h3|h4|p|li|dt|b)[ >].*?(?=</|<br>)", re.sub(r"<!--board-->.*?<!--/board-->", "", PAGE, flags=re.S), re.S):
            words = plain(part)
            if len(words) > 3 and "Your visit" not in words and "visit so far" not in words and "stays in this browser" not in words:
                assert p.get_by_text(words[:30], exact=False).first.is_visible(), words
        assert p.locator(".board [id^=b-]").count() == 17 and p.locator("#b-question").is_visible() and p.locator(".by-head").first.is_visible() and p.locator(".by-code").first.is_visible() and p.locator("#brief").is_visible() and not p.locator("#play").is_visible()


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
