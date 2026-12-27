#!/usr/bin/env python3
"""Tests of the page in a browser: nothing is cut off, a timeline opens at its start, every row of the Contents leads to its card, the board moves no further than it has to, the columns beside it leave it its room and it follows when that changes, Focus draws just what is picked, a journey through several domains as one picture, and brings back the whole timeline as it was,
each of the five questions in PRODUCT.md gets its answer within two clicks, the page says of slices and events what model.py tells agents, no panel loses what it showed, a heading beside the board can be told from a name, all that *Try it* offers can be done just as its words say, and no number in LIMITS gets worse. Run: python3 tests/test_page.py  (or pytest tests/).

They open the example and the made-up shop, walk through every domain of both, and print the numbers as a table; some also open the small odd boards of test_model.py, a library with everything rare that a journey through several domains can have, and an insurer's claims, where the first example that comes to hand would be a bad one. They need Playwright, and its Chromium or another Chrome that CHROME names:

    pip install playwright==1.65.3 && playwright install chromium

The page's typefaces come from Google Fonts. Where that can't be reached, FONTS names a folder with npm's copies, which are the same every time:

    npm install --prefix fonts @fontsource/barlow@5.3.1 @fontsource/barlow-semi-condensed@5.3.1
    FONTS=fonts/node_modules/@fontsource python3 tests/test_page.py

The limits were measured with these versions, and .github/workflows/test.yml has the same. With others, some numbers can differ a little.
"""
import atexit
import collections
import contextlib
import functools
import http.server
import json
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
sys.path[:0] = [str(ROOT / "reference"), str(ROOT / "tests")]
import model as M  # noqa: E402
from made_up_board import OUTLINES, asks, does, hears, serves, shows  # noqa: E402
from test_model import PAYMENTS, SHOP, several  # noqa: E402

EXAMPLE = [ROOT / "examples" / "order-demo" / f"{n}.md" for n in ("order", "restaurant", "courier")]
FONTS = os.environ.get("FONTS") and pathlib.Path(os.environ["FONTS"]).resolve()
SIZES = ((1440, 900), (1920, 1080))
TWO = ("example", "shop")

# What is to get better on the page, as it is today. Today's numbers are limits: a change may make them better, never worse. Whoever makes one better puts the new number here, up to its goal.
# "none" and "at most" want a number down, "all" and "at least" want it up. Where it depends on the window, there is a limit for each.
# The steps: 3 names that stay in view, 4 say to people what agents are told, 5 an overview of one timeline, where Fit shows the slice map of whatever is too long to be read as a whole, 5b Focus, which draws only what is picked, 6 more room for the board, 7 contrast, marks and keyboard, 8 type and wording.
LIMITS = {  # what: (step, the limit at 1440 × 900, the one at 1920 × 1080, goal)
    "Timelines that open on one picked card or spec, with the rest faded": (3, 0, 0, "none"),
    "Timelines that open with no workflow or slice name in view": (3, 0, 0, "none"),
    "Timelines with a scroll position where a name is missing": (3, 0, 0, "none"),
    "Steps of OrderPreparedEvent's journey with no such name in view": (3, 0, 0, "none"),
    "Timelines after whose Fit another opens smaller, at once or on the next visit": (3, 0, 0, "none"),
    "Open points that the example's Landscape counts": (4, 28, None, "all"),
    "Slices with something open whose panel says so": (4, 18, None, "all"),
    "Events whose panel says who stores and who reads them": (4, 21, None, "all"),
    "Boxes of the shop that say how many slices aren't built": (4, 6, None, "all"),
    "Slices, workflows, fields and other domains' cards that the search on Order finds": (4, 94, None, "all"),
    "Steps of RestaurantOrderPreparedEvent's journey with the title or the buttons out of view": (4, 0, 0, "none"),
    "Timelines with card titles under 8 px after Fit": (5, 0, 0, "none"),
    "The smallest card title after Fit": (5, 13, 13, "at least 11 px"),
    "Timelines with any text under 11 px after Fit": (5, 0, 0, "none"),
    "Timelines that Fit can't fit into the window": (5, 0, 0, "none"),
    "Slices that aren't built, and say so after Fit": (5, 16, 16, "all"),
    "Slices with something open that say so after Fit": (5, 23, 23, "all"),
    "Specs of the example, and its journeys in one domain, that are wider than the visible board in Focus": ("5b", 2, 0, "at most 2 and 0"),
    "Journeys through several domains that are wider than the visible board in Focus": ("5b", 7, 6, "at most 7 and 6"),      # of both boards. What costs width is that all of it is on one picture
    "Journeys through several domains that show all their events in Focus without scrolling down": ("5b", 9, 10, "at least 9 and 10"),
    "Journeys through several domains that one sees whole after Fit, on the board or on their slice map": ("5b", 10, 11, "at least 10 and 11"),
    "The board's share of the window's width, with the Contents and the panel open": (6, 74, 65, "at least 70% at 1440"),
    "The smallest text on the shop's Landscape": (6, 11.2, 13, "at least 11 px"),
    "The same once its panel is closed": (6, 11.2, 13, "at least 11 px"),
    "Answers about an event, a slice or a domain that one sees whole, beside the Contents": (6, 137, 157, "at least 137"),      # what the one column costs, under 1730 px: 20 of them don't fit beside the Contents
    "Slices whose panel shows without scrolling what they need and who uses them": (6, 82, 86, "at least 82"),      # at least where each of the two begins
    "Contrast of the timeline's arrows, in light": (7, 3.1, None, "at least 3:1"),
    "Contrast of the timeline's arrows, in dark": (7, 3.1, None, "at least 3:1"),
    "Contrast of slice names while a card is lit, in light": (7, 18.0, None, "at least 4.5:1"),
    "Contrast of slice names while a card is lit, in dark": (7, 16.9, None, "at least 4.5:1"),
    "Contrast of the names of cards that fade, in light": (7, 5.8, None, "at least 3:1"),
    "Contrast of the names of cards that fade, in dark": (7, 4.9, None, "at least 3:1"),
    "Stops by Tab before the first box of the Landscape": (7, 1, None, "at most 10"),
    "Stops by Tab before the first card of Order": (7, 1, None, "at most 10"),
    "Places on Order's board where the focus can't be seen while a card is lit": (7, 0, None, "none"),
    "Steps that Enter alone walks from Next step": (7, 18, None, "all"),
    "Type sizes in the stylesheet": (8, 6, None, "at most 6"),
    "Corner radii in the stylesheet": (8, 4, None, "at most 4"),
    "Section headings in the panels that are grey over text in ink": (8, 0, None, "none"),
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
  open(e) {                                                                     // whether all of it is in view, with nothing over it
    const r = e.getBoundingClientRect(); return t.within(r, t.stage()) && [[r.left + 3, r.top + 3], [(r.left + r.right) / 2, (r.top + r.bottom) / 2], [r.right - 3, r.bottom - 3]].every(([x, y]) => e.contains(document.elementFromPoint(x, y)));
  },
  empty() {                                                                     // a point of the board with nothing on it
    const s = t.stage(); for (let y = s.bottom - 160; y > s.top + 120; y -= 7) for (let x = s.left + s.width * .6; x < s.right - 60; x += 7) if (!document.elementFromPoint(x, y).closest('button,.box')) return [x, y];
  },
  under: () => document.querySelector('#ruler').getBoundingClientRect().bottom,  // where the names end that stay at the top
  nameless() {                                                                  // the names that are missing: some workflow's, and over every card, finding and spec in view that of its slice, from the first letter to the last
    const { g } = t.state(), s = t.stage(), under = t.under(), says = new Map(), out = [...document.querySelectorAll('.chapter button')].some(t.open) ? [] : ['that of any workflow'], names = t.across() && t.every('.slice').map(e => [e, e.getBoundingClientRect()]);
    for (const n of names ? t.here() : [...g.cards, ...g.specs]) {
      const about = n.about || n, run = about.run || about.of || g.slices.find(x => x.cards.includes(about)), r = run && n.dom?.getBoundingClientRect(); if (!r || r.left < s.left || r.right > s.right || r.bottom <= under || r.top >= s.bottom) continue;
      const over = names ? names.find(([, q]) => q.left < r.left + 1 && q.right > r.right - 1)?.[0] : run;      // on a picture of several domains a slice's name can stand in two places: the one over this card
      if (!says.has(over)) says.set(over, !!over && t.open((names ? over : document.querySelector(`.slice[data-slice="${g.slices.indexOf(run)}"]`)).firstChild));
      if (!says.get(over)) out.push(`“${run.name}” over “${n.name ?? n.title}”`);
    }
    return out;
  },
  scroll(x, y) { const s = document.querySelector('#scroll'); s.scrollTo(x, y); s.dispatchEvent(new Event('scroll')); },      // the browser tells the page only in the next frame
  everywhere() {                                                                // the names that are missing, wherever one can scroll to: at every pixel sideways, at the top and at the bottom, and at every pixel down, at both ends
    const s = document.querySelector('#scroll'), X = s.scrollWidth - s.clientWidth, Y = s.scrollHeight - s.clientHeight, out = [], at = (x, y) => { t.scroll(x, y); const [gone] = t.nameless(); if (gone) out.push(`${gone}, at ${x}, ${y}`); };
    for (const y of new Set([0, Y])) for (let x = 0; x <= X; x++) at(x, y);
    for (const x of new Set([0, X])) for (let y = 0; y <= Y; y++) at(x, y);
    t.scroll(0, 0); return out;
  },
  start(region) {                                                               // what is wrong with a timeline that has just been opened
    const s = document.querySelector('#scroll'), { m, now } = t.state(), wrong = [];
    if (document.querySelector('.land') || m?.region !== region) return 'it isn’t what is shown';
    if (s.scrollLeft || s.scrollTop) wrong.push(`it stands at ${s.scrollLeft}, ${s.scrollTop}`);
    if (Math.abs(t.zoom() - .9) > .001) wrong.push(`its zoom is ${t.zoom()}`);
    if (now || document.querySelector('.lit')) wrong.push('something is lit');
    if (document.querySelector('#panel h2')?.innerText !== region) wrong.push('the panel shows something else than what the domain does');
    if (location.hash !== `#${eventModel.area(region)}`) wrong.push(`its address is ${location.hash}`);
    return wrong.join(', ');
  },
  round(card, more = 0) {                                                       // what belongs to a card one is at: its ring, the tag of a step over it, and the values that hang under it
    const r = card.getBoundingClientRect(), k = t.zoom(); return { left: r.left - (7 + more) * k, top: r.top - (17 + more) * k, right: r.right + (7 + more) * k, bottom: Math.max(r.bottom, ...[...card.querySelectorAll(':scope > i')].map(i => i.getBoundingClientRect().bottom)) + (7 + more) * k };
  },
  spare(r) { const z = document.querySelector('.zoom').getBoundingClientRect(), s = t.stage(); return (z.top > s.top && r.right > z.left ? z.top : s.bottom) - r.bottom; },      // px left under it, down to the window's edge, or to the zoom buttons where they lie over the board, on a phone
  free(card, more) { const r = t.round(card, more), s = t.stage(); return r.left >= s.left && r.right <= s.right && r.top >= t.under() && t.spare(r) >= 0; },      // whether all that is in view, and neither the names nor the zoom buttons lie over it
  async walks(tab, alone = false) {                                             // every journey or every spec's story, there and back, in Focus too: [how many steps, what is wrong, how many of them led into another domain]
    const s = document.querySelector('#scroll'), wrong = [], here = () => t.every('#board .card').map(e => e.id).join(), says = () => t.text(document.querySelector('#panel .walk > span')); let steps = 0, ways = 0;
    document.querySelector(`#list [data-tab=${tab}]`).click();
    for (const at of [...document.querySelectorAll('#list [data-at]')].map(b => b.dataset.at).filter(at => tab !== 'specs' || at.includes('|spec|'))) {
      t.row(at).click(); t.focus(alone); await t.still();
      const last = t.state().now.shape.steps.length - 1, cards = here();
      for (const [key, by, end] of [['ArrowRight', 1, last], ['ArrowLeft', -1, 0]]) while (t.state().now.i !== end) {
        const { now, m } = t.state(), next = now.shape.steps[now.i + by], was = (alone || next.region === m.region) && t.free(next.dom, 2), [x, y] = [s.scrollLeft, s.scrollTop];
        document.body.dispatchEvent(new KeyboardEvent('keydown', { key, bubbles: true, cancelable: true })); s.dispatchEvent(new Event('scroll')); steps++;
        const why = t.nameless().slice(0, 1).map(n => `the name is missing: ${n}`);
        if (alone) {                                                            // what is drawn never changes, and what the panel says goes along into another domain
          const { m: there } = t.state(), way = there !== m; ways += way; if (here() !== cards) why.push('other cards are drawn');
          if (there.region !== next.region) why.push(`one is in ${there.region}`); if (t.across() && says() !== `${next.region} Step ${t.state().now.i + 1} of ${last + 1}`) why.push(`the panel says “${says()}”`);
        }
        if (document.querySelector('.card.cur') !== next.dom) why.push('another card is marked');
        if (!t.free(next.dom)) why.push('it is out of view, or something lies over it');
        if (was && (s.scrollLeft !== x || s.scrollTop !== y)) why.push(`the board moved by ${s.scrollLeft - x}, ${s.scrollTop - y}, though it was in view`);
        if (s.scrollTop && s.scrollTop !== y && t.spare(t.round(next.dom)) > Math.max(1.5, Math.min(12, s.scrollTop - 2))) why.push(`the board moved down to ${s.scrollTop}, further than it takes`);      // from its top edge
        if (why.length) wrong.push(`step ${t.state().now.i + 1} of ${at}, “${next.name}”: ${why.join(', ')}`);
      }
    }
    return [steps, wrong, ways];
  },
  row(at) {                                                                     // a row of the Contents. A long list is folded
    const b = document.querySelector(`#list [data-at="${at}"]`); for (let n = 2; !b.offsetHeight && n--;) b.closest('details').querySelector('summary').click();
    return b;
  },
  /* Focus. What it has to draw is taken from the whole timeline, where a journey is only lit. */
  every(q) { return [...document.querySelectorAll(q)]; },
  focus(on) { const b = document.querySelector('#alone'); if ((b.ariaPressed === 'true') !== on) b.click(); },
  due() {                                                                       // what belongs to what is picked: the cards that are lit in full on the whole timeline, and the sheets. A slice's and a workflow's own, a spec's own, and for the rest those that light up, where their slice is drawn
    const { g, now } = t.state(), lit = new Set(t.every('.card.core').map(e => e.id)), stands = s => g.cards.some(n => lit.has(n.id) && n.col >= s.from && n.col <= s.to);
    const its = { slice: s => s.slice === now.slice, chapter: s => s.run?.chapter === now.chapter?.name, spec: s => s === now.sp }[now.page] || (s => s.dom?.matches('.core') && stands(s.run));
    return [...lit, ...g.specs.filter(s => s.run && its(s)).map(s => s.id)].sort();
  },
  across: () => !!document.querySelector('#region option[value=""]'),            // whether several domains are drawn as one picture: the header says how many
  several: shape => new Set((shape?.legs || []).flatMap(l => l.steps.map(n => n.region))).size > 1,      // whether a journey runs through several domains
  here: () => t.state().regions.flatMap(r => [...r.g.cards, ...r.g.specs]).filter(n => n.dom?.isConnected),      // all that is drawn, of whatever domain
  picture() {                                                                   // everything that there is to see of a timeline, and where it stands
    const s = document.querySelector('#scroll'), html = q => document.querySelector(q).innerHTML; s.dispatchEvent(new Event('scroll')); return JSON.stringify([html('#board'), html('#ruler'), ...['#size', '.stage'].map(q => [...document.querySelector(q).classList].filter(c => c !== 'run').sort().join(' ')), t.zoom(), Math.round(s.scrollLeft), Math.round(s.scrollTop)]);
  },
  alone(due) {                                                                  // what is wrong with what Focus has drawn: exactly these cards and sheets, in their order, under their names, with their arrows, nothing over anything else, and marks that add up
    const { g, now } = t.state(), wrong = [], ids = q => t.every(q).map(e => e.id), all = [...g.cards, ...g.specs], cards = g.cards.filter(n => ids('#board .card').includes(n.id)), box = new Map(all.filter(n => n.dom).map(n => [n, n.dom.getBoundingClientRect()]));
    const say = (n, what) => wrong.push(`“${n.name ?? n.title}” ${what}`), have = [...ids('#board .card'), ...ids('#board .spec')].sort(), notes = n => n.lane === 'Findings', small = e => e.querySelector('small')?.innerText ?? '', plural = (n, what) => `${n} ${what}${n > 1 ? 's' : ''}`;
    for (const n of all) if (due.includes(n.id) !== have.includes(n.id)) say(n, due.includes(n.id) ? 'isn’t drawn' : 'has no business here');
    if (new Set(have).size !== have.length) wrong.push('something is drawn twice');
    const cols = [...new Set(cards.map(n => n.col))].sort((a, b) => a - b), sheets = g.specs.filter(s => have.includes(s.id)), rows = [...new Set(cards.map(n => n.row))].sort((a, b) => a - b).map(r => g.lanes[r]).concat(sheets.length ? ['Specs'] : []);
    const runs = g.slices.filter(s => cards.some(n => n.col >= s.from && n.col <= s.to) || sheets.some(x => x.run === s) || !cards.length && s === now.run), flows = g.chapters.filter(c => runs.some(s => s.chapter === c.name) || cards.some(n => !notes(n) && n.chapter === c.name) || c === now.chapter);
    const lanes = t.every('.lane').map(e => e.innerText.replace(/ \(outside\)$/, '')), wide = getComputedStyle(document.querySelector('#board')).gridTemplateColumns.split(' ').length, bare = runs.filter(s => !cards.some(n => n.col >= s.from && n.col <= s.to)).length;
    if (lanes.join('|') !== rows.join('|')) wrong.push(`its lanes are ${lanes.join(', ')}, not ${rows.join(', ')}`);
    if (wide !== Math.max(1, cols.length + bare)) wrong.push(`it has ${wide} columns for ${cols.length} moments`);
    const names = t.every('.slice'), over = t.every('.chapter button');
    if (names.map(e => g.slices[e.dataset.slice]).some((s, i) => s !== runs[i]) || names.length !== runs.length) wrong.push(`the slices named are ${names.map(e => e.innerText.split('\n')[0]).join(', ')}, not ${runs.map(s => s.name).join(', ')}`);
    if (over.map(e => g.chapters[e.dataset.chapter]).some((c, i) => c !== flows[i]) || over.length !== flows.length) wrong.push(`the workflows named are ${over.map(e => e.innerText).join(', ')}, not ${flows.map(c => c.name).join(', ')}`);
    for (const e of [...names, ...over]) {                                      // each name over its own cards
      const own = e.dataset.slice ? g.slices[e.dataset.slice] : g.chapters[e.dataset.chapter], r = (e.dataset.slice ? e : e.parentNode).getBoundingClientRect(); for (const n of cards) if (n.col >= own.from && n.col <= own.to && (box.get(n).left < r.left - 1 || box.get(n).right > r.right + 1)) say(n, `isn’t under “${own.name}”`);
    }
    let some = 0, there = 0;                                                    // the marks: of the cards that are drawn, and of all in the slices that are
    names.forEach(e => {
      const s = g.slices[e.dataset.slice], shown = s.cards.filter(n => cards.includes(n)).length, [, a, b] = small(e).match(/(\d+) of (\d+) cards?$/) || [];
      some += +(a ?? s.cards.length); there += +(b ?? s.cards.length);
      if (shown === s.cards.length ? a : +a !== shown || +b !== s.cards.length) wrong.push(`${s.name} says “${small(e)}”, and has ${shown} of its ${s.cards.length} cards here`);
      if (!small(e).includes(s.status ?? '')) wrong.push(`${s.name} doesn’t say that it is ${s.status}`);
    });
    const loose = list => list.filter(n => !n.slice && !notes(n)), at = runs.map(s => g.slices.indexOf(s)), spots = [...new Set([...cols, ...runs.map(s => cards.some(n => n.col >= s.from && n.col <= s.to) ? cols[0] : s.from)])].sort((a, b) => a - b);
    const gaps = spots.slice(1).flatMap((b, i) => { const a = spots[i], out = g.slices.filter(s => s.from > a && s.to < b).length, cards = loose(g.cards).filter(n => n.col > a && n.col < b).length; return out + cards ? [[out && plural(out, 'slice'), cards && plural(cards, 'card')].filter(Boolean).join(', ') + ' hidden'] : []; });
    if (t.every('.card .user').length) wrong.push('a screen says who uses it, and its lane does already');
    const cuts = t.every('#ruler .cut span'); if (cuts.map(e => e.innerText).join() !== gaps.join()) wrong.push(`the gaps say ${cuts.map(e => e.innerText).join('; ') || 'nothing'}, and should say ${gaps.join('; ') || 'nothing'}`);
    const between = g.slices.filter((s, i) => i > at[0] && i < at.at(-1) && !runs.includes(s)).length; if (cuts.reduce((n, e) => n + +(e.innerText.match(/(\d+) slices?/)?.[1] ?? 0), 0) !== between) wrong.push(`${between} slices are left out in between`);
    const said = document.querySelector('#only p')?.innerText ?? '', [, a, b] = said.match(/: (\d+) of (\d+) cards?/) || []; if (+a !== cards.filter(n => !notes(n)).length || +b !== g.cards.filter(n => !notes(n)).length) wrong.push(`the line says “${said}”`);
    const outside = g.slices.filter(s => !runs.includes(s)).reduce((n, s) => n + s.cards.length, 0); if (some + loose(cards).length !== +a || there + outside + loose(g.cards).length !== +b) wrong.push(`what is shown and what is hidden make ${there + outside + loose(g.cards).length} cards, not ${b}`);
    const pair = e => e.a.id + ' ' + e.b.id, drawn = e => cards.includes(e.a) && cards.includes(e.b), shape = (now.beside || now).shape, own = shape.lines.filter(e => e.kind === 'core' && drawn(e)), pairs = new Set(own.map(pair)), real = g.arrows.filter(e => !e.rule), others = real.filter(e => drawn(e) && !pairs.has(pair(e)));
    const ink = t.every('#lines > path'), grey = t.every('#base > path[class]'), stubs = t.every('#base > path:not([class])'), ends = cards.flatMap(n => [real.some(e => e.b === n && !cards.includes(e.a)), real.some(e => e.a === n && !cards.includes(e.b))]).filter(Boolean).length;
    if (ink.length !== own.length || grey.length !== others.length || stubs.length !== ends) wrong.push(`it has ${ink.length} arrows in ink, ${grey.length} in grey and ${stubs.length} stubs, not ${own.length}, ${others.length} and ${ends}`);
    return [...wrong, ...t.tidy(all.filter(n => have.includes(n.id)), n => [n.col, n.row], gaps.length)];
  },
  tidy(all, place, gaps) {                                                      // what is wrong with a drawing in Focus, whatever it shows: something stands in the wrong place or over something else, an arrow runs over a card, a name is missing, something fades or is cut off. place: n → its column and its lane; gaps: how often something is left out
    t.scroll(...['scrollLeft', 'scrollTop'].map(k => document.querySelector('#scroll')[k]));      // so that the names stand where they will in the next frame
    const wrong = [], say = (n, what) => wrong.push(`“${n.name ?? n.title}” ${what}`), box = new Map(all.map(n => [n, n.dom.getBoundingClientRect()])), cards = all.filter(n => n.kind), at = new Map(cards.map(n => [n, place(n)])), { now } = t.state();
    for (const a of cards) for (const b of cards) {                             // time runs to the right, and each lane has its place
      const p = box.get(a), q = box.get(b), [x, y] = at.get(a), [u, v] = at.get(b); if (a === b) continue;
      if (x < u ? p.right > q.left : x === u && Math.abs(p.left - q.left) > 1) say(a, `stands wrong beside “${b.name}”`);
      if (y < v ? p.bottom > q.top : y === v && x === u && p.bottom > q.top && q.bottom > p.top) say(a, `stands wrong over “${b.name}”`);
    }
    const band = t.every('.band').map(e => e.getBoundingClientRect()), ground = getComputedStyle(document.body).backgroundColor, sides = t.every('#board .cut').map(e => { const r = e.getBoundingClientRect(), all = [...box.values()], left = all.filter(q => q.right <= r.left + 1).length, right = all.filter(q => q.left >= r.right - 1).length; return getComputedStyle(e).backgroundColor === ground && left && right && left + right === all.length && r.width > 15 && r.top <= band[0].top + 1 && r.bottom >= band.at(-1).bottom - 1; });
    if (sides.length !== gaps || !sides.every(Boolean)) wrong.push('the lanes aren’t cut where something is left out');
    const words = t.every('#ruler :is(.slice span, .chapter button, .cut span)').filter(e => !e.parentElement.closest('.slice span')).map(e => [e, e.getBoundingClientRect()]); for (const [e, p] of words) for (const [o, q] of words) if (e !== o && p.left < q.right - 1 && q.left < p.right - 1 && p.top < q.bottom - 1 && q.top < p.bottom - 1) wrong.push(`“${e.innerText}” lies over “${o.innerText}”`);
    if (t.every('.chapter button').some(e => getComputedStyle(e).textAlign !== 'start')) wrong.push('a workflow’s name that takes two lines isn’t set from the left');
    const z = t.zoom(), base = document.querySelector('#board').getBoundingClientRect(), flat = [...box].map(([n, r]) => [n, (r.left - base.left) / z, (r.top - base.top) / z, (r.right - base.left) / z, (r.bottom - base.top) / z]);      // on the board, where the arrows are
    for (const e of t.every('#lines > path, #base > path[class]')) {
      const long = e.getTotalLength(); for (let k = 12; k < long - 12; k += 6) { const { x, y } = e.getPointAtLength(k), hit = flat.find(([, l, t, r, b]) => x > l + 3 && x < r - 3 && y > t + 3 && y < b - 3); if (hit) { say(hit[0], 'has an arrow over it'); break; } }
    }
    const covers = t.every('#board .card, #board .card > i, #board .spec').map(e => e.getBoundingClientRect()); for (const e of t.every('#base > path:not([class])')) { const r = e.getBoundingClientRect(); if (covers.some(c => r.left < c.right - 1 && r.right > c.left + 1 && r.top + 6 * z < c.bottom && r.bottom - 6 * z > c.top)) wrong.push('a stub is covered'); }
    if (document.querySelector('.lit') || cards.some(n => +getComputedStyle(n.dom).opacity !== 1)) wrong.push('something fades');
    const rings = cards.filter(n => / 7px(?! inset)/.test(getComputedStyle(n.dom).boxShadow)).map(n => n.dom); if (rings.length > 1 || rings[0] !== (cards.includes(now.at) ? now.at.dom : undefined)) wrong.push(`${rings.length} cards have a ring`);
    t.cut().forEach(s => wrong.push(`${s} is cut off`)); t.nameless().forEach(s => wrong.push(`the name is missing: ${s}`));
    return wrong;
  },
  /* A journey through several domains, which Focus draws as one picture. What there has to be is worked out here a second time: from the walk as it was without Focus, from the timelines' own cards and arrows, and from the rules in reference/READER.md. */
  one(walk) {                                                                   // what is wrong with it. walk: the journey, as it runs through the timelines
    const { regions, now } = t.state(), uniq = list => [...new Set(list)], doms = regions.filter(r => walk.steps.some(n => n.region === r.m.region)), home = n => regions.find(r => r.m.region === n.region), all = doms.flatMap(r => r.g.cards), notes = n => n.lane === 'Findings', data = n => ['event', 'command', 'view'].includes(n.kind), wrong = [];
    const say = (n, what) => wrong.push(`“${n.name ?? n.title}” of ${n.region} ${what}`), same = (what, is, due) => { const [a, b] = [is, due].map(x => JSON.stringify(x)); if (a !== b) wrong.push(`${what} ${a}, not ${b}`); }, plural = (n, what) => `${n} ${what}${n > 1 ? 's' : ''}`, listed = l => l.length > 1 ? `${l.slice(0, -1).join(', ')} and ${l.at(-1)}` : l[0];

    /* The cards: an event is one card, whoever takes it in, and a caller has none where its ⚙ is drawn. The findings about them come along. */
    const lit = new Set([...walk.lit].filter(([, kind]) => kind === 'core').map(([n]) => n)), call = n => n.kind === 'caller' ? n.moment.command || n.moment.view : n.name, open = (n, dir) => uniq(n.over[dir].map(call)).length > 1, sure = (gear, box) => !open(gear, 'out') || !open(box, 'in') || walk.picks.get(gear) === call(box) || walk.picks.get(box) === call(gear);
    const as = n => { const first = n.over.in.filter(o => lit.has(o) && (n.kind === 'event' ? o.kind === 'event' : n.kind === 'caller' && sure(o, n))); return first.length ? first : [n]; }, due = [...lit].filter(n => as(n)[0] === n), its = new Set(due), shown = n => its.has(as(n)[0]);
    const about = all.filter(q => q.about && shown(q.about)), sheets = walk.specs.filter(s => s.run && due.some(n => n.region === walk.start.region && n.col >= s.run.from && n.col <= s.run.to)), want = [...due, ...about, ...sheets], have = t.here();
    for (const n of want) if (!have.includes(n)) say(n, 'isn’t drawn'); for (const n of have) if (!want.includes(n)) say(n, 'has no business here'); if (t.every('#board .card, #board .spec').length !== have.length) wrong.push('something is drawn twice'); if (wrong.length) return wrong;
    for (const n of have) if (!t.text(n.dom).includes((n.name ?? n.title).replace(/\*\*|[\[\]]/g, ''))) say(n, `is called “${t.text(n.dom)}”`);

    /* Its place: one column for each moment, a cause left of its effect, each domain in its own order. */
    const cell = n => n.dom.closest('.cell').style, X = n => +cell(n).gridColumnStart, who = x => due.find(n => X(n) === x), cols = uniq(due.map(X)).sort((a, b) => a - b), num = (a, b) => a - b, wide = getComputedStyle(document.querySelector('#board')).gridTemplateColumns.split(' ').length;
    for (const a of due) for (const b of due) if ((a.region === b.region && a.col === b.col) !== (X(a) === X(b))) say(a, `stands in the wrong column beside “${b.name}”`);
    for (const q of about) if (X(q) !== X(as(q.about)[0])) say(q, 'isn’t under its card'); if (cols.some((x, i) => x !== i + 1) || wide !== cols.length) wrong.push(`it has ${wide} columns for ${cols.length} moments`);
    const links = new Map(), link = (a, b, ink) => { for (const p of as(a)) for (const q of as(b)) { const k = [p.region, p.id, q.region, q.id].join('\n'); if (p !== q) links.set(k, { a: p, b: q, ink: ink || !!links.get(k)?.ink }); } };
    for (const n of all) { for (const e of n.out) if (!e.rule) link(n, e.b, false); if (n.kind === 'event') for (const c of n.over.in) if (c.kind === 'command' && all.includes(c)) link(c, n, walk.steps.includes(c) && walk.steps.includes(n)); }      // the second: an event that its domain tells only in a scenario
    for (const e of walk.lines) if (e.kind === 'core' && !e.rule) link(e.a, e.b, true);
    const ways = [...links.values()], both = ways.filter(e => its.has(e.a) && its.has(e.b)), back = both.filter(e => X(e.a) > X(e.b)), on = both.filter(e => !back.includes(e)), rules = walk.lines.filter(e => e.kind === 'core' && e.rule);
    const pair = e => [X(e.a), X(e.b)], right = on.map(pair).filter(([p, q]) => p < q), path = (from, steps, never) => { const got = new Set(from); for (const x of got) for (const [p, q] of steps) if (p === x && q !== never) got.add(q); return got; };
    const over = both.filter(e => X(e.a) !== X(e.b)).map(pair), starts = cols.filter(x => !over.some(([, q]) => q === x));      // starts: where nothing in it leads to
    for (const e of back) {
      const [p, q] = pair(e); if (!path([q], right).has(p)) say(e.a, `stands right of “${e.b.name}”, which it leads to, and that is no circle`);
      if (path(starts, over).has(q) && !path(starts, over, p).has(q)) say(e.b, `is where the circle ends, and one comes there only through “${e.a.name}”`);
    }
    const lines = doms.filter(r => due.some(n => n.region === r.m.region)).map(r => [...Map.groupBy(r.g.cards.filter(n => n.kind === 'event' ? shown(n) : its.has(n)), n => n.col)].sort(([a], [b]) => a - b).map(([, list]) => uniq(list.some(n => its.has(n)) ? list.filter(n => its.has(n)).map(X) : list.map(n => X(as(n)[0]))))), pairs = lines.flatMap(l => l.flatMap((xs, i) => l.slice(i + 1).flatMap(ys => xs.flatMap(x => ys.filter(y => y !== x).map(y => [x, y])))));      // the events that a domain takes in have their place in its order too: that of the first event of this name
    const need = [...right, ...pairs.filter(([x, y]) => x < y)]; for (const [x, y] of pairs) if (x > y && !path([y], need).has(x)) say(who(x), `stands right of “${who(y).name}”, and no cause asks for that`);
    let on_; for (const x of cols) {                                            // where both leave it open: the domain that is at it goes on, then what has its cause furthest right, then the board's order
      const free = cols.filter(c => c >= x && !need.some(([p, q]) => q === c && p >= x)), last = c => Math.max(0, ...right.filter(([, q]) => q === c).map(([p]) => p)), rank = c => [-last(c), regions.indexOf(home(who(c))), who(c).col], stay = free.filter(c => who(c).region === on_).sort((a, b) => who(a).col - who(b).col)[0];
      const next = stay ?? free.sort((a, b) => { const [p, q] = [rank(a), rank(b)]; return p[0] - q[0] || p[1] - q[1] || p[2] - q[2]; })[0]; if (next !== x) { say(who(x), `comes where “${who(next).name}” of ${who(next).region} should`); break; }
      on_ = who(x).region;
    }
    const [which, how] = [n => n.region + n.id, n => n.region + n.id + X(n)].map(id => due.map(id).sort().join()), was = (t.known ??= new Map()).get(which) ?? how; t.known.set(which, was); if (how !== was) wrong.push('it looks different from another of its cards');

    /* The lanes, and the names over it. */
    const whose = n => home(n).g.outside.has(n.lane) ? (regions.find(r => r.m.region === n.lane) || regions.find(r => r.e.names.includes(n.lane)))?.m.region ?? n.lane + ' (outside)' : n.region, lane = n => notes(n) ? 'Findings' : n.title ? 'Specs' : n.kind === 'event' ? whose(n) : data(n) ? 'Commands and views' : 'Screens and automations';
    const told = t.every('.lane').map(e => [e.innerText, e.style.gridRowStart]), Y = n => told.findIndex(([, row]) => row === cell(n).gridRowStart), rows = uniq(due.filter(n => n.kind === 'event').sort((a, b) => X(a) - X(b)).map(whose)), far = l => / \(outside\)$/.test(l), some = (...names) => names.filter(l => have.some(n => lane(n) === l));
    same('its lanes are', told.map(([l]) => l), [...some('Screens and automations', 'Commands and views'), ...rows.filter(l => !far(l)), ...rows.filter(far), ...some('Findings', 'Specs')]); for (const n of have) if (told[Y(n)]?.[0] !== lane(n)) say(n, `is in the lane ${told[Y(n)]?.[0]}`);
    const runs = of => cols.reduce((list, x) => { const n = who(x), k = of(n), was = list.at(-1); if (was && was.k === k && was.n.region === n.region) was.to = x; else list.push({ k, n, from: x, to: x }); return list; }, []).filter(r => r.k), span = e => [+e.style.gridColumnStart, +e.style.gridColumnEnd - 1], parts = runs(n => n.chapter), small = e => e.querySelector('small')?.innerText ?? '';
    same('the names over it are', t.every('#ruler > .chapter').map(e => [t.text(e), ...span(e)]), parts.map(r => [`${r.n.region} ${r.k}`, r.from, r.to]));
    for (const q of ['#ruler', '#board']) same('a line stands before column', t.every(`${q} .edge`).map(e => +e.style.gridColumnStart), parts.slice(1).map(r => r.from));
    same('the slices named are', t.every('#ruler > .slice').map(e => [e.innerText.split('\n')[0], small(e), ...span(e)]), runs(n => n.run).map(({ k: s, from, to }) => { const n = s.cards.filter(shown).length; return [s.name, [s.status, n < s.cards.length && `${n} of ${plural(s.cards.length, 'card')}`].filter(Boolean).join(', '), from, to]; }));
    same('what is open on them is', t.every('#ruler > .slice').map(e => e.querySelector('.open')?.textContent ?? ''), runs(n => n.run).map(({ k: s, n }) => { const open = openIn(regions.indexOf(home(n))).filter(o => o.slices.includes(s.name)).length; return open ? `${open} open` : ''; }));      // one sees it after Fit
    const gaps = cols.slice(1).flatMap(x => { const [a, b] = [who(x - 1), who(x)], { g } = home(b); if (a.region !== b.region) return []; const out = g.slices.filter(s => s.from > a.col && s.to < b.col && !s.cards.some(n => its.has(n)) && !(s.cards.length && s.cards.every(shown))).length, loose = g.cards.filter(n => !n.slice && !notes(n) && n.col > a.col && n.col < b.col && !shown(n)).length; return out + loose ? [[x, [out && plural(out, 'slice'), loose && plural(loose, 'card')].filter(Boolean).join(', ') + ' hidden']] : []; });
    same('the gaps say', t.every('#ruler .cut').map(e => [+e.style.gridColumnStart, e.innerText]), gaps);

    /* What it says of itself: the line over it, the header, and each card. */
    const names = uniq([...cols.map(x => who(x).region), ...walk.steps.map(n => n.region)]), said = document.querySelector('#only p').innerText, tail = `: ${due.length} of ${plural(all.filter(n => !notes(n)).length, 'card')} in ${listed(names)}.`; if (!said.endsWith(tail)) wrong.push(`the line says “${said}”, not “${tail}”`);
    const lists = doms.map(r => openIn(regions.indexOf(r))), ends = lists.flat().filter(o => o.kind.startsWith('Without')); same('the header says', [document.querySelector('#region').selectedOptions[0].text, parseInt(document.querySelector('#points').innerText)], [`${names.length} domains`, lists.flat().length - ends.length + uniq(ends.map(o => o.lead + o.text)).length + doms.filter(r => r.unsaved).length]);
    for (const n of due) {
      const its = about.filter(q => as(q.about)[0] === n).map(q => q.kind), bad = home(n).T.gaps.some(x => x.el === n.name) || its.includes('problem'), user = !data(n) && home(n).m.lanes.roles.includes(n.lane) && n.lane !== n.name ? n.lane : undefined;
      if (n.dom.dataset.mark !== (bad ? '!' : its.includes('question') ? '?' : undefined)) say(n, `has the mark ${n.dom.dataset.mark}`); if (n.dom.querySelector('.user')?.innerText !== user) say(n, 'doesn’t say who uses it'); if (n.kind === 'screen' && n.dom.querySelectorAll(':scope > span:not(.user, .does)').length > 1) say(n, 'has its fields one under another');
    }
    const label = n => (n.kind === 'processor' ? '⚙ ' : '') + n.name, cut = e => !both.includes(e) || back.includes(e), short = due.map(n => [n, ways.filter(e => e.a === n && cut(e)), ways.filter(e => e.b === n && cut(e))]);      // short: at each card, what leads to a card that isn't drawn, and what would lead back
    same('it has arrows in ink, in grey, and short ones', ['#lines > path', '#base > path[class]', '#base > path:not([class])'].map(q => t.every(q).length), [on.filter(e => e.ink).length + rules.length, on.filter(e => !e.ink).length, short.flatMap(([, a, b]) => [a, b]).filter(l => l.length).length]);
    same('the short ones stand for', t.every('#base > text').map(e => +e.textContent).sort(num), short.flatMap(([, a, b]) => [a.length, b.length]).filter(n => n > 1).sort(num));
    for (const [n, out, into] of short) { const due = uniq([...out.map(e => 'to ' + label(e.b)), ...into.map(e => 'from ' + label(e.a))]).sort().join(', '), is = (n.dom.dataset.ends ?? '').split('\n').sort().join(', '); if (is !== due) say(n, `has short arrows ${is}, not ${due}`); }
    const deep = n => n.kind === 'event' ? 2 : +data(n), stubs = t.every('#base > path:not([class])').map(e => e.getBoundingClientRect()); for (const [n, out, into] of short) {      // each stands on the side of what it leads to, or comes from: events lie below commands and views, and those below screens
      const r = n.dom.getBoundingClientRect(), own = stubs.filter(s => s.left > r.left && s.right < r.right), is = [own.filter(s => Math.abs(s.bottom - r.top) < 8).length, own.filter(s => Math.abs(s.top - r.bottom) < 8).length], due = [0, 0]; for (const o of [out[0]?.b, into[0]?.a]) if (o) due[+(deep(o) > deep(n))]++;
      if (is.join() !== due.join()) say(n, `has ${is.join(' and ')} short arrows over and under it, not ${due.join(' and ')}`);
    }

    /* The walk: from left to right, and in one column the cause first. The panel lists it by its parts, and says from where each comes. */
    const steps = now.shape.steps, core = due.filter(n => walk.steps.includes(n)); if (steps.length !== core.length || core.some(n => !steps.includes(n))) wrong.push(`it has ${steps.length} steps, not ${core.length}`);
    steps.forEach((n, i) => { if (i && X(steps[i - 1]) > X(n)) say(n, 'comes too late in the walk'); }); for (const e of on) if (X(e.a) === X(e.b) && steps.indexOf(e.a) > steps.indexOf(e.b) && steps.includes(e.b)) say(e.b, 'comes before its cause in the walk');
    const i = steps.indexOf(now.at), own = steps.reduce((list, n) => { if (list.at(-1)?.[0].region !== n.region) list.push([]); list.at(-1).push(n); return list; }, []), from = list => uniq(on.filter(e => e.ink && list.includes(e.b) && e.a.region !== e.b.region).sort((a, b) => X(a.a) - X(b.a)).map(e => e.a.region)), bare = e => { const c = e.cloneNode(true); c.querySelector('small')?.remove(); return t.text(c); };
    if (now.page === 'card') {
      same('the panel says', t.text(document.querySelector('#panel .walk > span')), `${now.at.region} ${i < 0 ? steps.length > 1 ? `Not one of the ${steps.length} steps` : 'Not a step' : steps.length > 1 ? `Step ${i + 1} of ${steps.length}` : ''}`.trim());
      same('the panel lists', t.every('#panel .steps :is(.flow, .step > span)').map(e => bare(e).replace(' ,', ',')), own.flatMap(list => [...(own.length > 1 ? [list[0].region + (from(list).length ? `, comes from ${listed(from(list))}` : '')] : []), ...list.map(n => n.name)]));
    }
    return [...wrong, ...t.tidy(have, n => [X(n), Y(n)], gaps.length)];
  },
  picks() {                                                                     // wherever the journey of a card asks in Focus which of several calls it is: each of them picked, for the first two journeys that ask it. [[the card that asks, and the names it offers], how often it asked a second time, what is wrong]
    const asked = new Map(), wrong = []; let again = 0; const names = () => t.every('#panel [data-pick]').map(b => b.dataset.pick), to = (at, i) => { t.focus(false); goTo(at); t.focus(true); while (t.state().now.i) t.key('ArrowLeft'); for (; i--;) t.key('ArrowRight'); };
    const pressed = () => document.querySelector('#panel [data-pick][aria-pressed=true]')?.dataset.pick, find = ok => { while (t.state().now.i) t.key('ArrowLeft'); for (let n = t.state().now.shape.steps.length; n--; t.key('ArrowRight')) if (ok()) return true; };      // find: the first step where that holds
    t.state().regions.forEach(({ g }, r) => g.cards.filter(n => n.lane !== 'Findings').forEach(({ id }) => { const at = `${r}|card|${id}`; t.focus(false); goTo(at); if (!t.state().now.shape.offers.size) return; to(at, 0);
      const asks = t.state().now.shape.steps.map((ask, i) => { if (i) t.key('ArrowRight'); return [i, ask, names()]; });
      for (const [i, ask, all] of asks) { const key = [ask.name, ...all].join('\n'), n = asked.get(key) ?? 0; if (!all.length || n > 1) continue; asked.set(key, n + 1);
        for (const name of all) { to(at, i); t.every('#panel [data-pick]').find(b => b.dataset.pick === name).click(); const { now, m } = t.state(), why = [];
          if (now.at.name !== name || now.at.region === ask.region || m.region !== now.at.region) why.push(`it leads to “${now.at.name}” of ${now.at.region}`); why.push(...(t.across() ? t.one(now.shape.walk) : ['it is no picture of both domains']));
          if (!find(() => pressed() === name)) why.push('its row isn’t pressed where it was asked');
          if (find(() => names().length && !pressed())) { again++; const second = names()[0]; t.every('#panel [data-pick]')[0].click(); why.push(...t.one(t.state().now.shape.walk)); for (const x of [name, second]) if (!find(() => pressed() === x)) why.push(`after a second pick “${x}” isn’t picked`); }      // the same journey asks once more: then both are picked
          if (why.length) wrong.push(`${at}, at “${ask.name}”, “${name}”: ${why.slice(0, 2).join(', ')}`); } } }));
    return [[...asked.keys()].map(k => k.split('\n')), again, wrong];
  },
  things(i) {                                                                   // everything on a domain's timeline that one can pick, as a row would name it
    const { g, T } = t.state().regions[i], nth = list => list.map((_, k) => k), fields = Object.entries(T.F).flatMap(([el, f]) => g.find(el) ? [...f.keys()].map(k => JSON.stringify([el, k])) : []);
    return Object.entries({ journey: nth(eventModel.journeysOf(g)), spec: nth(g.specs), slice: nth(g.slices), chapter: nth(g.chapters), card: g.cards.map(n => n.id), field: fields }).flatMap(([kind, all]) => all.map(k => `${i}|${kind}|${k}`));
  },
  async apart() {                                                               // everything on a board that one can pick, drawn alone, and the whole timeline again: [how many, how many of them can't be drawn alone, how many are a journey through several domains, what is wrong]
    const wrong = [], frame = () => new Promise(requestAnimationFrame); let tried = 0, none = 0, many = 0;
    for (let i = 0; i < t.state().regions.length; i++) for (const at of t.things(i)) {
      goTo(at); await frame(); await frame(); tried++;                          // the board goes to a card in the next frame
      const due = t.due(), was = t.picture(), { m, now: { shape } } = t.state(), several = t.several(shape), why = [];
      if (document.querySelector('#alone').disabled) { none++; if (due.length) why.push('Focus can’t be pressed'); }
      else {
        t.focus(true); many += several; why.push(...(several ? t.one(shape) : t.alone(due))); const { m: there, now: { at: card } } = t.state(); t.key('Escape');
        if (there === m ? t.picture() !== was : t.state().m !== there || t.state().now.at !== card || t.every('.card').length !== t.state().g.cards.length || !t.free(card.dom)) why.push('the whole timeline doesn’t come back as it was');      // whoever was at a second card of an event is at the event now, in its own domain
      }
      if (why.length) wrong.push(`${at}: ${why.slice(0, 3).join(', ')}`);
    }
    return [tried, none, many, wrong];
  },
  async wider() {                                                               // of every journey and spec in Focus: whether it is wider than the visible board, from the first card to the last. [Those in one domain, those through several], and of these also whether one sees every event without scrolling down, and all of it after Fit: its cards, or its slice map
    const one = [], several = [], s = document.querySelector('#scroll'); for (const tab of ['journeys', 'specs']) {
      document.querySelector(`#list [data-tab=${tab}]`).click();
      for (const at of t.every('#list [data-at]').map(b => b.dataset.at).filter(at => /\|(journey|spec)\|/.test(at))) {
        t.row(at).click(); t.focus(true); const all = t.every('#board .card').map(e => e.getBoundingClientRect()), wide = Math.max(...all.map(r => r.right)) - Math.min(...all.map(r => r.left)) > s.clientWidth; if (!t.across()) { one.push(wide); continue; }
        t.scroll(0, 0); const seen = t.every('#board .card.event').every(e => e.getBoundingClientRect().bottom <= t.stage().bottom); document.querySelector('#fit').click(); await t.still(); several.push([wide, seen, document.querySelector('.mapped') ? s.scrollHeight <= s.clientHeight : t.every('#board .card:not(.question,.problem,.assumption,.accepted)').every(e => t.within(e.getBoundingClientRect(), t.stage()))]); t.focus(false);
      }
    }
    return [one, several];
  },
  /* *Try it*. The words are read as somebody reads them, and the sign is followed to what it points at. */
  strip() {                                                                     // what stands under the board: { name, says, bold: the part one reads first, keys: those it names, buttons, high, size }. null when nothing does
    const w = document.querySelector('#words'); if (!w || w.hidden) return null;
    const [name, says] = w.firstChild.children, bold = says.querySelector('b'); return { name: t.text(name), says: t.text(says), bold: bold ? t.text(bold) : '', keys: [...bold?.querySelectorAll('kbd') ?? []].map(t.text), buttons: [...w.querySelectorAll('button')].filter(b => b.offsetWidth).map(b => b.ariaLabel ?? t.text(b)), high: w.offsetHeight, size: getComputedStyle(says).fontSize };
  },
  sign() {                                                                      // the little sign: { says, x, y: where it points, on: the name of what stands there, whole: whether one sees all of that, but for the corner that the zoom buttons take on a phone, clear: whether the sign leaves the header, the words and what it points at free }
    const h = document.querySelector('#here'); if (!h) return null;
    const r = h.getBoundingClientRect(), x = r.left + parseFloat(h.style.getPropertyValue('--at')), y = h.matches('.under') ? r.top - 13 : r.bottom + 13, e = document.elementFromPoint(x, y)?.closest('button,input'), q = (e?.matches('.slice') ? e.firstChild : e)?.getBoundingClientRect();      // of a slice its name: the button is as wide as all its cards
    const apart = o => { const p = o.getBoundingClientRect(); return !p.width || r.right <= p.left || r.left >= p.right || r.bottom <= p.top || r.top >= p.bottom; }, seen = (x, y) => { const o = document.elementFromPoint(x, y); return !!o && (e.contains(o) || o.contains(e)); };
    return { says: t.text(h), x, y, on: e && (e.placeholder || t.text(e)), whole: !!e && [[q.left + 5, q.top + 5], [q.right - 5, q.top + 5], [q.left + 5, q.bottom - 5]].every(([x, y]) => seen(x, y)), clear: [document.querySelector('header'), document.querySelector('#words'), ...(e ? [e] : [])].every(apart), key: e === document.activeElement };
  },
  key: key => document.body.dispatchEvent(new KeyboardEvent('keydown', { key, bubbles: true, cancelable: true })),
  size: e => e.checkVisibility({ opacityProperty: true, visibilityProperty: true }) ? parseFloat(getComputedStyle(e).fontSize) * (e.closest('#map') ? 1 : t.zoom()) : 99,      // of its text, as drawn
  title: () => Math.min(...[...document.querySelectorAll('.card:not(.question,.problem,.assumption,.accepted),.chip')].map(t.size)),      // of a card's name, on the timeline or on the slice map
  small() { const w = document.createTreeWalker(document.querySelector('#size'), NodeFilter.SHOW_TEXT); let least = 99; while (w.nextNode()) if (w.currentNode.textContent.trim()) least = Math.min(least, t.size(w.currentNode.parentElement)); return least; },
  fits: () => [...document.querySelectorAll('.card,.spec,.slice,.chapter button,.tile,.chip')].filter(e => e.checkVisibility()).every(e => t.within(e.getBoundingClientRect(), t.stage())),
  marks() {                                                                     // of the slices that aren't built, and of those with something open: how many say so where one looks, and how many there are
    const { regions, m, g } = t.state(), r = regions.find(r => r.m === m), all = [...eventModel.slicesIn(r)], open = new Set(openIn(regions.indexOf(r)).flatMap(o => o.slices));
    const says = (name, q, what) => [...document.querySelectorAll('.tile[data-slice],.slice')].filter(e => e.checkVisibility() && g.slices[e.dataset.slice].name === name).every(e => { const s = e.querySelector(q); return s && what.test(s.innerText) && t.within(s.getBoundingClientRect(), t.stage()); });
    const count = (list, ...how) => [list.filter(n => says(n, ...how)).length, list.length];
    return [count(all.filter(([, s]) => ['planned', 'in progress'].includes(s.status)).map(([n]) => n), '.late,small', /planned|in progress/), count(all.map(([n]) => n).filter(n => open.has(n)), '.open', /^\d+ open$/)];
  },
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
    const { regions } = t.state(), wrong = [];
    document.querySelector(`#list [data-tab=${tab}]`).click();
    const all = [...document.querySelectorAll('#list [data-at]')].map(b => b.dataset.at);
    for (const at of all) {
      const [i, kind, k] = at.split('|'), { g, m } = regions[i], thing = kind === 'journey' ? eventModel.journeysOf(g)[k] : g[kind + 's'][k], name = thing.name ?? thing.title, b = t.row(at);
      const own = { journey: () => [thing.start], slice: () => thing.cards, chapter: () => g.cards.filter(n => n.chapter === name), spec: () => g.cards.filter(n => thing.names.has(n.name)) }[kind]();      // the cards it may lead to
      const why = [];
      b.scrollIntoView({ block: 'center' });
      const p = b.getBoundingClientRect();
      if (document.elementFromPoint(p.x + p.width / 2, p.y + p.height / 2)?.closest('[data-at]') !== b) why.push('nobody can click it');
      else {
        if (!b.textContent.includes(name)) why.push(`the row says “${b.textContent}”`);
        b.click(); await t.still();
        const cur = document.querySelector('.card.cur'), cut = t.cut();
        if (!own.some(n => n.dom === cur)) why.push(cur ? `leads to “${cur.innerText}”` : 'leads to no card');
        else if (!t.free(cur)) why.push('its card is out of view, or something lies over it');
        if (kind === 'slice' && Math.max(...own.map(n => n.col)) - Math.min(...own.map(n => n.col)) < 3 && own.some(n => { const r = n.dom.getBoundingClientRect(); return r.left < t.stage().left || r.right > t.stage().right; })) why.push('a part of the slice is out of view');      // up to three columns fit
        t.nameless().slice(0, 1).forEach(n => why.push(`the name is missing: ${n}`));
        if (!t.row(at).hasAttribute('aria-current')) why.push('the row isn’t marked');
        if (cut.length) why.push(`${cut.length} things are cut off, such as ${cut[0]}`);
      }
      if (why.length) wrong.push(`${m.region}, ${kind} “${name}”: ${why.join(', ')}`);
    }
    return [all.length, wrong];
  },
  text: e => { const w = document.createTreeWalker(e, NodeFilter.SHOW_TEXT); let out = ''; while (w.nextNode()) out += (w.currentNode.previousSibling?.tagName === 'WBR' ? '' : ' ') + w.currentNode.data; return out.replace(/\s+/g, ' ').trim(); },      // as one reads it: a long name may break where it has a <wbr>
  told() {                                                                      // what the panel says, by its headings: { title, line, "Read by": [{ under, main, small, leads }] }. A row's `under` is what stands over its list: an arrow, a workflow
    const P = document.querySelector('#panel'), out = { title: t.text(P.querySelector('h2')), line: P.querySelector('.act span') ? t.text(P.querySelector('.act span')) : '', '': [] }; let at = '', way = '', flow = '';
    for (const e of P.querySelectorAll('h3,h4,.flow,.row,.note,p')) {
      if (e.tagName === 'H3') { out[at = t.text(e)] ??= []; way = flow = ''; } else if (e.tagName === 'H4') { way = t.text(e); flow = ''; } else if (e.matches('.flow') && e.nextElementSibling?.matches('ul')) flow = t.text(e);
      else { if (e.matches('.flow')) flow = ''; const under = [way, flow].filter(Boolean).join(' / '); const small = [...e.querySelectorAll('small')].map(t.text).join(' / '), copy = e.cloneNode(true); copy.querySelectorAll('small').forEach(x => x.remove()); out[at].push({ under, main: t.text(copy), small, leads: e.matches('button') }); }
    }
    return out;
  },
  pieces(e) {                                                                   // its texts, each as it stands there; only where a long name may break does one go on
    const w = document.createTreeWalker(e, NodeFilter.SHOW_TEXT), out = []; let last;
    while (w.nextNode()) { const n = w.currentNode, by = n.previousSibling; if (last && by?.tagName === 'WBR' && by.previousSibling === last) out[out.length - 1] += n.data; else out.push(n.data); last = n; }
    return out.map(s => s.replace(/\s+/g, ' ').trim()).filter(s => /[\p{L}\p{N}]/u.test(s) && s !== 'Less' && s !== 'Details');      // those two are for a phone
  },
  looks: () => [...document.querySelectorAll('#panel :is(.row,.note)')].filter(r => { const leads = r.matches('button:not(:disabled)'), arrow = getComputedStyle(r, '::after').content === '"›"', hand = getComputedStyle(r).cursor === 'pointer'; return arrow !== leads || hand !== leads; }).map(t.text),      // the rows of the panel that lead somewhere and don't show it, or the other way round
  alike() {                                                                     // the steps in the panel whose name stands there more than once, and that don't say in which slice they are, or say it of two; and those whose square doesn't tell a ⚙ from a screen
    const { now } = t.state(), rows = [...document.querySelectorAll('#panel .step')].map((r, i) => ({ n: now.shape.steps[i], name: t.text(r.querySelector('span').cloneNode(true)), small: r.querySelector('small') ? t.text(r.querySelector('small')) : '', gear: getComputedStyle(r.querySelector('.dot'), '::before').content === '"⚙"' }));
    const where = n => n.run || n.chapter, first = r => r.small.split(', ')[0];
    return rows.filter(r => r.gear !== (r.n.kind === 'processor') || rows.some(o => o !== r && o.n.name === r.n.name && (!first(r).startsWith(r.n.slice || r.n.chapter) || where(o.n) !== where(r.n) && o.n.region === r.n.region && first(o) === first(r)))).map(r => r.name);
  },
  sections: () => [...document.querySelectorAll('#panel h3')].map(h => { const w = document.createTreeWalker(h.nextElementSibling, NodeFilter.SHOW_TEXT), ink = e => getComputedStyle(e).color === getComputedStyle(document.body).color; let first; do first = w.nextNode(); while (first && !first.data.trim()); return [t.text(h), !ink(h) && ink(first.parentElement), t.strips(h)]; }),      // the headings in the panel, whether each is fainter than what stands first under it, and whether it is on a strip
  strips(e) {                                                                   // whether it stands on the grey of the lanes, from one edge of its column to the other
    const x = document.body.appendChild(document.createElement('i')); x.style.background = 'var(--band)'; const band = getComputedStyle(x).backgroundColor; x.remove();
    const box = e.closest('#panel,.rows'), left = box.getBoundingClientRect().left + box.clientLeft, r = e.getBoundingClientRect(); return getComputedStyle(e).backgroundColor === band && Math.abs(r.left - left) < 1 && Math.abs(r.right - left - box.clientWidth) < 1;
  },
  capitals: q => t.every(`${q} *`).filter(e => getComputedStyle(e).textTransform !== 'none' && e.checkVisibility()).map(t.text),      // what is written there in capitals
  contents() {                                                                  // the names in the open tab of the Contents: [what it is, its size, where its first letter stands, whether it is on a strip]
    const x = e => { const w = document.createTreeWalker(e, NodeFilter.SHOW_TEXT), r = new Range(); r.selectNodeContents(w.nextNode()); return Math.round(r.getBoundingClientRect().left); };
    return t.every('.rows :is(summary,.empty b,.lead,.row)').filter(e => e.checkVisibility()).map(e => [e.matches('summary,b') ? 'domain' : e.matches('.lead') ? 'workflow' : 'slice', parseFloat(getComputedStyle(e).fontSize), x(e), t.strips(e)]);
  },
  panels() {                                                                    // what every panel says: { "box Order": its texts, … }, each opened with the click that a reader opens it with; the rows in them that don't look like what they are; the steps that can't be told apart; the headings; and what stands in capitals
    const $ = q => document.querySelector(q), all = q => [...document.querySelectorAll(q)], out = {}, odd = [], twins = [], heads = [], capitals = new Set(), press = (key, e) => { e.click(); out[key] = t.pieces($('#panel')); odd.push(...t.looks().map(r => `${key}: “${r}”`)); heads.push(...t.sections()); t.capitals('#panel').forEach(x => capitals.add(x)); if ($('#panel .step')) twins.push(...t.alike().map(r => `${key}: “${r}”`)); };
    if ($('.land')) {
      $('#board').click(); out['the Landscape'] = t.pieces($('#panel')); press('the Landscape: open points', $('#points'));
      for (const b of all('.box')) press(`box ${land.boxes[b.dataset.box].name}`, b.firstChild);
      for (const b of all('.who')) press(`person ${b.dataset.who}`, b);
      for (const b of all('.sum')) press(`arrow ${b.getAttribute('aria-label').split(': ')[0]}`, b);
    }
    t.state().regions.forEach(({ m: { region }, g, T }, i) => {
      t.enter(i); out[region] = t.pieces($('#panel')); press(`${region}: open points`, $('#points'));
      for (const e of all('.card:not(.problem,.question,.assumption,.accepted),.spec')) press(`${region}: ${e.id}`, e);
      for (const e of all('.slice')) press(`${region}: slice ${e.dataset.slice}`, e);
      for (const e of all('.chapter button')) press(`${region}: ${g.chapters[e.dataset.chapter].id}`, e);
      for (const el in T.F) if (g.find(el)) for (const f of T.F[el].keys()) { document.getElementById(g.find(el).id).click(); press(`${region}: field ${el}.${f}`, all('#panel .row').find(r => r.querySelector('b')?.innerText === f && r.querySelector('q'))); }
    });
    return [out, odd, twins, heads, [...capitals]];
  },
  enter(i) {                                                                    // a domain's timeline, at rest: from the Landscape by its box, from another timeline by its name in the header
    if (document.querySelector('.land')) { document.querySelectorAll('.box > button')[land.boxes.findIndex(b => b.i === i)].click(); return document.querySelector('[data-do=open]').click(); }
    const s = document.querySelector('#region'); if (!s) return; s.value = i; s.dispatchEvent(new Event('change', { bubbles: true }));      // a board of one domain is there already
  },
  hits: () => [...document.querySelectorAll('#hits button')].map(b => { const small = b.querySelector('small'), copy = b.cloneNode(true); copy.querySelector('small').remove(); return [t.text(copy), t.text(small)]; }),      // of the search: [the name, what it is and where]
  shown(e) {                                                                    // whether one can read it in the panel without scrolling: under its head, and over the window's edge
    const r = e.getBoundingClientRect(), p = document.querySelector('#panel').getBoundingClientRect(), top = document.querySelector('#panel .head').getBoundingClientRect().bottom; return r.height > 0 && r.top >= top - 1 && r.bottom <= p.bottom + 1;
  },
  parts: { event: ['Stored by', 'Comes from', 'Read by', 'Taken in by another domain', 'Only checked by'], slice: ['Open', 'Accepted', 'Needs, from other slices', 'Used by'], domain: ['Workflows', 'Not built yet', 'Open'] },      // of the answer: what stands first in the panel
  whole(kind) {                                                                 // whether one can read all of the answer without scrolling
    const last = [...document.querySelectorAll('#panel h3')].filter(h => t.parts[kind].includes(t.text(h))).at(-1); let e = last;
    while (e.nextElementSibling && !e.nextElementSibling.matches('h3,.more,.steps,.wide')) e = e.nextElementSibling;
    return e.getBoundingClientRect().bottom <= document.querySelector('#panel').getBoundingClientRect().bottom + 1;
  },
  answers() {                                                                   // of every event, slice and domain of a board: [what it is, its name, whether one sees the answer whole, whether one sees where each of the two parts of a slice's begins]
    const { regions } = t.state(), out = [], ask = (kind, name) => out.push([kind, name, t.whole(kind), kind !== 'slice' || !t.first('Needs, from other slices', 'Used by').length]);
    regions.forEach(({ m, g }, i) => {
      t.enter(i); ask('domain', m.region);
      for (const n of new Map(g.cards.filter(n => n.kind === 'event' && !g.outside.has(n.lane)).reverse().map(n => [n.name, n])).values()) { document.getElementById(n.id).click(); ask('event', n.name); }
      for (const s of new Map(g.slices.filter(s => s.cards.length).reverse().map(s => [s.name, s])).values()) { document.querySelector(`.slice[data-slice="${g.slices.indexOf(s)}"]`).click(); ask('slice', s.name); }
    });
    return out;
  },
  first(...titles) { return titles.filter(q => { const h = [...document.querySelectorAll('#panel h3')].find(h => t.text(h) === q), next = h?.nextElementSibling; return !h || !t.shown(h) || !t.shown(next.matches('ul') ? next.firstElementChild : next); }); },      // those of these headings that one can't read without scrolling, with what comes first under them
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


