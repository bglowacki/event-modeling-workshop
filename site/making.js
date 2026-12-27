/* How a model is made, at the top of the page: a talk on one side, the board on the other. What somebody says lifts off, turns over and lands on the board as a note.
   The board stays where it is and can always be seen as a whole. Its notes are those of permits.md, put into the page by scripts/start_page.py, and each says in which step it comes (data-from).
   Scrolling leads from step to step. Within a step time runs by itself, so nobody misses anything by scrolling fast. Whoever asks for less motion gets the same steps without the flying. */
const Making = (() => {
  const { $, $$, clamp, still, OUT, make, wires, pairs, tipped, trace } = Notes, root = document.documentElement, box = $('#make'), stage = $('.stage'), board = $('.board');
  const texts = $$('.stage [data-stop]'), STEPS = texts.map(e => e.dataset.stop), LAST = STEPS.length - 1;      // hold, say, the seven steps, check, done
  const parts = $$('[data-from]', board), notes = $$('.n[id], .rule', board), links = pairs(board), ticks = $$('.ticks a'), TALL = matchMedia('(max-width:999px),(max-width:1099px) and (max-aspect-ratio:9/10)'), LOW = matchMedia('(max-height:479px),(min-width:600px) and (max-height:559px),(min-width:600px) and (max-width:1199px) and (max-height:599px)');      // upright windows: the board above, the talk below it. Too low for both, as a phone on its side: all of it below one another, as without a script
  const sky = make('div', 'sky'); sky.setAttribute('aria-hidden', 'true'); stage.append(sky); root.classList.toggle('moves', !LOW.matches);
  const rests = STEPS.map((_, k) => { const s = make('i', 'rest'); s.style.setProperty('--k', k); box.append(s); return s; });      // where a flick comes to rest: one step further, not three
  const FORM = $('#b-parking-permit'), LIST = $('#b-open-requests'), away = $('.whose', board).parentNode, car = e => $('[data-f=car]', e), THROUGH = [FORM, ...['#b-request-permit', '#b-permit-requested', '#b-open-requests-list'].map(q => $(q)), LIST];
  const HEAP = { wide: [[.27, .34, -7], [.69, .27, 5], [.35, .68, 4], [.75, .63, -5]], tall: [[.29, .25, -6], [.7, .41, 5], [.31, .6, 4], [.7, .79, -5]] };      // where the first notes lie about: x and y on the board, and how they are turned

  const READ = 45, FLY = 1700, REST = 1800;      // the pace: how long a letter takes to read, a word to become a note, and a finished step to be looked at (in ms)
  for (const e of THROUGH) e.classList.add('on-way');

  /* ---- what the board looks like in a step ---- */
  let now = -1, off = new Map(), run = [], busy = 0;
  const level = k => k - 1, whole = k => k === 0 || level(k) >= 7, there = (e, k) => whole(k) || +e.dataset.from <= level(k);
  /* How far a note is from its place: at first they lie about, and what comes from elsewhere stands with the others until it's clear whose it is. */
  function offset(e, k) {
    const l = level(k), tall = TALL.matches; if (whole(k) || !e.matches('.event')) return null;
    if (l === 1) { const [x, y, r] = HEAP[tall ? 'tall' : 'wide'][notes.filter(n => n.matches('.event')).indexOf(e)]; return [board.clientWidth * x - e.offsetLeft - e.offsetWidth / 2, board.clientHeight * y - e.offsetTop - e.offsetHeight / 2, r, tall ? 1.3 : 1.6]; }
    if (e === away && l < 6 && !tall) return [0, $('#b-permit-requested').offsetTop - e.offsetTop, 0, 1]; return null;
  }
  const css = o => o ? `translate(${o[0].toFixed(1)}px,${o[1].toFixed(1)}px) rotate(${o[2]}deg) scale(${o[3]})` : 'none';
  const drawn = k => links.filter(p => p.every(e => there(e, k)) && (whole(k) || level(k) >= 4)), moved = () => Object.fromEntries([...off].filter(([, o]) => o).map(([e, o]) => [e.id, o]));
  const rewire = (k, extra) => wires(board, drawn(k), { moved: { ...moved(), ...extra }, turned: TALL.matches });
  function set(k) {
    for (const e of parts) e.classList.toggle('there', there(e, k)); stage.dataset.step = STEPS[k]; stage.classList.toggle('nocar', level(k) >= 3 && level(k) < 8); stage.classList.toggle('mine', k > 0 && level(k) < 6);
    off = new Map(notes.map(e => [e, offset(e, k)])); for (const [e, o] of off) e.style.transform = o ? css(o) : '';
    texts.forEach((e, i) => e.classList.toggle('on', i === k)); ticks.forEach((e, i) => { e.classList.toggle('done', i + 2 < k); if (i + 2 === k) e.setAttribute('aria-current', 'step'); else e.removeAttribute('aria-current'); });
    const lines = rewire(k), pair = drawn(k); lines.forEach((p, i) => p.classList.toggle('on-way', pair[i].every(e => THROUGH.includes(e)))); return lines;
  }

  /* ---- how a step goes: everything is on its way to where it stands already, so it can be left at any moment ---- */
  const go = (e, frames, o) => { const a = e.animate(frames, { fill: 'backwards', easing: OUT, ...o }); run.push(a); return a; }, gone = (a, e) => a.finished.then(() => e.remove(), () => 0);
  function clear() { run.splice(0).forEach(a => a.cancel()); sky.replaceChildren(); }
  const spot = e => { let x = 0, y = 0; for (let n = e; n && n !== stage; n = n.offsetParent) { x += n.offsetLeft; y += n.offsetTop; } const o = off.get(e) || [0, 0]; return { x: x + e.offsetWidth / 2 + o[0], y: y + e.offsetHeight / 2 + o[1], w: e.offsetWidth, h: e.offsetHeight }; };      // its place on the stage, whatever moves just now
  const face = e => { const s = getComputedStyle(e); return `${s.fontWeight} ${s.fontSize}/${s.lineHeight} ${s.fontFamily}`; };
  const word = e => { const s = stage.getBoundingClientRect(), r = e.getBoundingClientRect(); return { x: r.left - s.left + r.width / 2, y: r.top - s.top + r.height / 2, w: r.width, h: r.height, font: face(e), size: parseFloat(getComputedStyle(e).fontSize) }; };
  const wait = (e, t) => go(e, [{ opacity: 0 }, { opacity: 0 }], { duration: Math.max(1, t), easing: 'linear' }), light = (m, t) => go(m, [{ background: 'transparent', color: 'inherit' }, {}], { duration: 220, delay: t, easing: 'linear' });

  /* A word becomes a note: it lifts off as a card, turns over on the way, and lies down as the note. */
  function fly(from, e, t, m) {
    const to = spot(e), o = off.get(e) || [0, 0, 0, 1], f = make('div', 'lift'), front = make('div', `face front ${m.className}`, m.textContent), back = make('div', 'face back'), twin = e.cloneNode(true); [...twin.children].filter((_, i) => !e.children[i].offsetWidth).forEach(c => c.remove()); twin.removeAttribute('id'); twin.removeAttribute('style'); back.append(twin); f.append(front, back);
    front.style.cssText = `font:${from.font};width:${from.w + 2}px;height:${from.h + 2}px;${from.h < from.size * 2 ? 'white-space:nowrap' : ''}`; Object.assign(f.style, { left: `${to.x - to.w / 2}px`, top: `${to.y - to.h / 2}px`, width: `${to.w}px`, height: `${to.h}px`, fontSize: getComputedStyle(e).fontSize }); sky.append(f);
    const dx = from.x - to.x, dy = from.y - to.y, end = `rotate(${o[2]}deg) scale(${o[3]})`, rise = Math.min(96, 34 + Math.hypot(dx, dy) * .1);
    gone(go(f, [{ transform: `translate(${dx}px,${dy}px)`, easing: OUT }, { offset: .22, transform: `translate(${dx}px,${dy - 12}px) scale(1.2)`, easing: 'cubic-bezier(.5,0,.75,.7)' }, { offset: .6, transform: `translate(${dx * .46}px,${dy * .46 - rise}px) rotate(${dx < 0 ? 4 : -4}deg) scale(${Math.max(1.22, o[3])}) rotateY(90deg)`, easing: 'cubic-bezier(.25,.4,.35,1)' }, { offset: .96, transform: `translateY(-4px) ${end} scale(1.06) rotateY(180deg)` }, { transform: `${end} rotateY(180deg)` }], { duration: FLY, delay: t, easing: 'linear', fill: 'both' }), f);
    [[front, 1, 0], [back, 0, 1]].forEach(([side, a, b]) => go(side, [{ opacity: 0 }, { opacity: a, offset: .001 }, { opacity: a, offset: .6 }, { opacity: b, offset: .6 }, { opacity: b }], { duration: FLY, delay: t, easing: 'linear', fill: 'both' }));      // which side one sees
    wait(e, t + FLY - 10); const b = o === off.get(e) ? css(o) : ''; go(e, [{ transform: `${b} scale(1.05)` }, { transform: `${b} scale(.98)` }, { transform: b || 'none' }], { duration: 340, delay: t + FLY - 10, easing: 'ease-out', fill: 'none' }); return t + FLY;
  }
  /* The title is written with the words themselves, and so is whose an event is. */
  function write(from, e, t) {
    const to = spot(e), f = make('div', `words ${e.className}`, e.textContent), k = from.size / parseFloat(getComputedStyle(e).fontSize); Object.assign(f.style, { left: `${to.x - to.w / 2}px`, top: `${to.y - to.h / 2}px`, font: face(e), transformOrigin: '0 50%' }); sky.append(f);
    const x = from.x - from.w / 2 - to.x + to.w / 2, y = from.y - to.y; gone(go(f, [{ opacity: 0, transform: `translate(${x}px,${y}px) scale(${k})` }, { opacity: 1, offset: .15 }, { opacity: 1, transform: 'none' }], { duration: 1400, delay: t, easing: 'cubic-bezier(.5,0,.2,1)' }), f); wait(e, t + 1390); return t + 1400;
  }
  const slide = (e, t) => { const a = spot(LIST), b = spot(e); go(e, [{ opacity: 0, transform: `translate(${a.x - b.x}px,${a.y - b.y}px)` }, { opacity: 1, offset: .2 }, { opacity: 1, transform: 'none' }], { duration: 950, delay: t, easing: 'cubic-bezier(.4,0,.2,1)' }); return t + 950; };      // the same list once more, with the button that is pressed now
  /* Notes go from where they were to where they belong, and take their arrows along. */
  function settle(k, before, t) {
    const list = notes.filter(e => css(before.get(e)) !== css(off.get(e))), T = 1150, NEXT = 420; list.forEach((e, i) => { const o = before.get(e) || [0, 0, 0, 1], p = off.get(e) || [0, 0, 0, 1]; go(e, [{ transform: css(o) }, { transform: css([(o[0] + p[0]) / 2, (o[1] + p[1]) / 2 - 30, o[2] / 2, Math.max(o[3], p[3]) * 1.05]), offset: .5 }, { transform: css(p) }], { duration: T, delay: t + i * NEXT, easing: 'ease-in-out' }); });
    if (level(k) > 4 && list.length) { const [e] = list, o = before.get(e) || [0, 0], p = off.get(e) || [0, 0], t0 = performance.now() + t; let id; const follow = n => { const q = clamp((n - t0) / T), s = q < .5 ? 2 * q * q : 1 - 2 * (1 - q) ** 2; tipped(rewire(k, { [e.id]: [o[0] + (p[0] - o[0]) * s, o[1] + (p[1] - o[1]) * s] })); if (q < 1) id = requestAnimationFrame(follow); }; id = requestAnimationFrame(follow); run.push({ cancel: () => cancelAnimationFrame(id) }); }
    return list.length ? t + T + (list.length - 1) * NEXT : t;
  }
  /* Where something on a screen comes from: it's put on the form, and goes all the way to where somebody reads it. */
  function drive(from, t) {
    const chip = make('i', 'run', 'car'), way = THROUGH.map(spot), T = 6000, n = way.length - 1, on = i => i / n * .92, at = q => `translate(${q.x}px,${q.y}px) translate(-50%,-50%)`, form = spot(car(FORM)), start = t + 1200, end = start + T, all = end + 1800; chip.style.cssText = 'left:0;top:0'; sky.append(chip);
    const paint = c => ({ background: c, color: '#fff', boxShadow: `0 0 0 .3em ${c}` }), bad = paint('#c2121a'), good = paint('#237a39'), l = car(LIST); go(l, [{ ...bad, offset: 0 }, { ...bad, offset: (end - 1) / all }, { ...good, offset: end / all }, { ...good, offset: .94 }, { background: 'transparent', color: '#15171a', boxShadow: '0 0 0 .28em transparent', offset: 1 }], { duration: all, easing: 'linear' });
    for (const n of [900, 1800]) go(l, [{ transform: 'none' }, { transform: 'scale(1.55)', transformOrigin: '0 50%', offset: .4 }, { transform: 'none' }], { duration: 800, delay: n, fill: 'none', easing: 'ease-in-out' });
    go(chip, [{ opacity: 0, transform: at(from) }, { opacity: 1, offset: .12, transform: `${at(from)} scale(1.15)` }, { opacity: 1, transform: at(form) }], { duration: 1200, delay: t, easing: 'cubic-bezier(.5,0,.3,1)' }); wait(car(FORM), start);
    gone(go(chip, way.flatMap((q, i) => [{ transform: at(i ? q : form), offset: on(i) }, { transform: at(i ? q : form), offset: Math.min(1, on(i) + .08) }]), { duration: T, delay: start, easing: 'ease-in-out', fill: 'none' }), chip);
    THROUGH.forEach((e, i) => go(e, [{ transform: 'none' }, { transform: 'scale(1.09)', offset: .35 }, { transform: 'none' }], { duration: 700, delay: start + on(i) * T - 40, fill: 'none', easing: 'ease-out' })); return end;
  }
  /* The finished board makes room for a new one. */
  function lift_off(seen) { seen.filter(e => !e.matches('.title')).forEach((e, i) => { const flat = e.matches('.lane, .time'); go(e, flat ? [{ visibility: 'visible', opacity: 1 }, { visibility: 'visible', opacity: 0 }] : [{ visibility: 'visible', opacity: 1, transform: 'none' }, { visibility: 'visible', opacity: 1, offset: .5 }, { visibility: 'visible', opacity: 0, transform: `translate(${60 + i * 53 % 160}px,${-240 - i * 71 % 200}px) rotate(${(i * 37 % 17 - 8) * 4}deg) scale(1.2)` }], { duration: flat ? 600 : 1000, delay: i * 29 % 400, easing: 'cubic-bezier(.5,0,.9,.6)', fill: 'none' }); }); }
  /* And on the first screen it lands there, note by note. */
  function arrive() {
    if (still()) return; const c = e => +getComputedStyle(e).getPropertyValue('--c') || 7; notes.forEach((e, i) => go(e, [{ opacity: 0, transform: `translate(-26px,-74px) rotate(${i % 2 ? 7 : -7}deg) scale(1.5)` }, { opacity: 1, offset: .35 }, { opacity: 1 }], { duration: 760, delay: 150 + c(e) * 110 + i % 3 * 45, easing: 'cubic-bezier(.3,.9,.4,1)' }));
    $$('svg.wires g path', board).forEach((p, i) => run.push(trace(p, 780 + i * 80)));
  }

  function enter(k, was) {
    const before = new Map(notes.map(e => [e, offset(e, k - 1)])), seen = new Set(parts.filter(e => there(e, k - 1))); clear(); const lines = set(k); tipped(lines);      // as if one came from the step before, whatever one has jumped over
    const text = texts[k], said = $$(`.by-${box.dataset.way} > *`, text), letters = s => s.replace(/\s+/g, ' ').length; busy = READ * letters(said.map(e => e.textContent).join(' ')) + 1000; if (still()) return;
    const from = new Map($$('mark', text).map(m => [m, word(m)])), landed = new Map();
    [...text.children].filter(e => !e.matches('.way')).forEach((e, i) => go(e, [{ opacity: 0, transform: 'translateY(14px)' }, { opacity: 1, transform: 'none' }], { duration: 600, delay: i * 120 })); if (was > k) return;      // whoever goes back has seen it
    for (const e of parts) if (!seen.has(e) && e.matches('.lane, .time')) go(e, [{ clipPath: 'inset(-9px 100% -9px 0)' }, { clipPath: 'inset(-9px -9px -9px 0)' }], { duration: 1000, delay: 300, easing: 'ease-in-out' });
    if (k === 1 && was === 0) lift_off([...seen]);
    // The talk, line by line, at the pace at which one reads (and skims, where it's code). A marked word goes to the board when one has come to it, and the next only when that note is nearly down.
    let t = k === 1 ? 1300 : 600;
    for (const line of said) {
      go(line, [{ opacity: 0, transform: 'translateY(16px) scale(.97)' }, { opacity: 1, transform: 'none' }], { duration: 600, delay: t }); t += 250; let read = 0, down = 0; const pace = READ * (line.matches('.code') ? .6 : 1), here = document.createRange(); here.setStart(line, 0);
      for (const m of $$('mark', line)) {
        const [first, ...others] = m.dataset.to.split(' ').map(id => document.getElementById(id)); here.setEndAfter(m); const end = letters(here.toString()); t = Math.max(t + (end - read) * pace, down - FLY * .3); read = end; light(m, t); t += 300;
        if (m.matches('.title')) t = write(from.get(m), first, t); else if (m.matches('.car')) t = drive(from.get(m), t);
        else if (seen.has(first)) t = TALL.matches ? write(from.get(m), $('.whose', first), t) : settle(k, before, t); else { landed.set(first, down = fly(from.get(m), first, t, m)); for (const e of others) landed.set(e, down = slide(e, t + FLY * .6)); t += 400; }
      } t = Math.max(t + (letters(line.textContent) - read) * pace, down) + 250;
    }
    if (STEPS[k] === 'plot') t = settle(k, before, t);
    drawn(k).forEach((p, i) => { const at = Math.max(...p.map(e => landed.get(e) || 0)); if (at) run.push(trace(lines[i], at + 120, 700)); });      // an arrow comes once both of its notes are there
    if (k === LAST) notes.forEach(e => go(e, [{ transform: 'none' }, { transform: 'translateY(-10px)' }, { transform: 'none' }], { duration: 640, delay: 400 + (+getComputedStyle(e).getPropertyValue('--c') || 7) * 130, easing: 'ease-in-out' }));
    busy = Math.max(t, ...landed.values()) + (landed.size && drawn(k).length ? 820 : 0);
  }

  /* ---- from step to step ---- */
  const top = () => box.getBoundingClientRect().top + scrollY - (parseFloat(getComputedStyle(stage).top) || 0), place = k => top() + rests[k].offsetTop, target = () => LOW.matches ? 0 : clamp(Math.round((scrollY - top()) / rests[1].offsetTop), 0, LAST);
  let playing = false, ahead = 0, soon = 0, rolled = -9999; const button = $('#go'), free = ms => { clearTimeout(soon); if (now === LAST) soon = setTimeout(() => root.classList.add('free'), ms); else root.classList.remove('free'); };      // from the last step on one scrolls as anywhere else
  function look() { const k = target(); if (k === now) return; const was = now; now = k; enter(k, was); free(700); clearTimeout(ahead); if (playing) { if (k === LAST) halt(); else ahead = setTimeout(forward, busy + REST); } }
  const roll = (k, behavior) => { rolled = performance.now(); scrollTo({ top: place(k), behavior }); };
  function forward() { roll(Math.min(now + 1, LAST), still() ? 'instant' : 'smooth'); }
  function halt() { playing = false; clearTimeout(ahead); button.setAttribute('aria-pressed', 'false'); }
  function start() { playing = true; button.setAttribute('aria-pressed', 'true'); if (now === LAST) roll(1, 'instant'); else forward(); }
  $('#play').addEventListener('click', start); button.addEventListener('click', () => playing ? halt() : start()); $('#next').addEventListener('click', () => { halt(); if (now === LAST) $('#say').scrollIntoView({ behavior: still() ? 'instant' : 'smooth' }); else forward(); });
  for (const k of ['wheel', 'touchmove']) addEventListener(k, () => playing && halt(), { passive: true }); addEventListener('keydown', e => { if (playing && !/^(Tab|Shift|Enter| )$/.test(e.key)) halt(); });
  const to = (hash, behavior) => { const k = STEPS.indexOf(/^#step-(\w+)$/.exec(hash)?.[1]); if (k < 0 || LOW.matches) return false; halt(); roll(k, behavior); return true; };      // a link to a step leads there
  document.addEventListener('click', e => {
    const a = e.target.closest?.('a[href^="#"]'); if (!a) return; if (to(a.hash, still() ? 'instant' : 'smooth')) { e.preventDefault(); return; } halt(); root.classList.add('free');
    if (performance.now() - rolled < 1200) for (const ms of [50, 250]) setTimeout(() => $(a.hash)?.scrollIntoView({ behavior: 'instant' }), ms);      // a link elsewhere isn't held up by a scrolling that still goes on
  });
  for (const b of $$('.switch button')) b.addEventListener('click', () => { box.dataset.way = b.dataset.way; for (const o of $$('.switch button')) o.setAttribute('aria-pressed', o === b); if (now > 0) enter(now, now - 1); });      // the two ways to begin: a talk, or what Claude finds in the code
  stage.addEventListener('focusin', e => { const k = texts.indexOf(e.target.closest('[data-stop]')); if (k >= 0 && k !== now) { halt(); roll(k, 'instant'); } });      // whoever walks through it with the keyboard is taken along
  addEventListener('scroll', look, { passive: true }); addEventListener('pointermove', e => { if (e.pointerType === 'mouse' && now === 0 && !still()) { stage.style.setProperty('--mx', (e.clientX / innerWidth - .5).toFixed(3)); stage.style.setProperty('--my', (e.clientY / innerHeight - .5).toFixed(3)); } }, { passive: true });

  document.fonts.ready.then(() => {
    let w = 0, h = 0; const fit = () => { root.classList.toggle('moves', !LOW.matches); if (stage.offsetWidth === w && stage.offsetHeight === h) return; const first = !w; [w, h] = [stage.offsetWidth, stage.offsetHeight]; clear(); now = target(); tipped(set(now)); free(0); if (first && now === 0 && !LOW.matches) arrive(); }; fit(); new ResizeObserver(fit).observe(stage); LOW.addEventListener('change', fit);
    if (performance.getEntriesByType('navigation')[0]?.type === 'navigate') { const come = () => to(location.hash, 'instant'); come(); if (document.readyState !== 'complete') addEventListener('load', () => requestAnimationFrame(() => requestAnimationFrame(come)), { once: true }); }      // when all is loaded, the browser goes to the address once more, by its own lights
    root.classList.add('ready');
  });
  return { STEPS, place, enter, halt, get at() { return now; }, get busy() { return busy; }, links: k => drawn(k).map(p => p.map(e => e.id)) };
})();
