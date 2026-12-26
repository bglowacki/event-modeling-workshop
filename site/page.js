/* Below the making: five sentences with what comes of them, a text that draws itself, and the visit as a board of its own.
   Without this file all of it is there too, only still. It keeps nothing but the visit, in this browser and until the tab is closed, and asks no other host for anything. */
(() => {
  const { $, $$, clamp, still, SPRING, OUT, make, wires, pairs, tipped, pop, say, trace } = Notes, root = document.documentElement;
  const later = new Map(), after = (scene, ms, fn) => { const t = setTimeout(fn, ms); later.get(scene).push(t); };

  /* ---- the five scenes: what stands in the page is how each ends ---- */
  const SCENES = {
    edit(s) { [['#e-scr', 100], ['#e-cmd', 380], ['#e-evt', 660], ['.r1', 1250], ['.r2', 1480], ['.q1', 2050], ['.q2', 2300]].forEach(([q, t], i) => pop($(q, s), t, i % 2 ? 5 : -5)); wires(s, pairs(s)).forEach((p, i) => trace(p, 760 + i * 280)); },
    pull(s) { s.classList.remove('refused'); s.give?.(); tipped(wires(s, pairs(s))); after(s, 700, () => s.tug()); },
    smell(s) { const lens = $('.lens', s), stops = [...'abcdef'].map(c => $(`#m-${c}`, s)), at = e => `translate(${e.offsetLeft + e.offsetWidth / 2}px,${e.offsetTop + e.offsetHeight / 2}px)`; tipped(wires(s, pairs(s)));
      lens.animate([{ opacity: 0, transform: `${at(stops[0])} translate(-60px,-90px)` }, ...stops.flatMap(e => [{ opacity: 1, transform: at(e) }, { opacity: 1, transform: at(e) }]), { opacity: 0, transform: `${at(stops[5])} scale(1.5)` }], { duration: 4600, easing: 'ease-in-out' });
      stops.forEach((e, i) => e.animate([{ transform: 'none' }, { transform: 'scale(1.11)', offset: .5 }, { transform: 'none' }], { duration: 680, delay: 240 + i * 700 })); pop($('.problem', s), 4400, 7); },
    drift(s) { $$('del, ins', s).forEach((e, i) => say(e, 200 + i * 260)); $$('.found', s).forEach((e, i) => pop(e, 1200 + i * 420, i ? 3 : -3)); },
    build(s) { const t = $('pre', s), n = t.textContent.split('\n').length; t.animate([{ clipPath: 'inset(0 0 100% 0)' }, { clipPath: 'inset(0 0 0 0)' }], { duration: n * 62, easing: `steps(${n})` }); },
  };
  function play(scene) {
    (later.get(scene) || []).forEach(clearTimeout); later.set(scene, []); for (const a of scene.getAnimations({ subtree: true })) a.cancel();
    const name = scene.classList[1].slice(2); if (still()) { tipped(wires(scene, pairs(scene))); scene.classList.add('refused'); return; } SCENES[name]?.(scene);
  }

  /* A note that others need: it can be pulled, but it goes back. The arrows are rubber bands. */
  { const s = $('.s-pull'), note = $('.event', s); let x = 0, y = 0, vx = 0, vy = 0, hand = null, run = 0, before = 0;
    const set = () => { note.style.transform = x || y ? `translate(${x}px,${y}px) rotate(${clamp(x * .06, -12, 12)}deg)` : ''; tipped(wires(s, pairs(s), x || y ? { moved: { [note.id]: [x, y] }, loose: true } : {})); };
    const refused = () => { if (s.classList.contains('refused')) $('.no', s).animate([{ transform: 'translateX(-9px)' }, { transform: 'translateX(8px)' }, { transform: 'translateX(-5px)' }, { transform: 'none' }], 320); s.classList.add('refused'); };
    const back = t => { const d = Math.min(.03, (t - before) / 1000 || .016); before = t; for (let i = 0; i < 3; i++) { vx += (-330 * x - 11 * vx) * d / 3; vy += (-330 * y - 11 * vy) * d / 3; x += vx * d / 3; y += vy * d / 3; } if (Math.hypot(x, y) < .4 && Math.hypot(vx, vy) < 6) { x = y = vx = vy = 0; run = 0; set(); return; } set(); run = requestAnimationFrame(back); };
    const let_go = () => { hand = null; note.classList.remove('held'); if (Math.hypot(x, y) > 46) { refused(); happened('NotePulled'); } if (still()) { x = y = 0; set(); return; } before = performance.now(); cancelAnimationFrame(run); run = requestAnimationFrame(back); };
    s.give = () => { cancelAnimationFrame(run); run = 0; hand = null; x = y = vx = vy = 0; note.classList.remove('held'); set(); };
    s.tug = () => { if (hand) return; if (still()) { refused(); return; } cancelAnimationFrame(run); const t0 = performance.now(), far = Math.min(150, s.clientHeight * .24); note.classList.add('held'); hand = 'self'; const on = t => { if (hand !== 'self') return; const p = clamp((t - t0) / 900), e = 1 - (1 - p) ** 3; x = far * .5 * e + (p > .6 ? Math.sin(t / 17) * 2.2 : 0); y = far * e; set(); if (p < 1) run = requestAnimationFrame(on); else { hand = null; note.classList.remove('held'); refused(); before = t; run = requestAnimationFrame(back); } }; run = requestAnimationFrame(on); };
    note.addEventListener('pointerdown', e => { if (e.button) return; cancelAnimationFrame(run); (later.get(s) || []).forEach(clearTimeout); hand = [e.clientX - x, e.clientY - y]; note.setPointerCapture(e.pointerId); note.classList.add('held'); e.preventDefault(); });
    note.addEventListener('pointermove', e => { if (!Array.isArray(hand)) return; const X = e.clientX - hand[0], Y = e.clientY - hand[1], d = Math.hypot(X, Y), most = 240, k = d ? most * (1 - Math.exp(-d / most)) / d : 1; x = X * k; y = Y * k; set(); });      // the further, the harder
    for (const k of ['pointerup', 'pointercancel']) note.addEventListener(k, () => Array.isArray(hand) && let_go()); $('.tug', s).addEventListener('click', () => { s.tug(); happened('NotePulled'); });
  }

  const says = $$('.say'), wide = matchMedia('(min-width: 1000px)'); let begun = false;
  for (const one of says) $('button', one).addEventListener('click', () => {
    const b = $('h3 button', one), y = b.getBoundingClientRect().top, was = one.classList.contains('on') && !wide.matches && begun;
    for (const o of says) { const on = o === one && !was; o.classList.toggle('on', on); $('h3 button', o).setAttribute('aria-expanded', on); }
    if (!wide.matches) scrollBy({ top: b.getBoundingClientRect().top - y, behavior: 'instant' }); begun = true; if (!was) { play($('.scene', one)); happened('SentenceTried'); }
  });
  const first = new IntersectionObserver(list => { for (const e of list) if (e.isIntersecting) { first.unobserve(e.target); if (e.target.closest('.on')) play(e.target); } }, { threshold: .45 }); $$('.says .scene').forEach(s => first.observe(s));
  /* What has changed: for each find one says whether the model or the code gives way. */
  for (const f of $$('.found')) { const two = $$('button', f); two.forEach(b => b.addEventListener('click', () => { for (const o of two) o.setAttribute('aria-pressed', o === b && b.getAttribute('aria-pressed') !== 'true'); })); }

  /* ---- the text that draws itself: a small part of what the plugin's own script reads (reference/OUTLINE.md) ---- */
  const text = $('#text'), pic = $('.pic'), BEGIN = text.value, notes = new Map(); let column = 0, before = 0;
  function read(t) {
    const steps = []; let step = null, part = null, m; const plain = s => s.replace(/\s*\{.*$/, '').replace(/\s*\([^)]*\)$/, '').trim();
    for (const line of t.split('\n')) {
      if ((m = line.match(/^###\s+(.+?)(?:\s+\[([^\]]*)\])?\s*$/))) { steps.push(step = { name: m[1], state: m[2] || 'planned', parts: [] }); part = null; }
      else if (step && (m = line.match(/^-\s+(command|view|event)\s+(\S.*)$/))) step.parts.push(part = { kind: m[1], name: plain(m[2]), on: [] });
      else if (part && (m = line.match(/^\s+-\s+(screen|processor|event|from)\s+(\S.*)$/))) { const n = m[2], who = n.match(/^(.+?)\s*\(([^)]*)\)/), does = [...n.matchAll(/\[([^\]]+)\]/g)].map(d => d[1]); part.on.push({ kind: m[1], name: plain(who ? who[1] : n.replace(/\s*[[:].*$/, '')), does }); }
    }
    return steps;
  }
  function draw(t) {
    const steps = read(t), want = [], links = [], stored = new Map(); let c = 0; const put = (id, kind, row, col, name, more = {}) => { want.push({ id: `${id}`, kind, row, col, name, ...more }); return `${id}`; };
    for (const s of steps) { const from = c; for (const p of s.parts.length ? s.parts : [{ kind: '', on: [] }]) { c++; const me = p.kind === 'event' ? put(`event ${p.name}`, 'event', 4, c, p.name) : p.kind ? put(`${p.kind} ${p.name} ${s.name}`, p.kind, 3, c, p.name) : null; if (p.kind === 'event') stored.set(p.name, me);
        for (const o of p.on) { if (o.kind === 'screen' || o.kind === 'processor') { const it = put(`${o.kind} ${o.name} ${s.name}`, 'screen', 2, c, (o.kind === 'processor' ? '⚙ ' : '') + o.name, { does: o.does }); links.push(p.kind === 'view' ? [me, it] : [it, me]); } else if (o.kind === 'event') { const it = put(`event ${o.name}`, 'event', 4, c, o.name); stored.set(o.name, it); links.push([me, it]); } else p.from = [...(p.from || []), o.name]; } p.me = me; }
      want.push({ id: `step ${s.name} ${from}`, kind: 'step', row: 1, col: from + 1, span: Math.max(1, c - from), name: s.name, state: s.state }); }
    const bad = new Map(); for (const s of steps) for (const p of s.parts) { for (const f of p.from || []) stored.has(f) ? links.push([stored.get(f), p.me]) : bad.set(p.me, 'no source'); if (p.kind === 'command' && !p.on.some(o => o.kind === 'event')) bad.set(p.me, 'no event'); }
    // what was there moves to its new place, what is new comes, what is gone goes
    const seen = new Set(), was = new Map([...notes].map(([k, e]) => [k, e.getBoundingClientRect()])); column = Math.max(1, c); pic.style.setProperty('--cols', column); pic.style.setProperty('--fit', Math.min(1, pic.clientWidth / (column * 188 + 20)));
    for (const w of want) { if (seen.has(w.id)) continue; seen.add(w.id); let e = notes.get(w.id); const fresh = !e; if (fresh) { e = make('div'); notes.set(w.id, e); pic.append(e); } e.className = w.kind === 'step' ? 'step' : `n ${w.kind}${bad.has(w.id) ? ' lost' : ''}`; e.style.gridArea = `${w.row} / ${w.col} / auto / span ${w.span || 1}`; e.replaceChildren(w.name.replace(/([a-z])([A-Z])/g, '$1\u200b$2')); for (const d of w.does || []) e.append(make('em', '', d)); if (w.state && w.state !== 'done') e.append(make('small', '', w.state)); if (bad.has(w.id)) e.append(make('b', '', bad.get(w.id)));
      if (fresh && was.size && !still()) pop(e, 40); }
    for (const [k, e] of notes) if (!seen.has(k)) { notes.delete(k); if (still()) e.remove(); else { const o = e.offsetLeft, u = e.offsetTop, ww = e.offsetWidth; Object.assign(e.style, { position: 'absolute', left: `${o}px`, top: `${u}px`, width: `${ww}px`, gridArea: 'auto', margin: 0 }); e.animate([{}, { opacity: 0, transform: 'translateY(46px) rotate(9deg)' }], { duration: 320, easing: 'ease-in' }).finished.then(() => e.remove(), () => e.remove()); } }
    if (!still()) for (const [k, e] of notes) { const a = was.get(k), b = a && e.getBoundingClientRect(); if (a && (Math.abs(a.left - b.left) > 1 || Math.abs(a.top - b.top) > 1)) e.animate([{ transform: `translate(${a.left - b.left}px,${a.top - b.top}px)` }, { transform: 'none' }], { duration: 420, easing: OUT }); }
    tipped(wires(pic, links.map(l => l.map(id => notes.get(id))).filter(l => l[0] && l[1]))); $$('.lane', pic).forEach(e => e.remove()); for (const r of [2, 3, 4]) { const l = make('div', 'lane'); l.style.gridRow = r; pic.append(l); }
    const wide = pic.scrollWidth > pic.clientWidth + 1; pic.toggleAttribute('tabindex', wide); if (wide) pic.setAttribute('tabindex', '0'); if (was.size && c > before) pic.scrollTo({ left: pic.scrollWidth, behavior: still() ? 'instant' : 'smooth' }); before = c;      // on a phone one sees two or three columns of it, and what is new
  }
  const WRITES = { grant: `\n\n### Grant a permit [planned]\n- command Grant permit\n  - screen Open requests (Clerk): [Grant]\n  - event Permit granted`, back: `\n\n### Give a permit back [planned]\n- command Give permit back\n  - screen My permit (Resident): answer [Give it back]\n  - event Permit given back` };
  let hand = 0; const typed = () => { draw(text.value); };
  text.addEventListener('input', () => { clearInterval(hand); typed(); happened('TextChanged'); });
  function write(what) {
    clearInterval(hand); happened('TextChanged');
    if (what === 'over') { text.value = BEGIN; typed(); return; }
    if (what === 'cut') { text.value = text.value.replace(/\n {2}- event Permit requested(?=\n|$)/, ''); typed(); return; }
    const more = WRITES[what]; if (text.value.includes(more.trim())) return; if (still()) { text.value = text.value.trimEnd() + more; typed(); return; }
    let i = 0; text.value = text.value.trimEnd(); hand = setInterval(() => { const n = more[i++]; if (n === undefined) { clearInterval(hand); typed(); return; } text.value += n; text.scrollTop = text.scrollHeight; if (n === '\n') typed(); }, 13);
  }
  $$('[data-write]').forEach(b => b.addEventListener('click', () => write(b.dataset.write)));

  /* ---- what it costs to read: a heap of notes, 500 tokens each ---- */
  for (const dd of $$('.heap dd')) { const n = +dd.dataset.n, h = make('span', 'pile'); h.setAttribute('aria-hidden', 'true'); let s = 7 * n + 3; const some = () => (s = (s * 16807) % 2147483647) / 2147483647;
    for (let i = 0; i < n; i++) { const e = make('i'), many = n > 20; e.style.cssText = many ? `--x:${(some() ** .9 * (some() > .5 ? 1 : -1) * 44).toFixed(1)}%;--y:${(-232 * (i / n) ** .8 * (.35 + .65 * some())).toFixed(0)}px;--r:${(some() * 70 - 35).toFixed(0)}deg;--i:${i}` : `--x:0%;--y:${-i * 21}px;--r:${(some() * 5 - 2.5).toFixed(1)}deg;--i:${i * 3}`; h.append(e); } dd.prepend(h); }
  const fall = new IntersectionObserver(([e]) => { if (e.isIntersecting) { e.target.classList.add('fell'); fall.disconnect(); } }, { threshold: .35 }); fall.observe($('.heap')); if (still()) $('.heap').classList.add('fell');

  /* ---- copying ---- */
  for (const b of $$('.copy')) b.addEventListener('click', async () => {
    const from = document.getElementById(b.dataset.from), t = from.textContent; let ok = true;
    try { await navigator.clipboard.writeText(t); } catch { const r = document.createRange(); r.selectNodeContents(from); const s = getSelection(); s.removeAllRanges(); s.addRange(r); try { ok = document.execCommand('copy'); } catch { ok = false; } if (ok) s.removeAllRanges(); }
    b.textContent = ok ? 'Copied' : 'Selected'; b.classList.add('done'); clearTimeout(b.t); b.t = setTimeout(() => { b.textContent = 'Copy'; b.classList.remove('done'); }, 1800); if (ok) happened(b.dataset.from === 'brief' ? 'BriefCopied' : 'CommandCopied');
  });

  /* ---- the visit, as a board: what one did, and what happened ---- */
  const WHAT = { PageOpened: 'Open the page', MakingWatched: 'Watch one being made', SentenceTried: 'Ask Claude', NotePulled: 'Pull the note off', TextChanged: 'Change the text', BriefCopied: 'Copy the brief', BoardOpened: 'Open the board', ExampleOpened: 'Open the big one', CommandCopied: 'Copy the command' }, REFUSED = { NotePulled: 'refused: others need it' };
  const plainly = name => name.replace(/([a-z])([A-Z])/g, (_, a, b) => `${a} ${b.toLowerCase()}`);
  let past = []; try { past = JSON.parse(sessionStorage.getItem('visit') || '[]').filter(e => WHAT[e[0]]); } catch { past = []; }
  const board = $('.s-visit'), keep = () => { try { sessionStorage.setItem('visit', JSON.stringify(past)); } catch { /* then it lasts as long as the page */ } };
  function tell() {
    const n = past.length;
    for (const e of $$('.n, .then', board)) e.remove(); const list = []; past.forEach(([name], i) => { const a = make('div', 'n command', WHAT[name]), b = REFUSED[name] ? make('div', 'then', REFUSED[name]) : make('div', 'n event', plainly(name)); for (const e of [a, b]) e.style.setProperty('--c', i + 1); a.classList.add('r2'); b.classList.add('r3'); board.append(a, b); list.push([a, b]); });
    const s = make('div', 'n screen r1'), a = make('div', 'n command later r2', 'Add the plugin'), b = make('div', 'n event later r3', 'Plugin added'), go = make('a', '', 'Add to Claude'); go.href = '#add'; s.append('Claude', go); for (const e of [s, a, b]) { e.style.setProperty('--c', n + 1); board.append(e); } list.push([s, a], [a, b]);
    board.style.setProperty('--cols', n + 1); $('.visit').hidden = false; if (board.offsetWidth) tipped(wires(board, list));
  }
  const happened = name => { if (past.some(e => e[0] === name)) return; past.push([name]); keep(); tell(); };      // each thing once, in its order
  $$('[data-event]').forEach(e => e.addEventListener('click', () => happened(e.dataset.event))); happened('PageOpened');

  /* ---- the fields grow out of one another ---- */
  const fields = $$('.field'), make_ = $('#make'); let due = false;
  const grow = () => { due = false; const h = innerHeight; for (const f of fields) { const t = f.getBoundingClientRect().top; f.style.setProperty('--p', still() ? 1 : clamp((h - t) / (h * .74)).toFixed(4)); } const end = make_.getBoundingClientRect().bottom; if (end < h * 1.1 && end > 0 && root.classList.contains('moves')) happened('MakingWatched'); };
  const soon = () => { if (!due) { due = true; requestAnimationFrame(grow); } }; addEventListener('scroll', soon, { passive: true });
  const again = () => { for (const s of $$('.says .scene')) if (s.offsetWidth) tipped(wires(s, pairs(s))); draw(text.value); tell(); soon(); };
  let width = 0; new ResizeObserver(([e]) => { if (Math.abs(e.contentRect.width - width) > 1) { width = e.contentRect.width; again(); } }).observe(document.body); document.fonts.ready.then(again); grow();
  window.Page = { read, draw, play, happened, get past() { return past; } };
})();