# What somebody changed in Orders by hand: an open point of every kind, a smell that was accepted, and a name from before.
UNCHECKED = (("- outside: Payments, Stock, Shipping\n", "- outside: Payments, Stock, Shipping\n- ! Gap: nobody looks after an order that comes back\n"),
             ("- command Place order\n", "- command Place order\n  - Assumed: one basket for each customer\n"),
             ("### Reserve the items [done]\n", "### Wrap it as a gift [planned]\n- ? What does that cost?\n\n### Reserve the items [done]\n- Accepted: Reserve the items · no answer · Stock always has them\n"),
             ("- view My orders\n", "- view My orders {number: 17 ← ?, total}\n"), ("  - from Order confirmed\n", "  - from Order conformed\n"),
             ("  - caller Support: GET /orders\n", "  - caller Support: GET /orders\n\n# Log\n- 2026-12-23 09:00 ann: renamed Order taken → Order placed\n- formerly Order taken → Order placed\n"))


@functools.lru_cache(maxsize=None)
def folder():
    """The boards, drawn by the page as it is now: the example in one file, one of its domains alone, in one file and with its outline beside it, the shop with its outlines beside it, and the shop as nobody has checked it."""
    d = pathlib.Path(tempfile.mkdtemp())
    atexit.register(shutil.rmtree, d, True)
    run = lambda *args: subprocess.run([sys.executable, *map(str, args)], check=True, stdout=subprocess.DEVNULL)
    alone = shutil.copy(EXAMPLE[0], d / "order.md")                    # by itself, away from the tour that lies beside it, whose stops lead into the other two
    for name, domains in (("example", EXAMPLE), ("alone", [alone])):
        (d / name).mkdir()
        run(ROOT / "reference" / "model.py", "page", d / name / "index.html", *domains)
    run(ROOT / "reference" / "model.py", "page", d / "single", alone)
    run(ROOT / "tests" / "made_up_board.py", d / "shop")
    shutil.copytree(d / "shop", d / "unchecked")                        # the shop after somebody changed Orders without the save that checks it, and lost Support
    (d / "unchecked" / "support.md").unlink()
    f = d / "unchecked" / "orders.md"
    text = f.read_text(encoding="utf-8")
    for was, now in UNCHECKED:
        assert text.count(was) == 1, was
        text = text.replace(was, now)
    f.write_text(text, encoding="utf-8")
    return d


@functools.lru_cache(maxsize=None)
def odd():
    """The small boards of test_model.py as pages, which break every rule and have every kind of crossing and of name; and one whose domain also hears of an event by the name of its own. {board: its outlines}"""
    boards, parts = {}, {n: (ROOT / "reference" / "page" / n).read_text(encoding="utf-8") for n in ("index.html", "page.css", "page.js")}
    for texts in [*several(), [PAYMENTS + "\n### Hear of it from the bank [done]\n- event Order paid (Bank)\n", SHOP]]:
        if len(texts) == len(set(texts) - {f.read_text(encoding="utf-8") for f in EXAMPLE} - set(OUTLINES.values())):      # the example and the shop have pages of their own
            board, read = f"odd-{len(boards)}", [M.parse(t) for t in texts]
            boards[board], files = [M.write(m) for m in read], [f"{i}.md" for i in range(len(read))]
            (folder() / board).mkdir()
            for name, text in {**parts, "index.html": M.tell(parts["index.html"], M.overview(read, files)), **dict(zip(files, boards[board]))}.items():
                (folder() / board / name).write_text(text, encoding="utf-8")
    return boards


def written(board, *read, tours=""):
    """These domains as a board of their own, with their outlines beside the page, and the tours in it."""
    parts, files = {n: (ROOT / "reference" / "page" / n).read_text(encoding="utf-8") for n in ("index.html", "page.css", "page.js")}, [f"{i}.md" for i in range(len(read))]
    (folder() / board).mkdir()
    for name, text in {**parts, "index.html": M.with_tours(M.tell(parts["index.html"], M.overview(list(read), files)), tours), **dict(zip(files, map(M.write, read)))}.items():
        (folder() / board / name).write_text(text, encoding="utf-8")
    return board


@functools.lru_cache(maxsize=None)
def bare():
    """Order, with a slice that is planned by name alone."""
    m = M.parse(EXAMPLE[0].read_text(encoding="utf-8"))
    m["workflows"][0]["moments"].append({"slice": "Give the money back", "status": "planned"})
    return written("bare", m)


@functools.lru_cache(maxsize=None)
def planned():
    """Order as it would be if somebody had planned it before there was any code, beside Restaurant, which was read out of code."""
    order, restaurant = (M.parse(f.read_text(encoding="utf-8")) for f in EXAMPLE[:2])
    for w in order["workflows"]:
        w["status"] = "7 Elaborate Scenarios \u00b7 agreed \u00b7 2026-12-07"
    return written("planned", order, restaurant)


@functools.lru_cache(maxsize=None)
def begun():
    """Restaurant as it can look on the way: before it has slices; and with a workflow in the middle that is still empty, and at the end a slice that has only its scenarios, one of them about nothing that is on the board."""
    early, late = (M.parse(EXAMPLE[1].read_text(encoding="utf-8")) for _ in range(2))
    early["workflows"] = [{**w, "moments": [{k: v for k, v in mo.items() if k not in ("slice", "status")} for mo in w["moments"]]} for w in early["workflows"]]
    early["specs"], early["findings"] = [], [f for f in early["findings"] if "slice" not in f]
    late["workflows"][-1]["moments"].append({"slice": "Give the money back", "status": "planned"})
    late["workflows"].insert(1, {"name": "Close a restaurant", "moments": []})
    late["specs"] += [{"slice": "Give the money back", "title": title, "side": "command", "given": given, "when": [{"name": "Give it back", "kind": "command", "fields": []}], "then": [{"name": "Given back", "fields": []}]}
                      for title, given in (("Money goes back", []), ("Money of a restaurant goes back", [{"name": "RestaurantCreatedEvent", "fields": []}]))]
    return written("early", early), written("late", late)


# A library, for what a journey through several domains can run into. It comes back to where it was, over an event that two slices store, and it can begin outside of that circle. Two domains take in one event; two have a slice, an event and a ⚙ of the same
# name; one only takes events in, and in another order than they happen. A call could lead to two commands. One event is told only in a scenario. A domain has a note about an event that it takes in. A slice has nothing but such an event, another only its name,
# and a card is in no slice yet. A view that comes twice has its scenario at the first place alone, and a field has no source.
LIBRARY = {
    "Desk": ("Reader, Clerk", "outside: Shelf, Letters", {
        "Lend a book": [
            does("Ask for a book", "done", "Reader", "Catalogue", "Ask for book", "Book asked for"),
            does("Join the library", "done", "Reader", "Join", "Join", "Reader joined"),
            shows("See the readers", "done", "Readers", ["Reader joined"], "screen Readers (Clerk): reader"),
            hears("Lend it", "done", "Shelf", "Book found", "Lend book", "Book lent")],
        "Books that are gone": [hears("Ask once more", "done", "Shelf", "Book missing", "Ask again", "Book asked for"), "\n### Buy it again [planned]\n"],
        "Take a book back": [
            "\n- event Book looked at\n",
            does("Take it back", "done", "Clerk", "Returns", "Take book back", "Book came back") + "- spec It comes back late\n  - given Book lent\n  - when Take book back\n  - then Book came back\n  - then Fine due\n",
            asks("Tell the shelf", "done", "Book came back", "Shelf"),
            asks("Thank the reader", "done", "Book came back", "Letters")]}),
    "Shelf": ("Keeper", "outside: Desk, Letters", {
        "Find books": [
            hears("Look for it", "done", "Desk", "Book asked for", "Look for book", "Book found\n  - event Book missing").replace("(Desk)\n", "(Desk)\n  - ? Who looks for it at night?\n- event Wish passed on (Letters)\n").replace("  - from Book asked for\n", "  - from Book asked for\n  - from Wish passed on\n"),
            hears("Note it", "done", "Desk", "Book lent", "Note it", "It is noted")],
        "Keep the shelves": [
            "\n### See what came back [done]\n- event Book came back (Desk)\n- view Books that came back {shelf: 3 ← ?}\n  - from Book came back\n  - screen Shelves (Keeper): books\n",
            serves("Put it back", "done", "Desk", "Put book back", "Book is back"),
            serves("Fetch another copy", "planned", "Desk", "Fetch copy", "Copy fetched"),
            does("Count the books", "done", "Keeper", "Shelves", "Count books", "Books counted")]}),
    "Letters": ("Clerk", "outside: Desk, Shelf\n- third parties: Post office", {
        "Write to readers": [
            does("Pass on a wish", "done", "Clerk", "Wishes", "Pass on wish", "Wish passed on"),
            "\n### Know what readers wait for [done]\n- event Book asked for (Desk)\n- event Book found (Shelf)\n- event Book lent (Desk)\n- view What readers wait for\n  - from Book asked for\n  - from Book found\n  - from Book lent\n  - screen Waiting (Clerk): books\n- spec Somebody waits for a book\n  - given Book asked for\n  - then What readers wait for\n",
            "\n### Hear that a book is gone [planned]\n- event Book missing (Shelf)\n",
            hears("Note it", "done", "Desk", "Book lent", "Note it", "It is noted"),
            asks("Send it", "done", "It is noted", "Post office"),
            serves("Thank the reader", "done", "Desk", "Write thanks", "Thanks written"),
            asks("Ask for the fine", "done", "Fine due", "Post office", "Desk"),
            shows("Know who still waits", "done", "What readers wait for", ["Book found"], "screen Waiting (Clerk): books")]}),
    "Archive": ("Keeper", "outside: Shelf, Letters", {
        "Keep the records": ["\n### Keep what happened [planned]\n- event Book is back (Shelf)\n- event Thanks written (Letters)\n- event Books counted (Shelf)\n"]}),
}


@functools.lru_cache(maxsize=None)
def library():
    return written("library", *(M.parse(f"# {name}\n\n- people: {people}\n- events: {name}\n- {outside}\n" + "".join(f"\n## {w}\n\n- status: 5 Identify Outputs\n{''.join(slices)}" for w, slices in flows.items())) for name, (people, outside, flows) in LIBRARY.items()))


@functools.lru_cache(maxsize=None)
def address():
    quiet = type("Quiet", (http.server.SimpleHTTPRequestHandler,), {"log_message": lambda *args: None})
    server = type("Server", (http.server.ThreadingHTTPServer,), {"handle_error": lambda *args: None})(("127.0.0.1", 0), functools.partial(quiet, directory=str(folder())))      # a window may close while something is on its way to it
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
def page(board, size=SIZES[0], link="", dark=False, **more):
    """A board in a window of its own, as on a first visit."""
    window, errors = chrome().new_context(viewport={"width": size[0], "height": size[1]}, color_scheme="dark" if dark else "light", reduced_motion="reduce", **more), []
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
    """Every domain, opened from the Landscape on a first visit, and looked at wherever one can scroll to, then fitted; how another opens after that, at once and on the next visit; and this one by the other ways in."""
    seen = []
    for board in TWO:
        with page(board, size) as p:
            domains = p.evaluate("t.state().regions.map(r => r.m.region)")
        for domain in domains:
            other = domains[0 if domain != domains[0] else 1]
            with page(board, size) as p:
                enter(p, domain)
                x = p.evaluate("({ picked: !!t.state().now?.shape, blank: !t.names(), first: t.zoom() })")
                x.update(domain=domain, cut={"as it opens from the Landscape": p.evaluate("t.cut()")}, start={"from its box": p.evaluate("d => t.start(d)", domain)}, missing=p.evaluate("t.everywhere()"))
                p.keyboard.press("Escape")
                p.click("#fit")
                p.evaluate("t.still()")
                x.update(p.evaluate("({ title: t.title(), least: t.small(), fits: t.fits(), marks: t.marks() })"))
                x["cut"]["after Fit"] = p.evaluate("t.cut()")
                p.click("#up")
                x["cut"]["back on the Landscape"] = p.evaluate("t.cut()")
                enter(p, other)
                x["after"] = p.evaluate("t.zoom()")
                p.evaluate("[...document.querySelectorAll('.card')].at(-1).click()")
                p.click("#fit")
                p.evaluate("t.scroll(1e5, 1e5)")                        # something lit, fitted, and as far from its start as one can get
                p.select_option("#region", label=domain)
                p.evaluate("t.still()")
                x["start"]["by its name in the header"] = p.evaluate("d => t.start(d)", domain)
                p.reload()
                drawn(p)
                x["start"]["after a reload"] = p.evaluate("d => t.start(d)", domain)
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
    missing = [f"{x['domain']}: {x['missing'][0]}" for x in seen if x["missing"]]
    n["Timelines with a scroll position where a name is missing"] = of(len(missing), len(seen), f", such as {missing[0]}" if missing else "")
    n["Timelines after whose Fit another opens smaller, at once or on the next visit"] = of(len(small), len(seen), f", down to {min(small):.0%}" if small else "")
    n["Timelines with card titles under 8 px after Fit"] = count(lambda x: x["title"] < 8)
    n["The smallest card title after Fit"] = px(min(x["title"] for x in seen))
    n["Timelines with any text under 11 px after Fit"] = count(lambda x: x["least"] < 11)
    n["Timelines that Fit can't fit into the window"] = of(len(tight), len(seen), f" ({', '.join(tight)})" if tight else "")
    for k, what in enumerate(("Slices that aren't built, and say so after Fit", "Slices with something open that say so after Fit")):
        n[what] = of(*(sum(x["marks"][k][i] for x in seen) for i in (0, 1)))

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
    several = []
    for board in TWO:
        with page(board, size) as p:
            one, more = p.evaluate("t.wider()")
        several += more
        if board == "example":
            n["Specs of the example, and its journeys in one domain, that are wider than the visible board in Focus"] = of(sum(one), len(one))
    for k, what in enumerate(("that are wider than the visible board in Focus", "that show all their events in Focus without scrolling down", "that one sees whole after Fit, on the board or on their slice map")):
        n[f"Journeys through several domains {what}"] = of(sum(x[k] for x in several), len(several))
    with page("shop", size) as p:
        n["The smallest text on the shop's Landscape"] = px(p.evaluate("t.small()"))
        p.click("#panel [data-do=close]")
        p.evaluate("t.still()")
        n["The same once its panel is closed"] = px(p.evaluate("t.small()"))
    said = answers(size)
    n["Answers about an event, a slice or a domain that one sees whole, beside the Contents"] = of(sum(whole for *_, whole, _ in said), len(said))
    n["Slices whose panel shows without scrolling what they need and who uses them"] = of(sum(begins for kind, *_, begins in said if kind == "slice"), sum(kind == "slice" for kind, *_ in said))
    return n


