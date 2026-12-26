/* Below the ride: fields that grow out of one another, six sentences with what comes of them, a text that draws itself, and the visit as a board of its own.
   Without this file all of it is there too, only still. It keeps nothing but the visit, in this browser and until the tab is closed, and asks no other host for anything. */
(() => {
  const $ = (s, e = document) => e.querySelector(s), $$ = (s, e = document) => [...e.querySelectorAll(s)], root = document.documentElement;
  const calm = matchMedia('(prefers-reduced-motion: reduce)'), still = () => calm.matches || /[?&]still\b/.test(location.search), clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));
  const SPRING = 'cubic-bezier(.3,1.55,.5,1)', OUT = 'cubic-bezier(.16,1,.3,1)', NS = 'http://www.w3.org/2000/svg';
  const make = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text !== undefined) e.textContent = text; return e; };

  /* ---- arrows between the notes of a scene, as the board draws them: up or down first, then across, with a round corner ---- */
  function route(a, b, slack) {
    if (slack) return `M${a.x},${a.y} L${b.x},${b.y}`;
    const y = Math.min(a.b, b.b) - Math.max(a.t, b.t), right = b.x > a.x ? 1 : -1;
    if (y > 6) { const h = Math.max(a.t, b.t) + y / 2; return `M${right > 0 ? a.r : a.l},${h} H${right > 0 ? b.l - 2 : b.r + 2}`; }      // side by side
    const down = b.y > a.y ? 1 : -1, y0 = down > 0 ? a.b : a.t, y1 = down > 0 ? b.t - 2 : b.b + 2, over = b.l < a.x && a.x < b.r && Math.abs(a.x - b.x) < 60; if (over) return `M${a.x},${y0} V${y1}`;
    const m = (y0 + y1) / 2, r = Math.min(9, Math.abs(b.x - a.x) / 2, Math.abs(y1 - y0) / 2); return `M${a.x},${y0} V${m - down * r} Q${a.x},${m} ${a.x + right * r},${m} H${b.x - right * r} Q${b.x},${m} ${b.x},${m + down * r} V${y1}`;
  }
  let tips = 0;
  function wires(scene, pairs, moved = {}) {
    let svg = $(':scope > svg.wires', scene); if (!svg) { svg = document.createElementNS(NS, 'svg'); svg.setAttribute('class', 'wires'); svg.setAttribute('aria-hidden', 'true'); svg.tip = `tip${++tips}`; svg.innerHTML = `<marker id="${svg.tip}" viewBox="0 0 10 10" refX="8.6" refY="5" markerWidth="13" markerHeight="13" markerUnits="userSpaceOnUse" orient="auto"><path d="M0 .8 9.4 5 0 9.2Z"/></marker><g></g>`; scene.prepend(svg); }
    const at = (e, off = 0) => { const [dx, dy] = moved[e.id] || [0, 0], l = e.offsetLeft + dx, t = e.offsetTop + dy, w = e.offsetWidth, h = e.offsetHeight; return { l, t, r: l + w, b: t + h, x: l + w / 2 + off, y: t + h / 2 }; };
    const g = svg.lastChild; while (g.children.length > pairs.length) g.lastChild.remove(); while (g.children.length < pairs.length) g.append(document.createElementNS(NS, 'path'));
    pairs.forEach(([a, b], i) => { const mates = pairs.filter(p => p[0] === a && Math.sign(p[1].offsetTop - a.offsetTop) === Math.sign(b.offsetTop - a.offsetTop)).sort((p, q) => p[1].offsetLeft - q[1].offsetLeft), off = (mates.findIndex(p => p[1] === b) - (mates.length - 1) / 2) * 26, loose = moved[a.id] || moved[b.id], p = g.children[i];
      p.setAttribute('d', route(at(a, loose ? 0 : off), at(b), loose)); if (loose) p.style.strokeWidth = clamp(3.4 - Math.hypot(...loose) / 90, 1.1, 2.4); else p.style.strokeWidth = ''; });
    return [...g.children];
  }
  const tip = p => p.setAttribute('marker-end', `url(#${p.ownerSVGElement.tip})`);
  const pairs = scene => (scene.dataset.wires || '').split(' ').filter(Boolean).map(w => w.split('>').map(id => document.getElementById(id)));

  /* ---- how things come ---- */
  const later = new Map(), after = (scene, ms, fn) => { const t = setTimeout(fn, ms); later.get(scene).push(t); };
  const pop = (e, delay = 0, turn = -6) => e.animate([{ opacity: 0, transform: `translateY(-30px) rotate(${turn}deg) scale(.72)` }, { opacity: 1, offset: .3 }, { opacity: 1, transform: 'none' }], { duration: 640, delay, easing: SPRING, fill: 'backwards' });
  const say = (e, delay = 0) => e.animate([{ opacity: 0, transform: 'translateY(12px)' }, { opacity: 1, transform: 'none' }], { duration: 420, delay, easing: OUT, fill: 'backwards' });
  function fly(e, from, delay = 0) {
    const a = from.getBoundingClientRect(), b = e.getBoundingClientRect(), dx = a.left + a.width / 2 - b.left - b.width / 2, dy = a.top + a.height / 2 - b.top - b.height / 2, s = Math.min(1, a.width / b.width);
    return e.animate([{ opacity: 0, transform: `translate(${dx}px,${dy}px) scale(${s})` }, { opacity: 1, offset: .08, transform: `translate(${dx}px,${dy}px) scale(${s})` }, { offset: .55, transform: `translate(${dx * .42}px,${dy * .42 - 54}px) rotate(${dx > 0 ? -9 : 9}deg) scale(1.16)`, easing: 'ease-in' }, { offset: .86, transform: 'translateY(5px) scale(.98)' }, { opacity: 1, transform: 'none' }], { duration: 900, delay, easing: 'ease-out', fill: 'backwards' });
  }
  const trace = (p, delay = 0) => { const n = p.getTotalLength(); p.style.strokeDasharray = n; p.removeAttribute('marker-end'); const a = p.animate([{ strokeDashoffset: n }, { strokeDashoffset: 0 }], { duration: 380, delay, easing: 'ease-in-out', fill: 'backwards' }); a.finished.then(() => { p.style.strokeDasharray = ''; tip(p); }, () => 0); };
  const tipped = list => list.forEach(p => { p.style.strokeDasharray = ''; tip(p); });

  /* ---- the six scenes: what stands in the page is how each ends ---- */
  const SCENES = {
    read(s) { const marks = $$('[data-to]', s); marks.forEach((m, i) => { m.animate([{ background: 'transparent', color: 'inherit' }, {}], { duration: 260, delay: 250 + i * 520, fill: 'backwards' }); fly(document.getElementById(m.dataset.to), m, 520 + i * 520); }); wires(s, pairs(s)).forEach((p, i) => trace(p, 1950 + i * 260)); },
    plan(s) { const [a, b, c] = $$('.talk', s), old = $('.old', s), [yes, no] = $$('.n:not(.old)', s); [a, b, c].forEach((e, i) => say(e, [0, 1300, 3000][i])); pop(old, 520);
      old.animate([{ transform: 'none' }, { transform: 'translateX(-7px) rotate(-1.5deg)' }, { transform: 'translateX(7px) rotate(1.5deg)' }, { transform: 'translateX(-4px)' }, { transform: 'none' }], { duration: 420, delay: 1500 });
      old.animate([{ opacity: 1 }, {}], { duration: 300, delay: 3700, fill: 'backwards' }); old.animate([{ transform: 'scaleX(0)' }, { transform: 'none' }], { duration: 300, delay: 1900, easing: 'ease-out', fill: 'backwards', pseudoElement: '::after' }); fly(yes, old, 3700); fly(no, old, 3860); },
    edit(s) { [['#e-scr', 100], ['#e-cmd', 380], ['#e-evt', 660], ['.r1', 1250], ['.r2', 1480], ['.q1', 2050], ['.q2', 2300]].forEach(([q, t], i) => pop($(q, s), t, i % 2 ? 5 : -5)); wires(s, pairs(s)).forEach((p, i) => trace(p, 760 + i * 280)); },
    pull(s) { s.classList.remove('refused'); s.give?.(); tipped(wires(s, pairs(s))); after(s, 700, () => s.tug()); },
    smell(s) { const lens = $('.lens', s), stops = ['#m-evt', '#m-list', '#m-do', '#m-cmd', '#m-col'].map(q => $(q, s)), at = e => `translate(${e.offsetLeft + e.offsetWidth / 2}px,${e.offsetTop + e.offsetHeight / 2}px)`; tipped(wires(s, pairs(s)));
      lens.animate([{ opacity: 0, transform: `${at(stops[0])} translate(-60px,-90px)` }, ...stops.flatMap(e => [{ opacity: 1, transform: at(e) }, { opacity: 1, transform: at(e) }]), { opacity: 0, transform: `${at(stops[4])} scale(1.5)` }], { duration: 4200, easing: 'ease-in-out' });
      stops.forEach((e, i) => e.animate([{ transform: 'none' }, { transform: 'scale(1.13)', offset: .5 }, { transform: 'none' }], { duration: 760, delay: 200 + i * 760 })); pop($('.problem', s), 4000, 7); },
    drift(s) { $$('del, ins', s).forEach((e, i) => say(e, 200 + i * 260)); $$('.found', s).forEach((e, i) => pop(e, 1200 + i * 420, i ? 3 : -3)); },
    build(s) { const t = $('pre', s), n = t.textContent.split('\n').length; t.animate([{ clipPath: 'inset(0 0 100% 0)' }, { clipPath: 'inset(0 0 0 0)' }], { duration: n * 62, easing: `steps(${n})` }); },
  };
  function play(scene) {
    (later.get(scene) || []).forEach(clearTimeout); later.set(scene, []); for (const a of scene.getAnimations({ subtree: true })) a.cancel();
    const name = scene.classList[1].slice(2); if (still()) { tipped(wires(scene, pairs(scene))); scene.classList.add('refused'); return; } SCENES[name]?.(scene);
  }

  /* A note that others need: it can be pulled, but it goes back. The arrows are rubber bands. */
  { const s = $('.s-pull'), note = $('.event', s); let x = 0, y = 0, vx = 0, vy = 0, hand = null, run = 0, before = 0;
    const set = () => { note.style.transform = x || y ? `translate(${x}px,${y}px) rotate(${clamp(x * .06, -12, 12)}deg)` : ''; tipped(wires(s, pairs(s), x || y ? { [note.id]: [x, y] } : {})); };
    const refused = () => { if (s.classList.contains('refused')) $('.no', s).animate([{ transform: 'translateX(-9px)' }, { transform: 'translateX(8px)' }, { transform: 'translateX(-5px)' }, { transform: 'none' }], 320); s.classList.add('refused'); };
    const back = t => { const d = Math.min(.03, (t - before) / 1000 || .016); before = t; for (let i = 0; i < 3; i++) { vx += (-330 * x - 11 * vx) * d / 3; vy += (-330 * y - 11 * vy) * d / 3; x += vx * d / 3; y += vy * d / 3; } if (Math.hypot(x, y) < .4 && Math.hypot(vx, vy) < 6) { x = y = vx = vy = 0; run = 0; set(); return; } set(); run = requestAnimationFrame(back); };
    const let_go = () => { hand = null; note.classList.remove('held'); if (Math.hypot(x, y) > 46) { refused(); happened('NotePulled', note); } if (still()) { x = y = 0; set(); return; } before = performance.now(); cancelAnimationFrame(run); run = requestAnimationFrame(back); };
    s.give = () => { cancelAnimationFrame(run); run = 0; hand = null; x = y = vx = vy = 0; note.classList.remove('held'); set(); };
    s.tug = () => { if (hand) return; if (still()) { refused(); return; } cancelAnimationFrame(run); const t0 = performance.now(), far = Math.min(150, s.clientHeight * .24); note.classList.add('held'); hand = 'self'; const on = t => { if (hand !== 'self') return; const p = clamp((t - t0) / 900), e = 1 - (1 - p) ** 3; x = far * .5 * e + (p > .6 ? Math.sin(t / 17) * 2.2 : 0); y = far * e; set(); if (p < 1) run = requestAnimationFrame(on); else { const own = hand; hand = null; note.classList.remove('held'); refused(); before = t; run = requestAnimationFrame(back); } }; run = requestAnimationFrame(on); };
    note.addEventListener('pointerdown', e => { if (e.button) return; cancelAnimationFrame(run); (later.get(s) || []).forEach(clearTimeout); hand = [e.clientX - x, e.clientY - y]; note.setPointerCapture(e.pointerId); note.classList.add('held'); e.preventDefault(); });
    note.addEventListener('pointermove', e => { if (!Array.isArray(hand)) return; const X = e.clientX - hand[0], Y = e.clientY - hand[1], d = Math.hypot(X, Y), most = 240, k = d ? most * (1 - Math.exp(-d / most)) / d : 1; x = X * k; y = Y * k; set(); });      // the further, the harder
    for (const k of ['pointerup', 'pointercancel']) note.addEventListener(k, () => Array.isArray(hand) && let_go()); $('.tug', s).addEventListener('click', () => { s.tug(); happened('NotePulled', note); });
  }

  /* The two ways to begin: what one sees beside each step is a talk, or what Claude finds in the code. */
  for (const b of $$('.switch button')) b.addEventListener('click', () => { const way = b.dataset.way; $('#make').dataset.way = way; for (const o of $$('.switch button')) o.setAttribute('aria-pressed', o.dataset.way === way); });

  const says = $$('.say'), wide = matchMedia('(min-width: 1000px)'); let begun = false;
  for (const one of says) $('button', one).addEventListener('click', e => {
    const b = $('h3 button', one), y = b.getBoundingClientRect().top, was = one.classList.contains('on') && !wide.matches && begun;
    for (const o of says) { const on = o === one && !was; o.classList.toggle('on', on); $('h3 button', o).setAttribute('aria-expanded', on); }
    if (!wide.matches) scrollBy({ top: b.getBoundingClientRect().top - y, behavior: 'instant' }); begun = true; if (!was) { play($('.scene', one)); happened('SentenceTried', b, b.textContent); }
  });
  const first = new IntersectionObserver(list => { for (const e of list) if (e.isIntersecting) { first.unobserve(e.target); if (e.target.closest('.on, .todo')) play(e.target); } }, { threshold: .45 }); $$('.says .scene, .todo .scene').forEach(s => first.observe(s));
  /* What has changed: for each find one says whether the model or the code gives way. */
  for (const f of $$('.found')) { const two = $$('button', f); two.forEach(b => b.addEventListener('click', () => { for (const o of two) o.setAttribute('aria-pressed', o === b && b.getAttribute('aria-pressed') !== 'true'); })); }

  /* ---- the text that draws itself: a small part of what the plugin's own script reads (reference/OUTLINE.md) ---- */
  const text = $('#text'), pic = $('.pic'), BEGIN = text.value, notes = new Map(); let column = 0;
  function read(t) {
    const steps = []; let step = null, part = null, m; const plain = s => s.replace(/\s*\{.*$/, '').trim();
    for (const line of t.split('\n')) {
      if ((m = line.match(/^###\s+(.+?)(?:\s+\[([^\]]*)\])?\s*$/))) { steps.push(step = { name: m[1], state: m[2] || 'planned', parts: [] }); part = null; }
      else if (step && (m = line.match(/^-\s+(command|view|event)\s+(\S.*)$/))) step.parts.push(part = { kind: m[1], name: plain(m[2]), on: [] });
      else if (part && (m = line.match(/^\s+-\s+(screen|processor|event|from)\s+(\S.*)$/))) { const n = m[2], who = n.match(/^(.+?)\s*\(([^)]*)\)/), does = n.match(/\[([^\]]+)\]/); part.on.push({ kind: m[1], name: plain(who ? who[1] : n.replace(/\s*[[:].*$/, '')), does: does?.[1] }); }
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
    for (const w of want) { if (seen.has(w.id)) continue; seen.add(w.id); let e = notes.get(w.id); const fresh = !e; if (fresh) { e = make('div'); notes.set(w.id, e); pic.append(e); } e.className = w.kind === 'step' ? 'step' : `n ${w.kind}${bad.has(w.id) ? ' lost' : ''}`; e.style.gridArea = `${w.row} / ${w.col} / auto / span ${w.span || 1}`; e.replaceChildren(w.name.replace(/(?<=[a-z])(?=(Command|Event|Model)$)/, '\u200b')); if (w.does) e.append(make('em', '', w.does)); if (w.state && w.state !== 'done') e.append(make('small', '', w.state)); if (bad.has(w.id)) e.append(make('b', '', bad.get(w.id)));
      if (fresh && was.size && !still()) pop(e, 40); }
    for (const [k, e] of notes) if (!seen.has(k)) { notes.delete(k); if (still()) e.remove(); else { const o = e.offsetLeft, u = e.offsetTop, ww = e.offsetWidth; Object.assign(e.style, { position: 'absolute', left: `${o}px`, top: `${u}px`, width: `${ww}px`, gridArea: 'auto', margin: 0 }); e.animate([{}, { opacity: 0, transform: 'translateY(46px) rotate(9deg)' }], { duration: 320, easing: 'ease-in' }).finished.then(() => e.remove(), () => e.remove()); } }
    if (!still()) for (const [k, e] of notes) { const a = was.get(k), b = a && e.getBoundingClientRect(); if (a && (Math.abs(a.left - b.left) > 1 || Math.abs(a.top - b.top) > 1)) e.animate([{ transform: `translate(${a.left - b.left}px,${a.top - b.top}px)` }, { transform: 'none' }], { duration: 420, easing: OUT }); }
    tipped(wires(pic, links.map(l => l.map(id => notes.get(id))).filter(l => l[0] && l[1]))); $$('.lane', pic).forEach(e => e.remove()); for (const r of [2, 3, 4]) { const l = make('div', 'lane'); l.style.gridRow = r; pic.append(l); }
  }
  const WRITES = { cancel: `\n\n### Cancel the order [planned]\n- command CancelOrderCommand\n  - screen Orders (Customer) [Cancel order]\n  - event OrderCancelledEvent`, rate: `\n\n### Rate the courier [planned]\n- command RateCourierCommand\n  - screen My order (Customer) [Rate]\n  - event CourierRatedEvent` };
  let hand = 0; const typed = () => { draw(text.value); };
  text.addEventListener('input', () => { clearInterval(hand); typed(); happened('TextChanged', text); });
  function write(what) {
    clearInterval(hand); happened('TextChanged', $('.chips'));
    if (what === 'back') { text.value = BEGIN; typed(); return; }
    if (what === 'cut') { text.value = text.value.replace(/\n {2}- event OrderPlacedEvent(?=\n|$)/, ''); typed(); return; }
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
    b.textContent = ok ? 'Copied' : 'Selected'; b.classList.add('done'); clearTimeout(b.t); b.t = setTimeout(() => { b.textContent = 'Copy'; b.classList.remove('done'); }, 1800); if (ok) happened(b.dataset.from === 'brief' ? 'BriefCopied' : 'CommandCopied', b);
  });

  /* ---- the visit, as a board: what one did, and what happened ---- */
  const WHAT = { PageOpened: 'Open the page', MakingWatched: 'Watch one being made', SentenceTried: 'Ask Claude', NotePulled: 'Pull the note off', TextChanged: 'Change the text', BriefCopied: 'Copy the brief', ExampleOpened: 'Open the example', CommandCopied: 'Copy the command' }, REFUSED = { NotePulled: 'refused: others need it' };
  let past = []; try { past = JSON.parse(sessionStorage.getItem('visit') || '[]').filter(e => WHAT[e[0]]); } catch { past = []; }
  const count = $('#count'), board = $('.s-visit'), keep = () => { try { sessionStorage.setItem('visit', JSON.stringify(past)); } catch { /* then it lasts as long as the page */ } };
  function tell() {
    const n = past.length; count.hidden = n < 2; count.textContent = n; count.setAttribute('aria-label', `${n} things have happened in this visit. See them`);
    for (const e of $$('.n, .then', board)) e.remove(); const list = []; past.forEach(([name], i) => { const a = make('div', 'n command', WHAT[name]), b = REFUSED[name] ? make('div', 'then', REFUSED[name]) : make('div', 'n event', name); for (const e of [a, b]) e.style.setProperty('--c', i + 1); a.classList.add('r2'); b.classList.add('r3'); board.append(a, b); list.push([a, b]); });
    const s = make('div', 'n screen r1'), a = make('div', 'n command later r2', 'Add the plugin'), b = make('div', 'n event later r3', 'PluginAdded'), go = make('a', '', 'Add to Claude'); go.href = '#add'; s.append('Claude', go); for (const e of [s, a, b]) { e.style.setProperty('--c', n + 1); board.append(e); } list.push([s, a], [a, b]);
    board.style.setProperty('--cols', n + 1); $('.visit').hidden = false; if (board.offsetWidth) tipped(wires(board, list));
  }
  /* Something happened: once, in its order. An orange note says so and flies to the others, in the header. */
  function happened(name, from) {
    if (past.some(e => e[0] === name)) return; past.push([name]); keep(); tell(); if (still() || !from) return;
    const a = from.getBoundingClientRect(), b = count.getBoundingClientRect(), n = make('div', `n flier ${REFUSED[name] ? 'command' : 'event'}`, REFUSED[name] ? WHAT[name] : name); document.body.append(n); const w = n.offsetWidth, h = n.offsetHeight, x0 = clamp(a.left + a.width / 2 - w / 2, 8, innerWidth - w - 8), y0 = clamp(a.top - h - 10, 70, innerHeight - h - 10), x1 = b.left + b.width / 2 - w / 2, y1 = b.top + b.height / 2 - h / 2;
    n.animate([{ transform: `translate(${x0}px,${y0 + 26}px) scale(.4)`, opacity: 0 }, { transform: `translate(${x0}px,${y0}px) scale(1)`, opacity: 1, offset: .16, easing: 'linear' }, { transform: `translate(${x0}px,${y0 - 4}px) rotate(-2deg)`, opacity: 1, offset: .5, easing: 'cubic-bezier(.5,0,.8,.6)' }, { transform: `translate(${x1}px,${y1}px) rotate(14deg) scale(.16)`, opacity: 1 }], { duration: 1350, easing: OUT }).finished.then(() => { n.remove(); count.animate([{ transform: 'scale(1)' }, { transform: 'scale(1.5)' }, { transform: 'none' }], { duration: 360, easing: SPRING }); }, () => n.remove());
  }
  $$('[data-event]').forEach(e => e.addEventListener('click', () => happened(e.dataset.event))); happened('PageOpened');

  /* ---- the fields grow out of one another ---- */
  const fields = $$('.field'), make_ = $('#make'); let due = false;
  const grow = () => { due = false; const h = innerHeight; for (const f of fields) { const t = f.getBoundingClientRect().top; f.style.setProperty('--p', still() || f.id === 'say' && root.classList.contains('moves') ? 1 : clamp((h - t) / (h * .74)).toFixed(4)); } const end = make_.getBoundingClientRect().bottom; if (end < h * 1.1 && end > 0 && root.classList.contains('moves')) happened('MakingWatched', $('#play')); };
  const soon = () => { if (!due) { due = true; requestAnimationFrame(grow); } }; addEventListener('scroll', soon, { passive: true });
  const again = () => { for (const s of $$('.says .scene, .todo .scene')) if (s.offsetWidth) tipped(wires(s, pairs(s))); draw(text.value); tell(); soon(); };
  let width = 0; new ResizeObserver(([e]) => { if (Math.abs(e.contentRect.width - width) > 1) { width = e.contentRect.width; again(); } }).observe(document.body); document.fonts.ready.then(again); grow();
  window.Page = { read, draw, play, happened, get past() { return past; } };
})();
