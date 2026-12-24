#!/usr/bin/env python3
"""Tests of the page in a browser: nothing is cut off, a timeline opens at its start, every row of the Contents leads to its card, the board moves no further than it has to, each of the five questions in PRODUCT.md gets its answer within
two clicks, the page says of slices and events what model.py tells agents, no panel loses what it showed, and no number in LIMITS gets worse. Run: python3 tests/test_page.py  (or pytest tests/).

They open the example and the made-up shop, walk through every domain of both, and print the numbers as a table; some also open the small odd boards of test_model.py. They need Playwright, and its Chromium or another Chrome that CHROME names:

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
from made_up_board import OUTLINES  # noqa: E402
from test_model import PAYMENTS, SHOP, several  # noqa: E402

EXAMPLE = [ROOT / "examples" / "order-demo" / f"{n}.md" for n in ("order", "restaurant", "courier")]
FONTS = os.environ.get("FONTS") and pathlib.Path(os.environ["FONTS"]).resolve()
SIZES = ((1440, 900), (1920, 1080))
TWO = ("example", "shop")

# What is to get better on the page, as it is today. Today's numbers are limits: a change may make them better, never worse. Whoever makes one better puts the new number here, up to its goal.
# "none" and "at most" want a number down, "all" and "at least" want it up. Where it depends on the window, there is a limit for each.
# The steps: 3 names that stay in view, 4 say to people what agents are told, 5 an overview of one timeline, where Fit shows the slice map of whatever is too long to be read as a whole, 6 more room for the board, 7 contrast, marks and keyboard, 8 type and wording.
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
  open(e) {                                                                     // whether all of it is in view, with nothing over it
    const r = e.getBoundingClientRect(); return t.within(r, t.stage()) && [[r.left + 3, r.top + 3], [(r.left + r.right) / 2, (r.top + r.bottom) / 2], [r.right - 3, r.bottom - 3]].every(([x, y]) => e.contains(document.elementFromPoint(x, y)));
  },
  under: () => document.querySelector('#ruler').getBoundingClientRect().bottom,  // where the names end that stay at the top
  nameless() {                                                                  // the names that are missing: some workflow's, and over every card, finding and spec in view that of its slice, from the first letter to the last
    const { g } = t.state(), s = t.stage(), under = t.under(), says = new Map(), out = [...document.querySelectorAll('.chapter button')].some(t.open) ? [] : ['that of any workflow'];
    for (const n of [...g.cards, ...g.specs]) {
      const about = n.about || n, run = about.run || about.of || g.slices.find(x => x.cards.includes(about)), r = run && n.dom.getBoundingClientRect(); if (!run || r.left < s.left || r.right > s.right || r.bottom <= under || r.top >= s.bottom) continue;
      if (!says.has(run)) says.set(run, t.open(document.querySelector(`.slice[data-slice="${g.slices.indexOf(run)}"]`).firstChild));
      if (!says.get(run)) out.push(`“${run.name}” over “${n.name ?? n.title}”`);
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
  spare(r) { const z = document.querySelector('.zoom').getBoundingClientRect(); return (r.right > z.left ? z.top : t.stage().bottom) - r.bottom; },      // px left under it, down to the window's edge, or to the zoom buttons where they lie over the board
  free(card, more) { const r = t.round(card, more), s = t.stage(); return r.left >= s.left && r.right <= s.right && r.top >= t.under() && t.spare(r) >= 0; },      // whether all that is in view, and neither the names nor the zoom buttons lie over it
  async walks(tab) {                                                            // every journey or every spec's story, there and back: [how many steps, what is wrong]
    const s = document.querySelector('#scroll'), wrong = []; let steps = 0;
    document.querySelector(`#list [data-tab=${tab}]`).click();
    for (const at of [...document.querySelectorAll('#list [data-at]')].map(b => b.dataset.at).filter(at => tab !== 'specs' || at.includes('|spec|'))) {
      t.row(at).click(); await t.still();
      const last = t.state().now.shape.steps.length - 1;
      for (const [key, by, end] of [['ArrowRight', 1, last], ['ArrowLeft', -1, 0]]) while (t.state().now.i !== end) {
        const { now, m } = t.state(), next = now.shape.steps[now.i + by], was = next.region === m.region && t.free(next.dom, 2), [x, y] = [s.scrollLeft, s.scrollTop];
        document.body.dispatchEvent(new KeyboardEvent('keydown', { key, bubbles: true, cancelable: true })); s.dispatchEvent(new Event('scroll')); steps++;
        const why = t.nameless().slice(0, 1).map(n => `the name is missing: ${n}`);
        if (document.querySelector('.card.cur') !== next.dom) why.push('another card is marked');
        if (!t.free(next.dom)) why.push('it is out of view, or something lies over it');
        if (was && (s.scrollLeft !== x || s.scrollTop !== y)) why.push(`the board moved by ${s.scrollLeft - x}, ${s.scrollTop - y}, though it was in view`);
        if (s.scrollTop && s.scrollTop !== y && t.spare(t.round(next.dom)) > Math.min(12, s.scrollTop - 2)) why.push(`the board moved down to ${s.scrollTop}, further than it takes`);      // from its top edge
        if (why.length) wrong.push(`step ${t.state().now.i + 1} of ${at}, “${next.name}”: ${why.join(', ')}`);
      }
    }
    return [steps, wrong];
  },
  row(at) {                                                                     // a row of the Contents. A long list is folded
    const b = document.querySelector(`#list [data-at="${at}"]`); for (let n = 2; !b.offsetHeight && n--;) b.closest('details').querySelector('summary').click();
    return b;
  },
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
      if (e.tagName === 'H3') { out[at = t.text(e)] ??= []; way = flow = ''; } else if (e.tagName === 'H4') { way = t.text(e); flow = ''; } else if (e.matches('.flow')) flow = t.text(e);
      else { const under = [way, flow].filter(Boolean).join(' / '); const small = [...e.querySelectorAll('small')].map(t.text).join(' / '), copy = e.cloneNode(true); copy.querySelectorAll('small').forEach(x => x.remove()); out[at].push({ under, main: t.text(copy), small, leads: e.matches('button') }); }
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
    return rows.filter(r => r.gear !== (r.n.kind === 'processor' && !r.n.ghost) || rows.some(o => o !== r && o.n.name === r.n.name && (!first(r).startsWith(r.n.slice || r.n.chapter) || where(o.n) !== where(r.n) && o.n.region === r.n.region && first(o) === first(r)))).map(r => r.name);
  },
  panels() {                                                                    // what every panel says: { "box Order": its texts, … }, each opened with the click that a reader opens it with; the rows in them that don't look like what they are; and the steps that can't be told apart
    const $ = q => document.querySelector(q), all = q => [...document.querySelectorAll(q)], out = {}, odd = [], twins = [], press = (key, e) => { e.click(); out[key] = t.pieces($('#panel')); odd.push(...t.looks().map(r => `${key}: “${r}”`)); if ($('#panel .step')) twins.push(...t.alike().map(r => `${key}: “${r}”`)); };
    if ($('.land')) {
      $('#board').click(); out['the Landscape'] = t.pieces($('#panel'));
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
    return [out, odd, twins];
  },
  enter(i) {                                                                    // a domain's timeline, at rest: from the Landscape by its box, from another timeline by its name in the header
    if (document.querySelector('.land')) { document.querySelectorAll('.box > button')[land.boxes.findIndex(b => b.i === i)].click(); return document.querySelector('[data-do=open]').click(); }
    const s = document.querySelector('#region'); if (!s) return; s.value = i; s.dispatchEvent(new Event('change', { bubbles: true }));      // a board of one domain is there already
  },
  hits: () => [...document.querySelectorAll('#hits button')].map(b => { const small = b.querySelector('small'), copy = b.cloneNode(true); copy.querySelector('small').remove(); return [t.text(copy), t.text(small)]; }),      // of the search: [the name, what it is and where]
  shown(e) {                                                                    // whether one can read it in the panel without scrolling: under its head, and over the window's edge
    const r = e.getBoundingClientRect(), p = document.querySelector('#panel').getBoundingClientRect(), top = document.querySelector('#panel .head').getBoundingClientRect().bottom; return r.height > 0 && r.top >= top - 1 && r.bottom <= p.bottom + 1;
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
    """The boards, drawn by the page as it is now: the example in one file, one of its domains alone, the shop with its outlines beside it, and the shop as nobody has checked it."""
    d = pathlib.Path(tempfile.mkdtemp())
    atexit.register(shutil.rmtree, d, True)
    run = lambda *args: subprocess.run([sys.executable, *map(str, args)], check=True, stdout=subprocess.DEVNULL)
    for name, domains in (("example", EXAMPLE), ("alone", EXAMPLE[:1])):
        (d / name).mkdir()
        run(ROOT / "reference" / "model.py", "page", d / name / "index.html", *domains)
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


@functools.lru_cache(maxsize=None)
def panels(board):
    """What every panel of a board says, the rows that don't look like what they are, and the steps that can't be told apart."""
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
    """What `model.py show` says of a slice or an event, in the pieces that the panel says it in: {heading: [(the line over the list, what, where)]}. All that the page adds is whether a slice is built, and that a workflow without slices is none."""
    text, late, own, out = M.shown(m, kind, name, models(board)[1]), not_built(m), {sl for _, sl in M.slices_of(m)}, collections.defaultdict(list)
    at = lambda sl: "this slice" if kind == "slice" and sl == name else ("slice " if sl in own else "workflow ") + sl + (f" ({late[sl]})" if sl in late else "")
    pairs = lambda said: [re.fullmatch(r"(.+) \(slice (.+)\)", x).groups() for x in said.split("; ")]
    fields = lambda inner: ", with " + ", ".join(filter(None, map(M.key_of, M.split_fields(inner)))) if inner else ""

    def other(what, said):                                              # "taken by another domain: Courier, with CreateShipmentCommand"
        how, rest = said.split(": ", 1)
        to, *by = M.split_list(rest.replace(", with ", ", "))
        whole = functools.partial(places, board, to, ours=M.ends(m)["names"])
        rows = [("", p) for p in whole(("event",), what)] if how.startswith("taken in") else [(f"{'with ' if how.startswith('taken') else ''}{b}, ", p) for b in by for p in whole(("calls",) if how.startswith("called") else ("command", "view"), b)]
        return how, [(to, a + p) for a, p in rows]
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
    """Along every journey and every spec's story, there and back, the card one is at is in view, under the names. When it was already, the board stays where it is; and it moves down only for what doesn't fit from its top edge."""
    if not browser():
        return
    steps, bad = 0, []
    for size in (*SIZES, (1440, 700)):                                  # and in a low window, where more of a timeline hangs out below
        for board, tab in (("example", "journeys"), ("example", "specs"), ("shop", "journeys")):
            with page(board, size) as p:
                walked, wrong = p.evaluate("tab => t.walks(tab)", tab)
                assert walked, f"no {tab} on the {board}"
                steps, bad = steps + walked, bad + [f"{size[0]} × {size[1]}, {w}" for w in wrong]
    print(f"     ({steps} steps)")
    assert not bad, f"{len(bad)} of {steps}: " + "; ".join(bad[:4])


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
        assert zoom("#out") == 1.125 and zoom(domain="Catalog") == 1.125 and zoom("#fit") < 1 and zoom(domain="Support") == 1.125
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
    m, page_ = M.parse(EXAMPLE[0].read_text(encoding="utf-8")), {n: (ROOT / "reference" / "page" / n).read_text(encoding="utf-8") for n in ("index.html", "page.css", "page.js")}
    m["workflows"][0]["moments"].append({"slice": "Give the money back", "status": "planned"})
    (folder() / "bare").mkdir()
    for name, text in {**page_, "index.html": M.tell(page_["index.html"], M.overview([m], ["order.md"])), "order.md": M.write(m)}.items():
        (folder() / "bare" / name).write_text(text, encoding="utf-8")
    with page("bare") as p:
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
    rows = lambda said, title: [(r["under"], r["main"], r["small"]) for r in said.get(title, []) if r["leads"] or r["small"] or title == "Open"]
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
            got = {title: [(a, b.removeprefix("⚙ ") if a.endswith(" is read by") else b, c) for a, b, c in rows(said, title)] for title in ("Open", "Needs, from other slices", "Used by")}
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


# What a panel says otherwise since 0.52.0, on purpose: (which panels, what it said, what it says now)
REWORDED = (
    (r".*: event-.*", "Goes to", "Taken in by another domain"),                 # as `model.py show` says it
    (r".*: open points", "Crosses the edge of this domain", "Goes out"),        # that is no open point: it stands with what the domain does, by its direction
    (r"(?:box|arrow) .*", r"(\d+ (?:event|call)s?), (\d+ )?planned", r"\1, \2not built yet"),      # what is in progress isn't planned
)


def test_the_panels_show_all_they_showed_before():
    """tests/panels.json has every text of every panel of the example in 0.52.0, and of what the shop's Landscape leads to. Each is still in that panel, as often as it was, or in the words that REWORDED has for it. Of the open points, half
    stands with what the domain does now, beside its timeline at rest. After a release in which panels change on purpose, `python3 tests/test_page.py --record` writes the file anew."""
    if not browser():
        return
    kept, tried, bad = json.loads((ROOT / "tests" / "panels.json").read_text(encoding="utf-8")), 0, []
    for board, then in kept["panels"].items():
        by = {m["region"]: m for m in models(board)[0]}
        trails, stands = {r: M.Trail(m) for r, m in by.items()}, {r: collections.defaultdict(set) for r in by}
        for r, m in by.items():
            for w, sl, _, moments in M.runs_of(m):
                for n in {n for mo in moments for n in M.names_of(mo)}:
                    stands[r][n].add(sl)
        now, *_ = panels(board)
        for panel, texts in then.items():
            region, _, what = panel.partition(": ")
            if panel not in now:
                bad.append(f"{board}, {panel}: there is no such panel any more")
                continue
            says = "\n".join(now[panel] + (now[region] if what == "open points" else []))
            for text, times in collections.Counter(kept["texts"][int(i)] for i in texts.split()).items():
                tried += times
                if says.count(text) >= times or any(re.fullmatch(where, panel) and re.fullmatch(was, text) and re.sub(was, new, text) in says for where, was, new in REWORDED):
                    continue
                if " → " in text and all(part.replace("⚙ ", "") in says for part in text.split(" → ")):      # "Restaurant: Take an order → Order: Accept the order": each slice has its domain before it, and each event stands under its arrow
                    continue
                if what == "open points" and any(sl in says for sl in stands[region].get(text, ())):      # a point names the slice it is about, where it named a card
                    continue
                if what.startswith("field ") and re.match("Worked out, not copied$|from ", text):      # not where one knows what it is copied from
                    el, k = next((el, k) for el, k in trails[region].source if f"{el}.{k}" == what[6:])
                    if any(not x.startswith("worked out from ") for x in trails[region].source[el, k]):
                        continue
                bad.append(f"{board}, {panel}: “{text}” {f'only {says.count(text)} of {times} times' if text in says else 'is gone'}")
    print(f"     ({tried} texts in {sum(map(len, kept['panels'].values()))} panels)")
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
        assert p.evaluate("[...document.querySelectorAll('.box')].filter(b => b.querySelector('em')).map(b => [b.querySelector('button').firstChild.data, [...b.querySelectorAll('em')].map(e => e.innerText)])") == [["Orders", ["! Unchecked", "! Doesn’t add up"]]]
        orders = said("[...document.querySelectorAll('.box > button')].find(b => b.innerText.startsWith('Orders')).click()")
        assert [r["main"].split(":")[0] for r in orders[""]] == ["! Unchecked", "! Doesn’t add up"] and rows(orders, "Open") == [("6 open points", "unchecked, 1 line that doesn’t add up, 1 field with no source, 1 problem, 1 question, 1 assumption", True)], orders
        point = {"Doesn’t add up": ("My orders names “Order conformed”, which nothing earlier records", "See my orders", True), "Fields with no source": ("number on My orders", "Nobody knows yet where it comes from. See my orders", True),
                 "Problems": ("Gap: nobody looks after an order that comes back", "The whole model", False), "Questions": ("What does that cost?", "Wrap it as a gift", True), "Assumptions": ("one basket for each customer", "Place an order · Place order", True)}
        points = said("document.querySelector('[data-do=open]').click(); document.querySelector('#points').click()")
        assert {k: rows(points, k) for k in point} == {k: [v] for k, v in point.items()} and points["line"] == "6 open points, 2 slices not built yet" and points[""][0]["main"].startswith("! Unchecked: "), points
        assert set(points) == {"title", "line", "", *point, "Not built yet", "More"}, "nothing else stands there"
        for title, there in (("Doesn’t add up", "See my orders"), ("Fields with no source", "number"), ("Questions", "Wrap it as a gift"), ("Assumptions", "Place order")):
            assert said("title => [...document.querySelectorAll('#panel h3')].find(h => h.innerText === title).nextElementSibling.querySelector('button').click()".replace("title =>", f"(title => ") + f")({json.dumps(title)})")["title"] == there, title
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
              await list('the Landscape');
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
    The answer starts in view, but for what crosses: that stands under what the domain does."""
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
                        n, ahead, places_ = len(a["items"]), sum(i["planned"] for i in a["items"]), lambda at: ", ".join(dict.fromkeys(sl + {"○ ": " (planned)", "◐ ": " (in progress)", "": ""}[mark] for _, sl, _, mark in at))
                        head = f"{a['from']} → {a['to']}" if a["kind"] == "event" else f"{a['from']} calls {a['to']}"
                        head += f" {n} {a['kind']}{'s' * (n > 1)}" + (f", {'' if ahead == n else f'{ahead} '}not built yet" if ahead else "")
                        want += [(head, ("! " if i["off"] else "") + i["what"], " → ".join(f"{a[k]}: {places_(i[k])}" for k in ("from", "to") if i[k])) for i in a["items"]]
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
                    said, scroll = ask("What is still open?", region, "#points", f"#panel ul:first-of-type li:nth-child({row + 1}) .row")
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
                    bad += [f"“{name}” leads to “{said['title']}”"] * (said["title"] != name) + scroll("Needs, from other slices", "Used by")

            said, scroll = ask("What is still open?", "the whole board", "#points")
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