def answers(size, contents=True):
    """Of every event, slice and domain of both boards, whether one sees its answer without scrolling."""
    said = []
    for board in TWO:
        with page(board, size) as p:
            if not contents:
                p.click("#toc")
            said += p.evaluate("t.answers()")
    return said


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
        """How often Tab has to be pressed to get there. The skip link counts as what it is: one Tab, and Enter."""
        for k in range(200):
            if p.evaluate("q => !!document.activeElement.closest(q)", goal):
                return k
            p.keyboard.press("Tab")
            if p.evaluate("document.activeElement.id === 'skip'"):
                p.keyboard.press("Enter")
                assert p.evaluate("q => !!document.activeElement.closest(q)", goal), f"the skip link doesn't lead to {goal}"
                return k + 1
        raise AssertionError(f"Tab doesn't come to {goal}")

    with page("example") as p:
        n["Stops by Tab before the first box of the Landscape"] = plain(stops(p, ".box"))
    with page("example", link="#order") as p:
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
    heads = [faint for board in TWO for _, faint, _ in panels(board)[3]]
    n["Section headings in the panels that are grey over text in ink"] = of(sum(heads), len(heads))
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


@functools.lru_cache(maxsize=None)
def panels(board):
    """What every panel of a board says, the rows that don't look like what they are, the steps that can't be told apart, the headings as sections() has them, and what stands in capitals."""
    with page(board) as p:
        return p.evaluate("t.panels()")


# ---- what agents are told ------------------------------------------------------
@functools.lru_cache(maxsize=None)
def models(board):
    """A board as model.py reads it: its domains, and the edge of each."""
    read = [M.parse(t) for t in ([f.read_text(encoding="utf-8") for f in EXAMPLE] if board == "example" else OUTLINES.values() if board == "shop" else odd()[board])]
    return read, [M.ends(m) for m in read]


def not_built(m):
    """The slices of a domain that aren't built yet, with their status."""
    return {name: v["status"] for (_, name), v in M.slices_of(m).items() if v["status"] in ("planned", "in progress")}


def places(board, domain, kinds, what, ours):
    """Where another domain takes this in from ours, or calls: its slices, as the page names them, each once."""
    e, m = next((e, m) for e, m in zip(models(board)[1], models(board)[0]) if m["region"] == domain)
    return M.uniq(f"slice {sl}" + (f" ({not_built(m)[sl]})" if sl in not_built(m) else "") for kind, whose, w, _, sl, *_ in e["crosses"] if kind in kinds and M.plain(w) == what and whose in ours)


def early(m, name):
    """What a view of this slice reads before anything has recorded it. `show` doesn't say it; model.py's check does."""
    out, seen = [], set()
    for w in m["workflows"]:
        for mo in w["moments"]:
            out += [f"{mo['view']} names “{e}”, which nothing earlier records" for e in map(M.plain, mo.get("fed_by", [])) if e not in seen and mo.get("slice") == name]
            seen |= {M.plain(e["name"]) for e in mo.get("events", [])}
    return out


def as_told(board, m, kind, name):
    """What `model.py show` says of a slice or an event, in the pieces that the panel says it in: {heading: [(the line over the list, what, where)]}. The page adds whether a slice is built, that a workflow without slices is none, and who
    stands at a slice's own edge: `show` has them in the slice's lines."""
    text, late, own, out = M.shown(m, kind, name, models(board)[1]), not_built(m), {sl for _, sl in M.slices_of(m)}, collections.defaultdict(list)
    at = lambda sl: "this slice" if kind == "slice" and sl == name else ("slice " if sl in own else "workflow ") + sl + (f" ({late[sl]})" if sl in late else "")
    pairs = lambda said: [re.fullmatch(r"(.+) \(slice (.+)\)", x).groups() for x in said.split("; ")]
    fields = lambda inner: ", with " + ", ".join(filter(None, map(M.key_of, M.split_fields(inner)))) if inner else ""

    def other(what, said):                                              # "taken by another domain: Courier, with CreateShipmentCommand"
        how, rest = said.split(": ", 1)
        to, *by = M.split_list(re.sub(r", (one|one or more) of ", ", ", rest.replace(", with ", ", ").removesuffix("; no outline says which")))
        whole = functools.partial(places, board, to, ours=M.ends(m)["names"])
        rows = [("", p) for p in whole(("event",), what)] if how.startswith("taken in") else [(f"{'with ' if how.startswith('taken') else ''}{b}, ", p) for b in by for p in whole(("calls",) if how.startswith("called") else ("command", "view"), b)]
        if rows[1:] and unsure(what, to):
            how += (", with one of these" if how.startswith("taken") else ", by one or more of these") + "; no outline says which"
        return how, [(to, a + p) for a, p in rows]

    def unsure(what, to):                                               # that domain and this one have an arrow whose calls nobody can tell apart
        return any(i["either"] for a in M.arrows(models(board)[1]) if a["kind"] == "call" and {a["from"], a["to"]} == {to, m["region"]} for i in a["items"] if what in [M.plain(p[0]) for p in i["from"] + i["to"]])

    def gives(taken):                                                   # where a view goes that no other slice reads, and a call that no other domain takes: the slice's own lines have it
        home, ours, reads = M.homes(models(board)[1]), M.ends(m)["names"], M.links(m)[2]
        for mo in [mo for w in m["workflows"] for mo in w["moments"] if mo.get("slice") == name]:
            r, view = mo.get("reader") or {}, mo.get("view")
            who = r.get("caller")
            if view and r and not r.get("processor") and {s for _, s in reads[view]} == {name}:
                by_hand = who in ours or {who, r.get("role")} & set(m["lanes"].get("roles", []))
                yield f"{view} is read " + (f"by {who}{'' if by_hand else ', another system'}" if who and (by_hand or who not in home) else f"directly by {who}" if who else (f"by {r['role']}, " if r.get("role") else "") + f"on the screen {r.get('screen') or '??? ' + r['placeholder']}")
            for t in (mo.get("trigger") or {}, r):
                if t.get("calls") and t.get("processor") and f"⚙ {t['processor']}" not in taken:
                    yield f"⚙ {t['processor']} calls {t['calls']}" + ("" if t["calls"] in ours else ", where nothing takes it" if t["calls"] in home else ", another system")
    if kind == "slice":
        lines_, *parts = re.split(r"\n\n(?=Needs, from|Used by:|On the timeline:)", text)
        lines = {p.split(":")[0]: p.split("\n")[1:] for p in parts}
        out["Open"] = [("", note, "") for note in re.findall(r"^ *- (! .*|\? .*|Assumed:.*)$", lines_, re.M)]
        out["Open"] += [("", f"! {M.says(x)}", "") for x in M.loose_ends(models(board)[1]) if x.get("slice") == name and x["from" if x["rule"] == "Call nobody takes" else "to"] == m["region"]]
        for l in lines.get("Needs, from other slices", []):
            what, inner, sl = re.fullmatch(r"- (.+?)(?: \{(.*)\})? from slice (.+)", l).groups()
            first, *more = M.split_list(sl) if sl[:3] != "???" else [""]
            out["Needs, from other slices"].append(("", what, (", ".join(["from " + at(first)] + [at(x)[6:] for x in more]) if first else "nothing stores it") + fields(inner)))
        for l in lines.get("Used by", []):
            what, said = re.fullmatch(r"- (.+?) is (.+)", l).groups()
            if said.startswith("read by "):
                out["Used by"] += [(f"{what} is read by", a, at(sl)) for a, sl in pairs(said[8:])]
            else:
                how, rows = other(what, said)
                out["Used by"] += [(f"{what} is {how}", *r) for r in rows]
        out["Used by"] += [("", x, "") for x in M.uniq(gives([l[2:].split(" is ")[0] for l in lines.get("Used by", [])]))]
        out["Used by"] = out["Used by"] or [("", "Nothing on this board uses it.", "")]
        return out
    first, *rest = text.split("\n")
    out["Fields"] = [k for k in map(M.key_of, M.split_fields((re.search(r" \{(.*)\}$", first) or ["", ""])[1])) if k]
    for l in rest:
        if l.startswith("lane: "):
            out["lane"] = l[6:]
        elif l.startswith("stored by: "):
            out["Stored by"] = [("", "No command" if a == "no command" else a, at(sl)) for a, sl in pairs(l[11:])]
        elif l.startswith("read by: "):
            out["Read by"] = [("", a, at(sl)) for a, sl in pairs(l[9:])] if "(slice " in l else []
        elif re.match(r"(given|when|then) in specs of: ", l):
            out["Specs"] += [f"{l[:5].strip()} in {x}" for x in l.split(": ", 1)[1].split("; ")]
        elif l.startswith("note: "):
            out["notes"].append(l[6:])
        else:
            how, rows = other(name, l)
            out["Taken in by another domain"] += [("", *r) for r in rows]
    return out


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


def test_a_timeline_opens_at_its_start():
    """From its box, by the domain's name in the header and after a reload: at the left and at the top, at a size one can read, with nothing lit, and what the domain does beside it."""
    if not browser():
        return
    bad = [f"{x['domain']} at {w} × {h}, {how}: {wrong}" for w, h in SIZES for x in timelines((w, h)) for how, wrong in x["start"].items() if wrong]
    assert not bad, f"{len(bad)} times not. " + "; ".join(bad[:4])


def test_the_board_moves_no_further_than_it_has_to():
    """Along every journey and every spec's story, there and back, the card one is at is in view, under the names. When it was already, the board stays where it is; and it moves down only for what doesn't fit from its top edge, not counting the pixel and a half that the ring and the browser's rounding can add."""
    if not browser():
        return
    steps, bad = 0, []
    for size in (*SIZES, (1440, 700)):                                  # and in a low window, where more of a timeline hangs out below
        for board, tab in (("example", "journeys"), ("example", "specs"), ("shop", "journeys")):
            with page(board, size) as p:
                walked, wrong, _ = p.evaluate("tab => t.walks(tab)", tab)
                assert walked, f"no {tab} on the {board}"
                steps, bad = steps + walked, bad + [f"{size[0]} × {size[1]}, {w}" for w in wrong]
    print(f"     ({steps} steps)")
    assert not bad, f"{len(bad)} of {steps}: " + "; ".join(bad[:4])


def test_an_empty_workflow_has_a_column_of_its_own():
    """A workflow that is still empty stands between two others: the three names lie side by side, none over the next."""
    if not browser():
        return
    with page(begun()[1]) as p:
        boxes = p.evaluate("[...document.querySelectorAll('#ruler .chapter button')].map(e => { const r = e.getBoundingClientRect(); return [e.innerText, r.left, r.right]; })")
    assert "Close a restaurant" in boxes[1][0] and all(a[2] <= b[1] for a, b in zip(boxes, boxes[1:])), boxes


def test_the_landscape_fades_no_name():
    """While a box's arrows are lit, the other boxes lose their fill and outline, and nothing of them is made see-through."""
    if not browser():
        return
    with page("shop") as p:
        p.locator(".box > button").nth(1).hover()
        p.wait_for_function("document.querySelector('.lit .box:not(.on)')")
        p.wait_for_timeout(300)
        seen = p.evaluate("[...document.querySelectorAll('.box, .box *')].map(e => getComputedStyle(e).opacity)")
    assert set(seen) == {"1"}, sorted(set(seen))


def test_no_name_breaks_inside_a_word_on_the_landscape():
    """Beside a wide count, such as 3 (2 not built), a box has less room for its names. Where a word has too little, all boxes get wider, by up to half; where every word has room, they are as wide as ever. One that is longer still breaks, and stays in its box."""
    if not browser():
        return
    look = """() => { const boxes = t.every('.box'), broken = [], out = boxes.flatMap(b => [...b.querySelectorAll('button')].filter(e => { const r = e.getBoundingClientRect(), s = b.getBoundingClientRect(); return r.left < s.left || r.right > s.right; }));
      for (const b of boxes) { const all = document.createTreeWalker(b, NodeFilter.SHOW_TEXT); for (let n; n = all.nextNode();) for (const w of n.data.matchAll(/\\S+/g)) { const r = document.createRange(); r.setStart(n, w.index); r.setEnd(n, w.index + w[0].length); if (new Set([...r.getClientRects()].map(q => Math.round(q.top))).size > 1) broken.push(w[0]); } }
      return { broken, out: out.length, wide: [...new Set(boxes.map(b => b.offsetWidth))] }; }"""
    order, restaurant, courier = (f.read_text(encoding="utf-8") for f in EXAMPLE)
    for slice_ in ("Accept the order", "Reject the order"):             # so of Restaurant's three events two are taken in by what isn't built
        assert order.count(f"### {slice_} [done]") == 1
        order = order.replace(f"### {slice_} [done]", f"### {slice_} [planned]")
    boards = {**dict.fromkeys(TWO, "as ever"), "ahead": "as ever", "keeper": "wider", "captain": "broken"}
    for board, who in (("ahead", "Customer"), ("keeper", "Warehousekeeper"), ("captain", "Donaudampfschifffahrtskapitaensgehilfe")):
        written(board, *(M.parse(text) for text in (order, restaurant.replace("Customer", who), courier)))
    for board, want in boards.items():
        with page(board) as p:
            now = p.evaluate(look)
            wide = now["wide"][0]
            assert len(now["wide"]) == 1 and not now["out"], (board, now)
            assert {"as ever": wide == 220 and not now["broken"], "wider": 220 < wide < 330 and not now["broken"], "broken": wide == 330 and now["broken"]}[want], (board, now)
            assert p.evaluate("t.every('.sum').every(e => !/ $/.test(e.innerText)) && !t.cut().length"), board


def test_the_landscape_is_fitted_in_its_own_typeface():
    """It is drawn before the typefaces are there, in one that the computer has, and that may be wider. Then its size mustn't stay the one for that: here it would be a hundredth smaller, and on GitHub it was."""
    if not browser():
        return
    shutil.copytree(folder() / "shop", folder() / "wide")
    css, narrow = (folder() / "wide" / "page.css").read_text(encoding="utf-8"), '--narrow:"Barlow Semi Condensed",'
    assert css.count(narrow) == 1, "page.css has the names' typeface in another way now"
    (folder() / "wide" / "page.css").write_text(css.replace(narrow, narrow + "monospace,"), encoding="utf-8")
    for size in SIZES:
        zooms = []
        for board in ("shop", "wide"):
            with page(board, size) as p:
                zooms.append(p.evaluate("[zoom, Math.min(1, scroll.clientWidth / whole.w, scroll.clientHeight / whole.h), scroll.scrollLeft, scroll.scrollTop]"))
        assert zooms[0] == zooms[1] and zooms[0][0] == zooms[0][1] and zooms[0][2:] == [0, 0], (size, zooms)


def test_where_the_columns_stand():
    """Under 1730 px both stand on the left, the Contents over the panel, and when one of them is closed the other has the whole height. From there on, one stands on each side. The board has all the rest of the window. Under 1280 px, the
    Contents lie over the panel until something is picked."""
    if not browser():
        return
    look = """() => { const at = q => { const e = document.querySelector(q), r = e.getBoundingClientRect(); return e.checkVisibility() ? [r.left, r.top, r.right, r.bottom].map(Math.round) : null; }; return ['main', '#list', '#panel', '.stage'].map(at); }"""
    for (w, h), one, both in (((821, 700), True, False), ((1279, 800), True, False), ((1280, 720), True, True), ((1440, 600), True, True), ((1440, 900), True, True), ((1729, 1000), True, True), ((1730, 1000), False, True), ((1920, 1080), False, True)):
        with page("example", (w, h), "#order--event-orderplacedevent") as p:
            top, high = 58, h - 58
            split = top + high - round(min(max(high * .667, 560), high - min(200, high * .4)))      # the panel has two thirds, and in a low window all but 200 px
            column = lambda a, b: [0, a, 372, b]

            def stands(contents, panel):
                p.evaluate("t.still()")
                main, *got = p.evaluate(look)
                left = 372 if one and (contents and both or panel) else 292 if contents and not one else 0
                want = [None if not contents else column(top, h) if one and not (panel and both) else column(top, split) if one else [0, top, 292, h],
                        None if not panel else column(split if contents and both else top, h) if one else [w - 372, top, w, h], [left, top, w - 372 if panel and not one else w, h]]
                assert main == [0, top, w, h] and all(a == b or a and b and max(abs(x - y) for x, y in zip(a, b)) <= 1 for a, b in zip(got, want)), f"at {w} × {h}, {'with' if contents else 'without'} the Contents and {'with' if panel else 'without'} the panel: {got}, not {want}"
                assert not p.evaluate("t.cut()"), (w, h, contents, panel)

            stands(both, True)
            p.click("#toc")
            stands(not both, True)
            if not both:                                                # they go when something is picked
                assert p.evaluate("getComputedStyle(document.querySelector('#list')).zIndex") > "0"
                p.click("#list [data-at='0|slice|2']")
                stands(False, True)
            p.keyboard.press("Escape")
            p.click("#panel [data-do=close]")
            stands(False, False)
            p.click("#toc")
            stands(True, False)
            p.click("#list .tabs .plain")
            stands(False, False)
            p.click(".card.command")
            stands(False, True)
    said = answers(SIZES[0], contents=False)
    assert sum(whole for *_, whole, _ in said) >= 152 and all(begins for *_, begins in said), "without the Contents one sees nearly every answer whole"


def test_the_board_stays_where_it_is_while_a_column_comes_and_goes():
    """What one sees of a timeline keeps its place on the screen when the Contents or the panel open and close, by the button, the × or Esc. One that has just been brought up stands at its start."""
    if not browser():
        return
    for size in SIZES:
        with page("example", size, "#order") as p:
            def moved(*clicks):
                """How far the board goes on the screen when these are pressed."""
                was = p.evaluate("(t.scroll(900, 0), document.querySelectorAll('.card')[20].getBoundingClientRect().left)")
                for c in clicks:
                    p.keyboard.press(c) if c == "Escape" else p.click(c)
                    p.evaluate("t.still()")
                return round(p.evaluate("document.querySelectorAll('.card')[20].getBoundingClientRect().left") - was)

            for what in (("#toc",), ("#panel [data-do=close]",), ("#points",), ("#points",), ("#toc",), ("#points",), ("#toc", "#toc"), ("#panel [data-do=close]", "#toc")):
                assert moved(*what) == 0, (size, what)
            p.evaluate("t.scroll(900, 0)")                              # both are closed by now: a card in the middle that one clicks stays where it is, though the panel comes with it, and goes again
            card = "[...document.querySelectorAll('.card')].find(e => { const r = e.getBoundingClientRect(), s = t.stage(); return r.left > s.left + 600 && r.right < s.right - 400; })"
            was = p.evaluate(f"(window.one = {card}, one.getBoundingClientRect().left)")
            for do in ("one.click()", "document.querySelector('[data-do=close]').click()"):
                p.evaluate(do)
                p.evaluate("t.still()")
                assert abs(p.evaluate("one.getBoundingClientRect().left") - was) < 1, (size, do)
            p.select_option("#region", label="Courier")                 # and with both closed, a timeline still comes up at its start
            p.evaluate("t.still()")
            assert p.evaluate("[document.querySelector('#scroll').scrollLeft, document.querySelector('#scroll').scrollTop, !document.querySelector('#panel').innerHTML]") == [0, 0, True], size
            p.evaluate("goTo('0|card|' + regions[0].g.cards.find(n => n.col === 2).id)")      # in view from there, and also if the board had gone aside for the panel
            p.evaluate("t.still()")
            assert p.evaluate("[document.querySelector('#scroll').scrollLeft, !!document.querySelector('#panel').innerHTML, t.free(document.querySelector('.card.cur'))]") == [0, True, True], size


def test_the_landscape_and_the_slice_map_follow_their_room():
    """Whenever a column comes or goes, the window changes or a line comes over the board, the Landscape is fitted into the room that it has then, and so is the slice map. A Landscape that somebody has zoomed by hand stays as it is, until Fit."""
    if not browser():
        return
    fitted = "[+zoom.toFixed(4), +Math.max(.6, Math.min(1, t.stage().width / whole.w, t.stage().height / whole.h)).toFixed(4)]"
    for size in SIZES:
        with page("shop", size) as p:
            seen = []

            def fits(how):
                p.evaluate("t.still()")
                now, want = p.evaluate(fitted)
                assert now == want, f"at {size[0]}, {how}: it is drawn at {now:.1%}, and there is room for {want:.1%}"
                assert p.evaluate("!t.cut().length && !scroll.scrollLeft && !scroll.scrollTop && (zoom === .6 || t.within(document.querySelector('#size').getBoundingClientRect(), t.stage()))"), (size, how)
                seen.append(now)

            fits("as it opens")
            for how, do in (("without the panel", "#panel [data-do=close]"), ("without the Contents", "#toc"), ("with the panel, for a box", ".box > button"), ("without it again", "Escape"), ("with the open points", "#points"), ("with both", "#toc")):
                p.keyboard.press(do) if do == "Escape" else p.click(do)
                fits(how)
            for w, h in ((1100, 700), (1000, 500), (1500, 640), (1729, 900), (1730, 900), size):
                p.set_viewport_size({"width": w, "height": h})
                fits(f"in a window of {w} × {h}")
            p.evaluate("location.hash = '#orders--event-no-such-event'")
            p.wait_for_function("document.querySelector('#notice p')")
            p.click("#up")
            fits("back from a timeline")
            p.evaluate("notice('A line over the board'.repeat(40))")
            fits("under a line over the board")
            assert len(set(seen)) > 4, f"it never changed: {seen}"
            p.click("#in")
            own = p.evaluate("zoom")
            for do in ("#toc", "#points", "#toc", "#points"):
                p.click(do)
                p.evaluate("t.still()")
                assert p.evaluate("zoom") == own, "somebody zoomed it by hand"
            p.click("#fit")
            fits("after Fit")
            p.set_viewport_size({"width": 1000, "height": 420})
            p.evaluate("t.still()")
            assert p.evaluate("zoom") < .5 and p.evaluate("t.within(document.querySelector('#size').getBoundingClientRect(), t.stage())"), "since Fit it shows all of it, however small, and no longer stops at 60%"

        with page("example", size, "#order") as p:                      # the slice map
            p.click("#fit")
            wide = set()

            def lies(how):
                p.evaluate("t.still()")
                n, tile, most = p.evaluate("[+document.querySelector('#map').style.getPropertyValue('--n'), document.querySelector('.tile').offsetWidth, Math.max(...[...document.querySelectorAll('.tiles')].map(e => e.children.length))]")
                assert p.evaluate("!!document.querySelector('.mapped') && t.fits() && t.small() >= 11 && !t.cut().length"), f"at {size[0]}, {how}: the slice map isn't in the window as a whole"
                room = p.evaluate("t.stage().height - 16")
                less = p.evaluate("n => { const map = document.querySelector('#map'); map.style.setProperty('--n', n - 1); const h = map.offsetHeight; map.style.setProperty('--n', n); return h; }", n) if n > 1 else 1e9
                assert 160 <= tile and (tile <= 330 or n == most) and (less > room or p.evaluate("n => (t.stage().width - 32 - 14 * (n - 2)) / (n - 1) > 330", n)), f"at {size[0]}, {how}: {n} columns of {tile} px are more than it needs"
                wide.add(round(p.evaluate("t.stage().width")))

            lies("as it comes")
            for how, do in (("without the panel", "#panel [data-do=close]"), ("without the Contents", "#toc"), ("with the open points", "#points"), ("with both", "#toc")):
                p.click(do)
                lies(how)
            for w, h in ((1300, 800), (1729, 900), (1730, 900), size):
                p.set_viewport_size({"width": w, "height": h})
                lies(f"in a window of {w} × {h}")
            assert len(wide) > 3


def test_the_columns_have_their_room_from_the_start():
    """Before the outlines have come, and before the script has: so nothing in the header, and not the board either, jumps aside when they do. Also for whoever has closed the Contents."""
    if not browser():
        return
    at = "['.stage', '#toc', '.find', '#points', '.zoom'].map(q => { const r = document.querySelector(q).getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom].map(Math.round); })"
    for size in (*SIZES, (1100, 800), (390, 844)):
        for board, link in (("shop", ""), ("shop", "#orders"), ("single", "")):
            for closed in (False, True):
                with chrome().new_context(viewport={"width": size[0], "height": size[1]}) as window:
                    if FONTS:
                        window.route(re.compile(r"^https://fonts\.googleapis\.com/"), typefaces)
                    held, p = {"js": [], "md": []}, window.new_page()
                    p.route(re.compile(r"page\.js$"), lambda r: held["js"].append(r))
                    p.route(re.compile(r"\.md$"), lambda r: held["md"].append(r))
                    p.add_init_script("window.t = { fonts: () => Promise.allSettled([...document.fonts].map(f => f.load())) }")
                    p.goto(f"{address()}/{board}/{link}", wait_until="commit")
                    if closed:
                        p.evaluate("localStorage.setItem('event-model-view', '{\"list\":false}')")
                    p.wait_for_selector("#panel", state="attached")
                    p.evaluate("t.fonts()")
                    early = p.evaluate(at)                              # the page alone
                    while not held["js"]:
                        p.wait_for_timeout(20)
                    held["js"].pop().continue_()
                    while len(held["md"]) < (10 if board == "shop" else 1):
                        p.wait_for_timeout(20)
                    p.evaluate("t.fonts()")
                    then = p.evaluate(at)                               # the script waits for the outlines
                    for r in held["md"]:
                        r.continue_()
                    p.wait_for_function("document.querySelector('#board').children.length")
                    p.evaluate("t.fonts().then(() => new Promise(requestAnimationFrame))")
                    now = p.evaluate(at)
                    where = f"{board}{link} at {size[0]}{', the Contents closed' if closed else ''}"
                    assert then == now, f"{where}: {then}, and with the outlines {now}"
                    assert early == now or closed and size[0] >= 1730, f"{where}: {early}, and with the script {now}"      # before the script nobody knows that they are closed


def test_the_zoom_buttons_cover_nothing():
    """On a computer they stand in the header with *Focus*, beside what else is there, and never over a card. On a phone there is no room for that. In a window under 1000 px two buttons go without their words, so that the domain's name and
    the search keep their width."""
    if not browser():
        return
    for size in (*SIZES, (1280, 720), (1000, 700), (999, 700), (821, 600)):
        for board, link in (("shop", ""), ("example", "#restaurant--event-restaurantorderpreparedevent"), ("alone", "")):
            with page(board, size, link) as p:
                over = p.evaluate("""() => { const all = [...document.querySelectorAll('#toc,#up,#title,.find,#points,.zoom')].filter(e => e.checkVisibility()).map(e => [e.id || e.className, e.getBoundingClientRect()]).sort((a, b) => a[1].left - b[1].left), head = document.querySelector('header').getBoundingClientRect(), wrong = [];
                  all.forEach(([name, r], i) => { if (r.top < head.top || r.bottom > head.bottom || r.left < 8 || r.right > innerWidth - 8) wrong.push(`${name} isn't in the header`); if (i && r.left < all[i - 1][1].right + 8) wrong.push(`${name} touches ${all[i - 1][0]}`); });
                  const b = document.querySelector('#fit'), r = b.getBoundingClientRect(); if (document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2) !== b) wrong.push('nobody can press Fit');
                  for (const [q, least] of [['#title', 45], ['.find', 175]]) if (document.querySelector(q).offsetWidth < least) wrong.push(`${q} has only ${document.querySelector(q).offsetWidth} px`);
                  if ([...document.querySelectorAll('#toc,#up')].some(e => e.offsetWidth && e.querySelector('span').checkVisibility() !== innerWidth >= 1000)) wrong.push('Contents and Landscape don’t have their words where there is room for them, or have them where there is none');
                  return wrong; }""")
                assert not over, (size, board, over)


