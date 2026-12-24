#!/usr/bin/env python3
"""Tests for the addresses on a page: every card, spec, slice and workflow has one, and it leads there for good. Run: python3 tests/test_links.py  (or pytest tests/). They need Node."""
import contextlib
import copy
import io
import json
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "reference"), str(ROOT / "tests")]
import gate as G  # noqa: E402
import layout as L  # noqa: E402
import model as M  # noqa: E402
from made_up_board import OUTLINES  # noqa: E402

DEMO = {f"{n}.md": (ROOT / "examples" / "order-demo" / f"{n}.md").read_text(encoding="utf-8") for n in ("order", "restaurant", "courier")}
MADE_UP = {f"{n}.md": M.write(M.parse(t)) for n, t in OUTLINES.items()}
# For each case, every address of the board as it was and where it leads on the board as it is now: [the address, what it was made for, what it leads to, what the page says, whether it says gone].
FOLLOW = r"""require(process.argv[1]);
const { assemble, area, whereTo } = globalThis.eventModel, KINDS = ['event', 'command', 'view', 'screen', 'caller', 'processor'];
const bare = s => s.replace(/ł/gi, 'l').normalize('NFKD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
const read = files => { const all = files.map(([file, text]) => text === null ? { file, region: file.slice(0, -3), lost: `${file} can’t be read (404)` } : { file, text }), regions = assemble(all); return [regions, all.filter(r => r.lost)]; };
const tell = (r, i, page, t) => t ? [i, page, t.kind || null, t.name ?? t.title, t.moment ? r.m.workflows.flatMap(w => w.moments).indexOf(t.moment) : null, t.kind === 'event' ? t.moment.events.findIndex(e => e.name === t.name) : null] : [i, page ?? null, null, null, null, null];
for (const c of JSON.parse(require('fs').readFileSync(0, 'utf8'))) {
  const [was, bad] = read(c.was), [now, missing] = read(c.now); if (bad.length) throw new Error(bad[0].lost);
  const lead = link => { const to = whereTo(link, now, missing); return to && [tell(now[to.i], to.i, to.page, to.thing), to.said || '', !!to.gone]; };
  if (c.links) { console.log(JSON.stringify(c.links.map(lead))); continue; }
  console.log(JSON.stringify(was.flatMap((r, i) => {
    const things = [...r.g.cards.filter(n => KINDS.includes(n.kind)).map(n => ['card', n]), ...r.g.specs.map(s => ['spec', s]), ...r.g.slices.map(s => ['slice', s]), ...r.g.chapters.map(s => ['chapter', s])], times = {};
    const old = s => { times[s] = (times[s] || 0) + 1; return times[s] > 1 ? `${s}-${times[s]}` : s; };      // as the page made them before 0.50, for cards and specs
    return things.filter(([page]) => !c.old || ['card', 'spec'].includes(page)).map(([page, t]) => { const link = (was.length > 1 ? (c.old ? bare : area)(r.m.region) + '--' : '') + (c.old ? old(bare(`${t.kind || 'spec'}-${t.name ?? t.title}`)) : t.id); return [link, tell(r, i, page, t), ...(lead(link) || [null, '', false])]; });
  })));
}
"""


def follow(*cases):
    """[(files before, files after, links or None, whether the addresses are made the old way)] -> the rows of each."""
    sent = [{"was": list(was.items()), "now": list(now.items()), "links": links, "old": old} for was, now, links, old in ((*c, None, False)[:4] if len(c) < 4 else c for c in cases)]
    out = subprocess.run(["node", "-e", FOLLOW, str(ROOT / "reference" / "page" / "page.js")], input=json.dumps(sent), capture_output=True, text=True, encoding="utf-8")
    assert out.returncode == 0, out.stderr[-1500:]
    return [json.loads(line) for line in out.stdout.splitlines()]


def lead(files, *links):
    """Where these links lead on a board: [([domain, page, kind, name, ...], what the page says, whether it says gone)], None for what is no address."""
    return follow((files, files, list(links)))[0]


def saved(files, name, text, remove=(), leave=()):
    """The board after a real save of one outline with this text, and what the save had to say of names in doubt."""
    d = pathlib.Path(tempfile.mkdtemp())
    try:
        for n, t in files.items():
            (d / n).write_text(t, encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()):
            M.page(d / "b", [d / n for n in files])
        shutil.copy(d / "b" / name, d / "was.md")
        (d / "b" / name).write_text(text, encoding="utf-8")
        unsure = M.save(d / "b" / name, d / "was.md", "test", remove, leave)[-1]
        return {**files, name: (d / "b" / name).read_text(encoding="utf-8")}, unsure
    finally:
        shutil.rmtree(d)


