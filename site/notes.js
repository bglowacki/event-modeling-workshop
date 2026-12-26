/* What both parts of the page need to show a piece of a board: the arrows between its notes, and how notes come. Whatever moves is only on its way to what stands in the page anyway, so it can be stopped at any moment. */
const Notes = (() => {
  const $ = (s, e = document) => e.querySelector(s), $$ = (s, e = document) => [...e.querySelectorAll(s)], clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));
  const calm = matchMedia('(prefers-reduced-motion: reduce)'), still = () => calm.matches || /[?&]still\b/.test(location.search);
  const SPRING = 'cubic-bezier(.3,1.55,.5,1)', OUT = 'cubic-bezier(.16,1,.3,1)', NS = 'http://www.w3.org/2000/svg';
  const make = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text !== undefined) e.textContent = text; return e; };

  /* ---- arrows, as the board draws them: away from the note, along the lane just before the other one, and into it, with round corners ---- */
  const towards = (p, q, r) => { const d = Math.hypot(q[0] - p[0], q[1] - p[1]) || 1, k = Math.min(r, d / 2) / d; return [p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k]; };
  const round = pts => pts.map((p, i) => !i ? `M${p}` : i === pts.length - 1 ? `L${p}` : `L${towards(p, pts[i - 1], 9)} Q${p} ${towards(p, pts[i + 1], 9)}`).join(' ');
  function route(a, b, off, beside) {
    const y = Math.min(a.b, b.b) - Math.max(a.t, b.t), right = b.x > a.x; if (y > 6 && !beside) { const h = Math.max(a.t, b.t) + y / 2; return [[right ? a.r : a.l, h], [right ? b.l - 2 : b.r + 2, h]]; }      // side by side
    const down = b.y > a.y ? 1 : -1, y0 = down > 0 ? a.b : a.t, y1 = down > 0 ? b.t - 2 : b.b + 2; if (Math.abs(a.x - b.x) < 60 && b.l < a.x && a.x < b.r) return [[a.x, y0], [a.x, y1]];
    const m = Math.abs(y1 - y0) < 44 ? (y0 + y1) / 2 : y1 - down * 17; return [[a.x + off, y0], [a.x + off, m], [b.x, m], [b.x, y1]];
  }
  let tips = 0;
  /* moved: how far a note is from its place just now. loose: arrows like rubber bands. turned: time runs down instead of right. */
  function wires(scene, pairs, { moved = {}, loose = false, turned = false } = {}) {
    let svg = $(':scope > svg.wires', scene); if (!svg) { svg = document.createElementNS(NS, 'svg'); svg.setAttribute('class', 'wires'); svg.setAttribute('aria-hidden', 'true'); svg.tip = `tip${++tips}`; svg.innerHTML = `<marker id="${svg.tip}" viewBox="0 0 10 10" refX="8.6" refY="5" markerWidth="13" markerHeight="13" markerUnits="userSpaceOnUse" orient="auto"><path d="M0 .8 9.4 5 0 9.2Z"/></marker><g></g>`; scene.prepend(svg); }
    const at = e => { const [dx, dy] = moved[e.id] || [0, 0], l = e.offsetLeft + dx, t = e.offsetTop + dy, w = e.offsetWidth, h = e.offsetHeight, r = { l, t, r: l + w, b: t + h, x: l + w / 2, y: t + h / 2 }; return turned ? { l: r.t, t: r.l, r: r.b, b: r.r, x: r.y, y: r.x } : r; };
    const size = turned ? 9 : 13; for (const k of ['markerWidth', 'markerHeight']) svg.firstChild.setAttribute(k, size);
    const g = svg.lastChild; while (g.children.length > pairs.length) g.lastChild.remove(); while (g.children.length < pairs.length) g.append(document.createElementNS(NS, 'path'));
    pairs.forEach(([a, b], i) => { const p = g.children[i], A = at(a), B = at(b), pts = loose ? [[A.x, A.y], [B.x, B.y]] : route(A, B, pairs.some(q => q[1] === a) ? Math.min(22, (A.r - A.l) * .2) : 0, turned);
      p.setAttribute('d', loose ? `M${pts[0]} L${pts[1]}` : round(turned ? pts.map(([x, y]) => [y, x]) : pts)); const pull = loose && moved[a.id] || loose && moved[b.id]; p.style.strokeWidth = pull ? clamp(3.4 - Math.hypot(...pull) / 90, 1.1, 2.4) : ''; });
    return [...g.children];
  }
  const pairs = scene => (scene.dataset.wires || '').split(' ').filter(Boolean).map(w => w.split('>').map(id => document.getElementById(id)));
  const tip = p => p.ownerSVGElement && p.setAttribute('marker-end', `url(#${p.ownerSVGElement.tip})`), tipped = list => list.forEach(p => { p.style.strokeDasharray = ''; tip(p); });

  /* ---- how things come ---- */
  const pop = (e, delay = 0, turn = -6) => e.animate([{ opacity: 0, transform: `translateY(-30px) rotate(${turn}deg) scale(.72)` }, { opacity: 1, offset: .3 }, { opacity: 1, transform: 'none' }], { duration: 640, delay, easing: SPRING, fill: 'backwards' });
  const say = (e, delay = 0) => e.animate([{ opacity: 0, transform: 'translateY(12px)' }, { opacity: 1, transform: 'none' }], { duration: 420, delay, easing: OUT, fill: 'backwards' });
  const trace = (p, delay = 0, duration = 420) => { const n = p.getTotalLength(); p.style.strokeDasharray = n; p.removeAttribute('marker-end'); const a = p.animate([{ strokeDashoffset: n }, { strokeDashoffset: 0 }], { duration, delay, easing: 'ease-in-out', fill: 'backwards' }); a.finished.then(() => tipped([p]), () => tipped([p])); return a; };
  return { $, $$, clamp, still, SPRING, OUT, make, wires, pairs, tipped, pop, say, trace };
})();