def test_what_one_points_at_stays_until_one_points_at_something_else():
    """While nothing is picked, the panel goes on saying what one has pointed at last, so that one can get to its buttons: the pointer crosses the board on the way, and the panel follows only where it rests. Once something is picked, that comes
    back. With the panel closed by hand, pointing only lights a journey."""
    if not browser():
        return
    middle = "q => { const e = q[0] === '=' ? [...document.querySelectorAll('.box')].find(b => b.querySelector('button').firstChild.data === q.slice(1)) : [...document.querySelectorAll(q)].find(e => t.within(e.getBoundingClientRect(), q.startsWith('#panel') ? document.querySelector('#panel').getBoundingClientRect() : t.stage())), r = e.getBoundingClientRect(); return [r.x + r.width / 2, r.y + Math.min(r.height / 2, 60)]; }"

    @contextlib.contextmanager
    def pointer(board, size, link=""):
        """A page whose clock goes only when it is told to, so that a slow computer changes nothing; and three ways to use the mouse."""
        with page(board, size, link) as p:
            p.clock.install()
            at = [0, 0]

            def go(to, ms=0):
                """There, as a hand does it: fast at first and slowly at the end. Then the pointer rests."""
                to = p.evaluate(middle, to) if isinstance(to, str) else to
                for k in range(1, 41) if ms else [40]:
                    e = 1 - (1 - k / 40) ** 2
                    p.mouse.move(at[0] + (to[0] - at[0]) * e, at[1] + (to[1] - at[1]) * e)
                    p.clock.run_for(ms // 40)
                at[:] = to
                p.clock.run_for(400)
            says = lambda: p.evaluate("document.querySelector('#panel h2')?.innerText ?? ''")
            lit = lambda: p.evaluate("!!document.querySelector('.lit')")
            beside = lambda: go(p.evaluate("(() => { const r = t.stage(); return [r.right - 5, r.bottom - 5]; })()"))
            yield p, go, says, lit, beside

    for size in SIZES:
        with pointer("shop", size) as (p, go, says, lit, beside):
            p.evaluate("(window.heard = [], new MutationObserver(() => heard.push(document.querySelector('#panel h2')?.innerText)).observe(document.querySelector('#panel'), { childList: true }))")
            far, near = ("Customers", "Stock") if size == SIZES[0] else ("Payments", "Orders")      # the box farthest from the panel, and one on the way
            go(f"={far}")
            assert says() == far and lit() and p.get_attribute("#points", "aria-expanded") == "false", (size, says())
            for ms in (400, 1000, 2400):
                p.evaluate("heard.length = 0")
                go("#panel [data-do=open]", ms)
                assert p.evaluate("[heard, t.state().now]") == [[], None] and says() == far and lit(), (size, ms, p.evaluate("heard"))      # and once in the panel, it is lit again
                go(f"={far}", 400)
            beside()
            assert says() == far and not lit(), "beside the boxes the board is calm, and the panel still says it"
            go(f"={near}")
            assert says() == near, "until one points at something else"
            p.keyboard.press("Escape")
            assert says() == "Landscape" and p.get_attribute("#points", "aria-expanded") == "false", "the panel at rest, and nobody has asked for the open points"
            beside()
            go(f"={far}")
            p.evaluate("document.querySelector('#board').click()")      # beside the boxes
            assert says() == "Landscape"
            beside()
            go(f"={far}")
            go("#panel [data-do=open]", 1000)
            p.mouse.down()
            p.mouse.up()                                                # the button on the first screen
            assert p.evaluate("[t.state().m?.region, !!t.state().now]") == [far, False] and says() == far

        with pointer("example", size, "#order") as (p, go, says, lit, beside):      # on a timeline
            go("#board .card.event")
            name = says()
            assert name.endswith("Event") and p.evaluate("location.hash") == "#order"
            go("#panel button.row", 1000)
            title = p.evaluate("document.querySelector('#panel button.row b').innerText")
            p.mouse.down()
            p.mouse.up()
            assert says() == title
            p.evaluate("document.querySelector('[data-do=back]').click()")
            assert says() == name and p.evaluate("document.querySelector('.card.cur')?.innerText.split('\\n')[0]") == name, "whoever has used the panel has picked what it said"
            beside()
            go("#board .card.command")
            assert says().endswith("Command"), "pointing at another one, while something is picked"
            beside()
            assert says() == name and p.evaluate("!!document.querySelector('.card.cur')"), "what is picked comes back"
            p.keyboard.press("Escape")
            p.evaluate("document.querySelector('#panel [data-do=close]').click()")
            go("#board .card.command")
            assert says() == "" and lit(), "closed by hand, it stays closed"

        with pointer("example", size, "#order") as (p, go, says, lit, beside):      # in Focus, which can be pressed while the panel keeps something. That is picked then, so it comes back whenever the pointer moves on; and pointing fades nothing
            go("#board .card.command")
            name = says()
            beside()
            assert says() == name and p.evaluate("[t.state().now, document.querySelector('#alone').disabled]") == [None, False], (size, name)
            p.click("#alone")
            p.clock.run_for(400)
            picked = "[!!document.querySelector('.stage.alone'), t.state().now?.at.name, t.every('#board .card').length, t.every('.card').filter(e => / 7px(?! inset)/.test(getComputedStyle(e).boxShadow)).map(e => e.id).join(), document.querySelector('#lines').innerHTML]"
            was = p.evaluate(picked)
            assert was[:2] == [True, name], (size, was)
            for q in ("#board .card.event", "#board .card.view", "#ruler .slice", "#panel button.row"):
                go(q)
                assert not lit() and p.evaluate(picked) == was and (q[1] == "p" or says() != name), (size, q, says())
                go(p.evaluate("t.empty()"))
                assert says() == name, (size, q, says())
            go('#board .card.command[id^="1|"]')                        # on a picture of several domains, a card of another one: the panel says it as that domain's, and one stays where one was
            assert says() != name and p.evaluate("[t.text(document.querySelector('#panel .walk > span')).split(' ')[0], t.state().m.region, document.querySelector('#region').selectedOptions[0].text]") == ["Restaurant", "Order", "2 domains"], (size, says())
            pointed, own = p.evaluate("t.pieces(document.querySelector('#panel'))"), p.evaluate("t.state().now.at.dom.id")
            go(p.evaluate("t.empty()"))
            assert says() == name and p.evaluate(picked) == was, (size, says())
            clicked = p.evaluate("""own => { document.querySelector('#board .card.command[id^="1|"]').click(); const said = t.pieces(document.querySelector('#panel')); document.getElementById(own).click(); return said; }""", own)
            assert pointed == clicked and len(clicked) > 8, ("with its fields and all else that a click on it shows", set(pointed) ^ set(clicked))
            p.clock.run_for(400)
            go("#board .card.event")
            p.keyboard.press("Escape")
            assert lit() and says() == name, "the whole timeline is back, and the panel says what is lit there"


def test_a_button_shows_what_it_has_opened_and_closes_it():
    """The Contents and the open points: a line under the button while they are there, on the Landscape and on a timeline, and a second press closes them. So it is on a phone."""
    if not browser():
        return
    for size, more in ((SIZES[0], {}), (SIZES[1], {}), ((1100, 800), {}), ((390, 844), {"is_mobile": True, "has_touch": True})):
        with page("example", size, **more) as p:
            def state(q):
                return p.evaluate("q => { const b = document.querySelector(q), s = getComputedStyle(b).boxShadow; return [b.getAttribute('aria-expanded') === 'true', s !== 'none', document.getElementById(b.getAttribute('aria-controls')).checkVisibility()]; }", q)

            for where in ("Landscape", "Order"):
                if where == "Order":
                    p.evaluate("t.enter(0)")
                assert state("#points") == [False] * 2 + [where == "Landscape" and size[0] > 820], (size, where)      # on a computer the panel is there at rest and says something else; before Order it has been closed
                p.click("#points")
                assert state("#points") == [True] * 3 and p.inner_text("#panel h2") == "Open points", (size, where)
                p.click("#points")
                assert state("#points") == [False] * 3, (size, where)
                p.click("#points")
                p.evaluate("document.querySelector('.box > button,.card.event').click()")
                assert state("#points")[:2] == [False] * 2, (size, where, "the panel says something else by now")
                p.click("#points")
                assert state("#points") == [True] * 3, (size, where)
                was = state("#toc")
                assert was == [size[0] >= 1280] * 3, (size, where)
                for turn in (1, 2):
                    p.click("#toc")
                    assert state("#toc") == [was[0] != bool(turn % 2)] * 3, (size, where, turn)
                p.click("#points")
            for there in (False, True) if size[0] >= 1280 else ():      # on the next visit the Contents are as one has left them
                p.click("#toc")
                p.reload()
                drawn(p)
                assert state("#toc") == [there] * 3, (size, there)


def test_the_first_press_shows_the_open_points_and_the_next_one_hides_them():
    """On the Landscape the panel lists them from the start. The first press leaves that list where it is, says what it is, and marks the button; the next one closes it, and another brings it back. The board doesn't move, and the keyboard's focus stays on
    the button. `Esc` leads back to the panel at rest, and from what a row leads to one comes back to the list."""
    if not browser():
        return
    look = """() => { const P = document.querySelector('#panel'), b = document.querySelector('#points'), r = document.querySelector('#size').getBoundingClientRect(), all = q => [...P.querySelectorAll(q)].map(t.text);
      return { title: all('.top'), line: all('.act'), rows: all('.row,p'), heads: all('h3'), asked: b.ariaExpanded === 'true' && getComputedStyle(b).boxShadow !== 'none', board: [r.left, r.top, r.width].map(Math.round), focus: document.activeElement === b }; }"""
    for size in SIZES:
        for board, says in (("example", "28 open points"), ("shop", "4 open points"), ("unchecked", "9 open points")):
            with page(board, size) as p:
                def press(key="Enter"):
                    p.keyboard.press(key)
                    p.evaluate("t.still()")
                    return p.evaluate(look)
                rest = p.evaluate(look)
                assert rest["title"] == ["Landscape"] and not rest["asked"] and "Open points" in rest["heads"], (size, board, rest)
                p.focus("#points")
                for turn in (1, 2):
                    there = press()
                    assert (there["title"], there["line"], there["asked"], there["focus"]) == (["Landscape Open points"], [says], True, True), (size, board, turn, there)
                    assert there["rows"] == rest["rows"] and there["board"] == rest["board"], (size, board, turn, "the list or the board has changed")
                    assert there["heads"] == rest["heads"][board != "unchecked":], (size, board, "the title says it already, unless what isn't checked stands above the domains")
                    gone = press()
                    assert not gone["title"] and not gone["asked"] and gone["focus"], (size, board, turn, "the next press doesn't close it")
                press()
                p.evaluate("document.querySelector('#panel button.row').click()")
                p.evaluate("document.querySelector('#panel [data-do=back]').click()")
                assert p.evaluate(look)["title"] == ["Landscape Open points"], (size, board, "back from a domain's list")
                assert press("Escape")["title"] == ["Landscape"] and not p.evaluate(look)["asked"], (size, board)


def test_the_key_says_what_the_colours_stand_for():
    """Under a timeline, and under its slice map: first the kinds of card, each square in the colour that its cards have, in light and dark, and with the word that the panel has for them. All of the key can be read, on two lines at the most from 1280 px on.
    The Landscape has a key of its own, a phone has none, and in a contrast theme it doesn't speak of colours."""
    if not browser():
        return
    for dark in (False, True):
        with page("example", dark=dark) as p:
            assert not p.is_visible("#key"), "the Landscape's own key is enough there"
            seen = {}
            for i in range(3):                                          # Order has no outside caller, and only Order has an automation
                p.evaluate("i => t.enter(i)", i)
                assert p.is_visible("#key")
                seen |= p.evaluate("""() => Object.fromEntries(['event', 'command', 'view', 'screen', 'caller', 'processor'].flatMap(kind => {
                  const card = document.querySelector(`#board .card.${kind}:not(.ghost)`), dot = document.querySelector(`#key .dot.${kind === 'caller' ? 'screen' : kind}`); if (!card) return [];
                  const fill = e => t.rgb(getComputedStyle(e).backgroundColor).join(), gear = e => getComputedStyle(e, '::before').content.includes('⚙'), own = fill(card); card.click(); const said = document.querySelector('#panel .top');
                  const out = [kind, { same: !!dot && own === fill(dot) && own === fill(said.querySelector('.dot')), gear: !!dot && gear(dot), word: t.text(said).split(' · ')[0], key: dot ? t.text(dot.parentElement) : '' }]; document.querySelector('#panel [data-do=close]').click(); return [out]; }))""")
            assert set(seen) == {"event", "command", "view", "screen", "caller", "processor"}, seen
            for kind, s in seen.items():
                assert s["same"] and s["gear"] == (kind == "processor") and s["word"].lower().split()[-1] in re.findall(r"\w+", s["key"]), (dark, kind, s)
            assert p.evaluate("[...document.querySelectorAll('#key > span')].findIndex(e => !e.querySelector('.dot'))") == 5, "they come first"
            p.click("#fit")
            assert p.is_visible(".mapped") and p.is_visible("#key"), "the slice map has the same colours"
    for w, h in (*SIZES, (1280, 720), (1366, 768), (1536, 864), (1000, 800), (821, 800)):
        with page("example", (w, h), "#order") as p:
            high, out = p.evaluate("(() => { const k = document.querySelector('#key'), r = k.getBoundingClientRect(); return [r.height, [...k.querySelectorAll('span')].filter(e => { const q = e.getBoundingClientRect(); return q.left < r.left || q.right > r.right || q.top < r.top || q.bottom > r.bottom || e.scrollWidth > e.clientWidth + 1 && getComputedStyle(e).display !== 'inline'; }).map(t.text)]; })()")
            assert not out and (high <= 55 or w < 1280), (w, high, out)
    with page("example", (390, 844), "#order", is_mobile=True, has_touch=True) as p:
        assert not p.is_visible("#key"), "a phone has no room for it"
    with page("example", link="#order", forced_colors="active") as p:
        assert p.evaluate("[...document.querySelectorAll('#key > span')].filter(e => e.offsetWidth).map(t.text)")[:2] == ["automation", "??? unknown yet"], "in a contrast theme the cards have no colours, so there is nothing to say of them"


def test_a_card_says_whether_it_is_known_and_named():
    """`???` is what nobody knows yet, `~` what the code does without a name for it, and any other card needs no word. The card, its panel, the search and a screen reader say the same, and the key explains the one that has only a sign."""
    if not browser():
        return
    from test_layout import NAMELESS
    text = NAMELESS + "\n### Look into it [planned]\n- view ??? What to look at\n  - ? Which claims?\n  - from Claim paid\n  - screen Claims (Clerk): claim\n"
    with page(written("signs", M.parse(text)), link="#desk") as p:
        assert p.evaluate("t.text(document.querySelector('#key .ghost').parentElement)") == "??? unknown yet"
        said = p.evaluate("""() => { const { g } = t.state(), find = document.querySelector('#find'), out = {};
          for (const n of g.cards.filter(n => n.dom && n.lane !== 'Findings')) { n.dom.click(); const panel = t.text(document.querySelector('#panel')); find.value = n.name; find.dispatchEvent(new Event('input'));
            out[n.name] = [t.text(n.dom), n.dom.getAttribute('aria-label'), panel, t.hits().map(h => h[1]).find(h => /^(View|Command|Event|Screen|Automation)/.test(h)) || '']; }
          return out; }""")
    for name in ("Claims to pay", "Pay it", "Claim paid", "Pay what is due"):
        card, heard, panel, hit = said[name]
        assert "not named in code" in card and "??? " not in card and "~" not in card and "not named in code" in heard and "The code does this, but nothing in it has this name." in panel, (name, said[name])
        assert ", not named in code · Pay out a claim" in hit, (name, hit)
    card, heard, panel, hit = said["What to look at"]
    assert card == "??? What to look at" and "unknown yet" in heard and "Drawn as ??? because nobody knows yet what it is." in panel and hit.startswith("View, unknown yet · Look into it"), said["What to look at"]
    for name in ("Claim agreed", "Agree to claim", "Claims"):
        assert not re.search("unknown|not named|~|\\?\\?\\?", " ".join([*said[name][:2], said[name][3]])), (name, said[name])


def test_a_placeholder_has_the_colour_of_what_it_is():
    """A card's colour says what it is, also when it isn't settled: then a dashed line round it says so, and `???` before its name. So a chain that is whole looks whole. The same in the panel and in a spec; at rest and lit, in light and dark."""
    if not browser():
        return
    from test_layout import UNSETTLED
    text = UNSETTLED.replace("  - given Claim agreed\n", "  - given Claim agreed\n  - given ??? Claim checked\n").replace("- screen ??? Who looks into it? (Clerk)", "- view ??? What to look at\n  - from Claim paid\n  - screen ??? Who looks into it? (Clerk)")
    settled = re.sub(r"\?\?\? ", "", text)
    look = """() => { const css = e => getComputedStyle(e), of = e => [t.rgb(css(e).backgroundColor).join(), css(e).outlineStyle === 'dashed'], g = t.state().g;
      const out = {}, dots = {}; for (const n of g.cards.filter(n => n.dom && n.lane !== 'Findings')) out[n.kind + ' ' + n.name] = of(n.dom);
      const specs = Object.fromEntries([...document.querySelectorAll('#board .spec span')].map(e => [t.text(e).replace(/^(Given|and|When|Then) /, ''), of(e)]));
      const names = [...document.querySelectorAll('#board .card.ghost')].map(e => t.text(e).split(' calls')[0]);
      for (const n of g.cards.filter(n => n.dom && n.lane !== 'Findings')) { n.dom.click(); dots[n.kind + ' ' + n.name] = of(document.querySelector('#panel .top .dot')); }
      const lit = Object.fromEntries(g.cards.filter(n => n.dom && n.lane !== 'Findings').map(n => [n.kind + ' ' + n.name, of(n.dom)[0]]));
      return { out, dots, lit, specs, names }; }"""
    for dark in (False, True):
        seen = {}
        for name, outline in (("unsettled", text), ("settled", settled)):
            with page(written(f"{name}-{dark}", M.parse(outline)), link="#desk", dark=dark) as p:
                p.add_style_tag(content="*{transition:none!important}")
                seen[name] = p.evaluate(look)
        a, b = seen["unsettled"], seen["settled"]
        fills = lambda part: {k: v[0] for k, v in part.items()}
        assert fills(a["out"]) == fills(b["out"]) and fills(a["dots"]) == fills(b["dots"]) and fills(a["specs"]) == fills(b["specs"]) and a["lit"] == b["lit"], (dark, a, b)
        named_so = {"view Claims to pay", "view What to look at", "command Pay it", "processor Somebody has to pay", "event Claim paid", "screen Who looks into it?"}
        assert {k for k, v in a["out"].items() if v[1]} == {k for k, v in a["dots"].items() if v[1]} == named_so and not any(v[1] for v in b["out"].values()), (dark, a)
        assert {k for k, v in a["specs"].items() if v[1]} == {"Claim checked", "Pay it", "Claim paid"}, a["specs"]
        assert set(a["names"]) == {"??? Claims to pay", "??? What to look at", "??? Pay it", "⚙ ??? Somebody has to pay", "??? Claim paid", "??? Who looks into it?"} and b["names"] == [], a["names"]


def test_how_far_a_workflow_is_stands_in_a_sentence():
    """What stands in its status line is known by its looks and not by its place: a line can have a word more, or none for the state, and after a ";" the steps that differ from the furthest one (BOARD.md)."""
    if not browser():
        return
    told = {"7 Elaborate Scenarios \u00b7 extracted \u00b7 2023-10-04 \u00b7 5143a83": "Extracted up to step 7, on 4 October 2023, from commit 5143a83",
            "3 The Story Board \u00b7 agreed \u00b7 2026-11-08": "Agreed up to step 3, on 8 November 2026",
            "6 Apply Conway's Law \u00b7 to-be \u00b7 agreed \u00b7 2026-12-01 \u00b7 0a1b2c3d4": "To-be, agreed up to step 6, on 1 December 2026, from commit 0a1b2c3d4",
            "7 Elaborate Scenarios \u00b7 reviewed \u00b7 2026-12-07 \u00b7 41dfb47; 3 The Story Board \u00b7 extracted": "Reviewed up to step 7, on 7 December 2026, from commit 41dfb47; step 3 extracted",
            "5 Identify Outputs": "Modeled up to step 5", "5 Identify Outputs \u00b7 agreed \u00b7 2026-13-07": "Agreed, 2026-13-07 up to step 5", "only an idea": "Status: only an idea"}
    board = written("told", M.parse("# Desk\n\n- people: Clerk\n- events: Desk\n" + "".join(f"\n## Way {i}\n\n- status: {s}\n\n### Do {i} [done]\n- command Do {i}\n  - screen Desk (Clerk): what [Do it]\n  - event Done {i}\n" for i, s in enumerate(told))))
    with page(board) as p:
        found = [p.evaluate("i => { document.querySelector(`#ruler [data-chapter='${i}']`).click(); return t.text(document.querySelector('#panel .aside')); }", i) for i in range(len(told))]
    assert found == list(told.values()), found


def test_the_key_doesnt_jump_when_its_typeface_comes():
    """In another typeface its lines break elsewhere, and entries would jump from one line to the other. So it keeps its room and isn't seen until its own has come; and if that never does, for two seconds at the most."""
    if not FONTS or not browser():
        return
    for size in SIZES:
        for comes in (True, False):
            with chrome().new_context(viewport={"width": size[0], "height": size[1]}, reduced_motion="reduce") as window:
                held, where = [], (size, "its typeface comes late" if comes else "it never comes")
                window.route(re.compile(r"^https://fonts\.googleapis\.com/"), lambda r: typefaces(r) if "/css2" in r.request.url else held.append(r))
                window.add_init_script("""window.stood = []; (function look() { const key = document.querySelector('#key'); if (key?.offsetHeight && getComputedStyle(key).visibility === 'visible') {
                    const now = [...key.children].map(e => { const r = e.getBoundingClientRect(); return [r.left, r.top].map(Math.round); }).join(' '); if (stood.at(-1) !== now) stood.push(now); } requestAnimationFrame(look); })();""")
                p = window.new_page()
                p.goto(f"{address()}/example/#order", wait_until="commit")
                p.wait_for_function("document.querySelector('#board')?.children.length")
                p.wait_for_timeout(300)
                assert held and p.evaluate("[stood.length, document.querySelector('#key').offsetHeight > 20]") == [0, True], (where, "it is seen in another typeface, or has no room")
                for r in held if comes else ():
                    typefaces(r)
                p.wait_for_function("stood.length", timeout=3000)
                p.wait_for_timeout(300)
                assert p.evaluate("stood.length") == 1, (where, p.evaluate("stood"))


def test_the_contents_unfold_with_one_click_and_mark_the_picked_box():
    """On a big board a domain shows only its workflows at first, and doesn't look open. One click brings up its slices, the next one folds it. The domain whose box is picked is marked there, also one without a row of its own."""
    if not browser():
        return
    with page("shop") as p:
        for i in range(3):
            part = f"#list [data-part='{i}']"
            look = lambda: p.evaluate("q => { const d = document.querySelector(q), arrow = getComputedStyle(d.querySelector('summary'), '::before').transform; return [d.querySelectorAll('ul ul').length > 0 && [...d.querySelectorAll('ul ul')].every(e => e.checkVisibility()), d.querySelector('.lead').checkVisibility(), arrow]; }", part)
            brief = look()
            p.click(f"{part} summary")
            full = look()
            p.click(f"{part} summary")
            shut = look()
            assert [brief[:2], full[:2], shut[:2]] == [[False, True], [True, True], [False, False]] and brief[2] == shut[2] != full[2], (brief, full, shut)
            p.click(f"{part} summary")
            assert look() == full
        marked = lambda: p.evaluate("[...document.querySelectorAll('#list [aria-current]')].map(e => e.innerText.trim().split('\\n')[0])")
        assert marked() == []
        for tab in ("workflows", "specs"):                              # the shop has no specs, so there each domain only says so
            p.click(f"#list [data-tab={tab}]")
            for name in ("Support", "Catalog", "Orders"):
                p.evaluate("name => [...document.querySelectorAll('.box > button')].find(b => b.firstChild.data === name).click()", name)
                got = marked()
                assert len(got) == 1 and got[0].startswith(name), (tab, name, got)
                assert p.evaluate("t.within(document.querySelector('#list [aria-current]').getBoundingClientRect(), document.querySelector('#list .rows').getBoundingClientRect())"), f"{name} is marked out of view"
        for other in ("[data-who]", ".sum", ".box.third > button"):
            p.evaluate("q => document.querySelector(q).click()", other)
            assert marked() == [], other


def test_two_clicks_on_a_box_open_its_timeline():
    """Also when the panel comes with the first one, and the boxes move. Two clicks on a third party, a person or a count open nothing."""
    if not browser():
        return
    middle = "([name, q]) => { const b = [...document.querySelectorAll('.box')].find(b => b.querySelector('button').firstChild.data === name), r = (q ? b.querySelector(q) : b).getBoundingClientRect(); return [r.x + r.width / 2, r.y + (q ? r.height / 2 : 12)]; }"
    for size in SIZES:
        for closed in (False, True):
            with page("shop", size) as p:
                if closed:                                              # the picture has the whole window
                    p.click("#panel [data-do=close]")
                    p.click("#toc")
                    p.evaluate("t.still()")
                was = p.evaluate("zoom")
                p.mouse.click(*p.evaluate(middle, ["Customers", None]))
                p.evaluate("t.still()")
                assert p.evaluate("document.querySelector('#panel h2').innerText") == "Customers" and (not closed or size == SIZES[1] or p.evaluate("zoom") < was), "the panel takes its room, and the boxes move"
                p.keyboard.press("Escape")
                p.evaluate("t.still()")
                p.mouse.dblclick(*p.evaluate(middle, ["Customers", None]), delay=20)
                p.evaluate("t.still()")
                assert p.evaluate("[document.body.className, t.state().m?.region, t.state().now, document.querySelector('#scroll').scrollLeft]") == ["", "Customers", None, 0], (size, closed)
                p.click("#up")
                for name, q in (("Price comparison", None), ("Customers", ".who")):
                    p.mouse.dblclick(*p.evaluate(middle, [name, q]), delay=20)
                    p.evaluate("t.still()")
                    assert p.evaluate("document.body.className") == "land", (size, name, q)
                p.mouse.dblclick(*p.evaluate("(() => { const r = document.querySelector('.sum').getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; })()"), delay=20)
                assert p.evaluate("document.body.className") == "land", size


def test_the_empty_board_is_dragged_with_the_mouse():
    """A timeline, also in Focus, and a Landscape that is larger than the window. What is picked stays picked, and nothing gets picked. A click beside the cards still lets go of it, but not in Focus, and a card is no handle."""
    if not browser():
        return
    where = "[document.querySelector('#scroll').scrollLeft, document.querySelector('#scroll').scrollTop]"

    def drag(p, by, start=None):
        x, y = start or p.evaluate("t.empty()")
        p.mouse.move(x, y)
        p.mouse.down()
        for k in range(1, 11):
            p.mouse.move(x + by[0] * k / 10, y + by[1] * k / 10)
        hand = p.evaluate("getComputedStyle(document.querySelector('#scroll')).cursor")
        p.mouse.up()
        p.evaluate("t.still()")
        return hand

    for size in SIZES:
        with page("example", size, "#order--event-orderplacedevent") as p:
            p.evaluate("t.scroll(200, 0)")
            assert p.evaluate("getComputedStyle(document.querySelector('#scroll')).cursor") == "grab"
            assert drag(p, (-300, -60)) == "grabbing" and p.evaluate(where) == [500, 60], (size, p.evaluate(where))
            assert p.evaluate("[document.querySelector('.card.cur')?.innerText, getSelection().toString(), getComputedStyle(document.querySelector('#scroll')).cursor]") == ["OrderPlacedEvent", "", "grab"], size
            drag(p, (250, 100))
            assert p.evaluate(where) == [250, 0], (size, p.evaluate(where))
            card = p.evaluate("(() => { const r = [...document.querySelectorAll('.card')].find(e => t.within(e.getBoundingClientRect(), t.stage())).getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; })()")
            drag(p, (-120, 0), card)
            assert p.evaluate(where) == [250, 0], "a card is no handle"
            p.evaluate("(document.querySelector('.card.command').focus(), t.scroll(250, 0))")
            drag(p, (-40, 0))
            p.focus(".card.command")
            p.keyboard.press("Enter")
            assert p.evaluate("document.querySelector('.card.cur').innerText") == "PlaceOrderCommand", "the next key counts"
            p.mouse.click(*p.evaluate("t.empty()"))
            assert p.evaluate("t.state().now") is None, "a click beside the cards"
        with page("shop", size, "#orders") as p:                        # in Focus, on a journey that is wider than the window there too: it moves along, and a click beside the cards does nothing, so that nobody falls out of it by accident
            p.click("#list [data-tab=journeys]")
            p.evaluate("t.row(t.every('#list [data-at^=\\'3|journey|\\']').find(b => t.text(b).startsWith('Place an order')).dataset.at).click()")
            p.click("#alone")
            p.evaluate("t.still()")
            shows = "[t.every('#board .card').map(e => e.id).join(), document.querySelector('.card.cur').id, !!document.querySelector('.stage.alone')]"
            was = p.evaluate(shows)
            assert was[2] and drag(p, (-300, 0)) == "grabbing" and p.evaluate(where)[0] == 300, (size, p.evaluate(where))
            p.mouse.click(*p.evaluate("t.empty()"))
            p.evaluate("t.still()")
            assert p.evaluate(shows) == was and p.evaluate(where)[0] == 300, (size, "a click beside the cards")
        with page("shop", size) as p:
            assert p.evaluate("getComputedStyle(document.querySelector('#scroll')).cursor") != "grab", "all of it is in view"
            for _ in range(3):
                p.click("#in")
            assert p.evaluate("getComputedStyle(document.querySelector('#scroll')).cursor") == "grab"
            p.evaluate("t.scroll(100, 100)")
            drag(p, (-80, 50))
            assert p.evaluate(where) == [180, 50] and p.evaluate("t.state().now") is None, (size, p.evaluate(where))


def test_a_zoom_set_by_hand_stays():
    """The other timelines open with it, and so does the next visit. What Fit picks is for the one timeline, and so is zooming in from there, until it's as large as before."""
    if not browser():
        return
    with page("shop") as p:                                             # which has timelines that Fit shows as they are
        def zoom(*buttons, domain=None):
            for b in buttons:
                p.click(b)
            if domain:
                p.select_option("#region", label=domain)
            return round(p.evaluate("t.zoom()"), 3)

        enter(p, "Catalog")
        assert (zoom("#in"), zoom(domain="Stock")) == (1.125, 1.125)
        p.evaluate("t.scroll(300, 0)")
        assert zoom("#in") > 1.4 and p.evaluate("document.querySelector('#scroll').scrollTop") == 0, "its first lane goes under the names"
        assert zoom("#out") == 1.125 and zoom(domain="Catalog") == 1.125 and zoom("#fit") < 1.12 and zoom(domain="Support") == 1.125
        p.reload()
        drawn(p)
        assert zoom() == 1.125, "the next visit"
        assert 1.125 < zoom("#fit", "#in") == zoom(domain="Stock"), "as large as before, it counts again"


def test_the_slice_map_names_every_card():
    """What Fit shows of a timeline that is too long to be read: every slice in the order of the outline, as often as the story comes to it, with the names of all its cards, its status, and how many specs it has. The same for boards that
    have no slices yet."""
    if not browser():
        return
    tiles = names = 0
    for board in (*TWO, *odd()):
        read, _ = models(board)
        with page(board) as p:
            got = p.evaluate("""() => t.state().regions.map((r, i) => { t.enter(i); showMap(); const name = e => e.innerText.replace(/^(\\?\\?\\? |⚙ )/, '').trim();
              return [[...document.querySelectorAll('#map .tile')].map(e => [e.dataset.slice ? name(e.firstChild) : null, e.querySelector('.late')?.innerText ?? '', +(e.querySelector('.marks')?.innerText.match(/(\\d+) specs?$/)?.[1] ?? 0), [...e.querySelectorAll('.chip')].map(name), e.matches('.ahead')]),
                [...document.querySelectorAll('#map .chapter')].map(e => e.innerText)]; })""")
        for m, (shown, chapters) in zip(read, got):
            assert chapters == [" ".join(w["name"].split()) for w in m["workflows"]], (board, m["region"], chapters)
            want, left = [], collections.Counter((s.get("workflow"), s["slice"]) for s in m.get("specs", []))
            for w, sl, status, moments in M.runs_of(m):
                cards = {M.plain(n) for mo in moments for n in M.names_of(mo)}
                if sl:
                    specs = sum(left.pop(k, 0) for k in ((w["name"], sl), (None, sl)))      # they stand under the slice where the story comes to it first
                    want.append((sl, status if status in ("planned", "in progress") else "", specs, cards))
                else:
                    want += [(None, "", 0, {M.plain(n) for n in M.names_of(mo)}) for mo in moments if M.names_of(mo)]
            have = [(sl, late, specs, set(cards)) for sl, late, specs, cards, _ in shown]
            for k in range(1, min(len(have), len(want))):               # a screen that two slices in a row use stands once on the timeline, in the first of them
                want[k][3].difference_update({n for n in want[k][3] - have[k][3] if n in have[k - 1][3] and n not in {mo.get("command") for w in m["workflows"] for mo in w["moments"]}})
            assert have == want, f"{board}, {m['region']}: " + str(next(((a, b) for a, b in zip(have, want) if a != b), (len(have), len(want))))
            assert all(len(cards) == len(set(cards)) or board not in TWO for *_, cards, _ in shown) and all(ahead == bool(late) for _, late, _, _, ahead in shown), (board, m["region"])
            tiles, names = tiles + len(want), names + sum(len(w[3]) for w in want)
    print(f"     ({tiles} slices, {names} names)")
    assert tiles > 90


def test_a_slice_without_cards_is_on_the_slice_map():
    """One that is planned by name alone. It says so there, and a click leads to its name on the timeline."""
    if not browser():
        return
    with page(bare()) as p:
        p.click("#fit")
        assert p.evaluate("[...document.querySelectorAll('.tile')].at(-1).innerText.split('\\n').filter(Boolean)") == ["Give the money back", "planned"]
        p.evaluate("[...document.querySelectorAll('.tile')].at(-1).click()")
        p.evaluate("t.still()")
        assert p.evaluate("[!!document.querySelector('.mapped'), t.state().now.slice, t.open([...document.querySelectorAll('.slice')].at(-1).firstChild)]") == [False, "Give the money back", True]


def test_the_slice_map_leads_back_to_the_timeline():
    """A slice, a card and a workflow on it come up on the timeline, picked, in view and at a size one can read, and so does whatever is picked beside it. Fit again and + lead to where one was. What is lit stays lit there, and can be walked."""
    if not browser():
        return
    for size in SIZES:
        with page("example", size) as p:
            at = lambda: p.evaluate("[!!document.querySelector('.mapped'), +t.zoom().toFixed(3), document.querySelector('#scroll').scrollLeft]")

            def fit():
                p.keyboard.press("Escape")
                p.click("#fit")
                p.evaluate("t.still()")
                assert at()[0] and p.evaluate("document.querySelector('#out').disabled && document.querySelector('#fit').ariaPressed === 'true'")

            enter(p, "Order")
            fit()
            assert p.evaluate("document.querySelector('.tile').offsetWidth") > 230, "it has more columns than it needs"
            p.click("#fit")
            p.evaluate("t.scroll(700, 0)")
            for back in ("#fit", "#in"):
                fit()
                p.click(back)
                assert at() == [False, .9, 700] and p.evaluate("document.querySelector('#fit').ariaPressed === 'false'"), (size, back)
            for q, page_, title in ((".tile:nth-child(10) > button", "slice", "Mark the order as paid"), (".tile:nth-child(10)", "slice", "Mark the order as paid"), (".tile:nth-child(8) .chip.event:last-child", "card", "OrderDeliveredEvent"),
                                    ("[data-chapter]", "chapter", "Order a meal and have it delivered")):
                for keys in (False, True) if "button" in q or "chip" in q else (False,):
                    fit()
                    if keys:
                        p.focus(f"#map {q}")
                        p.keyboard.press("Enter")
                    else:
                        p.click(f"#map {q}", position={"x": 60, "y": 5})
                    p.evaluate("t.still()")
                    assert at()[:2] == [False, .9] and p.evaluate("[t.state().now.page, document.querySelector('#panel h2').innerText]") == [page_, title], (size, q, at())
                    assert page_ == "chapter" or p.evaluate("t.free(document.querySelector('.card.cur'))"), (size, q)
                    assert not keys or p.evaluate("document.querySelector('#size').contains(document.activeElement)"), (size, q, "the focus is lost")
            fit()
            p.click("#list [data-at='0|slice|3']")
            assert not at()[0], "a row of the Contents"
            for _ in range(7):
                p.click("#out")
            fit()
            p.click("#map .tile:nth-child(4) > button")
            p.evaluate("t.still()")
            assert at()[1] == .846 and p.evaluate("t.small()") >= 11, "zoomed out by hand before, it comes back at a size one can read"
            fit()
            p.select_option("#region", label="Courier")
            p.evaluate("t.still()")
            assert at() == [False, .2, 0] and p.evaluate("!document.querySelector('#out').disabled"), "and what was set by hand still holds, on the next timeline, which opens as one"
            fit()
            p.click("#up")
            assert not at()[0] and not p.evaluate("t.cut()"), "the Landscape"
        with page("example", size, "#order--event-orderplacedevent") as p:
            p.click("#fit")
            lit = lambda q: p.evaluate("q => [...document.querySelectorAll(`#map .chip${q}`)].map(e => e.innerText.replace(/^(\\?\\?\\? |⚙ )/, ''))", q)
            core = p.evaluate("[...new Set([...t.state().now.shape.lit].filter(([n, k]) => k === 'core' && n.region === 'Order').map(([n]) => n.name))]")
            assert at()[0] and set(lit(".core")) == set(core) and lit(".cur") == ["OrderPlacedEvent"], (size, lit(".core"), core)
            p.keyboard.press("ArrowRight")
            assert at()[0] and lit(".cur") == [p.evaluate("t.state().now.at.name")] == ["OrderModel"]
            p.keyboard.press("Escape")
            assert at()[0] and not lit(".core")
            p.hover("#map .tile:nth-child(4) .chip.command")
            p.wait_for_timeout(300)
            assert "AcceptOrderCommand" in lit(".core") and p.evaluate("document.querySelector('#panel h2').innerText") == "AcceptOrderCommand", "pointing at a card"
            p.mouse.move(700, 500)
            p.keyboard.down("Control")
            for _ in range(8):
                p.mouse.wheel(0, -90)
            p.keyboard.up("Control")
            p.evaluate("t.still()")
            assert at()[:2] == [False, .9], "one turn of the wheel leads back, and doesn't go on to zoom"


def test_focus_draws_only_what_is_picked():
    """Every journey, spec, slice, workflow, card and field of both boards, of the library, and of the small odd ones: exactly the cards that are lit in full without Focus, with the findings about them, in their order, under their names, with
    nothing over anything else. The marks say what is left out, and what is shown and what is hidden add up to the whole timeline. A journey through several domains is one picture of them all. Switched off again, the timeline is as it was."""
    if not browser():
        return
    total, pictures, bad = 0, 0, []
    for board in (*TWO, library(), "alone", bare(), *begun(), *odd()):
        for size in SIZES if board in TWO else SIZES[:1]:
            with page(board, size) as p:
                tried, none, many, wrong = p.evaluate("t.apart()")
                assert tried and not none, f"{board}: {none} of {tried} things can't be drawn alone"
                total, pictures, bad = total + tried, pictures + many, bad + [f"{board} at {size[0]} × {size[1]}, {w}" for w in wrong]
    print(f"     ({total} things, {pictures} of them a journey through several domains)")
    assert total > 1200 and pictures > 600 and not bad, f"{len(bad)} of {total}: " + "; ".join(bad[:4])


# Some pictures, as one reads them off the board. Over it stand a domain and its workflow, and under that its moments, each by its command or its view, or by the event that stands there alone. Those of the example are the ones that were agreed on; those of
# the library were worked out by hand: a cause left of its effect, each domain in its own order, and where that leaves it open, the domain that is at it goes on, and then whatever has its cause furthest right.
PICTURES = (
    ("example", 1, "Mark the order as prepared", "", "22 of 116 cards in Restaurant, Order and Courier.",
     ["Restaurant, Prepare an order: RestaurantOrderPlacedEvent, MarkRestaurantOrderAsPreparedCommand, RestaurantOrderModel, RestaurantOrderModel",
      "Order, Order a meal and have it delivered: Orders the restaurant has prepared, MarkOrderAsPreparedCommand, Prepared orders awaiting a shipment, OrderModel",
      "Courier, Deliver a shipment: CreateShipmentCommand, ShipmentModel, ShipmentModel"],
     "Screens and automations, Commands and views, Restaurant, Order, Courier, Findings, Specs",
     ["1 slice hidden before MarkRestaurantOrderAsPreparedCommand", "2 slices hidden before RestaurantOrderModel", "2 slices hidden before OrderModel", "2 slices hidden before ShipmentModel"]),
    ("example", 0, "Place an order", "", "19 of 85 cards in Order and Restaurant.",
     ["Order, Order a meal and have it delivered: PlaceOrderCommand, OrderModel, Orders awaiting a restaurant order",
      "Restaurant, Prepare an order: PlaceRestaurantOrderCommand, RestaurantOrderModel, RestaurantOrderModel",
      "Order, Order a meal and have it delivered: Orders the restaurant has taken, AcceptOrderCommand, OrderModel"],
     "Screens and automations, Commands and views, Order, Restaurant, Findings, Specs", ["4 slices hidden before RestaurantOrderModel", "4 slices hidden before OrderModel"]),
    ("library", 0, "Ask for a book", "", "30 of 74 cards in Desk, Shelf and Letters.",
     ["Desk, Lend a book: Ask for book", "Shelf, Find books: To do: look for it, Look for book", "Desk, Lend a book: To do: lend it, Lend book", "Shelf, Find books: Book missing, To do: note it, Note it",
      "Desk, Books that are gone: To do: ask once more, Ask again", "Letters, Write to readers: What readers wait for, To do: note it, Note it, To do: send it, What readers wait for"],
     "Screens and automations, Commands and views, Desk, Shelf, Letters, Findings", ["2 slices hidden before What readers wait for"]),
    ("library", 2, "Pass on a wish", "", "30 of 74 cards in Letters, Shelf and Desk.",      # it begins in the last domain, and outside of the circle. The shelf notes a book as lent after somebody has asked for it, and here that is the second time
     ["Letters, Write to readers: Pass on wish", "Shelf, Find books: To do: look for it, Look for book", "Desk, Lend a book: To do: lend it, Lend book", "Shelf, Find books: Book missing", "Desk, Books that are gone: To do: ask once more, Ask again",
      "Letters, Write to readers: What readers wait for, To do: note it, Note it, To do: send it, What readers wait for", "Shelf, Find books: To do: note it, Note it"],
     "Screens and automations, Commands and views, Letters, Shelf, Desk, Findings", ["2 slices hidden before What readers wait for"]),
    ("library", 1, "Count the books", "", "3 of 27 cards in Shelf and Archive.", ["Shelf, Keep the shelves: Count books"], "Screens and automations, Commands and views, Shelf", []),
    ("library", 0, "Take it back", "", "15 of 77 cards in Desk, Letters, Shelf and Archive.",      # that the book is lent is only checked, and the command's scenario comes along. The letters come before the shelf, because what calls them stands furthest right. The archive only takes events in, so it has no card here
     ["Desk, Lend a book: Book lent", "Desk, Take a book back: Take book back, To do: tell the shelf, To do: thank the reader", "Letters, Write to readers: Write thanks, Fine due, To do: ask for the fine", "Shelf, Keep the shelves: Books that came back"],
     "Screens and automations, Commands and views, Desk, Letters, Specs", ["2 slices, 1 card hidden before Take book back"]),
    ("library", 0, "Take it back", "Put book back", "17 of 77 cards in Desk, Letters, Shelf and Archive.",
     ["Desk, Lend a book: Book lent", "Desk, Take a book back: Take book back, To do: tell the shelf, To do: thank the reader", "Letters, Write to readers: Write thanks, Fine due, To do: ask for the fine",
      "Shelf, Keep the shelves: Books that came back, Put book back"],
     "Screens and automations, Commands and views, Desk, Letters, Shelf, Specs", ["2 slices, 1 card hidden before Take book back"]),
)


def test_several_domains_are_one_picture():
    """What a journey through several domains looks like, compared with pictures from outside the code: what stands where and in which order, the lanes, the names, what is left out, and what the line over it says. And whatever such a journey can run into: it comes back
    to where it was, two domains take in one event, an event is told only in a scenario, a finding is about an event as another domain takes it in, two domains use one name, a person has a screen."""
    if not browser():
        return
    for board, i, journey, pick, line, parts, lanes, gaps in PICTURES:
        with page(library() if board == "library" else board) as p:
            is_ = p.evaluate("""([i, journey, pick]) => { goTo(`${i}|journey|${eventModel.journeysOf(t.state().regions[i].g).findIndex(j => j.name === journey)}`); t.focus(true); if (pick) { for (let n = 60; n-- && !document.querySelector('[data-pick]');) t.key('ArrowRight'); t.every('[data-pick]').find(b => b.dataset.pick === pick).click(); }
              const drawn = t.here().filter(n => n.kind && n.lane !== 'Findings'), at = x => drawn.filter(n => n.dom.closest('.cell').style.gridColumnStart === String(x)), main = x => { const own = at(x).filter(n => ['command', 'view'].includes(n.kind)); return (own.length ? own : at(x)).map(n => n.name).join(' and '); };
              return [document.querySelector('#only p').innerText, t.every('#ruler > .chapter').map(e => { const from = +e.style.gridColumnStart, to = +e.style.gridColumnEnd - 1; return `${e.querySelector('button').firstChild.data.trim()}, ${e.querySelector('small').innerText}: ${Array.from({ length: to - from + 1 }, (_, k) => main(from + k)).join(', ')}`; }),
                t.every('.lane').map(e => e.innerText).join(', '), t.every('#ruler .cut').map(e => `${e.innerText} before ${main(e.style.gridColumnStart)}`)]; }""", [i, journey, pick])
            assert is_ == [f"Only “{journey}”: {line}", parts, lanes, gaps], (board, journey, pick, is_)
    with page(library()) as p:
        p.evaluate("goTo('0|journey|0'), t.focus(true)")
        card = lambda name, nth=0: f"#board .card:has-text('{name}') >> nth={nth}"
        short = p.evaluate("t.here().filter(n => n.dom.dataset.ends).map(n => [n.name, n.dom.dataset.ends.split('\\n').sort().join(', '), n.dom.getBoundingClientRect().left > t.stage().left + 300])")
        assert short == [["Book asked for", "to To do: look for it", True], ["To do: look for it", "from Book asked for, from Wish passed on", False]], ("the arrow that leads back is a short one, and says at both ends where to; so is one from a card that isn't here", short)
        note = p.evaluate("(() => { const q = document.querySelector('.card.question').getBoundingClientRect(), e = t.every('.card.event').find(e => e.dataset.mark).getBoundingClientRect(); return [Math.abs(q.left - e.left) < 1, t.every('.card[data-mark]').length]; })()")
        assert note == [True, 1], "the shelf's question about the event stands under the event itself, and once"
        p.click(card("Book asked for"))
        assert "Who looks for it at night?" in p.inner_text("#panel .note"), "and in the panel"
        assert p.evaluate("t.every('.card .user').map(e => [e.closest('.card').firstChild.data, e.innerText])") == [["Catalogue", "Reader"], ["Waiting", "Clerk"], ["Waiting", "Clerk"]]
        assert p.get_attribute(card("Catalogue"), "aria-label").startswith("Screen: Catalogue, used by Reader")
        said = p.evaluate("""() => t.every('#board .card.command').filter(e => t.text(e) === 'Note it').map(e => { e.click(); return t.text(document.querySelector('#panel .walk > span')); })""")
        assert said == ["Shelf Step 15 of 30", "Letters Step 25 of 30"], ("two of one name, each in its own domain", said)


def test_a_walk_in_focus():
    """Along every journey and every spec's story, there and back: the card one is at is drawn and in view, and what is drawn stays the same, also where the walk goes on in another domain. The panel goes along, and speaks of the domain one is in."""
    if not browser():
        return
    steps, ways, bad = 0, 0, []
    for size in SIZES:
        for board, tab in (("example", "journeys"), ("example", "specs"), ("shop", "journeys"), (library(), "journeys")):
            with page(board, size) as p:
                walked, wrong, over = p.evaluate("tab => t.walks(tab, true)", tab)
                assert walked, f"no {tab} on the {board}"
                steps, ways, bad = steps + walked, ways + over, bad + [f"{size[0]} × {size[1]}, {w}" for w in wrong]
    print(f"     ({steps} steps, {ways} of them into another domain)")
    assert ways > 40 and not bad, f"{len(bad)} of {steps}: " + "; ".join(bad[:4])


def test_a_click_in_focus_goes_to_that_step():
    """On every card that is drawn, of every journey and spec: what is drawn stays, the panel says that card, and the walk goes on from there. A finding leads to its card. One that is no step, such as the screen over a spec's command, says
    so, and the walk goes on from where it was. On a picture of several domains a name over it leads to the first step there. Where a call could lead to several commands, picking one draws the journey through that one."""
    if not browser():
        return
    clicks, aside, names, rows, over, bad = 0, 0, 0, 0, 0, []
    for board in (*TWO, library()):
        with page(board) as p:
            n, off, named, wrong = p.evaluate("""() => { const wrong = []; let tried = 0, off = 0, named = 0;
              const here = () => t.every('#board .card').map(e => e.id).join(), says = () => document.querySelector('#panel .walk > span').lastChild?.data?.trim() ?? '';
              const under = n => !n.about || n.about.dom ? n.about || n : t.here().find(c => c.kind === 'event' && n.about.over.in.includes(c));      // the card that a finding stands under. It can be about that event as another domain takes it in
              for (const tab of ['journeys', 'specs']) { document.querySelector(`#list [data-tab=${tab}]`).click();
                for (const at of t.every('#list [data-at]').map(b => b.dataset.at).filter(at => /\\|(journey|spec)\\|/.test(at))) { t.row(at).click(); t.focus(true); const cards = here();
                  for (const id of cards.split(',')) { t.row(at).click(); if (t.state().now.shape.steps[t.state().now.i + 1]) t.key('ArrowRight');      // not from the start
                    const { now: was } = t.state(), n = t.here().find(n => n.dom.id === id), c = under(n), steps = was.shape.steps, i = steps.indexOf(c), why = []; tried++;
                    n.dom.click(); const { now } = t.state();
                    if (here() !== cards) why.push('other cards are drawn');
                    if (now.at !== c || document.querySelector('.card.cur') !== c.dom) why.push(`it leads to “${now.at.name}”`);
                    if (now.page === 'card' && t.text(document.querySelector('#panel h2')) !== c.name) why.push('the panel says something else');
                    const line = steps.length < 2 ? i < 0 ? 'Not a step' : '' : i < 0 ? `Not one of the ${steps.length} steps` : `Step ${i + 1} of ${steps.length}`; if (says() !== line) why.push(`it says “${says()}”, not “${line}”`);
                    if (i < 0) { off++; if (t.every('#panel .step.now').length || !document.querySelector('#panel [data-do=back]')) why.push('it looks like a step'); }
                    const next = (i < 0 ? was.i : i) + 1; if (steps[next]) { t.key('ArrowRight'); if (t.state().now.i !== next || t.state().now.at !== steps[next]) why.push(`→ leads to step ${t.state().now.i + 1}`); }
                    if (why.length) wrong.push(`${at}, “${c.name}”: ${why.join(', ')}`); }
                  if (t.across()) for (const q of ['#ruler .chapter button', '#ruler .slice']) for (let k = 0; k < t.every(q).length; k++) { t.row(at).click(); named++;
                    const e = t.every(q)[k], { left, right } = (q === '#ruler .slice' ? e : e.parentNode).getBoundingClientRect(), there = n => { const r = n.dom.getBoundingClientRect(); return n.kind && r.left > left - 1 && r.right < right + 1; }, first = t.state().now.shape.steps.find(there) ?? t.here().find(there); e.click();      // or else to the first card there, such as an event that is only checked
                    if (t.state().now.at !== first || here() !== cards) wrong.push(`${at}, the name “${t.text(e)}” leads to “${t.state().now.at.name}”`); } } }
              return [tried, off, named, wrong]; }""")
            clicks, aside, names, bad = clicks + n, aside + off, names + named, bad + [f"{board}, {w}" for w in wrong]
        with page(board) as p:                                          # and so does a row of the panel, also where it leads into another domain
            n, away, wrong = p.evaluate("""() => { const wrong = []; let tried = 0, away = 0; const here = () => t.every('#board .card').map(e => e.id).join();
              const to = (c, at, walk) => { if (c.dom || walk.lit.get(c) !== 'core') return c; const event = c.over.in.find(o => o.kind === 'event' && o.dom); return event !== at ? event : c.out.filter(e => !e.rule).map(e => e.b).find(b => b.dom) ?? event; };      // the event as another domain takes it in is that event; and from there, what reads it in that domain
              document.querySelector('#list [data-tab=journeys]').click();
              for (const at of t.every('#list [data-at*="|journey|"]').map(b => b.dataset.at)) { t.row(at).click(); t.focus(true); while (t.state().now.i) t.key('ArrowLeft'); const { steps } = t.state().now.shape;
                for (let i = 0; i < steps.length; i++) { if (i) t.key('ArrowRight'); for (let k = 0; k < t.every('#panel [data-at*="|card|"]').length; k++) {
                  const row = t.every('#panel [data-at*="|card|"]')[k], [d, , id] = row.dataset.at.split('|'), { m: from, now: { at: stood, shape } } = t.state(), c = to(t.state().regions[d].g.cards.find(n => n.id === id), stood, shape.walk ?? shape), was = here(), text = t.text(row), why = [];
                  if (!steps.includes(c)) continue; tried++; row.click(); const { now, m } = t.state(); away += m !== from;
                  if (now.at !== c || document.querySelector('.card.cur') !== c.dom || t.text(document.querySelector('#panel h2')) !== c.name) why.push(`it leads to “${now.at.name}”`);
                  if (here() !== was || m.region !== c.region) why.push('other cards are drawn');
                  document.querySelector('#panel [data-do=back]').click(); if (t.state().now.i !== i || t.state().m !== from || here() !== was) why.push('‹ doesn’t lead back');
                  if (why.length) { wrong.push(`${at}, step ${i + 1}, the row “${text}”: ${why.join(', ')}`); if (wrong.length > 9) return [tried, away, wrong]; } } } }
              return [tried, away, wrong]; }""")
            rows, over, bad = rows + n, over + away, bad + [f"{board}, {w}" for w in wrong]
    print(f"     ({clicks} clicks, {aside} on cards that are no step, {names} on names over a picture, and {rows} on rows, {over} of them into another domain)")
    assert clicks > 300 and aside > 5 and names > 100 and rows > 50 and over > 20 and not bad, f"{len(bad)} times not. " + "; ".join(bad[:4])
    found, twice = {}, 0
    for board in ("shop", library(), *(b for b in odd() if b in ("odd-9", "odd-18", "odd-19"))):      # a call that could lead to several commands, or come from several ⚙: each of them, wherever a journey asks, also in a circle
        with page(board) as p:
            found[board], again, wrong = p.evaluate("t.picks()")
            twice += again
            assert found[board] and not wrong, f"{board}: " + "; ".join(wrong[:3])
    assert ["Have the money kept ready", "Refund the customer"] in [x[1:] for x in found["shop"]] and ["Put book back", "Fetch copy"] in [x[1:] for x in found["library"]] and twice > 3, (found, twice)


def test_focus_is_a_switch():
    """It can be pressed while something is picked, or while the panel keeps what one has pointed at last, and is never on by itself. Whatever one picks then, in the Contents, the search, the panel or by its name on the board, is drawn alone
    instead, and `‹` leads back. Esc, the button and *Show all* bring back the whole timeline, with what is picked still lit; a second Esc closes that; × closes both. A link, a reload and another domain show a whole timeline."""
    if not browser():
        return
    for size in SIZES:
        with page("example", size) as p:
            look = lambda: p.evaluate("""() => { const b = document.querySelector('#alone'), { now } = t.state(); return [!b.disabled, b.ariaPressed === 'true', !!document.querySelector('.lit'), now?.shape ? t.text(document.querySelector('#panel h2')) : null]; }""")
            line, cards = lambda: p.inner_text("#only").split("\n")[0], lambda: p.evaluate("t.every('#board .card').length")
            pick = lambda tab, name: (p.click(f"#list [data-tab={tab}]"), p.evaluate("name => t.row(t.every('#list [data-at]').find(b => t.text(b.querySelector('span')).startsWith(name)).dataset.at).click()", name), p.evaluate("t.still()"))
            row = lambda name: (p.evaluate("name => t.every('#panel button.row').find(b => t.text(b).startsWith(name)).click()", name), p.evaluate("t.still()"))
            do = lambda *keys: ([p.keyboard.press(k) for k in keys], p.evaluate("t.still()"))
            off = [False, False, False, None]
            assert look() == off and p.evaluate("getComputedStyle(document.querySelector('#alone')).boxShadow") == "none", "on the Landscape there is nothing to draw alone"
            p.evaluate("t.enter(1)")
            assert look() == off, "nor on a timeline with nothing picked"
            p.click("#points")
            assert look() == off, "nor while the open points are what the panel shows"
            do("Escape")

            whole = cards()
            pick("journeys", "Take the menu off")
            assert look() == [True, False, True, "Menus"], "it isn't on by itself"
            p.click("#in")
            p.evaluate("t.scroll(700, 40)")
            stands = "[t.zoom(), scroll.scrollLeft, scroll.scrollTop]"
            was = p.evaluate(stands)
            p.click("#alone")
            p.evaluate("t.still()")
            assert look() == [True, True, False, "Menus"] and line() == "Only “Take the menu off”: 8 of 39 cards" and p.evaluate(stands) == [was[0], 0, 0], (size, look(), line(), "it starts at its left edge, and the text keeps its size")
            assert p.evaluate("getComputedStyle(document.querySelector('#alone')).boxShadow") != "none", "one sees that it is on"
            for how in ("Escape", "#alone", "#only button"):            # three ways out of it
                p.keyboard.press(how) if how == "Escape" else p.click(how)
                p.evaluate("t.still()")
                assert look() == [True, False, True, "Menus"] and line() == "" and cards() == whole, (size, how, look(), cards())
                assert how != "#only button" or p.evaluate("document.activeElement.id") == "alone", "the focus isn't lost with the button"
                p.click("#alone")
            do("Escape", "Escape")
            assert look() == off, "a second Esc closes the journey"
            p.click("#out")

            pick("journeys", "Open a restaurant")                       # one thing after another
            due = p.evaluate("t.due().filter(id => !id.startsWith('spec')).length")
            p.click("#alone")
            assert line() == "Only “Open a restaurant”: 11 of 39 cards" and cards() == due < whole, (line(), cards())
            pick("specs", "A menu is taken off")
            assert look()[:2] == [True, True] and line() == "Only the spec “A menu is taken off”: 4 of 39 cards", line()
            do("ArrowRight")
            p.click("#board .spec")                                     # its own sheet leads to its first step, and is nothing else to be picked
            assert p.evaluate("[t.state().now.i, !!document.querySelector('#panel [data-do=back]')]") == [0, False] and line().startswith("Only the spec “A menu is taken off”"), line()
            pick("workflows", "Prepare an order")
            assert line() == "Only the workflow “Prepare an order”: 17 of 39 cards", line()
            p.fill("#find", "restaurantmenupassivatedevent")
            do("Enter")
            assert line().startswith("Only the journey of “RestaurantMenuPassivatedEvent”: ") and look() == [True, True, False, "RestaurantMenuPassivatedEvent"], line()
            pick("workflows", "See the menus")
            assert line() == "Only the slice “See the menus”: 4 of 39 cards", line()
            alone = cards()
            p.click("#board .card.view")
            assert cards() == alone and look() == [True, True, False, "MenuModel"]
            row("Margherita")                                           # a field
            assert look() == [True, True, False, "menuItems"] and line().startswith("Only the field “menuItems” of MenuModel: "), line()
            p.click("[data-do=back]")
            assert look() == [True, True, False, "MenuModel"] and cards() == alone and line() == "Only the slice “See the menus”: 4 of 39 cards", "back to what was drawn before"
            p.click("[data-do=back]")
            assert look() == [True, True, False, "See the menus"] and cards() == alone
            row("RestaurantCreatedEvent")                               # a card that isn't drawn
            assert look() == [True, True, False, "RestaurantCreatedEvent"] and line().startswith("Only the journey of “RestaurantCreatedEvent”: ") and cards() != alone, line()
            p.click(".slice")                                           # a name on the board
            assert look() == [True, True, False, "Open a restaurant"] and line() == "Only the slice “Open a restaurant”: 3 of 39 cards", line()
            p.click("[data-do=back]")
            p.click("[data-do=back]")
            assert look() == [True, True, False, "See the menus"] and cards() == alone

            row("RestaurantCreatedEvent")                               # ‹ after one has switched it off
            do("Escape")
            p.click("[data-do=back]")
            assert look() == [True, False, True, "See the menus"], "somebody switched it off, and it stays off"
            row("RestaurantCreatedEvent")
            p.click("#alone")
            p.click("[data-do=back]")
            assert look() == [True, True, False, "See the menus"], "it is on, and stays on"
            row("RestaurantCreatedEvent")
            p.click("#points")
            assert look() == off, "nothing is picked any more"

            pick("journeys", "Open a restaurant")
            p.click("#alone")
            p.fill("#find", "menu")
            do("Escape")
            assert look()[1] and p.input_value("#find") == "" and p.evaluate("document.querySelector('#hits').hidden"), "over the hits of the search, Esc closes those"
            p.click("#panel [data-do=close]")
            assert look() == off and cards() == whole, "× closes the journey, and Focus with it"
            for how in ("the domain's name", "the Landscape", "a link", "a reload"):
                pick("journeys", "Open a restaurant")
                p.click("#alone")
                assert look()[1], how
                if how == "the domain's name":
                    p.select_option("#region", label="Courier")
                    assert look() == off
                    p.select_option("#region", label="Restaurant")
                elif how == "the Landscape":
                    p.click("#up")
                    assert not look()[1] and line() == ""
                    p.evaluate("t.enter(1)")
                elif how == "a link":
                    p.evaluate("location.hash = '#restaurant--slice-see-the-menus'")
                    p.wait_for_function("t.state().now?.slice")
                    assert look() == [True, False, True, "See the menus"] and cards() == whole
                else:
                    p.reload()
                    drawn(p)
                    assert look() == [True, False, True, "Restaurants"] and cards() == whole, (how, look())

            do("Escape")                                                # the keyboard's focus stays on what it was on
            at = lambda: p.evaluate("t.text(document.activeElement).split(' ')[0]")
            pick("journeys", "Take the menu off")
            p.click("#alone")
            p.focus(".card.command")
            do("Enter")
            assert look()[3] == at() == "PassivateRestaurantMenuCommand"
            do("Escape")
            assert at() == "PassivateRestaurantMenuCommand" and p.evaluate("document.activeElement === t.state().now.at.dom"), "on the whole timeline as well"
            p.click("#alone")
            p.focus(".slice >> nth=2")
            do("Enter")
            assert line().startswith("Only the slice “See the menus”") and p.evaluate("document.activeElement.matches('.slice')"), at()
            p.focus(".card.view")
            p.click("#fit")
            do("Tab")
            assert p.evaluate("document.querySelector('#alone').disabled") is False


def test_focus_on_a_journey_through_several_domains():
    """The picture comes up at the zoom one has, with the card in view that one is at, or the event itself for whoever is at it in a domain that takes it in. The panel, the address and the way out go by the domain of the card one is at: Esc, the button and *Show all*
    bring up that domain's whole timeline, with the journey lit. The header says how many domains there are; whichever one picks there, a link and a reload show a whole timeline. What else one picks is drawn instead, and `‹` leads back to the picture."""
    if not browser():
        return
    for size in SIZES:
        with page("example", size) as p:
            look = lambda: p.evaluate("[t.across(), document.querySelector('#alone').ariaPressed === 'true', t.state().m.region, t.state().now?.at?.name ?? null, !!document.querySelector('.lit')]")
            header = lambda: [p.evaluate("t.text(document.querySelector('#region').selectedOptions[0])"), p.inner_text("#points")]
            do = lambda *keys: ([p.keyboard.press(k) for k in keys], p.evaluate("t.still()"))

            def walk_to(domain, card=None, key="ArrowRight"):
                for _ in range(60):
                    if look()[2] == domain and card in (None, look()[3]):
                        return
                    do(key)
                raise AssertionError(f"the walk doesn't come to {card or domain}")
            whole = lambda: p.evaluate("t.every('.card').length === t.state().g.cards.length && t.every('.lane').length === t.state().g.lanes.length && t.free(document.querySelector('.card.cur'))")
            p.evaluate("t.enter(1)")
            p.click("#in")
            p.click("#list [data-tab=journeys]")
            p.evaluate("t.row('1|journey|4').click()")
            do("ArrowRight", "ArrowRight")
            assert look() == [False, False, "Restaurant", "RestaurantOrderPreparedEvent", True] and header() == ["Restaurant", "11 open points"]
            sheet = lambda: p.evaluate("t.every('#board .spec').find(e => t.text(e).startsWith('A placed order is marked as prepared'))?.innerHTML")
            spec = sheet()
            p.click("#alone")
            p.evaluate("t.still()")
            assert look() == [True, True, "Restaurant", "RestaurantOrderPreparedEvent", False] and p.evaluate("[t.zoom(), scroll.scrollLeft, t.free(document.querySelector('.card.cur'))]") == [1.125, 0, True], look()
            assert header() == ["3 domains", "28 open points"] and p.evaluate("t.every('#region option').map(o => o.text)") == ["3 domains", "Order", "Restaurant", "Courier"]
            p.click("#out")
            do("Escape")
            walk_to("Order")                                            # without Focus the walk goes on on Order's timeline, at the event as Order takes it in
            assert look() == [False, False, "Order", "RestaurantOrderPreparedEvent", True]
            p.click("#alone")
            p.evaluate("t.still()")
            assert look() == [True, True, "Restaurant", "RestaurantOrderPreparedEvent", False] and p.evaluate("t.free(document.querySelector('.card.cur'))"), "that is the event itself"
            do("Escape")
            walk_to("Order")
            do("ArrowRight", "ArrowRight")
            at = look()[3]
            p.click("#alone")
            p.evaluate("t.still()")
            assert look() == [True, True, "Order", at, False] and spec and sheet() == spec, "what belongs to the restaurant is drawn as on its own timeline, wherever one is"
            walk_to("Restaurant", "RestaurantOrderPreparedEvent", "ArrowLeft")
            for how in ("Escape", "#alone", "#only button"):            # and out of it one is on that one's timeline
                do(how) if how == "Escape" else p.click(how)
                p.evaluate("t.still()")
                assert look() == [False, False, "Restaurant", "RestaurantOrderPreparedEvent", True] and header() == ["Restaurant", "11 open points"] and whole() and p.inner_text("#only") == "", (size, how, look())
                p.click("#alone")
            seen = {}
            while p.evaluate("t.state().now.i < t.state().now.shape.steps.length - 1"):      # the address and the panel go along, and from every step one gets to that domain's timeline
                do("ArrowRight")
                x = p.evaluate("(() => { const { now: { at }, m } = t.state(); return [at.region, m.region, at.name, decodeURIComponent(location.hash), at.id]; })()")
                assert x[0] == x[1] and x[3].startswith(f"#{x[0].lower()}--{x[4].split('--')[0]}"), x
                seen.setdefault(x[0], x[2])
            assert seen == {"Restaurant": "RestaurantOrderModel", "Order": "Orders the restaurant has prepared", "Courier": "CreateShipmentCommand"}, seen
            do("Escape")
            assert look()[:3] == [False, False, "Courier"] and header()[0] == "Courier" and whole() and p.evaluate("t.zoom()") == .9, look()
            stood = []
            for x in (0, 1500):
                p.evaluate("t.row('1|journey|4').click()")
                p.evaluate("x => t.scroll(x, 0)", x)
                p.click("#alone")
                walk_to("Courier", "Shipments")
                do("Escape")
                stood.append((*look()[:4], p.evaluate("scroll.scrollLeft")))
            assert stood[0] == stood[1] and stood[0][:4] == (False, False, "Courier", "Shipments"), (stood, "where it stands has nothing to do with where the other one stood")
            p.click("#alone")

            for name in ("Order", "Courier"):                           # a domain in the header, also the one that one is in
                p.select_option("#region", label=name)
                assert look() == [False, False, name, None, False] and header()[0] == name and p.evaluate("[scroll.scrollLeft, t.every('.card').length === t.state().g.cards.length]") == [0, True], look()
                p.evaluate("t.row('1|journey|4').click()")
                p.click("#alone")
                walk_to("Courier")
            for how in ("a link", "a reload"):
                was = p.evaluate("t.state().now.at.name")
                if how == "a link":
                    p.evaluate("location.hash = '#order--event-orderpreparedevent--mark-the-order-as-prepared'")
                    p.wait_for_function("t.state().now?.at?.name === 'OrderPreparedEvent'")
                    assert look() == [False, False, "Order", "OrderPreparedEvent", True] and whole()
                    p.click("#alone")
                    assert look()[:3] == [True, True, "Order"]
                else:
                    p.reload()
                    drawn(p)
                    assert look() == [False, False, "Order", "OrderPreparedEvent", True] and whole(), (was, look())

            p.click("#list [data-tab=journeys]")
            p.evaluate("t.row('1|journey|4').click()")
            p.click("#alone")
            cards = p.evaluate("t.every('.card').map(e => e.id).join()")
            find = lambda text: (p.fill("#find", text), do("Enter"))
            find("shipmentcreatedevent")                                # a hit that is drawn leads to it, and any other is drawn instead
            assert look() == [True, True, "Courier", "ShipmentCreatedEvent", False] and p.evaluate("t.every('.card').map(e => e.id).join()") == cards
            p.evaluate("t.every('#panel [data-at*=\"|spec|\"]')[0].click()")
            assert look()[:3] == [False, True, "Courier"] and p.inner_text("#only p").startswith("Only the spec “") and header()[0] == "Courier", look()
            p.click("[data-do=back]")
            assert look() == [True, True, "Courier", "ShipmentCreatedEvent", False] and p.evaluate("t.every('.card').map(e => e.id).join()") == cards, "back to the picture"
            p.evaluate("t.every('#panel [data-at*=\"|spec|\"]')[0].click()")
            do("Escape")
            p.click("[data-do=back]")
            assert look() == [False, False, "Courier", "ShipmentCreatedEvent", True], "somebody switched it off, and it stays off"
            p.click("#alone")
            find("ordercollectedevent")
            assert look()[1:4] == [True, "Order", "OrderCollectedEvent"] and p.evaluate("t.every('.card').map(e => e.id).join()") != cards

    with page("example") as p:                                          # whoever has asked for the open points gets those of all its domains, beside the picture; and from there each domain's own
        p.evaluate("goTo('1|journey|4'), t.focus(true)")
        p.keyboard.press("ArrowRight")
        cards, there = p.evaluate("t.every('.card').map(e => e.id).join()"), lambda: p.evaluate("[t.across(), t.text(document.querySelector('#panel h2')), document.querySelector('#points').ariaExpanded, t.every('.card.cur').length]")
        assert there() == [True, "MarkRestaurantOrderAsPreparedCommand", "false", 1]
        listed = [True, "Open points", "true", 1]
        p.click("#points")
        assert there() == listed and p.inner_text("#panel .top small") == "3 domains" and p.inner_text("#panel .act") == "28 open points", there()
        assert p.evaluate("t.every('#panel [data-at$=\"|points|\"]').map(t.text)") == ["11 Restaurant", "10 Order", "9 Courier"] and "Counted above with each domain that has it." in p.inner_text("#panel")
        assert p.evaluate("t.every('#panel .row').length") == 5 and p.evaluate("t.looks()") == [], "and the two ends without a match, which two of them have"
        for how in ("#points", "Escape", "[data-do=close]", "[data-do=back]"):      # each leads back to the step
            p.keyboard.press(how) if how == "Escape" else p.click(how)
            assert there() == [True, "MarkRestaurantOrderAsPreparedCommand", "false", 1] and p.evaluate("t.every('.card').map(e => e.id).join()") == cards, (how, there())
            p.click("#points")
        p.keyboard.press("ArrowRight")
        assert there()[:3] == [True, "RestaurantOrderPreparedEvent", "false"], "the walk goes on"
        p.click("#points")
        p.click("#panel [data-at='0|points|']")
        assert p.evaluate("[t.across(), t.state().m.region, document.querySelector('#points').innerText, !!t.state().now.shape]") == [False, "Order", "10 open points", False] and p.is_disabled("#alone")
        p.click("[data-do=back]")
        assert there() == listed and p.evaluate("document.activeElement.dataset.at") == "0|points|" and p.evaluate("t.every('.card').map(e => e.id).join()") == cards, there()
        p.click("#alone")
        assert there() == [False, "RestaurantOrderPreparedEvent", "false", 1] and p.inner_text("#points") == "11 open points", "without Focus the walk is what one is at"

    with page(library()) as p:                                          # a row to an event as another domain takes it in. Where this journey comes from there, it leads on into it; where it doesn't, that one is drawn instead, and not the event that is there already
        line = lambda: p.inner_text("#only p").split(":")[0]
        p.evaluate("goTo('0|card|' + t.state().regions[0].g.cards.find(n => n.name === 'Lend book').id), t.focus(true)")
        for domain, drawn_, at in ((1, "Lend book", "To do: look for it"), (2, "Book asked for", "Book asked for")):
            p.evaluate("t.every('.card.event').find(e => t.text(e).startsWith('Book asked for')).click()")
            assert line() == "Only the journey of “Lend book”"
            p.click(f"#panel [data-at^='{domain}|card|event-book-asked-for']")
            assert [line(), p.evaluate("t.state().now.at.name"), p.evaluate("t.one(t.state().now.shape.walk)")] == [f"Only the journey of “{drawn_}”", at, []], (line(), p.evaluate("t.state().now.at.name"))
            p.click("[data-do=back]")
            assert [line(), p.evaluate("t.state().now.at.name")] == ["Only the journey of “Lend book”", "Book asked for"]

    with page("example") as p:                                          # whoever is at an event as Order takes it in is at the event itself in the picture: so say the address, the Contents, and what a screen reader hears
        says = lambda: p.evaluate("[location.hash.split('--').slice(0, 2).join('--'), t.every('#list [aria-current]').map(b => b.dataset.at.split('|')[0] + ' ' + t.text(b)), document.querySelector('#said').textContent]")
        p.evaluate("(() => { const { g } = t.state().regions[0]; goTo('0|card|' + g.cards.find(n => n.name === 'RestaurantOrderPreparedEvent').id); })()")
        order = says()
        assert order[0] == "#order--event-restaurantorderpreparedevent" and order[1] == ["0 Mark the order as prepared"], order
        p.click("#alone")
        there = says()
        assert there[:2] == ["#restaurant--event-restaurantorderpreparedevent", ["1 Mark the order as prepared"]] and there[2] == p.evaluate("`Event: RestaurantOrderPreparedEvent, step ${t.state().now.i + 1} of ${t.state().now.shape.steps.length}`") != order[2], (order, there)

    with page("example") as p:                                          # from the keyboard
        at = lambda: p.evaluate("(e => e.id || e.dataset.do || t.text(e))(document.activeElement)")
        card = lambda domain, kind: p.evaluate("([domain, kind]) => { const n = t.here().find(n => n.region === domain && n.kind === kind); n.dom.focus(); return n.dom.id; }", [domain, kind])
        p.evaluate("goTo('1|journey|4'), t.focus(true)")
        assert p.evaluate("t.every('#board .card:not(.question,.problem,.assumption,.accepted)').map(e => e.getBoundingClientRect().left).every((x, i, all) => !i || x > all[i - 1] - 1)"), "Tab goes from card to card in the order of time"
        there = card("Courier", "command")
        p.keyboard.press("Enter")
        assert at() == there and p.evaluate("t.state().now.at.dom.id") == there
        p.keyboard.press("Enter")
        assert at() == "CreateShipmentCommand" and p.evaluate("document.activeElement.matches('#panel h2')"), "a second time, and it leads into the panel"
        p.keyboard.press("ArrowRight")
        assert at() == "ShipmentCreatedEvent" and p.evaluate("document.activeElement.matches('#panel h2')"), "where the walk goes on"
        card("Courier", "command")
        p.keyboard.press("Escape")
        assert p.evaluate("[t.across(), t.state().m.region, t.text(document.activeElement)]") == [False, "Courier", "CreateShipmentCommand"], "on the timeline too it is on that card"
        p.evaluate("t.focus(true)")
        card("Restaurant", "command")
        p.keyboard.press("Escape")
        assert p.evaluate("[t.state().m.region, document.activeElement === t.state().now.at.dom]") == ["Courier", True], "and where that card isn't, on the one that one is at"
        p.evaluate("t.focus(true)")
        p.focus("#points")
        p.keyboard.press("Enter")
        assert at() == "points" and p.get_attribute("#points", "aria-expanded") == "true"
        p.keyboard.press("Enter")
        assert at() == "points" and p.get_attribute("#points", "aria-expanded") == "false" and p.evaluate("t.across()")
        p.keyboard.press("Enter")
        p.focus("[data-do=close]")
        p.keyboard.press("Enter")
        assert at() == "points" and p.evaluate("t.across()"), "whoever closes the list is back at its button"


def test_focus_begins_at_the_start():
    """Of a journey that is wider than the window: as long as the card one is at can be seen from there, it stands at its left edge, wherever the timeline stood. Otherwise it goes to that card."""
    if not browser():
        return
    with page("shop") as p:
        p.click("#list [data-tab=journeys]")
        seen = []
        for steps in (0, 3, 7):
            p.evaluate("t.focus(false)")
            p.evaluate("t.row('3|journey|0').click()")
            for _ in range(steps):
                p.keyboard.press("ArrowRight")
            assert p.input_value("#region") == "3"
            p.evaluate("t.scroll(t.state().now.at.box.x * t.zoom() - 60, 0)")      # the card at the window's left edge
            was = p.evaluate("scroll.scrollLeft")
            p.evaluate("t.focus(true)")
            p.evaluate("t.still()")
            assert p.evaluate("t.free(document.querySelector('.card.cur')) && scroll.scrollWidth > 1.5 * scroll.clientWidth"), steps
            seen.append((was > 100, p.evaluate("scroll.scrollLeft") > 100))
        assert seen == [(False, False), (True, False), (True, True)], seen


def test_nothing_flickers_when_focus_comes_and_goes():
    """For whoever hasn't asked for less motion: the cards of a lit journey are there in full and in their colours all the time, in the drawing before and in the one after, also where that is a picture of several domains."""
    if not browser():
        return
    with page("example", link="#restaurant") as p:
        p.emulate_media(reduced_motion="no-preference")
        p.click("#list [data-tab=journeys]")
        for journey in ("1|journey|1", "1|journey|4"):
            p.evaluate("at => { t.focus(false); t.row(at).click(); }", journey)
            p.wait_for_timeout(400)
            for on in (True, False, True):
                faint = p.evaluate("""async on => { t.focus(on); const looks = () => t.every('.card.core').map(e => { const { opacity, backgroundColor, color } = getComputedStyle(e); return `${t.text(e)}: ${opacity} ${backgroundColor} ${color}`; }), seen = [];
                  for (let k = 0; k < 6; k++) { seen.push(looks()); await new Promise(requestAnimationFrame); } await new Promise(r => setTimeout(r, 400)); const last = looks(); return [last.length, seen.flat().filter((x, i) => x !== last[i % last.length] || !x.includes(': 1 '))]; }""", on)
                assert faint[0] > 5 and not faint[1], (journey, on, faint)


def test_zoom_and_fit_in_focus():
    """Fit fits what is drawn, for most journeys and specs at a size one can read; for the others it shows their slices alone, with the names of the cards that are drawn, and how much is left out. Of a journey through several domains each part
    has its row, with the domain's name over it; or where that gets too high, one slice follows another, and the names stand where a part and where a row begins. Everything there leads back to the step.
    A zoom set by hand stays on the whole timeline too; what Fit picked doesn't."""
    if not browser():
        return
    read = []
    for size in SIZES:
        for board in (*TWO, library()):
            with page(board, size) as p:
                fits, maps, flows, wrong = p.evaluate("""async () => { const wrong = []; let fits = 0, maps = 0, flows = 0; const { regions } = t.state();
                  const small = e => e.querySelector('small')?.innerText ?? '', set = list => [...new Set(list)].map(n => n.region + n.id).sort().join(), first = e => e.querySelector('button').innerText;
                  for (const tab of ['journeys', 'specs']) { document.querySelector(`#list [data-tab=${tab}]`).click();
                    for (const at of t.every('#list [data-at]').map(b => b.dataset.at).filter(at => /\\|(journey|spec)\\|/.test(at))) { t.row(at).click(); t.focus(true); await t.still(); const why = [], near = t.zoom(), several = t.across(), own = t.here().filter(n => n.kind && n.lane !== 'Findings'), { m } = t.state();
                      const under = e => { const { left, right } = e.getBoundingClientRect(); return own.filter(n => { const r = n.dom.getBoundingClientRect(); return r.left > left - 1 && r.right < right + 1; }); };
                      const names = t.every('#ruler > .slice').map(e => ({ e, name: e.innerText.split('\\n')[0], says: small(e).match(/\\d+ of \\d+ cards?/)?.[0] ?? '', open: e.querySelector('.open')?.textContent ?? '', cards: under(e) }));      // what the board names, and which cards stand under it
                      const parts = t.every('#ruler > .chapter').map(e => { const r = e.getBoundingClientRect(), its = names.filter(o => { const q = o.e.getBoundingClientRect(); return q.left > r.left - 1 && q.right < r.right + 1; }), of = several ? under(e)[0].region : m.region, flow = several ? small(e) : first(e), all = regions.find(r => r.m.region === of).g.slices.filter(s => s.chapter === flow).length; return { its, name: several ? of : flow, says: [several && flow, its.length < all && `${its.length} of ${all} slices`].filter(Boolean).join(', ') }; });
                      document.querySelector('#fit').click(); await t.still();
                      if (!document.querySelector('.mapped')) { fits++; if (t.small() < 11) why.push(`its text is ${t.small()} px`); if (!own.every(n => t.within(n.dom.getBoundingClientRect(), t.stage()))) why.push('a card is out of view'); }
                      else { maps++; const tiles = t.every('#map .tile[data-slice]'), all = t.every('#map .chip').flatMap(chipCards), s = document.querySelector('#scroll'), flow = !!document.querySelector('#map.flow'); flows += flow;
                        if (tiles.length !== names.length || set(all) !== set(own) || all.length !== own.length) why.push('other cards are on the map');
                        tiles.forEach((e, k) => { const o = names[k]; if (first(e) !== o.name || set([...e.querySelectorAll('.chip')].flatMap(chipCards)) !== set(o.cards)) why.push(`${o.name} names other cards`); if ((e.querySelector('.marks b')?.innerText ?? '') !== o.says || (e.querySelector('.marks .open')?.innerText ?? '') !== o.open) why.push(`${o.name} says “${e.querySelector('.marks')?.innerText}”`); });
                        const heads = t.every('#map .chapter').map(e => [e.querySelector('button').innerText || t.text(e.querySelector('button')), e.querySelector('small') ? t.text(e.querySelector('small')) : '']); if (heads.join('|') !== parts.map(p => [p.name, p.says]).join('|')) why.push(`its rows are called ${heads.join('; ')}, not ${parts.map(p => [p.name, p.says]).join('; ')}`);
                        const spots = t.every('#map .spot'), edge = spots.length && Math.min(...spots.map(e => e.getBoundingClientRect().left)); let begun = 0;
                        if (!!spots.length !== several || flow && !several) why.push('the parts don’t stand as they should');
                        if (flow) for (const part of parts) { part.its.forEach((o, k) => { const e = spots[begun + k], of = e.firstChild, starts = Math.abs(e.getBoundingClientRect().left - edge) < 1, shown = of.checkVisibility({ visibilityProperty: true }); if (of.innerText !== part.name && shown || shown !== (!k || starts) || shown && (+getComputedStyle(of).fontWeight > 600) !== !k) why.push(`over ${o.name} the domain’s name is missing, or too much`); }); begun += part.its.length; }
                        if ((several ? s.scrollWidth > s.clientWidth : !t.fits()) || t.small() < 11 || t.cut().length || t.every('.chip.cur').length !== 1 || document.querySelector('.lit')) why.push('the map isn’t right');
                        const chip = t.every('.chip').at(-1), [n] = chipCards(chip); chip.click(); await t.still(); if (t.state().now.at !== n || document.querySelector('.mapped') || !t.free(n.dom) || document.querySelector('#alone').ariaPressed !== 'true') why.push('a card there doesn’t lead to it'); }
                      t.focus(false); if (t.zoom() !== near) why.push(`the whole timeline has a zoom of ${t.zoom()}`); if (document.querySelector('#map').checkVisibility()) why.push('the map is still there');
                      if (why.length) wrong.push(`${at}: ${why.slice(0, 3).join(', ')}`); } }
                  return [fits, maps, flows, wrong]; }""")
                assert not wrong, (size, board, len(wrong), wrong[:4])
                read.append((fits, maps, flows))
    print(f"     (fitted as they are, on the slice map, and of those one slice after another: {read})")
    assert read[0][0] >= 30 and read[3][0] >= 36 and sum(m for _, m, _ in read) > 10 and sum(f for *_, f in read) > 1, read
    with page("example", link="#order--event-orderplacedevent") as p:
        look = lambda: p.evaluate("[!!document.querySelector('.mapped'), document.querySelector('#alone').ariaPressed === 'true', +t.zoom().toFixed(3), scroll.scrollLeft]")
        p.evaluate("t.scroll(300, 0)")
        p.click("#fit")
        assert look()[:2] == [True, False]
        p.click("#alone")                                               # from the slice map to the timeline
        assert look() == [False, True, .9, 0]
        p.click("#fit")
        assert look()[:2] == [True, True]
        p.click("#fit")
        assert look() == [False, True, .9, 0], "back to where it stood"
        for q, page_ in ((".tile > button >> nth=2", "card"), (".chapter button", "card")):
            p.click("#fit")
            p.click(f"#map {q}")
            p.evaluate("t.still()")
            assert look()[:2] == [False, True] and p.evaluate("t.state().now.page") == page_ and p.evaluate("t.free(document.querySelector('.card.cur'))"), q
        p.click("#fit")
        p.keyboard.press("Escape")
        p.evaluate("t.still()")
        assert look()[:3] == [False, False, .9] and p.evaluate("!!document.querySelector('.lit')"), "out of the map and out of Focus"
        p.click("#alone")
        p.click("#in")
        p.keyboard.press("Escape")
        assert look()[2] == 1.125, "zoomed by hand"
        p.select_option("#region", label="Courier")
        assert look()[2] == 1.125
    with page("shop") as p:                                             # a timeline that is short enough to be fitted as it is: then the names of its slices say what is open, and so they do again after Focus
        enter(p, "Support")
        says = lambda: p.evaluate("t.every('.slice .open').filter(e => e.checkVisibility()).length")
        assert not says()
        p.click("#fit")
        marked = says()
        assert marked and not p.evaluate("!!document.querySelector('.mapped')")
        p.evaluate("document.querySelector('.card.command').click()")
        for do in ("#alone", "#fit", "#alone"):
            p.click(do)
            p.evaluate("t.still()")
        assert says() == marked, (says(), marked)
    with page(bare()) as p:                                             # nothing to fit but a name
        p.evaluate("goTo('0|slice|' + t.state().g.slices.findIndex(s => s.name === 'Give the money back'))")
        p.click("#alone")
        assert p.inner_text("#only p") == "Only the slice “Give the money back”: 0 of 46 cards" and p.evaluate("t.every('.slice').map(e => e.innerText)") == ["Give the money back\nplanned"]
        p.click("#fit")
        p.evaluate("t.still()")
        assert p.evaluate("t.every('.tile').map(e => e.innerText.split('\\n').filter(Boolean))") == [["Give the money back", "planned"]]


def test_what_focus_says_can_be_read():
    """In light and dark: the line over the board, how much of a slice there is, where slices are left out, and *Show all*. On a journey through several domains, the line says through which, and the same at every step; a domain's name, its workflow and
    the person on a screen can be read too, and the names on the slice map."""
    if not browser():
        return
    for dark in (False, True):
        with page("example", dark=dark) as p:
            p.click("#list [data-tab=journeys]")
            p.evaluate("t.row('0|journey|0').click()")
            p.click("#alone")
            said = []
            while p.evaluate("t.state().now.i < t.state().now.shape.steps.length - 1"):
                said.append((p.evaluate("t.state().m.region"), p.evaluate("t.text(document.querySelector('#region').selectedOptions[0])"), p.inner_text("#only p")))
                p.keyboard.press("ArrowRight")
            line = "Only “Place an order”: 19 of 85 cards in Order and Restaurant."
            assert set(said) == {("Order", "2 domains", line), ("Restaurant", "2 domains", line)}, set(said)
            faint = lambda *names: p.evaluate("""names => { const ground = e => { while (e && getComputedStyle(e).backgroundColor === 'rgba(0, 0, 0, 0)') e = e.parentElement; return t.colour(e || document.body, 'backgroundColor'); }, seen = q => t.every(q).filter(e => e.checkVisibility({ visibilityProperty: true }));
              return names.map(q => [q, seen(q).length ? +Math.min(...seen(q).map(e => t.contrast(t.colour(e), ground(e)))).toFixed(1) : 0]); }""", names)
            p.evaluate("t.row('1|journey|4').click()")
            assert p.inner_text("#only p") == "Only “Mark the order as prepared”: 22 of 116 cards in Restaurant, Order and Courier."
            both = ("#only p", "#only b", "#only button", "#ruler .cut span", ".slice small b", ".slice small")
            pale = faint(*both, "#ruler .chapter button", "#ruler .chapter small", ".card .user")
            assert all(c >= 4.5 for _, c in pale), (dark, pale)
            alike = p.evaluate("""t.every('#ruler .chapter button').filter(b => { const [own, flow] = [b, b.querySelector('small')].map(e => getComputedStyle(e)); return !(parseFloat(own.fontSize) > parseFloat(flow.fontSize) && +own.fontWeight > +flow.fontWeight && own.color !== flow.color); }).map(t.text)""")
            assert not alike, (dark, "a domain's name and the name of its workflow differ in size, weight and colour", alike)
            bare = p.evaluate("""t.every('.card .user').filter(e => { const sign = getComputedStyle(e, '::before'); return !(sign.content === '""' && parseFloat(sign.width) >= 10 && parseFloat(sign.height) >= 10 && sign.backgroundImage.includes('gradient')); }).map(t.text)""")
            assert not bare, (dark, "a person has the sign that people have on the Landscape", bare)
            p.click("#fit")
            pale = faint("#map .chapter button", "#map .chapter small", "#map p", ".tile .marks b")
            assert all(c >= 4.5 for _, c in pale), (dark, pale)
            p.evaluate("t.row('1|journey|1').click()")
            assert p.inner_text("#only p") == "Only “Take the menu off”: 8 of 39 cards" and all(c >= 4.5 for _, c in faint(*both)), (dark, faint(*both))
        with page("shop", dark=dark) as p:                              # the longest journey, whose slices follow one another
            p.evaluate("goTo('3|journey|0'), t.focus(true)")
            p.click("#fit")
            assert p.evaluate("t.every('.again > .of').length > 0 && t.every('.first > .of').length > 8")
            pale = faint(".first > .of", ".again > .of")
            assert all(c >= 4.5 for _, c in pale), (dark, pale)


def test_focus_on_a_phone():
    """Upright and on its side: the button is there, a walk goes on with the card in view, Fit and the way back work, and nothing is cut off. So it is with a journey in one domain, and with one through several."""
    if not browser():
        return
    for size in ((390, 844), (780, 360)):
        with page("example", size, is_mobile=True, has_touch=True, device_scale_factor=2) as p:
            p.tap(".box > button")
            p.tap("[data-do=open]")
            assert p.is_disabled("#alone"), size
            for several in (False, True):
                if several:
                    p.evaluate("t.enter(1), t.every('.card.command').find(e => t.text(e) === 'MarkRestaurantOrderAsPreparedCommand').scrollIntoView({ block: 'center', inline: 'center' })")
                p.tap(".card.command:has-text('Prepared')" if several else ".card.command")
                p.evaluate("t.still()")
                was = p.evaluate("(t.walk = t.state().now.shape, t.lit = t.due(), t.every('#board .card').length)")
                p.tap("#alone")
                p.evaluate("t.still()")
                now = p.evaluate("t.every('#board .card').length")
                wrong = [w for w in p.evaluate("t.several(t.walk) ? t.one(t.walk) : t.alone(t.lit)") if size[1] > 400 or not w.startswith("the name is missing")]      # on its side the names scroll away with the board
                assert now != was and p.evaluate("t.across()") is several and not wrong, (size, wrong)
                for button in ("next", "next", "next", "prev"):
                    p.tap(f"[data-do={button}]")
                    p.evaluate("t.still()")
                    assert p.evaluate("t.free(document.querySelector('.card.cur')) && !t.cut().length") and p.evaluate("t.every('#board .card').length") == now, (size, button)
                if several:                                             # the open points of all three domains unfold the panel, and lead back to the walk
                    p.tap("#points")
                    assert p.evaluate("[t.text(document.querySelector('#panel h2')), t.every('#panel [data-at$=\"|points|\"]').filter(e => e.checkVisibility()).length, t.cut().length, document.querySelector('#panel').matches('.peek')]") == ["Open points", 3, 0, False], size
                    p.tap("#panel [data-do=close]")
                    assert p.evaluate("t.across() && !!document.querySelector('.card.cur') && document.querySelector('#points').ariaExpanded === 'false'"), size
                p.tap("#fit")
                p.evaluate("t.still()")
                assert p.evaluate("!t.cut().length && t.small() >= 11"), size
                p.tap("#only button")
                p.evaluate("t.still()")
                assert p.evaluate("t.every('#board .card').length === t.state().g.cards.length") and p.evaluate("!!document.querySelector('.lit') && t.free(document.querySelector('.card.cur'))"), size


def test_the_keyboard_gets_into_the_panel_and_back():
    """It comes last in the page, up to 126 presses of Tab behind what opened it. So there is a stop after the open points that leads to its title, and Enter on whatever is picked already does the same, on the board and in the Contents. From the
    title the keys scroll the panel and Tab goes on to its first row, a walk goes on with → and stays there, and Esc leads back. With the mouse nothing changes."""
    if not browser():
        return
    look = """() => { const e = document.activeElement, r = e.getBoundingClientRect(); return { id: e.id, title: e.matches('#panel h2') ? t.text(e) : null, name: t.text(e), seen: +getComputedStyle(e).opacity === 1 && r.left >= 0 && r.right <= innerWidth && r.top >= 0 && e.contains(document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2)) }; }"""

    def press(p, *keys):
        for key in keys:
            p.keyboard.press(key)
            p.evaluate("t.still()")
        return p.evaluate(look)
    for size in (*SIZES, (1100, 800), (720, 450)):                      # and a window at twice its size, which has a phone's layout
        for board, link, rest in (("example", "", "Landscape"), ("shop", "", "Landscape"), ("example", "#order", "Order")):
            with page(board, size, link) as p:
                p.focus("#points")
                there = press(p, "Enter", "Tab")
                assert there["id"] == "into" and there["seen"] and there["name"] == "Skip to the panel", (size, board, link, there)
                assert press(p, "Enter")["title"] == "Open points" and p.evaluate(look)["seen"], (size, board, link)
                far = "(P => P.scrollHeight - P.clientHeight - P.scrollTop)(document.querySelector('#panel'))"
                if p.evaluate(far) > 1:
                    p.keyboard.press("End")
                    p.wait_for_function(f"{far} < 2")                   # the keys scroll it
                    p.keyboard.press("Home")
                    p.wait_for_function("document.querySelector('#panel').scrollTop === 0")
                assert press(p, "Tab")["name"] == p.evaluate("t.text(document.querySelector('#panel button.row'))"), (size, board, link, "its first row is the next stop")
                back = press(p, "Escape")
                assert back["id"] == "points" and p.evaluate("document.querySelector('#panel h2')?.innerText ?? ''") == (rest if size[0] > 820 else ""), (size, board, link, back)
                p.evaluate("document.querySelector('#panel [data-do=close]')?.click()")
                p.focus("#points")
                assert press(p, "Tab")["id"] != "into", (size, board, link, "there is no panel to go to")
    for board, link, things in (("example", "", (".box > button", ".who", ".sum")), ("example", "#restaurant", ("#board .card.screen", "#board .card.event", "#board .card.problem", "#board .spec", "#ruler .slice", "#ruler [data-chapter]"))):
        with page(board, link=link) as p:
            for alone in (False, True) if link else (False,):
                for q in things:
                    p.focus(q)
                    first = press(p, "Enter")
                    if alone:
                        p.evaluate("t.focus(true)")
                        p.focus(q)
                        press(p, "Enter")                               # the card is its step now
                    says = p.evaluate("t.text(document.querySelector('#panel h2'))")
                    into = press(p, "Enter")
                    assert first["title"] is None and into["title"] == says, (link, q, alone, first, into)
                    if p.evaluate("(document.querySelector('[data-do=next]')?.disabled ?? true) === false"):
                        assert press(p, "ArrowRight")["title"] == p.evaluate("t.text(document.querySelector('#panel h2'))"), (link, q, alone, "a walk goes on, and the focus stays on the title")
                    for _ in range(2 if alone else 1):                  # Focus is a layer of its own
                        back = press(p, "Escape")
                    assert back["title"] is None and p.evaluate("!t.state().now && document.querySelector('#size').contains(document.activeElement)"), (link, q, alone, back)
            if link:
                for tab in ("workflows", "journeys", "specs"):          # the same in the Contents
                    p.click(f"#list [data-tab={tab}]")
                    p.evaluate("t.row(document.querySelector('#list [data-at^=\"1|\"]').dataset.at).focus()")
                    assert press(p, "Enter")["title"] is None and press(p, "Enter")["title"] == p.evaluate("t.text(document.querySelector('#panel h2'))"), tab
                p.keyboard.press("Escape")
                names = []
                for q in ("#board .card.command", "#board .card.event", "#ruler .slice", "#board .spec"):      # on something else than what is picked, it picks that
                    p.focus(q)
                    assert press(p, "Enter")["title"] is None, q
                    names.append(p.evaluate("t.text(document.querySelector('#panel h2'))"))
                assert len(set(names)) == 4, names
                p.keyboard.press("Escape")
                for _ in range(2):
                    p.click("#board .card.command", delay=20)
                    p.wait_for_timeout(600)                             # two clicks, not a double one
                assert p.evaluate(look)["title"] is None, "the mouse stays where it is"


def test_tab_leaves_no_card_under_the_names():
    """The browser brings into view what gets the focus, but it doesn't know that the names lie over the board there. And for a name, which is always in view, the board needn't move down or up."""
    if not browser():
        return
    with page("example", link="#order") as p:
        tried, bad = p.evaluate("""() => { const s = document.querySelector('#scroll'), bad = []; let tried = 0;
          for (const e of document.querySelectorAll('.card,.spec')) { document.activeElement.blur(); t.scroll(0, 0); const r = e.getBoundingClientRect(); t.scroll(r.left - 400, r.top - t.under() + 12); if (e.getBoundingClientRect().top >= t.under()) continue;
            tried++; e.focus(); if (e.getBoundingClientRect().top < t.under()) bad.push(e.innerText.split('\\n')[0]); }
          for (const e of document.querySelectorAll('.slice')) { document.activeElement.blur(); t.scroll(900, 300); e.focus(); if (s.scrollTop !== 300) bad.push(`${e.innerText.split('\\n')[0]} moved the board to ${s.scrollTop}`); }
          return [tried, bad]; }""")
    assert tried > 20 and not bad, f"{len(bad)} of {tried}, such as {bad[:3]}"


def test_tab_leaves_no_row_under_the_panels_head():
    """Nor does it know that the panel's title and buttons lie over what is under them."""
    if not browser():
        return
    tried, bad = 0, []
    for size in (SIZES[0], (1440, 600)):
        for link in ("#restaurant--event-restaurantorderpreparedevent", "#restaurant--slice-take-an-order", "#order--spec-a-placed-order-is-rejected", "#order", ""):
            with page("example", size, link) as p:
                n, wrong = p.evaluate("""() => { const P = document.querySelector('#panel'), head = P.querySelector('.head'), bad = []; let tried = 0;
                  for (const e of P.querySelectorAll('button')) { if (head.contains(e)) continue; document.activeElement.blur(); P.scrollTop = 0; P.scrollTop = e.getBoundingClientRect().top - head.getBoundingClientRect().bottom + 12; if (t.shown(e)) continue;
                    tried++; e.focus(); if (!t.shown(e)) bad.push(t.text(e)); }
                  return [tried, bad]; }""")
                tried, bad = tried + n, bad + [f"{link or 'the Landscape'} at {size[0]} × {size[1]}: “{x}”" for x in wrong]
    assert tried > 60 and not bad, f"{len(bad)} of {tried}: " + "; ".join(bad[:4])


def test_a_board_of_one_domain():
    """It opens at its start too, and comes back to the card somebody was on. A card's address is its element's id there, so the browser itself scrolls to it, and further than it takes: the board still stands at its top edge."""
    if not browser():
        return
    at = "[document.querySelector('.card.cur')?.innerText, document.querySelector('#scroll').scrollTop]"
    with page("alone") as p:
        assert p.evaluate("[!!t.state().now, document.querySelector('#scroll').scrollLeft, document.querySelector('#scroll').scrollTop]") == [False, 0, 0]
        p.click(".card.command")
        p.goto("about:blank")
        p.goto(f"{address()}/alone/")
        drawn(p)
        assert p.evaluate(at) == ["PlaceOrderCommand", 0], p.evaluate(at)
    with page("alone", link="#event-orderpreparedevent--mark-the-order-as-prepared") as p:
        p.wait_for_function("document.readyState === 'complete'")
        p.evaluate("t.still()")
        assert p.evaluate(at) == ["OrderPreparedEvent", 0], p.evaluate(at)
        p.evaluate("location.hash = '#event-ordercollectedevent--mark-the-order-as-collected'")
        p.wait_for_function("document.querySelector('.card.cur')?.innerText === 'OrderCollectedEvent'")
        p.evaluate("t.still()")
        assert p.evaluate(at) == ["OrderCollectedEvent", 0], p.evaluate(at)


def test_a_phone_still_works():
    """Upright and on its side: a timeline, a card, a walk, the details. The card is in view each time, between the names and the panel; and where the names would leave the board no room, they scroll away with it, as the panel's title does with the panel."""
    if not browser():
        return
    for size, stay in (((390, 844), True), ((780, 360), False)):
        with page("example", size, is_mobile=True, has_touch=True, device_scale_factor=2) as p:
            p.tap(".box > button")
            p.tap("[data-do=open]")
            p.evaluate("t.still()")
            assert p.evaluate("[!!t.state().now, document.querySelector('#panel').offsetHeight, document.querySelector('#scroll').scrollTop]") == [False, 0, 0], size
            p.tap(".card.command")
            for button in ("next", "next", "prev", "next", "fold", "next"):
                p.evaluate("t.still()")
                assert p.evaluate("t.free(document.querySelector('.card.cur')) && !t.cut().length"), (size, button, p.evaluate("document.querySelector('.card.cur').innerText"))
                p.tap(f"[data-do={button}]")
            p.evaluate("document.querySelector('#panel').scrollTop = 1e5")
            assert p.evaluate("t.within(document.querySelector('#panel h2').getBoundingClientRect(), document.querySelector('#panel').getBoundingClientRect())") == stay, size
            p.evaluate("document.querySelector('#panel').scrollTop = 0")
            p.tap("[data-do=fold]")
            p.evaluate("t.still()")
            p.evaluate("t.scroll(0, 1e5)")
            assert p.evaluate("t.under() > t.stage().top + 50") == stay, size
            p.tap("[data-do=close]")
            p.evaluate("t.still()")
            assert p.evaluate("t.under() > t.stage().top + 50"), "without the panel there is room for them"
            p.tap("#fit")
            p.evaluate("t.still()")
            assert p.evaluate("!!document.querySelector('.mapped') && !t.cut().length && t.small() >= 11 && scroll.scrollWidth === scroll.clientWidth"), (size, "its slice map")
            assert p.evaluate("(t.scroll(0, 1e5), [...document.querySelectorAll('.tile')].at(-1).getBoundingClientRect().bottom <= document.querySelector('.zoom').getBoundingClientRect().top)"), (size, "its last row is under the zoom buttons")
            assert p.evaluate("document.querySelector('.tile').offsetWidth >= 160"), (size, "its names have no room")
            name = p.evaluate("document.querySelector('#map .tile:nth-child(5) > button').innerText")
            p.tap("#map .tile:nth-child(5) > button")
            p.evaluate("t.still()")
            assert p.evaluate("!document.querySelector('.mapped') && t.free(document.querySelector('.card.cur')) && t.state().now.slice") == name, size


def test_the_page_says_of_slices_and_events_what_agents_are_told():
    """Of every slice what is open on it, what it needs from other slices and who uses it, and of every event who stores it and who reads it, in the words of `model.py show`. Every card of an event says all of it."""
    if not browser():
        return
    tried, bad = collections.Counter(), []
    rows = lambda said, title: [(r["under"], r["main"], r["small"]) for r in said.get(title, []) if r["leads"] or r["small"] or title in ("Open", "Used by")]
    for board in (*TWO, *odd()):
        by, edges = {m["region"]: m for m in models(board)[0]}, models(board)[1]
        with page(board) as p:
            slices = p.evaluate("[...document.querySelectorAll('#list [data-at*=\"|slice|\"]')].map(b => { b.click(); const { now, m } = t.state(); return [m.region, now.slice, now.status, t.told()]; })")
            events = p.evaluate("""() => t.state().regions.flatMap((r, i) => { t.enter(i);
              return r.g.cards.filter(n => n.kind === 'event').map(n => { document.getElementById(n.id).click(); return [r.m.region, n.name, n.lane, t.told()]; }); })""")
        assert {(r, n) for r, n, *_ in slices} == {(r, sl) for r, m in by.items() for _, sl in M.slices_of(m)} and {(r, n) for r, n, *_ in events} == {(r, M.plain(e["name"])) for r, m in by.items() for w in m["workflows"] for mo in w["moments"] for e in mo.get("events", [])}, f"{board}: it leaves something out"
        for region, name, status, said in slices:
            m, want = by[region], as_told(board, by[region], "slice", name)
            theirs = [(w, l) for wf in m["workflows"] for mo in wf["moments"] if mo.get("slice") == name for w, l in ((M.plain(e["name"]), e["lane"]) for e in mo.get("events", [])) if l in m["lanes"]["external"]]
            got = {title: [(a, (b.removeprefix("⚙ ") if a.endswith(" is read by") else b).replace(" ,", ","), c) for a, b, c in rows(said, title)] for title in ("Open", "Needs, from other slices", "Used by")}
            taken = [r for r in got["Needs, from other slices"] if not re.match("from slice |nothing stores it", r[2])]      # what comes from another system stands there too: `show` has it in the slice's lines, with the system's name
            got["Needs, from other slices"] = [r for r in got["Needs, from other slices"] if r not in taken]
            got["Open"], want["Open"] = [(a, b, "") for a, b, _ in got["Open"]], want["Open"] + [("", f"! {x}", "") for x in early(m, name)]
            wrong = [f"{title}: {sorted(got[title])}, and model.py says {sorted(want[title])}" for title in got if collections.Counter(got[title]) != collections.Counter(want[title])]
            wrong += [f"it takes in {taken}, and in the outline that is {theirs}"] * (sorted((w, l) for w, l in set(theirs)) != sorted((b, re.match(r"from ([^,]+)", c)[1]) for _, b, c in taken))
            n, specs = len(want["Open"]), len([x for x in m["specs"] if x["slice"] == name]) if m.get("specs") else 0
            line = ", ".join(filter(None, [n and f"{n} open point{'s' * (n > 1)}", f"{specs} spec{'s' * (specs > 1)}" if specs else "no specs yet"]))
            wrong += [f"it says “{said['line']}”, not “{line}”"] * (said["line"] != line) + ["without specs it doesn't say so"] * (not specs and [r["main"] for r in said["Specs"]] != ["No specs yet."])
            bad += [f"{board}, slice {name}: {w}" for w in wrong]
            tried["slices"] += 1
        checks = collections.defaultdict(set)
        for region, name, lane, said in events:
            m, want, ours = by[region], as_told(board, by[region], "event", name), lane not in by[region]["lanes"]["external"]
            got = {title: [(a, b.removeprefix("⚙ "), c) for a, b, c in rows(said, title)] for title in (("Stored by", "Read by", "Taken in by another domain") if ours else ("Read by",))}
            got["Fields"], got["lane"] = [r["main"].split()[-1] for r in said.get("Fields", [])], want["lane"] if said["line"] in want["lane"].split(", ") else said["line"]      # two systems can send an event of one name, and each has its card
            got["Specs"] = [f"{k} in {sl} ({n})" for (k, sl), n in collections.Counter((k, sl) for r in said.get("Specs", []) for ks, sl in [r["small"].split(" / ")[0].split(" in ", 1)] for k in ks.split(", ")).items()]
            wrong = [f"{title}: {got[title]}, and model.py says {want[title]}" for title in got if sorted(got[title]) != sorted(want[title])]
            wrong += [f"it doesn't say: {x}" for x in want["notes"] if x not in [r["main"] for r in said[""]]]
            none = [r["main"] for r in said["Read by"] if not r["leads"]]
            wrong += [f"of its readers it says {none}"] * (none != ([] if want["Read by"] else ["Nothing on this timeline."] if want["Taken in by another domain"] else ["Nobody reads it."]))
            wrong += [f"it comes from {said.get('Comes from')}"] * (not ours and (said.get("Comes from") or [{}])[0].get("main") != next((e["region"] for e in edges if lane in e["names"]), lane))
            checks[region, name].add(tuple(rows(said, "Only checked by")))
            wrong += ["another card of it names other commands that check it"] * (len(checks[region, name]) > 1)
            bad += [f"{board}, {region}, event {name}: {w}" for w in wrong]
            tried["events of its own" if ours else "events it takes in"] += 1
    print(f"     ({', '.join(f'{n} {what}' for what, n in tried.items())})")
    assert not bad, f"{len(bad)} times not. " + "; ".join(bad[:4])


# What a panel says otherwise since the release that tests/panels.json was made from, on purpose: (which panels, what it said, what it says now), the first two as patterns
REWORDED = (                                                       # what a step has said in other words since then: (which panels, what the text was, what it is), as patterns
    (r".*", r"(.* straight from .*); by the book, it would have a view of its own, (fed by events from .*)", r"\1, and has no view of its own, \2"),      # the rule is ours, and not the book's
    (r".*", r"Direct read: by the book, (.*) would have a view of its own", r"Direct read: \1 has no view of its own for that"),
)


def test_the_panels_show_all_they_showed_before():
    """tests/panels.json has every text of every panel of the example, and of what the shop's Landscape leads to, as the release showed them that it names. Each is still in that panel, as often as it was, or in the words that REWORDED has
    for it. Before a step that changes panels on purpose, `python3 tests/test_page.py --record`, run on main, writes the file anew."""
    if not browser():
        return
    kept, tried, bad = json.loads((ROOT / "tests" / "panels.json").read_text(encoding="utf-8")), 0, []
    for board, then in kept["panels"].items():
        now, *_ = panels(board)
        for panel, texts in then.items():
            if panel not in now:
                bad.append(f"{board}, {panel}: there is no such panel any more")
                continue
            says = "\n".join(now[panel])
            for text, times in collections.Counter(kept["texts"][int(i)] for i in texts.split()).items():
                tried += times
                if says.count(text) < times and not any(re.fullmatch(where, panel) and re.fullmatch(was, text) and re.sub(was, new, text) in says for where, was, new in REWORDED):
                    bad.append(f"{board}, {panel}: “{text}” {f'only {says.count(text)} of {times} times' if text in says else 'is gone'}")
    print(f"     ({tried} texts in {sum(map(len, kept['panels'].values()))} panels of {kept['from']})")
    assert not bad, f"{len(bad)} of {tried}: " + "; ".join(bad[:6])


def record():
    """Writes what the panels say now into tests/panels.json, for the next change to be compared with."""
    said = {board: {k: v for k, v in panels(board)[0].items() if whole or ": " not in k or k.endswith(": open points")} for board, whole in (("example", True), ("shop", False))}
    texts = sorted({x for own in said.values() for v in own.values() for x in v})
    at = {x: str(i) for i, x in enumerate(texts)}
    kept = {"from": M.VERSION, "texts": texts, "panels": {b: {k: " ".join(at[x] for x in v) for k, v in own.items()} for b, own in said.items()}}
    (ROOT / "tests" / "panels.json").write_text(json.dumps(kept, ensure_ascii=False, indent=0) + "\n", encoding="utf-8")


def test_a_row_looks_as_if_it_leads_somewhere_only_where_it_does():
    """In every panel of both boards: `›` and a hand as pointer at what leads somewhere, and neither at the rest."""
    if not browser():
        return
    odd = [f"{board}, {x}" for board in TWO for x in panels(board)[1]]
    assert not odd, f"{len(odd)} rows: " + "; ".join(odd[:4])


def test_steps_of_one_name_can_be_told_apart():
    """In every list of steps on both boards: where a name stands more than once, each says its slice, and "again" where the story comes back to it. And a ⚙ has a square of its own."""
    if not browser():
        return
    alike = [f"{board}, {x}" for board in TWO for x in panels(board)[2]]
    assert not alike, f"{len(alike)} steps: " + "; ".join(alike[:4])


def test_a_heading_can_be_told_from_a_name():
    """Beside the board. A section begins with a strip from edge to edge, in every panel and at every domain of the Contents. Capitals are the page's own words, and no name of the model's stands in them. In the Contents a name is smaller than that of what it belongs to and begins no
    further left, and names of one kind look the same and begin at one place on every tab, with a mark before them or without. Domains that are folded don't run into one."""
    if not browser():
        return
    names = "t.state().regions.flatMap(({ m, g }) => [m.region, ...[...g.cards, ...g.slices, ...g.chapters].map(x => x.name), ...g.specs.map(s => s.title)])"
    for board in (*TWO, "alone"):
        *_, heads, capitals = panels(board)
        bare = sorted({title for title, _, strip in heads if not strip})
        assert heads and not bare, (board, "these have no strip", bare)
        for size in SIZES:
            with page(board, size) as p:
                said, looks = {*capitals}, {"domain": set(), "workflow": set(), "slice": set()}
                for tab in ("workflows", "journeys", "specs", "try"):
                    if not p.is_visible("#list"):
                        p.click("#toc")
                    p.click(f"#list [data-tab={tab}]")
                    said |= {*p.evaluate("t.capitals('#list')")}
                    if tab == "try":
                        assert p.evaluate("t.every('.tries').length && t.every('.tries').every(e => t.strips(e) && e.nextElementSibling.querySelector('.row').getBoundingClientRect().top - e.getBoundingClientRect().bottom >= 1)"), (board, size, "Try it")      # and the row under it, once it is marked, doesn't run into it
                        continue
                    p.evaluate("t.every('#list summary').forEach(s => { while (s.parentElement.matches('.brief,:not([open])')) s.click(); })")
                    for what, font, x, strip in p.evaluate("t.contents()"):
                        looks[what].add((font, x))
                        assert strip == (what == "domain"), (board, size, tab, what, "a strip is for a domain, and every domain has one")
                    p.evaluate("t.every('#list summary').forEach(s => { while (s.parentElement.open) s.click(); })")
                    gaps = p.evaluate("t.every('.rows > [data-part]').map(e => e.getBoundingClientRect()).map((r, i, all) => i ? r.top - all[i - 1].bottom : 9)")
                    assert all(gap >= 1 for gap in gaps), (board, size, tab, "folded domains run into one", gaps)
                assert [len(v) for v in looks.values()] == [board != "alone", 1, 1], (board, size, "names of one kind look different, or begin at different places", looks)
                order = [min(v) for v in looks.values() if v]
                assert all(a[0] > b[0] and a[1] <= b[1] for a, b in zip(order, order[1:])), (board, size, looks)
                assert said and not said & {*p.evaluate(names)}, (board, "a name stands in capitals", said & {*p.evaluate(names)})
    with page("example", (390, 844), is_mobile=True, has_touch=True) as p:
        p.tap(".box > button")
        assert p.evaluate("t.sections().length > 3 && t.sections().every(([, , strip]) => strip)"), "on a phone"


def test_the_panel_keeps_its_title_and_its_buttons_in_view():
    """Along whole journeys, there and back, and however far one has scrolled: the title and the buttons are there, and ← and → in one place, however long the title is. Whoever reads the list of steps goes on reading it, with the step
    one is at in view; anyone else gets each card's answer, at the top, also from somewhere on the way down."""
    if not browser():
        return
    walk = """how => { const reading = how === 'reading the list', P = document.querySelector('#panel'), at = q => { const r = P.querySelector(q).getBoundingClientRect(); return [r.left, r.top, r.right].map(Math.round).join(); }, wrong = [], last = t.state().now.shape.steps.length - 1, press = key => document.body.dispatchEvent(new KeyboardEvent('keydown', { key, bubbles: true, cancelable: true }));
      while (t.state().now.i) press('ArrowLeft');
      if (reading) P.scrollTop += P.querySelector('.steps').getBoundingClientRect().top - P.querySelector('.head').getBoundingClientRect().bottom;      // down to the list
      const place = [at('[data-do=prev]'), at('[data-do=next]')]; let steps = 0;
      for (const [key, end] of [['ArrowRight', last], ['ArrowLeft', 0]]) while (t.state().now.i !== end) {
        if (how === 'a little down') { P.scrollTop = 60; if (P.querySelector('.step.now').getBoundingClientRect().top < P.getBoundingClientRect().bottom) P.scrollTop = 0; }      // unless the list is there already
        const read = P.scrollTop > 0 && t.shown(P.querySelector('.step.now')); press(key); steps++; const { now } = t.state(), h = P.querySelector('h2'), r = h.getBoundingClientRect(), p = P.getBoundingClientRect(), why = [], row = P.querySelector('.step.now');
        if (!t.within(r, p) || !h.contains(document.elementFromPoint(r.left + 4, r.top + 8)) || !h.contains(document.elementFromPoint(r.left + 4, r.bottom - 8))) why.push('its title is out of view');
        if (at('[data-do=prev]') !== place[0] || at('[data-do=next]') !== place[1]) why.push(`the buttons are at ${at('[data-do=prev]')} and ${at('[data-do=next]')}, and were at ${place}`);
        if (reading ? read && !t.shown(row) : P.scrollTop) why.push(reading ? 'the step in the list is out of view' : `the panel is scrolled to ${P.scrollTop}`);
        if (why.length) wrong.push(`step ${now.i + 1}, ${now.at.name}: ${why.join(', ')}`); }
      return [steps, wrong]; }"""
    tried, bad = 0, []
    for size in (*SIZES, (1440, 600)):
        for link in ("#restaurant--event-restaurantorderpreparedevent", "#order--event-orderplacedevent", "#courier--event-shipmentassignedevent"):
            with page("example", size, link) as p:
                for how in ("at the top", "a little down", "reading the list"):
                    steps, wrong = p.evaluate(walk, how)
                    tried, bad = tried + steps, bad + [f"{link} at {size[0]} × {size[1]}, {how}: {w}" for w in wrong]
    print(f"     ({tried} steps)")
    assert not bad, f"{len(bad)} of {tried}: " + "; ".join(bad[:4])


def test_an_open_point_of_every_kind_is_counted_and_listed_and_told_on_its_slice():
    """On the shop that somebody changed without the save (UNCHECKED), and that has lost an outline. What is only accepted, or isn't built yet, is no open point."""
    if not browser():
        return
    with page("unchecked") as p:
        said = lambda *click: ([p.evaluate(c) for c in click], p.evaluate("t.told()"))[1]
        rows = lambda said, title: [(r["main"], r["small"], r["leads"]) for r in said.get(title, [])]
        slice_ = lambda name: said("[...document.querySelectorAll('.slice span')].find(e => e.firstChild.data === %r).click()" % name)
        land = said()
        assert rows(land, "Not checked") == [("Support outline can’t be read", "", False), ("Orders changed without the save that checks it", "", True)]
        assert rows(land, "Open points") == [(x, "", True) for x in ("1 Messages", "6 Orders", "1 Payments", "1 Reports", "1 Shipping")] + [("Nothing is open in Catalog, Customers, Returns and Stock.", "", False)]
        assert len(rows(land, "Without a match in the other domain")) == 2 + 1 and p.inner_text("#points") == "9 open points", "six in Orders, two that stand in the lists of two domains each, and the outline that is lost"
        asked = said("document.querySelector('#points').click()")
        assert (asked.pop("title"), asked.pop("line")) == ("Open points", "9 open points") and asked == {k: v for k, v in land.items() if k not in ("title", "line")}, "the same list, once it is asked for"
        assert p.evaluate("[...document.querySelectorAll('.box')].filter(b => b.querySelector('em')).map(b => [b.querySelector('button').firstChild.data, [...b.querySelectorAll('em')].map(e => e.innerText)])") == [["Orders", ["! Unchecked", "! Doesn’t add up"]]]
        orders = said("[...document.querySelectorAll('.box > button')].find(b => b.innerText.startsWith('Orders')).click()")
        assert [r["main"].split(":")[0] for r in orders[""]] == ["! Unchecked", "! Doesn’t add up"] and rows(orders, "Open") == [("6 open points", "unchecked, 1 line that doesn’t add up, 1 field with no source, 1 problem, 1 question, 1 assumption", True)], orders
        point = {"Doesn’t add up": ("My orders names “Order conformed”, which nothing earlier records", "See my orders", True), "Fields with no source": ("number on My orders", "Nobody knows yet where it comes from. See my orders", True),
                 "Problems": ("Gap: nobody looks after an order that comes back", "The whole model", False), "Questions": ("What does that cost?", "Wrap it as a gift", True), "Assumptions": ("one basket for each customer", "Place an order · Place order", True)}
        points = said("document.querySelector('[data-do=open]').click(); document.querySelector('#points').click()")
        assert {k: rows(points, k) for k in point} == {k: [v] for k, v in point.items()} and points["line"] == "6 open points, 2 slices not built yet" and points[""][0]["main"].startswith("! Unchecked: "), points
        assert set(points) == {"title", "line", "", *point, "Not built yet", "More"}, "nothing else stands there"
        for title, there in (("Doesn’t add up", "See my orders"), ("Fields with no source", "number"), ("Questions", "Wrap it as a gift"), ("Assumptions", "Place order")):
            assert said("title => [...document.querySelectorAll('#panel h3')].find(h => h.textContent === title).nextElementSibling.querySelector('button').click()".replace("title =>", f"(title => ") + f")({json.dumps(title)})")["title"] == there, title
            assert said("document.querySelector('[data-do=back]').click()")["title"] == "Open points"
        for name, line, note in (("See my orders", "2 open points, no specs yet", ["! My orders names “Order conformed”, which nothing earlier records", "! number on My orders: Nobody knows yet where it comes from."]), ("Wrap it as a gift", "1 open point, no specs yet", ["? What does that cost?"]),
                                 ("Place an order", "1 open point, no specs yet", ["Assumed: one basket for each customer"]), ("Reserve the items", "no specs yet", [])):
            got = slice_(name)
            assert (got["title"], got["line"], [r["main"] for r in got.get("Open", [])]) == (name, line, note), got
        assert rows(got, "Accepted") == [("Accepted: Reserve the items · no answer · Stock always has them", "", False)]
        assert p.evaluate("(q => { const find = document.querySelector('#find'); find.value = q; find.dispatchEvent(new Event('input')); return t.hits(); })('order taken')") == [["Order placed", "Event · Orders · Place an order formerly Order taken"]]      # a name from before


def test_one_keeps_ones_place_in_a_list():
    """From every row of the open points, of the Landscape and of what a domain does, `‹` leads back to the list as it was: as far down, and with the row marked that one came from. Also from another domain's timeline."""
    if not browser():
        return
    tried, bad = 0, []
    for board in TWO:
        with page(board) as p:
            n, wrong = p.evaluate("""async () => { const P = document.querySelector('#panel'), wrong = []; let tried = 0;
              const list = async where => { const title = P.querySelector('h2').innerText, rows = P.querySelectorAll('button[data-at]').length, address = location.hash;
                for (let k = 0; k < rows; k++) { const own = [...P.querySelectorAll('button[data-at]')], b = own[k], text = t.text(b); if (b.closest('details')) b.closest('details').open = true; b.scrollIntoView({ block: 'center' }); const top = P.scrollTop; tried++;
                  b.click(); await t.still(); const back = P.querySelector('[data-do=back]'); if (!back) { wrong.push(`${where}, “${text}”: no way back`); return; }
                  back.click(); await t.still(); const now = P.querySelectorAll('button[data-at]')[k], why = [];
                  if (P.querySelector('h2').innerText !== title || location.hash !== address) why.push(`it leads back to “${P.querySelector('h2').innerText}”, ${location.hash}`);
                  if (Math.abs(P.scrollTop - top) > 1) why.push(`the list stands at ${P.scrollTop}, not at ${top}`);
                  if (!now?.classList.contains('now') || document.activeElement !== now) why.push('nothing says where one was');
                  if (why.length) wrong.push(`${where}, “${text}”: ${why.join(', ')}`); } };
              await list('the Landscape'); document.querySelector('#points').click(); await list('what is open on the board');
              for (let i = 0; i < t.state().regions.length; i++) { const name = t.state().regions[i].m.region; t.enter(i); await list(`what ${name} does`); document.querySelector('#points').click(); await list(`what is open in ${name}`); }
              return [tried, wrong]; }""")
            tried, bad = tried + n, bad + [f"{board}, {w}" for w in wrong]
    print(f"     ({tried} rows)")
    assert tried > 100 and not bad, f"{len(bad)} of {tried}: " + "; ".join(bad[:4])


def test_the_search_finds_whatever_has_a_name():
    """In every domain, from the Landscape and from a timeline, as `model.py find` does: domains, people, other systems, workflows, slices, cards, specs, fields and notes. Each hit says what it is and in which domain, and leads there."""
    if not browser():
        return
    tried, bad = 0, []
    for board in TWO:
        read, edges = models(board)
        want = {("Domain", m["region"], "") for m in read} | {("Person", who, "") for e in edges for who in e["people"]} | {(kind, n, "") for kind, names in zip(("Third party", "Not modeled here"), M.strangers(edges)) for n in names}
        for m in read:
            r, kinds = m["region"], M.kinds_in(m)
            want |= {("Workflow", w["name"], r) for w in m["workflows"]} | {("Slice", sl, r) for _, sl in M.slices_of(m)} | {("Spec", x["title"], r) for x in m.get("specs", [])} | {("Field", k, r) for own in M.usual_fields(m).values() for k in map(M.key_of, own) if k}
            want |= {("", n, r) for w in m["workflows"] for mo in w["moments"] for n in M.names_of(mo)} | {("", M.words_of(f["text"]), r) for f in m.get("findings", []) if f["kind"] != "accepted"}
        with page(board) as p:
            for where in ("the Landscape", "a timeline"):
                if where == "a timeline":
                    p.evaluate("t.enter(0)")
                got = p.evaluate("""names => { const find = document.querySelector('#find'); return names.map(q => { find.value = q; find.dispatchEvent(new Event('input')); return t.hits(); }); }""", [n for _, n, _ in want])
                for (kind, name, region), hits in zip(want, got):
                    tried += 1
                    if not any(text == name and what.startswith(kind) and (not region or f" · {region}" in what) for text, what in hits):
                        bad.append(f"{board}, from {where}: “{name}” ({kind or 'a card or a note'} of {region or 'the board'}) isn't among {hits[:3]}")
            for kind, name, region in sorted(want):                     # each leads to what it says
                if kind in ("Workflow", "Slice", "Spec", "Domain", "Person", "Third party", "Not modeled here", "Field"):
                    title, home = p.evaluate("""([kind, name, region]) => { const find = document.querySelector('#find'); find.value = name; find.dispatchEvent(new Event('input'));
                      const k = t.hits().findIndex(([text, what]) => text === name && what.startsWith(kind) && (!region || what.includes(` · ${region}`))); document.querySelectorAll('#hits button')[k].click(); return [t.text(document.querySelector('#panel h2')), document.querySelector('.land') ? '' : t.state().m.region]; }""", [kind, name, region])
                    bad += [f"{board}: {kind} “{name}” of {region or 'the board'} leads to “{title}” of {home or 'the board'}"] * ((title, home) != (name, region))
    print(f"     ({tried} names)")
    assert not bad, f"{len(bad)} of {tried}: " + "; ".join(bad[:4])


def test_one_gets_through_the_hits_with_the_keyboard():
    """`/` goes to the search, on the Landscape too; ↓ into the hits, ↑ back; Enter opens one. A long list says how many more there are, and a second word makes it shorter. What isn't there is said to be nowhere on the board."""
    if not browser():
        return
    with page("example") as p:
        rest = lambda: p.evaluate("document.querySelector('#hits .rest')?.innerText")
        at = lambda: p.evaluate("[document.activeElement.id, [...document.querySelectorAll('#hits button')].indexOf(document.activeElement)]")
        p.keyboard.press("/")
        p.keyboard.type("order")
        listed, total = p.evaluate("[document.querySelectorAll('#hits button').length, found('order').length]")
        assert at() == ["find", -1] and listed == 40 and rest() == f"and {total - 40} more. Another word brings them up.", (at(), listed, total, rest())
        p.keyboard.type(" prepared")
        few = p.evaluate("t.hits()")
        assert 3 < len(few) < 40 and rest() is None and {"OrderPreparedEvent", "Mark the order as prepared", "An accepted order is marked as prepared"} <= {text for text, _ in few}, few
        for key, there in (("ArrowDown", 0), ("ArrowDown", 1), ("ArrowUp", 0), ("ArrowUp", -1), ("ArrowDown", 0), ("ArrowDown", 1)):
            p.keyboard.press(key)
            assert at()[1] == there and (there >= 0 or at()[0] == "find"), (key, at())
        p.keyboard.press("Enter")
        assert p.evaluate("[t.text(document.querySelector('#panel h2')), document.querySelector('#hits').hidden]") == [few[1][0], True]
        p.keyboard.press("/")
        p.keyboard.type("CourierCreatedEvent")
        p.keyboard.press("Enter")                                       # the first one, from the field itself
        assert p.evaluate("[t.state().m.region, t.state().now.at.name]") == ["Courier", "CourierCreatedEvent"]
        p.keyboard.press("/")
        p.keyboard.type("no such thing")
        assert rest() == "Nothing on the board holds “no such thing”." and not p.evaluate("document.querySelector('#hits button')")


def test_an_event_says_which_domain_takes_it_in():
    """In small type on its own card, as a ⚙ says whom it calls: every event that another domain takes in, and no other."""
    if not browser():
        return
    marks = 0
    for board in (*TWO, *odd()):
        read, edges = models(board)
        with page(board) as p:
            got = p.evaluate("""() => t.state().regions.map((r, i) => { t.enter(i); return r.g.cards.filter(n => n.kind === 'event').map(n => [n.name, r.g.outside.has(n.lane), [...n.dom.querySelectorAll('span')].map(t.text)]); })""")
        for m, cards in zip(read, got):
            to = collections.defaultdict(list)
            for what, domain in M.taken(m, edges):
                to[what].append(domain)
            for name, theirs, said in cards:
                want = [] if theirs else sorted(to[name])               # not on the card of another system's event that has the same name
                assert len(said) == bool(want) and [x for line in said for x in sorted(line.removeprefix("→ ").split(", "))] == want, f"{board}, {m['region']}, {name}: {said}, not {want}"
                marks += bool(want)
    print(f"     ({marks} events)")
    assert marks > 10


def test_what_no_outline_says_is_left_open():
    """In the shop Returns calls Payments twice, and no outline says which ⚙ sends which command. The slices, the arrow and what is copied say so (the tests around this one); and so do the cards at both ends. Where there is only one call, nothing is left open."""
    if not browser():
        return
    with page("shop") as p:
        def card(region, kind, name):
            p.evaluate("([r, k, s]) => { const i = regions.findIndex(x => x.m.region === r); goTo(`${i}|card|${regions[i].g.cards.find(n => n.kind === k && n.name === s).id}`); }", [region, kind, name])
            told = p.evaluate("t.told()")[""]
            return [r["main"] for r in told if not r["leads"]], [(r["main"], r["small"]) for r in told if r["leads"]]
        both = [("Comes from Returns", "Have the money kept ready"), ("Comes from Returns", "Refund the customer (planned)")]
        for name in ("Set money aside", "Request refund"):
            assert card("Payments", "command", name) == (["Called by one or more of these; no outline says which:"], both), name
        assert card("Returns", "processor", "Refund the customer")[0] == ["Could lead to any of these. Pick one:"]
        assert card("Stock", "command", "Reserve items") == ([], [("Comes from Orders", "Reserve the items")])


def test_what_another_domain_reads_stands_in_the_lists_of_both():
    """A view that another domain reads directly is no arrow, so it stands with what goes out of the one and comes into the other: which view, in which slice, and what is wrong with it. Its row leads to the card, and neither box fades while the other is picked.
    Where the reader's own outline calls the other domain, the view stands at the end of that arrow, and not here a second time."""
    if not browser():
        return
    tried = collections.Counter()
    for board in (*TWO, *odd()):
        edges = models(board)[1]
        carried = {(a["from"], a["to"], p[0]) for a in M.arrows(edges) for i in a["items"] for p in i["to"]}
        for x in [x for x in M.loose_ends(edges) if x["rule"] == "Direct read"]:
            on_arrow = (x["from"], x["to"], x["what"]) in carried
            with page(board) as p:
                for region, title in ((x["from"], "Goes out"), (x["to"], "Comes in")):
                    p.evaluate("name => { document.querySelector('#up').offsetParent && document.querySelector('#up').click(); document.querySelectorAll('.box > button')[land.boxes.findIndex(b => b.name === name)].click(); }", region)
                    rows = [r for r in p.evaluate("t.told()")[title] if r["under"].startswith(f"{x['from']} reads straight from {x['to']} ")]
                    if on_arrow:
                        assert not rows, (board, region, rows)
                        continue
                    assert [(r["main"], r["small"].split(" / ")[1]) for r in rows if r["main"] == f"! {x['what']}"] == [(f"! {x['what']}", f"Direct read: {x['from']} has no view of its own for that")], (board, region, rows)
                    assert {x["from"], x["to"]} <= set(p.evaluate("land.boxes.filter(b => b.dom.matches('.on')).map(b => b.name)")), (board, region, "the other box fades")
                    p.evaluate("([title, what]) => { const h = [...document.querySelectorAll('#panel h3')].find(h => h.textContent === title); [...document.querySelectorAll('#panel .row')].find(r => h.compareDocumentPosition(r) & 4 && r.querySelector('b')?.innerText === what && r.querySelector('.off')).click(); }", [title, x["what"]])
                    assert p.evaluate("(() => { const { now, m } = t.state(); return [m.region, now.page, now.at?.name, now.at?.kind]; })()") == [x["to"], "card", x["what"], "view"], (board, region, "its row leads elsewhere")
            tried[on_arrow] += 1
    print(f"     ({tried[False]} views, and {tried[True]} on an arrow)")
    assert tried[False] > 3 and tried[True]


BY_HAND = """# Small kitchen
- project: Shop
- people: Operator
- events: Small kitchen, Kitchen

## Cook an order

- status: 5 Identify Outputs

### Take an order [done]
- command Take order {ref: o-1}
  - screen Counter (Operator): ref [Take]
  - event Order taken {ref: o-1}

### See the day [done]
- view Orders of the day {ref: o-1}
  - from Order taken
  - caller Operator: GET /day

### Show the kitchen [done]
- view Kitchen list {ref: o-1}
  - from Order taken
  - caller Kitchen: GET /kitchen

### Look around [done]
- view Order board {ref: o-1}
  - from Order taken
  - screen ??? Board

### Keep a list [done]
- view Nobody's list {ref: o-1}
  - from Order taken
"""


def test_a_slice_says_who_stands_at_its_own_edge():
    """Who uses a slice are also the people and the systems on its own cards. That is compared with the outlines above; here is what those boards don't have: a person who calls by hand, a part of our own that reads, a screen without a name or a person, and a view that nobody reads."""
    if not browser():
        return
    m = M.parse(BY_HAND)
    with page(written("by-hand", m)) as p:
        says = p.evaluate("[...document.querySelectorAll('#list [data-at*=\"|slice|\"]')].map(b => { b.click(); return [t.state().now.slice, t.told()['Used by'].map(r => r.main)]; })")
    assert dict(says) == {"Take an order": ["Orders of the day", "Kitchen list", "Order board", "Nobody's list"], "See the day": ["Orders of the day is read by Operator"], "Show the kitchen": ["Kitchen list is read by Kitchen"], "Look around": ["Order board is read on the screen ??? Board"], "Keep a list": ["Nothing on this board uses it."]}, says


def test_copy_for_claude_takes_what_agents_are_told():
    """A slice comes as `model.py show` prints it, the whole brief for whoever builds it; a card or a spec with its own lines. The button stands under the title."""
    if not browser():
        return
    with page("example", permissions=["clipboard-read", "clipboard-write"]) as p:
        order, edges = models("example")[0][0], models("example")[1]
        for link, slice_, holds in (("#order--slice-mark-the-order-as-paid", "Mark the order as paid", M.shown(order, "slice", "Mark the order as paid", edges)), ("#order--slice-see-my-orders", "See my orders", M.shown(order, "slice", "See my orders", edges)),
                                    ("#order--event-orderrejectedevent", "Reject the order", "- command RejectOrderCommand {orderId: o-17}\n  - processor Reject the order reads Orders the restaurant has rejected\n  - event OrderRejectedEvent {orderId: o-17}"),
                                    ("#order--spec-a-placed-order-is-rejected", "Reject the order", "- spec A placed order is rejected\n  - given OrderPlacedEvent {only orderId: o-17}\n  - when RejectOrderCommand\n  - then OrderRejectedEvent")):
            p.evaluate("link => { location.hash = link }", link)
            p.wait_for_function("link => t.state().now && document.querySelector('[data-do=copy]') && location.hash.startsWith(link)", arg=link)
            assert p.evaluate("t.shown(document.querySelector('[data-do=copy]'))"), f"{link}: one has to scroll to the button"
            p.click("[data-do=copy]")
            p.wait_for_function("document.querySelector('[data-do=copy]').innerText.startsWith('Copied')")
            got = p.evaluate("navigator.clipboard.readText()")
            assert got.startswith(f"Event model “Order”, slice “{slice_}”:\n{holds}\n\n"), f"{link}: {got}"
        p.click("#up")
        p.click("[data-model]")                                         # and the whole model, with what the domain does
        p.wait_for_function("document.querySelector('[data-model]').innerText === 'Copied'")
        assert p.evaluate("navigator.clipboard.readText()").strip() == EXAMPLE[0].read_text(encoding="utf-8").strip()


def test_each_of_the_five_questions_is_answered_within_two_clicks():
    """The questions people come with (PRODUCT.md), asked of every domain, event and slice of both boards, from the Landscape and with a mouse. Where the thing has a name, one goes to it with the search: a click into it, and one on the hit.
    The answer starts in view, but for what crosses: that stands under what the domain does. And of a slice that needs a lot, who uses it may stand further down while the Contents are open (LIMITS)."""
    if not browser():
        return
    bad, asked = [], collections.Counter()
    for board in TWO:
        read, edges = models(board)
        ways, off, told = M.arrows(edges), M.loose_ends(edges), {}
        with page(board) as p:
            def ask(question, name, *clicks):                           # from the Landscape as it is at rest
                assert len(clicks) <= 2
                p.evaluate("() => { const up = document.querySelector('#up'); if (up.offsetParent) up.click(); document.querySelector('#board').click(); }")
                assert p.evaluate("[document.body.className, document.querySelector('#panel h2').innerText]") == ["land", "Landscape"]
                for c in clicks:
                    p.click(c) if isinstance(c, str) else c()
                asked[question] += 1
                said = p.evaluate("t.told()")
                return said, lambda *titles: [f"{question} {name}: one has to scroll to “{x}”" for x in p.evaluate("titles => t.first(...titles)", list(titles))]

            def hit(what, name, region):                                # types it, and clicks the hit that says what one is looking for
                def go():
                    p.keyboard.insert_text(name)
                    hits = p.evaluate("t.hits()")
                    k = next((k for k, (text, small) in enumerate(hits) if text == name and small.startswith(f"{what} · {region} · ")), None)
                    assert k is not None, f"the search for “{name}” doesn't list the {what.lower()} of {region}: {hits[:3]}"
                    p.click(f"#hits li:nth-child({k + 1}) button")
                return go

            for m, e in zip(read, edges):
                region, late = m["region"], not_built(m)
                box = p.evaluate("name => land.boxes.findIndex(b => b.name === name)", region)

                said, scroll = ask("What does it do, what isn't built?", region, f'[data-box="{box}"] > button')
                own = {w["name"]: {sl for wf, sl in M.slices_of(m) if wf == w["name"]} for w in m["workflows"]}
                want = [(" ".join(filter(None, [w["name"], w.get("purpose")])), f"{len(own[w['name']])} slice{'s' * (len(own[w['name']]) > 1)}" + (f", {n} not built yet" if (n := len(own[w["name"]] & set(late))) else "")) for w in m["workflows"]]
                if [(r["main"], r["small"]) for r in said["Workflows"]] != want:
                    bad.append(f"what {region} does: {said['Workflows']}, not {want}")
                if [r["main"] for r in said["Not built yet"]] != ([f"{status} {name}" for name, status in late.items()] or ["Every slice is built."]):
                    bad.append(f"what isn't built of {region}: {said['Not built yet']}, not {late}")
                bad += scroll("Workflows", "Not built yet", "Open")

                asked["What crosses?"] += 1                             # it stands on the same page
                for title, end, other in (("Goes out", "from", "to"), ("Comes in", "to", "from")):
                    want = []
                    for a in [a for a in ways if a[end] == region]:
                        n, ahead, places_ = len(a["items"]), sum(i["planned"] for i in a["items"]), lambda at, glue=", ": glue.join(dict.fromkeys(sl + {"○ ": " (planned)", "◐ ": " (in progress)", "": ""}[mark] for _, sl, _, mark in at))
                        head = f"{a['from']} → {a['to']}" if a["kind"] == "event" else f"{a['from']} calls {a['to']}"
                        head += f" {n} {a['kind']}{'s' * (n > 1)}" + (f", {'' if ahead == n else f'{ahead} '}not built yet" if ahead else "")
                        want += [(head, ("! " if i["off"] else "") + i["what"], " → ".join(f"{a[k]}: {places_(i[k], ' or ' if k == i['either'] else ', ')}" for k in ("from", "to") if i[k]) + "; no outline says which" * bool(i["either"])) for i in a["items"]]
                    want += [(f"{x['from']} reads straight from {x['to']} 1 view", f"! {x['what']}", f"{x['to']}: {x['slice']}") for x in off if x["rule"] == "Direct read" and x[end] == region]
                    got = [(r["under"].split(" / ")[0], r["main"], r["small"].split(" / ")[0]) for r in said.get(title, []) if r["small"]]
                    if sorted(got) != sorted(want):
                        bad.append(f"what {title.lower()} of {region}: {sorted(set(got) - set(want))}, not {sorted(set(want) - set(got))}")

                home = lambda f: f.get("slice") or next(sl for wf, sl, _, mos in M.runs_of(m) for mo in mos if wf["name"] == f["workflow"] and f["on"] in M.names_of(mo))
                notes = [f for f in m.get("findings", []) if f["kind"] != "accepted"]
                want = [(M.words_of(f["text"]), " · ".join(filter(None, [home(f), f.get("on")])) if f.get("on") or f.get("slice") else "The whole model") for f in notes]
                want += [(M.says(x).replace(": ", " ", 1), x["slice"] if x["from" if x["rule"] == "Call nobody takes" else "to"] == region else "") for x in off if region in (x["from"], x["to"])]
                told[region] = len(want)
                if want:
                    row = p.evaluate("name => { document.querySelector('#up').offsetParent && document.querySelector('#up').click(); document.querySelector('#board').click(); return [...document.querySelectorAll('#panel ul:first-of-type .row')].findIndex(r => r.querySelector('b').innerText === name) }", region)
                    said, scroll = ask("What is still open?", region, f"#panel ul:first-of-type li:nth-child({row + 1}) .row")      # the list stands there at rest
                    got = [(r["main"], r["small"]) for title, rows in said.items() if title not in ("title", "line", "", "Not built yet", "More") for r in rows]
                    if sorted(got) != sorted(want) or said["line"].split(",")[0] != f"{len(want)} open point{'s' * (len(want) > 1)}":
                        bad.append(f"what is open in {region} ({said['line']}): {sorted(set(got) - set(want))}, not {sorted(set(want) - set(got))}")
                    if [r["main"] for r in said.get("Not built yet", [])] != [f"{status} {name}" for name, status in late.items()]:
                        bad.append(f"what is open in {region} leaves out what isn't built: {said.get('Not built yet')}")

                for name in e["stored"]:
                    if any(M.plain(x["name"]) == name for w in m["workflows"] for mo in w["moments"] for x in mo.get("events", [])):      # not an outcome that only a scenario tells
                        said, scroll = ask("Where does it come from, who reads it?", name, "#find", hit("Event", name, region))
                        bad += [f"“{name}” leads to “{said['title']}”"] * (said["title"] != name) + scroll("Stored by", "Read by")
                for name in {sl: 1 for _, sl in M.slices_of(m)}:
                    said, scroll = ask("What does it need?", name, "#find", hit("Slice", name, region))
                    bad += [f"“{name}” leads to “{said['title']}”"] * (said["title"] != name) + scroll("Needs, from other slices")

            said, scroll = ask("What is still open?", "the whole board")
            total = sum(len([f for f in m.get("findings", []) if f["kind"] != "accepted"]) for m in read) + len(off)
            got = {r["main"].split(" ", 1)[1]: int(r["main"].split(" ", 1)[0]) for r in said["Open points"] if r["leads"]}
            if got != {r: n for r, n in told.items() if n} or p.inner_text("#points") != f"{total} open points" or sorted(r["main"] for r in said["Without a match in the other domain"] if r["leads"]) != sorted(M.says(x).replace(": ", " ", 1) for x in off):
                bad.append(f"what is open on the {board}: {p.inner_text('#points')} and {got}, not {total} and {told}")
            bad += scroll("Open points", "Without a match in the other domain")
    print(f"     ({'; '.join(f'{q} {n} times' for q, n in asked.items())})")
    assert not bad, f"{len(bad)} times not. " + "; ".join(bad[:4])


def test_no_number_gets_worse():
    if not browser():
        return
    table, bad = report()
    print(f"\n{table}\n")
    if os.environ.get("GITHUB_STEP_SUMMARY"):                           # on GitHub, the run's own page shows it too
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write(f"{table}\n")
    assert not bad, "Worse than the limit: " + "; ".join(bad)


# ---- Try it ------------------------------------------------------------------
NINE = ("person", "alone", "walk", "value", "rule", "fit", "find", "open", "copy")
NUMBER = ("No", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine")
OFFERED = {  # on the boards that people see: under each name the example that the page picks from the outlines
    "example": {"person": "Manager, in 3 domains", "alone": "RestaurantOrderRejectedEvent, in 2 domains", "walk": "The same journey, on into Order", "value": "courierId, in Courier", "rule": "An order is rejected while the menu is off",
                "fit": "Order, 12 slices", "find": "In all 3 domains", "open": "Restaurant, 11 open points", "copy": "Take an order, in Restaurant"},
    "shop": {"person": "Customer, in 3 domains", "alone": "Customer registered, in 3 domains", "walk": "The same journey, on into Messages", "fit": "Orders, 9 slices", "find": "In all 10 domains", "open": "Support, 2 open points", "copy": "Put an item on the waiting list, in Orders"},
    "alone": {"alone": "OrderDeliveredEvent", "walk": "The same journey, card by card", "value": "restaurantId", "rule": "An accepted order is marked as prepared", "fit": "12 slices", "find": "Names, fields, specs and notes", "open": "8 open points", "copy": "Accept the order"},
}


# Where the first example that comes to hand would be a bad one: the list of claims stands twice on the timeline, and at its first place one value in it is still to come, so its way would run against the time; the domain with the most open points has none that leads
# anywhere; and each timeline is short enough for Fit to show it as it is.
CLAIMS = ("""# Claims

- people: Customer, Clerk
- events: Claims
- outside: Payouts
- ? Who pays when two insurers are in it?
- ? How long is a claim kept?

## Settle a claim

### File a claim [done]
- command File claim {claim: 17, reason: storm}
  - screen New claim (Customer)
  - event Claim filed {claim: 17, reason: storm}

### See the claims [done]
- view Claims {claim: 17, settledBy: ann}
  - from Claim filed
  - screen Claims (Clerk)

### Settle it [done]
- command Settle claim {claim: 17, settledBy: ann}
  - screen A claim (Clerk)
  - event Claim settled {claim: 17, settledBy: ann}

### See the claims [done]
- view Claims
  - from Claim settled
  - screen Claims (Clerk)
""", """# Payouts

- people: Clerk
- events: Payouts
- outside: Claims

## Pay

### Pay it out [planned]
- ? By when?
- event Claim settled (Claims) {claim: 17}
- view Claims to pay
  - from Claim settled
- command Pay claim {claim: 17}
  - processor Pay it out reads Claims to pay
  - event Claim paid {claim: 17}
""")


@functools.lru_cache(maxsize=None)
def claims():
    return written("claims", *map(M.parse, CLAIMS))


def small_boards():
    """Every other board of the tests, down to one that has a single slice."""
    return ["single", "unchecked", bare(), *begun(), library(), claims(), *odd()]


def offers(p):
    """Opens the list. What it offers: {which: the example it names}."""
    if not p.is_visible("#list"):
        p.click("#toc")
    p.click("#list [data-tab=try]")
    p.evaluate("t.still()")
    return dict(p.evaluate("t.every('.row[data-try]').map(b => [b.dataset.try, t.text(b.querySelector('small'))])"))


def asked(words):
    """What the words ask for: the thing to press by its name, or None where they leave open which one; and how often."""
    what = re.sub(r"^(Click|Press|Tap) |( twice| \d+ times)?[.:]?$", "", words["bold"]).strip("“”")
    often = re.search(r"(\d+) times|twice", words["bold"])
    return None if words["keys"] or re.match("a slice$|one that ends|the magnifying", what) else what, int(often[1] or 2) if often else 1


def obey(p, press, by="mouse"):
    """Does what the words say and no more: presses the key that they name, as often as they say, or what the sign points at, once that is what they name. press: how one presses that. Returns the words that come next."""
    was, sign = p.evaluate("t.strip()"), p.evaluate("t.sign()")
    what, often = asked(was)
    assert sign and sign["whole"] and sign["clear"], (was["says"], sign, "what to press can’t be seen, or the sign covers it")
    assert what is None or what in sign["on"], (was["says"], sign)
    if "type a word" in was["says"]:
        press(sign, "/")
        p.keyboard.type(re.search("“(.+?)”", was["says"])[1])
    else:
        for _ in range(often):
            press(p.evaluate("t.sign()"), {"→": "ArrowRight", "Esc": "Escape"}[was["keys"][0]] if was["keys"] else None)
            p.evaluate("t.still()")
    p.wait_for_function("was => t.strip().says !== was", arg=was["says"], timeout=5000)
    p.evaluate("t.still()")
    return p.evaluate("t.strip()")


def wrong(p, which, example, says):
    """What isn't so on the board of what the words say at the end; nothing, if all of it is."""
    n, board = [int(i) for i in re.findall(r"\d+", says)], lambda js: p.evaluate(f"(() => {{ const q = s => document.querySelector(s), text = s => q(s) ? t.text(q(s)) : ''; return {js}; }})()")
    cards = "t.every('#board .card:not(.question,.problem,.assumption,.accepted)')"
    if which == "person":
        real = [board("text('#panel h2')"), board("t.every('#panel .row').length"), board("t.every('.box:has(.who.on)').length")]
        want = [example.split(",")[0], sum(n[:-1]), n[-1]]
    elif which == "alone":
        line, through = board("text('#only')"), re.search("through (.+), on one", says)
        real = [board(f"{cards}.length"), int(re.search(r" of (\d+) card", line)[1]), through and f"cards in {through[1]}." in line, through and set(board("t.every('#ruler .chapter button').map(b => b.firstChild.data.trim())")) <= set(re.split(", | and ", through[1]))]
        want = [*n[:2], through and True, through and True]
    elif which == "walk":
        real, want = board("[text('#only'), !!q('.lit .card.cur'), t.state().m.region]"), ["", True, re.search("all of (.+?), with", says)[1]]
    elif which == "value":
        name = re.search("on the screen (.+?), where", says)[1]
        real, want = board(f"[t.every('.card.screen.core').some(e => t.text(e).startsWith({json.dumps(name)})), t.text(t.every('#panel .row').filter(e => e.innerText.includes('entered or sent there')).at(-1))]"), [True, f"← {name} entered or sent there ›"]
        real[1] = real[1] if real[1].startswith("←") else real[1]
        want[1] = real[1] if name in real[1] else want[1]
    elif which == "rule":
        at, hang = board("text('#panel .walk span')"), board("t.every('.card.cur > i:not(.tag)').length")
        real, want = [bool(re.fullmatch(r"Step (\d+) of \1", at))], [True]
        if "ends with a refusal" in says:
            real, want = real + [board("t.text(q('.spec.core .no') ?? q('.spec.core'))")], want + [f"Then refused: {says.split(': ')[1].rstrip('.')}" if ": " in says else ""]
        elif "ends with" in says:
            real, want = real + [board("t.text(q('.spec.core span:last-of-type')).split(' ').slice(1).join(' ')").startswith(re.search(r"ends with (.+?)\. The", says)[1]), hang > 0 if "hang" in says else True, hang == 1 if "The value that" in says else True], want + [True] * 3
    elif which == "fit":
        real, want = board("[!!q('.mapped'), text('.slice.on span').replace(/ (done|planned|in progress).*$/, '') || t.state().now.at.slice || t.state().now.at.chapter]"), [False, re.search("at “(.+)”", says)[1]]
    elif which == "find":
        real, want = board("t.every('#hits button').length + +(text('#hits .rest').match(/and (\\d+) more/)?.[1] ?? 0)"), n[0]
    elif which == "open":
        real, want = [board("t.every('#panel .row.now').length"), "is marked" in says], [1, True]
    else:
        copied = p.evaluate("navigator.clipboard.readText()")
        real, want = [f"slice “{example.rsplit(', in ', 1)[0]}”" in copied, len(re.findall(r"^- spec ", copied, re.M))], [True, n[0] if n else 0]
    return None if real == want else (real, want)


def test_try_it_offers_what_the_board_has():
    """The fourth tab of the Contents. Every feature that a board can show stands there with an example from its outlines, and none where there is nothing to show. On the boards that people see, with the examples that were settled on."""
    if not browser():
        return
    some, few = collections.Counter(), {}
    for board in [*OFFERED, *small_boards()]:
        with page(board) as p:
            has = p.evaluate("""() => { const { regions } = t.state(), on = {}, some = f => regions.some(r => f(r.g)); for (const e of t.every('.who')) (on[e.dataset.who] ??= new Set()).add(e.closest('.box'));
              return { person: Object.values(on).some(b => b.size > 1), rule: some(g => g.specs.some(s => s.run && [...s.given, ...s.when, ...s.then].filter(x => g.cards.some(n => n.name === x.name)).length > 1)), find: true, copy: some(g => g.slices.length),
                alone: some(g => g.cards.some(n => n.kind === 'event' && !g.outside.has(n.lane) && [n, ...n.over.out].some(o => o.out.some(e => !e.rule)))) }; }""")
            here = offers(p)
            assert [i for i in NINE if i in here] == [*here], (board, here)
            assert p.text_content(".tries:has([data-try=play]) span") == f"{NUMBER[len(here)]} thing{'s' * (len(here) > 1)} to try", board
            assert {k: k in here for k in has} == has and ("walk" in here) == ("alone" in here), (board, here, has)
            assert here == OFFERED.get(board, here), (board, here)
            some.update([*here])
            few[board] = len(here)
    with page("example", (390, 844), is_mobile=True, has_touch=True) as p:      # a phone shows no journey whole: there it is the narrowest one that comes to another domain
        assert offers(p) == OFFERED["example"]
    with page(claims()) as p:
        assert offers(p) == {"alone": "Claim settled, in 2 domains", "walk": "The same journey, on into Payouts", "value": "settledBy, in Claims", "find": "In both domains", "open": "Payouts, 1 open point", "copy": "Pay it out, in Payouts"}
        p.click(".row[data-try=value]")
        p.evaluate("t.still()")
        assert p.evaluate("t.state().now.at.id") == "view-claims--see-the-claims--2", "the way of this value would run against the time"
    print(f"     (of {len(few)} boards {sum(n >= 5 for n in few.values())} can show five or more; {', '.join(f'{k} {n}' for k, n in some.items())})")
    assert min(few.values()) >= 1


SAYS = {  # what the words say on the example, one step after another, and at the end: as they were settled on
    "person": ["Click Manager. You get everything this person does, in every domain.",
               "Manager has 7 screens, in 3 domains. Click one to see it on the timeline."],
    "alone": ["Click RestaurantOrderRejectedEvent. Its journey lights up: what leads to it, and what follows.",
              "Press Focus. Everything that isn’t part of the journey disappears.",
              "7 of 85 cards are left: the whole journey, through Restaurant and Order, on one timeline."],
    "walk": ["Press → . It leads to the next card, and on into Order.",
             "Press Esc . The rest of the timeline comes back.",
             "This is all of Order, with the journey still lit. ← and → go on from here."],
    "value": ["Click courierId. The board shows the way this value has come.",
              "It starts on the screen Shipments, where somebody enters it. Its way from there is lit."],
    "rule": ["Click “An order is rejected while the menu is off”. A spec is a rule, told by an example.",
             "Press → 3 times: what has happened before, what is asked for now, and what comes of it.",
             "It ends with RestaurantOrderRejectedEvent. The value that matters hangs under the card."],
    "fit": ["Press Fit. All of Order comes onto one screen, as its 12 slices: the pieces it is built in.",
            "Click a slice to see it on the timeline again. A dashed line means that it isn’t built yet.",
            "Back on the timeline, at “Mark the order as paid”. Press Fit to see the whole again."],
    "find": ["Press / and type a word, such as “prepared”. It searches names, fields, specs and notes, in every domain.",
             "19 hits, in 3 domains. Each says what it is and where it stands. Enter goes to the first."],
    "open": ["Press 11 open points. These are the problems and questions that are still open in Restaurant.",
             "Click one that ends in ›. The board shows where it belongs.",
             "Press ‹ to go back to the list.",
             "The one you came from is marked, so you can go through them one by one."],
    "copy": ["Click “Take an order”. A slice is a piece of the system that can be built by itself.",
             "Press Copy for Claude. It copies all that is needed to build the slice, as text.",
             "Copied: its fields, its 3 specs and what it needs from other slices. Paste it in a chat, and say what to do."],
}


def test_every_feature_can_be_tried():
    """On every board, every feature that is offered: chosen in the list, the board goes to its example, and what the words name can be seen, with the sign on it. Whoever does just what they say gets to the end, and what they say there is so. By hand, by the keyboard alone, and on a phone."""
    if not browser():
        return
    phone, count = {"is_mobile": True, "has_touch": True}, collections.Counter()
    ways = [(b, s, "mouse", {}) for b in OFFERED for s in SIZES] + [(b, SIZES[0], "mouse", {}) for b in small_boards()] + [(b, SIZES[0], "keys", {}) for b in (*OFFERED, library())] + [(b, (390, 844), "finger", phone) for b in ("example", "shop")]
    for board, size, by, more in ways:
        with page(board, size, permissions=["clipboard-read", "clipboard-write"], **more) as p:
            def press(sign, key=None):
                if by == "finger":
                    p.touchscreen.tap(sign["x"], sign["y"])
                elif key:
                    p.keyboard.press(key)
                elif by == "keys":
                    assert sign["key"], (board, sign, "the keyboard isn’t there")
                    p.keyboard.press("Enter")
                else:
                    p.mouse.click(sign["x"], sign["y"])
            here = offers(p)
            for k, (which, example) in enumerate(here.items()):
                if by == "finger":
                    if k:
                        p.tap("#words [data-try=all]")
                    p.tap(f".row[data-try={which}]")
                elif by == "mouse":
                    p.click(f".row[data-try={which}]")
                else:                                                   # Next one has the keyboard, but not after a search, where Enter goes to the first hit. From there one gets to the list
                    past = ["Tab", "Tab"] if board == "example" else []      # the example's tour, and *Play all*
                    keys = ["?", *past] if not k else ["Escape", "Tab", "?", "Tab"] if p.evaluate("document.activeElement.id") == "find" else []
                    for key in keys:
                        p.keyboard.press(key)
                    assert p.evaluate("document.activeElement.dataset.try ?? ''") == (which if keys else "go"), (board, which, keys)
                    p.keyboard.press("Enter")
                p.evaluate("t.still()")
                words = p.evaluate("t.strip()")
                assert which != "walk" or p.evaluate("t.text(document.querySelector('#only'))"), (board, size, by, "it begins in Focus")
                said = [words["says"]]
                for _ in range(4):
                    if "Show me" not in words["buttons"]:
                        break
                    words = obey(p, press)
                    said.append(words["says"])
                    assert by != "mouse" or not p.evaluate("!!document.activeElement.closest('#words')"), (board, size, which, words["says"], "the keyboard’s focus went there, and nobody uses the keyboard")
                    count[by] += 1
                assert board != "example" or by == "finger" or said == SAYS[which], (size, by, which, said)
                last = k == len(here) - 1
                assert words["buttons"] == ([] if last else ["Next one"]) + [f"‹ All {NUMBER[len(here)].lower()}" if len(here) > 2 else "‹ The list", "Close"], (board, size, by, which, words)
                assert not p.evaluate("t.sign()"), (board, size, by, which, "there is nothing left to press")
                bad = wrong(p, which, example, words["says"])
                assert not bad, (board, size, by, which, words["says"], bad)
            assert by == "finger" or p.evaluate("t.every('.row[data-try] i').every(i => i.innerText === '✓')"), (board, size, by)
            assert len(here) < 3 or words["name"].endswith(f"That was all {NUMBER[len(here)].lower()}"), (board, words)
    print(f"     ({', '.join(f'{n} steps by {k}' for k, n in count.items())}, on {len({b for b, *_ in ways})} boards)")


ASIDE = {"alone", "walk", "rule", "fit", "find"}                        # what the page shows by itself without the panel, because it is all on the board


def test_play_all_goes_through_the_list_by_itself():
    """For a shared screen. On every board, every feature that is offered, in its order: the words for as long as one needs to read them, in type that can be read from afar, and the sign on what is pressed next. What they say at the end is so. The Contents step aside, and the panel does where it isn't what one is to see.
    Nothing gets a tick, and what the one who presents has in the clipboard stays there. At the end the board and the list are there as before."""
    if not browser():
        return
    longest, played = 0, set()
    for board, size in [(b, s) for b in OFFERED for s in SIZES] + [(b, SIZES[0]) for b in small_boards()]:
        with page(board, size, permissions=["clipboard-read", "clipboard-write"]) as p:
            here, seen, clock, typed = offers(p), [], 0, None
            p.evaluate("navigator.clipboard.writeText('mine')")
            p.clock.install()
            p.click("[data-try=play]")
            while clock < 300_000:
                now = p.evaluate("[t.strip(), t.sign(), document.querySelector('#list').checkVisibility(), document.querySelector('#panel').checkVisibility(), document.querySelector('#find').value]")      # all in one question: the page's clock goes on between two
                if not seen or now[0]["says"] != seen[-1]["says"]:
                    seen.append({**now[0], "from": clock, "list": now[2], "panel": now[3], "sign": None})
                    if "Pause" not in now[0]["buttons"]:
                        break
                    if not now[0]["bold"].startswith(("Click", "Press")):      # the end of one: is it so? What is copied isn't, here
                        which = [*here][int(re.search(r"(\d+) of", now[0]["name"])[1]) - 1]
                        bad = which not in ("find", "copy") and wrong(p, which, here[which], now[0]["says"])
                        assert not bad, (board, size, which, now[0]["says"], bad)
                        played.add((board, size, which))
                typed = now[4] if now[0]["name"].startswith("Find anything") else typed
                seen[-1]["sign"] = now[1] or seen[-1]["sign"]
                p.clock.run_for(300)
                clock += 300
            *all, last = seen
            assert last["says"].startswith("That was all") and last["buttons"] == ["Play again", f"‹ All {NUMBER[len(here)].lower()}" if len(here) > 2 else "‹ The list", "Close"], (board, last)
            assert p.evaluate("[document.querySelector('#list').checkVisibility(), t.every('.row[data-try] i').some(i => i.innerText), !!document.querySelector('.land,#ruler'), t.sign()]") == [True, False, True, None], (board, size, "at the end")
            assert p.evaluate("navigator.clipboard.readText()") == "mine", (board, size, "the clipboard")
            assert f"such as “{typed}”" in next(w["says"] for w in all if w["name"].startswith("Find anything")), (board, size, typed, "the word isn’t typed to its end")
            for k, which in enumerate(here):
                own = [w for w in all if w["name"].endswith(f"{k + 1} of {len(here)}")]
                assert own and own == all[all.index(own[0]):][:len(own)], (board, size, which, "it was left out, or came twice")
                for w, then in zip(own, [*own[1:], ([*all, last])[all.index(own[-1]) + 1]]):
                    stays, at_least = then["from"] - w["from"], 1200 + 40 * len(w["says"])
                    longest = max(longest, stays)
                    assert stays >= at_least or which == "find", (board, size, which, w["says"], f"{stays} ms")
                    assert stays <= at_least + 12_000, (board, size, which, w["says"], f"{stays} ms: something is in its way")
                    assert (w["list"], w["panel"], w["size"], w["buttons"]) == (False, which not in ASIDE, "22px", ["Pause", "Close"]), (board, size, which, w)
                    pressed = w["bold"].startswith(("Click", "Press")) and not (w["keys"] == ["→"] and which in ASIDE)      # the button for → stands in the panel
                    assert not pressed or w["sign"] and w["sign"]["whole"] and w["sign"]["clear"] and (asked(w)[0] or "") in w["sign"]["on"], (board, size, which, w)
    print(f"     ({len(played)} features on {len(OFFERED) + len(small_boards())} boards; the longest words stay for {longest / 1000:.0f} s)")


def test_whoever_presents_can_stop_it():
    """While the page goes through the list by itself: Space pauses it and lets it go on, wherever the keyboard is, and so does its button. A click on the board, or a key that does something there, does that and gives the words back to the reader, with the Contents and the panel as they stood. Other keys and the wheel change nothing. × ends it."""
    if not browser():
        return
    state = "[t.strip()?.says, t.strip()?.buttons, document.querySelector('#list').checkVisibility(), document.querySelector('#panel').checkVisibility()]"
    by_hand = ["Show me", "‹ All nine", "Close"]
    for size in SIZES:
        for how in ("Space", "button", "click", "ArrowRight", "Escape", "Shift", "wheel", "Close"):
            with page("example", size) as p:
                offers(p)
                p.clock.install()
                p.click("[data-try=play]")
                for _ in range(24):                                     # to the second feature: "Press Focus"
                    if p.evaluate("t.strip().says").startswith("Press Focus"):
                        break
                    p.clock.run_for(1000)
                was = p.evaluate(state)
                assert was[0].startswith("Press Focus") and was[1:] == [["Pause", "Close"], False, False], (size, was)
                if how in ("Space", "button"):
                    press = (lambda: p.keyboard.press("Space")) if how == "Space" else (lambda: p.click("#words .go"))
                    for there in ("#words .go", ".card.cur", "body"):   # on its button, on a card, and nowhere
                        p.evaluate("q => q === 'body' ? document.activeElement.blur() : document.querySelector(q).focus()", there)
                        press()
                        p.clock.run_for(60_000)
                        assert p.evaluate(state) == [was[0], ["Go on", "Close"], False, False], (size, how, there, p.evaluate(state))
                        press()
                        assert p.evaluate(state) == [was[0], ["Pause", "Close"], False, False], (size, how, there)
                    p.clock.run_for(9000)
                    assert p.evaluate("t.strip().says").startswith("7 of 85 cards"), (size, how, "it doesn’t go on")
                elif how in ("Shift", "wheel"):
                    p.keyboard.press("Shift") if how == "Shift" else (p.mouse.move(700, 500), p.mouse.wheel(0, 60))
                    assert p.evaluate(state) == was, (size, how)
                    p.clock.run_for(9000)
                    assert p.evaluate("t.strip().says").startswith("7 of 85 cards"), (size, how)
                elif how == "Close":
                    p.click("#words [data-try=end]")
                    p.clock.run_for(60_000)
                    assert p.evaluate(state) == [None, None, True, True] and p.evaluate("!t.sign() && !!document.querySelector('.lit') && !document.body.matches('.playing,.bare')"), (size, "the board stays as it was")
                else:
                    p.evaluate("document.querySelector('.card.cur').id") if how == "click" else None
                    p.click(".card.command.core") if how == "click" else p.keyboard.press(how)
                    p.clock.run_for(200)
                    now = p.evaluate(state)
                    assert now[1:] == [by_hand, True, how != "Escape" or size[0] > 1729], (size, how, now)      # after Esc nothing is picked any more, and there the list has the column
                    did = {"click": "t.state().now.at.kind === 'command'", "ArrowRight": "t.state().now.at.region === 'Order'", "Escape": "!t.state().now"}[how]
                    assert p.evaluate(did), (size, how, "the board hasn’t done it")
                    p.clock.run_for(60_000)
                    assert p.evaluate(state) == now, (size, how, "it still goes on by itself")


def test_the_board_stays_free_while_the_words_are_there():
    """Whoever does something else gets what the board always does, and the words stay under it. Where the thing that they name isn't there any more, they go back to the last step that one can do from here, or wait without a sign until it is there again. Pointing at something on the way changes nothing. *Show me* brings one back from
    anywhere and does it. Esc doesn't end it: it takes away a layer of the board. × ends it and leaves the board as it is; *‹ All nine* leads back to the list."""
    if not browser():
        return
    first, focus = "Click RestaurantOrderRejectedEvent.", "Press Focus."
    with page("example", permissions=["clipboard-read", "clipboard-write"]) as p:
        def says():
            p.evaluate("t.still()")
            return p.evaluate("[t.strip()?.bold ?? null, t.sign()?.on.split(' ')[0] ?? null]")

        def choose(which):
            offers(p)
            p.click(f".row[data-try={which}]")
            p.evaluate("t.still()")
        choose("alone")
        assert says() == [first, "RestaurantOrderRejectedEvent"]
        p.click("#board .card.command >> nth=-1")                       # another card, as good as any
        assert says() == [first, "RestaurantOrderRejectedEvent"] and p.evaluate("t.state().now.at.kind") == "command"
        p.click("#up")
        assert says() == [first, None], "on the Landscape it isn’t there"
        p.evaluate("t.enter(1)")
        p.evaluate("reveal(regions[1].g.cards.find(n => n.name === 'RestaurantOrderRejectedEvent'), { jump: true })")
        assert says() == [first, "RestaurantOrderRejectedEvent"], "and here it is again"
        p.click(".card.event:has-text('Rejected')")
        assert says() == [focus, "Focus"]
        p.keyboard.press("Escape")
        assert says() == [first, "RestaurantOrderRejectedEvent"], "nothing is picked any more, so there is nothing to press Focus for"
        p.click(".card.event:has-text('Rejected')")
        p.click("#panel [data-at*='|field|'] >> nth=0")
        assert says()[0] == first, "in Focus one would see that field, and not the journey"
        p.click("#words [data-try=end]")
        assert says() == [None, None] and p.evaluate("t.state().now.page") == "field" and p.is_visible("#key"), "× leaves the board as it is"

        choose("rule")
        p.click("#board .spec:has-text('while the menu is off')")
        p.keyboard.press("ArrowRight")
        assert says() == ["Press → 3 times:", "→"]
        p.click("#board .card >> nth=0")
        assert says() == ["Click “An order is rejected while the menu is off”.", None], "its spec stands further on"

        choose("fit")
        p.click("#fit")
        assert says()[0] == "Click a slice"
        p.click("#fit")
        assert says() == ["Press Fit.", "Fit"], "back on the timeline without having picked one"

        choose("open")
        p.click("#points")
        for step in ("Click one that ends in ›.", "Press ‹"):
            assert says()[0] == step
            for q in ("#board .card.event", "#board .card.view"):       # the pointer rests on a card on its way, and the panel says that one for the time
                at = p.evaluate("q => { const r = t.every(q).map(e => e.getBoundingClientRect()).find(r => t.within(r, t.stage())); return [r.x + 20, r.y + 9]; }", q)
                p.mouse.move(*at, steps=5)
                p.wait_for_timeout(400)
                assert p.evaluate("!document.querySelector('#panel [data-do=back], #panel .rows') && t.strip().bold") == step, "the words go on, or back, because of where the pointer is"
            p.mouse.move(700, 4)
            p.wait_for_timeout(400)
            assert says()[0] == step
            if step != "Press ‹":
                p.click("#panel ul [data-at] >> nth=0")
        assert says() == ["Press ‹", "‹"]
        p.keyboard.press("Escape")
        assert says()[0] == "Press 11 open points."
        p.click("#points")
        p.click("#words [data-try=all]")
        assert says() == [None, None] and p.evaluate("[t.state().now, document.querySelector('#panel').innerText, t.every('.row[data-try]').every(e => t.within(e.getBoundingClientRect(), document.querySelector('#list .rows').getBoundingClientRect()))]") == [None, "", True], "the list has the column again"

        p.evaluate("void (navigator.clipboard.writeText = () => Promise.reject(new Error('no')))")
        choose("copy")
        p.click("#words .go")
        p.wait_for_function("t.strip().bold === 'Press Copy for Claude.'")
        p.click("#words .go")
        p.wait_for_function("t.strip().bold === 'The browser has blocked copying here.'")

    with page("example", SIZES[1]) as p:                               # where the panel has a column of its own, it says what one points at while nothing is picked yet
        offers(p)
        p.click(".row[data-try=fit]")
        p.evaluate("t.still()")
        p.mouse.move(*p.evaluate("(() => { const r = t.every('#board .card').map(e => e.getBoundingClientRect()).find(r => t.within(r, t.stage())); return [r.x + 20, r.y + 9]; })()"), steps=5)
        p.wait_for_function("document.querySelector('#panel h2')")
        p.evaluate("t.still()")
        assert p.evaluate("t.strip().bold") == "Press Fit.", "the words go on because of where the pointer is"

    elsewhere = {"Landscape": "openLand()", "another domain": "openRegion(2); show(null)", "a card in Focus": "openRegion(0); show(views.card(g.cards[3])); turnAlone(true)", "the slice map": "openRegion(0); show(null); fit()", "a closed panel": "openRegion(1); shut = true; show(null)"}
    for size in SIZES:
        with page("example", size, permissions=["clipboard-read", "clipboard-write"]) as p:
            here = offers(p)
            p.clock.install()
            for k, (which, example) in enumerate(here.items()):
                for n, (where, go) in enumerate(elsewhere.items()):
                    if n not in (k % 5, (k + 2) % 5):
                        continue
                    offers(p)
                    p.click(f".row[data-try={which}]")
                    p.evaluate("t.still()")
                    for turn in range(8):
                        if "Show me" in p.evaluate("t.strip().buttons") and turn < 2:      # somewhere else, before the first step and before the second
                            p.evaluate(go)
                            p.evaluate("t.still()")
                        words = p.evaluate("t.strip()")
                        if "Show me" not in words["buttons"]:
                            break
                        p.click("#words .go")
                        for _ in range(12):
                            p.clock.run_for(400)
                        assert p.evaluate("t.strip().says") != words["says"], (size, which, where, words["says"], "nothing comes of Show me")
                    bad = wrong(p, which, example, words["says"])
                    assert "Show me" not in words["buttons"] and not bad, (size, which, where, words["says"], bad)


def test_the_ways_to_try_it():
    """It never comes up by itself. The key ? opens the list, with the keyboard on the row that one is at, and so does the address #tour, on every kind of board and window; in the search ? is a letter, and a domain of that name goes first. The next visit has the ticks, and opens on the tab that one had before. While nobody uses
    it, nothing of it runs. claude.ai loads an open page anew for a new version, and whoever is trying something out begins that anew."""
    if not browser():
        return
    at_rest = "[!!t.strip(), !!t.sign(), document.querySelector('.tabs [aria-pressed=true]').innerText, document.querySelector('#list').checkVisibility(), typeof offer.all]"
    row, first = "document.activeElement.dataset.try ?? (document.activeElement.dataset.tour && 'the tour') ?? null", {"example": "the tour", "alone": next(iter(OFFERED["alone"]))}
    phone = {"is_mobile": True, "has_touch": True}
    for size, more in ((SIZES[0], {}), (SIZES[1], {}), ((1100, 800), {}), ((390, 844), phone)):
        beside = size[0] >= 1280
        for board, link in (("example", ""), ("example", "#order"), ("alone", "")):
            with page(board, size, link, **more) as p:
                assert p.evaluate(at_rest) == [False, False, "Workflows", beside, "undefined"], (board, size)
                runs = "async () => { const real = requestAnimationFrame; let n = 0; window.requestAnimationFrame = f => { n++; return real(f); }; await new Promise(done => setTimeout(done, 300)); window.requestAnimationFrame = real; return n; }"
                assert p.evaluate(runs) == 0, (board, size, "something runs while nobody does anything")
                p.keyboard.press("/")
                p.keyboard.type("why?")
                assert p.input_value("#find") == "why?" and p.evaluate(at_rest)[2] == "Workflows", (board, size)
                p.keyboard.press("Escape")
                p.evaluate("document.activeElement.blur()")
                p.keyboard.press("?")
                assert p.evaluate(at_rest)[2:4] == ["Try it", True] and p.evaluate(row) == first[board], (board, size)
                p.keyboard.press("Tab") if first[board] == "the tour" else None
                p.keyboard.press("Tab") if first[board] == "the tour" else None      # past *Play all*
                p.keyboard.press("Enter")
                p.evaluate("t.still()")
                assert p.evaluate("!!t.strip()") and p.is_visible("#list") == beside, (board, size, "under 1280 px the list makes room for the board")
                p.evaluate("document.activeElement.blur()")
                p.keyboard.press("?")
                assert p.evaluate(row) == next(iter(OFFERED[board])), (board, size, "the row one is at")
                p.keyboard.press("Escape") if not beside else None
                p.click("#words [data-try=end]")
                p.evaluate("t.still()")
                assert p.evaluate(runs) == 0, (board, size, "it goes on running after ×")
        for board in ("example", "alone"):
            with page(board, size, "#tour", **more) as p:
                assert p.evaluate(at_rest)[:4] == [False, False, "Try it", True] and not p.query_selector("#notice p"), (board, size)
                p.reload()
                drawn(p)
                p.goto(f"{address()}/{board}/")
                drawn(p)
                assert p.evaluate(at_rest) == [False, False, "Workflows", beside, "undefined"], (board, size, "the next visit")
                p.evaluate("location.hash = 'tour'")
                p.wait_for_function("document.querySelector('.tabs [aria-pressed=true]').innerText === 'Try it'")
                p.click(".row[data-try=find]")
                p.click("#find")
                p.keyboard.type("order")
                p.evaluate("t.still()")
                p.goto(f"{address()}/{board}/")
                drawn(p)
                assert p.evaluate(at_rest)[2:4] == ["Workflows", beside], (board, size)
                offers(p)
                assert p.evaluate("t.every('.row[data-try]').filter(b => b.querySelector('i').innerText).map(b => b.dataset.try)") == ["find"], (board, size, "its tick")
                p.goto(f"{address()}/{board}/")
                drawn(p)
                assert p.evaluate(at_rest)[2:4] == ["Workflows", beside], (board, size, "also after somebody has opened it by hand")
    with page("example", link="#tour") as p:                            # whoever has closed the Contents finds them closed on the next visit
        p.click("#list .plain")
        p.goto(f"{address()}/example/?again#tour")
        drawn(p)
        assert p.evaluate(at_rest)[2:4] == ["Try it", True]
        p.goto(f"{address()}/example/?once more")
        drawn(p)
        assert not p.is_visible("#list")
    m = M.parse(EXAMPLE[0].read_text(encoding="utf-8"))
    m["region"] = "Tour"
    with page(written("tour", m, M.parse(EXAMPLE[1].read_text(encoding="utf-8"))), link="#tour") as p:
        assert p.evaluate("t.state().m.region") == "Tour" and p.evaluate(at_rest)[2] == "Workflows"

    def loaded(board, was=None):
        """The page as claude.ai has it: it asks for what to keep, and gives it back."""
        window = chrome().new_context(viewport={"width": 1440, "height": 900}, reduced_motion="reduce")
        window.add_init_script(JS + "window.claude = { hot: { snapshot: f => { window.kept = f; }, ready: f => f(" + json.dumps(was) + ") } };")
        if FONTS:
            window.route(re.compile(r"^https://fonts\.googleapis\.com/"), typefaces)
        p = window.new_page()
        p.goto(f"{address()}/{board}/")
        drawn(p)
        return p
    for board, which in (("example", "alone"), ("alone", "rule")):
        p = loaded(board)
        assert p.evaluate("t.strip()") is None
        offers(p)
        p.click(f".row[data-try={which}]")
        p.evaluate("t.still()")
        first = p.evaluate("t.strip().says")
        p.mouse.click(*(lambda s: (s["x"], s["y"]))(p.evaluate("t.sign()")))
        p.evaluate("t.still()")
        assert p.evaluate("t.strip().says") != first
        kept = p.evaluate("window.kept()")
        p.context.close()
        p = loaded(board, json.loads(json.dumps(kept)))
        p.evaluate("t.still()")
        assert p.evaluate("[t.strip()?.says, document.querySelector('.tabs [aria-pressed=true]').innerText]") == [first, "Try it"], (board, kept)
        p.click("#words [data-try=end]")
        offers(p)
        p.click("[data-try=play]")
        kept = p.evaluate("window.kept()")
        p.context.close()
        p = loaded(board, json.loads(json.dumps(kept)))
        assert "Pause" in p.evaluate("t.strip()?.buttons ?? []"), (board, "it goes on playing", kept)
        p.context.close()


def test_the_list_and_the_words_have_their_room():
    """The four tabs stand on one line in every window, and none is cut off. Where the list shares its column with the panel, it has all of it until something is picked, and then a line for each feature, and two for the one that one is at, which is always in view. The words stand where the key stands, and take one line or two, also when
    they are large; on a phone the zoom buttons stand above them. All of it can be read, in light and dark."""
    if not browser():
        return
    phone = {"is_mobile": True, "has_touch": True}
    for size, more in ((((w, 900), {}) for w in (821, 1000, 1279, 1280, 1366, 1440, 1729, 1730, 1920, 2560))):
        with page("example", size, **more) as p:
            offers(p)
            assert p.evaluate("[new Set(t.every('.tabs button').map(b => { const r = b.getBoundingClientRect(); return Math.round(r.bottom / 8); })).size, t.every('.tabs [data-tab]').every(b => b.offsetHeight < 60 && b.scrollWidth <= b.clientWidth), t.every('.tabs button').every(b => t.within(b.getBoundingClientRect(), document.querySelector('.tabs').getBoundingClientRect()))]")[1:] == [True, True], (size, "the tabs")
    for size in ((320, 640), (360, 740), (390, 844)):
        with page("example", size, **phone) as p:
            offers(p)
            assert p.evaluate("t.every('.tabs [data-tab]').every(b => b.offsetHeight < 60 && b.scrollWidth <= b.clientWidth) && t.every('.tabs button').every(b => t.within(b.getBoundingClientRect(), document.querySelector('.tabs').getBoundingClientRect()))"), (size, "the tabs")
            for which in OFFERED["example"]:
                p.tap(f".row[data-try={which}]")
                p.evaluate("t.still()")
                zoom, words = p.evaluate("['.zoom', '#words'].map(q => { const r = document.querySelector(q).getBoundingClientRect(); return [r.top, r.bottom]; })")
                assert zoom[1] <= words[0] and words[1] <= size[1] + 1, (size, which, "the zoom buttons lie over the words", zoom, words)
                p.tap("#words [data-try=all]")
    look = """() => { const box = document.querySelector('#list .rows').getBoundingClientRect(), all = t.every('.row[data-try]'), seen = e => t.within(e.getBoundingClientRect(), box), on = all.find(e => e.ariaCurrent), two = e => e.querySelector('small').checkVisibility();
      return { rows: all.length, seen: all.filter(seen).length, two: all.filter(two).length, on: !on || seen(on) && two(on), panel: !!document.querySelector('#panel').innerHTML }; }"""
    for size in (*SIZES, (1366, 768), (1280, 720)):
        shared, highest = size[0] < 1730, 0
        for board in OFFERED:
            with page(board, size) as p:
                here = offers(p)
                now = p.evaluate(look)
                assert now["two"] == now["rows"] and now["panel"] != shared and (size[1] < 768 or now["seen"] == now["rows"]), (board, size, "at rest", now)
                for which in here:
                    p.click(f".row[data-try={which}]")
                    p.clock.install() if which == next(iter(here)) else None
                    for _ in range(6):
                        p.evaluate("t.still()")
                        now, words = p.evaluate(look), p.evaluate("t.strip()")
                        assert now["on"] and now["two"] == (1 if shared and now["panel"] else now["rows"]), (board, size, which, words["says"], now)
                        highest = max(highest, words["high"])
                        if "Show me" not in words["buttons"]:
                            break
                        p.click("#words .go")
                        p.clock.run_for(8000)
        assert highest <= 74, (size, f"the words are {highest} px high")
    for dark in (False, True):
        with page("example", dark=dark) as p:
            offers(p)
            p.click(".row[data-try=alone]")
            p.evaluate("t.still()")
            faint = p.evaluate("""() => { const on = e => { while (getComputedStyle(e).backgroundColor === 'rgba(0, 0, 0, 0)') e = e.parentElement; return t.colour(e, 'backgroundColor'); };
              return t.every('#words small,#words p span,#words b,#words button,#here,.tries span,.tries button,.row[data-try] span,.row[data-try] small').map(e => [t.text(e), t.contrast(t.colour(e), on(e))]).filter(([, c]) => c < 4.5); }""")
            assert not faint, (dark, faint)


def test_what_to_press_is_said_once():
    """For a screen reader: the words come together with the card that one is at, in one piece, and nothing is said twice. The sign on what to press is only for the eye. A feature that has a tick says so, and the row one is at is marked."""
    if not browser():
        return
    with page("example") as p:
        p.evaluate("window.heard = []; (function look() { requestAnimationFrame(() => setTimeout(() => { const now = document.querySelector('#said').textContent; if (now && now !== heard.at(-1)) heard.push(now); look(); })); })()")      # after each frame, as a screen reader gets it
        for key in ("?", "Tab", "Tab", "Tab", "Enter"):                 # past the tour, *Play all* and what one person does
            p.keyboard.press(key)
        p.evaluate("t.still()")
        for key in ("Enter", "Enter"):
            p.keyboard.press(key)
            p.evaluate("t.still()")
        assert p.evaluate("heard") == ["Show one journey alone. Click RestaurantOrderRejectedEvent. Its journey lights up: what leads to it, and what follows.",
                                       "Event: RestaurantOrderRejectedEvent, step 3 of 8. Press Focus. Everything that isn’t part of the journey disappears.",
                                       "Event: RestaurantOrderRejectedEvent, step 3 of 7. 7 of 85 cards are left: the whole journey, through Restaurant and Order, on one timeline."]
        p.click(".row[data-try=fit]")
        p.evaluate("t.still()")
        p.click("#fit")
        p.evaluate("t.still()")
        assert p.evaluate("heard")[-2:] == ["A long timeline at a glance. Press Fit. All of Order comes onto one screen, as its 12 slices: the pieces it is built in.",
                                            "Click a slice to see it on the timeline again. A dashed line means that it isn’t built yet."], "no card has changed, so the words come alone"
        p.click(".row[data-try=alone]")
        p.evaluate("t.still()")
        tree = p.locator("#list").aria_snapshot()
        assert 'button "tried Show one journey alone RestaurantOrderRejectedEvent, in 2 domains"' in tree and 'button "Play all"' in tree, tree
        assert p.evaluate("t.every('[aria-current]').map(e => e.dataset.try)") == ["alone"]
        assert p.locator("#words").aria_snapshot().startswith('- region "Try it"')
        p.click(".row[data-try=walk]")
        p.evaluate("t.still()")
        assert p.evaluate("document.querySelector('#here').ariaHidden") == "true"


# ---- A tour that somebody has written ------------------------------------------
GONE = "This isn’t on the board any more. "
TOURS = """## How a meal gets to the customer
- order--screen-orders--place-an-order: It starts with a customer.
- restaurant--event-restaurantorderpreparedevent: The kitchen is done, and Order hears of it.
- courier--screen-shipments--assign-the-shipment: A manager picks the courier by hand. Should that stay so?

## Everything a stop can lead to
- landscape: Three systems, and **what goes on** between them.
- order: One of them, from its start.
- order--slice-accept-the-order: A slice.
- order--event-nobody-knows-it: Something that is gone.
- restaurant--spec-an-order-is-rejected-while-the-menu-is-off: A rule, with <i>odd</i> text & </script> in it.
- courier--workflow-deliver-a-shipment: A workflow, and a sentence that is longer than what one line holds, because somebody had a lot to say about it and forgot that other people have to read it, too.
"""


@functools.lru_cache(maxsize=None)
def toured():
    """The example with two tours, and Order alone with one."""
    read = [M.parse(f.read_text(encoding="utf-8")) for f in EXAMPLE]
    return written("toured", *read, tours=TOURS), written("toured-alone", read[0], tours="## One\n- event-orderacceptedevent: Somewhere.\n- landscape: From the start.\n")


def test_a_written_tour_leads_through_its_stops():
    """Above the nine things stand the tours that somebody has written for this board. Each stop brings what its address leads to into view, with what is to be said about it in the words' place. Next stop and Back lead through it, by mouse, by the keyboard alone and by finger. The board stays free, and nothing of it runs."""
    if not browser():
        return
    phone = {"is_mobile": True, "has_touch": True}
    at = "[location.hash.slice(1), t.strip().name, t.strip().says, t.strip().buttons, t.state().now?.page ?? null]"
    want = [["order--screen-orders--place-an-order", "It starts with a customer."], ["restaurant--event-restaurantorderpreparedevent--mark-the-order-as-prepared", "The kitchen is done, and Order hears of it."],
            ["courier--screen-shipments--assign-the-shipment", "A manager picks the courier by hand. Should that stay so?"]]
    for size, by, more in ((SIZES[0], "mouse", {}), (SIZES[1], "mouse", {}), ((1100, 800), "mouse", {}), (SIZES[0], "keys", {}), (SIZES[1], "keys", {}), ((390, 844), "finger", phone)):
        with page("example", size, **more) as p:
            def press(q):
                p.tap(q) if by == "finger" else p.click(q) if by == "mouse" else p.keyboard.press("Enter")
                p.evaluate("t.still()")
            here = offers(p)
            assert list(here) == list(NINE) and p.evaluate("t.every('#list .tries span').map(e => t.text(e))")[0] == "A tour of this board", (size, here)
            assert p.evaluate("t.every('.row[data-tour]').map(t.text)") == ["How a meal gets to the customer 3 stops"]
            if by == "keys":
                p.keyboard.press("?")
                assert p.evaluate("document.activeElement.dataset.tour") == "0"
            press(".row[data-tour='0']")
            for k, (link, says) in enumerate(want):
                buttons = ["Back"] * (k > 0) + ["Next stop"] * (k < 2) + ["‹ The list", "Close"]
                assert p.evaluate(at) == [link, f"How a meal gets to the customer · {k + 1} of 3", says, buttons, "card"], (size, by, k, p.evaluate(at))
                assert p.evaluate("t.within(document.querySelector('.card.cur').getBoundingClientRect(), t.stage()) && !t.sign()"), (size, by, k, "one doesn’t see it")
                heard = p.evaluate("document.querySelector('#said').textContent")
                assert heard.startswith(("Screen: ", "Event: ")) and heard.endswith(f". {'How a meal gets to the customer. ' * (not k)}{says}") and heard.count("How a meal") == (not k), (size, by, k, heard)
                if by == "keys":
                    assert p.evaluate("t.text(document.activeElement)") == ("Next stop" if k < 2 else "‹ The list"), (size, k)
                if k < 2:
                    press("#words .go")
            ran = p.evaluate("async () => { const real = requestAnimationFrame; let n = 0; window.requestAnimationFrame = f => { n++; return real(f); }; await new Promise(done => setTimeout(done, 300)); window.requestAnimationFrame = real; return n; }")
            assert ran == 0, (size, by, "something runs while nobody does anything")
            press("#words [data-try=all]")
            assert p.evaluate("[!!t.strip(), t.state().now, document.querySelector('.tabs [aria-pressed=true]').innerText, t.every('.row[data-tour] i').map(i => i.innerText)]") == [False, None, "Try it", ["✓"]], (size, by)
            if by != "mouse":
                continue
            if size[0] < 1280:                                          # the list lies over the board there, and steps aside again, also for the tour that one is in
                p.click(".row[data-tour='0']")
                p.keyboard.press("?")
                assert p.is_visible("#list")
                p.click(".row[data-tour='0']")
                assert not p.is_visible("#list") and p.evaluate("t.strip().says") == want[0][1]
                p.click("#words [data-try=all]")
            p.click(".row[data-tour='0']")                               # what one does in between is one's own affair
            p.click("#words .go")
            p.click(".card.command >> nth=0")
            assert p.evaluate("[t.state().now.at.kind, t.strip().says]") == ["command", want[1][1]]
            p.keyboard.press("Escape")
            p.keyboard.press("Escape")
            assert p.evaluate("[t.state().now, t.strip().says]") == [None, want[1][1]]
            p.click("#words [data-try=back]")
            p.evaluate("t.still()")
            assert p.evaluate(at)[:3:2] == want[0]
            p.click("#words .go")
            p.click("#words .go")
            p.click("#words [data-try=end]")
            assert p.evaluate("[t.strip(), location.hash.slice(1)]") == [None, want[2][0]], "× leaves the board as it is"


def test_a_stop_can_lead_to_anything():
    """The Landscape, a domain, a slice, a spec, a workflow; and what is gone says so, while the board stays. After a tour the nine things look as ever, and the other way round."""
    if not browser():
        return
    board, alone = toured()
    for size in SIZES:
        with page(board, size) as p:
            offers(p)
            assert p.evaluate("[t.text(document.querySelector('.tries span')), t.every('.row[data-tour] small').map(t.text)]") == ["Tours of this board", ["3 stops", "6 stops"]]
            p.click(".row[data-try=alone]")
            p.evaluate("t.still()")
            assert p.evaluate("!!t.sign() && !t.strip().buttons.includes('Back')")
            p.mouse.click(*p.evaluate("(s => [s.x, s.y])(t.sign())"))
            p.evaluate("t.still()")
            assert p.evaluate("t.strip().bold === 'Press Focus.' && !t.strip().buttons.includes('Back')")
            p.click(".row[data-tour='1']")
            seen = []
            for k in range(6):
                p.evaluate("t.still()")
                seen.append(p.evaluate("[!!document.querySelector('.land'), t.state().m?.region, t.state().now?.page ?? null, t.state().now?.slice ?? t.state().now?.sp?.title ?? t.state().now?.chapter?.name ?? null, t.strip().says, !!t.sign(), t.strip().high]"))
                if k == 1:                                              # from the slice map, a search and *Focus* the next stop leads back to the timeline
                    p.click("#fit")
                    p.click("#find")
                    p.keyboard.type("order")
                    assert p.evaluate("!!document.querySelector('.mapped') && !document.querySelector('#hits').hidden")
                if k == 2:
                    assert p.evaluate("!document.querySelector('.mapped') && document.querySelector('#hits').hidden && t.within(document.querySelector('.slice.on span').getBoundingClientRect(), t.stage())"), size
                    p.click("#alone")
                    assert p.evaluate("t.text(document.querySelector('#only'))")
                if k == 4:
                    assert not p.evaluate("t.text(document.querySelector('#only'))"), size
                if p.is_visible("#words .go"):
                    p.click("#words .go")
            assert [s[:4] for s in seen] == [[True, seen[0][1], None, None], [False, "Order", None, None], [False, "Order", "slice", "Accept the order"], [False, "Order", "slice", "Accept the order"],
                                             [False, "Restaurant", "spec", "An order is rejected while the menu is off"], [False, "Courier", "chapter", "Deliver a shipment"]], (size, seen)
            assert [s[4] for s in seen][:5] == ["Three systems, and what goes on between them.", "One of them, from its start.", "A slice.", GONE + "Something that is gone.", "A rule, with <i>odd</i> text & </script> in it."] and not any(s[5] for s in seen) and seen[5][6] <= 74, (size, seen)
            assert p.evaluate("t.text(document.querySelector('#words b') ?? document.body)") != "" and p.evaluate("t.every('.row[data-tour] i').map(i => i.innerText)") == ["", "✓"]
            p.click(".row[data-try=fit]")
            p.evaluate("t.still()")
            assert p.evaluate("[t.strip().buttons, t.strip().bold]") == [["Show me", "‹ All nine", "Close"], "Press Fit."]
            p.click("[data-try=play]")
            assert p.evaluate("t.strip().buttons") == ["Pause", "Close"]
            p.click("#words [data-try=end]")
    with page(alone) as p:                                              # a board of one domain has no Landscape: there it is the start of its timeline
        offers(p)
        p.click(".row[data-tour='0']")
        p.evaluate("t.still()")
        assert p.evaluate("[t.state().now.at.name, t.strip().says]") == ["OrderAcceptedEvent", "Somewhere."]
        p.click("#words .go")
        p.evaluate("t.still()")
        assert p.evaluate("[t.state().now, t.strip().says, scroll.scrollLeft]") == [None, "From the start.", 0]
    for none in ("shop", "alone"):
        with page(none) as p:
            offers(p)
            assert not p.query_selector("[data-tour]") and p.evaluate("t.every('.tries').length") == 1, none


def test_a_tour_has_an_address():
    """`#tour--<its title>` begins it, at the start and on an open page; one that isn't there any more leads to the list, and says so. claude.ai loads an open page anew for a new version, and whoever takes a tour stays at its stop."""
    if not browser():
        return
    says = "t.strip()?.says ?? null"
    for size, more in ((SIZES[0], {}), ((390, 844), {"is_mobile": True, "has_touch": True})):
        with page("example", size, "#tour--how-a-meal-gets-to-the-customer", **more) as p:
            p.evaluate("t.still()")
            assert p.evaluate(says) == "It starts with a customer." and p.evaluate("location.hash") == "#order--screen-orders--place-an-order" and not p.query_selector("#notice p"), size
            p.evaluate("location.hash = 'tour--a-tour-of-last-year'")
            p.wait_for_function("document.querySelector('#notice p')")
            assert "isn’t on this board any more" in p.inner_text("#notice") and p.is_visible(".row[data-tour]"), size
            p.evaluate("$('#find').focus()")
            p.keyboard.type("order")
            assert p.is_visible("#hits button >> nth=0")
            p.evaluate("location.hash = 'Tour--How-a-meal-gets-to-the-customer'")
            p.wait_for_function("t.strip()?.says === 'It starts with a customer.' && !document.querySelector('#notice p')")
            assert not p.is_visible("#hits") and p.input_value("#find") == "", size
            p.click("#words [data-try=all]")
            p.click("[data-try=play]")
            assert p.evaluate("document.body.matches('.playing')")
            p.evaluate("location.hash = 'tour'")                        # whoever follows the list's address while it plays by itself gets the list, and the board back
            p.wait_for_function("document.querySelector('#list').checkVisibility()")
            assert p.evaluate("!document.body.matches('.playing,.bare') && t.strip().buttons.includes('Show me')"), size
        with page("example", size, "#tour--nothing", **more) as p:
            assert "isn’t on this board any more" in p.inner_text("#notice") and p.is_visible(".row[data-tour]") and p.evaluate(says) is None, size
    kept = None
    for want in ("It starts with a customer.", "The kitchen is done, and Order hears of it."):
        window = chrome().new_context(viewport={"width": 1440, "height": 900}, reduced_motion="reduce")
        window.add_init_script(JS + "window.claude = { hot: { snapshot: f => { window.kept = f; }, ready: f => f(" + json.dumps(kept) + ") } };")
        if FONTS:
            window.route(re.compile(r"^https://fonts\.googleapis\.com/"), typefaces)
        p = window.new_page()
        p.goto(f"{address()}/example/")
        drawn(p)
        if not kept:
            offers(p)
            p.click(".row[data-tour='0']")
        p.evaluate("t.still()")
        assert p.evaluate(says) == want, kept
        if not kept:
            p.click("#words .go")
        kept = json.loads(json.dumps(p.evaluate("window.kept()")))
        window.close()


def test_the_list_has_room_for_a_tour():
    """At rest the tours and all nine things are in view at 1440 × 900. Beside the panel each has a line, and the tour that one takes keeps both of its own, in view. Its words can be read, and the buttons stand on one line."""
    if not browser():
        return
    for board in ("example", toured()[0]):
        for size in SIZES:
            for dark in (False, True):
                with page(board, size, dark=dark) as p:
                    offers(p)
                    assert p.evaluate("t.every('#list .row').every(e => t.within(e.getBoundingClientRect(), document.querySelector('#list .rows').getBoundingClientRect()))"), (board, size, "at rest")
                    p.click(".row[data-tour='0']")
                    p.click("#words .go")
                    p.evaluate("t.still()")
                    now = p.evaluate("""() => { const box = document.querySelector('#list .rows').getBoundingClientRect(), all = t.every('#list .row'), on = all.filter(e => e.ariaCurrent), two = all.filter(e => e.querySelector('small').checkVisibility());
                      const back = e => { while (getComputedStyle(e).backgroundColor === 'rgba(0, 0, 0, 0)') e = e.parentElement; return t.colour(e, 'backgroundColor'); };
                      return { on: on.map(t.text), seen: on.every(e => t.within(e.getBoundingClientRect(), box)), two: two.length, all: all.length, lines: new Set(t.every('#words button').map(b => Math.round(b.getBoundingClientRect().top))).size,
                        faint: t.every('#words small,#words p span,#words button,.tries span').map(e => [t.text(e), t.contrast(t.colour(e), back(e))]).filter(([, c]) => c < 4.5) }; }""")
                    assert now["on"] == ["How a meal gets to the customer 3 stops"] and now["seen"] and now["lines"] == 1 and not now["faint"] and now["two"] == (1 if size[0] < 1730 else now["all"]), (board, size, dark, now)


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
    if "--record" in sys.argv:
        sys.exit(record())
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
