// The board as a page: reads the outlines (reference/MODEL.md), draws them, lights journeys. No build step, no library.
const $ = s => globalThis.document?.querySelector(s);
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
const name = s => esc(s).replace(/([a-z0-9])(?=[A-Z])/g, '$1<wbr>').replace(/(\w[._])(?=\w)/g, '$1<wbr>');   // long names break between their words
const wire = s => esc(s).replace(/\*\*([^*]+)\*\*/g, '<b>$1</b>').replace(/\[([^\]]+)\]/g, '<u>$1</u>').replace(/(\w[._])(?=\w)/g, '$1<wbr>');
const slug = s => {                                                             // a name as an address has it: small letters, digits and hyphens. One in another script than this gets a code of its own
  const t = s.replace(/ł/gi, 'l').normalize('NFKD').replace(/[\u0300-\u036f]/g, '').toLowerCase(), left = t.replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
  return /(?![a-z0-9])[\p{L}\p{N}]/u.test(t) ? [left, fingerprint(t)].filter(Boolean).join('-') : left;
};
const address = (kind, name) => [kind, slug(name)].filter(Boolean).join('-');   // "event-order-placed": see whereTo
const plain = s => s.replace(/^(?:\?\?\?|~) /, '');
const uniq = a => [...new Set(a)];
const count = (n, one) => `${n} ${one}${n === 1 ? '' : 's'}`;
const LABEL = { event: 'Event', command: 'Command', view: 'View', screen: 'Screen', processor: 'Automation', caller: 'Outside caller' };
const NOTES = 'Findings', MID = 'Commands and views', SPECS = 'Specs';

/* ---------- 1. The outline → the model ----------
   One Markdown file a region, as reference/MODEL.md describes it. model.py reads it the same way; tests/test_model.py compares the two. */
