/* How a model is made, at the top of the page. All that a system does is there already, in somebody's head or in the code: here, a swirl of loose notes. Seven steps get it onto the board, then it is checked, and at the end it lies among others.
   The notes, their places and the arrows are those of the example's real board (board.js). Where everything is depends on the scrolling alone, so one can stop, go back and jump; only the swirl turns by itself.
   Without WebGL, and for whoever asks for less motion, nothing here runs: the page then shows each step as a picture. */
const Making = (() => {
  const $ = (s, e = document) => e.querySelector(s), $$ = (s, e = document) => [...e.querySelectorAll(s)], root = document.documentElement, make = $('#make'), stage = $('.stage'), canvas = $('.stage canvas');
  if (matchMedia('(prefers-reduced-motion: reduce)').matches || /[?&]still\b/.test(location.search)) return null;
  let brush = null; try { brush = Painter(canvas); } catch (e) { console.warn('The board can’t be drawn here:', e.message); }
  if (!brush) return null;
  const FLAT = matchMedia('(max-height:459px)'), moving = () => { const can = !lost && !FLAT.matches; root.classList.toggle('moves', can); return can; }; let lost = false; moving();      // a phone held sideways is too low for it, and gets the pictures

  const clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v)), ease = (v, a = 0, b = 1) => { const t = clamp((v - a) / (b - a)); return t * t * (3 - 2 * t); }, mix = (a, b, t) => a + (b - a) * t;
  const spring = t => 1 - Math.exp(-5.2 * t) * Math.cos(7.4 * t) * (1 - t);      // a little too far, and back
  let seed = 17; const chance = (a = 0, b = 1) => { seed = (seed * 16807) % 2147483647; return a + (b - a) * seed / 2147483647; };      // always the same, so that the making is

  /* How long each part takes, in heights of the window. */
  const BEATS = { hold: .35, say: .95, events: 1.3, plot: 1.05, screens: .95, commands: .95, views: .95, systems: 1, rules: 1.1, check: 2.7, rise: .7, out: .8, land: .75, dive: .75 }, NAMES = Object.keys(BEATS), STEPS = NAMES.slice(2, 9), START = {}; let WHOLE = 0;
  for (const k of NAMES) { START[k] = WHOLE; WHOLE += BEATS[k]; }
  make.style.setProperty('--beats', WHOLE + 1);

  /* ---- colours, as the page has them just now ---- */
  const probe = document.createElement('i'); probe.hidden = true; document.body.append(probe);
  const colour = (name, a = 1) => { probe.style.color = `var(--${name})`; const [r, g, b] = getComputedStyle(probe).color.match(/[\d.]+/g).map(Number); return [r / 255, g / 255, b / 255, a]; };

  /* ---- the board ---- */
  const O = BOARD.order, LONG = O.size[0], LOW = O.size[1], all = O.cards.length, N = all + O.sheets.length, F = (LONG + 320) / 220, corner = [-160 - 328 * F, LOW / 2 - (147.5 + 188.8 / 2) * F];      // the Landscape is as large as Order's box has to be to hold its timeline
  const land = (x, y) => [corner[0] + x * F, corner[1] + y * F];
  const LANES = 64, TABLE = 65, OTHER = { courier: 66, restaurant: 67 }, BOX = 68, LINKS = 72, COUNT = 73, TAG = 78, DOT = 79, RING = 80, SIGN = 82, SHADE = 128, BITS = 192, FEW = 60, AXIS = 90;
  const points = d => { const out = []; let at = [0, 0]; for (const [, c, args] of d.matchAll(/([MLQHV])([^MLQHV]+)/g)) { const n = args.trim().split(/[ ,]+/).map(Number); if (c === 'Q') for (let i = 1; i <= 6; i++) { const t = i / 6, u = 1 - t; out.push([u * u * at[0] + 2 * u * t * n[0] + t * t * n[2], u * u * at[1] + 2 * u * t * n[1] + t * t * n[3]]); } else out.push(c === 'H' ? [n[0], at[1]] : c === 'V' ? [at[0], n[0]] : [n[0], n[1]]); at = out.at(-1); } return out; };
  const legs = pts => pts.slice(1).map((p, i) => Math.hypot(p[0] - pts[i][0], p[1] - pts[i][1])), arrows = O.arrows.map(points);
  const name = c => c[6].filter(l => l[3] === 600).map(l => l[4]).join('').replaceAll(' ', ''), box = i => i < all ? O.cards[i] : O.sheets[i - all], mid = i => { const [x, y, w, h] = box(i); return [x + w / 2, y + h / 2]; };
  const inside = (p, i) => { const [x, y, w, h] = O.cards[i]; return p[0] > x - 12 && p[0] < x + w + 12 && p[1] > y - 12 && p[1] < y + h + 12; }, ends = arrows.map(p => [p[0], p.at(-1)].map(e => O.cards.findIndex((_, i) => inside(e, i))));

  /* Which step brings a note, and how early in it: what stands near the beginning comes first. */
  const RULE = all + O.sheets.findIndex(s => /already/.test(s[4].map(l => l[4]).join(' '))), STEP = { event: 'events', screen: 'screens', processor: 'commands', command: 'commands', view: 'views', problem: 'rules', question: 'rules', assumption: 'rules' }, LINE = 631.8;      // all events stand in one line, until it's clear whose they are
  const notes = Array.from({ length: N }, (_, i) => { const [x, y, w, h, kind] = box(i); return { x: x + w / 2, y: y + h / 2, h, kind: i < all ? kind : 'rule', step: i < all ? STEP[kind] : 'rules', outside: i < all && kind === 'event' && y > 700 }; });
  for (const k of STEPS) { const mates = notes.filter(n => n.step === k).sort((a, b) => a.x - b.x); mates.forEach((n, i) => n.rank = mates.length > 1 ? i / (mates.length - 1) : 0); }
  { const e = notes.filter(n => n.step === 'events').sort((a, b) => a.x - b.x), spot = [2, 9, 6, 12, 0, 7, 4, 10, 13, 1, 11, 5, 8, 3]; e.forEach((n, i) => { const s = spot[i % 14], row = s % 3, col = Math.floor(s / 3), dx = chance(-22, 22), dy = chance(-18, 18), lean = chance(-.34, .34); n.wide = [430 + col * 212 + row * 34 + dx, 400 + row * 148 + (col % 2) * 46 + dy, lean]; n.narrow = [708 + (s % 3) * 178 + dx * .4, 334 + col * 95 + (s % 3) * 18 + dy * .4, lean * .7]; }); }      // where they lie about first
  const whirl = Array.from({ length: N + FEW }, () => ({ at: chance(0, 6.283), high: chance() ** .7, wide: chance(.72, 1.12), fast: chance(.75, 1.3), sway: chance(0, 6.283), lean: chance(-.4, .4) }));

  /* The way of an order through the finished model: from note to note along the board's own arrows, and through the air where another system has it meanwhile. */
  const STOPS = ['Orders', 'PlaceOrderCommand', 'OrderPlacedEvent', '???Ordersawaitingarestaurantorder', '⚙Placetherestaurantorder', 'RestaurantOrderPlacedEvent', '???Orderstherestauranthastaken', '⚙Accepttheorder', 'AcceptOrderCommand', 'OrderAcceptedEvent', 'RestaurantOrderPreparedEvent', '???Orderstherestauranthasprepared', '⚙Marktheorderasprepared', 'MarkOrderAsPreparedCommand', 'OrderPreparedEvent', '???Preparedordersawaitingashipment', '⚙Createtheshipment', 'ShipmentAssignedEvent', '???Ordersacourierhastaken', '⚙Marktheorderascollected', 'MarkOrderAsCollectedCommand', 'OrderCollectedEvent', 'ShipmentDeliveredEvent', '???Ordersacourierhasdelivered', '⚙Marktheorderasdelivered', 'MarkOrderAsDeliveredCommand', 'OrderDeliveredEvent'];
  const stops = STOPS.map(n => O.cards.findIndex(c => name(c) === n)), way = [], reach = [0], along = []; let far = 0;                          // way: [x, y, z, how far]
  const go = (p, z = 0, d) => { const l = way.at(-1); if (l) far += d ?? Math.hypot(p[0] - l[0], p[1] - l[1]); way.push([p[0], p[1], z, far]); };
  stops.forEach((i, k) => {
    if (i < 0) throw new Error(`The board has no ${STOPS[k]}`);
    if (k) { const a = ends.findIndex(([p, q]) => p === stops[k - 1] && q === i);
      if (a >= 0) { const start = far; for (const p of arrows[a]) go(p); along.push([a, start, far]); }
      else { const [x, y] = way.at(-1), b = mid(i), n = 16, d = Math.hypot(b[0] - x, b[1] - y); for (let j = 1; j <= n; j++) go([mix(x, b[0], j / n), mix(y, b[1], ease(j / n))], Math.sin(Math.PI * j / n) * (56 + d * .07), d / n * .8); } }
    go(mid(i)); if (k) reach.push(far);
  });
  const placeAt = d => { let k = 1; while (k < way.length - 1 && way[k][3] < d) k++; const a = way[k - 1], b = way[k], t = clamp((d - a[3]) / Math.max(1e-6, b[3] - a[3])); return [0, 1, 2].map(j => mix(a[j], b[j], t)); };
  const track = (d, wide = 620) => { let x = 0, y = 0, n = 0; for (let i = -7; i <= 7; i++) { const g = Math.exp(-((i / 3.6) ** 2)), p = placeAt(clamp(d + i * wide / 7, 0, far)); x += p[0] * g; y += p[1] * g; n += g; } return [x / n, y / n]; };      // the camera goes after it, but smoothly
  const hop = d => { let most = 0; for (const r of reach) { const g = Math.exp(-(((d - r) / 64) ** 2)); if (g > most) most = g; } return most; }, END = mid(stops.at(-1)), EVENTS = stops.map((i, k) => [i, k]).filter(([i]) => O.cards[i][4] === 'event' && O.cards[i][1] < 700);

  /* ---- what is drawn, as lists for the painter ---- */
  let ground, lists;
  function furnish() {
    ground = colour('ground'); const c = {}; for (const k of ['event', 'command', 'view', 'ui', 'action', 'question', 'problem', 'ghost', 'on', 'ink', 'soft', 'line', 'band', 'ground', 'rule', 'sent', 'called', 'bad']) c[k] = colour(k);
    const none = [0, 0, 0, 0], fill = k => c[{ processor: 'ui', caller: 'ui', screen: 'ui', assumption: 'question' }[k] || k] || c.ui, white = k => ['screen', 'processor', 'caller'].includes(k), plate = (x, y, w, h, f, note, { r = 6, edge = none, wide = 0, blur = 0, dash = 0, up = 0 } = {}) => [x, y, w, h, ...f, ...edge, r, wide, blur, dash, note, up];
    const rows = Object.fromEntries('boxes table lanes flat signs ring shades lines notes words others otherLines over overLines overWords tag tagWords bits'.split(' ').map(k => [k, []])), put = (l, r) => { for (const n of r) rows[l].push(n); };
    put('table', plate(-420, -130, LONG + 840, LOW + 260, c.band, TABLE, { r: 40 })); const gap = (y, h) => put('lanes', plate(-420, y, LONG + 840, h, c.ground, LANES, { r: 0 })); O.bands.forEach(([y, h], i) => { if (i) gap(y - 6, 6); });
    for (const [x, y, t] of O.names) put('flat', brush.written(t, x - 130, y, 14, 500, c.soft, LANES));
    O.slices.forEach(([x, , t, state], i) => { put('signs', brush.written(t, x, -34, 15, 600, c.ink, SIGN + i)); if (state !== 'done') put('signs', brush.written('not built yet', x, -17, 13, 500, c.soft, SIGN + i)); });
    const every = notes.map((_, i) => i);
    for (const i of every) { const [x, y, w, h] = box(i); put('shades', plate(x + 3, y + 5, w, h, [0, 0, 0, 1], SHADE + i, { r: 10, blur: 15 })); }
    for (const i of every.sort((a, b) => (box(b)[0] - box(a)[0]) * .85 + (box(a)[1] - box(b)[1]) * .52)) {      // from the back to the front, as the road has them
      const k = box(i), [x, y, w, h] = k, sheet = i >= all, words = sheet ? k[4] : k[6], bits = sheet ? k[5] : k[7], ghost = !sheet && k[5];
      put('notes', plate(x, y, w, h, sheet ? c.ground : ghost ? c.ghost : fill(k[4]), i, sheet ? { edge: c.line, wide: 1.5 } : ghost ? { edge: c.on, wide: 1.5, dash: 9 } : white(k[4]) ? { edge: c.on, wide: 1.6 } : {}));
      for (const [px, py, pw, ph, tone, r] of bits) put('notes', plate(x + px, y + py, pw, ph, c[tone], i, { r, up: .6 }));
      for (const l of words) put('words', brush.written(l[4], x + l[0], y + l[1], l[2], l[3], sheet && !bits.some(([px, py, pw, ph]) => l[1] > py && l[1] < py + ph + 2) ? c.ink : c.on, i, 1.4));
    }
    const line = (l, pts, w, tone, lit, id, head) => { const d = legs(pts), whole = d.reduce((a, b) => a + b, 0); let run = 0; pts.slice(1).forEach((p, i) => { if (d[i] > .01) rows[l].push(...pts[i], ...p, run, 0, whole, w, ...tone, ...lit, id, 0); run += d[i]; }); const a = pts.at(-2), b = pts.at(-1), n = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1, u = [(b[0] - a[0]) / n, (b[1] - a[1]) / n]; if (head) rows[l].push(b[0] - u[0] * head, b[1] - u[1] * head, b[0] + u[0] * head * .15, b[1] + u[1] * head * .15, whole, 0, whole, w, ...tone, ...lit, id, head * .42); };
    line('lines', [[-300, LINE + 62], [LONG + 260, LINE + 62]], 5, c.ink, c.ink, AXIS, 40); arrows.forEach((p, i) => line('lines', p, 1.8, c.line, c.ink, i, 12));
    for (const [d, lx, ly, lh, k] of [['courier', 28, 82, 140, 1.45], ['restaurant', 28, 252, 159.8, 1.3]]) {
      const b = BOARD[d], [ox, oy] = land(lx, ly), x0 = ox + (220 * F - b.size[0] * k) / 2, y0 = oy + (lh * F - b.size[1] * k) / 2, note = OTHER[d], move = ([x, y]) => [x0 + x * k, y0 + y * k];
      for (const [x, y, w, h, kind, ghost] of b.cards) put('others', plate(...move([x, y]), w * k, h * k, ghost ? c.ghost : fill(kind), note, white(kind) ? { r: 6 * k, edge: c.on, wide: 2 } : { r: 6 * k }));
      for (const [x, y, w, h, , bits] of b.sheets) { put('others', plate(...move([x, y]), w * k, h * k, c.ground, note, { r: 6 * k, edge: c.line, wide: 2 })); for (const [px, py, pw, ph, tone, r] of bits) put('others', plate(...move([x + px, y + py]), pw * k, ph * k, c[tone], note, { r })); }
      b.arrows.forEach(a => line('otherLines', points(a).map(move), 3, c.line, c.line, 110 + (d === 'courier' ? 0 : 1)));
    }
    const L = (r, f, note, o) => plate(...land(r[0], r[1]), r[2] * F, r[3] * F, f, note, { ...o, r: o.r * F, wide: (o.wide || 0) * F, dash: (o.dash || 0) * F }), say = (l, ink, note = LINKS) => put('overWords', brush.written(l[4], ...land(l[0], l[1]), l[2] * F, l[3], ink, note));
    BOARD.land.boxes.forEach((b, i) => {
      put('boxes', L(b.at, c.band, BOX + i, { r: 9, edge: c.line, wide: 1.5 })); say(b.name, c.ink); for (const l of b.lines) say(l, l[5] ? c.ink : c.soft);
      for (const [r, l] of b.flags) { put('over', L(r, c.problem, LINKS, { r: 4 })); say(l, c.on); }
      for (const [r, l, late] of b.who) { const [hx, hy] = [r[0] + 16, r[1] + r[3] / 2]; put('over', L(r, c.ground, LINKS, { r: 15, edge: c.line, wide: 1.5, dash: late ? 5 : 0 })); put('over', L([hx - 2.9, hy - 6.4, 5.8, 5.8], c.soft, LINKS, { r: 3 })); put('over', L([hx - 6, hy + .6, 12, 5.6], c.soft, LINKS, { r: 3 })); say(l, c.ink); } });
    BOARD.land.arrows.forEach(([d, kind], i) => { const t = c[kind === 'call' ? 'called' : 'sent']; line('overLines', points(d).map(p => land(...p)), 2 * F, t, t, 100 + i, 11 * F); });
    BOARD.land.counts.forEach(([r, l, kind, mark], i) => { put('over', L([r[0] - 2.5, r[1] - 2.5, r[2] + 5, r[3] + 5], c.ground, COUNT + i, { r: 17 })); put('over', L(r, c[kind], COUNT + i, { r: 15 })); say(l, c.on, COUNT + i); if (mark) { put('over', L(mark, c.bad, COUNT + i, { r: 9 })); say([mark[0] + mark[2] / 2 - 1.6, mark[1] + mark[3] / 2 + 4.8, 13, 700, '!'], [1, 1, 1, 1], COUNT + i); } });
    // an order on its pin, and what bursts when it arrives
    put('tag', plate(-9, -9, 18, 18, c.ink, DOT, { r: 9, edge: c.ground, wide: 3 })); put('ring', plate(-24, -24, 48, 48, none, RING, { r: 24, edge: c.ink, wide: 1.4 })); put('tag', plate(-2, -46, 4, 46, c.ink, TAG, { r: 1 })); put('tag', plate(-37, -82, 74, 38, c.on, TAG, { r: 19, edge: [1, 1, 1, 1], wide: 2.6, up: .4 })); put('tagWords', brush.written('o-17', -20.5, -56, 21, 700, [1, 1, 1, 1], TAG, 1));
    for (let i = 0; i < FEW; i++) { const w = [150, 118, 168][i % 3], h = [40, 52, 34][i % 3]; put('bits', plate(-w / 2, -h / 2, w, h, c[['event', 'command', 'event', 'view', 'ui', 'question', 'event', 'action'][i % 8]], BITS + i, i % 8 === 4 ? { edge: c.on, wide: 1.6 } : {})); }
    if (!lists) lists = Object.fromEntries(Object.keys(rows).map(k => [k, brush.list(/ords$|^flat$|^signs$/.test(k) ? 'letter' : /ines$/.test(k) ? 'line' : 'plate', rows[k])])); else for (const k in rows) lists[k].set(rows[k]);
    // where each thing is, once and for all
    notes.forEach((_, i) => { const at = box(i).slice(0, 4); brush.pose(i, { box: at }); brush.pose(SHADE + i, { box: at }); }); for (const k of [LANES, TABLE, LINKS, ...Object.values(OTHER)]) brush.pose(k, { box: [0, 0, 1, 1] }); for (const k of [TAG, DOT, RING]) brush.pose(k, { box: [0, 0, 0, 0] }); O.slices.forEach(([x, w], i) => brush.pose(SIGN + i, { box: [x, -52, Math.max(w, 150), 40] }));
    BOARD.land.boxes.forEach((b, i) => brush.pose(BOX + i, { box: [...land(b.at[0], b.at[1]), b.at[2] * F, b.at[3] * F] })); BOARD.land.counts.forEach(([r], i) => brush.pose(COUNT + i, { box: [...land(r[0], r[1]), r[2] * F, r[3] * F] })); for (let i = 0; i < FEW; i++) brush.pose(BITS + i, { box: [-75, -20, 150, 40] });
  }
  const order = () => [[lists.table, 0], [lists.boxes, 0], [lists.lanes, 0], [lists.flat, 0], [lists.otherLines, 0], [lists.others, 0], [lists.lines, 0], [lists.ring, 0], [lists.shades, 0], [lists.notes, 1], [lists.bits, 1], [lists.words, 2], [lists.signs, 2], [lists.overLines, 0], [lists.over, 0], [lists.overWords, 0], [lists.tag, 0], [lists.tagWords, 0]];
  const burst = Array.from({ length: FEW }, () => [chance(0, 6.283), chance(.25, 1), chance(.6, 1.25), chance(-9, 9), chance(-7, 7), chance(0, .16)]);

  /* ---- where the camera stands ---- */
  const TALL = matchMedia('(max-width:819px),(max-width:1099px) and (max-aspect-ratio:9/10)'); let w, h, phone, cams, lens, sky;      // upright windows: the board above, the words below it
  function measure() {
    brush.fit(); w = stage.clientWidth; h = stage.clientHeight; phone = TALL.matches; lens = 1.1 * Math.max(h, 560);
    const cam = (x, y, s, ax, ay, tilt = 0, turn = 0) => ({ x, y, s, ax: ax * w - w / 2, ay: ay * h - h / 2, tilt, turn, lens }), wide = phone ? w : w * .62, near = phone ? clamp(Math.min(w / 640, h / 840), .42, 2) : clamp(Math.min(wide / 760, h / 560), .62, 2), at = phone ? .5 : .67, big = phone ? 1.28 : 1, [bx, by] = land(BOARD.land.counts[0][0][0] + 12.5, BOARD.land.counts[0][0][1] + 11);
    const S = (x, y, s, tilt, turn, ay = .62) => cam(x, y, near * s, at, phone ? ay * .5 : ay, tilt, turn);
    cams = { hold: cam(900, 640, near * .62, phone ? .5 : .72, phone ? .5 : .88, 1.2, -.42), say: cam(900, 640, near * .66, at, phone ? .46 : .86, 1.14, -.3), events: phone ? S(892, 540, .93, .7, -.06, .6) : S(880, 560, .68, .66, -.06, .6), plot: S(330, 600, .84, 1.08, -.8, .7),
      screens: S(300, 440, .84, .98, -.56, .62), commands: S(330, 440, .84, 1.02, -.66, .62), views: S(380, 450, .8, .96, -.46, .6), systems: S(phone ? 420 : 560, 640, .62 * big, .76, -.3, .6), rules: S(phone ? 700 : 716, phone ? 900 : 850, .66 * big, .8, -.2, .56),
      road: cam(0, 0, phone ? clamp(w / 360, .8, 1.2) : clamp(Math.min(w / 860, h / 470), .9, 1.9), phone ? .5 : .56, phone ? .4 : .72, 1.17, phone ? -1.3 : -1.02), all: cam(LONG / 2, LOW / 2, (w - 40) / (LONG + 240), .5, .5),
      land: phone ? cam(...land(288, 247), (w - 26) / (520 * F), .5, .33) : cam(...land(288, 247), Math.min(w * .62 / (520 * F), (h - 110) / (332 * F)), .655, .5), blue: cam(bx, by, Math.hypot(w, h) / (15 * F), .5, .5) };
    for (const n of notes) if (n.wide) n.heap = phone ? n.narrow : n.wide;
    sky = phone ? { hold: [.5, h < 640 ? .2 : .25, .5 * near, .9], say: [.5, h < 640 ? .2 : .24, .5 * near, .9], events: [.6, .085, .3 * near, .56], rest: [.8, .08, .24 * near, .42] } : { hold: [.8, .45, .46, .92], say: [.7, .42, .46, .92], events: [.69, .16, .27, .6], rest: [.84, .17, .2, .46] };      // where the swirl is, how large its notes are, and how wide it is
  }
  /* Seen from straight above: as on a map, the scale goes evenly, and one point of the window stays where it is. */
  function zoom(a, b, t) {
    if (t <= 0) return a; if (t >= 1) return b; const s = a.s * (b.s / a.s) ** t, at = c => [c.ax + w / 2 - c.x * c.s, c.ay + h / 2 - c.y * c.s], [ax, ay] = at(a), [cx, cy] = at(b), fx = (cx * a.s - ax * b.s) / (a.s - b.s), fy = (cy * a.s - ay * b.s) / (a.s - b.s);
    return { ...a, s, ax: 0, ay: 0, x: (w / 2 - fx + (fx - ax) * s / a.s) / s, y: (h / 2 - fy + (fy - ay) * s / a.s) / s };
  }
  const swing = (a, b, t) => t <= 0 ? a : t >= 1 ? b : { lens, s: a.s * (b.s / a.s) ** t, ...Object.fromEntries(['x', 'y', 'ax', 'ay', 'tilt', 'turn'].map(k => [k, mix(a[k], b[k], t)])) };
  /* The point of the board, or above it, that stands at a point of the window at a certain size. */
  function above(c, sx, sy, scale) {
    const d = lens / c.s - lens / scale, X = (sx - c.ax) / scale, Y = (sy - c.ay) / scale, ct = Math.cos(c.tilt), st = Math.sin(c.tilt), r = ct * Y + st * d, cs = Math.cos(c.turn), sn = Math.sin(c.turn); return [c.x + X * cs + r * sn, c.y - X * sn + r * cs, ct * d - st * Y];
  }

  /* ---- one moment of the making ---- */
  const beat = (v, k) => clamp((v - START[k]) / BEATS[k]), beats = v => Object.fromEntries(NAMES.map(k => [k, beat(v, k)]));
  const comes = (b, rank, share = .42) => clamp((b / .74 - rank * (1 - share)) / share), show = (e, o, rise = 14) => { if (e.o === o) return; e.o = o; e.style.opacity = o; e.style.setProperty('--rise', `${(1 - o) * rise}px`); e.classList.toggle('off', o < .5); };      // out of sight, but whoever listens to the page still finds it
  let aim = [0, 0], sway = [0, 0], born = 0;                                     // the pointer turns the board a little
  function draw(v, t = performance.now()) {
    const b = beats(v), run = far * ease(b.check, .1, .97) * .4 + far * clamp((b.check - .1) / .87) * .6, [tx, ty, tz] = placeAt(run), secs = (t - born) / 1000;
    // the camera: a view for each step, then behind an order along the whole timeline, up, and out
    const [cx, cy] = track(run, phone ? 480 : 620), road = { ...cams.road, x: cx, y: mix(470, cy, phone ? .75 : .5), turn: cams.road.turn + Math.sin(b.check * 9.5 + .6) * .1 };
    let c = cams.hold; for (const k of NAMES.slice(1, 9)) c = swing(c, cams[k], ease(b[k], 0, .5)); if (b.check > 0) c = swing(c, road, ease(b.check, 0, .16)); if (b.rise > 0) c = swing(road, cams.all, ease(b.rise)); if (b.out > 0) c = b.dive > 0 ? zoom(cams.land, cams.blue, ease(b.dive) ** 1.15) : zoom(cams.all, cams.land, ease(b.out));
    if (b.check > 0 && b.rise <= 0) { const [sx] = brush.where(tx, ty, 0, c), room = phone ? .24 : .13; c = { ...c, ax: c.ax - (sx - clamp(sx, w * room, w * (1 - room))) * ease(b.check, .06, .2) }; }      // the order never leaves the window
    const flat = clamp(c.tilt / .8), high = c.tilt; c = { ...c, turn: c.turn + sway[0] * .07 * flat, tilt: c.tilt + sway[1] * .05 * flat };
    const sn = Math.sin(c.turn), cs = Math.cos(c.turn), depth = (x, y) => (x - c.x) * sn + (y - c.y) * cs;
    // the swirl: where a note is that hasn't come down yet
    let [fx, fy, fs, fw] = sky.hold; for (const [k, to] of [['say', sky.say], ['events', sky.events], ['plot', sky.rest]]) { const e = ease(b[k], 0, .5); fx = mix(fx, to[0], e); fy = mix(fy, to[1], e); fs = mix(fs, to[2], e); fw = mix(fw, to[3], e); }
    const span = Math.min(w, h * 1.5) * .3 * fw, afloat = i => { const q = whirl[i], a = q.at + secs * .34 * q.fast * (1.5 - q.high * .7), R = span * (.1 + 1.02 * q.high ** 1.25) * q.wide, X = Math.cos(a) * R + Math.sin(secs * .5 + q.high * 3) * span * .1 * (1 - q.high), Z = Math.sin(a), Y = (.5 - q.high) * span * 1.62 + Z * R * .24 + Math.sin(secs * .9 + q.sway) * 7, scale = fs * near(Z), [x, y, z] = above(c, (fx - .5) * w + X, (fy - .5) * h + Y, scale);
      return { x, y, z, stand: high + q.lean + Math.sin(secs * 1.1 + q.sway) * .22, roll: -Math.cos(a) * 1.02 + Math.sin(secs * .8 + q.sway) * .2, spin: -c.turn + Math.sin(a + q.sway) * .3, bend: .35 + Math.sin(secs * 1.7 + q.sway) * .4 }; };
    const gone = ease(b.out, .68, .88), split = ease(b.systems, .12, .55), passed = k => run - reach[k], there = [];
    notes.forEach((n, i) => {
      const k = stops.indexOf(i), p = comes(b[n.step], n.rank), e = ease(p), own = p > 0 ? 1 : 0; there[i] = p;
      // its place: first anywhere on the table, then in the line, then in the lane of the system it belongs to
      let x = n.x, y = n.y, stand = high * (n.kind === 'rule' ? .62 : 1), spin = -c.turn, lift = 0, q = 1;
      if (n.heap) { q = ease(comes(b.plot, n.rank * .9, .5)); const line = n.outside ? mix(LINE, n.y, split) : n.y; x = mix(n.heap[0], n.x, q); y = mix(n.heap[1], line, q); stand = mix(high * .34, stand, q); spin = mix(n.heap[2] - c.turn * .6, spin, q); lift = Math.sin(Math.PI * q) * 130 + (n.outside ? Math.sin(Math.PI * split) * 60 : 0); }
      const passing = b.check > 0 ? 1 - ease(depth(x, y), 90, 400) * ease(b.check, .1, .2) : 1, up = flat * passing; stand *= up; spin *= up;
      const told = i === RULE ? ease(b.rules, .62, .78) * (1 - ease(b.check, 0, .1)) : 0, near_ = told ? told * 1.3 : k >= 0 && b.check > .08 && b.rise < .2 ? Math.exp(-((passed(k) / 90) ** 2)) : 0; let bend = .16 * up + near_ * .14, roll = 0, size = 1 + near_ * .1, alpha = 1;
      if (p < 1) { const s = afloat(i), land_ = p > .82 ? spring((p - .82) / .18) : 0; x = mix(s.x, x, e); y = mix(s.y, y, e); lift = mix(s.z, lift, e) + Math.sin(Math.PI * e) * 70; stand = mix(s.stand, stand, e); spin = mix(s.spin, spin, e); roll = mix(s.roll, 0, e) + Math.sin(Math.PI * e) * whirl[i].lean * 3; bend = mix(s.bend, bend, e); size = mix(1, 1, land_); }
      away[i] = [x - n.x, y - n.y, lift]; alpha *= 1 - gone; brush.pose(i, { dx: x - n.x, dy: y - n.y, lift: lift + near_ * 10 * flat, stand, roll, spin, alpha, size, bend });
      const low = Math.max(0, lift); brush.pose(SHADE + i, { dx: x - n.x + low * .12, dy: y - n.y + low * .16, spin, alpha: alpha * own * e * .24 * clamp(1 - low / 420) * (.35 + .65 * up) });
    });
    // loose scraps that fill the swirl; they're gone when all has found its place, and come once more when an order has got through
    const joy = clamp((b.check - .95) / .05 * .3 + b.rise * 1.15), thin = 1 - ease(b.rules, 0, .7);
    burst.forEach(([dir, power, up, sp, ro, wait], i) => {
      if (joy > 0) { const q = clamp((joy - wait) / (1 - wait)), out = 1 - (1 - q) ** 2.2; brush.pose(BITS + i, { alpha: q > 0 && q < 1 ? Math.min(1, (1 - q) * 3) : 0, dx: END[0] + Math.cos(dir) * power * 420 * out, dy: END[1] + Math.sin(dir) * power * 420 * out, lift: 20 + up * 620 * out - 600 * q * q, roll: sp * q, spin: ro * q, stand: sp * .5 * q, size: phone ? .13 : .17, bend: .09 }); return; }
      const s = thin > 0 && afloat(N + i), some = clamp((thin - i / FEW * .8) * 6); brush.pose(BITS + i, s && some ? { dx: s.x, dy: s.y, lift: s.z, stand: s.stand, roll: s.roll, spin: s.spin, bend: s.bend, alpha: some, size: .8 } : { alpha: 0 });
    });
    // the table, the line of time, whose lane is whose, the names of the steps, and the arrows as soon as both of their notes are there
    const room = 1 - ease(b.out, .05, .5); brush.pose(TABLE, { alpha: room }); brush.pose(LANES, { alpha: ease(b.systems, .1, .5) * room }); brush.way(AXIS, ease(b.plot, .1, .8), 0, 1 - ease(b.systems, .05, .3));
    O.slices.forEach(([x], i) => { const a = ease(b.check, .04, .14) * (1 - ease(b.rise, .3, .8)), up = (1 - ease(depth(x + 75, -30), 0, 260)) * flat; brush.pose(SIGN + i, { alpha: a, stand: c.tilt * up, spin: -c.turn * up, size: 1 + .9 * up, dy: -120 * up }); });
    ends.forEach(([p, q], i) => { const l = along.find(l => l[0] === i), foreign = [p, q].some(n => notes[n]?.outside), both = Math.min(there[p] ?? 1, there[q] ?? 1), is = clamp(foreign ? Math.min(both, split) * 2 - 1 : b.plot >= 1 ? both * 3 - 2 : 0), lit = l && b.check > 0 && b.rise < .5 ? clamp((run - l[1]) / (l[2] - l[1])) : 0; brush.way(i, is, lit, is > 0 ? 1 - gone : 0); });
    // an order goes through it, on its pin; it jumps over the notes
    const rides = ease(b.check, .06, .13) * (1 - ease(b.rise, .1, .4)), jump = hop(run); brush.pose(TAG, { alpha: rides, dx: tx, dy: ty, lift: tz + 3 + jump * 40 * flat, stand: c.tilt, spin: -c.turn, size: phone ? 1.3 : 1.18 }); brush.pose(DOT, { alpha: rides * (1 - jump), dx: tx, dy: ty, lift: tz + 1 });
    const hit = b.check > .1 && [...EVENTS].reverse().find(([, k]) => passed(k) > -4), g = hit ? clamp((passed(hit[1]) + 4) / 300) : 1; brush.pose(RING, { alpha: (1 - g) * rides * .9, size: .9 + 4.6 * ease(g), dx: hit ? mid(hit[0])[0] : 0, dy: hit ? mid(hit[0])[1] : 0, lift: 1 });
    // the other systems
    const seen = ease(b.out, .02, .32); for (const k of Object.values(OTHER)) brush.pose(k, { alpha: seen * (1 - gone) }); BOARD.land.boxes.forEach((_, i) => brush.pose(BOX + i, { alpha: seen })); brush.pose(LINKS, { alpha: ease(b.out, .84, 1) });
    brush.way(110, 1, 0, seen * (1 - gone)); brush.way(111, 1, 0, seen * (1 - gone)); BOARD.land.arrows.forEach((_, i) => brush.way(100 + i, ease(b.land, .02 + i * .07, .3 + i * .07), 0, b.land > 0 ? 1 : 0));
    BOARD.land.counts.forEach((_, i) => { const q = clamp((b.land - i * .07) / .2); brush.pose(COUNT + i, { alpha: clamp(q * 4), size: q < 1 ? spring(q) : 1, words: i ? 1 : 1 - ease(b.dive, .2, .55) }); });
    brush.paint(ground, c, order());
    tell(b, t);
  }
  const near = Z => 1 + Z * .34, away = [];

  /* ---- the words that go with it ---- */
  const flag = $('#flag'), words = Object.fromEntries($$('.stage [data-stop]').map(e => [e.dataset.stop, e])), lines = Object.fromEntries(Object.entries(words).map(([k, e]) => [k, $$('.talk', e)])), ticks = $$('.ticks a');
  function tell(b) {
    show(flag, 1 - ease(b.hold, .25, 1), -40);
    NAMES.slice(1, 10).forEach((k, i) => { const next = NAMES[i + 2]; show(words[k], ease(b[k], k === 'say' ? 0 : .08, .2) * (1 - ease(b[next], 0, .08))); lines[k].forEach(e => { const j = +e.dataset.n || 0; show(e, ease(b[k], .16 + j * .13, .26 + j * .13), 10); }); });
    show(words.land, ease(b.out, .92, 1) * (1 - ease(b.dive, 0, .3)));
    const now = STEPS.findLastIndex(k => b[k] > 0), done = b.check > 0; ticks.forEach((e, i) => { const on = i === now && !done; if (e.on !== on) { e.on = on; on ? e.setAttribute('aria-current', 'step') : e.removeAttribute('aria-current'); } e.classList.toggle('done', i < now || done); }); show($('.ticks'), ease(b.events, 0, .15) * (1 - ease(b.check, 0, .08)), 0);
    root.classList.toggle('deep', b.dive >= 1); stage.classList.toggle('under', b.hold > .4);
  }

  /* ---- the scrolling, a little smoothed, and only while the stage is in the window ---- */
  let now = null, asleep = true, seenIt = false, before = 0;
  const target = () => { const r = make.getBoundingClientRect(), top = stage.getBoundingClientRect().top; return clamp((top - r.top) / Math.max(1, r.height - stage.offsetHeight)) * WHOLE; };
  function tick(t) {
    const to = target(), step = Math.min(.05, (t - before) / 1000 || .016); before = t; if (now === null || Math.abs(to - now) > 2.6) now = to;      // a jump is a jump
    now += (to - now) * (1 - Math.exp(-step * 11)); sway = sway.map((s, i) => s + (aim[i] - s) * (1 - Math.exp(-step * 4))); const still = now >= START.rules + BEATS.rules * .8 && Math.abs(to - now) < .0004 && Math.abs(aim[0] - sway[0]) + Math.abs(aim[1] - sway[1]) < .002; if (still) now = to;      // while something swirls, nothing sleeps
    draw(now, t); if (still || !seenIt || !root.classList.contains('moves')) asleep = true; else requestAnimationFrame(tick);
  }
  const wake = () => { if (asleep && seenIt && root.classList.contains('moves')) { asleep = false; before = performance.now(); requestAnimationFrame(tick); } }, again = () => { if (!moving()) return; measure(); if (now === null) now = target(); draw(now); wake(); };
  async function begin() {
    await Promise.all([500, 600, 700].map(n => document.fonts.load(`${n} 16px "Barlow Semi Condensed"`))).catch(() => 0);
    furnish(); born = performance.now() - 40000; if (moving()) { measure(); draw(now = target()); } root.classList.add('drawn');
    if (performance.getEntriesByType('navigation')[0]?.type === 'navigate') { const come = () => to(location.hash, 'instant'); come(); if (document.readyState !== 'complete') addEventListener('load', () => requestAnimationFrame(() => requestAnimationFrame(come)), { once: true }); }      // when all is loaded, the browser goes to the address once more, by its own lights
    new IntersectionObserver(([e]) => { seenIt = e.isIntersecting; wake(); }).observe(stage);
    addEventListener('scroll', wake, { passive: true }); new ResizeObserver(again).observe(stage); FLAT.addEventListener('change', again);
    addEventListener('pointermove', e => { if (e.pointerType === 'mouse') { aim = [(e.clientX / innerWidth - .5) * 2, (e.clientY / innerHeight - .5) * 2]; wake(); } }, { passive: true });
    matchMedia('(prefers-color-scheme: dark)').addEventListener('change', () => { furnish(); again(); }); new MutationObserver(() => { furnish(); again(); }).observe(root, { attributeFilter: ['data-theme'] });
    canvas.addEventListener('webglcontextlost', () => { lost = true; root.classList.remove('moves', 'drawn'); });      // the pictures come instead
  }

  /* By itself: the page scrolls through the making, slower where there is something to read, until somebody scrolls, presses a key or presses the button again. */
  const play = $('#play'); let going = 0; const place = v => make.offsetTop - parseFloat(getComputedStyle(stage).top) + v / WHOLE * (make.offsetHeight - stage.offsetHeight), pace = v => v < START.say ? .5 : v < START.check ? .2 : v < START.rise ? .34 : v < START.land ? .5 : v < START.dive ? .16 : .5;
  function halt() { if (!going) return; cancelAnimationFrame(going); going = 0; play.setAttribute('aria-pressed', 'false'); }
  play.addEventListener('click', () => { if (going) { halt(); return; } let v = target(), t0 = performance.now(); if (v >= WHOLE - .02) return; play.setAttribute('aria-pressed', 'true'); const on = t => { v = Math.min(WHOLE, v + Math.min(.05, (t - t0) / 1000) * pace(v)); t0 = t; scrollTo({ top: place(v), behavior: 'instant' }); if (v >= WHOLE) halt(); else going = requestAnimationFrame(on); }; going = requestAnimationFrame(on); });
  for (const k of ['wheel', 'touchstart']) addEventListener(k, e => { if (!play.contains(e.target)) halt(); }, { passive: true });
  addEventListener('keydown', e => { if (!play.contains(e.target) || !/^(Enter| )$/.test(e.key)) halt(); });
  const to = (hash, how) => { const k = /^#step-(\w+)$/.exec(hash)?.[1]; if (!(k in START) || !root.classList.contains('moves')) return false; halt(); scrollTo({ top: place(START[k] + BEATS[k] * .82), behavior: how }); return true; };      // a link to a step leads to its moment
  document.addEventListener('click', e => { const a = e.target.closest?.('a[href^="#step-"]'); if (a && to(a.hash, 'smooth')) e.preventDefault(); });
  // whoever walks through it with the keyboard is taken to where a button stands
  stage.addEventListener('focusin', e => { const s = e.target.closest('[data-stop], #flag'); if (!s || !s.classList.contains('off') || e.target.closest('.ticks, .guide')) return; const k = s.dataset.stop; halt(); scrollTo({ top: k ? place(START[k] + BEATS[k] * .7) : 0, behavior: 'instant' }); });
  const ready = begin();
  return { ready, draw, BEATS, START, WHOLE, STEPS, place, get at() { return now; }, lies: i => away[i], get born() { return born; }, notes, stops, reach, cams: () => cams };
})();
