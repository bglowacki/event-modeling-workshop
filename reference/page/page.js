// The board as a page: reads the outlines (reference/MODEL.md), draws them, lights journeys. No build step, no library.
const $ = s => globalThis.document?.querySelector(s);
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
const name = s => esc(s).replace(/([a-z0-9])(?=[A-Z])/g, '$1<wbr>').replace(/(\w[._])(?=\w)/g, '$1<wbr>');   // long names break between their words
const wire = s => esc(s).replace(/\*\*([^*]+)\*\*/g, '<b>$1</b>').replace(/\[([^\]]+)\]/g, '<u>$1</u>').replace(/(\w[._])(?=\w)/g, '$1<wbr>');
const slug = s => s.replace(/ł/gi, 'l').normalize('NFKD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
const plain = s => s.replace(/^\?\?\? /, '');
const uniq = a => [...new Set(a)];
const count = (n, one) => `${n} ${one}${n === 1 ? '' : 's'}`;
const LABEL = { event: 'Event', command: 'Command', view: 'View', screen: 'Screen', processor: 'Automation', caller: 'Outside caller' };
const NOTES = 'Findings', MID = 'Commands and views', SPECS = 'Specs';

/* ---------- 1. The outline → the model ----------
   One Markdown file a region, as reference/MODEL.md describes it. model.py reads it the same way; tests/test_model.py compares the two. */
const source = new Map();                                                      // a moment or a spec → its lines, for "Copy for Claude"
function parse(text) {
  const KEY = '[\\w.\\[\\]-]+', LOOSE = '(not sliced yet)', PEOPLE = { people: 'roles', events: 'events', outside: 'external' }, PARTS = ['given', 'when', 'then'];
  const NOTE = { '! ': 'problem', '? ': 'question', 'Assumed:': 'assumption', 'Accepted:': 'accepted' };
  const m = { region: '', lanes: { roles: [], events: [], external: [] }, workflows: [], specs: [], findings: [], fields: {}, log: [] }, lanes = m.lanes, bad = [], levels = [];
  const keyOf = l => l.match(RegExp(`^(${KEY}):`))?.[1], any = names => names.filter(Boolean).map(n => n.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('|') || '.^', no = why => { throw new Error(why); };
  const string = t => { const q = t.match(/^"(?:[^"\\]|\\.)*"/) || no('a quote is not closed'); return [JSON.parse(q[0]), t.slice(q[0].length)]; };
  const upTo = (t, end) => { let v; if (t[0] === '"') [v, t] = string(t); const e = t.match(end); return [v ?? (e ? t.slice(0, e.index) : t).trim(), e?.[0], e ? t.slice(e.index + e[0].length) : '']; };
  const list = t => { const out = []; for (t = t.trim(); t; t = t.trim()) { const [v, , rest] = upTo(t, /, /); out.push(v); t = rest; } return out; };
  const nameIn = (t, ends) => { if (t[0] === '"') { const [v, rest] = string(t); return [v, rest.trim(), true]; } const at = Math.min(t.length, ...ends.map(e => t.search(e)).filter(i => i >= 0)); return [t.slice(0, at).trim(), t.slice(at).trim(), false]; };
  const fieldsIn = t => { const out = []; for (t = t.trim(); t; t = t.replace(/^[, ]+/, '')) { let v; if (t[0] === '"') [v, t] = string(t); else { const e = t.match(RegExp(`, (?=-?${KEY}(?::|, |$)|")`)); [v, t] = e ? [t.slice(0, e.index), t.slice(e.index)] : [t, '']; } out.push(v.trim()); } return out; };
  const merged = (base, parts) => { const out = [...base]; for (const p of parts) { const gone = p.match(RegExp(`^-(${KEY})$`))?.[1], k = gone || keyOf(p), at = k ? out.findIndex(l => keyOf(l) === k) : -1; if (gone) { if (at >= 0) out.splice(at, 1); } else if (at < 0) out.push(p); else out[at] = p; } return out; };
  const braces = t => { const q = t.match(/^(?:(?:event|command|view) )?"(?:[^"\\]|\\.)*"/), at = t.indexOf(' {', q ? q[0].length : 0); return at >= 0 && t.endsWith('}') ? [t.slice(0, at), t.slice(at + 2, -1)] : [t, null]; };
  const declare = (n, inner) => { if (inner !== null) m.fields[n] = fieldsIn(inner); return n; };
  const ghost = n => n.startsWith('??? ') ? { placeholder: true } : {};

  const event = body => {
    const [head, inner] = braces(body), all = [...lanes.events, ...lanes.external], [n, rest, quoted] = nameIn(head, [RegExp(` \\((?:${any(all)})\\)$`)]), lane = rest.match(/^\((.*)\)$/)?.[1];
    return { name: declare(plain(n), inner), lane: lane !== undefined && (quoted || all.includes(lane)) ? lane : lanes.events[0] || m.region, ...ghost(n) };
  };
  const who = (kind, body) => {
    let [n, rest] = nameIn(body, [/: /, / \[/, RegExp(` \\((?:${any([...lanes.roles, lanes.processors])})\\)`), ...(kind === 'processor' ? [/ reads /, / calls /] : [])]), fields = [], actions = [], v, end;
    const t = { [n.startsWith('??? ') ? 'placeholder' : kind]: plain(n) }, role = rest.match(RegExp(`^\\((${any([...lanes.roles, lanes.processors])}|[^()]*)\\)\\s*`));      // a lane can have brackets of its own: Ordering (system)
    if (role) { t.role = role[1]; rest = rest.slice(role[0].length); }
    for (const w of ['reads', 'calls']) if (rest.startsWith(w + ' ')) [t[w], rest] = nameIn(rest.slice(6), [/: /, / \[/, / calls /]);
    for (rest = rest.replace(/^[: ]+/, ''); rest; rest = rest.trim()) { if (rest[0] === '[') { [v, end, rest] = upTo(rest.slice(1), /\]/); actions.push(v); } else { [v, end, rest] = upTo(rest, /, | (?=\[)/); fields.push(v); } }
    return { ...t, ...(fields.length ? { fields } : {}), ...(actions.length ? { actions } : {}) };
  };
  const item = body => { let [n, inner] = braces(body), kind = n.match(/^(event|command|view) (?=")/)?.[1]; if (kind) n = n.slice(kind.length + 1); return { name: n[0] === '"' ? JSON.parse(n) : n.trim(), kind, inner }; };

  let wf, sl, blank, moment, spec, actor, where, log = false, piece;
  text.split('\n').forEach((raw, n) => {
    const line = raw.trim();
    if (!line || line.startsWith('<!--')) return;
    try {
      if (line.startsWith('# ')) { log = line === '# Log' && !!m.region; if (!log && m.region) no('a file holds one domain, and here starts another'); if (!log) m.region = line.slice(2).trim(); return; }
      if (log) return m.log.push(line.replace(/^[- ]+/, ''));
      if (line.startsWith('## ')) { m.workflows.push(wf = { name: line.slice(3).trim(), moments: [] }); sl = moment = spec = where = undefined; return; }
      if (line.startsWith('### ')) {
        const [, title, status] = line.match(/^### (.*?)(?: \[([^[\]]*)\])?$/);
        if (!wf) no('a slice (###) stands in a workflow (##)');
        sl = title === LOOSE ? undefined : { slice: title.trim(), ...(status ? { status } : {}) }; moment = spec = where = undefined;
        if (sl) wf.moments.push(blank = { ...sl });                             // planned by name alone: a moment with nothing in it, until something stands there
        return;
      }
      if (line.startsWith('>') && wf) { wf.summary = (wf.summary ? wf.summary + '\n' : '') + line.slice(1).trim(); return; }
      if (!line.startsWith('- ')) {
        if (wf && !sl && !wf.moments.length) { wf.purpose = (wf.purpose ? wf.purpose + ' ' : '') + line; return; }
        no("expected a heading, or a list line starting with '- '");
      }
      const wide = raw.replace(/\t/g, '    '), indent = wide.length - wide.trimStart().length, body = line.slice(2).trim();
      while (levels.length && levels.at(-1) >= indent) levels.pop();
      const depth = levels.length; levels.push(indent);
      if (depth && piece) source.get(piece)[1] = n;

      const note = Object.keys(NOTE).find(p => body.startsWith(p));
      if (note) {                                                               // a note is about the line it stands under
        const f = { kind: NOTE[note], text: body };
        if (wf) Object.assign(f, depth && where ? { on: where } : sl ? { slice: sl.slice } : no('a note stands under the region, a slice or an element'), { workflow: wf.name });
        m.findings.push(f); return;
      }
      const at = body.indexOf(' '), word = at < 0 ? body : body.slice(0, at), rest = at < 0 ? '' : body.slice(at + 1);
      if (!wf) {
        const c = body.indexOf(': '), k = body.slice(0, c), v = body.slice(c + 2);
        if (PEOPLE[k]) lanes[PEOPLE[k]].push(...list(v));
        else if (k === 'system') lanes.processors = v;
        else if (k === 'place') [m.x, m.y] = v.split(' ').map(Number);
        else if (['project', 'language', 'replaces', 'page', 'timeline'].includes(k)) m[k] = v;
        else no(`'${k}' is not one of project, language, replaces, people, system, events, outside, place, page, timeline`);
        return;
      }
      if (body.startsWith('status: ') && !sl) { wf.status = body.slice(8); return; }
      if (!depth) {
        spec = actor = undefined;
        if (word === 'command' || word === 'view') {
          let [head, inner] = braces(rest); if (head[0] === '"') head = JSON.parse(head);
          moment = { ...sl, [word]: where = declare(plain(head), inner), ...ghost(head) };
        } else if (word === 'event') { const e = event(rest); moment = { ...sl, events: [e] }; where = e.name; }
        else if (['screen', 'caller', 'processor'].includes(word)) { actor = who(word, rest); moment = { ...sl, reader: actor }; where = actor[word] || actor.placeholder; }
        else if (word === 'spec') { if (!sl) no('a spec stands in a slice (###)'); m.specs.push(piece = spec = { slice: sl.slice, home: wf.name, title: rest, given: [], when: [], then: [] }); source.set(spec, [n, n]); return; }
        else no(`'${word}' is not one of command, view, event, screen, caller, processor, spec, or a note`);
        if (sl && wf.moments.at(-1) === blank) wf.moments.pop();
        wf.moments.push(piece = moment); source.set(moment, [n, n]); return;
      }
      if (spec) {
        if (!PARTS.includes(word)) no(`a spec has given, when and then, not '${word}'`);
        if (word === 'then' && rest.startsWith('refused')) spec.refused = rest.slice(7).replace(/^[: ]+/, '');
        else if (rest !== 'nothing' && rest !== 'no events') spec[word].push(item(rest));
        return;
      }
      if (!moment) no(`'${word}' stands under a command, a view or a screen`);
      if (word === 'image' && actor) { const [, src, w, h] = rest.match(/^(.*) (\d+)x(\d+)$/); actor.image = { src, w: +w, h: +h }; }
      else if (['screen', 'caller', 'processor'].includes(word)) { actor = who(word, rest); moment[moment.view ? 'reader' : 'trigger'] = actor; where = actor[word] || actor.placeholder; }
      else if (word === 'event') {
        if (moment.view) no("a view is fed with 'from', it stores no event");
        if (moment.reader && !moment.command) { moment.trigger = moment.reader; delete moment.reader; }     // a screen and the events it leads to, before there are commands
        const e = event(rest); (moment.events ??= []).push(e); where = e.name;
      } else if (word === 'from' && moment.view) (moment.fed_by ??= []).push(rest[0] === '"' ? JSON.parse(rest) : plain(rest));
      else no(`'${word}' can't stand here: under a command a screen, caller or processor and its events; under a view 'from <event>' and who reads it`);
    } catch (err) { bad.push(`line ${n + 1}: ${err.message}: ${line.slice(0, 80)}`); }
  });
  if (!m.region) bad.unshift("line 1: the file starts with '# <region>'");
  if (bad.length) no(bad.slice(0, 12).join('\n'));

  const moments = m.workflows.flatMap(w => w.moments.map(mo => [w.name, mo])), kinds = {}, homes = {};
  for (const [w, mo] of moments) { for (const e of mo.events || []) kinds[plain(e.name)] ??= 'event'; for (const k of ['command', 'view']) if (mo[k]) kinds[mo[k]] = k; if (mo.slice) (homes[mo.slice] ??= []).push(w); }
  for (const s of m.specs) {
    for (const k of PARTS) s[k] = s[k].map(({ name: n, kind, inner }) => {
      kind ||= n.startsWith('??? ') ? 'placeholder' : kinds[n] || 'event';
      const only = inner !== null && /^only(?: |$)/.test(inner), parts = fieldsIn(only ? inner.slice(4) : inner || ''), fields = only ? parts : merged(m.fields[plain(n)] || [], parts);
      return { name: n, ...(kind !== 'event' ? { kind } : {}), ...(fields.length ? { fields } : {}) };
    });
    if (homes[s.slice][0] !== s.home) s.workflow = s.home;
    delete s.home; s.side = s.when.length ? 'command' : 'view';
  }
  return Object.fromEntries(Object.entries(m).filter(([k, v]) => ['region', 'lanes', 'workflows', 'x', 'y'].includes(k) || (Array.isArray(v) ? v.length : typeof v === 'object' ? Object.keys(v).length : v)));
}

/* ---------- 2. The model → cards and arrows ----------
   A moment takes one column, or one per event.
   An arrow with `miss` stands for a command nobody has modelled yet; one with `rule` says that only a spec gives the event to that command or view.
   `over` is for the cards in other domains where a walk goes on from this one: join() finds them. `home`: whose name each is, on a board of several domains. */
function build(m, home = new Map()) {
  const cards = [], arrows = [], slices = [], chapters = [], broken = [];
  const events = {}, views = {}, screens = {}, ids = {}, asked = {};
  const system = m.lanes.processors || 'System', outside = new Set(m.lanes.external || []);
  let col = -1, here = null, last = null, chapter;
  const id = s => { ids[s] = (ids[s] || 0) + 1; return ids[s] > 1 ? s + '-' + ids[s] : s; };
  const add = (kind, title, lane, c, more) => {
    const n = { id: id(slug(kind + '-' + title)), kind, name: title, lane, col: c, chapter, region: m.region, in: [], out: [], over: { in: [], out: [] }, ...more };
    cards.push(n); here?.push(n);
    return n;
  };
  const link = (a, b, more) => { const e = { a, b, ...more }; arrows.push(e); a.out.push(e); b.in.push(e); };
  const latest = (map, key, who) => { const n = map[key]?.at(-1); if (!n) broken.push({ who, text: `names “${key}”, which nothing earlier records` }); return n; };
  const laneOf = t => t.role || t.caller || system;
  const actor = (t, c) => {
    const title = t.placeholder || t.screen || t.caller || t.processor;
    const n = add(t.screen || t.placeholder ? 'screen' : t.caller ? 'caller' : 'processor', title, laneOf(t), c, { lines: t.fields, actions: t.actions, calls: t.calls, ghost: !!t.placeholder });
    if (t.screen) screens[t.screen] = n;
    if (t.calls && !home.has(t.calls)) asked[t.calls] = n;                      // of a third party we see no more than its answer; what another domain does with a call is on its own timeline
    return n;
  };
  const sends = new Set(m.workflows.flatMap(w => w.moments).filter(o => o.command && o.trigger?.processor).map(o => o.trigger.processor + '|' + o.trigger.reads));

  for (const wf of m.workflows) {
    const start = col + 1;
    chapter = wf.name; last = null;
    for (const mo of wf.moments) {
      here = [];
      const t = mo.trigger, r = mo.reader, evs = mo.events || [], first = col + 1;
      if (mo.view) {
        const v = add('view', mo.view, MID, ++col, { ghost: mo.placeholder });
        for (const e of mo.fed_by || []) { const n = latest(events, e, mo.view); if (n) link(n, v); }
        (views[mo.view] ??= []).push(v);
        if (r && !(r.processor && sends.has(r.processor + '|' + mo.view))) link(v, actor(r, col));      // a processor stands once, over the command it sends
      } else if (r && !mo.command && !evs.length) {                             // a screen whose view isn't modelled yet
        actor(r, ++col);
      } else {
        const c = ++col;
        let from = null;
        if (t) {
          const s = screens[t.screen], same = s && (!t.role || t.role === s.lane) && !t.fields && !t.actions && s.col >= c - 1;      // the screen just drawn is the one acted on, unless it is someone else's of the same name
          from = same ? s : actor(t, c);
          if (t.reads) { const v = latest(views, t.reads, t.processor); if (v) link(v, from); }
          else if (t.processor) last?.cards.filter(n => last.name === mo.slice && outside.has(n.lane)).forEach(n => link(n, from));
        }
        const cmd = mo.command && add('command', mo.command, MID, c);
        if (cmd && from) link(from, cmd);
        const made = evs.map((e, i) => {
          const n = add('event', plain(e.name), e.lane, col = c + i, { ghost: e.placeholder });
          (events[n.name] ??= []).push(n);
          return n;
        });
        evs.forEach((e, i) => {
          if (cmd) link(cmd, made[i]);
          else if (from) link(from, made[i], { miss: 'command' });
          if (outside.has(e.lane) && asked[e.lane]) { link(asked[e.lane], made[i]); delete asked[e.lane]; }   // an outside system answers what we last asked of it
        });
      }
      if (mo.slice) {
        if (last?.name !== mo.slice) slices.push(last = { name: mo.slice, chapter, from: first, cards: [] });      // one planned by name alone has a column and no cards
        last.status ||= mo.status; last.to = col;
        last.cards.push(...here);
      } else last = null;
      for (const n of here) { n.moment = mo; n.slice = mo.slice; }
    }
    chapters.push({ ...wf, from: start, to: Math.max(start, col) });
  }
  here = null;

  const find = (title, c = 0, side = 1) => {                                    // the card of that name nearest to a column, looking right (1) or left (-1) first
    const all = cards.filter(n => n.name === title && n.lane !== NOTES);
    return (side < 0 ? all.findLast(n => n.col <= c) : all.find(n => n.col >= c)) || all[0];
  };
  const specs = (m.specs || []).map((sp, i) => {
    const run = slices.find(s => s.name === sp.slice && (!sp.workflow || s.chapter === sp.workflow)), part = k => (sp[k] || []).map(x => ({ ...x, name: plain(x.name) }));
    const s = { ...sp, i, id: id('spec-' + slug(sp.title)), query: !!sp.side && sp.side !== 'command', run, given: part('given'), when: part('when'), then: part('then') };
    s.names = new Set([...s.given, ...s.when, ...s.then].map(x => x.name));
    return s;
  });
  const told = new Set(specs.flatMap(s => s.then.map(x => x.name)));            // an outcome only its specs tell needs no card
  for (const s of specs) {
    const who = `Spec “${s.title}”`, own = s.run?.cards.find(n => n.kind === (s.query ? 'view' : 'command'));
    if (!s.run) { broken.push({ who, text: `belongs to the slice “${s.slice}”, which isn’t on the board` }); continue; }
    for (const x of [...s.given, ...s.when]) if (!find(x.name) && !told.has(x.name)) broken.push({ who, text: `uses “${x.name}”, which isn’t on the board` });
    for (const x of s.given) {
      const e = find(x.name, own?.col, -1);
      if (!e || !own || e.kind !== 'event') continue;
      if (!e.in.some(a => a.a === own) && !cards.some(n => n.name === own.name && n.in.some(a => a.a.name === e.name))) link(e, own, { rule: true });
    }
  }

  const loose = uniq([...told]).filter(x => !find(x)).map(x => ({ name: x, specs: specs.filter(s => s.names.has(x)) }));
  const wide = [];
  for (const f of m.findings || []) {
    const run = !f.on && slices.find(s => s.name === f.slice), about = f.on ? cards.find(n => n.name === f.on && (!f.workflow || n.chapter === f.workflow)) : run?.cards?.at(-1);
    if (about) add(f.kind || 'problem', f.text, NOTES, about.col, { about });
    else if (run) add(f.kind || 'problem', f.text, NOTES, run.to, { of: run });   // its slice has no cards yet
    else if (f.on || f.slice) broken.push({ who: f.on || f.slice, text: 'has a note, but isn’t on the board' });
    else wide.push(f);
  }
  const used = new Set(cards.map(n => n.lane)), lanesOf = k => cards.filter(n => n.kind === k).map(n => n.lane);
  const top = uniq([...lanesOf('caller'), system, ...(m.lanes.roles || []), ...lanesOf('screen')]).filter(l => used.has(l));
  const lanes = [...top, MID, ...uniq([...m.lanes.events, ...outside, ...lanesOf('event')]).filter(l => used.has(l)), ...(used.has(NOTES) ? [NOTES] : []), ...(specs.length ? [SPECS] : [])];
  return { cards, arrows, slices, chapters, specs, lanes, top, broken, loose, wide, outside, find, cols: col + 1 };
}

/* ---------- 3. Fields: where does each value come from? ----------
   The example values in the specs answer that. A value is copied when the command, or an event given before it, holds the same field with the same value;
   renamed when only the value is the same; made from others when it contains theirs. What the examples can't show is written into the field:
   "enabled_by: anna ← signed-in user" (a source outside the model), "branch: main ← RepositoryAdded.default_branch", or "customer_id: c-1 ← ?" (nobody knows yet).
   `model.py fields` answers the same questions in words. */
function trail(m, g) {
  const parse = l => { const [, key, value, from] = String(l).match(/^([\w.\[\]-]+):\s*(.*?)(?:\s*←\s*(.+))?$/) || []; return key && { name: key, value, from }; };
  const declared = m.fields || {}, told = new Set(g.specs.flatMap(s => s.then.map(x => x.name)));
  const item = x => ({ name: x.name, raw: x.fields || [] }), own = n => ({ name: n, raw: declared[n] || [] });
  const tales = [
    ...g.specs.map(s => ({ given: s.given.map(item), when: s.when.map(item), then: s.then.map(item), query: s.query })),
    ...m.workflows.flatMap(w => w.moments).flatMap(mo => (mo.view ? [mo.view] : (mo.events || []).map(e => plain(e.name))).filter(n => declared[n] && !told.has(n))      // what no spec tells yet, as the timeline has it
      .map(n => ({ given: (mo.fed_by || []).map(own), when: mo.command ? [own(mo.command)] : [], then: [own(n)], query: !!mo.view, early: true }))),
  ];
  const parts = t => [...t.given, ...t.when, ...t.then];
  const examples = new Set(tales.flatMap(parts).flatMap(x => x.raw.map(l => parse(l)?.value)));
  const F = {};                                                                 // element → Map(field → Map(example → times used))
  for (const x of tales.flatMap(parts)) {
    x.fields = x.raw.map(parse).filter(f => f && !examples.has(f.name));         // "s-1: revoked" is a row of a list, not a field
    for (const f of x.fields) { const k = (F[x.name] ??= new Map()), v = k.get(f.name) || new Map(); v.set(f.value, (v.get(f.value) || 0) + 1); k.set(f.name, v); }
  }
  const said = {};                                                              // the example written beside the element, once
  for (const el in declared) for (const f of declared[el].map(parse)) if (f) { said[el + '|' + f.name] = f.value; const k = (F[el] ??= new Map()); if (!k.has(f.name)) k.set(f.name, new Map([[f.value, 0]])); }
  const usual = (el, field) => said[el + '|' + field] ?? [...(F[el]?.get(field) || [['']])].sort((a, b) => b[1] - a[1])[0][0];
  const known = uniq([...g.cards.map(n => n.name), ...Object.keys(F)]);

  const S = {}, born = new Map(), found = new Set(), bare = t => t.toLowerCase().replace(/[^a-z0-9]/g, '');
  const keep = (el, field, list) => { const k = (S[el + '|' + field] ??= []), w = k.find(o => o.worked); for (const s of list) if (s.worked && w) w.worked = uniq([...w.worked, ...s.worked]); else if (!k.some(o => o.el === s.el && o.field === s.field && o.out === s.out && o.gap === s.gap && o.actor === s.actor)) k.push(s); };
  const written = (text, pool) => {
    if (text === '?') return { gap: 'Nobody knows yet where it comes from.' };
    const el = known.filter(k => text === k || text.startsWith(k + '.')).sort((a, b) => b.length - a.length)[0], field = el && text.slice(el.length + 1);
    if (el) return field && F[el] && !F[el].has(field) ? { gap: `${el} has no field “${field}”.` } : { el, field };
    const p = pool.find(x => x.fields.some(f => f.name === text));
    return p ? { el: p.name, field: text } : /^\S+\.\S+$/.test(text) ? { gap: `Nothing in the model is called “${text}”.` } : { out: text };
  };
  const holds = x => [...x.fields.map(o => ({ el: x.name, field: o.name, value: o.value })),      // a spec may leave out fields it doesn't need: take those from the other specs
    ...[...(F[x.name]?.keys() || [])].filter(k => !x.fields.some(o => o.name === k)).map(k => ({ el: x.name, field: k, value: usual(x.name, k), left: true }))];
  const evidence = (f, pool, copiesOnly) => {
    const all = pool.flatMap(holds), said = copiesOnly || !/[^*]/.test(f.value) ? [] : all.filter(o => !o.left);
    const same = all.find(o => o.field === f.name && o.value === f.value) || said.find(o => o.value === f.value);
    return same ? [same] : said.filter(o => o.value.length > 2 && f.value.includes(o.value)).map(o => ({ ...o, part: true }));
  };
  for (const t of tales) {
    for (const x of t.when) for (const f of x.fields) {                         // a command takes what its screen asks for, else what an earlier event holds; never from an event it stores itself
      const c = g.cards.find(n => n.kind === 'command' && n.name === x.name), who = c?.in.find(e => !e.rule)?.a, asked = who?.lines?.some(l => bare(l).length > 2 && bare(f.name).startsWith(bare(l)));
      const hit = f.from ? [written(f.from, [...t.given, ...(who?.in || []).map(e => ({ name: e.a.name, fields: [...(F[e.a.name]?.keys() || [])].map(k => ({ name: k })) }))])] : asked ? [{ actor: who }] : evidence(f, t.given.filter(y => !c?.out.some(e => e.b.name === y.name)), true);
      if (hit.length) keep(x.name, f.name, hit);
    }
    for (const x of t.then) for (const f of x.fields) {
      const pool = [...t.when, ...t.given], hit = f.from ? [written(f.from, pool)] : evidence(f, pool), by = t.when[0]?.name, key = [x.name, f.name, by].join('|');
      if (hit.length) { keep(x.name, f.name, hit); found.add(key); }
      else if (t.query) keep(x.name, f.name, [{ worked: uniq(t.given.map(y => y.name)) }]);
      else if (!t.early) born.set(key, { el: x.name, field: f.name, by });
      else if (pool.some(y => y.fields.length)) keep(x.name, f.name, [{ gap: `${pool[0].name} doesn’t carry it.` }]);
    }
  }
  const sources = (el, field) => {
    const lane = g.cards.find(n => n.name === el && g.outside.has(n.lane))?.lane, who = g.cards.find(n => n.name === el && n.kind === 'command')?.in.find(e => !e.rule)?.a;
    return lane ? [{ out: lane }] : S[el + '|' + field] || (who ? [{ actor: who }] : [...born.values()].some(b => b.el === el && b.field === field) ? [{ starts: true }] : []);
  };
  const pairs = Object.keys(F).flatMap(el => [...F[el].keys()].map(field => ({ el, field })));
  return { F, parse, usual, sources,
    varies: (el, field) => (F[el]?.get(field)?.size || 0) > 1,
    goes: (el, field) => pairs.filter(p => sources(p.el, p.field).some(s => s.el === el && s.field === field)),
    gaps: pairs.flatMap(p => sources(p.el, p.field).filter(s => s.gap).map(s => ({ ...p, why: s.gap }))),
    born: [...born].filter(([k]) => !found.has(k)).map(([, b]) => b) };
}

/* ---------- 4. Several domains: both ends of what crosses ----------
   What a domain shows at its edge, every end that has no match in the other domain (reference/CHECKLIST.md, Between domains), and the arrows between them.
   model.py works them out the same way and says them in the same words; tests/test_model.py compares the two. */
const AHEAD = { planned: '○ ', 'in progress': '◐ ' };                           // before what crosses, until the slice it stands in is done
const ARROW_RULES = { event: ['Event nobody sends', 'Field nobody sends'], call: ['Call nobody takes', 'Call nobody makes'] };      // the ends without a match that an arrow carries
function ends(m) {                                                              // names: its own, then its parts'; records: its events, with their fields' names; stored: where; crosses: an event taken in, a ⚙ that calls, a caller of a command or of a view; people: who has a screen here, and every place they use one
  const key = l => l.match(/^([\w.\[\]-]+):/)?.[1], items = (m.specs || []).flatMap(s => [...s.given, ...s.when, ...s.then]);
  const rows = new Set(items.flatMap(x => x.fields || []).filter(key).map(l => l.slice(key(l).length + 1).trim()));         // "s-1: revoked" is a row of a list, not a field
  const keys = n => uniq([...(m.fields?.[n] || []), ...items.filter(x => plain(x.name) === n).flatMap(x => x.fields || []).filter(l => !rows.has(key(l)))].map(key).filter(Boolean));
  const names = uniq([m.region, ...m.lanes.events.map(l => l.replace(/ \(from code\)$/, ''))]), records = new Map(), stored = new Map(), crosses = [], people = new Map(m.lanes.roles.map(p => [p, []])), moments = m.workflows.flatMap(w => w.moments.map(mo => ({ ...mo, wf: w.name })));
  const status = {}; for (const mo of moments) status[mo.wf + '\n' + mo.slice] ||= mo.status;
  const place = (slice, wf) => ({ slice, wf, mark: AHEAD[status[wf + '\n' + slice]] || '' }), store = (n, at) => stored.set(n, [...(stored.get(n) || []), at]);
  for (const mo of moments) {
    const at = place(mo.slice, mo.wf), cross = (kind, other, what, keys = []) => { if (!names.includes(other)) crosses.push({ kind, other, what, keys, ...at }); };
    for (const e of mo.events || []) if (m.lanes.external.includes(e.lane)) cross('event', e.lane, (e.placeholder ? '??? ' : '') + e.name, keys(e.name)); else { records.set(e.name, keys(e.name)); store(e.name, at); }
    for (const t of [mo.trigger, mo.reader]) {
      if (t?.calls) cross('calls', t.calls, '⚙ ' + (t.processor || '?'));
      if (t?.caller) cross(mo.view ? 'view' : 'command', t.caller, mo.view || mo.command || t.fields?.[0] || '?');
      if (t?.role && t.role !== m.lanes.processors && (t.screen || t.placeholder)) people.set(t.role, [...(people.get(t.role) || []), { what: t.screen || '??? ' + t.placeholder, ...at }]);
    }
  }
  for (const s of m.specs || []) if (s.when.length) for (const x of s.then) {
    const n = plain(x.name); if (!records.has(n)) records.set(n, keys(n));
    store(n, place(s.slice, s.workflow || moments.find(mo => mo.slice === s.slice)?.wf));
  }
  return { region: m.region, names, records, stored, crosses, people: new Map([...people].filter(([, at]) => at.length)), commands: moments.some(mo => mo.command) };
}
function homes(board) {                                                         // whose name each is: the domain that goes by it, its own name before another's part. Any other name is a third party's
  const home = new Map();
  for (const e of board) for (const n of e.names.slice(1)) if (!home.has(n)) home.set(n, e);
  for (const e of board) home.set(e.region, e);
  return home;
}
function looseEnds(board) {                                                     // a name is the same on both ends or it doesn't match: nothing is guessed. `of` is the event or call an end is about
  const home = homes(board), out = new Map(), spelt = new Map(), outside = new Set(board.flatMap(e => e.crosses.map(x => x.other)));
  const loose = (rule, a, b, what, slice, of = what) => { const k = [rule, a.region, b.region, what].join('\n'); if (!out.has(k)) out.set(k, { rule, from: a.region, to: b.region, what, slice, of }); };
  for (const e of board) for (const { kind, other, what, keys, slice } of e.crosses) {
    const o = home.get(other); if (!o) continue;                                // a third party
    const back = o.crosses.filter(x => home.get(x.other) === e).map(x => x.kind), sent = o.records.get(plain(what));
    if (kind === 'event' && o.records.size) {
      if (!sent) loose('Event nobody sends', o, e, what, slice);
      else if ([...o.records.values()].some(k => k.length)) for (const k of keys) if (!sent.includes(k)) loose('Field nobody sends', o, e, `${plain(what)}.${k}`, slice, what);
    } else if (kind === 'calls' && o.commands && !back.includes('command') && !back.includes('view')) loose('Call nobody takes', e, o, what, slice);
    else if (kind === 'command' && o.commands && !back.includes('calls')) loose('Call nobody makes', o, e, what, slice);
    else if (kind === 'view') loose('Direct read', o, e, what, slice);
  }
  for (const e of board) for (const n of uniq([...e.names, ...e.crosses.map(x => x.other)])) {
    const k = n.toLowerCase().replace(/[^\p{L}\p{N}]+/gu, ''), by = spelt.get(k) || spelt.set(k, new Map()).get(k);
    by.set(n, [...(by.get(n) || []), e.region]);
  }
  return [...out.values(), ...[...spelt].filter(([k, by]) => k && by.size > 1 && [...by.keys()].some(n => outside.has(n))).map(([, by]) => ({ rule: 'One system, two names', names: Object.fromEntries(by) }))];
}
function arrows(board) {                                                        // one for each two boxes, kind and direction. Its items are the events; or the calls, as many as the end that names more of them has, each with everything the other end names: no outline says which ⚙ sends which command
  const home = homes(board), off = looseEnds(board), ways = new Map();
  for (const e of board) for (const { kind, other, what, keys, ...at } of e.crosses) {
    const o = home.get(other), there = o ? o.region : other, name = plain(what), way = JSON.stringify([kind === 'event' ? kind : 'call', ...(kind === 'calls' ? [e.region, there] : [there, e.region])]);
    if (!ways.has(way)) ways.set(way, [new Map(), new Map(), new Map()]);
    const [sent, taken, read] = ways.get(way), end = kind === 'calls' ? sent : kind === 'view' && o ? read : taken;      // what each end names, and where; a domain's views that another reads stand apart
    end.set(name, [...(end.get(name) || []), { what, ...at }]);
    if (kind === 'event' && o) sent.set(name, (o.stored.get(name) || []).map(p => ({ what, ...p })));
  }
  const once = places => [...new Map(places.map(p => [JSON.stringify(p), p])).values()], every = end => [...end.values()].flat(), ahead = places => places.length > 0 && places.every(p => p.mark);      // built once is built
  return [...ways].filter(([, [sent, taken]]) => sent.size || taken.size).map(([way, [sent, some, read]]) => {      // a view read directly is no arrow, but an end without a match
    const [kind, from, to] = JSON.parse(way), taken = some.size ? some : read;
    return { kind, from, to, items: [...(kind === 'event' || taken.size >= sent.size ? taken : sent).keys()].map(name => {
      const start = once(sent.get(name) || (kind === 'call' ? every(sent) : [])), end = once(taken.get(name) || every(taken));
      return { what: (taken.has(name) ? end : start)[0].what, from: start, to: end, planned: ahead(start) || ahead(end), off: off.filter(x => ARROW_RULES[kind].includes(x.rule) && x.from === from && x.to === to && plain(x.of) === name) };
    }) };
  });
}
function join(regions) {                                                        // where a walk goes on in another domain: from card to card, over what the arrows between two domains carry. So not over an end without a match, nor to a view that another domain reads directly
  const board = regions.map(r => r.e), home = homes(board), whose = name => regions.find(r => r.e === home.get(name));
  const meet = (from, to) => { for (const n of from) n.over.out.push(...to); for (const n of to) n.over.in.push(...from); };
  const sent = ({ g }, name) => {                                               // the event where it is stored; or, when only a scenario tells it, the command that stores it then
    const own = g.cards.filter(n => n.kind === 'event' && n.name === name && !g.outside.has(n.lane));
    return own.length ? own : uniq(g.specs.filter(s => !s.query && s.then.some(x => x.name === name)).flatMap(s => s.run?.cards.filter(n => n.kind === 'command') || []));
  };
  for (const { kind, from, to, items } of arrows(board)) {
    const a = whose(from), b = whose(to); if (!a || !b) continue;               // a third party
    if (kind === 'call') meet(a.g.cards.filter(n => n.calls && whose(n.calls) === b), b.g.cards.filter(n => n.kind === 'caller' && !n.moment.view && whose(n.name) === a));
    else for (const { what, off } of items) if (!off.length) meet(sent(a, plain(what)), b.g.cards.filter(n => n.name === plain(what) && b.g.outside.has(n.lane) && whose(n.lane) === a));
  }
}
function assemble(all) {                                                        // a board, from its outlines: each domain read and drawn up, then joined to the others. One whose outline is missing or has a mistake is left out, and `lost` says why
  for (const r of all) if (!r.lost) try { r.m = parse(r.text); r.e = ends(r.m); } catch (err) { r.lost = `${r.file || 'An outline'} has a mistake (${err.message.split('\n')[0]})`; }
  const regions = all.filter(r => !r.lost), home = homes(regions.map(r => r.e));
  for (const r of regions) { r.g = build(r.m, home); r.T = trail(r.m, r.g); }
  join(regions);
  return regions;
}
function says(x) {
  if (x.names) return `${x.rule}: ` + Object.entries(x.names).map(([n, by]) => `'${n}' in ${by.join(' and ')}`).join(', ');
  const { rule, from: a, to: b, what } = x, at = x.slice ? ` in slice '${x.slice}'` : '';
  return `${rule}: ` + {
    'Event nobody sends': `${b} takes in '${what}'${at}, but ${a} doesn't record it`,
    'Field nobody sends': `${b} knows '${what}'${at}, but ${a} doesn't send it`,
    'Call nobody takes': `${a} calls ${b}${at}, but nothing in ${b} has ${a} as its caller`,
    'Call nobody makes': `${b} has ${a} as the caller of '${what}'${at}, but nothing in ${a} calls ${b}`,
    'Direct read': `${a} reads '${what}' straight from ${b}${at}; by the book, it would have a view of its own, fed by events from ${b}`,
  }[rule];
}
const lacks = ({ rule, from: a, to: b, what, of }) => ({                          // the same in the list under an arrow, where the event or call is already named
  'Event nobody sends': `${a} doesn’t record it`, 'Field nobody sends': `${a} doesn’t send its field “${what.slice(plain(of).length + 1)}”`, 'Call nobody takes': `nothing in ${b} has ${a} as its caller`, 'Call nobody makes': `nothing in ${a} calls ${b}` })[rule];
function screensOf({ e, g }, who) {                                             // a person's screens in one domain: each once in every workflow they use it in, with the places they do and the first card to go to
  const rows = new Map();
  for (const p of e.people.get(who) || []) {
    const key = JSON.stringify([p.wf, p.what]), own = g.cards.filter(n => n.kind === 'screen' && n.lane === who && n.name === plain(p.what));
    if (!rows.has(key)) rows.set(key, { wf: p.wf, what: p.what, at: [], card: own.find(n => n.chapter === p.wf) || own[0] });      // a screen acted on right where the story before left it has no second card
    rows.get(key).at.push(p);
  }
  return [...rows.values()];
}
const touches = (x, region) => x.names ? Object.values(x.names).flat().includes(region) : x.from === region || x.to === region;

function inColumn(names, ways) {                                                // the order of the boxes that makes the arrows shortest. Of equal ones the first by name, so it is the same every time, whatever order the files come in
  const all = [...names].sort((a, b) => a < b ? -1 : 1), n = all.length, at = new Map(all.map((x, i) => [x, i])), near = all.map(() => Array(n).fill(0));
  for (const w of ways) { const a = at.get(w.from), b = at.get(w.to); near[a][b]++; near[b][a]++; }
  if (n > 16) {                                                                 // too many to try every order: move one box at a time for as long as that helps
    const long = o => { const row = new Map(o.map((x, i) => [x, i])); return ways.reduce((sum, w) => sum + Math.abs(row.get(w.from) - row.get(w.to)), 0); };
    let best = all, least = long(all);
    for (let again = true; again;) { again = false; for (const x of all) for (let i = 0; i < n; i++) { const rest = best.filter(y => y !== x), o = [...rest.slice(0, i), x, ...rest.slice(i)], sum = long(o); if (sum < least) [best, least, again] = [o, sum, true]; } }
    return best;
  }
  const full = 2 ** n - 1, cut = new Int32Array(full + 1), below = new Int32Array(full + 1);      // for every set of boxes that could stand on top: how many arrows leave it, and how long all arrows are from there down
  for (let s = 1; s <= full; s++) { const v = 31 - Math.clz32(s), t = s ^ 1 << v; cut[s] = cut[t]; for (let u = 0; u < n; u++) cut[s] += t >> u & 1 ? -near[v][u] : near[v][u]; }
  const next = s => { let best, least = Infinity; for (let v = 0; v < n; v++) if (!(s >> v & 1)) { const t = s | 1 << v; if (cut[t] + below[t] < least) { least = cut[t] + below[t]; best = v; } } return [best, least]; };
  for (let s = full - 1; s >= 0; s--) below[s] = next(s)[1];
  const out = []; for (let s = 0; s < full; s |= 1 << at.get(out.at(-1))) out.push(all[next(s)[0]]);
  return out;
}
function lay(names, ways) {                                                     // which way every arrow goes: neighbours are joined straight, side by side; the others go round the sides, calls left and events right, on tracks
  const order = inColumn(names, ways), row = new Map(order.map((n, i) => [n, i])), places = order.map(() => ({})), tracks = {};
  const all = ways.map((w, i) => { const a = row.get(w.from), b = row.get(w.to); return { ...w, i, a, b, upper: Math.min(a, b), far: Math.abs(a - b) }; });
  for (const kind of ['call', 'event']) {
    const mine = all.filter(w => w.kind === kind), round = mine.filter(w => w.far > 1), taken = [];
    for (const w of mine) if (w.far === 1) { w.among = mine.filter(o => o.far === 1 && o.upper === w.upper).length; w.nth = w.among > 1 && w.a > w.b ? 1 : 0; }      // of two, one goes down and one goes up
    places.forEach((box, r) => {                                                // from the top of a box's side: what goes up, the nearest first, then what goes down, the nearest last. So the arrows of one box don't cross
      const down = round.filter(w => w.upper === r), up = round.filter(w => w.upper + w.far === r);
      const side = [...up.sort((x, y) => x.far - y.far || x.i - y.i), ...down.sort((x, y) => y.far - x.far || y.i - x.i)];
      side.forEach((w, k) => { w[w.a === r ? 'leaves' : 'enters'] = k; });
      box[kind] = side.length;
    });
    for (const w of round) w.span = [w.a * 1000 + w.leaves, w.b * 1000 + w.enters].sort((x, y) => x - y);
    for (const w of round.sort((x, y) => x.span[1] - x.span[0] - (y.span[1] - y.span[0]) || x.i - y.i)) {      // the shortest first, on the nearest track that is free all along
      w.track = taken.findIndex(track => track.every(o => o.span[1] < w.span[0] || w.span[1] < o.span[0]));
      if (w.track < 0) w.track = taken.push([]) - 1;
      taken[w.track].push(w);
    }
    tracks[kind] = taken.length;
  }
  return { order, ways: all, places, tracks };
}
const NEAR = 24, PLACE = 25;                                                    // px from a box to the first track beside it, and between two arrows on its side
function widths(tracks, room) {                                                 // never wider than the screen: many tracks move closer together before the boxes get too narrow to read
  const n = Math.max(tracks.call, tracks.event), step = n && Math.min(10, ((room - 150) / 2 - NEAR - 6) / n), side = n ? NEAR + step * (n - 1) + 6 : 14;
  return { side, step, box: Math.min(280, Math.floor(room - 2 * side)) };
}

/* ---------- 5. What lights up ----------
   A shape is { lit: Map(card → 'core' | 'far'), lines: [{ a, b, kind }], steps: [card], tags, chips, specs }. A journey can run through several domains. It also has
   legs: its steps, a stretch in one domain after another; enters: card → the step where a stretch comes in; offers: card → what the reader can pick from there. */
const isData = n => ['event', 'command', 'view'].includes(n.kind);
const isEdge = n => isData(n) || n.kind === 'processor';

const callAt = n => n.kind === 'caller' ? n.moment.command || n.lines?.[0] || '?' : n.name;      // what a call is known by at either end: the ⚙ that makes it, the command it leads to
function journey(g, start, picks = new Map()) {                                 // from what started it to every screen it ends on, through every domain on the way. A person's decision, or a rule that checks the fact, starts another journey: that part stays pale
  const lit = new Map(), lines = new Map(), offers = new Map(), entered = new Set([start]);
  const put = (map, x, kind) => { if (kind === 'core' || !map.has(x)) map.set(x, kind); };
  const reach = (from, dir, kind) => {                                          // inside one domain
    const all = new Set(from), core = kind === 'core';
    for (const n of all) {                                                      // it grows on the way
      put(lit, n, kind);
      if (core && n.kind === 'screen' && !n.calls && n !== start) continue;
      for (const e of n[dir]) {
        const next = dir === 'in' ? e.a : e.b, rule = core && e.rule;
        if (rule && n !== start) continue;
        put(lines, e, kind); put(lit, next, kind);
        if (!rule) all.add(next);                                               // a rule that checks the start itself is lit with it, but nothing goes that way
      }
    }
    return [...all];
  };
  const follow = (from, dir) => { const cards = reach(from, dir, 'core'); reach(cards, dir, 'far'); return cards; };
  const exits = (n, dir) => {                                                   // the cards where it goes on in other domains. No outline says which ⚙ sends which command: where a call could lead to several, or come from several, the reader picks one
    const ends = n.over[dir], names = n.calls || n.kind === 'caller' ? uniq(ends.map(callAt)) : [];
    if (names.length < 2) return ends;
    offers.set(n, { dir, names, picked: picks.get(n) });
    return ends.filter(x => callAt(x) === picks.get(n));
  };
  const onward = (cards, dir) => {                                              // a leg for each domain that these cards lead to, and each followed to its end before the next. Every way in is taken once, so a circle ends
    const into = new Map();
    for (const n of inTime(cards)) for (const x of exits(n, dir)) if (!entered.has(x)) { entered.add(x); into.set(x.region, [...(into.get(x.region) || []), x]); }
    return [...into.values()].flatMap(from => {
      const own = follow(from, dir), leg = { from, via: (dir === 'in' ? 'to ' : 'from ') + cards[0].region, steps: inTime(own) }, more = onward(own, dir);
      return dir === 'in' ? [...more, leg] : [leg, ...more];
    });
  };
  const back = follow([start], 'in'), on = follow([start], 'out'), enters = new Map(), steps = [];
  const legs = [...onward(back, 'in'), { from: [start], steps: inTime(uniq([...back, ...on])) }, ...onward(on, 'out')];
  for (const l of legs) { for (const n of l.from) enters.set(n, steps.length + l.steps.indexOf(n)); steps.push(...l.steps); }
  return { start, picks, offers, enters, legs, steps, lit, lines: [...lines].map(([e, kind]) => ({ ...e, kind })), specs: isData(start) ? g.specs.filter(s => s.names.has(start.name)) : [] };
}

const telling = (T, part, x) => (x.fields || []).map(l => T.parse(l) || { line: l })      // the values that make a spec differ from the others
  .filter(o => part === 'then' ? o.line || T.varies(x.name, o.name) || !T.F[x.name]?.has(o.name) : !o.line && o.value !== T.usual(x.name, o.name))
  .slice(0, 3).map(o => o.line || `${o.name}: ${o.value}`);

function story(g, T, sp) {                                                      // a spec walks its own route: each Given in its order, the When, each Then
  const lit = new Map(), lines = [], tags = new Map(), chips = new Map(), steps = [], items = [], q = sp.query, own = sp.run?.cards.find(n => n.kind === 'command');
  const put = (map, n, x) => map.set(n, [...(map.get(n) || []), x]);
  const stop = (n, part, x, word = part) => {
    if (!n) return;
    lit.set(n, 'core'); steps.push(n); items.push({ part, x });
    put(tags, n, { no: steps.length, word, bad: part === 'when' && !!sp.refused });
    telling(T, part, x).forEach(text => put(chips, n, { text }));
  };
  const line = (a, b) => a && b && a !== b && lines.push({ a, b, kind: 'core' });
  const pale = e => { for (const n of [e.a, e.b]) if (!lit.has(n)) lit.set(n, 'far'); lines.push({ ...e, kind: 'far' }); };
  const given = sp.given.map(x => [g.find(x.name, q ? 0 : own?.col, q ? 1 : -1), x]), before = given.at(-1)?.[0];
  given.forEach(([n, x], i) => { stop(n, 'given', x); if (i) line(given[i - 1][0], n); });
  const ends = [];
  if (q) {
    const views = g.cards.filter(n => n.kind === 'view' && n.name === sp.run?.cards.find(c => c.kind === 'view')?.name);
    const v = views.find(n => n.col >= Math.max(0, ...given.map(([n]) => n?.col ?? 0))) || views.at(-1);
    stop(v, 'then', sp.then[0] || {}, sp.then.length ? 'then' : 'then: nothing'); line(before, v);
    for (const e of v?.out || []) { lit.set(e.b, 'core'); lines.push({ ...e, kind: 'core' }); }
  } else if (own) {
    stop(own, 'when', sp.when[0] || {}, sp.refused ? 'when: refused' : sp.then.length ? 'when' : 'when: nothing happens'); line(before, own);
    for (const e of own.in) if (!e.rule) { lit.set(e.a, 'core'); lines.push({ ...e, kind: 'core' }); }
    for (const x of sp.then) { const n = g.find(x.name, own.col, 1); if (n) { stop(n, 'then', x); line(own, n); ends.push(n); } else put(chips, own, { text: 'then: ' + x.name }); }
  }
  for (const [n] of given) for (const e of n?.in || []) { pale(e); e.a.in.filter(o => !o.rule).forEach(pale); }          // how each Given came to be
  for (const n of ends) for (const e of n.out) if (!e.rule) { pale(e); if (e.b.kind === 'view') e.b.out.forEach(pale); }   // and where the outcome is seen
  return { lit, lines, tags, chips, steps, items, specs: [sp] };
}

function fieldPath(g, T, el, field, at) {                                       // one value, back to where it starts and on to where it ends up
  const lit = new Map(), lines = [], chips = new Map(), back = [], on = [], seen = new Set();
  const say = (n, text, bad) => { lit.set(n, 'core'); if (text && !chips.get(n)?.some(c => c.text === text)) chips.set(n, [...(chips.get(n) || []), { text, bad }]); };
  const chip = (x, f) => `${f}: ${T.usual(x, f)}`;
  const join = (a, b) => {                                                      // along the drawn arrows: straight, or through the one card between them
    const e = a.out.find(e => e.b === b), mid = !e && a.out.find(x => x.b.out.some(y => y.b === b));
    for (const w of e ? [e] : mid ? [mid, mid.b.out.find(y => y.b === b)] : [{ a, b, rule: true }]) { lines.push({ ...w, kind: 'core' }); for (const n of [w.a, w.b]) if (!lit.has(n)) lit.set(n, 'core'); }
  };
  const first = (way, n, f) => { const k = way + n.name + '|' + f; return !seen.has(k) && seen.add(k); };
  const up = (n, f, depth) => {
    if (!first('<', n, f)) return;
    for (const s of T.sources(n.name, f)) {
      back.push({ ...s, depth });
      if (s.gap) say(n, `${f} ✕ no source`, true);
      if (s.actor) { say(s.actor); join(s.actor, n); }
      for (const w of s.worked || []) { const a = g.find(w, n.col, -1); if (a) { say(a); join(a, n); } }
      const a = s.el && g.find(s.el, n.col, -1);
      if (a) { say(a, s.field ? chip(s.el, s.field) : 'happened'); join(a, n); if (s.field) up(a, s.field, depth + 1); }
    }
  };
  const down = (n, f, depth) => {
    if (!first('>', n, f)) return;
    if (n.kind === 'view') for (const e of n.out) if (e.b.kind !== 'processor') { say(e.b); join(n, e.b); on.push({ el: e.b.name, screen: true, depth }); }
    for (const x of T.goes(n.name, f)) { const b = g.find(x.el, n.col, 1); if (b) { on.push({ ...x, depth }); say(b, chip(x.el, x.field)); join(n, b); down(b, x.field, depth + 1); } }
  };
  const start = at?.name === el ? at : g.find(el, at?.col, 1);
  say(start, chip(el, field)); down(start, field, 0); up(start, field, 0);
  return { ...inOrder({ lit, lines, chips }), back, on, start };
}

function together(cards) {                                                      // a slice or a whole workflow, with what it touches kept pale
  const lit = new Map(cards.map(n => [n, 'core'])), lines = uniq(cards.flatMap(n => [...n.in, ...n.out])).map(e => ({ ...e, kind: lit.has(e.a) && lit.has(e.b) ? 'core' : 'far' }));
  for (const e of lines) for (const n of [e.a, e.b]) if (!lit.has(n)) lit.set(n, 'far');
  return inOrder({ lit, lines });
}
function inTime(cards) {                                                        // time first, then cause before effect inside a column
  const own = new Set(cards), rank = new Map();
  const depth = n => { if (!rank.has(n)) { rank.set(n, 0); rank.set(n, 1 + Math.max(-1, ...n.in.filter(e => !e.rule && own.has(e.a)).map(e => depth(e.a)))); } return rank.get(n); };
  return [...cards].sort((a, b) => a.col - b.col || depth(a) - depth(b));
}
const inOrder = shape => ({ ...shape, steps: inTime([...shape.lit].filter(([, k]) => k === 'core').map(([n]) => n)) });

/* ---------- 6. Drawing ---------- */
const board = $('#board'), scroll = $('#scroll'), panel = $('#panel');
let regions = [], loose = [], cur = 0, m, g, T, zoom = 1, now = null, past = [], whole, labels = [];      // cur: the domain whose timeline is shown, or -1 for the Landscape

function draw() {
  const row = l => 3 + g.lanes.indexOf(l), cells = {};
  for (const n of g.cards) (cells[n.col + '|' + n.lane] ??= []).push(n);
  Object.assign(board.style, { width: '', gridTemplateColumns: `repeat(${g.cols},168px)` });
  board.innerHTML =
    g.lanes.map(l => `<div class="band" style="grid-row:${row(l)}"></div><div class="lane" style="grid-row:${row(l)}">${esc(l)}${g.outside.has(l) ? ' (outside)' : ''}</div>`).join('') +
    g.chapters.map((c, i) => `<div class="chapter" style="grid-area:1/${c.from + 1}/2/${c.to + 2}"><button type="button" data-chapter="${i}">${esc(c.name)}</button></div>${i ? `<div class="edge" style="grid-area:1/${c.from + 1}/${3 + g.lanes.length}"></div>` : ''}`).join('') +
    g.slices.map((s, i) => `<button type="button" class="slice" data-slice="${i}" style="grid-area:2/${s.from + 1}/3/${s.to + 2}">${esc(s.name)}${s.status ? `<small>${{ planned: '○ ', 'in progress': '◐ ', done: '● ' }[s.status] || ''}${esc(s.status)}</small>` : ''}</button>`).join('') +
    Object.values(cells).map(list => `<div class="cell${g.top.includes(list[0].lane) ? ' top' : list[0].lane === NOTES ? '' : ' data'}" style="grid-area:${row(list[0].lane)}/${list[0].col + 1}">${list.map(cardHtml).join('')}</div>`).join('') +
    uniq(g.specs.map(s => s.run).filter(Boolean)).map(s => `<div class="cell specs" style="grid-area:${row(SPECS)}/${s.from + 1}/auto/${s.to + 2};grid-template-columns:repeat(${s.to - s.from + 1},168px)">${g.specs.filter(x => x.run === s).map(specHtml).join('')}</div>`).join('') +
    '<svg id="base"></svg><svg id="lines"></svg>';
  for (const n of [...g.cards, ...g.specs]) n.dom = document.getElementById(n.id);
  measure();
}
function cardHtml(n) {
  const mark = T.gaps.some(x => x.el === n.name) ? '!' : g.cards.some(q => q.about === n && q.kind === 'question') ? '?' : '';
  const text = n.lane === NOTES ? wire(n.name) : (n.ghost ? '??? ' : n.kind === 'processor' ? '⚙ ' : '') + name(n.name) + (n.calls ? `<span>calls ${esc(n.calls)}</span>` : '');
  return `<button type="button" class="card ${n.kind}${n.ghost ? ' ghost' : ''}" id="${n.id}"${mark && ` data-mark="${mark}"`}>${text}${(n.lines || []).map(l => `<span>${wire(l)}</span>`).join('')}${(n.actions || []).map(a => `<em>${esc(a)}</em>`).join('')}</button>`;
}
const swatch = x => x.kind === 'placeholder' || g.cards.some(n => n.name === x.name && n.ghost) ? 'ghost' : x.kind || 'event';
const outcome = s => s.refused ? 'refused: ' + esc(s.refused) : 'nothing happens';
function specHtml(s) {                                                          // Given, When, Then in words, with only the values that make this spec differ; the panel has them all
  const say = (part, word) => s[part].map((x, i) => `<span class="${swatch(x)}"><i>${i ? 'and' : word}</i> ${name(x.name)}${telling(T, part, x).map(t => `<small>${esc(t)}</small>`).join('')}</span>`).join('');
  return `<button type="button" class="spec" id="${s.id}">${esc(s.title)}${say('given', 'Given')}${say('when', 'When')}${say('then', 'Then') || `<span class="${s.refused ? 'no' : 'none'}"><i>Then</i> ${outcome(s)}</span>`}</button>`;
}

const boxOf = dom => { let x = 0, y = 0, el = dom; while (el && el !== board) { x += el.offsetLeft; y += el.offsetTop; el = el.offsetParent; } const w = dom.offsetWidth, h = dom.offsetHeight; return { x, y, w, h, cx: x + w / 2, cy: y + h / 2 }; };
function measure() {                                                            // the browser lays the cards out, so nothing in the model says where one sits
  if (cur < 0) return measureLand();
  for (const n of [...g.cards, ...g.specs]) if (n.dom) n.box = boxOf(n.dom);
  whole = { w: board.offsetWidth, h: board.offsetHeight };
  labels = [...board.querySelectorAll('.lane')].map(el => ({ el, from: 0, room: 1e9 })).concat([...board.querySelectorAll('.chapter button')].map(el => ({ el, from: el.parentNode.offsetLeft - 14, room: el.parentNode.offsetWidth - el.offsetWidth })));
  resize();
  const far = e => Math.abs(e.a.col - e.b.col) > 2, below = (n, o) => o.box.y >= n.box.y + n.box.h, real = g.arrows.filter(e => !e.rule);
  const stub = (n, x, under, inward, count) => { const y = under ? n.box.y + n.box.h : n.box.y, end = y + (under ? 21 : -21), near = y + (under ? 5 : -5); return `<path d="M${x},${inward ? end : y} V${inward ? near : end}" marker-end="url(#h)"/>${count > 1 ? `<text x="${x + 8}" y="${under ? end : end + 9}">${count}</text>` : ''}`; };
  $('#base').innerHTML = tip('h', 'var(--line)') + real.filter(e => !far(e)).map(e => path(e, '', 'h')).join('') + g.cards.map(n => {   // an arrow over more than two columns shows only when lit; until then a stub at each end says it's there
    const i = n.in.filter(e => !e.rule && far(e)), o = n.out.filter(e => !e.rule && far(e));
    return (i.length ? stub(n, n.box.x + 13, below(n, i[0].a), true, i.length) : '') + (o.length ? stub(n, n.box.x + n.box.w - 13, below(n, o[0].b), false, 0) : '');
  }).join('');
  if (now?.shape) light(now.shape);
}
const tip = (id, colour) => `<defs><marker id="${id}" viewBox="0 0 10 10" refX="9" refY="5" markerUnits="userSpaceOnUse" markerWidth="11" markerHeight="11" orient="auto"><path d="M0,.8 L9.5,5 L0,9.2 z" style="fill:${colour};stroke:none"/></marker></defs>`;
const path = (e, cls, id, step = 0) => `<path class="${cls} ${e.miss ? 'miss' : e.rule ? 'rule' : ''}" style="--s:${step}" marker-end="url(#${id})" d="${route(e.a, e.b)}"/>`;

function route(from, to) {                                                      // right-angled, through the gaps between lanes and columns, never across a card. What goes down runs down the middle of a card, what goes up beside it
  const a = from.box, b = to.box, G = 12, R = 12 + (to.col % 3) * 6, right = to.col >= from.col, UP = 24;
  const hit = (x, y1, y2) => g.cards.some(n => n !== from && n !== to && n.box.x < x && x < n.box.x + n.box.w && n.box.y < Math.max(y1, y2) - 1 && n.box.y + n.box.h > Math.min(y1, y2) + 1);
  const up = b.y + b.h <= a.y, down = a.y + a.h <= b.y;
  let p;
  if (from.col === to.col && (up || down)) {
    const y1 = up ? a.y : a.y + a.h, y2 = up ? b.y + b.h : b.y, x = a.cx + (up ? UP : 0), side = up ? [a.x, a.x - G, b.x] : [a.x + a.w, a.x + a.w + G, b.x + b.w];
    p = hit(x, y1, y2) ? [[side[0], a.cy], [side[1], a.cy], [side[1], b.cy], [side[2], b.cy]] : [[x, y1], [x, y2]];
  } else {
    const ax = right ? a.x + a.w : a.x, bx = right ? b.x : b.x + b.w, ga = ax + (right ? G : -G), gb = bx + (right ? -G : G);
    if (!up && !down && Math.abs(to.col - from.col) === 1) p = [[ax, a.cy], [gb, a.cy], [gb, b.cy], [bx, b.cy]];
    else {
      const lane = g.cards.filter(n => n.lane === to.lane && n.box).map(n => n.box);
      const rail = up ? (g.top.includes(to.lane) ? b.y + b.h : Math.max(...lane.map(l => l.y + l.h))) + R : Math.min(...lane.map(l => l.y)) - R;
      const y1 = rail < a.y ? a.y : a.y + a.h, y2 = rail < b.y ? b.y : b.y + b.h, x1 = a.cx + (rail < a.y ? UP : 0), x2 = b.cx + (rail < b.y ? 0 : UP);
      p = [...(hit(x1, y1, rail) ? [[ax, a.cy], [ga, a.cy], [ga, rail]] : [[x1, y1], [x1, rail]]), ...(hit(x2, rail, y2) ? [[gb, rail], [gb, b.cy], [bx, b.cy]] : [[x2, rail], [x2, y2]])];
    }
  }
  return bend(p.filter((q, i) => !i || Math.hypot(q[0] - p[i - 1][0], q[1] - p[i - 1][1]) > .5));
}
function bend(p) {                                                              // a line through these points, with its corners rounded
  const n = p.length - 1, cut = (q, r, d) => { const l = Math.hypot(r[0] - q[0], r[1] - q[1]) || 1; d = Math.min(d, l / 2); return [q[0] + (r[0] - q[0]) / l * d, q[1] + (r[1] - q[1]) / l * d]; };
  p[n] = cut(p[n], p[n - 1], 5);                                                // stop short, so a lit card's ring doesn't cover the arrowhead
  return p.map((q, i) => { if (!i || i === n) return (i ? 'L' : 'M') + q; const s = cut(q, p[i - 1], 8), e = cut(q, p[i + 1], 8); return `L${s} Q${q} ${e}`; }).join(' ');
}

function resize() {
  Object.assign($('#size').style, { width: whole.w * zoom + 'px', height: whole.h * zoom + 'px' });
  board.style.transform = `scale(${zoom})`;
  stick();
}
function stick() {                                                              // lane and workflow names stay in view while the board moves under them
  const x = scroll.scrollLeft / zoom;
  for (const l of labels) l.el.style.transform = `translateX(${Math.max(0, Math.min(x - l.from, l.room))}px)`;
}

function light(shape, run) {
  board.classList.toggle('lit', !!shape);
  if (cur < 0) return lightLand(shape);
  board.classList.toggle('run', !!run);
  board.querySelectorAll('.card>i').forEach(i => i.remove());
  const here = n => n.region === m.region, place = new Map((shape?.steps || []).filter(here).map((n, i) => [n, i]).reverse()), pinned = shape && shape === now?.shape;      // a walk can have steps in other domains
  for (const n of g.cards) {
    const kind = shape?.lit.get(n) || (n.about && shape?.lit.get(n.about)), tags = shape?.tags?.get(n);
    n.dom.classList.toggle('core', kind === 'core');
    n.dom.classList.toggle('far', kind === 'far');
    n.dom.classList.toggle('cur', !!pinned && now.at === n);
    n.dom.style.setProperty('--s', place.get(n) ?? 0);
    if (tags) n.dom.insertAdjacentHTML('beforeend', `<i class="tag${tags.some(t => t.bad) ? ' bad' : ''}">${tags.map(t => t.no).join(', ')} ${esc(uniq(tags.map(t => t.word)).join(', '))}</i>`);
    shape?.chips?.get(n)?.forEach((c, i) => n.dom.insertAdjacentHTML('beforeend', `<i${c.bad ? ' class="bad"' : ''} style="top:calc(100% + ${i * 20 - 7}px)">${esc(c.text)}</i>`));
  }
  for (const s of g.specs) s.dom?.classList.toggle('core', !!shape?.specs?.includes(s));
  board.querySelectorAll('.slice').forEach(s => s.classList.toggle('on', !!pinned && now.slice === g.slices[s.dataset.slice].name));
  $('#lines').innerHTML = shape ? tip('hl', 'var(--ink)') + shape.lines.filter(e => here(e.a)).map(e => path(e, e.kind, 'hl', place.get(e.b) ?? 0)).join('') : '';
}

/* ---------- 7. The Landscape ----------
   What a board of several domains opens on: a box for each, with the names of its people, one for each third party, and arrows() between them. Ours, not Event Modeling's, and worked out from the outlines:
   nothing is placed by hand. The timelines stay the model. */
let land;                                                                       // { boxes, ways, tracks } on a board of several domains: ways are the arrows, each with its two boxes and what is drawn of it
function landscape() {
  const names = regions.map(r => r.m.region), all = arrows(regions.map(r => r.e)), home = homes(regions.map(r => r.e)), { order, ways, places, tracks } = lay(uniq([...names, ...all.flatMap(w => [w.from, w.to])]), all);
  const boxes = order.map((name, r) => { const i = names.indexOf(name), { m, g, e } = regions[i] || {}; return { name, i, places: places[r], notes: [], people: [...e?.people || []].map(([who, at]) => ({ who, late: at.every(p => p.mark) })), about: m ? `${count(m.workflows.length, 'workflow')}, ${count(uniq(g.slices.map(s => s.name)).length, 'slice')}` : 'third party' }; });
  const note = (name, type, text, go) => boxes.find(b => b.name === (home.get(name)?.region || name)).notes.push({ type, text: `! ${type}: ${text}`, go });
  for (const x of loose) {                                                      // what doesn't fit and no arrow can carry is said on the box
    if (x.rule === 'Direct read') note(x.from, 'Gap', says(x).slice(x.rule.length + 2), cardAt(x, x.to));
    for (const n in x.names) note(n, 'Naming', says(x));
  }
  return { boxes, tracks, ways: ways.map(w => ({ ...w, from: boxes[w.a], to: boxes[w.b], late: w.items.filter(x => x.planned).length, off: w.items.filter(x => x.off.length).length })) };
}
function cardAt({ what, slice }, region) {                                      // the card that stands for an event or a call on a domain's timeline, or, for what only a scenario tells, the first of its slice: "2|event-order-placed"
  const i = regions.findIndex(r => r.m.region === region), cards = regions[i]?.g.cards || [], named = cards.filter(n => n.name === plain(what.replace(/^⚙ /, '')) && isEdge(n));
  const n = named.find(n => n.slice === slice) || named[0] || cards.find(n => n.slice === slice);
  return n && `${i}|${n.id}`;
}
const wayTitle = w => w.kind === 'event' ? `${w.from.name} → ${w.to.name}` : `${w.from.name} calls ${w.to.name}`;
const amount = w => count(w.items.length, w.kind) + (w.late ? `, ${w.late < w.items.length ? w.late + ' ' : ''}planned` : '');

function drawLand() {
  const wide = widths(land.tracks, scroll.clientWidth).box >= 200, crowded = land.ways.filter(w => w.among > 1).map(w => w.upper);
  const boxHtml = (b, r) => `<div class="box${b.i < 0 ? ' third' : ''}" data-box="${r}" style="min-height:${Math.max(56, Math.max(b.places.call, b.places.event) * PLACE + 14)}px;margin-top:${!r ? 0 : land.ways.some(w => w.far === 1 && w.upper === r - 1) ? 76 : 20}px"><button type="button">${name(b.name)}<small>${esc(b.about)}</small>${uniq(b.notes.map(n => n.type)).map(type => `<em>! ${type}</em>`).join('')}</button>` +
    (b.people.length ? `<div class="folk" role="group" aria-label="People">${b.people.map(p => `<button type="button" class="who${p.late ? ' late' : ''}" data-who="${esc(p.who)}">${name(p.who)}</button>`).join('')}</div>` : '') + '</div>';
  const sumHtml = (w, i) => {                                                   // how many, on the arrow: in words where there is room for them
    const n = w.items.length, some = w.late && w.late < n, text = w.among && wide && !crowded.includes(w.upper) ? count(n, w.kind) + (w.late ? `<small>${some ? w.late + ' ' : ''}planned</small>` : '') : n + (some ? ` (${w.late} ○)` : '');
    return `<button type="button" class="sum ${w.kind}${w.late === n ? ' late' : ''}${w.off ? ' off' : ''}${w.among ? '' : w.kind === 'call' ? ' left' : ' right'}" data-way="${i}" aria-label="${esc(wayTitle(w))}: ${amount(w)}${w.off ? `, ${w.off} without a match` : ''}"><span>${text}</span>${w.off ? '<i>!</i>' : ''}</button>`;
  };
  board.style.gridTemplateColumns = '';
  board.innerHTML = '<p class="key"><b>Landscape</b>, an extension of Event Modeling<br><span>events taken in</span><span class="call">calls</span><span class="late">○ planned</span><span class="off"><i>!</i> no match</span></p>' +
    land.boxes.map(boxHtml).join('') + land.ways.map(sumHtml).join('') + '<svg id="ways"></svg>';
  board.querySelectorAll('.box').forEach((el, r) => { land.boxes[r].dom = el; });
  board.querySelectorAll('.sum').forEach((el, i) => { land.ways[i].sum = el; });
  measure();
}
function measureLand() {
  const { side, step, box } = widths(land.tracks, scroll.clientWidth), OUT = 13;                        // a count beside a box stands this far out of it, and a wide one grows into it
  board.style.width = Math.max(box + 2 * side, Math.min(scroll.clientWidth, 440)) + 'px';
  for (const b of land.boxes) Object.assign(b.dom.style, { width: box + 'px', paddingInline: Math.max(10, ...land.ways.filter(w => w.from === b && !w.among).map(w => w.sum.offsetWidth - OUT + 5)) + 'px' });
  for (const b of land.boxes) b.box = boxOf(b.dom);
  const lines = land.ways.map(w => {
    const a = w.from.box, b = w.to.box, out = w.kind === 'call' ? -1 : 1, place = (end, k) => end.box.cy + (k - (end.places[w.kind] - 1) / 2) * PLACE;
    const x = w.among ? a.x + a.w * ((out > 0 ? .5 : 0) + (w.nth + .5) / w.among / 2) : a.cx + out * a.w / 2, down = w.a < w.b;
    const y = w.among ? [down ? a.y + a.h : a.y, down ? b.y : b.y + b.h] : [place(w.from, w.leaves), place(w.to, w.enters)], far = x + out * (NEAR + w.track * step);
    Object.assign(w.sum.style, { left: (w.among ? x : x + out * OUT) + 'px', top: (w.among ? (y[0] + y[1]) / 2 + (w.among < 2 ? 0 : down ? -13 : 13) : y[0]) + 'px' });      // of two side by side, each nearer to where its arrow starts, so they never meet
    return `<path class="${w.kind}${w.late === w.items.length ? ' late' : ''}" marker-end="url(#${w.kind}-tip)" d="${bend(w.among ? [[x, y[0]], [x, y[1]]] : [[x, y[0]], [far, y[0]], [far, y[1]], [x, y[1]]])}"/>`;
  });
  $('#ways').innerHTML = lines.join('') + tip('event-tip', 'var(--sent)') + tip('call-tip', 'var(--called)');
  land.ways.forEach((w, i) => { w.line = $('#ways').children[i]; });
  whole = { w: board.offsetWidth, h: board.offsetHeight }; labels = [];
  resize(); lightLand(now?.shape);
}
function lightLand(shape) {
  for (const b of land.boxes) { b.dom.classList.toggle('on', !!shape?.boxes.includes(b)); b.dom.classList.toggle('cur', !!shape && shape === now?.shape && now.box === b); }
  for (const w of land.ways) for (const el of [w.sum, w.line]) el.classList.toggle('on', !!shape?.ways.includes(w));
  board.querySelectorAll('[data-who]').forEach(el => el.classList.toggle('on', el.dataset.who === shape?.who));
}

/* ---------- 8. The panel ---------- */
const whence = (el, field) => {
  const s = T.sources(el, field), say = x => x.out || x.actor?.name || x.el + (x.field && x.field !== field ? '.' + x.field : '');
  if (s.some(x => x.gap)) return '<span class="no">✕ no source</span>';
  if (!s.length) return 'not traced yet';
  if (s[0].starts) return 'starts here';
  if (s.every(x => x.worked)) return 'worked out from ' + esc(uniq(s.flatMap(x => x.worked)).join(', '));
  return (s.every(x => x.part) ? 'made from ' : '← ') + esc(uniq(s.filter(x => !x.worked).map(say)).join(', '));
};
const fieldRow = (el, f) => `<li><button type="button" class="row" data-el="${esc(el)}" data-field="${esc(f)}"><q>${esc(T.usual(el, f))}</q><b>${esc(f)}</b><small>${whence(el, f)}</small></button></li>`;
const head = (dot, over, title) => `<div class="top"><div><small>${dot ? `<i class="dot ${dot}"></i>` : ''}${esc(over)}</small><h2>${name(title)}</h2></div>${past.length ? '<button type="button" class="plain" data-do="back" aria-label="Back">‹</button>' : ''}<button type="button" class="plain" data-do="close" aria-label="Close">×</button></div>`;
const walk = () => { const n = now.shape.steps.length, i = now.i, far = now.shape.legs?.length > 1; return `<div class="walk"><span>${far ? `<b>${name(now.at.region)}</b> ` : ''}${n > 1 ? `Step ${i + 1} of ${n}` : ''}</span><button type="button" class="fold" data-do="fold">${panel.classList.contains('peek') ? 'Details' : 'Less'}</button>${n > 1 ? `<button type="button" data-do="prev" aria-label="Previous step"${i < 1 ? ' disabled' : ''}>←</button><button type="button" data-do="next" aria-label="Next step"${i > n - 2 ? ' disabled' : ''}>→</button>` : ''}</div>`; };
const specRows = list => list.length ? `<h3>Specs</h3><ul>${list.map(s => `<li><button type="button" class="row" data-spec="${s.i}">${esc(s.title)}${s.refused ? `<small class="no">Refused: ${esc(s.refused)}</small>` : ''}</button></li>`).join('')}</ul>` : '';
const steps = title => {                                                        // a walk through several domains says which one each stretch is in, and where it came from
  const { legs = [now.shape] } = now.shape; let i = 0;
  const row = n => `<li><button type="button" class="row step${i === now.i ? ' now' : ''}" data-step="${i++}"><i class="dot ${n.ghost ? 'ghost' : n.kind}"></i><span>${name(n.name)}</span></button></li>`;
  return `<h3>${title}</h3>` + legs.map(l => (legs.length > 1 ? `<p class="flow"><b>${name(l.steps[0].region)}</b> ${esc(l.via)}</p>` : '') + `<ol>${l.steps.map(row).join('')}</ol>`).join('');
};
const block = (title, rows, lead = '') => rows.length ? `<h3>${title}</h3>${lead}<ul>${rows.join('')}</ul>` : '';

const capital = w => w[0].toUpperCase() + w.slice(1);
function gwt(s, items = [], at) {                                               // the whole spec, with every example value; the ones that differ are bold
  const part = (k, none) => `<dt>${capital(k)}</dt>` + (s[k].map(x => {
    const i = items.findIndex(o => o.x === x), lines = (x.fields || []).map(l => { const f = T.parse(l); return f && f.value !== T.usual(x.name, f.name) ? `<b>${esc(l)}</b>` : esc(l); });
    return `<dd><button type="button" class="row${i >= 0 && i === at ? ' now' : ''}"${i < 0 ? ' disabled' : ` data-step="${i}"`}><i class="dot ${swatch(x)}"></i><span>${name(x.name)}</span>${lines.length ? `<small>${lines.join('<br>')}</small>` : ''}</button></dd>`;
  }).join('') || `<dd><p${s.refused && k === 'then' ? ' class="no"' : ''}>${none}</p></dd>`);
  return `<dl class="gwt">${part('given', 'Nothing has happened yet')}${s.query ? '' : part('when', '')}${part('then', capital(outcome(s)))}</dl>`;
}

const built = { [AHEAD.planned]: ' (planned)', [AHEAD['in progress']]: ' (in progress)' }, slicesOf = places => uniq(places.map(p => (p.slice || p.what) + (built[p.mark] || ''))).join(', ');
function crossing(w, here) {                                                    // what one arrow stands for, by the workflow that takes it in; a call to a third party by the one that makes it. A row leads to its card, in the domain asked about if that has one
  const flows = {}; for (const x of w.items) (flows[(x.to[0] || x.from[0]).wf] ??= []).push(x);
  const row = x => {
    const ends = [[x.to[0], w.to], [x.from[0], w.from]], go = (here === w.from ? ends.reverse() : ends).map(([p, box]) => p && cardAt(p, box.name)).find(Boolean);
    return `<li><button type="button" class="row${x.off.length ? ' off' : ''}" data-go="${esc(go)}">${x.off.length ? '<i>!</i> ' : ''}<b>${name(x.what)}</b><small>${[x.from, x.to].filter(p => p.length).map(p => esc(slicesOf(p))).join(' → ')}</small>${x.off.map(o => `<small class="no">${o.rule}: ${esc(lacks(o))}</small>`).join('')}</button></li>`;
  };
  return Object.entries(flows).map(([wf, list]) => `<p class="flow">${esc(wf)}</p><ul>${list.map(row).join('')}</ul>`).join('');
}
function otherEnd(n) {                                                          // a card at the edge names the domain at the other end and leads there; a red ! on its arrow is said here too, because no walk goes on over it. Where a call could lead to several commands, the walk goes on with the one picked
  const called = n.kind === 'caller' ? n.out[0]?.b || n.in[0]?.a : n, label = (n.kind === 'processor' ? '⚙ ' : '') + called?.name, offer = now.shape.offers?.get(n);
  if (offer) {
    const out = offer.dir === 'out', ends = n.over[offer.dir], slices = what => slicesOf(ends.filter(x => callAt(x) === what).map(x => ({ slice: x.slice, what, mark: AHEAD[x.moment.status] })));
    return `<p>${out ? 'Could lead to any of these' : 'Any of these could have called'}. Pick one:</p><ul>${offer.names.map(what => `<li><button type="button" class="row" data-pick="${esc(what)}" aria-pressed="${what === offer.picked}"><b>${out ? '' : '⚙ '}${name(what)}</b><small>${esc(ends[0].region)} · ${esc(slices(what))}</small></button></li>`).join('')}</ul>`;
  }
  const rows = (land?.ways || []).flatMap(w => [['from', 'to', 'Goes to'], ['to', 'from', 'Comes from']].filter(([mine, other]) => w[mine].i === cur && w[other].i >= 0).flatMap(([mine, other, word]) =>
    w.items.filter(x => x[mine].some(p => plain(p.what) === label)).flatMap(x => [...x[other].map(p => `<li><button type="button" class="row" data-go="${esc(cardAt(p, w[other].name))}">${word} <b>${name(w[other].name)}</b><small>${esc(slicesOf([p]))}</small></button></li>`),
      ...x.off.map(o => `<li class="row"><b class="no">${o.rule}</b> ${esc(lacks(o))}</li>`)])));
  return rows.length ? `<ul>${uniq(rows).join('')}</ul>` : '';
}

const pages = {
  box() {
    const b = now.box, mine = land.ways.filter(w => w.from === b || w.to === b);
    return head('', b.i < 0 ? 'Third party' : 'Domain', b.name) + (b.i < 0 ? '' : `<div class="walk"><span>${esc(b.about)}</span><button type="button" data-do="open">Open timeline</button></div>`) +
      b.notes.map(n => n.go ? `<button type="button" class="note problem" data-go="${esc(n.go)}">${esc(n.text)}</button>` : `<div class="note problem">${esc(n.text)}</div>`).join('') + (mine.map(w => `<h3 class="way ${w.kind}">${esc(wayTitle(w))}<q>${amount(w)}</q></h3>` + crossing(w, b)).join('') || '<p>Nothing crosses its edge.</p>');
  },
  who() {                                                                       // the same name in two domains is the same person: names are taken as they are
    const row = (r, i) => { const at = r.at.filter(p => p.slice); return `<li><button type="button" class="row" data-go="${i}|${r.card.id}"><b>${name(r.what)}</b>${at.length ? `<small>${esc(slicesOf(at))}</small>` : ''}</button></li>`; };
    const { boxes } = now.shape;
    return head('', 'Person', now.who) + (boxes.length > 1 ? `<p>One name in ${boxes.length} domains, taken for the same person.</p>` : '') + boxes.map(({ name: domain, i }) => { const rows = screensOf(regions[i], now.who); return `<h3 class="in">${name(domain)}</h3>` + uniq(rows.map(r => r.wf)).map(wf => `<p class="flow">${esc(wf)}</p><ul>${rows.filter(r => r.wf === wf).map(r => row(r, i)).join('')}</ul>`).join(''); }).join('');
  },
  way() { return head(now.way.kind === 'call' ? 'command' : 'event', amount(now.way), wayTitle(now.way)) + crossing(now.way); },
  land() {
    return '<div class="top"><div><h2>Landscape</h2></div><button type="button" class="plain" data-do="close" aria-label="Close">×</button></div><p>How the domains of this board talk to each other and to third parties, and who works in each, worked out from their outlines. An extension of Event Modeling: the timelines are the model.</p>' +
      (block('Without a match in the other domain', loose.map(x => { const [rule, text] = says(x).split(/: (.*)/s), go = !x.names && cardAt({ what: x.of, slice: x.slice }, x.rule === 'Call nobody takes' ? x.from : x.to); return go ? `<li><button type="button" class="row" data-go="${esc(go)}"><b>${rule}</b> ${esc(text)}</button></li>` : `<li class="row"><b>${rule}</b> ${esc(text)}</li>`; })) || '<p>Every end matches.</p>');
  },
  card() {
    const n = now.at, els = isData(n) ? [n.name] : uniq(n.in.filter(e => e.a.kind === 'view').map(e => e.a.name));
    const mine = !isData(n) ? [] : g.specs.filter(s => n.kind === 'event' ? s.names.has(n.name) : s.query === (n.kind === 'view') && (s.names.has(n.name) || s.run?.cards.includes(n)));
    return head(n.ghost ? 'ghost' : n.kind, LABEL[n.kind] + (n.slice ? ' · ' + n.slice : ''), n.name) + walk() + otherEnd(n) + '<div class="more">' +
      (n.ghost ? '<p>Drawn as ??? because the code has nothing of this name.</p>' : '') + g.cards.filter(q => q.about === n).map(q => `<div class="note ${q.kind}">${wire(q.name)}</div>`).join('') +
      block(isData(n) ? 'Fields' : 'Shows these fields', els.flatMap(el => [...(T.F[el]?.keys() || [])].map(f => fieldRow(el, f)))) + specRows(mine) + steps('Journey') + '<button type="button" class="wide" data-do="copy">Copy for Claude</button></div>';
  },
  spec() {
    const s = now.sp, n = now.at, items = now.shape.items, { part, x } = items[now.i] || {};
    const told = x ? `<div class="told"><i class="dot ${n.ghost ? 'ghost' : n.kind}"></i>${capital(part)} <b>${name(n.name)}</b><small>${(x.fields || []).map(esc).join(', ')}</small>${s.then.length || now.i < items.length - 1 ? '' : `<small${s.refused ? ' class="no"' : ''}>Then ${outcome(s)}</small>`}</div>` : '';
    return head(s.query ? 'view' : 'command', 'Spec · ' + s.slice, s.title) + told + walk() + `<div class="more">${gwt(s, items, now.i)}<button type="button" class="wide" data-do="copy">Copy for Claude</button></div>`;
  },
  field() {
    const { el, field, shape } = now;
    const hop = (x, arrow) => { const i = shape.steps.findIndex(n => n === x.actor || n.name === x.el); return `<li><button type="button" class="row${i >= 0 && i === now.i ? ' now' : ''}"${i < 0 ? ' disabled' : ` data-step="${i}"`} style="padding-inline-start:${6 + x.depth * 14}px">` + (x.gap ? `<span class="no">✕ No source</span><small>${esc(x.gap)}</small>` :
      x.starts ? 'Starts here<small>No command and no earlier event in the specs carries it. Fine for an id or a time the system makes; otherwise something is missing.</small>' :
      x.worked ? `Worked out, not copied<small>from ${esc(x.worked.join(', '))}</small>` : x.out ? `${arrow} ${esc(x.out)}` : x.actor ? `${arrow} <b>${name(x.actor.name)}</b><small>entered or sent there</small>` :
      `${arrow} <b>${name(x.el)}</b><small>${x.screen ? 'shows it' : x.field ? `${esc(x.field)}: ${esc(T.usual(x.el, x.field))}${x.part ? ' (part of it)' : ''}` : 'the event itself says so'}</small>`) + '</button></li>'; };
    return head(shape.start.ghost ? 'ghost' : shape.start.kind, 'Field of ' + el, field) + `<div class="more"><p>Example: ${esc(T.usual(el, field))}</p><h3>Comes from</h3><ul>${shape.back.map(x => hop(x, '←')).join('') || '<li class="row">Not traced yet</li>'}</ul>` +
      `<h3>Goes to</h3><ul>${shape.on.map(x => hop(x, '→')).join('') || '<li class="row">Nothing in the specs uses it</li>'}</ul></div>`;
  },
  slice() {
    return head('', 'Slice' + (now.status ? ' · ' + now.status : ''), now.slice) + walk() + '<div class="more">' + g.cards.filter(q => q.of?.name === now.slice).map(q => `<div class="note ${q.kind}">${wire(q.name)}</div>`).join('') +
      g.specs.filter(s => s.slice === now.slice).map(s => `<button type="button" class="row spec-title" data-spec="${s.i}">${esc(s.title)}</button>${gwt(s)}`).join('') + (now.shape.steps.length ? steps('Cards') : '<p>No cards yet.</p>') + '</div>';
  },
  chapter() {
    const c = now.chapter, own = uniq(g.slices.filter(s => s.chapter === c.name).map(s => s.name));
    return head('', 'Workflow', c.name) + walk() + `<div class="more"><p>${esc(c.purpose)}</p>${(c.summary || '').split('\n').filter(Boolean).map(l => `<p>${esc(l)}</p>`).join('')}<p>${esc(c.status)}</p>` +
      block('Slices', own.map(s => `<li><button type="button" class="row" data-slice="${g.slices.findIndex(x => x.name === s)}">${esc(s)}<small>${esc(g.slices.find(x => x.name === s && x.status)?.status)}</small></button></li>`)) + '</div>';
  },
  points() {
    const bare = s => esc(s.replace(/^[?!] /, '')), notes = k => [...g.wide.filter(f => (f.kind || 'problem') === k).map(f => `<li class="row">${bare(f.text)}<small>The whole model</small></li>`),
      ...g.cards.filter(n => n.kind === k).map(q => `<li><button type="button" class="row" data-card="${(q.about || q).id}">${bare(q.name)}<small>${esc((q.about || q.of).name)}</small></button></li>`)];
    const fields = list => list.map(x => `<li><button type="button" class="row" data-el="${esc(x.el)}" data-field="${esc(x.field)}"><b>${esc(x.field)}</b> on ${name(x.el)}${x.why || x.by ? `<small>${esc(x.why || 'by ' + x.by)}</small>` : ''}</button></li>`);
    const orphans = g.cards.filter(n => n.kind === 'event' && !g.outside.has(n.lane) && !n.in.some(e => e.a.kind === 'command')).length;
    const to = (n, text) => `<li><button type="button" class="row" data-card="${n.id}">${name(text)}</button></li>`, own = regions[cur].e, others = regions.filter(r => r.m !== m);
    const away = others.flatMap(r => r.e.crosses.filter(x => x.kind === 'event' && own.names.includes(x.other) && own.records.has(plain(x.what))).map(x => `<li class="row">${name(plain(x.what))} → ${esc(r.m.region)}</li>`));
    const callers = g.cards.filter(n => n.kind === 'caller' && !(n.in.length && others.some(r => r.e.names.includes(n.name))));      // a domain of this board that reads a view of ours is listed above, not here
    const off = loose.filter(x => touches(x, m.region)).map(x => {              // it leads to the card that names the other domain, when that card is on this one's timeline
      const [rule, text] = says(x).split(/: (.*)/s), here = !x.names && m.region === (rule === 'Call nobody takes' ? x.from : x.to), n = here && g.cards.find(n => n.slice === x.slice && isEdge(n) && `${plain(x.what).replace(/^⚙ /, '')}.`.startsWith(`${n.name}.`));
      return n ? `<li><button type="button" class="row" data-card="${n.id}"><b>${rule}</b> ${esc(text)}</button></li>` : `<li class="row"><b>${rule}</b> ${esc(text)}</li>`;
    });
    return '<div class="top"><div><h2>Open points</h2></div><button type="button" class="plain" data-do="close" aria-label="Close">×</button></div>' +
      block('Doesn’t add up', g.broken.map(b => `<li class="row"><b>${esc(b.who)}</b> ${esc(b.text)}</li>`)) + block('Without a match in the other domain', off) +
      block('Only in specs, not on the timeline', g.loose.map(l => `<li><button type="button" class="row" data-spec="${l.specs[0].i}"><b>${name(l.name)}</b><small>${esc(l.specs.map(s => s.title).join(', '))}</small></button></li>`), '<p>Fine for an outcome that happens only sometimes. After a rename, it is the old name.</p>') + block('Fields with no source', fields(T.gaps)) + block('Problems', notes('problem')) + block('Questions', notes('question')) +
      block('Values that start inside the system', fields(T.born), '<p>No command and no earlier event in the specs carries these. Fine for an id or a time the system makes; otherwise something is missing.</p>') +
      block('Crosses the edge of this domain', [...g.cards.filter(n => n.kind === 'event' && g.outside.has(n.lane)).map(n => to(n, `${n.lane} → ${n.name}`)), ...g.cards.filter(n => n.calls).map(n => to(n, `⚙ ${n.name} → ${n.calls}`)),
        ...callers.map(n => to(n, n.in.length ? `${n.in[0].a.name} → ${n.name}` : `${n.name} → ${n.out[0]?.b.name || n.lines?.[0] || '?'}`)), ...uniq(away)]) +
      (orphans ? `<h3>Dashed arrows</h3><p>${orphans} of our events have no command yet.</p>` : '') + block('Last changes', (m.log || []).map(l => `<li class="row">${esc(l)}</li>`)) + '<button type="button" class="wide" data-do="model">Copy the whole model</button>';
  },
};

/* ---------- 9. What people do ---------- */
const rest = () => innerWidth > 820 ? pages[cur < 0 ? 'land' : 'points']() : '';      // while nothing is pointed at
function show(next, { keep, move } = {}) {                                       // next: one of the views below, or null
  settle(); seat = null;
  past = keep && now?.shape ? [...past, now] : [];
  now = next;
  panel.innerHTML = now ? pages[now.page]() : rest();
  panel.scrollTop = 0;
  light(now?.shape, true);
  if (now?.at) requestAnimationFrame(() => reveal(now?.at, move));
  remember();
}
const view = (page, shape, i, more) => ({ page, shape, i, at: shape.steps[i], ...more });
const views = {                                                                 // what the board and the panel show for each thing one can point at
  box: b => { const ways = land.ways.filter(w => w.from === b || w.to === b); return { page: 'box', box: b, at: b, shape: { ways, boxes: uniq([b, ...ways.flatMap(w => [w.from, w.to])]), steps: [] } }; },
  who: (who, b) => ({ page: 'who', who, at: b, shape: { ways: [], boxes: land.boxes.filter(o => o.people.some(p => p.who === who)), who, steps: [] } }),
  way: w => ({ page: 'way', way: w, at: w.from, shape: { ways: [w], boxes: [w.from, w.to], steps: [] } }),
  card: n => { if (n.of) return views.slice(n.of); const c = n.about || n, shape = journey(g, c); return view('card', shape, shape.enters.get(c)); },
  spec: s => view('spec', story(g, T, s), 0, { sp: s, id: s.id }),
  field: (el, field) => { const shape = fieldPath(g, T, el, field, now?.at); return view('field', shape, shape.steps.indexOf(shape.start), { el, field }); },
  slice: s => {
    const shape = together(g.cards.filter(n => n.slice === s.name)), empty = !shape.steps.length;
    for (const n of g.cards) if (n.of === s) shape.lit.set(n, 'core');
    return view('slice', shape, 0, { slice: s.name, status: s.status, ...(empty && { at: { box: boxOf(board.querySelector(`[data-slice="${g.slices.indexOf(s)}"]`)) } }) });      // without cards, its heading is what to go to
  },
  chapter: c => view('chapter', together(g.cards.filter(n => n.chapter === c.name && n.lane !== NOTES)), 0, { chapter: c }),
  id: id => { const n = g.cards.find(n => n.id === id), s = g.specs.find(s => s.id === id); return n ? views.card(n) : s && views.spec(s); },
};
function step(i) {
  if (!now?.shape?.steps[i]) return;
  if (now.page === 'slice' || now.page === 'chapter') { past = [...past, now]; now = { ...now, page: 'card' }; }
  now.i = i; now.at = now.shape.steps[i];
  const away = now.at.region !== m.region, kept = [now, past];
  if (away) { openRegion(regions.findIndex(r => r.m.region === now.at.region)); [now, past] = kept; }      // the walk goes on in another domain: that timeline comes up, and the walk stays
  const y = panel.scrollTop; panel.innerHTML = pages[now.page](); panel.scrollTop = y;
  const r = panel.querySelector('.now')?.getBoundingClientRect(), p = panel.getBoundingClientRect();
  if (r) panel.scrollTop += r.bottom > p.bottom ? Math.min(r.bottom - p.bottom + 14, r.top - p.top - 14) : r.top < p.top ? r.top - p.top - 14 : 0;
  light(now.shape); reveal(now.at, true, away); remember();
}
function pick(what) {                                                           // the same walk, now through the command that was picked for a call, or back through the ⚙; and the step into it
  const { start, picks, offers } = now.shape, into = now.at.over[offers.get(now.at).dir].find(n => callAt(n) === what);
  now.shape = journey(regions.find(r => r.m.region === start.region).g, start, new Map([...picks, [now.at, what]]));
  step(now.shape.enters.get(into));
}
let wait = [], seat = null;
function peek(next, fill = true) {                                              // pointing at something lights it and, after a moment, describes it; pointing away brings back what is pinned
  settle();
  wait = [setTimeout(() => light((next || now)?.shape), next ? 40 : 90), fill && setTimeout(() => {
    const kept = [now, past];
    if (next) { seat ??= panel.scrollTop; [now, past] = [next, []]; }
    panel.innerHTML = now ? pages[now.page]() : rest();
    [now, past] = kept;
    panel.scrollTop = next ? 0 : seat ?? panel.scrollTop;
    if (!next) seat = null;
  }, 140)];
}
const settle = () => wait.forEach(clearTimeout);

function reveal(n, always, jump) {
  if (!n?.box) return;
  const z = zoom, b = n.box, w = scroll.clientWidth, h = scroll.clientHeight, x = scroll.scrollLeft, y = scroll.scrollTop, pad = 26;
  const seen = b.x * z > x + pad && (b.x + b.w) * z < x + w - pad && b.y * z > y + pad && (b.y + b.h) * z < y + h - pad;
  if (always || !seen) scroll.scrollTo({ left: b.cx * z - w / 2, top: b.cy * z - h / 2, behavior: jump || matchMedia('(prefers-reduced-motion:reduce)').matches ? 'auto' : 'smooth' });
}
function setZoom(z, mx = scroll.clientWidth / 2, my = scroll.clientHeight / 2) {
  z = Math.min(1.6, Math.max(.2, z));
  const x = (scroll.scrollLeft + mx) / zoom, y = (scroll.scrollTop + my) / zoom;
  zoom = z; resize();
  scroll.scrollLeft = x * z - mx; scroll.scrollTop = y * z - my;
}
function fit() {                                                                // everything lit, or the whole board
  if (cur < 0) { setZoom(Math.min(1, scroll.clientHeight / whole.h)); return; }
  const lit = [...now?.shape?.lit || []].filter(([n, k]) => k === 'core' && n.region === m.region).map(([n]) => n), b = (lit.length ? lit : [...g.cards, ...g.specs]).map(n => n.box).filter(Boolean);
  const x1 = Math.min(...b.map(o => o.x)), x2 = Math.max(...b.map(o => o.x + o.w)), y1 = Math.min(...b.map(o => o.y)) - 20, y2 = Math.max(...b.map(o => o.y + o.h)) + 40;
  setZoom(Math.min(1.1, (scroll.clientWidth - 40) / (x2 - x1), (scroll.clientHeight - 40) / (y2 - y1)));
  scroll.scrollLeft = (x1 + x2) / 2 * zoom - scroll.clientWidth / 2; scroll.scrollTop = (y1 + y2) / 2 * zoom - scroll.clientHeight / 2;
  remember();
}
const KEY = 'event-model-view';
let near;                                                                       // the zoom of the timelines; the Landscape always opens as wide as the screen
function remember() {                                                           // the address of what is shown. A board of one domain also comes back to it on the next visit; one of several opens on its Landscape
  const at = now?.id || now?.at?.id, link = at && (land ? slug(m.region) + '--' + at : at);
  if (cur >= 0) near = zoom;
  try { localStorage.setItem(KEY, JSON.stringify({ link: land ? undefined : link, zoom: near })); if (link || land) history.replaceState(null, '', '#' + (link || '')); } catch {}
}
function openLink(link) {                                                        // "event-order-placed", or "ordering--event-order-placed" when the board has several domains
  const [a, b] = String(link || '').split('--'), many = regions.length > 1, i = many ? regions.findIndex(r => slug(r.m.region) === a) : 0, id = many ? b : a, to = regions[i]?.g;
  if (!to || ![...to.cards, ...to.specs].some(n => n.id === id)) return false;
  if (i !== cur || !g) openRegion(i);
  show(views.id(id), { move: true });
  return true;
}
function level(i) {                                                             // the Landscape, or a domain's timeline
  if (cur >= 0 && g) near = zoom;
  cur = i; zoom = i < 0 ? 1 : near; now = null; past = [];
  document.body.classList.toggle('land', i < 0);
  scroll.setAttribute('aria-label', i < 0 ? 'Landscape of the domains' : 'Event model timeline');
}
function openLand(from) {                                                       // coming out of a timeline, its box is lit
  level(-1);
  $('#title').textContent = regions.map(r => r.m.project).find(Boolean) || 'Event model';
  $('#points').innerHTML = `${loose.length} open<span> point${loose.length === 1 ? '' : 's'}</span>`;
  drawLand();
  scroll.scrollTo(0, 0); show(from ? views.box(from) : null);
}
function openRegion(i) {
  level(i); ({ m, g, T } = regions[i]);
  $('#title').innerHTML = regions.length > 1 ? `<select id="region" aria-label="Domain">${regions.map((r, n) => `<option value="${n}"${n === i ? ' selected' : ''}>${esc(r.m.region)}</option>`).join('')}</select>` : esc(m.region);
  $('#points').innerHTML = `${T.gaps.length + g.broken.length + loose.filter(x => touches(x, m.region)).length + [...g.cards, ...g.wide].filter(n => ['question', 'problem'].includes(n.kind)).length} open<span> points</span>`;
  draw();
}
const firstView = () => { const s = g.specs.find(s => s.given.length > 1 && s.run) || g.specs.find(s => s.run), n = g.cards.find(n => n.kind === 'event') || g.cards[0]; return s ? views.spec(s) : n ? views.card(n) : null; };

function wireUp() {
  const target = e => {
    if (cur < 0) { const el = e.target.closest?.('[data-who],.box,.sum'), b = land.boxes[el?.closest('.box')?.dataset.box]; return el && { el, next: () => !b ? views.way(land.ways[el.dataset.way]) : el.dataset.who ? views.who(el.dataset.who, b) : views.box(b) }; }
    const el = e.target.closest?.('.card,.spec,[data-slice],[data-chapter]'); if (!el) return null;
    const n = g.cards.find(n => n.dom === el), s = !n && g.specs.find(s => s.dom === el), sl = g.slices[el.dataset.slice], ch = g.chapters[el.dataset.chapter];
    return { el, next: () => n ? views.card(n) : s ? views.spec(s) : sl ? views.slice(sl) : views.chapter(ch) };
  };
  let over = null;                                                              // moves only: a board scrolling under a resting pointer lights nothing
  board.addEventListener('pointermove', e => { if (e.pointerType !== 'mouse') return; const t = target(e); if (t?.el === over) return; over = t?.el; peek(t?.next()); });
  panel.addEventListener('pointermove', e => {
    const r = e.pointerType === 'mouse' ? e.target.closest('[data-spec],[data-field],[data-card]') : over; if (r === over) return; over = r;
    peek(r && (r.dataset.spec ? views.spec(g.specs[r.dataset.spec]) : r.dataset.field ? views.field(r.dataset.el, r.dataset.field) : views.id(r.dataset.card)), false);
  });
  board.addEventListener('pointerleave', () => { over = null; peek(); });
  panel.addEventListener('pointerleave', () => { over = null; peek(null, false); });
  scroll.addEventListener('click', e => { const t = target(e); if (t) show(t.next()); else if (now) show(null); });
  panel.addEventListener('click', async e => {
    const b = e.target.closest('button'); if (!b) return;
    settle();
    const d = b.dataset, keep = { keep: true, move: true }, copy = async (text, said) => { try { await navigator.clipboard.writeText(text); b.textContent = said; } catch { b.textContent = 'Copying was blocked here'; } };
    if (d.go) { const [i, id] = d.go.split('|'); openRegion(+i); show(views.id(id), { move: true }); }
    else if (d.do === 'open') { openRegion(now.box.i); show(firstView(), { move: true }); }
    else if (d.spec) show(views.spec(g.specs[d.spec]), keep);
    else if (d.field) show(views.field(d.el, d.field), keep);
    else if (d.card) show(views.id(d.card), { move: true });
    else if (d.slice) show(views.slice(g.slices[d.slice]), keep);
    else if (d.step) step(+d.step);
    else if (d.pick) pick(d.pick);
    else if (d.do === 'next' || d.do === 'prev') step(now.i + (d.do === 'next' ? 1 : -1));
    else if (d.do === 'back') { const rest = past.slice(0, -1), prev = past.at(-1); show(prev); past = rest; panel.innerHTML = pages[now.page](); }
    else if (d.do === 'close') { if (now) show(null); else panel.innerHTML = ''; }
    else if (d.do === 'fold') { panel.classList.toggle('peek'); panel.innerHTML = pages[now.page](); requestAnimationFrame(() => reveal(now?.at)); }
    else if (d.do === 'model') copy(regions[cur].text, 'Copied');
    else if (d.do === 'copy') {
      const n = now.at, s = now.sp, slice = (s || n).slice, [a, b] = source.get(s ? m.specs[s.i] : n.moment);
      copy(`Event model “${m.region}”${regions[cur].file ? ` (${regions[cur].file})` : ''}${slice ? `, slice “${slice}”` : ''}:\n${regions[cur].text.split('\n').slice(a, b + 1).join('\n')}\n\nChange: `, 'Copied: paste it in a chat, add the change');
    }
  });
  $('#points').onclick = () => { settle(); if (cur >= 0) panel.classList.remove('peek'); past = []; now = { page: cur < 0 ? 'land' : 'points' }; panel.innerHTML = pages[now.page](); panel.scrollTop = 0; light(null); };
  if (land) {
    $('header').insertAdjacentHTML('afterbegin', '<button id="up" type="button" aria-label="Back to the Landscape">‹<span> Landscape</span></button>');
    $('#up').onclick = () => openLand(land.boxes.find(b => b.i === cur));
  }
  $('#in').onclick = () => { setZoom(zoom * 1.25); remember(); }; $('#out').onclick = () => { setZoom(zoom / 1.25); remember(); }; $('#fit').onclick = fit;
  scroll.addEventListener('scroll', stick, { passive: true });
  scroll.addEventListener('wheel', e => { if (!e.ctrlKey && !e.metaKey) return; e.preventDefault(); const r = scroll.getBoundingClientRect(); setZoom(zoom * Math.exp(-e.deltaY / 300), e.clientX - r.left, e.clientY - r.top); }, { passive: false });
  let pinch;                                                                    // two fingers zoom the board, not the page
  const two = e => { const [a, b] = e.touches, r = scroll.getBoundingClientRect(); return [Math.hypot(a.clientX - b.clientX, a.clientY - b.clientY), (a.clientX + b.clientX) / 2 - r.left, (a.clientY + b.clientY) / 2 - r.top]; };
  scroll.addEventListener('touchstart', e => { pinch = e.touches.length === 2 ? { d: two(e)[0], z: zoom } : null; }, { passive: true });
  scroll.addEventListener('touchmove', e => { if (!pinch || e.touches.length !== 2) return; e.preventDefault(); const [d, x, y] = two(e); setZoom(pinch.z * d / pinch.d, x, y); }, { passive: false });
  scroll.addEventListener('touchend', () => { if (pinch) { pinch = null; remember(); } });

  const box = $('#find'), hits = $('#hits');
  const search = () => {
    const q = box.value.trim().toLowerCase(), seen = new Set(), has = s => s.toLowerCase().includes(q);
    const list = !q ? [] : [...g.cards.filter(n => n.lane !== NOTES && has(n.name) && !seen.has(n.kind + n.name) && seen.add(n.kind + n.name)).map(n => ({ id: n.id, dot: n.ghost ? 'ghost' : n.kind, text: n.name })), ...g.specs.filter(s => has(s.title)).map(s => ({ id: s.id, text: 'Spec: ' + s.title }))].slice(0, 14);
    hits.innerHTML = list.map(h => `<li><button type="button" data-id="${h.id}">${h.dot ? `<i class="dot ${h.dot}"></i>` : ''}<span>${name(h.text)}</span></button></li>`).join('') || (q ? '<li><button type="button" disabled>Nothing has that name</button></li>' : '');
    hits.hidden = !q;
    return list;
  };
  const go = id => { hits.hidden = true; box.value = ''; box.blur(); show(views.id(id), { move: true }); };
  box.addEventListener('input', search);
  box.addEventListener('keydown', e => { if (e.key === 'Enter') { const [h] = search(); if (h) go(h.id); } });
  hits.addEventListener('click', e => { const id = e.target.closest('button')?.dataset.id; if (id) go(id); });
  addEventListener('click', e => { if (!e.target.closest('.find')) hits.hidden = true; });
  addEventListener('keydown', e => {
    if (e.key === 'Escape') { hits.hidden = true; box.value = ''; if (now) show(null); }
    if (e.target.matches('input')) return;
    if (e.key === '/') { e.preventDefault(); box.focus(); }
    if (now?.shape && (e.key === 'ArrowRight' || e.key === 'ArrowLeft')) { e.preventDefault(); step(now.i + (e.key === 'ArrowRight' ? 1 : -1)); }
  });
  addEventListener('hashchange', () => { if (!location.hash.endsWith(now?.id || now?.at?.id)) openLink(location.hash.slice(1)); });
  $('#title').addEventListener('change', e => { openRegion(+e.target.value); show(firstView(), { move: true }); });
  addEventListener('resize', () => { if (!now) panel.innerHTML = rest(); if (cur < 0) drawLand(); });
}

const named = overview => [...overview.matchAll(/^## \[.*\]\(([^()]+\.md)\)/gm)].map(([, file]) => file);
async function read() {                                                         // the regions' outlines: inside this file, or beside it as the overview names them. `lost`: why one can't be had
  const held = id => $(id).textContent.replace(/<\\(?=\/|!--)/g, '<').trim(), own = held('#model');
  if (own) return own.split(/^(?=# (?!Log\s*$))/m).map(text => ({ text }));
  return Promise.all(named(held('#overview')).map(async file => { try { const r = await fetch(file, { cache: 'no-cache' }); return r.ok ? { file, text: await r.text() } : { file, lost: `${file} can’t be read (${r.status})` }; } catch { return { file, lost: `${file} can’t be read` }; } }));
}
async function start() {
  try {
    const all = await read(), lost = () => all.filter(r => r.lost).map(r => r.lost);
    regions = assemble(all);
    loose = looseEnds(regions.map(r => r.e));
    if (!regions.length) throw new Error(lost().join('. ') || 'the overview in the page names no outline');
    if (lost().length) $('main').insertAdjacentHTML('beforebegin', `<p id="lost" role="alert">${esc(lost().join('. '))}. The board is drawn without ${lost().length > 1 ? 'them' : 'it'}.</p>`);
  } catch (err) { board.innerHTML = `<p style="padding:24px;font-size:17px;max-width:70ch;white-space:pre-wrap">The board can’t be drawn. ${esc(err.message)}</p>`; board.style.position = 'static'; throw err; }
  let old = {}; try { old = JSON.parse(localStorage.getItem(KEY)) || {}; } catch {}
  zoom = near = old.zoom || (innerWidth > 820 ? .9 : .8);
  if (innerWidth <= 820) { panel.classList.add('peek'); $('#find').placeholder = 'Find'; }
  if (regions.length > 1) land = landscape();
  wireUp();
  const linked = openLink(location.hash.slice(1)) || !land && openLink(old.link);      // only a link to a card goes past the Landscape
  if (!linked && land) openLand();
  else if (!linked) { openRegion(0); show(firstView(), { move: true }); }
  const hot = globalThis.claude?.hot;                                           // claude.ai reloads an open page for a new version: whoever is on a card stays there. That is no new visit
  hot?.snapshot?.(() => ({ link: location.hash.slice(1) })); hot?.ready?.(was => { if (land && was?.link) openLink(was.link); });
  document.fonts?.ready.then(() => { measure(); reveal(now?.at, true); });
}
globalThis.eventModel = { parse, build, trail, ends, looseEnds, arrows, assemble, screensOf, inColumn, lay, widths, says, named, journey, story, fieldPath, state: () => ({ m, g, T, now, regions }) };      // for tests
if (globalThis.document) start();