def meant(files, name, text, remove=()):
    """The same by someone who means it: what the gate asks for is named, once."""
    try:
        return saved(files, name, text, remove)
    except SystemExit as err:
        loose = re.findall(r'`--open "<name>"` for a name that is to stay so for now \((.*)\)', str(err))
        return saved(files, name, text, [*remove, *re.findall(r"^- \w+ '(.+?)'", str(err), re.M)], M.split_list(loose[0]) if loose else ())


def numbered(files):
    """The models of a board with a number on every moment, to know each again after a change."""
    models = {n: M.parse(t) for n, t in files.items()}
    for n, m in models.items():
        for k, mo in enumerate(mo for w in m["workflows"] for mo in w["moments"]):
            mo["no"] = f"{n} {k}"
    return models


def text_of(m):
    m = copy.deepcopy(m)
    for w in m["workflows"]:
        for mo in w["moments"]:
            mo.pop("no", None)
    return M.write(m)


def judge(was, now, rows, twice=False):
    """The addresses that lead elsewhere than to the same moment's card, and those that say gone while the moment is there. `was`, `now`: the models with their numbers. `twice`: one
    event may stand on two domains' timelines, and either will do."""
    place = lambda models: [[mo["no"] for w in m["workflows"] for mo in w["moments"]] for m in models.values()]
    before, after, off = place(was), place(now), []
    there = {no for ids in after for no in ids}
    for link, (i, page, kind, name, at, part), to, said, gone in rows:
        if page == "card" and before[i][at] in there:
            if gone or not to or not (twice and to[2:4] == [kind, name]) and (after[to[0]][to[4]] != before[i][at] or (to[2], to[5]) != (kind, part)):
                off.append((link, to, said))
        elif page == "card" and not gone and to[3] != name:           # its own is gone: another place of the same thing will do
            off.append((link, to, said))
    return off


def node():
    if shutil.which("node"):
        return True
    print("     (no node here: the addresses weren't checked)")


# ---- what an address is --------------------------------------------------
def test_every_address_is_one_of_a_kind_and_leads_back():
    if not node():
        return
    one = {"order.md": DEMO["order.md"]}
    for files in (DEMO, one, MADE_UP):
        rows, = follow((files, files))
        cards = [link for link, (_, page, *_), *_ in rows if page in ("card", "spec")]
        assert len(cards) > 50 and len(set(cards)) == len(cards) and all(re.fullmatch(r"[a-z0-9-]+", link) for link in cards)      # claude.ai passes no other letters on
        assert [r for r in rows if r[3] or r[4] or (r[1] != r[2] if r[1][1] in ("card", "spec") else r[1][:4] != r[2][:4])] == []
    rows, = follow((DEMO, DEMO))
    links = [r[0] for r in rows]
    for link in ("order--event-orderplacedevent--place-an-order", "order--spec-a-customer-places-an-order--place-an-order", "order--view-ordermodel--see-my-orders--2", "courier--slice-create-a-shipment", "courier--workflow-deliver-a-shipment"):
        assert link in links, link


def test_an_address_from_before_050_leads_to_the_same_card():
    """Those are in tickets and chats already: `event-order-placed-2`, the second one along the timeline, with no word on where it stood."""
    if not node():
        return
    for files in (DEMO, {"order.md": DEMO["order.md"]}, MADE_UP):
        rows, = follow((files, files, None, True))
        assert len(rows) > 50 and [r for r in rows if r[1] != r[2] or r[3]] == [], [r for r in rows if r[1] != r[2] or r[3]][:3]
    assert any(re.search(r"-\d$", r[0]) for r in follow((DEMO, DEMO, None, True))[0])


def test_a_domain_has_an_address_of_its_own():
    """The page gives it out while nothing is lit on a timeline. It leads there also when the domain is called like a card, got another name, or starts with a word that claude.ai keeps for itself."""
    if not node():
        return
    outline = lambda name: f"# {name}\n- events: {name}\n\n## Keep\n\n- status: 2 The Plot\n\n- event Thing kept in {name}\n"
    names = {"Event store": "event-store", "View models": "view-models", "Comment moderation": "the-comment-moderation", "Shop": "shop", "\u0417\u0430\u043a\u0430\u0437\u044b": M.in_address("\u0417\u0430\u043a\u0430\u0437\u044b")}
    files = {f"{i}.md": outline(name) for i, name in enumerate(names)}
    assert lead(files, *names.values()) == [[[i] + [None] * 5, "", False] for i in range(len(names))]
    renamed = {**files, "3.md": outline("Front") + "\n# Log\n\n- formerly Shop \u2192 Front\n"}
    assert [to[0] for to, *_ in lead(renamed, "shop", "front")] == [3, 3]
    for name, link in [*names.items(), ("Front", "shop")]:            # and an agent that is given the link learns what it is
        try:
            raise AssertionError(M.match(M.parse(renamed["3.md"] if name == "Front" else outline(name)), "#" + link))
        except SystemExit as err:
            assert str(err) == f"'#{link}' is the whole domain, {name}. `brief` says what is in it.", err