const source = new Map();                                                      // a moment or a spec → its lines, for "Copy for Claude"
function parse(text) {
  const KEY = '[\\w.\\[\\]-]+', LOOSE = '(not sliced yet)', NAMES = { people: 'roles', events: 'events', outside: 'external', 'third parties': 'third' }, PARTS = ['given', 'when', 'then'];
  const NOTE = { '! ': 'problem', '? ': 'question', 'Assumed:': 'assumption', 'Accepted:': 'accepted' };
  const m = { region: '', lanes: { roles: [], events: [], external: [] }, workflows: [], specs: [], findings: [], fields: {}, log: [], formerly: {} }, lanes = m.lanes, bad = [], levels = [];
  const keyOf = l => l.match(RegExp(`^(${KEY}):`))?.[1], any = names => names.filter(Boolean).map(n => n.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('|') || '.^', no = why => { throw new Error(why); };
  const string = t => { const q = t.match(/^"(?:[^"\\]|\\.)*"/) || no('a quote is not closed'); return [JSON.parse(q[0]), t.slice(q[0].length)]; };
  const upTo = (t, end) => { let v; if (t[0] === '"') [v, t] = string(t); const e = t.match(end); return [v ?? (e ? t.slice(0, e.index) : t).trim(), e?.[0], e ? t.slice(e.index + e[0].length) : '']; };
  const list = t => { const out = []; for (t = t.trim(); t; t = t.trim()) { const [v, , rest] = upTo(t, /, /); out.push(v); t = rest; } return out; };
  const nameIn = (t, ends) => { if (t[0] === '"') { const [v, rest] = string(t); return [v, rest.trim(), true]; } const at = Math.min(t.length, ...ends.map(e => t.search(e)).filter(i => i >= 0)); return [t.slice(0, at).trim(), t.slice(at).trim(), false]; };
  const fieldsIn = t => { const out = []; for (t = t.trim(); t; t = t.replace(/^[, ]+/, '')) { let v; if (t[0] === '"') [v, t] = string(t); else { const e = t.match(RegExp(`, (?=-?${KEY}(?::|, |$)|")`)); [v, t] = e ? [t.slice(0, e.index), t.slice(e.index)] : [t, '']; } out.push(v.trim()); } return out; };
  const merged = (base, parts) => { const out = [...base]; for (const p of parts) { const gone = p.match(RegExp(`^-(${KEY})$`))?.[1], k = gone || keyOf(p), at = k ? out.findIndex(l => keyOf(l) === k) : -1; if (gone) { if (at >= 0) out.splice(at, 1); } else if (at < 0) out.push(p); else out[at] = p; } return out; };
  const braces = t => { const q = t.match(/^(?:(?:event|command|view) )?"(?:[^"\\]|\\.)*"/), at = t.indexOf(' {', q ? q[0].length : 0); return at >= 0 && t.endsWith('}') ? [t.slice(0, at), t.slice(at + 2, -1)] : [t, null]; };
  const declare = (n, inner) => { if (inner !== null) m.fields[n] = fieldsIn(inner); return n; };
  const signed = n => n.startsWith('??? ') ? { placeholder: true } : n.startsWith('~ ') ? { unnamed: true } : {};      // nobody knows yet what it is; and: the code does it, but not under this name

  const event = body => {
    const [head, inner] = braces(body), all = [...lanes.events, ...lanes.external], [n, rest, quoted] = nameIn(head, [RegExp(` \\((?:${any(all)})\\)$`)]), lane = rest.match(/^\((.*)\)$/)?.[1];
    return { name: declare(plain(n), inner), lane: lane !== undefined && (quoted || all.includes(lane)) ? lane : lanes.events[0] || m.region, ...signed(n) };
  };
  const who = (kind, body) => {
    let [n, rest] = nameIn(body, [/: /, / \[/, RegExp(` \\((?:${any([...lanes.roles, lanes.processors])})\\)`), ...(kind === 'processor' ? [/ reads /, / calls /] : [])]), fields = [], actions = [], v, end;
    const t = n.startsWith('??? ') ? { placeholder: plain(n), ...(kind === 'screen' ? {} : { kind }) } : { [kind]: plain(n), ...signed(n) }, role = rest.match(RegExp(`^\\((${any([...lanes.roles, lanes.processors])}|[^()]*)\\)\\s*`));      // a lane can have brackets of its own: Ordering (system)
    if (role) { t.role = role[1]; rest = rest.slice(role[0].length); }
    for (const w of ['reads', 'calls']) if (rest.startsWith(w + ' ')) { [t[w], rest] = nameIn(rest.slice(6), [/: /, / \[/, / calls /]); t[w] = plain(t[w]); }
    for (rest = rest.replace(/^[: ]+/, ''); rest; rest = rest.trim()) { if (rest[0] === '[') { [v, end, rest] = upTo(rest.slice(1), /\]/); actions.push(v); } else { [v, end, rest] = upTo(rest, /, | (?=\[)/); fields.push(v); } }
    return { ...t, ...(fields.length ? { fields } : {}), ...(actions.length ? { actions } : {}) };
  };
  const item = body => { let [n, inner] = braces(body), kind = n.match(/^(event|command|view) (?=")/)?.[1]; if (kind) n = n.slice(kind.length + 1); n = n[0] === '"' ? JSON.parse(n) : n.trim(); return { name: n.startsWith('~ ') ? plain(n) : n, kind, inner }; };

  const former = t => {                                                         // "Order taken → Order accepted": a name that something went by before
    try { const [was, rest] = nameIn(t.trim(), [/ → /]), [now, left] = rest.startsWith('→ ') ? nameIn(rest.slice(2).trim(), []) : ['', '']; return was && now && !left && [was, now]; } catch { return false; }
  };

  let wf, sl, blank, moment, spec, actor, where, log = false, piece;
  text.split('\n').forEach((raw, n) => {
    const line = raw.trim();
    if (!line || line.startsWith('<!--')) return;
    try {
      if (line.startsWith('# ')) { log = line === '# Log' && !!m.region; if (!log && m.region) no('a file holds one domain, and here starts another'); if (!log) m.region = line.slice(2).trim(); return; }
      if (log) {
        const [was, now] = line.startsWith('- formerly ') && former(line.slice(11)) || [];
        if (now) m.formerly[was] = uniq([...(Object.hasOwn(m.formerly, was) ? m.formerly[was] : []), now]); else m.log.push(line.replace(/^[- ]+/, ''));
        return;
      }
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
      if (word === 'formerly') no('a former name stands at the end of the file, under `# Log`');
      if (!wf) {
        const c = body.indexOf(': '), k = body.slice(0, c), v = body.slice(c + 2);
        if (NAMES[k]) {
          lanes[NAMES[k]] = uniq([...(lanes[NAMES[k]] || []), ...list(v)]);
          const third = lanes.third || []; lanes.external = uniq([...lanes.external.filter(l => !third.includes(l)), ...third]);      // each has a lane for its events, as every outside system has, under those of `outside:`
        }
        else if (k === 'system') lanes.processors = v;
        else if (k === 'place') [m.x, m.y] = v.split(' ').map(Number);
        else if (['project', 'language', 'replaces', 'page', 'timeline'].includes(k)) m[k] = v;
        else no(`'${k}' is not one of project, language, replaces, people, system, events, outside, third parties, place, page, timeline`);
        return;
      }
      if (body.startsWith('status: ') && !sl) { wf.status = body.slice(8); return; }
      if (!depth) {
        spec = actor = undefined;
        if (word === 'command' || word === 'view') {
          let [head, inner] = braces(rest); if (head[0] === '"') head = JSON.parse(head);
          moment = { ...sl, [word]: where = declare(plain(head), inner), ...signed(head) };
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
      return { name: n, ...(kind !== 'event' ? { kind } : {}), ...(fields.length || inner !== null && m.fields[plain(n)]?.length ? { fields } : {}) };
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
const kindOf = t => ['screen', 'caller', 'processor'].find(k => t[k]) || t.kind || 'screen', gearOf = t => t?.processor || (t?.kind === 'processor' ? t.placeholder : undefined), whoIs = t => t[kindOf(t)] || '??? ' + (t.placeholder || '');      // who or what sends or reads there, also of a `???`, whose name stands under `placeholder`; and what an automation is called
const byHand = (m, t) => t?.caller && [t.role, t.caller].find(n => m.lanes.roles?.includes(n));      // the person who calls without a screen, if it is one: then it is no outside system
function build(m, home = new Map()) {
  const cards = [], arrows = [], slices = [], chapters = [], broken = [];
  const events = {}, views = {}, screens = {}, asked = {};
  const system = m.lanes.processors || 'System', outside = new Set(m.lanes.external || []);
  let col = -1, here = null, last = null, chapter, slice;
  const add = (kind, title, lane, c, more) => {
    const n = { kind, name: title, lane, col: c, chapter, region: m.region, in: [], out: [], over: { in: [], out: [] }, ...more };
    cards.push(n); here?.push(n);
    return n;
  };
  const link = (a, b, more) => { const e = { a, b, ...more }; arrows.push(e); a.out.push(e); b.in.push(e); };
  const latest = (map, key, who) => { const n = map[key]?.at(-1); if (!n) broken.push({ who, slice, text: `names “${key}”, which nothing earlier records` }); return n; };
  const laneOf = t => t.role || t.caller || system;
  const actor = (t, c) => {
    const title = t.placeholder || t.screen || t.caller || t.processor;
    const n = add(kindOf(t), title, laneOf(t), c, { lines: t.fields, actions: t.actions, calls: t.calls, ghost: !!t.placeholder, bare: t.unnamed, person: byHand(m, t) });
    if (t.screen) screens[t.screen] = n;
    if (t.calls && !home.has(t.calls)) asked[t.calls] = n;                      // of a system without an outline we see no more than its answer; what another domain does with a call is on its own timeline
    return n;
  };
  const sends = new Set(m.workflows.flatMap(w => w.moments).filter(o => o.command && gearOf(o.trigger)).map(o => gearOf(o.trigger) + '|' + o.trigger.reads));

  for (const wf of m.workflows) {
    const start = col + 1;
    chapter = wf.name; last = null;
    for (const mo of wf.moments) {
      here = []; slice = mo.slice;
      const t = mo.trigger, r = mo.reader, evs = mo.events || [], first = col + 1;
      if (mo.view) {
        const v = add('view', mo.view, MID, ++col, { ghost: mo.placeholder, bare: mo.unnamed });
        for (const e of mo.fed_by || []) { const n = latest(events, e, mo.view); if (n) link(n, v); }
        (views[mo.view] ??= []).push(v);
        if (r && !(gearOf(r) && sends.has(gearOf(r) + '|' + mo.view))) link(v, actor(r, col));      // a processor stands once, over the command it sends
      } else if (r && !mo.command && !evs.length) {                             // a screen whose view isn't modelled yet
        actor(r, ++col);
      } else {
        const c = ++col;
        let from = null;
        if (t) {
          const s = screens[t.screen], same = s && (!t.role || t.role === s.lane) && !t.fields && !t.actions && s.col >= c - 1;      // the screen just drawn is the one acted on, unless it is someone else's of the same name
          from = same ? s : actor(t, c);
          if (t.reads) { const v = latest(views, t.reads, gearOf(t)); if (v) link(v, from); }
          else if (gearOf(t)) last?.cards.filter(n => last.name === mo.slice && n.kind === 'event' && outside.has(n.lane)).forEach(n => link(n, from));
        }
        const cmd = mo.command && add('command', mo.command, MID, c, { ghost: mo.placeholder, bare: mo.unnamed });
        if (cmd && from) link(from, cmd);
        const made = evs.map((e, i) => {
          const n = add('event', plain(e.name), e.lane, col = c + i, { ghost: e.placeholder, bare: e.unnamed });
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
      for (const n of here) { n.moment = mo; n.slice = mo.slice; if (last) n.run = last; }
    }
    col = Math.max(col, start);                                                 // a workflow that is still empty has a column of its own, or its name would lie over the next one's
    chapters.push({ ...wf, from: start, to: col });
  }
  here = null;
  for (const s of slices) { const all = slices.filter(o => o.name === s.name); s.no = all.indexOf(s) + 1; s.times = all.length; }      // a slice that the story comes back to stands there several times

  const find = (title, c = 0, side = 1) => {                                    // the card of that name nearest to a column, looking right (1) or left (-1) first
    const all = cards.filter(n => n.name === title && n.lane !== NOTES);
    return (side < 0 ? all.findLast(n => n.col <= c) : all.find(n => n.col >= c)) || all[0];
  };
  const specs = (m.specs || []).map((sp, i) => {
    const run = slices.find(s => s.name === sp.slice && (!sp.workflow || s.chapter === sp.workflow)), part = k => (sp[k] || []).map(x => ({ ...x, name: plain(x.name) }));
    const s = { ...sp, i, region: m.region, query: !!sp.side && sp.side !== 'command', run, given: part('given'), when: part('when'), then: part('then') };
    s.names = new Set([...s.given, ...s.when, ...s.then].map(x => x.name));
    return s;
  });
  const told = new Set(specs.flatMap(s => s.then.map(x => x.name)));            // an outcome only its specs tell needs no card
  for (const s of specs) {
    const who = `Spec “${s.title}”`, own = s.run?.cards.find(n => n.kind === (s.query ? 'view' : 'command'));
    if (!s.run) { broken.push({ who, slice: s.slice, text: `belongs to the slice “${s.slice}”, which isn’t on the board` }); continue; }
    for (const x of [...s.given, ...s.when]) if (!find(x.name) && !told.has(x.name)) broken.push({ who, slice: s.slice, text: `uses “${x.name}”, which isn’t on the board` });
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
    if (about) add(f.kind || 'problem', f.text, NOTES, about.col, { about, on: f.on, within: about.slice });      // on: the card it is about, where it isn't the whole slice
    else if (run) add(f.kind || 'problem', f.text, NOTES, run.to, { of: run, within: run.name });   // its slice has no cards yet
    else if (f.on || f.slice) broken.push({ who: f.on || f.slice, slice: f.slice, text: 'has a note, but isn’t on the board' });
    else wide.push(f);
  }
  const used = new Set(cards.map(n => n.lane)), lanesOf = k => cards.filter(n => n.kind === k).map(n => n.lane), people = m.lanes.roles || [];
  const top = uniq([...lanesOf('caller').filter(l => !people.includes(l)), system, ...people, ...lanesOf('screen')]).filter(l => used.has(l));      // whoever calls by hand stands with the people
  const lanes = [...top, MID, ...uniq([...m.lanes.events, ...outside, ...lanesOf('event')]).filter(l => lanesOf('event').includes(l)), ...(used.has(NOTES) ? [NOTES] : []), ...(specs.length ? [SPECS] : [])];
  const taken = new Set();
  for (const n of [...cards, ...specs]) {                                       // what it is and where it stands; of two alike, the later one has a number
    const base = [address(n.kind || 'spec', n.name ?? n.title), slug(n.slice || n.chapter)].filter(Boolean).join('--'); let id = base;
    for (let k = 2; taken.has(id); k++) id = `${base}--${k}`;
    taken.add(n.id = id);
  }
  for (const s of slices) s.id = address('slice', s.name);
  for (const c of chapters) c.id = address('workflow', c.name);
  for (const n of cards) n.row = n.kind === 'event' ? lanes.lastIndexOf(n.lane) : lanes.indexOf(n.lane);      // by its place and not its name: a system that calls us and sends us events has a lane of its name above and one below, and so can a person or our own system
  return { cards, arrows, slices, chapters, specs, lanes, top, broken, loose, wide, outside, find, cols: col + 1 };
}

/* ---------- 3. Fields: where does each value come from? ----------
   The example values in the specs answer that. A value is copied when the command, or an event given before it, holds the same field with the same value;
   renamed when only the value is the same; made from others when it contains theirs. What the examples can't show is written into the field:
   "requested_by: anna ← signed-in user" (a source outside the model), "fee: 40 € ← Zone opened.yearly_fee", or "resident_id: p-1 ← ?" (nobody knows yet).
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
function ends(m) {                                                              // names: its own, then its parts'; records: its events, with their fields' names; stored: where; crosses: an event taken in, a ⚙ that calls, a caller of a command or of a view; people: who works here, and every place they do: a screen, or for a caller who is one of `people:` the command or view; third: the systems this outline says somebody else runs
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
      if (t?.calls) cross('calls', t.calls, '⚙ ' + (gearOf(t) || '?'));
      if (t?.caller) {
        const what = mo.view || mo.command || t.fields?.[0] || '?', person = byHand(m, t);
        if (person) people.get(person).push({ what, ...at, call: true }); else cross(mo.view ? 'view' : 'command', t.caller, what);
      }
      if (t?.role && t.role !== m.lanes.processors && (t.screen || t.placeholder && kindOf(t) !== 'processor')) people.set(t.role, [...(people.get(t.role) || []), { what: whoIs(t), ...at }]);
    }
  }
  for (const s of m.specs || []) if (s.when.length) for (const x of s.then) {
    const n = plain(x.name); if (!records.has(n)) records.set(n, keys(n));
    store(n, place(s.slice, s.workflow || moments.find(mo => mo.slice === s.slice)?.wf));
  }
  return { region: m.region, names, records, stored, crosses, people: new Map([...people].filter(([, at]) => at.length)), third: m.lanes.third || [], commands: moments.some(mo => mo.command) };
}
function homes(board) {                                                         // whose name each is: the domain that goes by it, its own name before another's part. Any other name is a system without an outline here
  const home = new Map();
  for (const e of board) for (const n of e.names.slice(1)) if (!home.has(n)) home.set(n, e);
  for (const e of board) home.set(e.region, e);
  return home;
}
function strangers(board) {                                                     // the systems without an outline here that something crosses to or from: the third parties, which an outline names as such, and the others, of which nobody has said what they are
  const home = homes(board), third = board.flatMap(e => e.third), names = uniq(board.flatMap(e => e.crosses.map(x => x.other))).filter(n => !home.has(n));
  return [names.filter(n => third.includes(n)), names.filter(n => !third.includes(n))];
}
function looseEnds(board) {                                                     // a name is the same on both ends or it doesn't match: nothing is guessed. `of` is the event or call an end is about
  const home = homes(board), out = new Map(), spelt = new Map(), outside = new Set(board.flatMap(e => e.crosses.map(x => x.other)));
  const loose = (rule, a, b, what, slice, of = what) => { const k = [rule, a.region, b.region, what].join('\n'); if (!out.has(k)) out.set(k, { rule, from: a.region, to: b.region, what, slice, of }); };
  for (const e of board) for (const { kind, other, what, keys, slice } of e.crosses) {
    const o = home.get(other); if (!o) continue;                                // a system without an outline here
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
function arrows(board) {                                                        // one for each two boxes, kind and direction. Its items are the events; or the calls, as many as the end that names more of them has, each with everything the other end names: no outline says which ⚙ sends which command. `either`: where both ends name several, the end of which nobody knows which it is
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
    const [kind, from, to] = JSON.parse(way), taken = some.size ? some : read, unsure = kind === 'call' && once(every(sent)).length > 1 && taken.size > 1;
    return { kind, from, to, items: [...(kind === 'event' || taken.size >= sent.size ? taken : sent).keys()].map(name => {
      const start = once(sent.get(name) || (kind === 'call' ? every(sent) : [])), end = once(taken.get(name) || every(taken));
      return { what: (taken.has(name) ? end : start)[0].what, from: start, to: end, planned: ahead(start) || ahead(end), off: off.filter(x => ARROW_RULES[kind].includes(x.rule) && x.from === from && x.to === to && plain(x.of) === name), either: unsure && (taken.has(name) ? 'from' : 'to') };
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
    const a = whose(from), b = whose(to); if (!a || !b) continue;               // a system without an outline here
    if (kind === 'call') meet(a.g.cards.filter(n => n.calls && whose(n.calls) === b), b.g.cards.filter(n => n.kind === 'caller' && !n.moment.view && whose(n.name) === a));
    else for (const { what, off } of items) {
      if (!off.length) meet(sent(a, plain(what)), b.g.cards.filter(n => n.name === plain(what) && b.g.outside.has(n.lane) && whose(n.lane) === a));
      for (const n of a.g.cards) if (n.kind === 'event' && n.name === plain(what) && !a.g.outside.has(n.lane)) n.taken = uniq([...(n.taken || []), to]);      // its card says so: "→ Order"
    }
  }
}
function assemble(all) {                                                        // a board, from its outlines: each domain read and drawn up, then joined to the others. One whose outline is missing or has a mistake is left out, and `lost` says why. `unsaved`: changed since its last save, by the fingerprint that left
  for (const r of all) if (r.code && r.text) r.unsaved = fingerprint(r.text) !== r.code;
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
    'Direct read': `${a} reads '${what}' straight from ${b}${at}, and has no view of its own, fed by events from ${b}`,
  }[rule];
}
const lacks = ({ rule, from: a, to: b, what, of }) => ({                          // the same in the list under an arrow, where the event or call is already named
  'Event nobody sends': `${a} doesn’t record it`, 'Field nobody sends': `${a} doesn’t send its field “${what.slice(plain(of).length + 1)}”`, 'Call nobody takes': `nothing in ${b} has ${a} as its caller`, 'Call nobody makes': `nothing in ${a} calls ${b}`,
  'Direct read': `${a} has no view of its own for that` })[rule];
function screensOf({ e, g }, who) {                                             // a person's screens in one domain: each once in every workflow they use it in, with the places they do and the first card to go to
  const rows = new Map();
  for (const p of e.people.get(who) || []) {
    const key = JSON.stringify([p.wf, p.what, p.call]), own = g.cards.filter(n => p.call ? n.person === who && callAt(n) === p.what : n.kind === 'screen' && n.lane === who && n.name === plain(p.what));
    if (!rows.has(key)) rows.set(key, { wf: p.wf, what: p.what, call: p.call, at: [], card: own.find(n => n.chapter === p.wf) || own[0] });      // a screen acted on right where the story before left it has no second card
    rows.get(key).at.push(p);
  }
  return [...rows.values()];
}
const touches = (x, region) => x.names ? Object.values(x.names).flat().includes(region) : x.from === region || x.to === region;

const PLACE = 25, SPLIT = 30, TRACK = 12, SIDE = 34, BOX = 220;                  // px between two arrows on a box's side, between two boxes, between two tracks, from a box to the first track beside it, and the least width of a box
function best(state, moves, cost) {                                             // one change at a time, the first that helps, until none does
  let least = cost(state);
  for (let again = true; again;) { again = false; for (const next of moves(state)) { const c = cost(next); if (c < least - 1e-9) { [state, least, again] = [next, c, true]; break; } } }
  return [state, least];
}
const moved = (list, i, k) => { const rest = list.filter((_, j) => j !== i); return [...rest.slice(0, k), list[i], ...rest.slice(k)]; };
function lay(names, ways) {                                                     // which column every box stands in, and in what order: senders and callers to the left of who they reach, on a picture about as wide as a screen, with few arrows that cross
  const met = new Set(ways.flatMap(w => [w.from, w.to])), all = [...names].sort((a, b) => a < b ? -1 : 1), boxes = all.filter(n => met.has(n)), n = boxes.length, at = new Map(boxes.map((x, i) => [x, i]));      // by name, so it is the same every time, whatever order the files come in
  const key = w => JSON.stringify([w.from, w.to, w.kind]), links = ways.map((w, way) => ({ way, a: at.get(w.from), b: at.get(w.to), key: key(w) })).sort((x, y) => x.key < y.key ? -1 : 1);
  const tall = boxes.map((_, i) => 78 + 12 * links.filter(l => l.a === i || l.b === i).length), found = new Map();
  const size = (wide, high) => Math.max(wide / 1.5, high) / 60;
  for (let k = 1; k <= Math.min(n, 6); k++) for (const skip of [0, 1, 2, 3]) {
    const cost = col => {
      const high = Array(k).fill(0); col.forEach((c, i) => { high[c] += tall[i] + SPLIT; });
      let sum = 0;
      for (const { a, b } of links) { const d = col[b] - col[a]; sum += !d ? 2.5 : d > 0 ? 2 * (d - 1) : .4 - 2 * (d + 1); for (let c = Math.min(col[a], col[b]) + 1; c < Math.max(col[a], col[b]); c++) high[c] += PLACE; }
      return sum + size((Math.max(...col) - Math.min(...col) + 1) * (BOX + 100), Math.max(...high));
    };
    const moves = function* (col) {
      for (let i = 0; i < n; i++) for (let c = 0; c < k; c++) if (c !== col[i]) yield col.with(i, c);
      for (let i = 0; i < n; i++) for (let j = 0; j < i; j++) if (col[i] !== col[j]) yield col.with(i, col[j]).with(j, col[i]);
    };
    const [col, sum] = best(boxes.map((_, i) => skip ? (i * skip + (i / k | 0)) % k : k >> 1), moves, cost), used = [...new Set(col)].sort((x, y) => x - y), tight = col.map(c => used.indexOf(c));
    found.set(tight.join(), [tight, sum]);
  }
  let plan = { cols: [], links: [] }, least = Infinity;
  for (const [col, sum] of [...found.values()].sort((x, y) => x[1] - y[1]).slice(0, 5)) {
    const start = Array.from({ length: Math.max(...col) + 1 }, () => []), hops = start.map(() => []);      // an arrow that passes a column has a place in it, like a box, so nothing ever runs across a box
    boxes.forEach((_, i) => start[col[i]].push(i));
    links.forEach((l, i) => {
      const [p, q] = col[l.a] <= col[l.b] ? [l.a, l.b] : [l.b, l.a]; let last = p;
      for (let c = col[p] + 1; c < col[q]; c++) { const id = `${i}/${c}`; start[c].push(id); hops[c - 1].push([last, id]); last = id; }
      hops[Math.max(col[p], col[q] - 1)].push([last, q]);
    });
    const cost = cols => {
      const y = new Map(), row = new Map(); let sum = 0;
      for (const list of cols) { let top = 0; list.forEach((x, r) => { const h = tall[x] ?? 0; y.set(x, top + h / 2); row.set(x, r); top += h + SPLIT; }); for (const x of list) y.set(x, y.get(x) - top / 2); }
      hops.forEach((list, c) => {
        const same = list.filter(([p, q]) => col[p] === col[q] && p in tall && q in tall), on = list.filter(h => !same.includes(h));
        for (const [p, q] of list) sum += Math.abs(y.get(p) - y.get(q)) / 150;
        on.forEach(([p, q], i) => { for (let j = 0; j < i; j++) if ((row.get(p) - row.get(on[j][0])) * (row.get(q) - row.get(on[j][1])) < 0) sum += 1.5; });
        for (const [p, q] of same) { const lo = Math.min(row.get(p), row.get(q)), hi = Math.max(row.get(p), row.get(q)); for (const [o] of on) if (row.get(o) > lo && row.get(o) < hi) sum += 1.5; }
      });
      return sum;
    };
    const moves = function* (cols) { for (let c = 0; c < cols.length; c++) for (let i = 0; i < cols[c].length; i++) for (let k = 0; k < cols[c].length; k++) if (k !== i) yield cols.with(c, moved(cols[c], i, k)); };
    for (const from of [start, start.map(l => [...l].reverse())]) { const [cols, more] = best(from, moves, cost); if (sum + more < least) { least = sum + more; plan = { cols, links, hops, col }; } }
  }
  return { ...plan, boxes, apart: all.filter(x => !met.has(x)) };
}
function levels(order) {                                                        // the rung of each arrow between two columns, seen from the left: side by side only where two would touch, and in the order that makes the fewest cross
  const inside = (y, h) => y > Math.min(h.l, h.r) - 5 && y < Math.max(h.l, h.r) + 5, left = h => h.same ? [h.l, h.r] : [h.l], right = h => h.same ? [] : [h.r];
  const pair = (p, q) => left(q).filter(y => inside(y, p)).length + right(p).filter(y => inside(y, q)).length + 20 * right(p).some(y => left(q).some(z => Math.abs(y - z) < 8));      // p left of q
  const cost = list => list.reduce((sum, q, i) => { for (let j = 0; j < i; j++) sum += pair(list[j], q); return sum; }, 0);
  [order] = best(order, function* (list) { for (let i = 0; i < list.length; i++) for (let k = 0; k < list.length; k++) if (k !== i) yield moved(list, i, k); }, cost);
  order.forEach((q, i) => { q.track = Math.max(0, ...order.slice(0, i).filter(p => pair(p, q) || pair(q, p) || inside(p.l, q) || inside(p.r, q) || inside(q.l, p) || inside(q.r, p)).map(p => p.track + 1)); });
  return Math.max(0, ...order.map(h => h.track + 1));
}
function place(plan, high, broad = BOX) {                                       // where exactly: high(name, arrows on its fuller side) is how tall a box is, and broad how wide they all are. Every box moves up or down to where its arrows run straightest, and each arrow gets its turns
  const { cols, links = [], hops = [], col, boxes, apart } = plan, y = new Map(), h = new Map(), sides = new Map(), segs = hops.map((list, c) => list.map(([p, q]) => ({ p, q, c, same: typeof p === 'number' && typeof q === 'number' && col[p] === col[q] })));
  const flat = segs.flat(), order = links.map(() => []);
  { const n = segs.map(() => 0); links.forEach((l, i) => { const c1 = Math.min(col[l.a], col[l.b]), c2 = Math.max(col[l.a], col[l.b]); for (let c = c1; c < Math.max(c2, c1 + 1); c++) order[i].push(segs[c][n[c]++]); }); }
  for (const x of cols.flat()) sides.set(x, [flat.filter(s => s.q === x && !s.same), flat.filter(s => s.p === x || s.same && s.q === x)]);
  for (const list of cols) { let top = 0; for (const x of list) { h.set(x, x in boxes ? high(boxes[x], Math.max(...sides.get(x).map(s => s.length))) : 0); y.set(x, top + h.get(x) / 2); top += h.get(x) + SPLIT; } for (const x of list) y.set(x, y.get(x) - top / 2); }
  const other = (s, x) => s.p === x ? s.q : s.p, port = (s, x) => s[x === s.p ? 'dp' : 'dq'];
  const ports = () => { for (const [x, two] of sides) for (const side of two) {      // from the top of a box's side: the arrows by where they go, and those to a box in the same column outermost, so that the arrows of one box don't cross
    const far = s => { const to = y.get(other(s, x)); return !s.same ? to : to < y.get(x) ? -1e6 - to : 1e6 - to; };
    side.map((s, i) => [far(s), i, s]).sort((a, b) => a[0] - b[0] || a[1] - b[1]).forEach(([, , s], k) => { s[x === s.p ? 'dp' : 'dq'] = (k - (side.length - 1) / 2) * PLACE; });
  } };
  for (let turn = 0; turn < 24; turn++) {
    ports();
    for (const list of turn % 2 ? cols.toReversed() : cols) {
      const runs = []; let off = 0;                                             // boxes that would overlap move as one
      list.forEach((x, r) => {
        if (r) off += (h.get(list[r - 1]) + h.get(x)) / 2 + (x in boxes || list[r - 1] in boxes ? SPLIT : PLACE);
        const pull = sides.get(x).flat().filter(s => !s.same), want = pull.length ? pull.reduce((sum, s) => sum + y.get(other(s, x)) + port(s, other(s, x)) - port(s, x), 0) / pull.length : y.get(x);
        let run = { sum: (want - off) * (pull.length || .1), n: pull.length || .1, of: [[x, off]] };
        while (runs.length && runs.at(-1).sum / runs.at(-1).n > run.sum / run.n) { const up = runs.pop(); run = { sum: up.sum + run.sum, n: up.n + run.n, of: [...up.of, ...run.of] }; }
        runs.push(run);
      });
      for (const run of runs) for (const [x, d] of run.of) y.set(x, run.sum / run.n + d);
    }
  }
  ports();
  for (const s of flat) { s.l = y.get(s.p) + s.dp; s.r = y.get(s.q) + s.dq; }
  for (const s of flat) if (!s.same && s.l !== s.r && Math.abs(s.l - s.r) < 13) {      // a small step is taken out where the box has room for it
    const free = (x, side, end, to) => { const room = Math.max(0, h.get(x) / 2 - 12); return x in boxes && Math.abs(to - y.get(x)) <= room && sides.get(x)[side].every(o => o === s || Math.abs((o.p === x ? o.l : o.r) - to) >= 18); };
    if (free(s.q, 0, 'r', s.l)) s.r = s.l; else if (free(s.p, 1, 'l', s.r)) s.l = s.r;
  }
  const top = Math.min(0, ...cols.flat().map(x => y.get(x) - h.get(x) / 2)), low = cols.length ? Math.min(...cols.flat().map(x => y.get(x) - h.get(x) / 2)) : top, x = [], at = new Map(); let right = 0;
  segs.forEach((list, c) => {
    const bent = list.filter(s => s.same || Math.abs(s.l - s.r) > .5), n = levels(bent), last = c === segs.length - 1;
    x[c] = right; right += broad + (last ? n && SIDE + TRACK * n : Math.max(80, 2 * SIDE + TRACK * (n - 1)));
    const spare = last ? SIDE : (right - x[c] - broad - TRACK * (n - 1)) / 2;
    for (const s of bent) s.x = x[c] + broad + spare + s.track * TRACK;
  });
  cols.forEach((list, c) => { for (const b of list) if (b in boxes) at.set(boxes[b], { x: x[c], y: y.get(b) - h.get(b) / 2 - low, w: broad, h: h.get(b) }); });
  const paths = [];
  links.forEach((l, i) => {
    const pts = []; order[i].forEach(s => { const from = x[s.c] + broad, to = s.same ? from : x[s.c + 1]; pts.push([from, s.l - low], ...(s.x === undefined ? [] : [[s.x, s.l - low], [s.x, s.r - low]]), [to, s.r - low]); });
    const turned = order[i][0].p !== l.a; if (turned) pts.reverse();
    paths[l.way] = { pts: pts.filter((p, k) => !k || k === pts.length - 1 || !(p[1] === pts[k - 1][1] && p[1] === pts[k + 1][1])), side: turned && !order[i][0].same ? 'left' : 'right' };
  });
  let deep = Math.max(0, ...[...at.values()].map(b => b.y + b.h), ...paths.flatMap(p => p.pts.map(q => q[1])));
  const per = Math.max(cols.length, Math.floor((right + 40) / (broad + 40)), Math.min(4, Math.ceil(Math.sqrt(apart.length)))), wide = Math.max(right, Math.min(per, apart.length) * (broad + 40) - 40);
  for (let i = 0; i < apart.length; i += per) {                                 // what nothing crosses to or from stands in rows of its own underneath
    const row = apart.slice(i, i + per), up = deep + (deep ? 44 : 0), from = (wide - row.length * (broad + 40) + 40) / 2;
    row.forEach((n, k) => { at.set(n, { x: from + k * (broad + 40), y: up, w: broad, h: high(n, 0) }); });
    deep = up + Math.max(...row.map(n => at.get(n).h));
  }
  const shift = (wide - right) / 2; if (shift) { for (const b of boxes) at.get(b).x += shift; for (const p of paths) for (const q of p.pts) q[0] += shift; }
  return { at, paths, w: wide, h: deep };
}

/* ---------- 5. Who needs what ----------
   Who stores an event and who reads it; what a slice needs from other slices, and who uses what is in it; and the slices of a domain, with what isn't built yet.
   `model.py show` tells agents the same. The panel says it in the same words, and "Copy for Claude" copies a slice as `show` prints it: tests/test_page.py compares the two. */
function links(m) {                                                             // who stores each event, which views feed on it, and who reads those: each with its slice, or its workflow until there are slices
  const stored = new Map(), feeds = new Map(), reads = new Map();
  const put = (map, key, by, at) => { const all = map.get(key) || map.set(key, []).get(key); if (!all.some(x => x.by === by && x.at === at)) all.push({ by, at }); };
  for (const w of m.workflows) for (const { slice, command, view, events, fed_by, trigger, reader: r } of w.moments) {
    const at = slice || w.name;
    for (const e of events || []) put(stored, plain(e.name), command, at);
    for (const e of fed_by || []) put(feeds, plain(e), view, at);
    if (trigger?.reads) put(reads, trigger.reads, whoIs(trigger), at);
    if (view && r) put(reads, view, whoIs(r), at);
  }
  return { stored, feeds, reads };
}
const WHICH = 'no outline says which';                                          // of several calls from one domain to several commands of another: arrows()
function otherEnds(e, board, names) {                                           // where these events, commands and ⚙ of a domain meet another one on the board. `unsure`: it is one of those named
  const out = new Map(), add = x => out.set(JSON.stringify(x), x);
  for (const o of board) if (o.region !== e.region) {
    const all = (a, b, kind) => a.crosses.filter(x => x.kind === kind && b.names.includes(x.other)), theirs = kind => uniq(all(o, e, kind).map(x => x.what)), takes = theirs('command').length ? theirs('command') : theirs('view'), calls = theirs('calls');
    const several = kind => uniq(all(kind === 'calls' ? e : o, kind === 'calls' ? o : e, 'calls').map(x => JSON.stringify([x.what, x.slice, x.wf]))).length > 1 && (kind === 'calls' ? takes : uniq(all(e, o, 'command').map(x => x.what))).length > 1;
    for (const what of theirs('event').map(plain)) if (names.includes(what)) add({ what, said: 'taken in by another domain', to: o.region, by: [] });
    for (const { kind, other, what } of e.crosses) if (o.names.includes(other) && names.includes(what.replace('⚙ ', ''))) {
      if (kind === 'calls' && takes.length) add({ what, said: 'taken by another domain', to: o.region, by: takes, unsure: several(kind) });
      else if (kind === 'command' && calls.length) add({ what, said: 'called by another domain', to: o.region, by: calls, unsure: several(kind) });
    }
  }
  return [...out.values()];
}
function needs({ m, e }, board, name) {                                         // of a slice: what it needs from other slices, what it takes in from other systems, and who uses what is in it. gives: where that goes to people and other systems, which only its own cards say
  const { stored, feeds, reads } = links(m), mine = m.workflows.flatMap(w => w.moments.filter(mo => mo.slice === name)), events = mine.flatMap(mo => mo.events || []);
  const own = uniq(mine.flatMap(mo => [...(mo.events || []).map(x => plain(x.name)), mo.command, mo.view]).filter(Boolean)), gears = uniq(mine.flatMap(mo => [mo.trigger, mo.reader]).filter(t => t?.calls && gearOf(t)).map(gearOf));
  const given = (m.specs || []).filter(s => s.slice === name).flatMap(s => s.given.map(x => plain(x.name))), meet = otherEnds(e, board, [...own, ...gears]), work = mine.map(mo => mo.trigger?.reads).filter(Boolean);
  const from = what => { const at = uniq((stored.get(what) || []).map(s => s.at)); return at.length ? { what, from: at } : { what, from: uniq(m.workflows.flatMap(w => w.moments.filter(mo => mo.view === what).map(mo => mo.slice || w.name))), list: true }; };      // a to-do list may have a slice of its own
  return {
    gives: mine.flatMap(mo => [...(mo.view && mo.reader && !gearOf(mo.reader) && !reads.get(mo.view).some(x => x.at !== name) ? [{ what: mo.view, to: mo.reader }] : []),      // where another slice reads the view too, `used` has them all
      ...[mo.trigger, mo.reader].filter(t => t?.calls && gearOf(t) && !meet.some(x => x.what === '⚙ ' + gearOf(t))).map(t => ({ what: '⚙ ' + gearOf(t), calls: t.calls }))]),
    needs: uniq([...mine.flatMap(mo => (mo.fed_by || []).map(plain)), ...work, ...given]).filter(n => !own.includes(n)).map(from),
    takes: uniq(events.filter(x => m.lanes.external.includes(x.lane)).map(x => plain(x.name))).map(what => ({ what, from: events.find(x => plain(x.name) === what).lane })),
    used: [...own, ...gears.map(n => '⚙ ' + n)].flatMap(what => [feeds.get(what), reads.get(what)?.some(x => x.at !== name) && reads.get(what)].filter(Boolean).map(by => ({ what, said: 'read by', by })).concat(meet.filter(x => x.what === what))),
  };
}
function contract({ m, T }, n) {                                                // an element's fields as an outline writes them, in braces
  const all = m.fields?.[n] || [...(T.F[n]?.keys() || [])].map(f => `${f}: ${T.usual(n, f)}`), quote = l => /}|^"|, (?=-?[\w.[\]-]+(?::|, |$)|")/.test(l) ? JSON.stringify(l) : l;
  return all.length ? ` {${all.map(quote).join(', ')}}` : '';
}
const someOf = said => said.startsWith('taken') ? 'one of ' : 'one or more of ';      // a ⚙ sends one command, and a command can be sent by several
function brief(r, board, name) {                                                // a slice as text, as `model.py show` prints it: its part of the outline, then what it needs and who uses it, and where it stands
  const { needs: need, used } = needs(r, board, name), order = r.g.slices.map(s => s.name), i = order.indexOf(name), out = [], list = by => by.map(b => /, |^"/.test(b) ? JSON.stringify(b) : b).join(', '); let wf, on;
  for (const l of r.text.split(/\r?\n/)) {
    if (/^#{1,3} /.test(l)) { if (l.startsWith('## ')) wf = l; on = l.startsWith('### ') && l.slice(4).trim().replace(/ \[[^[\]]*\]$/, '') === name; if (on && !out.includes(wf)) out.push(wf); }
    if (on && l.trim()) out.push(l);
  }
  if (need.length) out.push('', 'Needs, from other slices:', ...need.map(({ what, from }) => `- ${what}${contract(r, what)} from slice ${from.join(', ') || '??? (nothing stores it)'}`));
  if (used.length) out.push('', 'Used by:', ...used.map(({ what, said, to, by, unsure }) => `- ${what} is ${said}${to ? `: ${to}${by.length ? `, ${said.startsWith('taken') ? 'with ' : ''}${unsure && by[1] ? `${someOf(said)}${list(by)}; ${WHICH}` : list(by)}` : ''}` : ` ${by.map(x => `${x.by || 'no command'} (slice ${x.at})`).join('; ')}`}`).sort());
  return [...out, '', `On the timeline: after ${order[i - 1] || 'the start'}, before ${order.slice(i + 1).find(n => n !== name) || 'the end'}.`].join('\n');
}
function slicesIn(r) {                                                          // every slice of a domain once, with its status and where it first stands: { status, k, chapter }
  if (!r.slices) { r.slices = new Map(); r.g.slices.forEach((s, k) => { const o = r.slices.get(s.name) || { k, chapter: s.chapter }; o.status ||= s.status; r.slices.set(s.name, o); }); }
  return r.slices;
}
const unbuilt = (r, chapter) => [...slicesIn(r)].filter(([, s]) => AHEAD[s.status] && (!chapter || s.chapter === chapter)).map(([name, s]) => ({ name, ...s }));      // planned or in progress. Where a slice doesn't say, nobody knows

/* ---------- 6. What lights up ----------
   A shape is { lit: Map(card → 'core' | 'far'), lines: [{ a, b, kind }], steps: [card], tags, chips, specs }. A journey can run through several domains. It also has
   legs: its steps, a stretch in one domain after another; enters: card → the step where a stretch comes in; offers: card → what the reader can pick from there.
   For Focus, which draws a shape by itself: called: its name, for the line over the board; sheets: the specs that belong to it, also where none of their cards does; own: the slice or workflow that it is; one: the picture of a journey through several domains (6b). */
const isData = n => ['event', 'command', 'view'].includes(n.kind);
const isEdge = n => isData(n) || n.kind === 'processor';

const callAt = n => n.kind === 'caller' ? n.moment.view || n.moment.command || n.lines?.[0] || '?' : n.name;      // what a call is known by at either end: the ⚙ that makes it, the command it leads to, or the view it reads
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
      const own = follow(from, dir), leg = { from, via: (dir === 'in' ? 'goes on in ' : 'comes from ') + cards[0].region, steps: inTime(own) }, more = onward(own, dir);
      return dir === 'in' ? [...more, leg] : [leg, ...more];
    });
  };
  const back = follow([start], 'in'), on = follow([start], 'out'), enters = new Map(), steps = [];
  const legs = [...onward(back, 'in'), { from: [start], steps: inTime(uniq([...back, ...on])) }, ...onward(on, 'out')];
  for (const l of legs) { for (const n of l.from) enters.set(n, steps.length + l.steps.indexOf(n)); steps.push(...l.steps); }
  return { start, picks, offers, enters, legs, steps, lit, lines: [...lines].map(([e, kind]) => ({ ...e, kind })), specs: isData(start) ? g.specs.filter(s => s.names.has(start.name)) : [] };
}

function journeysOf(g) {                                                        // every journey of a domain once, from where it starts: a person on a screen, each time they act on it; or what nothing on the board led to, such as an outside event
  return g.cards.flatMap(n => {
    const on = n.out.filter(e => !e.rule).map(e => e.b);
    if (n.kind === 'screen' && !n.calls) return on.map(first => ({ who: n.lane, start: n, first, name: first.kind === 'command' && first.slice || first.name }));
    const led = n.in.some(e => !e.rule) || n.over.in.length, goes = n.over.out.length || on.some(x => n.kind !== 'view' || x.kind === 'processor');      // a view that is only looked at starts nothing
    return led || !goes ? [] : [{ who: n.lane, start: n, first: n, name: n.slice || n.name }];
  });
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
  return { lit, lines, tags, chips, steps, items, specs: [sp], sheets: [sp] };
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
    const all = T.sources(n.name, f), known = all.filter(s => !s.worked);       // one scenario shows it copied, and another can't show where it comes from: then it is copied
    for (const s of known.length ? known : all) {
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
function inTime(cards, at = n => n.col) {                                        // time first, then cause before effect inside a column
  const own = new Set(cards), rank = new Map();
  const depth = n => { if (!rank.has(n)) { rank.set(n, 0); rank.set(n, 1 + Math.max(-1, ...n.in.filter(e => !e.rule && own.has(e.a)).map(e => depth(e.a)))); } return rank.get(n); };
  return [...cards].sort((a, b) => at(a) - at(b) || depth(a) - depth(b));
}
const inOrder = shape => ({ ...shape, steps: inTime([...shape.lit].filter(([, k]) => k === 'core').map(([n]) => n)) });

/* ---------- 6b. A journey through several domains, as one picture ----------
   What Focus draws of it: all of its domains on one timeline, as Event Modeling draws a system. It is worked out from journey(), because without Focus the walk goes from timeline to timeline. First which card stands for which: an event that
   another domain takes in is one card, that of the domain that records it, and an automation leads straight to the other domain's command, without the white box for the caller. Then the order, then the lanes. The cards stay the real ones, so
   that each has its own domain's outline behind it.
   The order: a cause stands left of its effect, and each domain keeps the order of its own timeline. Where two outlines contradict each other, that of the domain that comes first on the board holds. Where all of this leaves it open, and no
   outline says what comes first, the domain that is at it goes on for as long as it can. None of it asks where the walk began, so a journey looks the same from each of its cards. */
const TOP = 'Screens and automations', through = shape => uniq((shape.legs || []).map(l => l.steps[0].region));      // through: the domains that a journey runs through
function picture(shape, regions) {                                              // the shape that Focus draws, with `walk`, the one it comes from; across: its domains, as they come; as: card → those that stand for it; notes: card → the findings under it; plan: what drawn() returns
  const doms = through(shape), nth = name => regions.findIndex(r => r.m.region === name), home = n => regions[nth(n.region)], here = n => doms.includes(n.region), has = new Set([...shape.lit].filter(([, kind]) => kind === 'core').map(([n]) => n));
  const asks = (n, dir) => uniq(n.over[dir].map(callAt)).length > 1, chose = (n, x) => shape.picks.get(n) === callAt(x), makes = (a, b) => !asks(a, 'out') || !asks(b, 'in') || chose(a, b) || chose(b, a);      // whether it is known that this automation makes that call
  const as = n => { const from = n.over.in.filter(o => has.has(o) && (n.kind === 'event' ? o.kind === 'event' : n.kind === 'caller' && makes(o, n))); return from.length ? from : [n]; };      // itself, unless it is a second card of what is drawn already
  const cards = regions.flatMap(r => r.g.cards).filter(n => has.has(n) && as(n)[0] === n), drawn = new Set(cards), also = n => n.over.out.filter(o => here(o) && as(o).includes(n));      // also: the second cards that this one stands for, whether the journey comes to them or not

  const arrows = [], ends = new Map(cards.map(n => [n, { in: [], out: [] }])), tied = new Map(cards.map(n => [n, new Set()])), step = n => shape.steps.includes(n);
  const tie = (a, b, { miss, rule } = {}, ink = false) => {                     // each arrow once. One end can be a card that isn't drawn
    const to = tied.get(a) || tied.set(a, new Set()).get(a); if (to.has(b)) return; to.add(b);
    const e = { a, b, miss, rule, ink }; arrows.push(e); ends.get(a)?.out.push(e); ends.get(b)?.in.push(e);
  };
  for (const e of shape.lines) if (e.kind === 'core') for (const a of as(e.a)) for (const b of as(e.b)) tie(a, b, e, true);
  for (const n of cards) {
    for (const o of n.kind === 'command' ? n.over.out : []) if (here(o)) tie(n, o, {}, step(o) && step(n));      // to an event that its domain tells only in a scenario of this command
    for (const c of [n, ...also(n)]) { for (const e of c.out) for (const b of as(e.b)) tie(n, b, e); for (const e of c.in) for (const a of as(e.a)) tie(a, n, e); }
  }

  const cols = new Map(), key = n => n.region + '\n' + n.col, at = n => cols.get(key(n));      // what gets a place is a whole moment
  for (const n of cards) { if (!at(n)) cols.set(key(n), { region: n.region, col: n.col, cards: [], causes: [], after: new Set() }); at(n).cards.push(n); }
  const all = [...cols.values()], met = new Set(), comes = list => { for (; list.length; list = cards.filter(n => !met.has(n) && ends.get(n).in.some(e => !e.rule && met.has(e.a)))) for (const n of list) met.add(n); };      // met: the cards as one comes to them, arrow by arrow, from where the journey begins: wherever nothing in it leads to
  comes(cards.filter(n => !ends.get(n).in.some(e => !e.rule && drawn.has(e.a)))); for (let n; n = cards.find(n => !met.has(n));) comes([n]);      // and round a circle that nothing leads into, from its first card on the board
  const before = (x, y) => {                                                    // x left of y, unless y has to stand left of x already
    if (x === y || y.after.has(x)) return false;
    if (!x.after.has(y)) for (const c of all) if (c === x || c.after.has(x)) for (const o of [y, ...y.after]) c.after.add(o);
    return true;
  };
  const turn = new Map([...met].map((n, i) => [n, i])), causes = arrows.filter(e => !e.rule && drawn.has(e.a) && drawn.has(e.b)).sort((p, q) => turn.get(p.a) - turn.get(q.a));      // so in a circle it is the arrow back to where one has been already that has to lead left
  for (const { a, b } of causes) if (before(at(a), at(b))) at(b).causes.push(at(a));
  const own = regions.filter(r => all.some(c => c.region === r.m.region)).map(r => [...Map.groupBy(r.g.cards.filter(n => drawn.has(n.kind === 'event' ? as(n)[0] : n)), n => n.col)].sort(([a], [b]) => a - b).map(([, list]) => at(list[0]) ? [at(list[0])] : uniq(list.map(n => at(as(n)[0])))));      // each domain's moments in their order, also those of the events it takes in: such a one has the place of the event itself, or of the first that has its name
  for (const line of own) for (let far = 1; far < line.length; far++) for (let i = far; i < line.length; i++) for (const x of line[i - far]) for (const y of line[i]) before(x, y);      // neighbours first
  const order = [], left = new Set(all), last = c => Math.max(-1, ...c.causes.map(o => o.x)); let on;
  while (left.size) {
    const free = [...left].filter(c => ![...left].some(o => o.after.has(c)));      // of one domain never more than one: each two of its moments have an order by now
    const next = free.find(c => c.region === on) || free.sort((p, q) => last(q) - last(p) || nth(p.region) - nth(q.region))[0];
    left.delete(next); next.x = order.push(next) - 1; on = next.region;
  }
  const back = e => drawn.has(e.a) && drawn.has(e.b) && !e.rule && at(e.a).x > at(e.b).x, steps = inTime(cards.filter(step), n => at(n).x), legs = [];
  for (const n of steps) { if (legs.at(-1)?.steps[0].region !== n.region) legs.push({ from: [n], steps: [] }); legs.at(-1).steps.push(n); }
  for (const l of legs) {
    const from = uniq(arrows.filter(e => e.ink && !e.rule && !back(e) && drawn.has(e.a) && l.steps.includes(e.b) && e.a.region !== e.b.region).sort((p, q) => at(p.a).x - at(q.a).x).map(e => e.a.region));
    if (from.length) l.via = 'comes from ' + listed(from);
  }

  const known = homes(regions.map(r => r.e)), lane = n => home(n).g.outside.has(n.lane) ? known.get(n.lane)?.region ?? n.lane : n.region;      // whose event it is: the domain's that records it, and one swimlane for all of that domain's parts
  const recorded = uniq(order.flatMap(c => c.cards.filter(n => n.kind === 'event').map(lane))), outside = new Set(recorded.filter(l => nth(l) < 0)), events = [...recorded.filter(l => !outside.has(l)), ...outside];
  const notes = new Map(cards.map(n => [n, [n, ...also(n).filter(o => as(o)[0] === n)].flatMap(c => home(c).g.cards.filter(q => q.about === c))])), noted = [...notes.values()].some(list => list.length);
  const specs = shape.specs.filter(s => s.run && cards.some(n => n.region === s.region && n.col >= s.run.from && n.col <= s.run.to)), seen = n => drawn.has(as(n)[0]);      // seen: drawn, or another card stands for it
  const top = +cards.some(n => !isData(n)), mid = +cards.some(n => isData(n) && n.kind !== 'event'), row = n => n.kind === 'event' ? top + mid + events.indexOf(lane(n)) : isData(n) ? top : 0, lanes = [...(top ? [TOP] : []), ...(mid ? [MID] : []), ...events, ...(noted ? [NOTES] : []), ...(specs.length ? [SPECS] : [])];
  const spots = new Map(order.flatMap(c => c.cards.map(n => [n, [c.x, row(n)]])));      // in the order of time, for whoever goes from card to card with Tab
  for (const [n, [x]] of [...spots]) for (const q of notes.get(n)) spots.set(q, [x, top + mid + events.length]);
  const slices = [], chapters = [], cuts = [];
  for (const c of order) {
    const { g } = home(c), r = nth(c.region), [n] = c.cards, s = n.run, ch = g.chapters.find(o => c.col >= o.from && c.col <= o.to), was = order[c.x - 1], [slice, chapter] = [slices.at(-1), chapters.at(-1)];
    if (s && slice?.s === s && slice.to === c.x - 1) { slice.to = c.x; slice.shown.push(...c.cards); } else if (s) slices.push({ s, r, key: slices.length, from: c.x, to: c.x, shown: [...c.cards], seen: s.cards.filter(seen).length });
    if (chapter?.c === ch) chapter.to = c.x; else chapters.push({ c: ch, r, key: chapters.length, from: c.x, to: c.x, domain: c.region });      // the name over it: its domain's, with the workflow beside it
    if (was?.region !== c.region) continue;                                     // where another domain's part begins, nothing is left out in between
    const hidden = g.slices.filter(o => o.from > was.col && o.to < c.col && !o.cards.some(n => drawn.has(n)) && (!o.cards.length || !o.cards.every(seen))).length, loose = g.cards.filter(o => !o.slice && o.lane !== NOTES && o.col > was.col && o.col < c.col && !seen(o)).length;
    if (hidden || loose) cuts.push({ x: c.x, text: leftOut(hidden, loose) });
  }
  const names = uniq([...order.map(c => c.region), ...doms]), shown = [...spots.keys()];      // a domain whose only cards are second ones comes last
  return { ...shape, walk: shape, across: names.map(nth), as, notes, steps, legs, lit: new Map(cards.map(n => [n, 'core'])), lines: arrows.filter(e => e.ink && !back(e)).map(e => ({ ...e, kind: 'core' })),
    offers: new Map([...shape.offers].map(([n, o]) => drawn.has(n) ? [n, o] : [n.out[0].b, { ...o, of: n }])),      // who could have called is asked at the command, once one of them is drawn in the caller's place
    plan: { cards: shown, all: shown, specs, slices, chapters, cuts, lanes, top, cols: order.length, outside, spots, arrows, ends: n => ends.get(n) || { in: [], out: [] }, far: e => !drawn.has(e.a) || !drawn.has(e.b) || back(e) } };
}
const leftOut = (slices, loose) => `${[slices && count(slices, 'slice'), loose && count(loose, 'card')].filter(Boolean).join(', ')} hidden`;      // loose: cards that are in no slice yet

/* ---------- 7. Drawing ----------
   All of a timeline; or in Focus only what is picked, without the columns and lanes that have nothing left in them, and a journey through several domains as one picture. One place says what is drawn and where: drawn(). The model keeps its
   own columns and lanes, because journeys, find() and the addresses count on them. A card that isn't drawn has no element and no box. In here Focus is called `alone`, since focus is the keyboard's.
   `d` is what is drawn. `cur`, `m`, `g` and `T` are the domain that one is in: the one whose timeline is shown, or in a picture of several the one of the card one is at. So what draws takes its cards from `d`, and what it needs to know of one from homeOf(). */
const board = $('#board'), ruler = $('#ruler'), scroll = $('#scroll'), panel = $('#panel');      // ruler: the names of the workflows and slices, over the board
let regions = [], missing = [], loose = [], cur = 0, m, g, T, zoom = 1, now = null, past = [], whole, labels = [];      // cur: the domain whose timeline is shown, or -1 for the Landscape. missing: the domains whose outline can't be had
let alone = null, d;                                                            // alone: in Focus, the shape that is drawn by itself (section 6). d: what is drawn
const indexOf = x => regions.findIndex(r => r.m.region === x?.region), homeOf = x => regions[indexOf(x)];      // of a card or a spec: its domain
const COMMIT = /^[0-9a-f]{7,40}$/;                                             // a workflow that was read out of code has the commit in its status
const UNKNOWN = 'unknown yet', BARE = 'not named in code';                    // what `???` and `~` before a name stand for
const live = i => { cur = i; ({ m, g, T } = regions[i]); };                     // to be in that domain from now on
const visit = (i, say) => { const was = cur; if (i < 0 || i === was) return say(); live(i); try { return say(); } finally { live(was); } };      // and only for as long as this takes

function drawn() {                                                              // { cards, specs, lanes, top, cols, slices: [{ s, r, key, from, to, shown, seen }], chapters: [{ c, r, key, from, to }], cuts: [{ x, text }] }. A card stands in column x and lane y of that. r: the domain; key: what its element goes by; seen: how many of a slice's cards one sees; cuts: before which columns something is left out
  if (alone?.across) { for (const [n, at] of alone.plan.spots) [n.x, n.y] = at; return alone.plan; }
  const known = { of: cur, all: g.cards, outside: g.outside, arrows: g.arrows, ends: n => n };      // of: whose timeline it is; all: the cards that the slice map counts; ends: the arrows at a card; far: which of them are only short ones
  if (!alone) {
    for (const n of g.cards) [n.x, n.y] = [n.col, n.row];
    return { ...g, ...known, top: g.top.length, slices: g.slices.map((s, i) => ({ s, r: cur, key: i, from: s.from, to: s.to, shown: s.cards, seen: s.cards.length })), chapters: g.chapters.map((c, i) => ({ c, r: cur, key: i, from: c.from, to: c.to })), cuts: [], far: e => Math.abs(e.a.col - e.b.col) > 2 };
  }
  const lit = n => !!n && alone.lit.get(n) === 'core', sorted = list => uniq(list).sort((a, b) => a - b), { own, sheets = [] } = alone;
  const cards = g.cards.filter(n => lit(n) || lit(n.about)), stands = s => cards.some(n => n.col >= s.from && n.col <= s.to);      // the findings about a card go along
  const specs = g.specs.filter(s => s.run && (sheets.includes(s) || alone.specs?.includes(s) && stands(s.run)));      // its own; and those that mention it, where their slice is drawn
  const cols = sorted([...cards.map(n => n.col), ...specs.filter(s => !stands(s.run)).map(s => s.run.from)]), rows = sorted([...cards.map(n => n.row), ...(specs.length ? [g.lanes.lastIndexOf(SPECS)] : [])]);
  const bare = !cols.length; if (bare) cols.push(own.from);                     // planned by name alone: just the name. An empty workflow has a column and no cards
  for (const n of cards) [n.x, n.y] = [cols.indexOf(n.col), rows.indexOf(n.row)];
  const part = list => list.flatMap(o => { const from = cols.findIndex(c => c >= o.from), to = cols.findLastIndex(c => c <= o.to); return from >= 0 && from <= to ? [{ ...o, from, to }] : []; });
  const cuts = cols.flatMap((b, x) => {
    const a = x ? cols[x - 1] : b, slices = g.slices.filter(s => s.from > a && s.to < b).length, loose = g.cards.filter(n => !n.slice && n.lane !== NOTES && n.col > a && n.col < b).length;      // loose: in no slice yet
    return slices || loose ? [{ x, text: leftOut(slices, loose) }] : [];
  });
  const slices = part(g.slices.map((s, i) => { const shown = s.cards.filter(n => cards.includes(n)); return { s, r: cur, key: i, from: s.from, to: s.to, shown, seen: shown.length }; })).filter(({ s }) => !bare || s === own);
  const chapters = part(g.chapters.map((c, i) => ({ c, r: cur, key: i, from: c.from, to: c.to }))).filter(({ c }) => bare ? c === own || c.name === own.chapter : c.moments.length);
  return { ...known, cards, specs, cuts, slices, chapters, lanes: rows.map(r => g.lanes[r]), top: rows.filter(r => r < g.top.length).length, cols: cols.length, far: e => !e.a.box || !e.b.box };
}
const sliceAt = el => d.slices.find(o => o.key === +el.dataset.slice), chapterAt = el => d.chapters.find(o => o.key === +el.dataset.chapter);      // what an element with a slice's or a workflow's name stands for
const ours = list => list.filter(n => n.lane !== NOTES).length, listed = names => names.length > 1 ? `${names.slice(0, -1).join(', ')} and ${names.at(-1)}` : names[0];
const shareOf = () => [ours(d.cards), (alone.across || [cur]).reduce((n, i) => n + ours(regions[i].g.cards), 0)];      // in Focus: how many cards are drawn, and of how many in the domain, or in all of those that a journey runs through
function sayAlone() {                                                           // the line over the board: what is drawn, how much that is, and which domains a journey runs through
  for (const q of ['.stage', '#size']) $(q).classList.toggle('alone', !!alone);
  if (alone) $('#size').classList.remove('lit');                                // before the cards are there, or they would come up out of the faded ones
  const [some, all] = alone ? shareOf() : [];
  $('#only').innerHTML = alone ? `<p>Only ${alone.called}: ${some} of ${count(all, 'card')}${alone.across ? ` in ${esc(listed(alone.across.map(i => regions[i].m.region)))}.` : ''}</p><button type="button">Show all</button>` : '';
}
function draw() {
  for (const r of regions) for (const n of [...r.g.cards, ...r.g.specs]) n.dom = n.box = undefined;
  d = drawn(); sayAlone();
  const row = i => 1 + i, cells = {}, columns = `repeat(${d.cols},168px)`, away = (l, i) => d.outside.has(l) && !(i < d.top && m.lanes.roles.includes(l)), names = d.cuts.length ? 3 : 2;      // away: a person can be called like an outside system, and is none. names: the line of the slices' names, under that of the cuts
  const edges = last => d.chapters.slice(1).map(c => `<div class="edge" style="grid-area:1/${c.from + 1}/${last}"></div>`).join('');      // where the next workflow starts
  const cuts = (area, text) => d.cuts.map(c => `<div class="cut" style="grid-area:${area(c.x + 1)}">${text(c)}</div>`).join('');
  for (const n of d.cards) (cells[n.x + '|' + n.y] ??= []).push(n);
  Object.assign(board.style, { width: '', height: '', gridTemplateColumns: columns });
  ruler.style.gridTemplateColumns = columns;
  ruler.innerHTML =
    d.chapters.map(({ c, key, from, to, domain }) => `<div class="chapter" style="grid-area:1/${from + 1}/2/${to + 2}"><button type="button" data-chapter="${key}">${domain ? `${esc(domain)} <small>${esc(c.name)}</small>` : esc(c.name)}</button></div>`).join('') + edges(names + 1) + cuts(x => `2/${x}`, c => `<span>${c.text}</span>`) +
    d.slices.map(o => {
      const { s, key, from, to } = o, says = [s.status && icon(s.status) + esc(s.status), shownOf(o)].filter(Boolean).join(', ');
      return `<button type="button" class="slice" data-slice="${key}" style="grid-area:${names}/${from + 1}/${names + 1}/${to + 2}"><span>${name(s.name)}${says && `<small>${says}</small>`}${openOn(o)}</span></button>`;
    }).join('');
  board.innerHTML =
    d.lanes.map((l, i) => `<div class="band" style="grid-row:${row(i)}"></div><div class="lane" style="grid-row:${row(i)}">${esc(l)}${away(l, i) ? ' (outside)' : ''}</div>`).join('') + cuts(x => `1/${x}/${row(d.lanes.length)}`, () => '') + edges(row(d.lanes.length)) +
    Object.values(cells).map(list => `<div class="cell${list[0].y < d.top ? ' top' : list[0].lane === NOTES ? '' : ' data'}" style="grid-area:${row(list[0].y)}/${list[0].x + 1}">${list.map(cardHtml).join('')}</div>`).join('') +
    uniq(d.specs.map(s => s.run).filter(Boolean)).map(s => { const { from, to } = d.slices.find(o => o.s === s); return `<div class="cell specs" style="grid-area:${row(d.lanes.lastIndexOf(SPECS))}/${from + 1}/auto/${to + 2};grid-template-columns:repeat(${to - from + 1},168px)">${d.specs.filter(x => x.run === s).map(specHtml).join('')}</div>`; }).join('') +
    '<svg id="base"></svg><svg id="lines"></svg>';
  for (const n of [...d.cards, ...d.specs]) n.dom = document.getElementById(idOf(n)) || undefined;
  measure();
}
const idOf = n => alone?.across ? `${indexOf(n)}|${n.id}` : n.id;               // two domains can have a card with the same one
const ICON = { planned: 'p', 'in progress': 'i' }, icon = status => ICON[status] ? `<i class="st ${ICON[status]}" aria-hidden="true"></i>` : '';      // done has none
const shownOf = ({ s, seen }) => seen < s.cards.length ? `<b>${seen} of ${count(s.cards.length, 'card')}</b>` : '';      // in Focus, of a slice that is drawn in part
const notesOn = n => alone?.across ? alone.notes.get(n) || [] : homeOf(n).g.cards.filter(q => q.about === n);      // the findings about a card; and in a picture of several domains, about the second cards that it stands for
const userOf = n => alone?.across && !isData(n) && n.lane !== n.name && homeOf(n).e.people.has(n.lane) ? n.lane : '';      // there no lane says who uses a screen, so the screen does
const signs = n => (n.kind === 'processor' ? '⚙ ' : '') + (n.ghost ? '??? ' : ''), looksOf = n => n.kind + (n.ghost ? ' ghost' : '');      // what stands before a card's name; and its colour, which says what it is, with a dashed line round what has no name
function cardHtml(n) {
  const { T } = homeOf(n), who = userOf(n), open = kind => notesOn(n).some(q => q.kind === kind), gap = T.gaps.some(x => x.el === n.name), bad = !gap && open('problem'), mark = gap || bad ? '!' : open('question') ? '?' : '';      // a field without a source, a problem, a question: the worst of them
  const heard = [`${LABEL[n.kind] || n.kind}: ${plain(n.name)}`, who && `used by ${who}`, n.ghost && UNKNOWN, n.bare && BARE, n.calls && `calls ${n.calls}`, n.taken && `goes on to ${n.taken.join(', ')}`, ...[...(n.lines || []), ...(n.actions || [])].map(l => l.replace(/\*\*|[\[\]]/g, '')), gap ? 'a field with no source' : bad ? 'has a problem' : mark && 'has a question'];      // for a screen reader: a card's colour says its kind
  const says = (n.lines || []).map(l => wire(l)), lines = alone?.across && n.kind === 'screen' && says.length ? [says.join(', ')] : says, text = n.lane === NOTES ? wire(n.name) : signs(n) + name(n.name) + (who && `<span class="user">${esc(who)}</span>`) + (n.bare ? `<span class="bare">${BARE}</span>` : '') + (n.calls ? `<span>calls ${esc(n.calls)}</span>` : '') + (n.taken ? `<span>→ ${esc(n.taken.join(', '))}</span>` : '');
  return `<button type="button" class="card ${looksOf(n)}" id="${idOf(n)}"${mark && ` data-mark="${mark}"`}${bad ? ' data-open="problem"' : ''} aria-label="${esc(heard.filter(Boolean).join(', '))}">${text}${lines.map(l => `<span>${l}</span>`).join('')}${n.actions?.length ? `<span class="does">${n.actions.map(a => `<em>${esc(a)}</em>`).join('')}</span>` : ''}</button>`;
}
const swatch = (x, { cards } = g) => { const all = cards.filter(n => n.name === x.name && isData(n)), n = all.find(n => n.ghost) || (x.kind === 'placeholder' && { kind: all[0]?.kind || 'event', ghost: true }); return n ? looksOf(n) : x.kind || 'event'; };
const outcome = s => s.refused ? 'refused: ' + esc(s.refused) : 'nothing happens';
function specHtml(s) {                                                          // Given, When, Then in words, with only the values that make this spec differ; the panel has them all
  const { g, T } = homeOf(s), say = (part, word) => s[part].map((x, i) => `<span class="${swatch(x, g)}"><i>${i ? 'and' : word}</i> ${name(x.name)}${telling(T, part, x).map(t => `<small>${esc(t)}</small>`).join('')}</span>`).join('');
  return `<button type="button" class="spec" id="${idOf(s)}">${esc(s.title)}${say('given', 'Given')}${say('when', 'When')}${say('then', 'Then') || `<span class="${s.refused ? 'no' : 'none'}"><i>Then</i> ${outcome(s)}</span>`}</button>`;
}

const boxOf = dom => { let x = 0, y = 0, el = dom; while (el && el !== board && el !== ruler) { x += el.offsetLeft; y += el.offsetTop; el = el.offsetParent; } const w = dom.offsetWidth, h = dom.offsetHeight; return { x, y, w, h, cx: x + w / 2, cy: y + h / 2 }; };
function measure() {                                                            // the browser lays the cards out, so nothing in the model says where one sits
  if (cur < 0) return measureLand();
  if (mapped) return layMap();
  for (const n of [...d.cards, ...d.specs]) n.box = n.dom && boxOf(n.dom);
  whole = { w: Math.max(board.offsetWidth, ruler.offsetWidth), h: ruler.offsetHeight + board.offsetHeight, top: ruler.offsetHeight };      // a workflow that is still empty has a name right of all cards
  labels = [...board.querySelectorAll('.lane')].map(el => ({ el, from: 0, room: 1e9 })).concat([...ruler.querySelectorAll('.chapter button,.slice span')].map(el => ({ el, from: el.parentNode.offsetLeft - 14, room: el.parentNode.offsetWidth - el.offsetWidth })));
  resize();
  const { far, ends } = d, deep = n => n.kind === 'event' ? 2 : +isData(n), below = (n, o) => deep(o) > deep(n), real = d.arrows.filter(e => !e.rule), stubs = (n, way) => ends(n)[way].filter(e => !e.rule && far(e));      // events lie below commands and views, and those below screens
  const pair = e => [e.a, e.b].map(n => n.region + '|' + n.id).join('\n'), inked = new Set(alone?.lines.filter(e => e.kind === 'core').map(pair)), tagged = n => alone?.tags?.has(n), hang = n => 20 * (alone?.chips?.get(n)?.length || 0);      // in Focus light() draws the shape's own arrows in ink; and a stub stands beside the tag of a spec's step, and under the values
  const stub = (n, x, under, inward, count) => { const y = under ? n.box.y + n.box.h + hang(n) : n.box.y, end = y + (under ? 21 : -21), near = y + (under ? 5 : -5); return `<path d="M${x},${inward ? end : y} V${inward ? near : end}" marker-end="url(#h)"/>${count > 1 ? `<text x="${x + 8}" y="${under ? end : end + 9}">${count}</text>` : ''}`; };
  $('#base').innerHTML = tip('h', 'var(--line)') + real.filter(e => !far(e) && !inked.has(pair(e))).map(e => path(e, '', 'h')).join('') + d.cards.map(n => {   // an arrow over more than two columns shows only when lit; until then a stub at each end says it's there. In Focus one stands for every arrow to a card that isn't drawn; and in a picture of several domains for one that would lead back, because the journey runs in a circle
    const i = stubs(n, 'in'), o = stubs(n, 'out');
    return (i.length ? stub(n, n.box.x + (tagged(n) && !below(n, i[0].a) ? n.box.w - 33 : 13), below(n, i[0].a), true, i.length) : '') + (o.length ? stub(n, n.box.x + n.box.w - (below(n, o[0].b) || !n.dom.dataset.mark ? 13 : tagged(n) && i.length && !below(n, i[0].a) ? 57 : 33), below(n, o[0].b), false, o.length) : '');      // beside the badge at the corner, not under it
  }).join('');
  for (const n of d.cards) {                                                    // and behind each stub the names at its other end, for whoever points at the card. Drawn by the stylesheet: they are no part of the card
    const said = [['out', 'b', 'to'], ['in', 'a', 'from']].map(([way, end, word]) => { const there = stubs(n, way).map(e => e[end]); return { under: there.length && below(n, there[0]), lines: uniq(there.map(c => `${word} ${c.kind === 'processor' ? '⚙ ' : ''}${plain(c.name)}`)) }; });
    const lines = said.flatMap(x => x.lines); if (!lines.length) continue;
    n.dom.dataset.heard ??= n.dom.getAttribute('aria-label');
    n.dom.setAttribute('aria-label', [n.dom.dataset.heard, ...lines].join(', '));
    Object.assign(n.dom.dataset, { ends: lines.join('\n'), side: said.some(x => x.under) ? 'under' : 'over', first: n.x ? '' : 'yes' });
    n.dom.style.setProperty('--hang', hang(n) + 'px');
  }
  if (now?.shape) light(now.shape);
}
const tip = (id, colour) => `<defs><marker id="${id}" viewBox="0 0 10 10" refX="9" refY="5" markerUnits="userSpaceOnUse" markerWidth="11" markerHeight="11" orient="auto"><path d="M0,.8 L9.5,5 L0,9.2 z" style="fill:${colour};stroke:none"/></marker></defs>`;
const path = (e, cls, id, step = 0) => `<path class="${cls} ${e.miss ? 'miss' : e.rule ? 'rule' : ''}" style="--s:${step}" marker-end="url(#${id})" d="${route(e.a, e.b)}"/>`;

function route(from, to) {                                                      // right-angled, through the gaps between lanes and columns, never across a card. What goes down runs down the middle of a card, what goes up beside it
  const a = from.box, b = to.box, G = 12, R = 12 + (to.x % 3) * 6, right = to.x >= from.x, UP = 24;
  const hit = (x, y1, y2) => d.cards.some(n => n !== from && n !== to && n.box.x < x && x < n.box.x + n.box.w && n.box.y < Math.max(y1, y2) - 1 && n.box.y + n.box.h > Math.min(y1, y2) + 1);
  const up = b.y + b.h <= a.y, down = a.y + a.h <= b.y;
  let p;
  if (from.x === to.x && (up || down)) {
    const y1 = up ? a.y : a.y + a.h, y2 = up ? b.y + b.h : b.y, x = a.cx + (up ? UP : 0), side = up ? [a.x, a.x - G, b.x] : [a.x + a.w, a.x + a.w + G, b.x + b.w];
    p = hit(x, y1, y2) ? [[side[0], a.cy], [side[1], a.cy], [side[1], b.cy], [side[2], b.cy]] : [[x, y1], [x, y2]];
  } else {
    const ax = right ? a.x + a.w : a.x, bx = right ? b.x : b.x + b.w, ga = ax + (right ? G : -G), gb = bx + (right ? -G : G);
    if (!up && !down && Math.abs(to.x - from.x) === 1) p = [[ax, a.cy], [gb, a.cy], [gb, b.cy], [bx, b.cy]];
    else {
      const lane = d.cards.filter(n => n.y === to.y).map(n => n.box);
      const rail = up ? (to.y < d.top ? b.y + b.h : Math.max(...lane.map(l => l.y + l.h))) + R : Math.min(...lane.map(l => l.y)) - R;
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

const RING = 8, TAG = 18;                                                       // px that stand out around a card one is at: its ring, and over it the tag of a spec's step
let cover = 0;                                                                  // how much of the window the names of the workflows and slices take, at its top
function resize() {
  Object.assign($('#size').style, { width: whole.w * zoom + 'px', height: whole.h * zoom + 'px' });
  board.style.transform = ruler.style.transform = `scale(${zoom})`; board.style.top = whole.top * zoom + 'px';
  pin(); stick(); grip();
}
/* The board's room changes when a column beside it comes or goes, with the window, and with a line over the board. The Landscape is then fitted again, unless somebody has zoomed it by hand, and the slice map laid out anew. */
function follow() {
  if (!whole) return;
  if (cur >= 0 && mapped) layMap(); else if (cur >= 0) { pin(); stick(); } else if (fitted) fitLand(floor);
  grip();
}
function still(change) {                                                        // a column comes or goes, and what one sees of a timeline stays where it is
  const was = scroll.getBoundingClientRect(); change();
  const is = scroll.getBoundingClientRect(); if (is.left === was.left && is.width === was.width && is.height === was.height) return;
  if (cur >= 0 && !mapped) scroll.scrollLeft += is.left - was.left;
  follow();
}
const grip = () => scroll.classList.toggle('loose', scroll.scrollWidth > scroll.clientWidth || scroll.scrollHeight > scroll.clientHeight);      // whether there is more of the board than fits, so that it can be dragged
const corner = () => { const z = $('.zoom').getBoundingClientRect(), s = scroll.getBoundingClientRect(); return z.top > s.top ? { x: z.left - s.left, y: z.top - s.top } : null; };      // where the zoom buttons lie over the board: only on a phone
function pin() {                                                                // they stay there while the board scrolls down, but not in a window so low that they would leave it no room, such as a phone's on its side
  cover = whole.top * zoom < scroll.clientHeight / 3 ? whole.top * zoom : 0;
  ruler.style.position = cover ? '' : 'relative';
  board.style.setProperty('--cover', cover + 'px');                              // for whoever goes from card to card with Tab: the browser leaves none under them
}
function stick() {                                                              // sideways, the names of the workflows and slices slide along until theirs ends, and those of the lanes all the way
  const x = scroll.scrollLeft / zoom;
  for (const l of labels) l.el.style.transform = `translateX(${Math.max(0, Math.min(x - l.from, l.room))}px)`;
  ruler.classList.toggle('over', !!cover && scroll.scrollTop > 0);
}

function light(shape, run) {
  $('#size').classList.toggle('lit', !!shape && !alone);                       // in Focus nothing fades, and only the card one is at has a ring
  if (cur < 0) return lightLand(shape);
  $('#size').classList.toggle('run', !!run);
  board.querySelectorAll('.card>i').forEach(i => i.remove());
  const here = n => !!alone || n.region === m.region, place = new Map((shape?.steps || []).filter(here).map((n, i) => [n, i]).reverse()), pinned = shape && shape === now?.shape;      // a walk can have steps in other domains
  for (const n of d.cards) {
    const kind = shape?.lit.get(n) || (n.about && shape?.lit.get(n.about)), tags = shape?.tags?.get(n);
    n.dom.classList.toggle('core', kind === 'core');
    n.dom.classList.toggle('far', kind === 'far');
    n.dom.classList.toggle('cur', !!pinned && now.at === n);
    n.dom.style.setProperty('--s', place.get(n) ?? 0);
    if (tags) n.dom.insertAdjacentHTML('beforeend', `<i class="tag${tags.some(t => t.bad) ? ' bad' : ''}">${tags.map(t => t.no).join(', ')} ${esc(uniq(tags.map(t => t.word)).join(', '))}</i>`);
    shape?.chips?.get(n)?.forEach((c, i) => n.dom.insertAdjacentHTML('beforeend', `<i${c.bad ? ' class="bad"' : ''} style="top:calc(100% + ${i * 20 - 7}px)">${esc(c.text)}</i>`));
  }
  for (const s of d.specs) { s.dom?.classList.toggle('core', !!shape?.specs?.includes(s)); s.dom?.classList.toggle('own', !!shape?.sheets?.includes(s)); }      // own: of the slice or workflow that is picked
  ruler.querySelectorAll('.slice').forEach(s => s.classList.toggle('on', !!pinned && now.slice === sliceAt(s).s.name));
  if (mapped) lightMap(shape, pinned && now.at);
  if (alone?.chips) roomFor([...board.querySelectorAll('.card>i')].map(boxOf));
  $('#lines').innerHTML = shape ? tip('hl', 'var(--ink)') + shape.lines.filter(e => here(e.a) && (!alone || e.kind === 'core')).map(e => path(e, e.kind, 'hl', place.get(e.b) ?? 0)).join('') : '';
}

function roomFor(boxes) {                                                       // in Focus the values under a card can stick out of what is drawn, since there may be nothing beside or below it
  const [w, h] = [Math.max(whole.w, ...boxes.map(b => b.x + b.w + 24)), Math.max(whole.h, ...boxes.map(b => whole.top + b.y + b.h + 24))];
  if (w > whole.w || h > whole.h) { Object.assign(whole, { w, h }); resize(); }
}

/* ---------- 8. The Landscape ----------
   What a board of several domains opens on: a box for each, with the names of its people, one for each system without an outline here, and arrows() between them. Ours, not Event Modeling's, and worked
   out from the outlines: nothing is placed by hand. The timelines stay the model. */
const UNREAD = 'outline can’t be read';
let net, land;                                                                  // net: { boxes, ways, plan }, the boxes, and the arrows, each with its two boxes and what is drawn of it. land: the same on a board of several domains, which has a Landscape
function landscape() {
  const names = regions.map(r => r.m.region), [third] = strangers(regions.map(r => r.e)), all = arrows(regions.map(r => r.e)), home = homes(regions.map(r => r.e)), plan = lay(uniq([...names, ...missing.flatMap(r => r.region || []), ...all.flatMap(w => [w.from, w.to])]), all), order = [...plan.cols.flat().filter(x => x in plan.boxes).map(x => plan.boxes[x]), ...plan.apart];
  const boxes = order.map(name => { const i = names.indexOf(name), { m, g, e } = regions[i] || {}; return { name, i, third: third.includes(name), notes: [], late: m ? unbuilt(regions[i]).length : 0, people: [...e?.people || []].map(([who, at]) => ({ who, late: at.every(p => p.mark) })), about: m ? `${count(m.workflows.length, 'workflow')}, ${count(uniq(g.slices.map(s => s.name)).length, 'slice')}` : missing.some(r => r.region === name || r.parts?.includes(name)) ? UNREAD : third.includes(name) ? 'third party' : 'not modeled here' }; });      // a third party only when an outline says so: nothing is guessed
  const note = (name, type, text, at) => boxes.find(b => b.name === (home.get(name)?.region || name)).notes.push({ type, text: `! ${type}: ${text}`, at });
  for (const [i, r] of regions.entries()) {                                     // what is wrong inside a domain is said on its box, first of all: its own timeline is out of sight here
    if (r.unsaved) note(r.m.region, 'Unchecked', 'changed without the save that checks it. Something may be missing or lead nowhere', `${i}|points|`);
    if (r.g.broken.length) note(r.m.region, LOST, `${count(r.g.broken.length, 'line')} of its outline ${r.g.broken.length === 1 ? 'names' : 'name'} what isn’t there`, `${i}|points|`);
  }
  for (const x of loose) {                                                      // and so is what doesn't fit and no arrow can carry
    if (x.rule === 'Direct read') note(x.from, 'Direct read', says(x).slice(x.rule.length + 2), cardAt(x, x.to));
    for (const n in x.names) note(n, 'Naming', says(x));
  }
  const direct = Object.values(Object.groupBy(loose.filter(x => x.rule === 'Direct read' && !all.some(w => w.kind === 'call' && w.from === x.from && w.to === x.to && w.items.some(i => i.to.some(p => p.what === x.what)))), x => JSON.stringify([x.from, x.to])))      // a view that another domain reads is no arrow, but stands in the lists of both, unless a call has it at its end
    .map(list => ({ kind: 'read', from: list[0].from, to: list[0].to, items: list.map(x => { const at = home.get(x.to).crosses.filter(c => c.kind === 'view' && c.what === x.what && home.get(c.other)?.region === x.from); return { what: x.what, from: [], to: at, planned: at.every(p => p.mark), off: [x] }; }) }));
  const [ways, reads] = [all, direct].map(list => list.map(w => ({ ...w, from: boxes.find(b => b.name === w.from), to: boxes.find(b => b.name === w.to), late: w.items.filter(x => x.planned).length, off: w.items.filter(x => x.off.length).length })));
  return { boxes, plan, ways, reads };
}
function cardAt({ what, slice }, region) {                                      // the card that stands for an event or a call on a domain's timeline, or, for what only a scenario tells, the first of its slice: "2|card|event-order-placed"
  const i = regions.findIndex(r => r.m.region === region), cards = regions[i]?.g.cards || [], named = cards.filter(n => n.name === plain(what.replace(/^⚙ /, '')) && isEdge(n));
  const n = named.find(n => n.slice === slice) || named[0] || cards.find(n => n.slice === slice);
  return atCard(i, n);
}
const wayTitle = w => w.from.name + ({ event: ' → ', call: ' calls ', read: ' reads straight from ' })[w.kind] + w.to.name;
const amount = w => count(w.items.length, w.kind === 'read' ? 'view' : w.kind) + (w.late ? `, ${w.late < w.items.length ? w.late + ' ' : ''}not built yet` : '');

function drawLand() {
  const boxHtml = (b, r) => `<div class="box${b.third ? ' third' : b.i < 0 ? ' bare' : ''}" data-box="${r}"><button type="button">${name(b.name)}<small>${esc(b.about)}</small>${b.late ? `<small class="late">${b.late} not built yet</small>` : ''}${uniq(b.notes.map(n => n.type)).map(type => `<em>! ${type}</em>`).join('')}</button>` +
    (b.people.length ? `<div class="folk" role="group" aria-label="People">${b.people.map(p => `<button type="button" class="who${p.late ? ' late' : ''}" data-who="${esc(p.who)}">${name(p.who)}</button>`).join('')}</div>` : '') + '</div>';
  const sumHtml = (w, i) => {                                                   // how many, where the arrow starts
    const n = w.items.length;
    return `<button type="button" class="sum ${w.kind}${w.late === n ? ' late' : ''}${w.off ? ' off' : ''}" data-way="${i}" aria-label="${esc(wayTitle(w))}: ${amount(w)}${w.off ? `, ${w.off} without a match` : ''}"><span>${n}${w.late && w.late < n ? ` (${w.late} ${icon('planned')})` : ''}</span>${w.off ? '<i>!</i>' : ''}</button>`;
  };
  board.style.gridTemplateColumns = '';
  board.innerHTML = '<p class="key"><b>Landscape</b>, an extension of Event Modeling<br><span>events taken in</span><span class="call">calls</span><span class="late">' + icon('planned') + 'not built yet</span><span class="off"><i>!</i> no match</span></p>' +
    land.boxes.map(boxHtml).join('') + land.ways.map(sumHtml).join('') + '<svg id="ways"></svg>';
  board.querySelectorAll('.box').forEach((el, r) => { land.boxes[r].dom = el; });
  board.querySelectorAll('.sum').forEach((el, i) => { land.ways[i].sum = el; });
  measure();
}
function measureLand() {                                                        // the browser says how tall each box is, place() where it goes
  const OUT = 13, EDGE = 28, key = board.querySelector('.key');                   // a count stands this far out of its box, and a wide one grows into it
  for (const b of land.boxes) Object.assign(b.dom.style, { width: 'min-content', overflowWrap: 'normal', minHeight: '', paddingInline: Math.max(12, ...land.ways.filter(w => w.from === b).map(w => w.sum.offsetWidth - OUT + 5)) + 'px' });
  const broad = Math.min(1.5 * BOX, Math.max(BOX, ...land.boxes.map(b => b.dom.offsetWidth + 1)));      // all are as wide as one of them needs to be, so that no name breaks inside a word beside a wide count
  for (const b of land.boxes) Object.assign(b.dom.style, { width: broad + 'px', overflowWrap: '' });
  const { at, paths, w, h } = place(land.plan, (n, arrows) => { const el = land.boxes.find(b => b.name === n).dom; el.style.minHeight = Math.max(64, arrows * PLACE + 14) + 'px'; return el.offsetHeight; }, broad);
  const wide = Math.max(w + 2 * EDGE, 440), left = (wide - w) / 2; board.style.width = wide + 'px';
  const top = key.offsetTop + key.offsetHeight + 24; board.style.height = top + h + 64 + 'px';
  for (const b of land.boxes) { const o = at.get(b.name); Object.assign(b.dom.style, { left: left + o.x + 'px', top: top + o.y + 'px' }); b.box = boxOf(b.dom); }
  $('#ways').innerHTML = land.ways.map((way, i) => {
    const { pts, side } = paths[i], line = pts.map(([x, y]) => [x + left, y + top]), [x, y] = line[0];
    way.sum.classList.add(side); Object.assign(way.sum.style, { left: x + (side === 'left' ? -OUT : OUT) + 'px', top: y + 'px' });
    return `<path class="${way.kind}${way.late === way.items.length ? ' late' : ''}" marker-end="url(#${way.kind}-tip)" d="${bend(line)}"/>`;
  }).join('') + tip('event-tip', 'var(--sent)') + tip('call-tip', 'var(--called)');
  land.ways.forEach((w, i) => { w.line = $('#ways').children[i]; });
  whole = { w: board.offsetWidth, h: board.offsetHeight, top: 0 }; labels = [];
  resize(); lightLand(now?.shape);
}
let floor = 0;                                                                  // how small it may get: 60% as it opens, small enough to see it all and never too small to read; after Fit, as small as it takes
function fitLand(least) {                                                       // as large as its room, and no larger than it is
  setZoom(Math.max(floor = least, Math.min(1, scroll.offsetWidth / whole.w, scroll.offsetHeight / whole.h))); fitted = true;
}
function lightLand(shape) {
  for (const b of land.boxes) { b.dom.classList.toggle('on', !!shape?.boxes.includes(b)); b.dom.classList.toggle('cur', !!shape && shape === now?.shape && now.box === b); }
  for (const w of land.ways) for (const el of [w.sum, w.line]) el.classList.toggle('on', !!shape?.ways.includes(w));
  board.querySelectorAll('[data-who]').forEach(el => el.classList.toggle('on', el.dataset.who === shape?.who));
}

/* ---------- 8b. The slice map ----------
   What Fit shows of a timeline that is too long to be read as a whole: its slices in rows, in the order of the timeline, each with the names of its cards, what isn't built, and what is open. In Focus: only those that are drawn, and how much of the rest there is.
   Of a journey through several domains each part has a row of its own, as a workflow has. Where that gets too high for the window, the slices follow one another without a break, and each part's domain stands over the first of them.
   Ours, not the method's. It lies in the timeline's place, and whatever one picks there leads back to the timeline. Nothing else in the page needs it: without this part, Fit makes the timeline as small as it takes. */
const READ = 11 / 13;                                                           // the zoom at which a timeline's smallest text, of 13 px, has 11
let mapped = null;                                                              // while the map is shown: where the timeline stood before
function showMap() {
  mapped ??= { zoom, x: scroll.scrollLeft, y: scroll.scrollTop }; zoom = 1;
  const inside = ({ from, to }) => o => o.from >= from && o.to <= to, own = part => [...d.slices.filter(inside(part)).map(o => ({ at: o.from, html: tile(o) })),
    ...Object.values(Object.groupBy(d.cards.filter(n => !n.slice && n.lane !== NOTES && n.x >= part.from && n.x <= part.to), n => n.x)).map(list => ({ at: list[0].x, html: `<div class="tile">${chips(list)}</div>` }))]      // cards that are in no slice yet: a tile for each moment
    .sort((a, b) => a.at - b.at).map(t => part.domain ? `<div class="spot"><button type="button" class="of" data-chapter="${part.key}">${esc(part.domain)}</button>${t.html}</div>` : t.html).join('');
  const some = part => { const n = d.slices.filter(inside(part)).length, all = regions[part.r].g.slices.filter(s => s.chapter === part.c.name).length; return n < all ? `${n} of ${count(all, 'slice')}` : ''; };
  const over = part => { const says = [part.domain && esc(part.c.name), some(part)].filter(Boolean).join(', '); return `<div class="chapter"><button type="button" data-chapter="${part.key}">${esc(part.domain || part.c.name)}</button>${says && `<small>${says}</small>`}</div>`; };
  $('#map').innerHTML = `<p>${alone ? 'Its' : 'All'} slices in the order they happen, row by row. Click one to see it on the timeline.</p>` + d.chapters.map(part => `${over(part)}<div class="tiles">${own(part)}</div>`).join('');
  mapButtons(); layMap(); scroll.scrollTo(0, 0); light(now?.shape); reveal(now?.at);
}
function mapButtons() {
  $('#size').classList.toggle('mapped', !!mapped); Object.assign($('#size').style, mapped ? { width: '', height: '' } : {});
  $('#fit').setAttribute('aria-pressed', !!mapped); $('#out').disabled = !!mapped;
}
const openOn = ({ s, r }) => { const n = openIn(r).filter(o => o.slices.includes(s.name)).length; return n ? `<span class="open">${n} open</span>` : ''; };      // on the map, and after Fit on a timeline that is short enough to be read as it is
function tile(o) {
  const { s, key, shown } = o, specs = d.specs.filter(x => x.run === s).length, part = shownOf(o);
  const marks = [AHEAD[s.status] && `<span class="late">${s.status}</span>`, part && `<span>${part}</span>`, openOn(o), specs && `<span>${count(specs, 'spec')}</span>`].filter(Boolean).join('');
  return `<div class="tile${AHEAD[s.status] ? ' ahead' : ''}" data-slice="${key}"><button type="button">${name(s.name)}</button>${marks && `<div class="marks">${marks}</div>`}${chips(shown)}</div>`;
}
const chips = list => Object.values(Object.groupBy(inTime(list), n => `${n.kind} ${n.ghost} ${n.name}`)).map(same => `<button type="button" class="chip ${looksOf(same[0])}" data-cards="${same.map(n => d.all.indexOf(n)).join(' ')}">${signs(same[0])}${name(same[0].name)}</button>`).join('');      // a card that stands twice in a slice is named once
const chipCards = el => el.dataset.cards.split(' ').map(i => d.all[i]);
function layMap() {                                                             // as few columns as fit into the window's height, so that the tiles are wide; where none do, as many as names have room for, and one scrolls down
  const map = $('#map'); map.classList.remove('long', 'flow');
  const at = corner(), room = at ? at.y - 4 : scroll.clientHeight - 16, spots = [...map.querySelectorAll('.spot')], wide = n => (scroll.clientWidth - 32 - 14 * (n - 1)) / n;
  const lay = most => { let cols = 1; for (let n = 1; n === 1 || wide(n) >= 160; n++) { if (n > 1 && wide(n - 1) <= 330 && map.offsetHeight <= room || n > most) break; map.style.setProperty('--n', cols = n); } return cols; };
  lay(Math.max(...[...map.querySelectorAll('.tiles')].map(t => t.children.length)));
  if (spots.length && map.offsetHeight > room) {                                // a journey through several domains, one slice after another: over each part's first the name of its domain, and at the start of a row once more, lighter
    map.classList.add('flow'); const cols = lay(spots.length);
    spots.forEach((e, i) => { const first = !e.previousElementSibling; e.classList.toggle('first', first); e.classList.toggle('again', !first && i % cols === 0); });
  }
  map.classList.toggle('long', map.offsetHeight > room);                        // on a phone, its last row can be scrolled clear of the zoom buttons
  grip();
}
function lightMap(shape, at) {
  for (const el of document.querySelectorAll('#map .chip')) {
    const kinds = chipCards(el).map(n => shape?.lit.get(n));
    el.classList.toggle('core', kinds.includes('core')); el.classList.toggle('far', !kinds.includes('core') && kinds.includes('far')); el.classList.toggle('cur', !!at && chipCards(el).includes(at));
  }
}
function foldMap(z = Math.max(near, READ)) { mapped = null; mapButtons(); zoom = z; fitted = z !== near; scroll.scrollTo(0, 0); }      // what lies under it is to be drawn anew
function leaveMap(z, x = 0, y = 0) { foldMap(z); measure(); scroll.scrollTo(x * zoom, y * zoom); }      // back to the timeline: for something one picked, at a size one can read

/* ---------- 9. The panel ----------
   Its head stays in view: the walk with its buttons, which never move, then what it is and its name. Under that the answer comes first, then the details, and a journey last.
   A row that leads somewhere is a button and ends in ›; any other is plain text. `data-at` says where it leads: "2|card|event-order-placed" (goTo). In a row, <b> is a name, and <strong> the first words of a line that goes on. */
const whence = (el, field) => {
  const s = T.sources(el, field), say = x => x.out || x.actor?.name || x.el + (x.field && x.field !== field ? '.' + x.field : '');
  if (s.some(x => x.gap)) return '<span class="no">✕ no source</span>';
  if (!s.length) return 'not traced yet';
  if (s[0].starts) return 'starts here';
  if (s.every(x => x.worked)) return 'worked out from ' + esc(uniq(s.flatMap(x => x.worked)).join(', '));
  return (s.every(x => x.part) ? 'made from ' : '← ') + esc(uniq(s.filter(x => !x.worked).map(say)).join(', '));
};
const row = (at, text, small = '', more = '') => { const all = text + (small && `<small>${small}</small>`) + more; return at ? `<li><button type="button" class="row" data-at="${esc(at)}">${all}</button></li>` : `<li class="row">${all}</li>`; };
const block = (title, rows, lead = '') => rows.length ? `<h3>${title}</h3>${lead}<ul>${rows.join('')}</ul>` : '';
const atCard = (i, n) => n && `${i}|card|${n.id}`, atField = (i, el, f) => regions[i].g.find(el) && `${i}|field|${JSON.stringify([el, f])}`;      // what only a scenario tells has no card, so no path either
const fieldRow = (el, f) => row(atField(cur, el, f), `<q>${esc(T.usual(el, f))}</q><b>${esc(f)}</b>`, whence(el, f));
const turn = () => `<div class="turn">${past.length ? '<button type="button" class="plain" data-do="back" aria-label="Back" title="Back">‹</button>' : ''}<button type="button" class="plain" data-do="close" aria-label="Close" title="Close (Esc)">×</button></div>`;
const head = (dot, over, title, walk = '') => `<div class="head">${walk}${turn()}<div class="top">${over ? `<small>${dot ? `<i class="dot ${dot}"></i>` : ''}<span>${esc(over)}</span></small>` : ''}<h2 tabindex="-1">${name(title)}</h2></div></div>`;
const offWalk = () => !!now.beside && !now.shape.steps.includes(now.at);          // in Focus, a card that is drawn and is no step: a screen over a spec's command, an event that is only checked
const walk = () => { const n = now.shape.steps.length, i = now.i, far = now.shape.across || now.shape.legs?.length > 1; return `<div class="walk${n > 1 ? '' : ' lone'}">${n > 1 ? `<button type="button" data-do="prev" aria-label="Previous step" title="Previous step (←)"${i < 1 ? ' disabled' : ''}>←</button><button type="button" data-do="next" aria-label="Next step" title="Next step (→)"${i > n - 2 ? ' disabled' : ''}>→</button>` : ''}<span>${far ? `<b>${name(now.at.region)}</b> ` : ''}${offWalk() ? n > 1 ? `Not one of the ${n} steps` : 'Not a step' : n > 1 ? `Step ${i + 1} of ${n}` : ''}</span><button type="button" class="fold" data-do="fold">${panel.classList.contains('peek') ? 'Details' : 'Less'}</button></div>`; };
const act = (text, button = '<button type="button" data-do="copy">Copy for Claude</button>') => `<div class="act"><span>${text}</span>${button}</div>`;
const more = html => `<div class="more">${html}</div>`;                         // on a phone only behind *Details*

const built = { [AHEAD.planned]: ' (planned)', [AHEAD['in progress']]: ' (in progress)' }, slicesOf = (places, glue = ', ') => uniq(places.map(p => (p.slice || p.what) + (built[p.mark] || ''))).join(glue);
const MONTHS = 'January February March April May June July August September October November December'.split(' ');
function howFar(status) {                                                       // a workflow's line "7 Elaborate Scenarios · extracted · 2023-10-04 · 5143a83", as a sentence. The day and the commit are known by their looks and not by their places, because a line can have a word more ("to-be"), and after a ";" the steps that differ
  const said = status.split(/; */).map((line, i) => {
    const [step, ...rest] = line.split(' · '), no = step.match(/^\d+/)?.[0], commit = rest.find(x => COMMIT.test(x)), day = rest.map(x => x.match(/^(\d{4})-(\d\d)-(\d\d)$/)).find(x => MONTHS[x?.[2] - 1]);
    const how = rest.filter(x => x !== commit && x !== day?.[0]).join(', ') || 'modeled';
    return no && [i ? `step ${no} ${how}` : `${capital(how)} up to step ${no}`, day && `on ${+day[3]} ${MONTHS[day[2] - 1]} ${day[1]}`, commit && `from commit ${commit}`].filter(Boolean).join(', ');
  });
  return said.every(Boolean) ? said.join('; ') : `Status: ${status}`;
}
const within = (at, r = regions[cur]) => { const all = [at].flat(), s = slicesIn(r); return all.length ? `${s.has(all[0]) ? 'slice' : 'workflow'} ${all.map(n => n + (built[AHEAD[s.get(n)?.status]] || '')).join(', ')}` : ''; };      // "slice See all orders (in progress)"; one or several, or the workflow until there are slices
const standsIn = n => (n.slice || n.chapter || '') + (['', '', ' again', ' a 3rd time'][n.run?.no ?? 0] ?? ` a ${n.run.no}th time`);      // the story can come back to a slice: "See my orders again", as model.py says it
const steps = title => {                                                        // a walk through several domains says which one each stretch is in, and where it came from; a name that comes more than once, which slice each stands in
  const { steps: all, legs = [now.shape] } = now.shape, twice = n => all.filter(o => o.name === n.name).length > 1, at = offWalk() ? -1 : now.i; let i = 0;
  const step = n => `<li><button type="button" class="row step${i === at ? ' now' : ''}" data-step="${i++}"><i class="dot ${looksOf(n)}"></i><span>${name(n.name)}${twice(n) || n.calls ? `<small>${esc([twice(n) && standsIn(n), n.calls && `calls ${n.calls}`].filter(Boolean).join(', '))}</small>` : ''}</span></button></li>`;
  return `<div class="steps"><h3>${title}</h3>` + legs.map(l => (legs.length > 1 ? `<p class="flow"><b>${name(l.steps[0].region)}</b>${l.via ? `, ${esc(l.via)}` : ''}</p>` : '') + `<ol>${l.steps.map(step).join('')}</ol>`).join('') + '</div>';
};

const capital = w => w[0].toUpperCase() + w.slice(1);
function gwt(s, items, at) {                                                    // the whole spec, with every example value; the ones that differ are bold. While one walks it, each line leads to its step
  const part = (k, none) => `<dt>${capital(k)}</dt>` + (s[k].map(x => {
    const i = items ? items.findIndex(o => o.x === x) : -1, lines = (x.fields || []).map(l => { const f = T.parse(l); return f && f.value !== T.usual(x.name, f.name) ? `<b>${esc(l)}</b>` : esc(l); });
    const own = `<i class="dot ${swatch(x)}"></i><span>${name(x.name)}</span>${lines.length ? `<small>${lines.join('<br>')}</small>` : ''}`;
    return `<dd>${i < 0 ? `<div class="row">${own}</div>` : `<button type="button" class="row${i === at ? ' now' : ''}" data-step="${i}">${own}</button>`}</dd>`;
  }).join('') || `<dd><p${s.refused && k === 'then' ? ' class="no"' : ''}>${none}</p></dd>`);
  return `<dl class="gwt">${part('given', 'Nothing has happened yet')}${s.query ? '' : part('when', '')}${part('then', capital(outcome(s)))}</dl>`;
}
const specRows = (list, n) => block('Specs', list.map(s => { const as = ['given', 'when', 'then'].filter(k => s[k].some(x => x.name === n.name)); return row(`${cur}|spec|${s.i}`, esc(s.title), `${as.join(', ')}${as.length ? ' ' : ''}in ${esc(s.slice)}`, s.refused ? `<small class="no">Refused: ${esc(s.refused)}</small>` : ''); }));

/* What is open in a domain, each point once: { kind, lead, text, note, on, slices, at }. `note`: how a note says it; `on`: the card or field it is about, where that isn't the whole slice; `at`: where it leads.
   The number on the button and on a domain's row, the list, and what a slice says of itself all come from here. */
const OFF = 'Without a match in the other domain', LOST = 'Doesn’t add up', BLANK = 'Fields with no source', OPEN = { problem: 'Problems', question: 'Questions', assumption: 'Assumptions' }, SORTS = [LOST, OFF, BLANK, ...Object.values(OPEN)];      // in the order they are listed
const howMany = (kind, n) => ({ [OFF]: `${n} without a match in the other domain`, [LOST]: `${count(n, 'line')} that ${n === 1 ? 'doesn’t' : 'don’t'} add up`, [BLANK]: `${count(n, 'field')} with no source` })[kind] || count(n, kind.slice(0, -1).toLowerCase());
function openIn(i) {
  const r = regions[i], { m, g, T } = r, all = [], add = (kind, o) => all.push({ kind, slices: [], ...o });
  if (r.open) return r.open;
  for (const { who, text, slice } of g.broken) add(LOST, { lead: who, text, slices: slice ? [slice] : [], at: slice && slicesIn(r).has(slice) && `${i}|slice|${slicesIn(r).get(slice).k}` });
  for (const x of loose.filter(x => touches(x, m.region))) {                    // the slice it stands in is in one of the two domains
    const [lead, text] = says(x).split(/: (.*)/s), there = x.rule === 'Call nobody takes' ? x.from : x.to;
    add(OFF, { lead, text, slices: there === m.region && x.slice ? [x.slice] : [], at: !x.names && cardAt({ what: x.of, slice: x.slice }, there) });
  }
  for (const { el, field, why } of T.gaps) add(BLANK, { lead: field, text: `on ${el}`, why, slices: uniq(g.cards.filter(n => n.name === el && n.slice).map(n => n.slice)), at: atField(i, el, field) });
  for (const n of [...g.wide, ...g.cards.filter(n => n.lane === NOTES)]) if (OPEN[n.kind || 'problem']) {
    const note = n.text ?? n.name, k = n.within && slicesIn(r).get(n.within)?.k;
    add(OPEN[n.kind || 'problem'], { note, text: note.replace(/^([?!]|Assumed:) /, ''), on: n.on, slices: n.within ? [n.within] : [], at: n.on ? atCard(i, n.about) : k !== undefined ? `${i}|slice|${k}` : atCard(i, n.about) });
  }
  return r.open = all;
}
const points = i => openIn(i).length + !!regions[i].unsaved, pointsOf = list => loose.filter(x => list.some(i => touches(x, regions[i].m.region))).length + list.reduce((n, i) => n + points(i) - openIn(i).filter(o => o.kind === OFF).length, 0), allPoints = () => missing.length + pointsOf(regions.map((_, i) => i));      // of a domain; and of several or of the whole board, each once: an end without a match stands in the list of both domains
const tally = n => `${n} open<span> point${n === 1 ? '' : 's'}</span>`;
const openRows = (i, kind) => openIn(i).filter(o => o.kind === kind).map(o => row(o.at, o.note ? wire(o.text) : `<strong>${name(o.lead)}</strong> ${esc(o.text)}`, [o.why && esc(o.why), o.slices.length ? esc(o.slices.join(', ')) + (o.on ? ' · ' + name(o.on) : '') : o.note ? 'The whole model' : ''].filter(Boolean).join('<br>')));
const unchecked = (list, first = []) => block('Not checked', [...first, ...list.flatMap(i => regions[i].unsaved ? [row(`${i}|points|`, `<strong>${name(regions[i].m.region)}</strong> changed without the save that checks it`)] : [])]);
function openBy(list, lead) {                                                   // of several domains: how much is open in each, what doesn't add up there, and their ends without a match
  const all = list.map(i => ({ i, region: regions[i].m.region, n: points(i) })), quiet = all.filter(o => !o.n).map(o => o.region);
  return (quiet.length < all.length ? `<ul>${all.filter(o => o.n).map(o => row(`${o.i}|points|`, `<q>${o.n}</q><b>${name(o.region)}</b>`)).join('')}</ul>` : '') + (quiet.length ? `<p>Nothing is open in ${esc(listed(quiet))}.</p>` : '') +
    block(LOST, list.flatMap(i => regions[i].g.broken.map(b => row(`${i}|points|`, `<strong>${name(regions[i].m.region)}</strong> ${esc(`${b.who} ${b.text}`)}`)))) +
    block(OFF, loose.filter(x => list.some(i => touches(x, regions[i].m.region))).map(x => { const [rule, text] = says(x).split(/: (.*)/s); return row(!x.names && cardAt({ what: x.of, slice: x.slice }, x.rule === 'Call nobody takes' ? x.from : x.to), `<strong>${rule}</strong> ${esc(text)}`); }), `<p class="flow">${lead}</p>`);
}
const noteBox = ({ kind, note, lead, text, why, on, at }) => {                  // the same on its slice, as the note that the board shows
  const say = note ? wire(note) : `! ${esc(lead)}${kind === OFF ? ': ' : ' '}${esc(text)}${why ? ': ' + esc(why) : ''}`, k = Object.keys(OPEN).find(k => OPEN[k] === kind) || 'problem', own = say + (on ? `<small>on ${name(on)}</small>` : '');
  return at && (on || !note) ? `<button type="button" class="note ${k}" data-at="${esc(at)}">${own}</button>` : `<div class="note ${k}">${own}</div>`;
};
const unbuiltRows = i => unbuilt(regions[i]).map(s => row(`${i}|slice|${s.k}`, `<q>${esc(s.status)}</q><b>${name(s.name)}</b>`));

function crossing(w, here) {                                                    // what one arrow stands for, by the workflow that takes it in; a call to a third party by the one that makes it. A row leads to its card, in the domain asked about if that has one
  const flows = {}; for (const x of w.items) (flows[(x.to[0] || x.from[0]).wf] ??= []).push(x);
  const item = x => {
    const ends = [[x.to[0], w.to], [x.from[0], w.from]], go = (here === w.from ? ends.reverse() : ends).map(([p, box]) => p && cardAt(p, box.name)).find(Boolean);
    const says = [['from', w.from], ['to', w.to]].filter(([end]) => x[end].length).map(([end, box]) => `${name(box.name)}: ${esc(slicesOf(x[end], end === x.either ? ' or ' : ', '))}`).join(' → '), open = x.either && slicesOf(x[x.either], '\n').includes('\n');
    return row(go, `${x.off.length ? '<i class="off">!</i> ' : ''}<b>${name(x.what)}</b>`, says + (open ? `; ${WHICH}` : ''), x.off.map(o => `<small class="no">${o.rule}: ${esc(lacks(o))}</small>`).join(''));
  };
  return Object.entries(flows).map(([wf, list]) => `<p class="flow">${name(list[0].to[0] ? w.to.name : w.from.name)}: ${esc(wf)}</p><ul>${list.map(item).join('')}</ul>`).join('');
}
const wayHead = w => `<h4 class="way ${w.kind}">${esc(wayTitle(w))}<q>${amount(w)}</q></h4>`;
function edges(box) {                                                           // what goes out of a box, and what comes in
  const [out, back] = [['from', 'to'], ['to', 'from']].map(([side, other]) => { const own = [...net.ways, ...net.reads].filter(w => w[side] === box), next = uniq(own.map(w => w[other])); return next.flatMap(o => own.filter(w => w[other] === o)).map(w => wayHead(w) + crossing(w, box)).join(''); });      // events and calls of one neighbour together
  return out || back ? `<h3>Goes out</h3>${out || '<p>Nothing.</p>'}<h3>Comes in</h3>${back || '<p>Nothing.</p>'}` : '<h3>Goes out, comes in</h3><p>Nothing crosses its edge.</p>';
}
function domain(i, button = '') {                                               // what a domain does and what isn't built yet, what is open, then what crosses its edge: on its box, and beside its timeline at rest
  const r = regions[i], { m, g, T } = r, box = net.boxes.find(b => b.i === i), n = points(i), all = slicesIn(r), silent = [...all.values()].filter(s => !s.status).length;
  const orphans = g.cards.filter(n => n.kind === 'event' && !g.outside.has(n.lane) && !n.in.some(e => e.a.kind === 'command')).length, late = unbuiltRows(i);
  const rest = late.splice(late.length > 9 ? 8 : 9);                            // a long list goes on when asked
  const note = first => box.notes.filter(n => ['Unchecked', LOST].includes(n.type) === first).map(n => n.at ? `<button type="button" class="note problem" data-at="${esc(n.at)}">${esc(n.text)}</button>` : `<div class="note problem">${esc(n.text)}</div>`).join('');      // what makes the rest doubtful comes first of all
  return head('', 'Domain', m.region) + act(esc(box.about), button) +
    note(true) + block('Workflows', m.workflows.map((w, k) => { const own = [...all.values()].filter(s => s.chapter === w.name).length, late = unbuilt(r, w.name).length; return row(`${i}|chapter|${k}`, `<b class="lead">${name(w.name)}</b>${w.purpose ? `<span>${esc(w.purpose)}</span>` : ''}`, own ? `${count(own, 'slice')}${late ? `, ${late} not built yet` : ''}` : ''); })) +
    (all.size ? '<h3>Not built yet</h3>' + (late.length ? `<ul>${late.join('')}</ul>${rest.length ? `<details><summary>and ${rest.length} more</summary><ul>${rest.join('')}</ul></details>` : ''}` : silent < all.size ? '<p>Every slice that says so is built.</p>'.replace(silent ? '' : ' that says so', '') : '') + (silent ? `<p>${count(silent, 'slice')} ${silent === 1 ? 'doesn’t' : 'don’t'} say yet whether ${silent === 1 ? 'it is' : 'they are'} built.</p>` : '') : '') +
    '<h3>Open</h3>' + (n ? `<ul>${row(`${i}|points|`, `<b>${count(n, 'open point')}</b>`, [r.unsaved && 'unchecked', ...SORTS.map(k => [k, openIn(i).filter(o => o.kind === k).length]).filter(([, n]) => n).map(([k, n]) => howMany(k, n))].filter(Boolean).join(', '))}</ul>` : '<p>Nothing is open.</p>') + note(false) +
    edges(box) +
    block('Only in specs, not on the timeline', g.loose.map(l => row(`${i}|spec|${l.specs[0].i}`, `<b>${name(l.name)}</b>`, esc(l.specs.map(s => s.title).join(', ')))), '<p>Fine for an outcome that happens only sometimes. After a rename, it is the old name.</p>') +
    block('Values that start inside the system', T.born.map(x => row(atField(i, x.el, x.field), `<strong>${esc(x.field)}</strong> on ${name(x.el)}`, x.by ? 'by ' + esc(x.by) : '')), '<p>No command and no earlier event in the specs carries these. Fine for an id or a time the system makes; otherwise something is missing.</p>') +
    (orphans ? `<h3>Dashed arrows</h3><p>${orphans} of our events ${orphans === 1 ? 'has' : 'have'} no command yet.</p>` : '') + block('Last changes', (m.log || []).map(l => row('', esc(l)))) + `<button type="button" class="wide" data-model="${i}">Copy the whole model</button>`;
}

const across = ({ what, said, to, by }) => {                                    // the other end of what crosses, in the domain that has it: a row for each card there
  const i = regions.findIndex(r => r.m.region === to), { m, g } = regions[i], here = regions[cur].e.names, them = by.map(plain);
  const own = g.cards.filter(n => said.startsWith('taken in') ? n.kind === 'event' && n.name === what && here.includes(n.lane) : said.startsWith('called') ? n.calls && here.includes(n.calls) && them.includes('⚙ ' + n.name) : ['command', 'view'].includes(n.kind) && them.includes(n.name) && n.in.concat(n.out).some(e => [e.a, e.b].some(c => c.kind === 'caller' && here.includes(c.name))));
  const seen = new Set(), once = own.filter(n => { const k = n.slice + '|' + n.name; return !seen.has(k) && seen.add(k); });
  return once.map(n => row(atCard(i, n), `<b>${name(m.region)}</b>`, [said.startsWith('taken in') ? '' : said.startsWith('called') ? '⚙ ' + name(n.name) : 'with ' + name(n.name), esc(within(n.slice || n.chapter, regions[i]))].filter(Boolean).join(', ')));
};
const cardIn = (kind, name, at, near) => { const all = g.cards.filter(n => (kind ? n.kind === kind : !isData(n)) && n.name === plain(name || '') && (n.slice || n.chapter) === at); return all.find(n => [...n.in, ...n.out].some(e => e.a.name === near || e.b.name === near)) || all[0]; };      // the one that has to do with that other card, where a slice has it twice
const reader = (what, x) => { const n = cardIn('view', x.by, x.at, what) || cardIn('', x.by, x.at, what); return row(atCard(cur, n), `<b>${n?.kind === 'processor' ? '⚙ ' : ''}${name(x.by)}</b>`, esc(x.at === now.slice ? 'this slice' : within(x.at))); };
function fate(n) {                                                              // an event: where it comes from, who reads it, here and in other domains, and which commands only check it
  const { stored, feeds } = links(m), mine = !g.outside.has(n.lane), all = g.cards.filter(o => o.name === n.name && o.kind === 'event'), out = all.flatMap(o => o.out);
  const readers = [...(feeds.get(n.name) || []).map(x => reader(n.name, x)), ...uniq(out.filter(e => !e.rule && e.b.kind === 'processor').map(e => e.b)).map(b => row(atCard(cur, b), `<b>⚙ ${name(b.name)}</b>`, esc(within(b.slice || b.chapter))))];
  const taken = otherEnds(regions[cur].e, regions.map(r => r.e), [n.name]).filter(x => x.said === 'taken in by another domain').flatMap(across), ends = otherEnd(n);
  const from = net.boxes.find(b => b.name === n.lane) || net.boxes.find(b => regions[b.i]?.e.names.includes(n.lane));
  return more(mine ? block('Stored by', (stored.get(n.name) || []).map(({ by, at }) => row(atCard(cur, cardIn(by ? 'command' : 'event', by || n.name, at, n.name)), by ? `<b>${name(by)}</b>` : 'No command', esc(within(at))))) : '') +
    (mine ? '' : `<h3>Comes from</h3>` + (ends || `<ul>${row('', `<b>${name(n.lane)}</b>`, from ? esc(from.i < 0 ? from.about : 'nothing there records it') : '')}</ul>`)) +
    more(`<h3>Read by</h3>` + (readers.length ? `<ul>${readers.join('')}</ul>` : `<p>${taken.length ? 'Nothing on this timeline.' : 'Nobody reads it.'}</p>`)) +
    (mine && (taken.length || ends) ? `<h3>Taken in by another domain</h3><ul>${taken.join('')}</ul>${ends}` : '') +
    more(block('Only checked by', uniq(out.filter(e => e.rule).map(e => e.b)).map(b => row(atCard(cur, b), `<b>${name(b.name)}</b>`, esc(within(b.slice || b.chapter))))));
}
function otherEnd(n) {                                                          // a card at the edge names the domain at the other end and leads there; a red ! on its arrow is said here too, because no walk goes on over it. Where a call could lead to several commands, the walk goes on with the one picked
  const called = n.kind === 'caller' ? n.out[0]?.b || n.in[0]?.a : n, label = (n.kind === 'processor' ? '⚙ ' : '') + called?.name, offer = now.shape.offers?.get(n), mine = n.kind === 'event' && !g.outside.has(n.lane);
  if (offer) {
    const out = offer.dir === 'out', ends = (offer.of || n).over[offer.dir], slices = what => slicesOf(ends.filter(x => callAt(x) === what).map(x => ({ slice: x.slice, what, mark: AHEAD[x.moment.status] })));
    return `<p>${out ? 'Could lead to any of these' : 'Any of these could have called'}. Pick one:</p><ul>${offer.names.map(what => `<li><button type="button" class="row" data-pick="${esc(what)}" aria-pressed="${what === offer.picked}"><b>${out ? '' : '⚙ '}${name(what)}</b><small>${esc(ends[0].region)} · ${esc(slices(what))}</small></button></li>`).join('')}</ul>`;
  }
  const ends = net.ways.flatMap(w => [['from', 'to', 'Goes to '], ['to', 'from', 'Comes from ']].filter(([side, other]) => w[side].i === cur && w[other].i >= 0 && (n.kind !== 'event' || mine || regions[w[other].i].e.names.includes(n.lane))).flatMap(([side, other, word]) =>
    w.items.filter(x => x[side].some(p => plain(p.what) === label)).map(x => ({ w, x, other, word }))));
  const rows = uniq(ends.flatMap(({ w, x, other, word }) => [...(mine ? [] : n.kind === 'event' && !x[other].length ? [row('', `<b>${name(w[other].name)}</b>`)] : x[other].map(p => row(cardAt(p, w[other].name), `${n.kind === 'event' ? '' : word}<b>${name(w[other].name)}</b>`, esc(slicesOf([p]))))),      // who takes in an event of ours, fate() says
      ...x.off.map(o => row('', `<b class="no">${o.rule}</b> ${esc(lacks(o))}`))]));
  return rows.length ? `${rows[1] && ends.some(({ x }) => x.either) ? `<p>Called by one or more of these; ${WHICH}:</p>` : ''}<ul>${rows.join('')}</ul>` : '';
}

const pages = {
  box() {
    const b = now.box;
    return b.i >= 0 ? domain(b.i, '<button type="button" data-do="open">Open timeline</button>') :
      head('', capital(b.about), b.name) + (b.third ? '' : `<p>${b.about === UNREAD ? 'Its outline can’t be read' : 'It has no outline on this board'}, so this is only what the others say about it.</p>`) + b.notes.map(n => `<div class="note problem">${esc(n.text)}</div>`).join('') + edges(b);
  },
  domain: () => domain(cur),
  who() {                                                                       // the same name in two domains is the same person: names are taken as they are
    const screen = (r, i) => { const at = r.at.filter(p => p.slice); return row(atCard(i, r.card), `<b>${name(r.what)}</b>`, esc([slicesOf(at), r.call && 'without a screen'].filter(Boolean).join(' · '))); };
    const { boxes } = now.shape;
    return head('', 'Person', now.who) + (boxes.length > 1 ? `<p>One name in ${boxes.length} domains, taken for the same person.</p>` : '') + boxes.map(({ name: domain, i }) => { const rows = screensOf(regions[i], now.who); return `<h3 class="in">${name(domain)}</h3>` + uniq(rows.map(r => r.wf)).map(wf => `<p class="flow">${esc(wf)}</p><ul>${rows.filter(r => r.wf === wf).map(r => screen(r, i)).join('')}</ul>`).join(''); }).join('');
  },
  way() { return head(now.way.kind === 'call' ? 'command' : 'event', amount(now.way), wayTitle(now.way)) + crossing(now.way); },
  land() {                                                                      // at rest, and headed as the open points once the button has asked for them
    const every = regions.map((_, i) => i), doubt = unchecked(every, missing.map(r => row('', `<strong>${name(r.region || r.file)}</strong> ${UNREAD}`)));
    return (now ? head('', 'Landscape', 'Open points') + act(count(allPoints(), 'open point'), '') : head('', '', 'Landscape')) +
      doubt + (now && !doubt ? '' : '<h3>Open points</h3>') + openBy(every, 'Counted with both domains above.') + (loose.length ? '' : `<p>Every end ${missing.length ? 'that can be checked ' : ''}matches.</p>`) +
      '<p class="aside">How the domains of this board talk to each other and to systems without an outline here, and who works in each, worked out from their outlines. An extension of Event Modeling: the timelines are the model.</p>';
  },
  card() {
    const n = now.at, els = isData(n) ? [n.name] : uniq(n.in.filter(e => e.a.kind === 'view').map(e => e.a.name));
    const mine = !isData(n) ? [] : g.specs.filter(s => n.kind === 'event' ? s.names.has(n.name) : s.query === (n.kind === 'view') && (s.names.has(n.name) || s.run?.cards.includes(n)));
    return head(looksOf(n), `${n.person === n.name ? 'Person' : LABEL[n.kind]} · ${standsIn(n)}${built[AHEAD[n.run?.status]] || ''}`, n.name, walk()) +
      more(act(n.lane === MID ? '' : esc([n.lane, n.calls && `calls ${n.calls}`].filter(Boolean).join(', '))) + (n.ghost ? '<p>Drawn as ??? because nobody knows yet what it is.</p>' : n.bare ? '<p>The code does this, but nothing in it has this name.</p>' : '') + notesOn(n).map(q => `<div class="note ${q.kind}">${wire(q.name)}</div>`).join('')) + (n.kind === 'event' ? fate(n) : otherEnd(n)) +
      more(block(isData(n) ? 'Fields' : 'Shows these fields', els.flatMap(el => [...(T.F[el]?.keys() || [])].map(f => fieldRow(el, f)))) + specRows(mine, n) + (now.beside?.sp ? '' : steps('Journey')));      // beside a spec's story, that story isn't its journey
  },
  spec() {
    const s = now.sp, n = now.at, items = now.shape.items, { part, x } = items[now.i] || {};
    const told = x ? `<div class="told"><i class="dot ${looksOf(n)}"></i>${capital(part)} <b>${name(n.name)}</b><small>${(x.fields || []).map(esc).join(', ')}</small>${s.then.length || now.i < items.length - 1 ? '' : `<small${s.refused ? ' class="no"' : ''}>Then ${outcome(s)}</small>`}</div>` : '';
    return head(s.query ? 'view' : 'command', 'Spec · ' + s.slice, s.title, walk()) + told + more(act('') + gwt(s, items, now.i));
  },
  field() {
    const { el, field, shape } = now;
    const hop = (x, arrow) => {
      const i = shape.steps.findIndex(n => n === x.actor || n.name === x.el), deep = ` style="padding-inline-start:${6 + x.depth * 14}px"`;
      const own = x.gap ? `<span class="no">✕ No source</span><small>${esc(x.gap)}</small>` :
        x.starts ? 'Starts here<small>No command and no earlier event in the specs carries it. Fine for an id or a time the system makes; otherwise something is missing.</small>' :
        x.worked ? `Worked out, not copied<small>from ${esc(x.worked.join(', '))}</small>` : x.out ? `${arrow} ${esc(x.out)}` : x.actor ? `${arrow} <b>${name(x.actor.name)}</b><small>entered or sent there</small>` :
        `${arrow} <b>${name(x.el)}</b><small>${x.screen ? 'shows it' : x.field ? `${esc(x.field)}: ${esc(T.usual(x.el, x.field))}${x.part ? ' (part of it)' : ''}` : 'the event itself says so'}</small>`;
      return i < 0 ? `<li class="row"${deep}>${own}</li>` : `<li><button type="button" class="row${i === now.i ? ' now' : ''}" data-step="${i}"${deep}>${own}</button></li>`;
    };
    return head(looksOf(shape.start), 'Field of ' + el, field) + more(`<p>Example: ${esc(T.usual(el, field))}</p><h3>Comes from</h3><ul>${shape.back.map(x => hop(x, '←')).join('') || '<li class="row">Not traced yet</li>'}</ul>` +
      `<h3>Goes to</h3><ul>${shape.on.map(x => hop(x, '→')).join('') || '<li class="row">Nothing in the specs uses it</li>'}</ul>`);
  },
  slice() {                                                                     // what is open on it, what it needs and who uses it, as model.py tells agents; then its specs, and its cards
    const r = regions[cur], own = openIn(cur).filter(o => o.slices.includes(now.slice)), specs = g.specs.filter(s => s.slice === now.slice), { needs: need, takes, used, gives } = needs(r, regions.map(r => r.e), now.slice), empty = !now.shape.steps.length, kept = g.cards.filter(q => q.within === now.slice && !OPEN[q.kind]);      // kept: a smell that somebody accepted
    const fields = what => { const all = [...(T.F[what]?.keys() || [])]; return all.length ? ', with ' + esc(all.join(', ')) : ''; };
    const takesIn = ({ what, from }) => { const ways = net.ways.find(w => w.kind === 'event' && w.to.i === cur && (w.from.name === from || regions[w.from.i]?.e.names.includes(from))), item = ways?.items.find(x => plain(x.what) === what), p = item?.from[0], box = ways?.from; return row(p && cardAt(p, box.name), `<b>${name(what)}</b>`, `from ${name(from)}${p ? ', ' + esc(within(p.slice || p.wf, regions[box.i])) : box?.i < 0 ? `, ${esc(box.about)}` : ', which doesn’t record it'}${fields(what)}`); };
    const goes = ({ what, to, calls }) => {                                       // in a sentence, because the cards stand further down
      const other = calls || to.caller, home = homes(regions.map(r => r.e)).get(other), away = home && home !== r.e, who = `<b>${name(other || '')}</b>${home || byHand(m, to) ? '' : ', another system'}`;
      return `<b>${name(what)}</b> ` + (calls ? `calls ${who}${away ? ', where nothing takes it' : ''}` : other ? `is read ${away ? 'directly ' : ''}by ${who}` : `is read ${to.role ? `by <b>${name(to.role)}</b>, ` : ''}on the screen <b>${name(to.screen || '??? ' + to.placeholder)}</b>`);
    };
    return head('', 'Slice' + (now.status ? ' · ' + now.status : ''), now.slice, walk()) + more(act([own.length && count(own.length, 'open point'), specs.length ? count(specs.length, 'spec') : 'no specs yet'].filter(Boolean).join(', ')) +
      (own.length ? '<h3>Open</h3>' + own.map(noteBox).join('') : '') + (kept.length ? '<h3>Accepted</h3>' + kept.map(q => `<div class="note ${q.kind}">${wire(q.name)}</div>`).join('') : '') +
      (empty ? '' : `<h3>Needs, from other slices</h3>` + (need.length + takes.length ? `<ul>${need.map(({ what, from, list }) => row(atCard(cur, cardIn(list ? 'view' : 'event', what, from[0])), `<b>${name(what)}</b>`, `${from.length ? 'from ' + esc(within(from)) : 'nothing stores it'}${fields(what)}`)).join('')}${takes.map(takesIn).join('')}</ul>` : '<p>Nothing.</p>') +
        '<h3>Used by</h3>' + (used.length + gives.length ? used.map(x => { const rows = x.to ? across(x) : x.by.map(by => reader(x.what, by)); return `<p class="flow"><b>${name(x.what)}</b> is ${x.said}${x.unsure && rows[1] ? `, ${x.said.startsWith('taken') ? 'with' : 'by'} ${someOf(x.said)}these; ${WHICH}` : ''}</p><ul>${rows.join('')}</ul>`; }).join('') + uniq(gives.map(goes)).map(x => `<p class="flow">${x}</p>`).join('') : '<p>Nothing on this board uses it.</p>')) +
      `<h3>Specs</h3>` + (specs.map(s => `<button type="button" class="row spec-title" data-at="${cur}|spec|${s.i}">${esc(s.title)}</button>${gwt(s)}`).join('') || '<p>No specs yet.</p>') + (empty ? '<h3>Cards</h3><p>No cards yet.</p>' : steps('Cards')));
  },
  chapter() {
    const c = now.chapter, own = uniq(g.slices.filter(s => s.chapter === c.name).map(s => s.name));
    return head('', 'Workflow', c.name, walk()) + more([c.purpose, ...(c.summary || '').split('\n')].filter(Boolean).map(l => `<p>${esc(l)}</p>`).join('') +
      block('Slices', own.map(s => row(`${cur}|slice|${g.slices.findIndex(x => x.name === s && x.chapter === c.name)}`, `<b>${esc(s)}</b>`, esc(g.slices.find(x => x.name === s && x.status)?.status)))) + (c.status ? `<p class="aside">${esc(howFar(c.status))}</p>` : ''));
  },
  points() {                                                                    // only what is open, and each with its slice. What a domain does and what crosses its edge is on its own page
    const r = regions[cur], late = unbuiltRows(cur), n = points(cur), of = now.shape?.across;      // of: beside a picture, those of all its domains
    if (of) return head('', count(of.length, 'domain'), 'Open points') + act(count(pointsOf(of), 'open point'), '') + unchecked(of) + openBy(of, 'Counted above with each domain that has it.');
    return head('', m.region, 'Open points') + act([count(n, 'open point'), late.length && `${count(late.length, 'slice')} not built yet`].filter(Boolean).join(', '), '') +
      (r.unsaved ? '<div class="note problem">! Unchecked: changed without the save that checks it. Something may be missing, or lead nowhere in ways this page can’t see.</div>' : '') +
      SORTS.map(kind => block(kind, openRows(cur, kind))).join('') + block('Not built yet', late) +
      block('More', [row(`${cur}|domain|`, `<b>${name(m.region)}</b>`, 'what it does, what crosses its edge, and its last changes')]);
  },
};

/* ---------- 10. The Contents ----------
   The board as a list, in a column beside it: the workflows with their slices, every journey by who starts it, the specs by slice. A row leads to its place, on whichever domain's timeline that is.
   The fourth tab lists what one can do on the board (section 13). */
const TABS = { workflows: 'Workflows', journeys: 'Journeys', specs: 'Specs', try: 'Try it' };
let list, tab, kept, wanted, inPart = null;                                     // kept: the tab that the next visit opens on. That is never *Try it*, which doesn't come up by itself. wanted: whether it stands beside the board on a wide window; on a narrow one it lies over the panel or the board, until something is picked
const folds = new Map();                                                        // domain → whether its part is open, once that was said
const wide = () => innerWidth >= 1280, starts = i => regions[i].starts ??= journeysOf(regions[i].g);
const entry = (at, text, { status, small, refused, lead } = {}) => `<button type="button" class="row${lead ? ' lead' : ''}" data-at="${at}">${status ? `<i class="st${ICON[status] ? ' ' + ICON[status] : ''}" role="img" aria-label="${status}" title="${status}"></i>` : ''}<span>${name(text)}${small ? `<small>${esc(small)}</small>` : ''}${refused ? ' <em class="no">refused</em>' : ''}</span></button>`;
const under = (lead, rows) => `<li>${lead}${rows.length ? `<ul>${rows.map(r => `<li>${r}</li>`).join('')}</ul>` : ''}</li>`;
function tale({ start, first }, g) {                                            // where a journey goes: the other domains it runs through, and the screens it ends on
  const { legs, steps } = journey(g, first), others = uniq(legs.map(l => l.steps[0].region)).filter(r => r !== start.region), seen = uniq(steps.filter(n => n.kind === 'screen' && !n.calls && n !== start).map(n => n.name)), last = steps.at(-1);
  const some = names => names.slice(0, 3).join(', ') + (names.length > 3 ? ` and ${names.length - 3} more` : '');
  return [others.length ? 'through ' + some(others) : '', seen.length ? 'ends on ' + some(seen) : last !== first ? 'ends with ' + last.name : ''].filter(Boolean).join('; ');
}
const parts = {                                                                 // what each list says of one domain
  workflows: ({ g }, i) => g.chapters.map((c, k) => under(entry(`${i}|chapter|${k}`, c.name, { lead: true }), g.slices.flatMap((s, at) => s.chapter === c.name && g.slices.findIndex(o => o.name === s.name && o.chapter === c.name) === at ? [entry(`${i}|slice|${at}`, s.name, s)] : []))),
  journeys: ({ g }, i) => uniq(starts(i).map(j => j.who)).map(who => under(`<p class="lead">${who === MID ? 'Nobody named yet' : esc(who)}${g.outside.has(who) && !starts(i).some(j => j.who === who && (j.start.kind === 'screen' || j.start.person)) ? ' (outside)' : ''}</p>`, starts(i).flatMap((j, k) => j.who === who ? [entry(`${i}|journey|${k}`, j.name, { small: tale(j, g) })] : []))),
  specs: ({ g }, i) => g.slices.flatMap((run, k) => { const own = g.specs.filter(s => s.run === run); return own.length ? [under(entry(`${i}|slice|${k}`, run.name, { lead: true }), own.map(s => entry(`${i}|spec|${s.i}`, s.title, s)))] : []; }),
};
const NONE = { workflows: 'no workflows yet', journeys: 'no journey starts here', specs: 'no specs yet' };
function drawList() {                                                           // a long list says only the workflows of each domain, and nothing of its journeys or specs, until that domain is entered or unfolded
  list.querySelectorAll('[data-tab]').forEach(b => b.setAttribute('aria-pressed', b.dataset.tab === tab));
  if (tab === 'try') return drawTry();
  const all = regions.map((r, i) => parts[tab](r, i).join('')), few = all.join('').split('data-at=').length <= 60;
  list.lastChild.innerHTML = all.map((rows, i) => {
    const full = folds.get(i) ?? (few || i === cur), title = name(regions[i].m.region);
    if (!land) return rows ? `<ul>${rows}</ul>` : `<p>${capital(NONE[tab])}.</p>`;
    return rows ? `<details data-part="${i}"${full || tab === 'workflows' && !folds.has(i) ? ' open' : ''}${full ? '' : ' class="brief"'}><summary>${title}</summary><ul>${rows}</ul></details>` : `<p class="empty" data-part="${i}"><b>${title}</b> ${NONE[tab]}</p>`;
  }).join('');
  mark(true);
}
function unfold(part, open) { folds.set(+part.dataset.part, open); part.classList.remove('brief'); }
function rowsOf(v) {                                                            // the rows that stand for what is shown: its workflow, slice or spec; or every journey that runs through that card
  if (cur < 0 || !v) return [];
  if (tab === 'journeys') return v.page === 'card' ? regions.flatMap((_, i) => starts(i).flatMap((j, k) => v.shape.steps.includes(j.start) && v.shape.steps.includes(j.first) ? [`${i}|journey|${k}`] : [])) : [];
  if (tab === 'specs' && v.sp) return [`${cur}|spec|${v.sp.i}`];
  if (v.page === 'chapter') return [`${cur}|chapter|${g.chapters.indexOf(v.chapter)}`];
  const run = v.page === 'slice' ? v.run : v.sp?.run || g.slices.find(s => s.cards.includes(v.at));
  return [run ? `${cur}|slice|${g.slices.findIndex(s => s.name === run.name && s.chapter === run.chapter)}` : `${cur}|chapter|${g.chapters.findIndex(c => c.name === v.at?.chapter)}`];
}
function mark(fresh) {                                                          // the list follows the board, and on the Landscape the box that is picked. A domain's part unfolds when its timeline is entered, and is left alone after that
  if (tab === 'try') return markTry();
  const i = cur < 0 ? now?.box?.i ?? -1 : cur, part = list.querySelector(`[data-part="${i}"]`), came = i !== inPart, on = rowsOf(now).map(at => list.querySelector(`[data-at="${at}"]`)).filter(Boolean);
  list.querySelectorAll('[aria-current]').forEach(b => b.removeAttribute('aria-current'));
  (cur < 0 && part ? [part.querySelector('summary') || part] : on).forEach(b => b.setAttribute('aria-current', 'true'));
  inPart = i;
  if (came && part && cur >= 0) { unfold(part, true); part.open = true; }
  const to = on.find(b => b.offsetHeight && !b.closest('details:not([open])')) || (came || fresh) && part, box = list.lastChild; if (!to || list.hidden) return;
  const r = to.getBoundingClientRect(), p = box.getBoundingClientRect();
  if (to === part ? r.top > p.top + p.height / 2 || r.bottom < p.top : r.top < p.top + 40 || r.bottom > p.bottom) box.scrollTop += r.top - p.top - (to === part ? 0 : 60);
}
function showList(open) {
  still(() => { list.hidden = !open; $('#toc').setAttribute('aria-expanded', open); });
  if (open) mark(true);
  if (tab === 'try') atRest();
}

/* ---------- 11. The search ----------
   Over everything that has a name on the board, in every domain, as `model.py find` looks for it: domains, people, workflows, slices, cards, scenarios, fields and notes; and what a card or a scenario says beside its name. */
let index;
function everything() {                                                         // { at, what, text, where, dot, was, also }: was, the names it had before; also, what else can be found of it
  const all = [], add = (at, what, text, where, own = {}) => at && all.push({ at, what, text, where: where.filter(Boolean).join(' · '), was: [], also: [], ...own }), people = new Map();
  regions.forEach((r, i) => {
    const { m, g, T } = r, home = land && m.region, was = n => ({ was: formerly(m, n) }), once = new Set(), fields = new Map();
    if (land) add(`-1|box|${m.region}`, 'Domain', m.region, [], was(m.region));
    for (const who of r.e.people.keys()) people.set(who, [...(people.get(who) || []), [i, m.region, g.cards.find(n => n.lane === who || n.person === who)]]);
    g.chapters.forEach((c, k) => add(`${i}|chapter|${k}`, 'Workflow', c.name, [home], { ...was(c.name), also: [c.purpose, ...(c.summary || '').split('\n')].filter(Boolean) }));
    for (const [n, { k, chapter }] of slicesIn(r)) add(`${i}|slice|${k}`, 'Slice', n, [home, chapter], was(n));
    for (const n of g.cards) if (n.lane !== NOTES) {
      const key = [n.kind, n.name, isData(n) || n.lane].join('\n'), also = [...(n.lines || []), ...(n.actions || [])];      // two people can have a page of one name
      if (!once.has(key)) add(atCard(i, n), LABEL[n.kind] + (n.ghost ? `, ${UNKNOWN}` : n.bare ? `, ${BARE}` : ''), n.name, [home, n.slice || n.chapter], { dot: looksOf(n), ...was(n.name), also, away: n.kind === 'event' && g.outside.has(n.lane) });
      else all.find(o => o.key === key)?.also.push(...also);
      once.add(key); all.at(-1).key ??= key;
    }
    for (const s of g.specs) add(`${i}|spec|${s.i}`, 'Spec', s.title, [home, s.slice], { ...was(s.title), also: s.refused ? ['refused: ' + s.refused] : [] });
    for (const el in T.F) for (const f of T.F[el].keys()) fields.set(f, [...(fields.get(f) || []), el]);
    for (const [f, els] of fields) { const [el] = els.filter(n => g.find(n)), told = g.specs.find(s => s.names.has(els[0])); add(el ? atField(i, el, f) : told && `${i}|spec|${told.i}`, 'Field', f, [home, (el || els[0]) + (els.length > 1 ? ` and ${els.length - 1} more` : '')]); }
    for (const o of openIn(i)) if (o.note) add(o.at || `${i}|points|`, { Problems: 'Problem', Questions: 'Question', Assumptions: 'Assumption' }[o.kind], o.text, [home, o.slices[0]]);
  });
  for (const [who, at] of people) add(land ? `-1|who|${who}` : atCard(at[0][0], at[0][2]), 'Person', who, land ? [at.map(a => a[1]).join(', ')] : []);
  for (const b of net.boxes) if (b.i < 0) add(land ? `-1|box|${b.name}` : atCard(0, regions[0].g.cards.find(n => [n.lane, n.name, n.calls].includes(b.name))), capital(b.about), b.name, []);
  return all;
}
const MOST = 40, ORDER = ['Domain', 'Workflow', 'Slice', 'Event', 'Command', 'View'];      // so many hits are listed, as many as model.py lists
function found(text) {                                                          // every word has to be in it, in any order: "order prepared" finds OrderPreparedEvent too. The nearest name first, then those of the domain that is open
  const q = text.trim().toLowerCase(), words = q.split(/\s+/), near = t => { t = t.toLowerCase(); return t === q ? 0 : t.startsWith(q) ? 1 : t.includes(q) ? 2 : words.every(w => t.includes(w)) ? 3 : 99; };
  const best = list => list.map(t => [near(t), t]).filter(([d]) => d < 99).sort((a, b) => a[0] - b[0])[0] || [99], kind = o => (ORDER.indexOf(o.what) + 1 || 9);
  return !q ? [] : (index ??= everything()).map(o => { const own = near(o.text), [w, was] = best(o.was), [a, also] = best(o.also); return { ...o, off: own < 99 ? own : w < 99 ? 10 + w : a < 99 ? 20 + a : 99, was: own === 99 && w < 99 && was, also: own === 99 && w === 99 && also }; })
    .filter(o => o.off < 99).sort((a, b) => a.off - b.off || (parseInt(b.at) === cur) - (parseInt(a.at) === cur) || kind(a) - kind(b) || !!a.away - !!b.away);
}

/* ---------- 12. What people do ---------- */
let shut = false;                                                               // closed by hand: it stays closed until the points button or a click on something opens it
const quiet = () => shut || tab === 'try' && !list.hidden && wide() && innerWidth < 1730;      // whether the panel waits until something is picked: it was closed by hand; or it shares its column with *Try it*, which has all of it until then
const rest = () => innerWidth > 820 && !quiet() ? pages[cur < 0 ? 'land' : 'domain']() : '';      // while nothing is pointed at
const atRest = () => { if (!now && !held) still(() => { panel.innerHTML = rest(); }); };      // the window, or what stands beside the panel, has changed
function show(next, how = {}) {                                                 // next: one of the views below, a page of the panel that lights nothing, or null. how: the way back, and what reveal() asks
  const last = now?.at, keep = keepFocus();
  settle(); seat = held = null; notice();
  if (mapped && (next?.at || next?.sp)) leaveMap();
  past = how.back || [];
  stand(next);
  still(() => { panel.classList.remove('wait'); panel.innerHTML = now ? pages[now.page]() : rest(); });
  if (entered) scroll.scrollLeft = 0;
  entered = false; panel.scrollTop = 0;
  if (!redraw(last, how)) {
    light(now?.shape, true);
    if (now?.at || now?.sp) requestAnimationFrame(() => reveal(now?.at || now?.sp, how));      // a spec of a slice that has no cards yet: to the spec itself
  }
  keep(); remember(); mark(); pressed(); tell();
}
function keepFocus() {                                                          // for when the board is drawn anew or its slice map goes: what the keyboard's focus was on has it again afterwards, or else the card one is at
  const e = document.activeElement, on = $('#size').contains(e), named = on && cur >= 0 && e.closest('[data-slice],[data-chapter]'), was = named && (named.dataset.slice ? sliceAt(named).s : chapterAt(named).c), card = on && cur >= 0 && (e.dataset.cards ? chipCards(e)[0] : [...d.cards, ...d.specs].find(n => n.dom === e));
  const again = () => { const o = d.slices.find(o => o.s === was), c = d.chapters.find(o => o.c === was); return o ? ruler.querySelector(`[data-slice="${o.key}"]`) : c && ruler.querySelector(`[data-chapter="${c.key}"]`); };
  return () => { if (on && !e.offsetWidth) (card?.dom || cur >= 0 && was && again() || now?.at?.dom || scroll).focus({ preventScroll: true }); };
}
/* Where the keyboard goes when what it was on is gone: to the card one is at, or else to the first one in view. */
function firstShown() {
  const all = [...$('#size').querySelectorAll(cur < 0 ? '.box>button' : mapped ? '.chip' : '.card')].filter(e => e.offsetWidth), s = scroll.getBoundingClientRect(), r = e => e.getBoundingClientRect();
  const seen = all.filter(e => r(e).left >= s.left - 1 && r(e).right <= s.right + 1 && r(e).top >= s.top - 1 && r(e).bottom <= s.bottom + 1).sort((a, b) => r(a).left - r(b).left || r(a).top - r(b).top);
  return seen[0] || all[0] || scroll;
}
const onBoard = () => (cur < 0 ? now?.at?.dom?.querySelector('button') : mapped ? $('#map .cur') : now?.sp?.dom || now?.at?.dom) || firstShown();
const focusOn = el => el.focus({ preventScroll: true }), gone = () => !document.activeElement || document.activeElement === document.body || !document.activeElement.offsetWidth;
const into = () => { const title = panel.querySelector('h2'); if (title) focusOn(title); return !!title; };      // from the keyboard into the panel, to its title: from there the keys scroll it, and Tab goes on to what stands under it
const ABOUT = { card: 'at', spec: 'sp', slice: 'run', chapter: 'chapter', box: 'box', who: 'who', way: 'way' }, already = v => !!now && !mapped && v.page === now.page && v[ABOUT[v.page]] === now[ABOUT[v.page]];      // whether the panel shows this already
function refocus(d, was) {                                                      // after a button of the panel that was pressed from the keyboard, and isn't there any more: the same one anew, or the card, or for the open points their button. was: what the panel showed
  const same = d.do === 'next' || d.do === 'prev' || d.do === 'fold' ? `[data-do="${d.do}"]:not(:disabled)` : d.step ? `[data-step="${d.step}"]` : d.pick ? `[data-pick="${CSS.escape(d.pick)}"]` : null;
  const at = was?.at?.dom, back = ['land', 'points'].includes(was?.page) ? $('#points') : at?.isConnected && (at.matches('button') ? at : at.querySelector('button'));
  focusOn(same && panel.querySelector(same) || d.do === 'close' && back || onBoard());
}
function tell() {                                                               // for a screen reader: the card one is at, what it is, and the step
  const n = now?.page === 'card' && now.at, all = now?.shape?.steps.length;
  $('#said').textContent = n ? `${LABEL[n.kind] || n.kind}: ${plain(n.name)}${all > 1 && !offWalk() ? `, step ${now.i + 1} of ${all}` : ''}` : now?.sp ? `Spec: ${now.sp.title}` : '';
}
const listing = () => now?.page === 'points' && !!now.beside;                    // whether the panel lists what is open in a picture's domains, beside the walk
const listOpen = () => { panel.classList.remove('peek'); aside({ page: 'points', shape: alone, i: now.i, at: now.at, beside: now.beside || { ...now, past } }); };
const close = () => { if (listing()) return goBack(); if (!now?.shape && !held) shut = true; show(null); };       // closing a card goes back to what stands there at rest; closing that, or the open points, leaves the panel shut. Beside a picture they lead back to the walk
function pressed() {                                                            // what the buttons say: whether the open points were asked for, and are what the panel shows; whether Focus is on, and whether there is something that it could draw
  $('#points').setAttribute('aria-expanded', !!panel.innerHTML && !held && ['land', 'points'].includes(now?.page));
  $('#alone').setAttribute('aria-pressed', !!alone); $('#alone').disabled = !drawable(now || held);
}
/* Focus. A switch that draws only what is picked, and then whatever is picked next, until it is switched off or nothing is picked any more. It is never on by itself. */
let solo = false, before = null;                                                // solo: whether it is on. before: how the whole timeline stood, and whose that was
function framed(v) {                                                            // a journey through several domains, as it is shown: in Focus as one picture, and else as the walk from timeline to timeline. Whoever is at a second card of an event is at that event then
  const walk = v?.shape?.walk || v?.shape; if (!walk?.legs) return v;
  const shape = solo && through(walk).length > 1 ? walk.one ??= picture(walk, regions) : walk; if (shape === v.shape) return v;
  const at = shape.as ? shape.as(v.at)[0] : v.at, i = shape.steps.indexOf(at), beside = v.beside && framed(v.beside);
  return { ...v, shape, at, i: i < 0 && beside ? beside.i : Math.max(0, i), ...(beside && { beside }) };
}
const stand = v => { now = framed(v); if (now?.shape?.across) live(indexOf(now.at)); };      // that is where one is from now on. In a picture of several domains the panel, the address and the Contents speak of the domain of the card one is at
const drawable = v => cur >= 0 && !!v?.shape?.lit && (!!v.shape.own || !!v.shape.sheets?.some(s => s.run) || [...v.shape.lit].some(([n, kind]) => kind === 'core' && n.region === m.region));
function redraw(last = now?.at, how) {                                          // draws what there is to draw by now, if that is something else than before: alone, from its start; or everything again, as it stood, with the card in view that one was at
  const next = solo && drawable(now) ? now.shape : null, was = alone; solo = !!next;
  if (next === was) return false;
  if (next && !was) before = { of: d.of, x: scroll.scrollLeft, y: scroll.scrollTop, zoom, ...mapped, fitted, near, marked: $('#size').matches('.marked') };
  if (mapped) foldMap();
  if (!next && before?.of !== cur) before = null;                               // the journey has led into another domain: its timeline comes up, from the start
  if (!next) { [zoom, fitted] = before && near === before.near ? [before.zoom, before.fitted] : [near, false]; $('#size').classList.toggle('marked', !!before?.marked); }      // a zoom set by hand stays; what Fit picked was for what Focus drew
  alone = next; entitle(); draw(); light(now?.shape);
  if (!next) { const k = before ? zoom / before.zoom : 0; scroll.scrollTo(k && before.x * k, k && before.y * k); before = null; }
  reveal(now?.at || now?.sp || last, next ? { link: true, lead: false, jump: true } : { ...how, jump: true });
  return true;
}
function turnAlone(on) {                                                        // by the button; Esc and *Show all* switch it off
  const keep = keepFocus(); settle(); take(); if (listing()) goBack();
  solo = on; if (!on) for (const p of past) p.solo = false;                     // somebody has said so, and it stays so on the way back
  const was = now; stand(now);
  if (seat !== null) { panel.innerHTML = pages[now.page](); panel.scrollTop = seat; seat = null; }      // it was saying what one points at, and that may be gone
  else if (now !== was) retell();                                               // a picture of several domains has other steps than the walk
  redraw(); keep(); if (now !== was) { remember(); mark(); tell(); } pressed();
}
/* In Focus a card that is drawn leads to its step, and what is drawn stays. One that is no step shows its page beside the walk, which goes on from where it was. */
function stopAt(n) {                                                            // the card that a click on this one leads to, or a row that names it; none when it isn't drawn
  if (!alone || !n || n.of) return;
  const as = x => alone.across ? alone.as(x)[0] : x, c = n.about || n, at = as(c), drawn = alone.lit.get(at) === 'core'; if (at === c || n.about) return drawn ? at : undefined;      // in a picture of several domains a second card of an event is that event
  if (alone.walk.lit.get(c) !== 'core') return;                                 // the event is drawn, but not what follows from it in the domain that this row is about
  return at !== now.at ? at : c.out.filter(e => !e.rule).map(e => as(e.b)).find(b => alone.lit.has(b)) || at;      // from the event itself, the row of a domain that takes it in leads to what reads it there
}
function describe(at) { const i = alone.steps.indexOf(at), beside = now.beside || { ...now, past }; return { page: 'card', shape: alone, i: i < 0 ? beside.i : i, at, beside }; }
function goAlong(c, back) {
  const i = alone.steps.indexOf(c), keep = keepFocus();
  settle(); seat = null;
  if (mapped) leaveMap();
  if (i >= 0) { const { past: way = past, ...walk } = now.beside || now; [now, past] = [{ ...walk }, back || way]; step(i); } else { aside(describe(c), back); reveal(c); }
  keep();
}
function aside(next, back) {                                                    // a page beside the walk
  past = back || (now.beside ? past : [...past, spot()]); stand(next);
  panel.innerHTML = pages[now.page](); panel.scrollTop = 0;
  light(now.shape); remember(); mark(); pressed();
}
const spot = b => ({ i: cur, was: now, solo: !!alone?.across, top: panel.scrollTop, row: [...panel.querySelectorAll('button')].indexOf(b) }), onward = b => ({ back: [...past, spot(b)] });      // where one was: which board, what was shown, how far down the panel, and the row that was pressed; solo: that it was a picture of several domains, which Back brings up again
function goBack() {
  const { i, was, top, row, solo: on } = past.at(-1), back = past.slice(0, -1); if (on) solo = true;
  if (i !== cur && !(alone && framed(was)?.shape === alone)) i < 0 ? enterLand() : openRegion(i);
  show(was, { back });
  panel.scrollTop = top; const b = panel.querySelectorAll('button')[row]; b?.classList.add('now'); b?.focus({ preventScroll: true });      // so that whoever goes through a list finds the place again
}
function leadsTo(kind, k) {                                                     // what a row stands for, once its domain's timeline is up, or the Landscape
  if (kind === 'journey') return views.journey(starts(cur)[k]);
  if (kind === 'card') return views.card(g.cards.find(n => n.id === k));
  if (kind === 'field') return views.field(...JSON.parse(k));
  if (kind === 'box') return views.box(land.boxes.find(b => b.name === k));
  if (kind === 'who') return views.who(k, land.boxes.find(b => b.people.some(p => p.who === k)));
  return views[kind]?.(g[{ chapter: 'chapters', slice: 'slices', spec: 'specs' }[kind]][k]) || { page: kind };      // the open points, or what a domain does
}
const parted = at => at?.match(/^(-?\d+)\|(\w+)\|(.*)$/s) || [];                  // "2|card|event-order-placed"
function goTo(at, how) {                                                        // where a row of the Contents or the panel leads, or a hit of the search: on whichever domain's timeline that is
  const [, i, kind, k] = parted(at), to = alone && kind === 'card' && stopAt(regions[i].g.cards.find(n => n.id === k));
  if (to) return goAlong(to, how?.back || []);
  if (+i !== cur) +i < 0 ? enterLand() : openRegion(+i);
  if (['land', 'points', 'domain'].includes(kind)) { shut = false; if (cur >= 0) panel.classList.remove('peek'); }
  show(leadsTo(kind, k), how);
}
const view = (page, shape, i, more) => ({ page, shape, i, at: shape.steps[i], ...more });
const heading = q => ({ get box() { return { ...boxOf(ruler.querySelector(q)), y: 0, h: 0 }; } });      // where to go for a slice or a workflow without cards: to its name, at the board's top edge
const called = (what, title, more = '') => `${what}<b>“${name(title)}”</b>${more}`;      // how the line over the board names what Focus draws
const views = {                                                                 // what the board and the panel show for each thing one can point at
  box: b => { const [ways, reads] = [land.ways, land.reads].map(all => all.filter(w => w.from === b || w.to === b)); return { page: 'box', box: b, at: b, shape: { ways, boxes: uniq([b, ...[...ways, ...reads].flatMap(w => [w.from, w.to])]), steps: [] } }; },
  who: (who, b) => ({ page: 'who', who, at: b, shape: { ways: [], boxes: land.boxes.filter(o => o.people.some(p => p.who === who)), who, steps: [] } }),
  way: w => ({ page: 'way', way: w, at: w.from, shape: { ways: [w], boxes: [w.from, w.to], steps: [] } }),
  card: n => { if (n.of) return views.slice(n.of); const c = n.about || n, shape = { ...journey(g, c), called: called('the journey of ', c.name) }; return view('card', shape, shape.enters.get(c)); },
  spec: s => view('spec', { ...story(g, T, s), called: called('the spec ', s.title) }, 0, { sp: s, id: s.id }),
  field: (el, field) => { const shape = { ...fieldPath(g, T, el, field, (now || held)?.at), called: called('the field ', field, ` of ${name(el)}`) }; return view('field', shape, shape.steps.indexOf(shape.start), { el, field }); },
  slice: s => {
    const shape = { ...together(g.cards.filter(n => n.slice === s.name)), called: called('the slice ', s.name), own: s, sheets: g.specs.filter(x => x.run?.name === s.name) }, empty = !shape.steps.length;
    for (const n of g.cards) if (n.of === s) shape.lit.set(n, 'core');
    return view('slice', shape, Math.max(0, shape.steps.findIndex(n => s.cards.includes(n))), { slice: s.name, status: s.status, run: s, id: s.id, ...(empty && { at: heading(`[data-slice="${g.slices.indexOf(s)}"]`) }) });
  },
  journey: ({ start, first, name: n }) => { const shape = { ...journey(g, first), called: called('', n) }; return view('card', shape, shape.steps.indexOf(start)); },
  chapter: c => { const shape = { ...together(g.cards.filter(n => n.chapter === c.name && n.lane !== NOTES)), called: called('the workflow ', c.name), own: c, sheets: g.specs.filter(x => x.run?.chapter === c.name) }; return view('chapter', shape, 0, { chapter: c, id: c.id, ...(!shape.steps.length && { at: heading(`[data-chapter="${g.chapters.indexOf(c)}"]`) }) }); },
};
function step(i) {
  if (!now?.shape?.steps[i]) return;
  const had = $('#size').contains(document.activeElement), title = document.activeElement?.matches('#panel h2');
  if (now.beside) { const { past: way, ...walk } = now.beside; [now, past] = [walk, way]; }      // back into the walk
  if (now.page === 'slice' || now.page === 'chapter') { past = [...past, spot(document.activeElement)]; now = { ...now, page: 'card', id: undefined }; }
  now.i = i; now.at = now.shape.steps[i]; notice();
  const away = !alone && now.at.region !== m.region, kept = [now, past];
  if (away) { openRegion(indexOf(now.at)); [now, past] = kept; entered = false; }      // the walk goes on in another domain: that timeline comes up, and the walk stays
  stand(now); retell();
  light(now.shape); reveal(now.at, { jump: away }); remember(); mark(); pressed(); tell();
  if (title) into(); else if (had && gone() && now.at.dom) focusOn(now.at.dom);      // it was on the panel's title; or on a card, and another domain's timeline has come up
}
function retell() {                                                             // the panel says the step one is at by now
  const seen = () => { const r = panel.querySelector('.now')?.getBoundingClientRect(), p = panel.getBoundingClientRect(), top = Math.max(p.top, panel.querySelector('.head').getBoundingClientRect().bottom); return r && { top: r.top - top, bottom: r.bottom - p.bottom }; };      // how far the step in the list is from the edges between which one can see it
  const was = seen(), y = panel.scrollTop, list = () => panel.querySelector('.steps,.gwt')?.getBoundingClientRect().top || 0, at = list();
  panel.innerHTML = pages[now.page](); panel.scrollTop = 0;
  now.reading = !!was && was.top > -40 && was.bottom < 40 && (y > 0 || !!now.reading);      // scrolled down to the list, or there already and this card has room for all
  if (now.reading) {                                                            // whoever reads the list goes on reading it: it stays where it is, and moves only for a step that isn't in view. Anyone else gets the answer, at the top
    panel.scrollTop = y; panel.scrollTop += list() - at;
    const r = seen(); if (r) panel.scrollTop += r.bottom > 0 ? r.bottom + 14 : r.top < 0 ? r.top - 14 : 0;
  }
}
function pick(what) {                                                           // the same walk, now through the command that was picked for a call, or back through the ⚙; and the step into it
  const { start, picks, offers, called } = now.shape, { dir, of = now.at } = offers.get(now.at), into = of.over[dir].find(n => callAt(n) === what);
  const shape = { ...journey(homeOf(start).g, start, new Map([...picks, [of, what]])), called };
  if (!alone) { now.shape = shape; return step(shape.enters.get(into)); }
  stand({ ...now, shape, at: into.kind === 'caller' ? into.out[0].b : into });      // in Focus it is drawn anew, as one picture: there the ⚙ leads to the command itself
  retell(); redraw(); remember(); mark(); pressed(); tell();
}
/* Pointing at something lights it at once. The panel follows once the pointer has come to rest, because on the way to the panel it crosses other cards.
   While nothing is picked, the panel goes on saying it when the pointer moves on (held), so that one can get to the buttons in there; whoever presses one has picked it. When something is picked, that comes back. So it does in Focus, where
   something always is, and pointing lights nothing. */
const PAUSE = 180;
let lit, said = 0, aim, seat = null, held = null;                                 // aim: what one points at. seat: how far down the panel was scrolled at what is picked, while it says something else
const settle = () => { clearTimeout(lit); clearTimeout(said); said = 0; };
function peek(next) {                                                           // at something on the board, or at nothing there
  settle(); aim = next;
  if (!alone) lit = setTimeout(() => light((next || now)?.shape), next ? 40 : 90);
  if (next ? now || !quiet() : seat !== null) linger(next ? PAUSE : 140);
}
function linger(ms) {
  clearTimeout(said);
  said = setTimeout(() => {
    const next = aim, kept = [now, past]; said = 0;
    if (next && now) seat ??= panel.scrollTop; else if (next) held = next;
    if (next) [now, past] = [next, []];
    still(() => { panel.innerHTML = visit(indexOf(now.at?.region ? now.at : now.sp), pages[now.page]); });      // in a picture of several domains one can point into another one
    [now, past] = kept; panel.scrollTop = next ? 0 : seat;
    if (!next) seat = null;
    pressed();
  }, ms);
}
const hint = next => { clearTimeout(lit); if (!alone) lit = setTimeout(() => light((next || now || held)?.shape), next ? 40 : 90); };      // in the panel: at what a row leads to, or else at what the panel is about
function take() {                                                               // what the panel goes on saying is picked, once somebody uses it there
  if (now || !held) return;
  [now, held] = [held, null]; light(now.shape); remember(); mark(); pressed();
}

const litHere = () => d.cards.filter(n => now?.shape?.lit.get(n) === 'core');
/* Brings a card into view, and moves the board no more than that takes: down only for what doesn't fit from its top edge, sideways only for what isn't in view.
   lead: all that is lit is to be in view, as for a slice, a workflow, and whatever was picked from the Contents. Where there is no room for that, it starts at the left: what follows matters more than what came before.
   link: seen from the timeline's start, so that a link always shows the same. On a board of one domain the browser goes to a linked card by itself, and further than it takes. */
function reveal(n, { lead = ['slice', 'chapter'].includes(now?.page), link, jump } = {}) {
  if (mapped) return $('#map .cur')?.scrollIntoView({ block: 'nearest' });
  if (!n?.box) return;
  pin();
  const z = zoom, w = scroll.clientWidth / z, h = scroll.clientHeight / z, all = lead ? uniq([n, ...litHere()]) : [n], buttons = corner();
  const right = o => o.box.x + o.box.w + RING, low = o => whole.top + o.box.y + o.box.h + Math.max(0, 20 * (now?.shape?.chips?.get(o)?.length || 0) - 6) + RING;      // where a card ends, with its ring, and with the values that hang under it
  const inside = o => o.box.x - RING >= x && right(o) <= x + w, room = o => buttons && right(o) > x + buttons.x / z ? buttons.y / z : h;      // whether it is in view sideways; and how far down it can be seen, because on a phone the zoom buttons lie over a corner
  const most = o => whole.top - cover / z + o.box.y - TAG;                       // how far down the board can go until the names cover it
  const down = (list, end) => {                                                 // where the board has to stand for these: as it is, if they are in view. When there's no room for them all, the one card counts
    const least = some => Math.max(0, ...some.map(o => low(o) - end(o))), to = least(list);
    // The ring itself is a pixel less than RING: where only that pixel would be under the edge, the board stays.
    return list.every(o => y >= low(o) - end(o) - 1 && y <= most(o)) ? y : list.every(o => to <= most(o)) ? to : Math.max(0, Math.min(least([n]), most(n)));
  };
  const y = link ? 0 : scroll.scrollTop / z; let x = link ? 0 : scroll.scrollLeft / z, top = down(all, () => h);
  if (!all.every(o => inside(o) && low(o) <= top + room(o) + 1)) {                // that pixel again: the browser rounds where the board stands
    x = Math.max(0, Math.min(lead ? n.box.x - 52 / z : n.box.x + n.box.w / 2 - w / 2, whole.w - w));
    top = down(uniq([n, ...all.filter(inside)]), room);
  }
  scroll.scrollTo({ left: x * z, top: top * z, behavior: jump || matchMedia('(prefers-reduced-motion:reduce)').matches ? 'auto' : 'smooth' });      // also when it stays: that stops a move that has just begun
}
function setZoom(z, mx = scroll.clientWidth / 2, my = cur < 0 || scroll.scrollTop ? scroll.clientHeight / 2 : 0) {      // round that point of the window. A timeline at its top edge stays there: its first lane would go under the names
  z = Math.min(1.6, Math.max(.2, z));
  const x = (scroll.scrollLeft + mx) / zoom, y = (scroll.scrollTop + my) / zoom;
  zoom = z; resize();
  scroll.scrollLeft = x * z - mx; scroll.scrollTop = y * z - my;
}
let near, fitted;                                                               // near: the zoom that timelines open with, the last one set by hand. fitted: whether what is shown has the zoom that Fit picked, as the Landscape has when it opens
function zoomTo(z, mx, my) {                                                    // by hand. What Fit picks is for the one timeline, and so is zooming in from there, until it's as large as before. From the slice map one comes back to where the timeline stood
  if (mapped) return z > zoom ? leaveMap(Math.max(mapped.zoom, READ), mapped.x / mapped.zoom, mapped.y / mapped.zoom) : undefined;
  setZoom(z, mx, my);
  if (cur < 0) fitted = false; else if (!fitted || zoom >= near) { near = zoom; fitted = false; marked(false); }
}
const marked = on => { if (on !== $('#size').classList.contains('marked')) { $('#size').classList.toggle('marked', on); measure(); } };      // the names say what is open while one looks at a whole timeline
function fit() {                                                                // everything lit, or the whole board, under the names; and where that can't be read, the slice map. Pressed again there, back to where one was
  if (cur < 0) return fitLand(0);
  if (mapped) return leaveMap(mapped.zoom, mapped.x / mapped.zoom, mapped.y / mapped.zoom);
  const lit = litHere(); marked(!lit.length);
  const b = (lit.length ? lit : [...d.cards, ...d.specs]).map(n => n.box).filter(Boolean);
  const x1 = Math.min(...b.map(o => o.x)), x2 = Math.max(...b.map(o => o.x + o.w)), y1 = Math.min(...b.map(o => o.y)) - 20, y2 = Math.max(...b.map(o => o.y + o.h)) + 40;
  const z = Math.min(1.1, (scroll.clientWidth - 40) / (x2 - x1), (scroll.clientHeight - 40) / (y2 - y1 + whole.top));
  if (z < READ) { marked(false); return showMap(); }
  setZoom(z);
  scroll.scrollLeft = (x1 + x2) / 2 * zoom - scroll.clientWidth / 2; scroll.scrollTop = ((y1 + y2) / 2 + whole.top) * zoom - (scroll.clientHeight + cover) / 2;
  fitted = true;
}
const KEY = 'event-model-view';
const here = () => { const at = now?.id || now?.at?.id; return land && cur >= 0 ? area(m.region) + (at ? '--' + at : '') : at || ''; };      // the address of what is shown: on a board of several domains, at least the timeline's
function remember() {                                                           // a board of one domain also comes back to it on the next visit; one of several opens on its Landscape
  const link = here();
  try { localStorage.setItem(KEY, JSON.stringify({ link: land ? undefined : link || undefined, near, list: wanted, tab: kept, tried: [...tried] })); if (link || land) history.replaceState(null, '', '#' + link); } catch {}
}
/* An address: "order--event-order-placed--place-an-order". The domain, on a board of several; what it is, with its name; the slice it stands in, or its workflow until there are slices; and
   "--2" when two alike stand there. It is made of names, so it stays when steps come, go or move around it. When a name changes, model.py keeps the old one in the outline's Log, and an
   address with that leads there too. One from before 0.50 doesn't say where it stands, and counted the cards of a name along the timeline: "event-order-placed-2". And one that somebody wrote
   by hand may split a name that is one word here, or join one that isn't: when no name fits as it is, the letters alone decide. */
const KINDS = ['event', 'command', 'view', 'screen', 'caller', 'processor', 'spec', 'slice', 'workflow'], isElement = k => ['event', 'command', 'view'].includes(k);
const area = region => slug(region).replace(/^(?=comment-)/, 'the-');            // claude.ai keeps #comment-… for its own use
const formerly = (m, name) => Object.keys(m.formerly || {}).filter(a => m.formerly[a].includes(name));
const asItIs = s => s, joined = s => s.replace(/(\d)-(?=\d)/g, '$1.').replace(/-/g, ''), COMPARE = [asItIs, joined];      // the two ways to compare names. Between two digits a hyphen counts: 1.2 isn't 12
const goesBy = (m, name, s, by) => !name ? 99 : by(slug(name)) === by(s) ? 0 : formerly(m, name).some(a => by(slug(a)) === by(s)) ? 1 : 99;      // 0: that is its name, 1: that was its name
function nearest(among, { kind, what, at, no }, most, by) {                        // the thing of that name that stands nearest to where the address says, if that is near enough
  const list = g => ({ spec: g.specs, slice: g.slices, workflow: g.chapters })[kind] || g.cards.filter(n => KINDS.includes(n.kind));
  const there = (m, name, off) => COMPARE.map((like, k) => goesBy(m, name, at, like) < 2 ? off + k / 2 : 8);      // named exactly, or by the same letters
  const place = (m, n) => at ? Math.min(...there(m, n.slice || n.chapter, 0), ...there(m, n.chapter, 2)) : 0;      // in that slice; in that workflow, which has slices by now; elsewhere
  const off = ({ m, g }, n, name) => goesBy(m, n.name ?? n.title, name, by) + place(m, n) + (g.outside.has(n.lane) ? 4 : 0) + (!n.kind || n.kind === kind ? 0 : isElement(n.kind) === isElement(kind) ? 16 : 99);
  const [, bare, count] = !at && what.match(/^(.+)-(\d+)$/) || [];
  for (const [name, nth] of [[what, no], ...(bare ? [[bare, +count]] : [])]) {
    const found = among.map(r => { const all = list(r.g), far = all.map(n => off(r, n, name)), least = Math.min(...far), same = all.filter((_, k) => far[k] === least); return { r, least, thing: same[nth - 1] || same.at(-1), name }; }).filter(x => x.least <= most).sort((a, b) => a.least - b.least)[0];
    if (found) return found;
  }
}
function whereTo(link, regions, missing = []) {                                 // { i, page, thing }: which domain, and what of it to show. `said`: what whoever followed the link should know; `gone`: it leads to nothing any more. null when this is no address
  const parts = String(link || '').toLowerCase().split('--'), kindOf = p => KINDS.find(k => p === k || p?.startsWith(k + '-'));
  const named = by => r => [r.region || '', ...(r.m ? [r.m.region, ...formerly(r.m, r.m.region)] : [])].some(n => n && by(area(n)) === by(parts[0])) || by(r.file || '') === by(parts[0] + '.md');
  const its = COMPARE.map(named).find(f => regions.some(f) || missing.some(f)) || (() => false), home = regions.filter(its), lost = !home.length && missing.find(its), known = home.length || lost;
  if (parts.length === 1 && home.length && !kindOf(parts[0])) return { i: regions.indexOf(home[0]) };
  const read = ([card, at, no], own, reach) => { const kind = kindOf(card); return { kind, what: card.slice(kind.length + 1), at: ['slice', 'workflow'].includes(kind) ? undefined : at, no: +no || 1, own, reach }; };
  const ways = [                                                                // to read it, the likeliest first. A domain can be called "Event store"; and one part more or less means that the board had one domain then and has several now, or the other way round
    known && kindOf(parts[1]) && read(parts.slice(1), home), kindOf(parts[0]) && read(parts, regions.length + missing.length === 1 ? regions : [], 9), !known && kindOf(parts[1]) && read(parts.slice(1), home)].filter(Boolean);
  if (!ways.length) return null;
  if (lost && ways[0].own === home) return { i: -1, box: lost.region, gone: true, said: `This link leads to ${lost.region}, and its outline can’t be read.` };
  for (const by of COMPARE) {
    for (const to of ways) {
      const found = nearest(to.own, to, 90, by) || nearest(regions.filter(r => !to.own.includes(r)), to, to.reach || (to.at ? 7.5 : 1), by); if (!found) continue;      // in another domain than it names, only where the slice came along
      const { r, thing, name } = found, now = thing.name ?? thing.title, was = slug(now) !== name && formerly(r.m, now).find(a => by(slug(a)) === by(name));
      return { i: regions.indexOf(r), page: { spec: 'spec', slice: 'slice', workflow: 'chapter' }[to.kind] || 'card', thing,
        said: was ? `“${was}” is called “${now}” now.` : slug(now) === name ? '' : `The nearest name to “${name.replace(/-/g, ' ')}” is “${now}”.` };      // it may have been made for something else, of the same letters, that is gone
    }
    if (parts.length === 1 && home.length) return { i: regions.indexOf(home[0]) };      // the domain itself, called "Event store", when there is no such event
    const left = leftOf(ways[0], regions, by); if (!left.gone || by === joined) return left;
  }
}
function leftOf({ kind, what, at, own }, regions, by) {                         // what there still is of something that is gone: a spec that tells of the event, or the slice it stood in
  const there = (list, fits) => at && COMPARE.map(like => list.find(x => fits(x, like))).find(Boolean);      // the one named exactly, or else by the same letters
  const among = own.length ? own : regions, i = r => regions.indexOf(r), called = what.replace(/-?(?=\d*[a-f])[0-9a-f]{8}$/, '').replace(/-/g, ' ');
  for (const r of isElement(kind) ? among : []) {
    const only = r.g.loose.find(x => by(slug(x.name)) === by(what));
    if (only) return { i: i(r), page: 'spec', thing: there(only.specs, (s, like) => like(slug(s.slice)) === like(at)) || only.specs[0], said: `“${only.name}” has no card on the timeline any more. This spec tells it.` };
  }
  const find = (page, list) => there(among.flatMap(r => r.g[list].map(thing => ({ i: i(r), page, thing }))), (x, like) => goesBy(regions[x.i].m, x.thing.name, at, like) < 2), slice = find('slice', 'slices'), stood = slice || find('chapter', 'chapters');
  return { i: own.length ? i(own[0]) : -1, ...stood, gone: true, said: `${called ? `The ${(LABEL[kind] || kind).toLowerCase()} “${called}”` : 'What this link leads to'} isn’t on ${own.length && regions.length > 1 ? `${own[0].m.region}’s timeline` : 'this board'} any more.${
    stood ? ` This is the ${slice ? 'slice' : 'workflow'} it stood in.` : ''}` };
}
function openLink(link, quiet) {                                                // false when there is nothing to open
  const to = whereTo(link, regions, missing); if (!to || quiet && to.gone) return false;
  solo = false;                                                                 // a link shows the whole timeline
  if (to.box && land) openLand(land.boxes.find(b => b.name === to.box));
  else if (to.i >= 0) { if (to.i !== cur || !g || !to.thing) openRegion(to.i); show(to.thing ? views[to.page](to.thing) : null, { link: true }); }
  if (!quiet) notice(to.said);
  return to.i >= 0 || !!(to.box && land);
}
function notice(text) {                                                         // a line over the board for whoever came by a link; it goes with the next thing they open
  $('#notice').innerHTML = text ? `<p>${esc(text)}<button type="button" class="plain" aria-label="Close">×</button></p>` : '';
}
let entered = false;                                                            // a timeline that has just been brought up stands at its start, whatever comes or goes beside it
function level(i) {                                                             // the Landscape, or a domain's timeline
  cur = i; zoom = i < 0 ? 1 : near; fitted = false; now = held = alone = before = null; past = [];
  if (mapped) { mapped = null; mapButtons(); }
  $('#size').classList.remove('marked');
  document.body.classList.toggle('land', i < 0); sayAlone();
  scroll.setAttribute('aria-label', i < 0 ? 'Landscape of the domains' : 'Event model timeline'); scroll.tabIndex = i < 0 ? -1 : 0;      // on the Landscape Tab comes to everything there is; a timeline is a place to scroll
}
function enterLand() {
  level(-1);
  $('#title').textContent = regions.map(r => r.m.project).find(Boolean) || 'Event model';
  $('#points').innerHTML = tally(allPoints());
  panel.innerHTML ||= rest(); drawLand(); fitLand(.6);
  scroll.scrollTo(0, 0);
}
const openLand = from => { enterLand(); show(from ? views.box(from) : null); };  // coming out of a timeline, its box is lit
function openRegion(i) {                                                        // a timeline, at its start and with nothing lit
  level(i); live(i); entitle();
  scroll.scrollTo(0, 0); draw(); entered = true;
}
function entitle() {                                                            // in the header: whose timeline it is, or of a picture, how many domains it has; and how much is open there
  const all = alone?.across, had = document.activeElement?.id === 'region';
  $('#title').innerHTML = regions.length > 1 ? `<select id="region" aria-label="Domain">${all ? `<option value="" selected>${count(all.length, 'domain')}</option>` : ''}${regions.map((r, n) => `<option value="${n}"${!all && n === cur ? ' selected' : ''}>${esc(r.m.region)}</option>`).join('')}</select>` : esc(m.region);
  $('#points').innerHTML = tally(all ? pointsOf(all) : points(cur));
  if (had) $('#region')?.focus();
}

function wireUp() {
  const target = e => {
    if (cur < 0) { const el = e.target.closest?.('[data-who],.box,.sum'), b = land.boxes[el?.closest('.box')?.dataset.box]; return el && { el, next: () => !b ? views.way(land.ways[el.dataset.way]) : el.dataset.who ? views.who(el.dataset.who, b) : views.box(b) }; }
    const el = e.target.closest?.('.card,.spec,.chip,[data-slice],[data-chapter]'); if (!el) return null;
    const n = el.matches('.chip') ? chipCards(el)[0] : d.cards.find(n => n.dom === el), s = !n && d.specs.find(s => s.dom === el), sl = el.dataset.slice && sliceAt(el), ch = el.dataset.chapter && chapterAt(el), part = sl || ch;
    const its = alone && (mapped || alone.across) && part && (list => list.find(c => c.x >= part.from && c.x <= part.to && c.lane !== NOTES)), there = stopAt(n) || its && (its(alone.steps) || its(d.cards));      // in Focus, the card it leads to; from its slice map, and in a picture of several domains, a slice or a workflow does as well
    return { el, there, spec: s, own: s && (now?.beside || now)?.sp === s, next: () => there ? describe(there) : n ? views.card(n) : s ? visit(indexOf(s), () => views.spec(s)) : sl ? views.slice(sl.s) : views.chapter(ch.c) };
  };
  let over = null, from;                                                        // moves only: a board scrolling under a resting pointer lights nothing. from: where the pause began, and a hand is never quite still
  const xy = e => ({ x: e.clientX, y: e.clientY }), nearby = (e, p) => Math.hypot(e.clientX - p.x, e.clientY - p.y) < 4;
  $('#size').addEventListener('pointermove', e => {
    if (e.pointerType !== 'mouse') return;
    const t = target(e);
    if (t?.el !== over) { over = t?.el; from = xy(e); peek(t?.next()); } else if (said && t && !nearby(e, from)) { from = xy(e); linger(PAUSE); }
  });
  $('#size').addEventListener('pointerleave', () => { over = null; peek(); });
  panel.addEventListener('pointerenter', e => { if (e.pointerType === 'mouse' && held) hint(); });
  panel.addEventListener('pointermove', e => {                                  // a row of the panel lights what it leads to, where that is on this timeline
    const r = e.pointerType === 'mouse' ? e.target.closest('[data-at]') : over; if (r === over) return; over = r;
    const [, i, kind, k] = parted(r?.dataset.at);
    hint(cur >= 0 && +i === cur && k ? leadsTo(kind, k) : null);
  });
  panel.addEventListener('pointerleave', () => { over = null; peek(); });

  let drag = null, dragged = false;                                             // the empty board moves along with the mouse. A finger does that by itself
  scroll.addEventListener('pointerdown', e => {
    const r = scroll.getBoundingClientRect(), bar = e.clientX - r.left >= scroll.clientWidth || e.clientY - r.top >= scroll.clientHeight;
    drag = e.pointerType === 'mouse' && !e.button && !bar && !target(e) && scroll.matches('.loose') ? { ...xy(e), left: scroll.scrollLeft, top: scroll.scrollTop } : null;
  });
  scroll.addEventListener('pointermove', e => {
    if (!(e.buttons & 1)) drag = null;                                          // let go outside of the window
    if (!drag || !dragged && nearby(e, drag)) return;                            // a click, so far
    if (!dragged) { dragged = true; scroll.setPointerCapture(e.pointerId); scroll.classList.add('drag'); getSelection().removeAllRanges(); peek(); }
    scroll.scrollTo(drag.left + drag.x - e.clientX, drag.top + drag.y - e.clientY);
  });
  for (const end of ['pointerup', 'pointercancel', 'lostpointercapture']) scroll.addEventListener(end, () => { drag = null; scroll.classList.remove('drag'); setTimeout(() => { dragged = false; }); });      // after the click that comes with it, and that picks nothing

  let first = null;                                                             // the box that a click has just picked. A second one opens its timeline, also when the boxes have moved, because the panel came with the first
  scroll.addEventListener('click', e => {
    if (dragged) return;
    if (e.detail === 2 && first) { openRegion(first.i); first = null; return show(null); }
    const t = target(e);
    if (!e.detail && t && already(t.next()) && into()) return;                 // from the keyboard, on what is picked already
    if (t?.there) goAlong(t.there); else if (alone && t?.own) step(0); else if (alone?.across && t) goTo(`${indexOf(t.spec)}|spec|${t.spec.i}`, { back: [...past, spot()] }); else if (t) show(t.next(), alone ? { back: [...past, spot()] } : {}); else if (!alone && (now || held)) show(null);      // beside the cards nobody falls out of Focus by accident
    first = cur < 0 && t?.el.matches('.box') && now.box.i >= 0 ? now.box : null;
  });
  panel.addEventListener('click', async e => {
    const b = e.target.closest('button'); if (!b) return;
    const keys = !e.detail && document.activeElement === b, was = now;          // pressed from the keyboard
    settle(); take();
    const d = b.dataset, copy = async (text, next) => { const label = b.dataset.label ||= b.textContent, told = next && b.previousElementSibling; if (told) told.dataset.was ??= told.textContent; b.style.minWidth = b.offsetWidth + 'px'; clearTimeout(b.again); const slice = now?.slice; try { await navigator.clipboard.writeText(text); b.textContent = 'Copied'; if (told) told.textContent = next; copied = { slice, ok: true }; } catch { b.textContent = 'Copying was blocked here'; copied = { slice }; } b.again = setTimeout(() => { b.textContent = label; if (told) told.textContent = told.dataset.was; }, 2000); };      // the button keeps its size, and what to do now stands beside it
    if (d.at) goTo(d.at, onward(b));
    else if (d.do === 'open') { openRegion(now.box.i); show(null); }
    else if (d.step) step(+d.step);
    else if (d.pick) pick(d.pick);
    else if (d.do === 'next' || d.do === 'prev') step(now.i + (d.do === 'next' ? 1 : -1));
    else if (d.do === 'back') goBack();
    else if (d.do === 'close') close();
    else if (d.do === 'fold') { panel.classList.toggle('peek'); panel.innerHTML = pages[now.page](); requestAnimationFrame(() => reveal(now?.at)); }
    else if (d.model) copy(regions[d.model].text);
    else if (d.do === 'copy') {                                                 // a card or a scenario with its lines of the outline; a slice as the whole brief for whoever builds it
      const n = now.at, s = now.sp, whole = now.page === 'slice', slice = whole ? now.slice : (s || n).slice, { text, file } = regions[cur], [a, b] = whole ? [] : source.get(s ? m.specs[s.i] : n.moment);
      copy(`Event model “${m.region}”${file ? ` (${file})` : ''}${slice ? `, slice “${slice}”` : ''}:\n${whole ? brief(regions[cur], regions.map(r => r.e), slice) : text.split('\n').slice(a, b + 1).join('\n')}\n\n${whole ? 'Build or change' : 'Change'}: `, whole ? 'Paste it in a chat, and say what to do' : 'Paste it in a chat, and add the change');
    }
    if (keys && gone()) refocus(d, was);
  });
  panel.addEventListener('scroll', () => panel.classList.toggle('over', panel.scrollTop > 0), { passive: true });
  $('#points').onclick = e => e.currentTarget.matches('[aria-expanded=true]') ? close() : alone?.across ? listOpen() : goTo(`${cur}|${cur < 0 ? 'land' : 'points'}|`);
  if (land) {
    $('#toc').insertAdjacentHTML('afterend', '<button id="up" type="button" aria-label="Back to the Landscape">‹<span> Landscape</span></button>');
    $('#up').onclick = () => openLand(land.boxes.find(b => b.i === cur));
  }
  $('main').insertAdjacentHTML('beforebegin', '<div id="notice" role="status"></div>');
  const setList = open => { if (wide()) wanted = open; showList(open); remember(); };
  $('#toc').onclick = () => setList(list.hidden);
  list.addEventListener('click', e => {
    const b = e.target.closest('button,summary'); if (!b) return;
    if (b.dataset.at) {
      const [, i, kind, k] = parted(b.dataset.at); if (!e.detail && +i === cur && already(leadsTo(kind, k)) && into()) return;
      if (!wide()) showList(false); goTo(b.dataset.at, { lead: true }); if (!e.detail && gone()) focusOn(onBoard());
    }
    else if (b.dataset.try) choose(b.dataset.try);
    else if (b.dataset.tour) goStop(written[b.dataset.tour], 0, !e.detail);
    else if (b.dataset.tab) { tab = b.dataset.tab; if (tab !== 'try') kept = tab; drawList(); atRest(); remember(); }
    else if (b.matches('summary')) {                                            // of a long list: the first click brings up what is still hidden, the next one folds it
      const part = b.parentNode, brief = part.open && part.matches('.brief');
      if (brief) e.preventDefault(); unfold(part, brief || !part.open);
    }
    else setList(false);
  });
  $('#alone').onclick = () => turnAlone(!alone);
  $('#skip').onclick = () => focusOn(firstShown()); $('#into').onclick = into;
  $('#only').onclick = e => { if (e.target.closest('button')) { turnAlone(false); $('#alone').focus({ preventScroll: true }); } };
  $('#in').onclick = () => { zoomTo(zoom * 1.25); remember(); }; $('#out').onclick = () => { zoomTo(zoom / 1.25); remember(); }; $('#fit').onclick = fit;
  scroll.addEventListener('scroll', stick, { passive: true });
  new ResizeObserver(follow).observe(scroll);
  let hold = 0;                                                                 // the turn of the wheel that leads out of the slice map ends there, and doesn't go on zooming the timeline
  scroll.addEventListener('wheel', e => {
    if (!e.ctrlKey && !e.metaKey) return; e.preventDefault();
    const r = scroll.getBoundingClientRect(), was = !!mapped, rest = e.timeStamp < hold;
    if (!rest) zoomTo(zoom * Math.exp(-e.deltaY / 300), e.clientX - r.left, e.clientY - r.top);
    if (rest || was && !mapped) hold = e.timeStamp + 300;
  }, { passive: false });
  let pinch;                                                                    // two fingers zoom the board, not the page
  const two = e => { const [a, b] = e.touches, r = scroll.getBoundingClientRect(); return [Math.hypot(a.clientX - b.clientX, a.clientY - b.clientY), (a.clientX + b.clientX) / 2 - r.left, (a.clientY + b.clientY) / 2 - r.top]; };
  scroll.addEventListener('touchstart', e => { pinch = e.touches.length === 2 ? { d: two(e)[0], z: zoom } : null; }, { passive: true });
  scroll.addEventListener('touchmove', e => { if (!pinch || e.touches.length !== 2) return; e.preventDefault(); const [d, x, y] = two(e), was = !!mapped; zoomTo(pinch.z * d / pinch.d, x, y); if (was && !mapped) pinch = null; }, { passive: false });
  scroll.addEventListener('touchend', () => { if (pinch) { pinch = null; remember(); } });

  const box = $('#find'), hits = $('#hits');
  const search = () => {
    const all = found(box.value), list = all.slice(0, MOST), more = all.length - list.length;
    hits.innerHTML = list.map(h => `<li><button type="button" data-at="${esc(h.at)}"><i class="dot ${h.dot || 'none'}"></i><span>${name(h.text)}<small>${esc([h.what, h.where].filter(Boolean).join(' · '))}${h.was ? `<br>formerly ${esc(h.was)}` : ''}${h.also ? `<br>${esc(h.also)}` : ''}</small></span></button></li>`).join('') +
      (more ? `<li class="rest">and ${more} more. Another word brings them up.</li>` : all.length || !box.value.trim() ? '' : `<li class="rest">Nothing on the board holds “${esc(box.value.trim())}”.${missing.length ? ` ${esc(missing.map(r => r.region || r.file).join(' and '))} can’t be searched: ${UNREAD}.` : ''}</li>`);
    hits.hidden = !box.value.trim(); hits.scrollTop = 0;
    return list;
  };
  const go = (at, keys) => { document.activeElement.blur(); hits.hidden = true; box.value = ''; goTo(at); if (keys) focusOn(onBoard()); };      // keys: it was chosen from the keyboard, which goes on there
  box.addEventListener('input', search);
  $('.find').addEventListener('keydown', e => {                                 // ↓ goes into the hits, and through them; ↑ back up to the field
    if (e.key === 'Enter' && e.target === box) { const [h] = search(); if (h) { e.preventDefault(); go(h.at, true); } }      // or the same Enter would press the card
    if (e.key !== 'ArrowDown' && e.key !== 'ArrowUp' || hits.hidden) return;
    const all = [...hits.querySelectorAll('button')], k = all.indexOf(e.target) + (e.key === 'ArrowDown' ? 1 : -1);
    e.preventDefault(); if (all[k]) all[k].focus(); else if (k < 0) box.focus();
  });
  hits.addEventListener('click', e => { const at = e.target.closest('button')?.dataset.at; if (at) go(at, !e.detail); });
  addEventListener('click', e => { if (!e.target.closest('.find')) hits.hidden = true; if (!wide() && !e.target.closest('#list,#toc,#words')) showList(false); });
  addEventListener('keydown', e => {
    if (e.key === 'Escape') {                                                   // each takes away one layer: the search's hits, the Contents where they lie over the board, Focus, then what is picked. The panel at rest stays: only its × shuts it
      const open = !hits.hidden, there = document.activeElement; hits.hidden = true; box.value = ''; if (open) return;
      const told = $('.card[data-ends]:not([data-hush]):is(:hover,:focus-visible)');      // the names behind its stubs are the next layer
      if (told) { told.dataset.hush = 'yes'; for (const gone of ['mouseleave', 'blur']) told.addEventListener(gone, () => delete told.dataset.hush, { once: true }); return; }
      if (!wide() && !list.hidden) { const had = list.contains(there); showList(false); if (had) $('#toc').focus(); return; }
      if (alone && !listing()) turnAlone(false); else if (now || held) { const had = panel.contains(there) || there === $('#into'), was = now; listing() ? goBack() : show(null); if (had && gone()) refocus({ do: 'close' }, was); }
    }
    if (e.target.closest?.('.find')) return;
    if (e.key === '/') { e.preventDefault(); box.focus(); }
    if (now?.shape && (e.key === 'ArrowRight' || e.key === 'ArrowLeft')) { e.preventDefault(); step(now.i + (e.key === 'ArrowRight' ? 1 : -1)); }
  });
  addEventListener('hashchange', () => { const link = location.hash.slice(1); if (link !== here() && !openLink(link)) byAddress(link); });
  $('#notice').onclick = e => { if (e.target.closest('button')) notice(); };
  $('#title').addEventListener('change', e => { const had = document.activeElement === e.target; openRegion(+e.target.value); show(null); if (had) $('#region').focus(); });
  let was = wide();
  addEventListener('resize', () => { if (was !== wide()) { was = wide(); if (!tour?.plays) showList(was && wanted); } atRest(); });
  wireTry();
}

const saved = overview => overview.split(/^(?=## )/m).flatMap(p => {             // what the overview tells of each domain since its last save: its file, none on a board made as one file, its name, its parts, and the fingerprint of its outline
  const [, linked, file, alone] = p.match(/^## (?:\[(.*)\]\(([^()]+\.md)\)|(.+): \d+ workflow)/) || [], [, code] = p.match(/^- fingerprint: (\w+)$/m) || [], [, parts] = p.match(/^- parts: (.*)$/m) || [];
  return linked || alone ? [{ ...(file ? { file } : {}), region: linked || alone, parts: parts ? parts.split(', ') : [], code }] : [];
});
const named = overview => saved(overview).flatMap(r => r.file || []);
function fingerprint(text) {                                                    // a short code worked out from an outline's text, whatever its line ends and blank lines, as model.py does it: CRC-32
  let c = -1;
  for (const b of new TextEncoder().encode(text.split(/\r?\n/).map(l => l.replace(/[ \t]+$/, '')).filter(Boolean).join('\n'))) { c ^= b; for (let k = 8; k--;) c = c >>> 1 ^ (c & 1 && 0xEDB88320); }
  return ((c ^ -1) >>> 0).toString(16).padStart(8, '0');
}
const holds = id => $(id).textContent.replace(/<\\(?=\/|!--)/g, '<').trim();      // what stands in the page as text
async function read() {                                                         // the regions' outlines: inside this file, or beside it as the overview names them. `lost`: why one can't be had
  const own = holds('#model'), told = saved(holds('#overview'));
  if (own) return own.split(/^(?=# (?!Log\s*$))/m).map(text => ({ ...(told.find(r => text.startsWith(`# ${r.region}\n`)) || { code: told.some(r => r.code) && 'none' }), text }));
  return Promise.all(told.filter(r => r.file).map(async r => { try { const got = await fetch(r.file, { cache: 'no-cache' }); return got.ok ? { ...r, text: await got.text() } : { ...r, lost: `${r.file} can’t be read (${got.status})` }; } catch { return { ...r, lost: `${r.file} can’t be read` }; } }));
}
function alarm(board) {                                                         // what everyone should know before they trust what they see
  const lost = board.filter(r => r.lost), changed = board.filter(r => r.unsaved && !r.lost).map(r => r.m.region), one = changed.length === 1;
  return [lost.length && `${lost.map(r => r.lost).join('. ')}. The board is drawn without ${lost.length > 1 ? 'them' : 'it'}.`,
    changed.length && `${one ? changed[0] : `${changed.slice(0, -1).join(', ')} and ${changed.at(-1)}`} ${one ? 'was' : 'were'} changed without the save that checks it: something may be missing or lead nowhere. Ask Claude to check ${one ? 'it' : 'them'}.`].filter(Boolean).join(' ');
}
async function start() {
  let old = {}; try { old = JSON.parse(localStorage.getItem(KEY)) || {}; } catch {}
  [tab, wanted] = [kept = TABS[old.tab] ? old.tab : 'workflows', old.list ?? true]; for (const f of [].concat(old.tried ?? [])) tried.add(f);
  list = $('#list'); list.hidden = !(wide() && wanted); $('#toc').setAttribute('aria-expanded', !list.hidden);
  list.innerHTML = `<div class="tabs">${Object.entries(TABS).map(([t, text]) => `<button type="button" data-tab="${t}"${t === 'try' ? ' title="Press ? for this list"' : ''}>${text}</button>`).join('')}<button type="button" class="plain" aria-label="Close">×</button></div><div class="rows"></div>`;
  try {
    const found = await read();
    written = toursIn(holds('#tours')); regions = assemble(found); missing = found.filter(r => r.lost);
    loose = looseEnds(regions.map(r => r.e));
    if (!regions.length) throw new Error(missing.map(r => r.lost).join('. ') || 'the overview in the page names no outline');
    if (alarm(found)) $('main').insertAdjacentHTML('beforebegin', `<p id="alarm" role="alert">${esc(alarm(found))}</p>`);
  } catch (err) { list.hidden = $('#toc').hidden = true; panel.classList.remove('wait'); board.innerHTML = `<p style="padding:24px;font-size:16px;max-width:70ch;white-space:pre-wrap">The board can’t be drawn. ${esc(err.message)}</p>`; board.style.position = 'static'; throw err; }
  zoom = near = old.near || (innerWidth > 820 ? .9 : .8);                       // up to 0.51 what Fit picked was kept as well, as `zoom`
  if (innerWidth <= 820) { panel.classList.add('peek'); $('#find').placeholder = 'Find'; }
  net = landscape(); if (regions.length > 1) { land = net; cur = -1; }
  wireUp(); drawList();
  const link = location.hash.slice(1), linked = openLink(link) || !land && openLink(old.link, true);      // only a link goes past the Landscape
  if (!linked && land) openLand();
  else if (!linked) { openRegion(0); show(null); }
  notice(whereTo(link, regions, missing)?.said);
  if (!linked) byAddress(link);
  const hot = globalThis.claude?.hot;                                           // claude.ai reloads an open page for a new version: whoever is on a card stays there, and whoever tries something out begins that anew. That is no new visit
  hot?.snapshot?.(() => ({ link: location.hash.slice(1), try: tab === 'try' && !list.hidden, tour: tour?.f.stops ? { id: tour.f.id, at: tour.at } : tour?.f.x && (tour.plays || !tour.end) && { id: tour.f.id, plays: tour.plays } }));
  hot?.ready?.(was => { if (land && was?.link) openLink(was.link); if (was?.try) openTry(); if (!was?.tour) return; const f = written.find(f => f.id === was.tour.id); if (f) return goStop(f, Math.min(was.tour.at, f.stops.length - 1)); const own = offered().find(f => f.id === was.tour.id); if (own) tryOut(own, was.tour.plays); });
  const first = now, again = () => { measure(); follow(); reveal(now?.at || now?.sp, { link: linked && now === first }); };      // the Landscape was fitted in another typeface
  document.fonts?.ready.then(again);                                            // the typefaces change how tall everything is
  Promise.race([document.fonts?.ready, new Promise(done => setTimeout(done, 2000))]).then(() => $('#key').classList.add('set'));      // where the key's lines break, too: so it is seen from then on
  if (document.readyState !== 'complete') addEventListener('load', () => requestAnimationFrame(again));      // and until then, on a board of one domain, the browser goes to a linked card by itself
}
/* ---------- 13. Try it ----------
   What one can do on a board, as a list of small tasks on the board that one has open: the fourth tab of the Contents. One picks any of them, in any order: the board goes to an example, the words under it say what to press, and they wait until
   it has happened, whoever did it and however. The board stays free all the while. *Play all* goes through the list by itself, for a shared screen.
   A feature has find: the example that it shows on this board, worked out from the outlines, so that nobody writes one and none goes stale; without one it isn't offered. on: what the list says of that example. begin: where the board stands for it.
   steps, each with say: the words; at: what to press, as long as pressing it does this step; done: whether it has happened; key: the key that the words name, and can: whether it does this step from here; own: only the reader can do it. And end: what one sees then.
   Nothing else in the page needs this part, and it lights and draws nothing itself: a step that the page does is a click like any other. Whatever new thing one can do on the page has its entry here, or DESIGN.md says why not. */
const touch = () => matchMedia('(pointer:coarse)').matches, CLICK = () => touch() ? 'Tap' : 'Click', PRESS = () => touch() ? 'Tap' : 'Press';      // what is on the board is clicked, a button or a key pressed
const keycap = k => `<kbd>${k}</kbd>`, often = n => n < 2 ? '' : n < 3 ? ' twice' : ` ${n} times`, cardOf = x => regions[x.i].g.cards.find(n => n.id === x.id), specOf = x => regions[x.i].g.specs[x.k];
const there = el => el?.isConnected && el.offsetWidth ? el : null, onPanel = q => there(panel.querySelector(q)), anew = i => { openRegion(i); show(null); }, walks = x => now?.page === 'card' && (now.shape.walk || now.shape).start === cardOf(x);      // walks: whether that card's journey is what one is at
const seenAt = (el, x, y) => { const hit = document.elementFromPoint(x, y); return !!hit && (el.contains(hit) || hit.contains(el) && hit.matches('button')); };
const inView = (el, all) => { const r = el.getBoundingClientRect(), by = all ? 5 : 12, x = r.left + Math.min(by, r.width / 2), dy = Math.min(by, r.height / 2); return seenAt(el, x, r.top + dy) && (!all || seenAt(el, x, r.bottom - dy) && seenAt(el, r.right - Math.min(by, r.width / 2), r.top + dy)); };      // all: to its other end, too, but for the last few pixels
let ways;
function aJourney(room) {                                                       // of an event that something follows. Of those whose picture fits into the board, the one through the most domains, and then the one that is soonest in the next; where none fits, the narrowest that comes to another domain. On a phone none does that would be worth it
  ways ??= regions.flatMap((r, i) => r.g.cards.filter(n => n.kind === 'event' && !r.g.outside.has(n.lane)).map(n => {
    const walk = journey(r.g, n), { steps, across, plan } = through(walk).length > 1 ? picture(walk, regions) : walk, on = steps.slice(steps.indexOf(n) + 1), next = on.findIndex(o => o.region !== n.region);
    const wide = 48 + 204 * (plan?.cols ?? new Set([...walk.lit].flatMap(([o, kind]) => kind === 'core' ? o.col : [])).size);
    return { i, id: n.id, name: n.name, region: n.region, through: (across || [i]).map(k => regions[k].m.region), next: on[next]?.region, times: next < 0 ? Math.min(3, on.length) : next + 1, long: steps.length, wide, known: steps.includes(n) };
  })).filter(x => x.times && x.known);
  const fits = x => innerWidth > 820 && x.wide * near <= room, late = x => x.next ? x.times : 99;
  return ways.toSorted((a, b) => fits(b) - fits(a) || (fits(a) ? b.through.length - a.through.length : !!b.next - !!a.next || a.wide - b.wide) || late(a) - late(b) || b.long - a.long)[0];
}
function aPerson() {                                                            // who works in the most domains
  const all = new Map(); for (const b of land?.boxes || []) if (b.i >= 0) for (const p of b.people) all.set(p.who, [...(all.get(p.who) || []), ...screensOf(regions[b.i], p.who).map(s => ({ ...s, of: b.i }))]);
  const [who, rows = []] = [...all].sort((a, b) => new Set(b[1].map(s => s.of)).size - new Set(a[1].map(s => s.of)).size)[0] || [], domains = new Set(rows.map(s => s.of)).size;
  return domains > 1 && { who, domains, screens: rows.filter(s => !s.call).length, calls: rows.filter(s => s.call).length };
}
function aValue() {                                                             // the one with the longest way back to a screen where somebody enters it; and rather one that has come along with the time
  return regions.flatMap(({ m, g, T }, i) => g.cards.filter(n => n.kind === 'view' || n.kind === 'event').flatMap(n => [...(T.F[n.name]?.keys() || [])].flatMap(field => {
    const { back, lines } = fieldPath(g, T, n.name, field, n), from = back.find(s => s.actor?.kind === 'screen' && !s.actor.ghost && !s.actor.calls)?.actor;
    return from && back.length > 1 && !back.some(s => s.gap) ? [{ i, id: n.id, el: n.name, field, region: m.region, from: from.name, deep: Math.max(...back.map(s => s.depth)), rows: back.length, on: lines.every(({ a, b }) => a.col <= b.col) }] : [];
  }))).sort((a, b) => b.on - a.on || b.deep - a.deep || a.rows - b.rows)[0];
}
const aRule = () => regions.flatMap((r, i) => r.g.specs.filter(s => s.run).map(s => { const { steps, chips } = story(r.g, r.T, s); return { i, k: s.i, title: s.title, steps: steps.length, shows: chips.has(steps.at(-1)) }; }))      // of about four steps, and rather one whose outcome shows a value
  .filter(x => x.steps > 1).sort((a, b) => Math.abs(a.steps - 4) - Math.abs(b.steps - 4) || b.shows - a.shows)[0];
const aLongOne = () => regions.map((r, i) => { const cols = r.g.cards.map(n => n.col); return { i, region: r.m.region, wide: 204 * (Math.max(...cols) - Math.min(...cols) + 1) - 36, slices: slicesIn(r).size }; })      // the longest timeline, where Fit shows the slice map of it even without the columns beside the board
  .filter(x => x.slices > 1 && (innerWidth - 40) / x.wide < READ).sort((a, b) => b.wide - a.wide)[0];
function aWord() {                                                              // from a card's name, and one that the search finds in many domains and in many kinds of things, but not too often
  const all = new Map(), words = o => new Set([o.text, ...o.also].join(' ').replace(/([a-z])(?=[A-Z])/g, '$1 ').toLowerCase().match(/\p{L}{4,}/gu));
  for (const o of index ??= everything()) if (o.dot) for (const w of words({ ...o, also: [] })) all.set(w, { domains: new Set(), kinds: new Set() });
  for (const o of index) for (const w of words(o)) if (all.has(w)) { if (parseInt(o.at) >= 0) all.get(w).domains.add(parseInt(o.at)); all.get(w).kinds.add(o.what); }
  return { word: [...all].sort(([, a], [, b]) => b.domains.size - a.domains.size || b.kinds.size - a.kinds.size).slice(0, 20).map(([w]) => w).find(w => found(w).length <= MOST) || [...all.keys()][0] || regions[0].m.region };
}
const anOpenOne = () => regions.map((r, i) => ({ i, region: r.m.region, n: points(i), leads: openIn(i).some(o => o.at) })).filter(x => x.leads).sort((a, b) => b.n - a.n)[0];      // the domain with the most open points
const aSlice = () => regions.flatMap((r, i) => [...slicesIn(r)].map(([title, s]) => ({ i, k: s.k, title, region: r.m.region, late: !!AHEAD[s.status], specs: r.g.specs.filter(q => q.slice === title).length }))).sort((a, b) => b.specs - a.specs || b.late - a.late)[0];      // the one with the most specs

const TRY = [
  { id: 'person', name: 'What one person does', panel: true, find: aPerson, on: x => `${x.who}, in ${x.domains} domains`,
    begin: () => cur < 0 ? show(null) : openLand(),
    steps: [{ say: x => `<b>${CLICK()} ${name(x.who)}.</b> You get everything this person does, in every domain.`, at: x => cur < 0 ? (all => all.find(e => inView(e)) || all[0])([...board.querySelectorAll('.who')].filter(e => e.dataset.who === x.who).sort((a, b) => a.matches('.late') - b.matches('.late'))) : null, done: x => now?.page === 'who' && now.who === x.who }],
    end: x => `<b>${name(x.who)} has ${[x.screens && count(x.screens, 'screen'), x.calls && count(x.calls, 'call')].filter(Boolean).join(' and ')}, in ${x.domains} domains.</b> ${CLICK()} one to see it on the timeline.` },
  { id: 'alone', name: 'Show one journey alone', wide: true, find: way => way, on: x => x.name + (x.through.length > 1 ? `, in ${x.through.length} domains` : land ? `, in ${x.region}` : ''),
    begin: x => anew(x.i),
    steps: [{ say: x => `<b>${CLICK()} ${name(x.name)}.</b> Its journey lights up: what leads to it, and what follows.`, at: x => cur === x.i && !alone ? there(cardOf(x).dom) : null, done: walks },
      { say: () => `<b>${PRESS()} Focus.</b> Everything that isn’t part of the journey disappears.`, at: x => walks(x) && !alone ? $('#alone') : null, done: x => !!alone && walks(x) }],
    end: x => { const [n, all] = shareOf(); return `<b>${n} of ${count(all, 'card')} are left:</b> the whole journey, ${x.through.length > 1 ? `through ${esc(listed(x.through))}, on one timeline` : 'and nothing else'}.`; } },
  { id: 'walk', name: 'Walk a journey step by step', wide: true, find: way => way, on: x => `The same journey, ${x.next ? `on into ${x.next}` : 'card by card'}`,
    begin: x => { if (alone && walks(x) && now.at === cardOf(x)) return; anew(x.i); show(views.card(cardOf(x))); turnAlone(true); },
    steps: [{ key: 'ArrowRight', say: ({ times: n, next }) => `<b>${PRESS()} ${keycap('→')}${often(n)}.</b> ${n < 2 ? 'It' : 'Each press'} leads to the next card${next ? n < 2 ? `, and on into ${esc(next)}` : `, the ${n < 3 ? 'second' : 'last'} one into ${esc(next)}` : ''}.`,
      can: walks, at: () => onPanel('[data-do=next]:enabled'), done: x => walks(x) && (x.next ? now.at.region === x.next : now.i >= now.shape.steps.indexOf(cardOf(x)) + x.times) },
      { key: 'Escape', say: () => `<b>${touch() ? 'Tap Show all' : `Press ${keycap('Esc')}`}.</b> The rest of the timeline comes back.`, can: () => !!alone, at: () => there($('#only button')), done: () => !alone && !!now }],
    end: () => `<b>This is all of ${esc(m.region)},</b> with the journey still lit. ${keycap('←')} and ${keycap('→')} go on from here.` },
  { id: 'value', name: 'Where a value comes from', panel: true, whole: true, find: aValue, on: x => x.field + (land ? `, in ${x.region}` : ''),
    begin: x => { anew(x.i); show(views.card(cardOf(x))); },
    steps: [{ say: x => `<b>${CLICK()} ${name(x.field)}.</b> The board shows the way this value has come.`, at: x => there([...panel.querySelectorAll('[data-at]')].find(e => e.dataset.at === atField(x.i, x.el, x.field))), done: x => now?.page === 'field' && now.el === x.el && now.field === x.field }],
    end: x => `<b>It starts on the screen ${name(x.from)},</b> where somebody enters it. Its way from there is lit.` },
  { id: 'rule', name: 'Play a rule', find: aRule, on: x => x.title,
    begin: x => anew(x.i),
    steps: [{ say: x => `<b>${CLICK()} “${name(x.title)}”.</b> A spec is a rule, told by an example.`, at: x => cur === x.i && !alone ? there(specOf(x).dom) : null, done: x => now?.sp === specOf(x) },
      { key: 'ArrowRight', say: x => { const s = specOf(x), tells = [s.given.length && 'what has happened before', s.when.length && 'what is asked for now', s.then.length && (s.query ? 'what one sees then' : 'what comes of it')].filter(Boolean); return `<b>${PRESS()} ${keycap('→')}${often(x.steps - 1)}:</b> ${tells.length > 1 ? `${tells.slice(0, -1).join(', ')}, and ${tells.at(-1)}` : tells[0]}.`; },
        can: x => now?.sp === specOf(x), at: () => onPanel('[data-do=next]:enabled'), done: x => now?.sp === specOf(x) && now.i === now.shape.steps.length - 1 }],
    end: x => {
      const s = specOf(x), last = s.then.at(-1), shows = now.shape.chips.get(now.at)?.length;
      if (s.refused !== undefined) return `<b>It ends with a refusal${s.refused ? ':</b> ' + esc(s.refused) : '</b>'}.`;
      if (!last) return '<b>Nothing happens then.</b>';
      return `<b>It ends with ${name(last.name)}.</b> ${shows && now.at.name === last.name ? `The value${shows > 1 ? 's' : ''} that matter${shows > 1 ? '' : 's'} hang${shows > 1 ? '' : 's'} under the card.` : 'The panel has the whole rule, with all its values.'}`;
    } },
  { id: 'fit', name: 'A long timeline at a glance', wide: true, find: aLongOne, on: x => (land ? `${x.region}, ` : '') + count(x.slices, 'slice'),
    begin: x => anew(x.i),
    steps: [{ say: x => `<b>${PRESS()} Fit.</b> All of ${esc(x.region)} comes onto one screen, as its ${x.slices} slices: the pieces it is built in.`, at: x => cur === x.i && !now && !mapped ? $('#fit') : null, done: x => cur === x.i && !!mapped },
      { say: () => `<b>${CLICK()} a slice</b> to see it on the timeline again. ${$('#map .ahead') ? 'A dashed line means that it isn’t built yet.' : 'They stand in the order they happen, row by row.'}`, at: x => mapped && cur === x.i ? (all => all.find(e => e.parentNode.matches('.ahead')) || all[0])([...document.querySelectorAll('#map .tile[data-slice]>button:first-child')].filter(e => inView(e))) : null, done: () => !mapped && cur >= 0 && !!now?.shape }],
    end: () => `<b>Back on the timeline, at “${name(now.slice || now.chapter?.name || now.at.slice || now.at.chapter)}”.</b> ${PRESS()} Fit to see the whole again.` },
  { id: 'find', name: 'Find anything', find: aWord, on: () => land ? `In ${regions.length > 2 ? `all ${regions.length}` : regions.length > 1 ? 'both' : 'the'} domain${regions.length > 1 ? 's' : ''}` : 'Names, fields, specs and notes',
    steps: [{ key: '/', say: x => `<b>${touch() ? 'Tap the magnifying glass' : `Press ${keycap('/')}`} and type a word,</b> such as “${esc(x.word)}”. It searches names, fields, specs and notes${land ? ', in every domain' : ''}.`, at: () => $('#find'), types: x => x.word,
      done: () => !$('#hits').hidden && $('#find').value.trim().length > 1 && !!$('#hits button') }],
    live: () => !$('#hits').hidden && !!$('#hits button'),                      // it goes on counting while one types
    end: () => { const hits = found($('#find').value), domains = new Set(hits.map(h => parseInt(h.at)).filter(i => i >= 0)).size; return `<b>${count(hits.length, 'hit')}${domains > 1 ? `, in ${domains} domains` : ''}.</b> Each says what it is and where it stands. ${touch() ? 'Tap one to go there.' : `${keycap('Enter')} goes to the first.`}`; } },
  { id: 'open', name: 'Go through what is open', panel: true, find: anOpenOne, on: x => (land ? `${x.region}, ` : '') + count(x.n, 'open point'),
    begin: x => anew(x.i),
    steps: [{ say: x => `<b>${PRESS()} ${innerWidth > 820 ? count(x.n, 'open point') : `${x.n} open`}.</b> These are the problems and questions that are still open${land ? ` in ${esc(x.region)}` : ''}.`, at: x => cur === x.i && now?.page !== 'points' ? $('#points') : null, done: x => cur === x.i && now?.page === 'points' },
      { say: () => `<b>${CLICK()} one that ends in ›.</b> The board shows where it belongs.`, at: () => now?.page === 'points' ? onPanel('ul [data-at]') : null, done: () => now?.page !== 'points' && past.at(-1)?.was?.page === 'points' },
      { say: () => `<b>${PRESS()} ‹</b> to go back to the list.`, at: () => past.at(-1)?.was?.page === 'points' ? onPanel('[data-do=back]') : null, done: () => now?.page === 'points' }],
    end: () => onPanel('.row.now') ? '<b>The one you came from is marked,</b> so you can go through them one by one.' : '<b>This is the list again,</b> so you can go through them one by one.' },
  { id: 'copy', name: 'Hand a slice to Claude', panel: true, whole: true, find: aSlice, on: x => x.title + (land ? `, in ${x.region}` : ''),
    begin: x => { anew(x.i); copied = null; },
    steps: [{ say: x => `<b>${CLICK()} “${name(x.title)}”.</b> A slice is a piece of the system that can be built by itself.`, at: x => cur === x.i && !mapped && !alone ? there(ruler.querySelector(`[data-slice="${x.k}"] span`)) : null, done: x => now?.page === 'slice' && now.slice === x.title && cur === x.i },
      { own: true, say: () => `<b>${PRESS()} Copy for Claude.</b> It copies all that is needed to build the slice, as text.`, at: x => now?.page === 'slice' && now.slice === x.title ? onPanel('[data-do=copy]') : null, done: x => copied?.slice === x.title }],      // own: it would replace what the one who presents has in the clipboard, and browsers want a click for it
    at: () => onPanel('[data-do=copy]'),
    end: x => {
      const all = `its fields${x.specs ? `, its ${count(x.specs, 'spec')}` : ''} and what it needs from other slices`;
      return tour.plays ? `<b>Copy for Claude copies all of it as text:</b> ${all}. Then you paste it in a chat, and say what to do.` : !copied.ok ? `<b>The browser has blocked copying here.</b> Elsewhere you get ${all}.` : `<b>Copied: ${all}.</b> Paste it in a chat, and say what to do.`;
    } },
];

/* Tours that somebody has written for this board (tours.py): a few stops, each an address and what to say there. They stand above the list, and `#tour--<title>` begins one. They ask for nothing, so nothing waits: *Next stop* goes on. */
const TOUR = 'tour'; let written = [];                                           // written: [{ id, name, stops: [{ link, says }] }]
const toursIn = text => text.split(/^## /m).slice(1).map(part => {
  const [title, ...lines] = part.split('\n').map(l => l.trim());
  return { id: `${TOUR}:${slug(title)}`, name: title, stops: lines.flatMap(l => { const [, link, says] = l.match(/^- (\S+?): (.+)$/) || []; return link ? [{ link, says }] : []; }) };
}).filter(f => f.stops.length);
function goStop(f, k, keys) {                                                   // to one of its stops: the board goes where the address leads, and the words come up under it
  const { link, says } = f.stops[k], begins = tour?.f !== f;
  makeWay(); panel.classList.toggle('peek', innerWidth <= 820);
  const there = link === 'landscape' ? (land ? openLand() : anew(0), true) : openLink(link, true);
  tour = { f, at: k, end: true, says: (there ? '' : '<b>This isn’t on the board any more.</b> ') + wire(says) };
  if (k === f.stops.length - 1) { tried.add(f.id); remember(); }
  sayWords(); hear(`${begins ? `${f.name}. ` : ''}${strip.firstChild.lastChild.textContent}`); if (tab === 'try') markTry();
  if (keys) focusOn(strip.querySelector(k < f.stops.length - 1 ? '.go' : '[data-try=all]'));
}
function byAddress(address) {                                                   // one that is no card's: a tour, or the list
  const link = address.toLowerCase(), f = written.find(f => link === `${TOUR}--${slug(f.name)}`); if (f) return goStop(f, 0);
  if (link !== TOUR && !link.startsWith(`${TOUR}--`)) return;
  openTry(); if (link !== TOUR) notice('The tour that this link leads to isn’t on this board any more.');
}

/* The words under the board, and what goes on while they are there. A tour is one feature at a time. Each frame asks whether its step has happened by now (look), so nothing in the page has to say so, whichever way it came about. */
const strip = $('#words'), tag = globalThis.document?.createElement('div'), tried = new Set();      // tag: the little sign on what to press. tried: the features that somebody has come to the end of. The browser keeps them; when they are gone, nothing is lost
let tour = null, offer = {}, copied = null, byKeys = false, hadList = false;       // tour: { f: the feature, with its example x, or a tour that somebody has written, with its stops; at: which of its steps, or stops; says: the words; end: whether they are its last; plays: whether the page goes through the list by itself; paused; wait, act: what the page does next, and in how many ms }. copied: the slice that was copied last, and whether the browser let it. byKeys: whether somebody uses the keyboard. hadList: whether the Contents stood there before it played
const NUMBER = 'No One Two Three Four Five Six Seven Eight Nine'.split(' '), allOf = () => offered().length > 2 ? `all ${NUMBER[offered().length].toLowerCase()}` : 'all';
function offered() {                                                            // what this board can show, each with its example. Only two of them depend on the window: the journey, and the timeline that Fit shows as a slice map
  const room = innerWidth - (innerWidth > 1729 ? 664 : innerWidth > 820 ? 372 : 0), key = `${innerWidth} ${near}`;      // room: for the board, beside the Contents and the panel (page.css)
  if (offer.key !== key) { const way = aJourney(room); offer = { key, all: TRY.map(f => ({ ...f, x: f.wide ? f.find(way) : (f.once ??= [f.find()])[0] })).filter(f => f.x) }; }
  return offer.all;
}
function drawTry() {
  const all = offered(), row = (what, title, small) => `<li><button type="button" class="row" ${what}><i></i><span>${title}<small>${small}</small></span></button></li>`;
  list.lastChild.innerHTML = (written.length ? `<div class="tries"><span>${written.length > 1 ? 'Tours' : 'A tour'} of this board</span></div><ul>${written.map((f, k) => row(`data-tour="${k}"`, name(f.name), count(f.stops.length, 'stop'))).join('')}</ul>` : '') +
    `<div class="tries"><span>${NUMBER[all.length]} thing${all.length > 1 ? 's' : ''} to try</span><button type="button" data-try="play"><span aria-hidden="true">▶</span> Play all</button></div><ul>${all.map(f => row(`data-try="${f.id}"`, f.name, name(f.on(f.x)))).join('')}</ul>`;
  markTry();
}
function markTry() {                                                            // which of them one is at, and which ones one has been through
  for (const b of list.querySelectorAll('.row:is([data-try],[data-tour])')) {
    const f = b.dataset.try || written[b.dataset.tour].id, i = b.firstChild, had = tried.has(f), here = tour?.f.id === f;
    i.textContent = had ? '✓' : ''; i.role = had ? 'img' : null; i.ariaLabel = had ? 'tried' : null;
    if (here) { b.setAttribute('aria-current', 'true'); if (!list.hidden) b.scrollIntoView({ block: 'nearest' }); } else b.removeAttribute('aria-current');
  }
}
function openTry(keys) {                                                        // the list, by the key ?, the address #tour, and *‹ All nine*
  if (tour?.plays) handOver();
  tab = 'try'; drawList(); showList(true);
  if (keys) focusOn(list.querySelector('.row[aria-current]') || list.querySelector('.row'));
}
function columns(plays, f) {                                                    // while it plays, the Contents and the panel step aside, but for the panel where that is what a feature shows
  const was = document.body.matches('.playing'); if (!plays && !was) return;
  if (plays && !was) hadList = !list.hidden;
  still(() => { document.body.classList.toggle('playing', plays); document.body.classList.toggle('bare', plays && !f.panel); });
  showList(!plays && hadList && wide());
}
function makeWay(plays = false, f) {                                            // whatever was going on before is over: there is room for the words, and for the board
  tour = copied = null; tag.remove(); $('#hits').hidden = true; $('#find').value = $('#said').textContent = ''; $('#find').blur();
  still(() => { strip.hidden = false; }); columns(plays, f); if (!wide()) showList(false);
}
function tryOut(f, plays = false) {                                             // the board goes to the example, and the words come up under it
  makeWay(plays, f);
  if (f.begin) { panel.classList.toggle('peek', innerWidth <= 820 && !f.whole); f.begin(f.x); }
  const me = tour = { f, at: 0, plays, says: '' }; let last;
  hear(`${f.name}. ${look()}`); if (tab === 'try') markTry();
  if (plays) { focusOn(strip.querySelector('button')); later(reading(), proceed); }
  const frame = t => { if (tour !== me) return; tick(Math.min(100, t - (last ?? t))); last = t; requestAnimationFrame(frame); };      // it stands still while nobody sees the page
  requestAnimationFrame(frame);
}
function endTour() { tour = null; tag.remove(); columns(false); still(() => { strip.hidden = true; }); if (tab === 'try') markTry(); }
function look() {                                                               // goes on once what the words say has happened; and back to the last step that one can do, when this one can't be done from where one is. Returns the words if they are others now
  const { f: { x, steps, end, live }, says } = tour;
  if (tour.end) { if (live?.()) tour.says = end(x); } else {
    while (steps[tour.at]?.done(x)) tour.at++;
    if (seat === null && steps[tour.at] && !can(steps[tour.at], x)) { const back = steps.findLastIndex((s, k) => k < tour.at && can(s, x)); if (back >= 0) tour.at = back; }      // not while the panel says what one points at
    if (steps[tour.at]) tour.says = steps[tour.at].say(x); else finish();
  }
  if (tour.says === says) return '';
  tour.fresh = true; sayWords();
  return strip.firstChild.lastChild.textContent;
}
function finish() {
  tour.end = true; tour.says = tour.f.end(tour.f.x);
  if (tour.f.x && !tour.plays) { tried.add(tour.f.id); remember(); if (tab === 'try') markTry(); }
}
const hear = words => { if (!words) return; const said = $('#said'), card = tour.heard === said.textContent ? '' : said.textContent; said.textContent = tour.heard = [card, words].filter(Boolean).join('. '); };      // for a screen reader: together with the card, if that has changed as well
const nextOne = () => { const all = offered(), k = all.findIndex(f => f.id === tour.f.id) + 1; return [...all.slice(k), ...all.slice(0, k)].find(f => !tried.has(f.id)); };
function sayWords() {
  const { f, plays, paused, end, says, at } = tour, stops = f.stops?.length, all = stops ? [] : offered(), last = stops ? at === stops - 1 : end && f.x && !plays && !nextOne(), more = stops ? `${at + 1} of ${stops}` : plays ? `${all.findIndex(o => o.id === f.id) + 1} of ${all.length}` : last ? `That was ${allOf()}` : '';
  strip.innerHTML ||= '<p></p><div><button type="button" data-try="back">Back</button><button type="button" class="go" data-try="go"></button><button type="button" data-try="all"></button><button type="button" class="plain" data-try="end" aria-label="Close">×</button></div>';
  const p = strip.firstChild, [before, go, back] = strip.lastChild.children;    // the buttons stay, or the keyboard's focus would go with them
  p.innerHTML = `<small>${name(f.name)}${more && ` · ${more}`}</small><span>${says}</span>`;
  before.hidden = !stops || !at;
  go.textContent = stops ? 'Next stop' : plays ? paused ? 'Go on' : 'Pause' : !end ? 'Show me' : f.x ? 'Next one' : 'Play again'; go.hidden = !!last;
  back.textContent = all.length > 2 ? `‹ ${capital(allOf())}` : '‹ The list'; back.hidden = plays;
  $('.stage').style.setProperty('--words', strip.offsetHeight + 'px');           // on a phone the zoom buttons stand over them
}
const can = ({ can, at }, x) => can ? can(x) : !!at(x), target = () => { const { f, at, end, plays } = tour; return (end ? plays && f.at?.() : can(f.steps[at], f.x) && f.steps[at].at(f.x)) || null; };
const reading = () => 1500 + 45 * strip.firstChild.textContent.length, later = (ms, what) => { tour.wait = ms; tour.act = what; };      // reading: for how long the words stay when it plays
function tick(passed) {
  hear(look());
  const { f, at, end, plays } = tour, el = target();
  if (tour.fresh) {                                                             // new words: what to press comes into view, and the keyboard's focus goes to it for whoever uses that. Never again after that, because the board is the reader's
    tour.fresh = false; if (el && !inView(el, true)) bring(el);
    const own = strip.querySelector('button:not([hidden])'), to = end ? !f.live && own : !f.steps[at].key && el?.closest('button') || gone() && own; if (byKeys && !plays && to) focusOn(to);
  }
  point(el && inView(el) ? el : null);
  if (tour.act && !tour.paused && (tour.wait -= passed) <= 0) { const what = tour.act; tour.act = null; what(); }
}
function bring(el) {
  const n = cur >= 0 && !mapped && [...d.cards, ...d.specs].find(n => n.dom === el), slice = !mapped && ruler.contains(el) && el.closest('[data-slice]');
  if (n || slice) reveal(n || heading(`[data-slice="${slice.dataset.slice}"]`), { lead: false, jump: true }); else el.scrollIntoView({ block: 'center', inline: 'nearest' });
}
function point(el) {                                                            // the sign stands over what to press; and under it where it would lie over the header or the words
  if (!el) return tag.remove();
  if (!tag.isConnected) { tag.id = 'here'; tag.ariaHidden = 'true'; document.body.append(tag); }
  const says = tour.f.steps[tour.at]?.key && !touch() ? 'or click here' : `${CLICK()} here`; if (tag.textContent !== says) tag.textContent = says;
  const r = el.getBoundingClientRect(), s = strip.getBoundingClientRect(), w = tag.offsetWidth, h = tag.offsetHeight, over = r.top - h - 9, under = over < $('header').offsetHeight || r.top >= s.bottom && over < s.bottom && r.left < s.right, mid = r.left + r.width / 2, x = Math.max(8, Math.min(innerWidth - w - 8, under ? mid - w / 2 : r.left - 4));
  const place = `left:${x}px;top:${under ? r.bottom + 9 : over}px;--at:${Math.max(12, Math.min(w - 12, (under ? mid : r.left + 14) - x))}px`;
  if (tag.place !== place) { tag.style.cssText = tag.place = place; tag.className = under ? 'under' : ''; }
}
function press({ key, types, at }, x) {                                         // as a reader would: the page takes it like any key or click. Returns whether there is more to type
  if (types) { const f = $('#find'), all = types(x), had = all.startsWith(f.value) ? f.value.length % all.length : 0; focusOn(f); f.value = all.slice(0, had + 1); f.dispatchEvent(new Event('input', { bubbles: true })); return had + 1 < all.length; }
  if (key) dispatchEvent(new KeyboardEvent('keydown', { key })); else at(x)?.click();
}
function proceed() {                                                            // presses what the words say, until that step is done; and when it plays, goes on from there
  const t = tour, { f, plays, at } = t, step = t.types || f.steps[at];
  if (t.end && !t.types) return plays ? playOn() : undefined;
  if (step.own && plays) { finish(); sayWords(); } else {
    t.types = press(step, f.x) && step; hear(look());                            // a word is typed to its end, also when there are hits before
    if (t.types) return later(130, proceed);
    if (t.at === at && !t.end && !step.own) { t.tries = (t.tries || 0) + 1; return t.tries < 20 ? later(900, proceed) : plays ? playOn() : undefined; }      // something is in its way: it doesn't press for ever
    t.tries = 0;
  }
  if (plays) later(reading(), proceed);
}
function playOn() {
  const all = offered(), next = all[all.findIndex(f => f.id === tour.f.id) + 1]; if (next) return tryOut(next, true);
  tryOut({ id: '', name: 'Play all', steps: [], begin: () => land ? openLand() : anew(cur), end: () => `<b>That was ${allOf()}.</b> Each stands in the list, to try it yourself.` }); if (wide()) openTry();
}
function showMe() {                                                             // does this step, once one has seen where. Whoever has gone elsewhere meanwhile is brought back, through what was done already
  const { f, at } = tour; if (tour.act) return;
  if (!can(f.steps[at], f.x)) { tour.at = 0; f.begin?.(f.x); look(); for (let n = 0; tour.at < at && n < 40; n++) { press(f.steps[tour.at], f.x); look(); } }
  tour.fresh = true; if (f.steps[tour.at]?.own) proceed(); else later(700, proceed);      // a browser lets the page copy only right after a click
}
function handOver() {                                                           // somebody has taken the board while it was playing: the words go on by hand
  Object.assign(tour, { plays: false, paused: false, act: null, end: tour.at === tour.f.steps.length });
  columns(false); sayWords();
}
const pause = () => { tour.paused = !tour.paused; sayWords(); };
const choose = what => what === 'play' ? tryOut(offered()[0], true) : tryOut(offered().find(f => f.id === what));      // a row of the list, or its *Play all*
function wireTry() {
  strip.addEventListener('click', e => {
    const what = e.target.closest('button')?.dataset.try;
    if (what === 'end') endTour();
    else if (what === 'back' || what === 'go' && tour.f.stops) goStop(tour.f, tour.at + (what === 'go' ? 1 : -1), !e.detail);
    else if (what === 'all') { endTour(); show(null); openTry(!e.detail); }
    else if (what) tour.plays ? pause() : !tour.end ? showMe() : tour.f.x ? tryOut(nextOne()) : choose('play');
  });
  const own = e => tour && e.isTrusted && !e.target.closest?.('#words,[data-try],[data-tour]'), take = () => { if (tour.plays) handOver(); else tour.act = null; };      // own: somebody has pressed something on the board, and not here
  addEventListener('click', e => { if (own(e)) take(); });
  addEventListener('click', e => { if (e.isTrusted && !e.detail) byKeys = true; }, true);      // a screen reader presses without a key
  addEventListener('pointerdown', () => { byKeys = false; }, true);
  addEventListener('keydown', e => {
    if (['Enter', ' ', 'Tab'].includes(e.key)) byKeys = true;
    if (e.key === ' ' && tour?.plays && own(e)) { e.preventDefault(); e.stopPropagation(); pause(); }
  }, true);
  addEventListener('keydown', e => {
    if (['ArrowLeft', 'ArrowRight', 'Escape', '/', '?'].includes(e.key) ? tour && e.isTrusted : e.key === 'Enter' && own(e)) take();
    if (e.key === '?' && !e.target.closest?.('.find')) { e.preventDefault(); byKeys = true; openTry(true); }
  });
}

globalThis.eventModel = { parse, build, trail, ends, strangers, looseEnds, arrows, assemble, links, otherEnds, needs, brief, slicesIn, screensOf, lay, place, says, named, saved, fingerprint, alarm, toursIn, journey, journeysOf, through, picture, story, fieldPath, area, whereTo, state: () => ({ m, g, T, now, regions }) };      // for tests
if (globalThis.document) start();