def test_part_of_an_address_is_enough():
    """A person or an agent who writes one by hand needn't know it all."""
    if not node():
        return
    placed = [0, "card", "event", "OrderPlacedEvent", 0, 0]
    got = lead(DEMO, "order--event-orderplacedevent", "event-orderplacedevent", "Order--Event-OrderPlacedEvent", "courier", "order--slice-accept-the-order--whatever", "order--view-ordermodel--see-my-orders--9")
    assert [g[0] for g in got[:3]] == [placed] * 3 and got[3][0] == [2, None, None, None, None, None] and got[4][0][:4] == [0, "slice", None, "Accept the order"] and got[5][0][3] == "OrderModel" and not any(g[1] or g[2] for g in got)
    assert lead(DEMO, "", "hello", "comment-12", "order--hello", "settings", "%20", "constructor") == [None] * 7      # these are none, and nobody is told anything


def test_a_link_written_by_hand_may_split_a_name_or_join_it():
    """`OrderPlacedEvent` is one word in an address too. Whoever writes one splits it, or joins what the board writes apart. It isn't gone for that: the nearest name is shown, and said."""
    if not node():
        return
    near = "The nearest name to \u201c{}\u201d is \u201c{}\u201d.".format
    placed, slice_ = [0, "card", "event", "OrderPlacedEvent", 0, 0], [0, "slice", None, "Accept the order"]
    for link, to, said in (
            ("order--event-order-placed-event", placed, near("order placed event", "OrderPlacedEvent")),
            ("order--event-order-placed-event--place-an-order", placed, near("order placed event", "OrderPlacedEvent")),
            ("event-order-placed-event-1", placed, near("order placed event", "OrderPlacedEvent")),
            ("or-der--event-orderplacedevent--placeanorder", placed, ""),      # the thing goes by its own name: nothing to say
            ("order--slice-accepttheorder", slice_, near("accepttheorder", "Accept the order")),
            ("order--spec-a-placedorder-is-accepted", [0, "spec", None, "A placed order is accepted"], near("a placedorder is accepted", "A placed order is accepted"))):
        ((got, told, gone),) = lead(DEMO, link)
        assert (got[:len(to)], told, gone) == (to, said, False), (link, got, told, gone)
    rows = [r for r in follow((DEMO, DEMO))[0] if r[1][1] == "card"]    # the slice in it as well: that says which of several is meant
    other = lambda name: name.replace("-", "") if "-" in name else name[:3] + "-" + name[3:]
    for spelt in (lambda domain, card, at, *no: [domain, card, other(at), *no], lambda domain, card, at, *no: [other(domain), re.sub(r"(?<=-).+", lambda n: other(n[0]), card, count=1), other(at), *no]):
        got = lead(DEMO, *("--".join(spelt(*r[0].split("--"))) for r in rows))
        assert [(r[0], g) for r, g in zip(rows, got) if g[0] != r[1]] == []
    assert len({tuple(r[1][:4]) for r in rows}) < len(rows) - 10
    (to, said, gone), = lead(DEMO, "order--event-nothing-here--placeanorder")
    assert gone and to[:4] == [0, "slice", None, "Place an order"] and said.endswith("This is the slice it stood in.")
    shop = {f"{n.lower().replace(' ', '-')}.md": f"# {n}\n- events: {n}\n\n## Sell\n\n- status: 2 The Plot\n\n- event Card sold\n" for n in ("Gift cards", "LoyaltyCards")}
    assert [(to[0], to[3], said) for to, said, _ in lead(shop, "giftcards", "loyalty-cards", "giftcards--event-card-sold", "loyalty-cards--event-cardsold--sell")] == [
        (0, None, ""), (1, None, ""), (0, "Card sold", ""), (1, "Card sold", near("cardsold", "Card sold"))]      # a domain as well
    bare = lambda n: re.sub(r"[^a-z0-9]+", "-", n.lower()).strip("-")
    apart, close = lambda n: bare(re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", n)), lambda n: bare(n).replace("-", "")
    for files in (DEMO, MADE_UP):
        for at, m in enumerate(map(M.parse, files.values())):
            names = [(kind, n) for n, kinds in names_in(m).items() for kind in kinds - {"placeholder"} if n != "???"]
            links = [f"{bare(m['region'])}--{kind}-{as_(n)}" for kind, n in names for as_ in (apart, close)]
            for link, (to, said, gone) in zip(links, lead(files, *links)):
                kind, name = names[links.index(link) // 2]
                assert not gone and to[0] == at and (to[3] == name or bare(to[3]) in link) and (said == "") == link.endswith("-" + bare(to[3])), (link, to, said)


def test_the_name_itself_comes_before_one_with_the_same_letters():
    if not node():
        return
    text = "# Shop\n- people: Clerk\n- events: Shop\n- third parties: Till\n\n## Buy\n\n- status: 2 The Plot\n\n- event OrderPlaced\n- event order.placed (Till)\n- event Version 12\n- event Version 1\n- event Version 1.2\n"
    links = ["event-order-placed--buy", "event-order-placed", "event-orderplaced", "event-version-1-2--buy", "event-version-12", "event-version12"]
    assert [(to[3], said) for to, said, _ in lead({"s.md": text}, *links)] == [("order.placed", ""), ("order.placed", ""), ("OrderPlaced", ""), ("Version 1.2", ""), ("Version 12", ""), ("Version 12", "The nearest name to \u201cversion12\u201d is \u201cVersion 12\u201d.")]
    less = text.replace("- event order.placed (Till)\n", "").replace("- event Version 1.2\n", "")
    (one, said, gone), (other, told, lost) = lead({"s.md": less}, "event-order-placed--buy", "event-version-1-2--buy")
    assert one[3] == "OrderPlaced" and said == "The nearest name to \u201corder placed\u201d is \u201cOrderPlaced\u201d." and not gone      # the one it was made for is gone: that isn't passed over in silence
    assert lost and told == "The event \u201cversion 1 2\u201d isn\u2019t on this board any more. This is the workflow it stood in." and other[1] == "chapter"      # 1.2 isn't 12
    was = text + "\n# Log\n- formerly OrderTaken \u2192 OrderPlaced\n"
    (to, said, gone), = lead({"s.md": was}, "event-order-taken")
    assert to[3] == "OrderPlaced" and said == "\u201cOrderTaken\u201d is called \u201cOrderPlaced\u201d now." and not gone
    told_in_a_spec = DEMO["order.md"].replace("  - event OrderRejectedEvent {orderId: o-17}\n", "")
    (to, said, gone), = lead({"order.md": told_in_a_spec}, "event-order-rejected-event")
    assert to[1] == "spec" and said == "\u201cOrderRejectedEvent\u201d has no card on the timeline any more. This spec tells it." and not gone
    both = told_in_a_spec.replace("OrderPlacedEvent", "order rejected event")      # told in a spec alone under its own name, and another on the timeline with its letters
    assert [(g[0][1], g[0][3]) for g in lead({"order.md": both}, "event-orderrejectedevent", "event-order-rejected-event")] == [(to[1], to[3]), ("card", "order rejected event")]
    m, alone = M.parse(was), M.parse(less)                            # the script follows links the same way, and takes the words of a name as well
    assert [M.match(m, x)[1] for x in ("event-order-placed", "OrderPlaced", "shop--event-orderplaced--buy", "event-order-taken", "version12", "event-version-1-2", "event-version-1-3", "event-version12-2")] == [
        "order.placed", "OrderPlaced", "OrderPlaced", "OrderPlaced", "Version 12", "Version 1.2", "Version 1", "Version 12"]
    assert M.show(m, "event-order-taken").startswith("'OrderTaken' is called 'OrderPlaced' now.") and M.show(alone, "order placed") == M.show(alone, "event-order-placed") == M.show(alone, "OrderPlaced")
    try:
        raise AssertionError(M.match(m, "order placed"))
    except SystemExit as err:
        assert str(err) == "'order placed' could be: OrderPlaced (event); order.placed (event)"
    short = M.parse(less + "\n# Log\n- formerly OrderPlaced again \u2192 OrderPlaced\n- formerly Order placed \u2192 OrderPlaced\n")
    for asked, told in (("OrderPlaced again", "'OrderPlaced again'"), ("order placed", "'Order placed'"), ("shop--event-order-placed--buy", "'Order placed'"), ("order pla-ced again", "'OrderPlaced again'")):
        assert M.show(short, asked).startswith(told + " is called 'OrderPlaced' now."), asked      # though the old name holds the new one, or has its letters
    assert M.show(short, "OrderPlaced") == M.show(short, "event-orderplaced") == M.show(short, "orderpla-ced") == M.show(alone, "OrderPlaced")
    for link in ("shop--event-gone--buy", "event"):
        try:
            raise AssertionError(M.match(m, link))                    # the workflow it stood in isn't what the link was for
        except SystemExit as err:
            assert str(err).startswith(f"Nothing in Shop is called '{link}'."), err
    twins = {"s.md": "# Shop\n- events: Shop\n\n## Sell\n\n### Take order\n- event Order taken\n\n### TakeOrder\n- event Order taken\n"}
    rows, = follow((twins, twins))
    assert [r[0] for r in rows if r[1][1] == "card"] == ["event-order-taken--take-order", "event-order-taken--takeorder"] and [r for r in rows if r[1] != r[2] or r[3]] == []


def test_the_nearest_of_that_name_is_meant():
    """One name can stand in several places, on a view and on a screen, and in the domain that records an event and those that take it in."""
    if not node():
        return
    # Without a domain in it, from the time when the board had one: the event where it is stored, and not where another domain takes it in, though that comes first on the board.
    (to, *_), (other, *_) = lead(DEMO, "event-shipmentassignedevent", "event-orderplacedevent--a-slice-that-was-split")
    assert "- event ShipmentAssignedEvent (Courier)" in DEMO["order.md"] and to[:4] == [2, "card", "event", "ShipmentAssignedEvent"] and other[:4] == [0, "card", "event", "OrderPlacedEvent"]
    plot = "# Shop\n- people: Clerk\n- events: Shop\n\n## Buy\n\n- status: 5 Identify Outputs\n\n- event Basket opened\n- event Basket closed\n\n## Return\n\n- status: 5 Identify Outputs\n\n- event Return asked\n- event Basket opened\n"
    first, second = [r[0] for r in follow(({"s.md": plot}, {"s.md": plot}))[0] if "basket-opened" in r[0]]
    assert (first, second) == ("event-basket-opened--buy", "event-basket-opened--return")
    sliced = plot.replace("- event Basket opened\n- event Basket closed\n", "### Open a basket\n- event Basket opened\n\n### Close it\n- event Basket closed\n").replace("- event Return asked\n- event Basket opened\n", "### Ask\n- event Return asked\n\n### Open again\n- event Basket opened\n")
    got = follow(({"s.md": plot}, {"s.md": sliced}, [first, second]))[0]
    assert [g[0][4] for g in got] == [0, 3] and not any(g[1] or g[2] for g in got)      # the workflow it stood in says which, now that there are slices
    half = plot.replace("- event Basket opened\n- event Basket closed\n", "### Open a basket\n- event Basket opened\n\n### (not sliced yet)\n- event Basket opened\n- event Basket closed\n")
    assert follow(({"s.md": plot}, {"s.md": half}, [first]))[0][0][0][4] == 1      # the one that still has no slice
    look = plot + "- view Baskets\n  - from Basket opened\n  - screen Baskets (Clerk)\n"
    ((to, said, gone),) = lead({"s.md": look.replace("- view Baskets\n", "- view Open baskets\n")}, "view-baskets--return")
    assert gone and to[:4] == [0, "chapter", None, "Return"], to      # the screen of that name is another thing
    assert lead({"s.md": look}, "command-baskets--return")[0][0][:4] == [0, "card", "view", "Baskets"]      # it has become a view: that one is
    store = {"s.md": plot, "e.md": "# Event store\n- events: Event store\n\n## Keep\n\n- status: 2 The Plot\n\n- event Store opened\n- event Store\n"}
    got = lead(store, "event-store--event-store-opened--keep", "event-store--keep", "event-store", "shop--event-basket-closed")
    assert [g[0][:4] for g in got] == [[1, "card", "event", "Store opened"], [1, "card", "event", "Store"], [1, "card", "event", "Store"], [0, "card", "event", "Basket closed"]], got      # a domain that is called like a card


def test_names_in_any_script_have_addresses_of_their_own():
    if not node():
        return
    text = "# \u0417\u0430\u043a\u0430\u0437\u044b\n- events: \u0417\u0430\u043a\u0430\u0437\u044b\n\n## \u041f\u0440\u043e\u0434\u0430\u0436\u0430\n\n- status: 2 The Plot\n\n- event \u0417\u0430\u043a\u0430\u0437 5 \u0441\u043e\u0437\u0434\u0430\u043d\n- event \u0417\u0430\u043a\u0430\u0437 5 \u043e\u043f\u043b\u0430\u0447\u0435\u043d\n" \
           "- event Zam\u00f3wienie z\u0142o\u017cone\n- event \u5df2\u4e0b\u5355\n- event ???\n- event !!!\n"
    files = {"a.md": text, "b.md": "# Comment moderation\n- events: Comments\n\n## Look\n\n- event Comment hidden\n"}
    rows, = follow((files, files))
    links = [r[0] for r in rows]
    assert len(set(links)) == len(links) and all(re.fullmatch(r"[a-z0-9-]+", x) for x in links) and [r for r in rows if r[1] != r[2]] == []
    assert any("--event-zamowienie-zlozone--" in x for x in links) and "the-comment-moderation--event-comment-hidden--look" in links      # claude.ai keeps #comment-\u2026 for its own use
    more = {**files, "a.md": text.replace("- event \u0417\u0430\u043a\u0430\u0437 5 \u0441", "- event \u0427\u0435\u0440\u043d\u043e\u0432\u0438\u043a\n- event \u0417\u0430\u043a\u0430\u0437 5 \u0441")}
    rows, = follow((files, more))
    assert [r for r in rows if r[1][3] not in ("???", "!!!") and r[1][:4] != r[2][:4]] == []      # one more before them changes nothing
    m = M.parse(text)
    for link in ("event", "event-"):
        try:
            raise AssertionError(M.match(m, link))                    # what has no letters isn't meant by its kind alone
        except SystemExit as err:
            assert str(err).startswith(f"Nothing in \u0417\u0430\u043a\u0430\u0437\u044b is called '{link}'."), err
    assert M.match(m, next(x for x in links if x.endswith("--2") is False and "-5-" in x)) == ("event", "\u0417\u0430\u043a\u0430\u0437 5 \u0441\u043e\u0437\u0434\u0430\u043d")      # the script makes the same ones


# ---- what a change does to it --------------------------------------------
def names_in(m, every=1):
    kinds = {}
    for kind, name, _ in G.things(m):
        if kind in ("workflow", "slice", "spec", *G.ELEMENTS, *G.ACTORS):
            kinds.setdefault(name, set()).add(kind)
    return dict(sorted(kinds.items())[::every])


def test_a_new_name_leaves_every_address_working():
    """Changed by `rename`, or by hand in every place, or in one heading alone: whoever comes with the old name gets there, and is told the new one."""
    if not node():
        return
    cases, seen, models = [], [], numbered(DEMO)
    for f, m in models.items():
        for name, kinds in [*names_in(m, 3).items(), (m["region"], {"domain"})]:
            tries = [M.with_name(m, name, "Something else")[0]] + [M.with_name(m, name, "Something else", kind)[0] for kind in kinds if len(kinds) > 1]
            if kinds != {"spec"}:
                tries.append({**tries[0], "formerly": M.rename(M.parse(DEMO[f]), name, "Something else")[0]["formerly"]})
            for new in tries:
                after, unsure = meant(DEMO, f, text_of(new))
                assert unsure == [], (name, unsure)
                cases.append((DEMO, after))
                seen.append((name, kinds, {**models, f: new}))
    assert len(cases) > 80
    for (name, kinds, now), rows in zip(seen, follow(*cases)):
        assert judge(models, now, rows) == [], (name, judge(models, now, rows)[:3])
        for link, was, to, said, gone in rows:
            renamed = to[3] == "Something else" and was[3] == name
            assert not gone and (renamed or to[3] == was[3]) and said == (f"\u201c{name}\u201d is called \u201cSomething else\u201d now." if renamed else ""), (name, link, to, said)


def test_steps_that_come_go_or_move_leave_the_others_addresses():
    if not node():
        return
    cases, seen = [], []
    for files, f in ((DEMO, "order.md"), (DEMO, "restaurant.md"), (MADE_UP, "stock.md")):
        models = numbered(files)
        m = models[f]
        again = copy.deepcopy(m)                                      # the same views and screens once more, in front of all the others
        again["workflows"][0]["moments"][:0] = [{**copy.deepcopy(mo), "no": f"new {k}", "slice": "Look beforehand", "fed_by": []} for k, mo in enumerate([mo for w in m["workflows"] for mo in w["moments"] if mo.get("view")][:4])]
        tries = [(again, ())]
        for name in [n for n, kinds in names_in(m).items() if "slice" in kinds][::3]:
            mine = lambda mo: mo.get("slice") == name
            moved = copy.deepcopy(m)
            own = [mo for w in moved["workflows"] for mo in w["moments"] if mine(mo)]
            for w in moved["workflows"]:
                w["moments"] = [mo for mo in w["moments"] if not mine(mo)]
            left = copy.deepcopy(moved)
            moved["workflows"][-1]["moments"][:0] = own
            for x in moved.get("findings", []):
                if x.get("slice") == name or x.get("on") in {n for mo in own for n in M.names_of(mo)}:
                    x["workflow"] = moved["workflows"][-1]["name"]
            left["specs"] = [s for s in left.get("specs", []) if s["slice"] != name]
            still = {n for w in left["workflows"] for mo in w["moments"] for n in M.names_of(mo)}
            left["findings"] = [x for x in left.get("findings", []) if x.get("slice") != name and (not x.get("on") or x["on"] in still)]
            tries += [(moved, ()), (left, (name,))]
        for new, remove in tries:
            cases.append((files, meant(files, f, text_of(new), remove)[0]))
            seen.append((models, {**models, f: new}))
    assert len(cases) > 20
    gone = 0
    for (was, now), rows in zip(seen, follow(*cases)):
        assert judge(was, now, rows) == [], judge(was, now, rows)[:3]
        gone += sum(r[4] for r in rows)
        assert all("any more." in r[3] for r in rows if r[4])
    assert gone > 20


def test_domains_that_join_part_or_come_later():
    if not node():
        return
    models = numbered(DEMO)
    def check(was, now, texts=None):
        a, b = ({n: text_of(m) for n, m in x.items()} for x in (was, now))
        rows, = follow((a, texts or b))
        assert judge(was, now, rows, twice=True) == [], judge(was, now, rows, twice=True)[:3]
        return [r[0] for r in rows if r[4]]
    assert check({"order.md": models["order.md"]}, models) == []       # links from the time when the board had one domain
    gone = check(models, {"order.md": models["order.md"]})             # and from when it had several
    assert len(gone) > 50 and not any(link.startswith("order--") for link in gone)
    joined = L.merge([models["order.md"], models["courier.md"]], "Sales")
    assert joined["formerly"] == {"Order": ["Sales"], "Courier": ["Sales"]}
    assert check(models, {"order.md": joined, "restaurant.md": models["restaurant.md"]}) == []
    assert check(models, {"order.md": L.merge([joined, models["restaurant.md"]], "Food")}) == []
    old, new = copy.deepcopy(models["courier.md"]), copy.deepcopy(models["courier.md"])      # one workflow becomes a domain of its own
    part = old["workflows"].pop(0)
    new.update(region="Couriers", workflows=[part])
    for m in (old, new):
        mine = {mo.get("slice") for w in m["workflows"] for mo in w["moments"]}
        m["specs"], m["findings"] = [s for s in m["specs"] if s["slice"] in mine], []
    assert check({**models, "courier.md": {**models["courier.md"], "findings": []}}, {**models, "courier.md": old, "couriers.md": new}) == []


def test_many_changes_in_a_row():
    """An address is as old as the ticket it stands in. It outlives every save after it, even one that loses the Log."""
    if not node():
        return
    files, now = dict(DEMO), numbered(DEMO)
    first = now
    def step(f, m, lose=False):
        nonlocal files, now
        text = text_of(m)
        files, _ = saved(files, f, text.split("\n# Log\n")[0] + "\n" if lose else text)
        now = {**now, f: {**m, "formerly": M.parse(files[f]).get("formerly", {})}}
    m = lambda f="order.md": now[f]
    step("order.md", M.with_name(m(), "OrderAcceptedEvent", "Order taken")[0])
    step("order.md", M.with_name(m(), "Accept the order", "Take the order", "slice")[0])      # its processor keeps the old name
    step("order.md", M.with_name(m(), "Accept the order", "Take it")[0], lose=True)
    step("order.md", M.with_name(m(), "Take the order", "Take on the order", "slice")[0])
    step("order.md", M.with_name(M.with_name(m(), "Order taken", "Order taken on")[0], "AcceptOrderCommand", "Take on order")[0])
    step("order.md", {**m(), "region": "Sales"}, lose=True)
    step("order.md", M.with_name(m(), "Order a meal and have it delivered", "Sell a meal", "workflow")[0])
    step("courier.md", M.with_name(m("courier.md"), next(s["title"] for s in m("courier.md")["specs"]), "It works", "spec")[0])
    rows, = follow((DEMO, files))
    assert judge(first, now, rows) == [] and not any(r[4] for r in rows), judge(first, now, rows)[:3]
    told = {r[0]: r[3] for r in rows}
    assert told["order--event-orderacceptedevent--accept-the-order"] == "\u201cOrderAcceptedEvent\u201d is called \u201cOrder taken on\u201d now."
    assert told["order--slice-accept-the-order"] == "\u201cAccept the order\u201d is called \u201cTake on the order\u201d now." and told["order--processor-accept-the-order--accept-the-order"] == "\u201cAccept the order\u201d is called \u201cTake it\u201d now."
    assert told["order--spec-a-placed-order-is-accepted--accept-the-order"] == "" == told["order--event-orderplacedevent--place-an-order"]


# ---- when it leads to nothing --------------------------------------------
def test_an_address_that_leads_nowhere_says_so():
    if not node():
        return
    files, one = DEMO, {"order.md": DEMO["order.md"]}
    slice_ = [0, "slice", None, "Accept the order", None, None]
    for board, link, to, said in (
            (files, "order--event-order-taken--accept-the-order", slice_, "The event \u201corder taken\u201d isn\u2019t on Order\u2019s timeline any more. This is the slice it stood in."),
            (one, "event-order-taken--accept-the-order", slice_, "The event \u201corder taken\u201d isn\u2019t on this board any more. This is the slice it stood in."),
            (files, "order--spec-nothing-of-that-name--accept-the-order", slice_, "The spec \u201cnothing of that name\u201d isn\u2019t on Order\u2019s timeline any more. This is the slice it stood in."),
            (files, "order--processor-do-it--order-a-meal-and-have-it-delivered", [0, "chapter", None, "Order a meal and have it delivered", None, None], "The automation \u201cdo it\u201d isn\u2019t on Order\u2019s timeline any more. This is the workflow it stood in."),
            (files, "order--slice-gone", [0, None, None, None, None, None], "The slice \u201cgone\u201d isn\u2019t on Order\u2019s timeline any more."),
            (files, "event-order-taken", [-1, None, None, None, None, None], "The event \u201corder taken\u201d isn\u2019t on this board any more."),
            (files, "sales--event-order-taken--sell", [-1, None, None, None, None, None], "The event \u201corder taken\u201d isn\u2019t on this board any more."),
            ({**files, "courier.md": None}, "courier--event-shipmentcreatedevent--create-a-shipment", [-1, None, None, None, None, None], "This link leads to courier, and its outline can\u2019t be read.")):
        (got,), = follow((DEMO, board, [link]))
        assert got == [to, said, True], (link, got)
    drawn = "  - event OrderRejectedEvent {orderId: o-17}\n"                # an alternative outcome moves from the timeline into its scenario
    assert DEMO["order.md"].count(drawn) == 1
    ((to, said, gone),), = follow((DEMO, {**DEMO, "order.md": DEMO["order.md"].replace(drawn, "")}, ["order--event-orderrejectedevent--reject-the-order"]))
    assert to[:4] == [0, "spec", None, "A placed order is rejected"] and said == "\u201cOrderRejectedEvent\u201d has no card on the timeline any more. This spec tells it." and not gone


def test_an_event_that_came_in_the_place_of_another_is_not_taken_for_it():
    """The script can't tell a new name from another thing. It asks whoever made the change, and until then the link says that the event is gone."""
    if not node():
        return
    m = numbered(DEMO)["order.md"]
    slice_ = next(mo for w in m["workflows"] for mo in w["moments"] if mo.get("command") == "MarkOrderAsPayedCommand")
    text = text_of(m).replace("MarkOrderAsPayedCommand {orderId: o-17}", "Write it off {note: lost}").replace("OrderPayedEvent {orderId: o-17}", "Loss booked {loss: 12}").replace("MarkOrderAsPayedCommand", "Write it off").replace("OrderPayedEvent", "Loss booked")
    assert slice_["slice"] == "Mark the order as paid" and text != DEMO["order.md"]
    lost = [f"{n}.orderId" for n in ("MarkOrderAsPayedCommand", "OrderPayedEvent")]
    after, unsure = saved(DEMO, "order.md", text, remove=lost)
    assert [t[1:] for t in unsure] == [("MarkOrderAsPayedCommand", "Write it off"), ("OrderPayedEvent", "Loss booked")]
    link = "order--event-orderpayedevent--mark-the-order-as-paid"
    ((to, said, gone),), = follow((DEMO, after, [link]))
    assert gone and to[3] == "Mark the order as paid", (to, said)
    text += "" if "\n# Log\n" in text else "\n# Log\n"
    after, unsure = saved(DEMO, "order.md", text + "- formerly OrderPayedEvent \u2192 Loss booked\n- formerly MarkOrderAsPayedCommand \u2192 Write it off\n", remove=["Write it off.orderId", "Loss booked.orderId"])
    ((to, said, gone),), = follow((DEMO, after, [link]))
    assert unsure == [] and not gone and to[3] == "Loss booked" and said == "\u201cOrderPayedEvent\u201d is called \u201cLoss booked\u201d now."


if __name__ == "__main__":
    failed = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print("ok  ", name)
            except AssertionError as err:
                failed += 1
                print("FAIL", name, str(err)[:900])
    sys.exit(1 if failed else 0)
