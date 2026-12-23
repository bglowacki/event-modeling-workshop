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
const plain = s => s.replace(/^\?\?\? /, '');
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
const byHand = (m, t) => t?.caller && [t.role, t.caller].find(n => m.lanes.roles?.includes(n));      // the person who calls without a screen, if it is one: then it is no outside system
function build(m, home = new Map()) {
  const cards = [], arrows = [], slices = [], chapters = [], broken = [];
  const events = {}, views = {}, screens = {}, asked = {};
  const system = m.lanes.processors || 'System', outside = new Set(m.lanes.external || []);
  let col = -1, here = null, last = null, chapter;
  const add = (kind, title, lane, c, more) => {
    const n = { kind, name: title, lane, col: c, chapter, region: m.region, in: [], out: [], over: { in: [], out: [] }, ...more };
    cards.push(n); here?.push(n);
    return n;
  };
  const link = (a, b, more) => { const e = { a, b, ...more }; arrows.push(e); a.out.push(e); b.in.push(e); };
  const latest = (map, key, who) => { const n = map[key]?.at(-1); if (!n) broken.push({ who, text: `names “${key}”, which nothing earlier records` }); return n; };
  const laneOf = t => t.role || t.caller || system;
  const actor = (t, c) => {
    const title = t.placeholder || t.screen || t.caller || t.processor;
    const n = add(t.screen || t.placeholder ? 'screen' : t.caller ? 'caller' : 'processor', title, laneOf(t), c, { lines: t.fields, actions: t.actions, calls: t.calls, ghost: !!t.placeholder, person: byHand(m, t) });
    if (t.screen) screens[t.screen] = n;
    if (t.calls && !home.has(t.calls)) asked[t.calls] = n;                      // of a system without an outline we see no more than its answer; what another domain does with a call is on its own timeline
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
          else if (t.processor) last?.cards.filter(n => last.name === mo.slice && n.kind === 'event' && outside.has(n.lane)).forEach(n => link(n, from));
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
    const s = { ...sp, i, query: !!sp.side && sp.side !== 'command', run, given: part('given'), when: part('when'), then: part('then') };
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
      if (t?.calls) cross('calls', t.calls, '⚙ ' + (t.processor || '?'));
      if (t?.caller) {
        const what = mo.view || mo.command || t.fields?.[0] || '?', person = byHand(m, t);
        if (person) people.get(person).push({ what, ...at, call: true }); else cross(mo.view ? 'view' : 'command', t.caller, what);
      }
      if (t?.role && t.role !== m.lanes.processors && (t.screen || t.placeholder)) people.set(t.role, [...(people.get(t.role) || []), { what: t.screen || '??? ' + t.placeholder, ...at }]);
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
    const a = whose(from), b = whose(to); if (!a || !b) continue;               // a system without an outline here
    if (kind === 'call') meet(a.g.cards.filter(n => n.calls && whose(n.calls) === b), b.g.cards.filter(n => n.kind === 'caller' && !n.moment.view && whose(n.name) === a));
    else for (const { what, off } of items) if (!off.length) meet(sent(a, plain(what)), b.g.cards.filter(n => n.name === plain(what) && b.g.outside.has(n.lane) && whose(n.lane) === a));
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
    'Direct read': `${a} reads '${what}' straight from ${b}${at}; by the book, it would have a view of its own, fed by events from ${b}`,
  }[rule];
}
const lacks = ({ rule, from: a, to: b, what, of }) => ({                          // the same in the list under an arrow, where the event or call is already named
  'Event nobody sends': `${a} doesn’t record it`, 'Field nobody sends': `${a} doesn’t send its field “${what.slice(plain(of).length + 1)}”`, 'Call nobody takes': `nothing in ${b} has ${a} as its caller`, 'Call nobody makes': `nothing in ${a} calls ${b}` })[rule];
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

const PLACE = 25, SPLIT = 30, TRACK = 12, SIDE = 34, BOX = 220;                  // px between two arrows on a box's side, between two boxes, between two tracks, from a box to the first track beside it, and the width of a box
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
function place(plan, high, below = 0) {                                         // where exactly: high(name, arrows on its fuller side) is how tall a box is. Every box moves up or down to where its arrows run straightest, and each arrow gets its turns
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
    x[c] = right; right += BOX + (last ? n && SIDE + TRACK * n : Math.max(80, 2 * SIDE + TRACK * (n - 1)));
    const spare = last ? SIDE : (right - x[c] - BOX - TRACK * (n - 1)) / 2;
    for (const s of bent) s.x = x[c] + BOX + spare + s.track * TRACK;
  });
  cols.forEach((list, c) => { for (const b of list) if (b in boxes) at.set(boxes[b], { x: x[c], y: y.get(b) - h.get(b) / 2 - low, w: BOX, h: h.get(b) }); });
  const paths = [];
  links.forEach((l, i) => {
    const pts = []; order[i].forEach(s => { const from = x[s.c] + BOX, to = s.same ? from : x[s.c + 1]; pts.push([from, s.l - low], ...(s.x === undefined ? [] : [[s.x, s.l - low], [s.x, s.r - low]]), [to, s.r - low]); });
    const turned = order[i][0].p !== l.a; if (turned) pts.reverse();
    paths[l.way] = { pts: pts.filter((p, k) => !k || k === pts.length - 1 || !(p[1] === pts[k - 1][1] && p[1] === pts[k + 1][1])), side: turned && !order[i][0].same ? 'left' : 'right' };
  });
  let deep = Math.max(0, ...[...at.values()].map(b => b.y + b.h), ...paths.flatMap(p => p.pts.map(q => q[1])));
  const per = Math.max(cols.length, Math.floor((right + 40) / (BOX + 40)), Math.min(4, Math.ceil(Math.sqrt(apart.length)))), wide = Math.max(right, Math.min(per, apart.length) * (BOX + 40) - 40);
  for (let i = 0; i < apart.length; i += per) {                                 // what nothing crosses to or from stands in rows of its own underneath
    const row = apart.slice(i, i + per), up = deep + (deep ? 44 : 0), from = (wide - row.length * (BOX + 40) + 40) / 2;
    row.forEach((n, k) => { at.set(n, { x: from + k * (BOX + 40), y: up, w: BOX, h: high(n, 0) }); });
    deep = up + Math.max(...row.map(n => at.get(n).h));
  }
  const shift = (wide - right) / 2; if (shift) { for (const b of boxes) at.get(b).x += shift; for (const p of paths) for (const q of p.pts) q[0] += shift; }
  return { at, paths, w: wide, h: deep };
}

/* ---------- 5. What lights up ----------
   A shape is { lit: Map(card → 'core' | 'far'), lines: [{ a, b, kind }], steps: [card], tags, chips, specs }. A journey can run through several domains. It also has
   legs: its steps, a stretch in one domain after another; enters: card → the step where a stretch comes in; offers: card → what the reader can pick from there. */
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
      const own = follow(from, dir), leg = { from, via: (dir === 'in' ? 'to ' : 'from ') + cards[0].region, steps: inTime(own) }, more = onward(own, dir);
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
const board = $('#board'), ruler = $('#ruler'), scroll = $('#scroll'), panel = $('#panel');      // ruler: the names of the workflows and slices, over the board
let regions = [], missing = [], loose = [], cur = 0, m, g, T, zoom = 1, now = null, past = [], whole, labels = [];      // cur: the domain whose timeline is shown, or -1 for the Landscape. missing: the domains whose outline can't be had

function draw() {
  const row = i => 1 + i, cells = {}, columns = `repeat(${g.cols},168px)`, away = (l, i) => g.outside.has(l) && !(i < g.top.length && m.lanes.roles.includes(l));      // a person can be called like an outside system, and is none
  const edges = last => g.chapters.slice(1).map(c => `<div class="edge" style="grid-area:1/${c.from + 1}/${last}"></div>`).join('');      // where the next workflow starts
  for (const n of g.cards) (cells[n.col + '|' + n.row] ??= []).push(n);
  Object.assign(board.style, { width: '', height: '', gridTemplateColumns: columns });
  ruler.style.gridTemplateColumns = columns;
  ruler.innerHTML =
    g.chapters.map((c, i) => `<div class="chapter" style="grid-area:1/${c.from + 1}/2/${c.to + 2}"><button type="button" data-chapter="${i}">${esc(c.name)}</button></div>`).join('') + edges(3) +
    g.slices.map((s, i) => `<button type="button" class="slice" data-slice="${i}" style="grid-area:2/${s.from + 1}/3/${s.to + 2}"><span>${name(s.name)}${s.status ? `<small>${{ planned: '○ ', 'in progress': '◐ ', done: '● ' }[s.status] || ''}${esc(s.status)}</small>` : ''}</span></button>`).join('');
  board.innerHTML =
    g.lanes.map((l, i) => `<div class="band" style="grid-row:${row(i)}"></div><div class="lane" style="grid-row:${row(i)}">${esc(l)}${away(l, i) ? ' (outside)' : ''}</div>`).join('') + edges(row(g.lanes.length)) +
    Object.values(cells).map(list => `<div class="cell${list[0].row < g.top.length ? ' top' : list[0].lane === NOTES ? '' : ' data'}" style="grid-area:${row(list[0].row)}/${list[0].col + 1}">${list.map(cardHtml).join('')}</div>`).join('') +
    uniq(g.specs.map(s => s.run).filter(Boolean)).map(s => `<div class="cell specs" style="grid-area:${row(g.lanes.lastIndexOf(SPECS))}/${s.from + 1}/auto/${s.to + 2};grid-template-columns:repeat(${s.to - s.from + 1},168px)">${g.specs.filter(x => x.run === s).map(specHtml).join('')}</div>`).join('') +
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

const boxOf = dom => { let x = 0, y = 0, el = dom; while (el && el !== board && el !== ruler) { x += el.offsetLeft; y += el.offsetTop; el = el.offsetParent; } const w = dom.offsetWidth, h = dom.offsetHeight; return { x, y, w, h, cx: x + w / 2, cy: y + h / 2 }; };
function measure() {                                                            // the browser lays the cards out, so nothing in the model says where one sits
  if (cur < 0) return measureLand();
  for (const n of [...g.cards, ...g.specs]) if (n.dom) n.box = boxOf(n.dom);
  whole = { w: Math.max(board.offsetWidth, ruler.offsetWidth), h: ruler.offsetHeight + board.offsetHeight, top: ruler.offsetHeight };      // a workflow that is still empty has a name right of all cards
  labels = [...board.querySelectorAll('.lane')].map(el => ({ el, from: 0, room: 1e9 })).concat([...ruler.querySelectorAll('.chapter button,.slice span')].map(el => ({ el, from: el.parentNode.offsetLeft - 14, room: el.parentNode.offsetWidth - el.offsetWidth })));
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
      const lane = g.cards.filter(n => n.row === to.row && n.box).map(n => n.box);
      const rail = up ? (to.row < g.top.length ? b.y + b.h : Math.max(...lane.map(l => l.y + l.h))) + R : Math.min(...lane.map(l => l.y)) - R;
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
  pin(); stick();
}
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
  $('#size').classList.toggle('lit', !!shape);
  if (cur < 0) return lightLand(shape);
  $('#size').classList.toggle('run', !!run);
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
  ruler.querySelectorAll('.slice').forEach(s => s.classList.toggle('on', !!pinned && now.slice === g.slices[s.dataset.slice].name));
  $('#lines').innerHTML = shape ? tip('hl', 'var(--ink)') + shape.lines.filter(e => here(e.a)).map(e => path(e, e.kind, 'hl', place.get(e.b) ?? 0)).join('') : '';
}

/* ---------- 7. The Landscape ----------
   What a board of several domains opens on: a box for each, with the names of its people, one for each system without an outline here, and arrows() between them. Ours, not Event Modeling's, and worked
   out from the outlines: nothing is placed by hand. The timelines stay the model. */
const UNREAD = 'outline can’t be read';
let land;                                                                       // { boxes, ways, plan } on a board of several domains: ways are the arrows, each with its two boxes and what is drawn of it
function landscape() {
  const names = regions.map(r => r.m.region), [third] = strangers(regions.map(r => r.e)), all = arrows(regions.map(r => r.e)), home = homes(regions.map(r => r.e)), plan = lay(uniq([...names, ...missing.flatMap(r => r.region || []), ...all.flatMap(w => [w.from, w.to])]), all), order = [...plan.cols.flat().filter(x => x in plan.boxes).map(x => plan.boxes[x]), ...plan.apart];
  const boxes = order.map(name => { const i = names.indexOf(name), { m, g, e } = regions[i] || {}; return { name, i, third: third.includes(name), notes: [], people: [...e?.people || []].map(([who, at]) => ({ who, late: at.every(p => p.mark) })), about: m ? `${count(m.workflows.length, 'workflow')}, ${count(uniq(g.slices.map(s => s.name)).length, 'slice')}` : missing.some(r => r.region === name || r.parts?.includes(name)) ? UNREAD : third.includes(name) ? 'third party' : 'not modeled here' }; });      // a third party only when an outline says so: nothing is guessed
  const note = (name, type, text, go) => boxes.find(b => b.name === (home.get(name)?.region || name)).notes.push({ type, text: `! ${type}: ${text}`, go });
  for (const [i, r] of regions.entries()) {                                     // what is wrong inside a domain is said on its box, first of all: its own timeline is out of sight here
    if (r.unsaved) note(r.m.region, 'Unchecked', 'changed without the save that checks it. Something may be missing or lead nowhere', `${i}|`);
    if (r.g.broken.length) note(r.m.region, 'Doesn’t add up', `${count(r.g.broken.length, 'line')} of its outline ${r.g.broken.length === 1 ? 'names' : 'name'} what isn’t there`, `${i}|`);
  }
  for (const x of loose) {                                                      // and so is what doesn't fit and no arrow can carry
    if (x.rule === 'Direct read') note(x.from, 'Gap', says(x).slice(x.rule.length + 2), cardAt(x, x.to));
    for (const n in x.names) note(n, 'Naming', says(x));
  }
  return { boxes, plan, ways: all.map(w => ({ ...w, from: boxes.find(b => b.name === w.from), to: boxes.find(b => b.name === w.to), late: w.items.filter(x => x.planned).length, off: w.items.filter(x => x.off.length).length })) };
}
function cardAt({ what, slice }, region) {                                      // the card that stands for an event or a call on a domain's timeline, or, for what only a scenario tells, the first of its slice: "2|event-order-placed"
  const i = regions.findIndex(r => r.m.region === region), cards = regions[i]?.g.cards || [], named = cards.filter(n => n.name === plain(what.replace(/^⚙ /, '')) && isEdge(n));
  const n = named.find(n => n.slice === slice) || named[0] || cards.find(n => n.slice === slice);
  return n && `${i}|${n.id}`;
}
const wayTitle = w => w.kind === 'event' ? `${w.from.name} → ${w.to.name}` : `${w.from.name} calls ${w.to.name}`;
const amount = w => count(w.items.length, w.kind) + (w.late ? `, ${w.late < w.items.length ? w.late + ' ' : ''}planned` : '');

function drawLand() {
  const boxHtml = (b, r) => `<div class="box${b.third ? ' third' : b.i < 0 ? ' bare' : ''}" data-box="${r}"><button type="button">${name(b.name)}<small>${esc(b.about)}</small>${uniq(b.notes.map(n => n.type)).map(type => `<em>! ${type}</em>`).join('')}</button>` +
    (b.people.length ? `<div class="folk" role="group" aria-label="People">${b.people.map(p => `<button type="button" class="who${p.late ? ' late' : ''}" data-who="${esc(p.who)}">${name(p.who)}</button>`).join('')}</div>` : '') + '</div>';
  const sumHtml = (w, i) => {                                                   // how many, where the arrow starts
    const n = w.items.length;
    return `<button type="button" class="sum ${w.kind}${w.late === n ? ' late' : ''}${w.off ? ' off' : ''}" data-way="${i}" aria-label="${esc(wayTitle(w))}: ${amount(w)}${w.off ? `, ${w.off} without a match` : ''}"><span>${n}${w.late && w.late < n ? ` (${w.late} ○)` : ''}</span>${w.off ? '<i>!</i>' : ''}</button>`;
  };
  board.style.gridTemplateColumns = '';
  board.innerHTML = '<p class="key"><b>Landscape</b>, an extension of Event Modeling<br><span>events taken in</span><span class="call">calls</span><span class="late">○ planned</span><span class="off"><i>!</i> no match</span></p>' +
    land.boxes.map(boxHtml).join('') + land.ways.map(sumHtml).join('') + '<svg id="ways"></svg>';
  board.querySelectorAll('.box').forEach((el, r) => { land.boxes[r].dom = el; });
  board.querySelectorAll('.sum').forEach((el, i) => { land.ways[i].sum = el; });
  measure();
}
function measureLand() {                                                        // the browser says how tall each box is, place() where it goes
  const OUT = 13, EDGE = 28, key = board.querySelector('.key');                   // a count stands this far out of its box, and a wide one grows into it
  for (const b of land.boxes) Object.assign(b.dom.style, { width: BOX + 'px', minHeight: '', paddingInline: Math.max(12, ...land.ways.filter(w => w.from === b).map(w => w.sum.offsetWidth - OUT + 5)) + 'px' });
  const { at, paths, w, h } = place(land.plan, (n, arrows) => { const el = land.boxes.find(b => b.name === n).dom; el.style.minHeight = Math.max(64, arrows * PLACE + 14) + 'px'; return el.offsetHeight; });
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
const fitLand = (least = 0) => { setZoom(Math.max(least, Math.min(1, scroll.clientWidth / whole.w, scroll.clientHeight / whole.h))); };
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
    return head('', b.i < 0 ? capital(b.about) : 'Domain', b.name) + (b.third ? '' : b.i < 0 ? `<p>${b.about === UNREAD ? 'Its outline can’t be read' : 'It has no outline on this board'}, so this is only what the others say about it.</p>` : `<div class="walk"><span>${esc(b.about)}</span><button type="button" data-do="open">Open timeline</button></div>`) +
      b.notes.map(n => n.go ? `<button type="button" class="note problem" data-go="${esc(n.go)}">${esc(n.text)}</button>` : `<div class="note problem">${esc(n.text)}</div>`).join('') + (mine.map(w => `<h3 class="way ${w.kind}">${esc(wayTitle(w))}<q>${amount(w)}</q></h3>` + crossing(w, b)).join('') || '<p>Nothing crosses its edge.</p>');
  },
  who() {                                                                       // the same name in two domains is the same person: names are taken as they are
    const row = (r, i) => { const at = r.at.filter(p => p.slice); return `<li><button type="button" class="row" data-go="${i}|${r.card.id}"><b>${name(r.what)}</b>${at.length || r.call ? `<small>${esc([slicesOf(at), r.call && 'without a screen'].filter(Boolean).join(' · '))}</small>` : ''}</button></li>`; };
    const { boxes } = now.shape;
    return head('', 'Person', now.who) + (boxes.length > 1 ? `<p>One name in ${boxes.length} domains, taken for the same person.</p>` : '') + boxes.map(({ name: domain, i }) => { const rows = screensOf(regions[i], now.who); return `<h3 class="in">${name(domain)}</h3>` + uniq(rows.map(r => r.wf)).map(wf => `<p class="flow">${esc(wf)}</p><ul>${rows.filter(r => r.wf === wf).map(r => row(r, i)).join('')}</ul>`).join(''); }).join('');
  },
  way() { return head(now.way.kind === 'call' ? 'command' : 'event', amount(now.way), wayTitle(now.way)) + crossing(now.way); },
  land() {
    const go = (i, text) => `<li><button type="button" class="row" data-go="${i}|"><b>${name(regions[i].m.region)}</b> ${esc(text)}</button></li>`;
    return '<div class="top"><div><h2>Landscape</h2></div><button type="button" class="plain" data-do="close" aria-label="Close">×</button></div><p>How the domains of this board talk to each other and to systems without an outline here, and who works in each, worked out from their outlines. An extension of Event Modeling: the timelines are the model.</p>' +
      block('Not checked', [...missing.map(r => `<li class="row"><b>${name(r.region || r.file)}</b> ${UNREAD}</li>`), ...regions.flatMap((r, i) => r.unsaved ? [go(i, 'changed without the save that checks it')] : [])]) +
      block('Doesn’t add up', regions.flatMap((r, i) => r.g.broken.map(b => go(i, `${b.who} ${b.text}`)))) +
      (block('Without a match in the other domain', loose.map(x => { const [rule, text] = says(x).split(/: (.*)/s), go = !x.names && cardAt({ what: x.of, slice: x.slice }, x.rule === 'Call nobody takes' ? x.from : x.to); return go ? `<li><button type="button" class="row" data-go="${esc(go)}"><b>${rule}</b> ${esc(text)}</button></li>` : `<li class="row"><b>${rule}</b> ${esc(text)}</li>`; })) || `<p>Every end ${missing.length ? 'that can be checked ' : ''}matches.</p>`);
  },
  card() {
    const n = now.at, els = isData(n) ? [n.name] : uniq(n.in.filter(e => e.a.kind === 'view').map(e => e.a.name));
    const mine = !isData(n) ? [] : g.specs.filter(s => n.kind === 'event' ? s.names.has(n.name) : s.query === (n.kind === 'view') && (s.names.has(n.name) || s.run?.cards.includes(n)));
    return head(n.ghost ? 'ghost' : n.kind, (n.person === n.name ? 'Person' : LABEL[n.kind]) + (n.slice ? ' · ' + n.slice : ''), n.name) + walk() + otherEnd(n) + '<div class="more">' +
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
      block('Slices', own.map(s => `<li><button type="button" class="row" data-slice="${g.slices.findIndex(x => x.name === s && x.chapter === c.name)}">${esc(s)}<small>${esc(g.slices.find(x => x.name === s && x.status)?.status)}</small></button></li>`)) + '</div>';
  },
  points() {
    const bare = s => esc(s.replace(/^[?!] /, '')), notes = k => [...g.wide.filter(f => (f.kind || 'problem') === k).map(f => `<li class="row">${bare(f.text)}<small>The whole model</small></li>`),
      ...g.cards.filter(n => n.kind === k).map(q => `<li><button type="button" class="row" data-card="${(q.about || q).id}">${bare(q.name)}<small>${esc((q.about || q.of).name)}</small></button></li>`)];
    const fields = list => list.map(x => `<li><button type="button" class="row" data-el="${esc(x.el)}" data-field="${esc(x.field)}"><b>${esc(x.field)}</b> on ${name(x.el)}${x.why || x.by ? `<small>${esc(x.why || 'by ' + x.by)}</small>` : ''}</button></li>`);
    const orphans = g.cards.filter(n => n.kind === 'event' && !g.outside.has(n.lane) && !n.in.some(e => e.a.kind === 'command')).length;
    const to = (n, text) => `<li><button type="button" class="row" data-card="${n.id}">${name(text)}</button></li>`, own = regions[cur].e, others = regions.filter(r => r.m !== m);
    const away = others.flatMap(r => r.e.crosses.filter(x => x.kind === 'event' && own.names.includes(x.other) && own.records.has(plain(x.what))).map(x => `<li class="row">${name(plain(x.what))} → ${esc(r.m.region)}</li>`));
    const callers = g.cards.filter(n => n.kind === 'caller' && !n.person && !(n.in.length && others.some(r => r.e.names.includes(n.name))));      // a domain of this board that reads a view of ours is listed above, not here
    const off = loose.filter(x => touches(x, m.region)).map(x => {              // it leads to the card that names the other domain, when that card is on this one's timeline
      const [rule, text] = says(x).split(/: (.*)/s), here = !x.names && m.region === (rule === 'Call nobody takes' ? x.from : x.to), n = here && g.cards.find(n => n.slice === x.slice && isEdge(n) && `${plain(x.what).replace(/^⚙ /, '')}.`.startsWith(`${n.name}.`));
      return n ? `<li><button type="button" class="row" data-card="${n.id}"><b>${rule}</b> ${esc(text)}</button></li>` : `<li class="row"><b>${rule}</b> ${esc(text)}</li>`;
    });
    return '<div class="top"><div><h2>Open points</h2></div><button type="button" class="plain" data-do="close" aria-label="Close">×</button></div>' +
      (regions[cur].unsaved ? '<div class="note problem">! Unchecked: changed without the save that checks it. Something may be missing, or lead nowhere in ways this page can’t see.</div>' : '') +
      block('Doesn’t add up', g.broken.map(b => `<li class="row"><b>${esc(b.who)}</b> ${esc(b.text)}</li>`)) + block('Without a match in the other domain', off) +
      block('Only in specs, not on the timeline', g.loose.map(l => `<li><button type="button" class="row" data-spec="${l.specs[0].i}"><b>${name(l.name)}</b><small>${esc(l.specs.map(s => s.title).join(', '))}</small></button></li>`), '<p>Fine for an outcome that happens only sometimes. After a rename, it is the old name.</p>') + block('Fields with no source', fields(T.gaps)) + block('Problems', notes('problem')) + block('Questions', notes('question')) +
      block('Values that start inside the system', fields(T.born), '<p>No command and no earlier event in the specs carries these. Fine for an id or a time the system makes; otherwise something is missing.</p>') +
      block('Crosses the edge of this domain', [...g.cards.filter(n => n.kind === 'event' && g.outside.has(n.lane)).map(n => to(n, `${n.lane} → ${n.name}`)), ...g.cards.filter(n => n.calls).map(n => to(n, `⚙ ${n.name} → ${n.calls}`)),
        ...callers.map(n => to(n, n.in.length ? `${n.in[0].a.name} → ${n.name}` : `${n.name} → ${n.out[0]?.b.name || n.lines?.[0] || '?'}`)), ...uniq(away)]) +
      (orphans ? `<h3>Dashed arrows</h3><p>${orphans} of our events have no command yet.</p>` : '') + block('Last changes', (m.log || []).map(l => `<li class="row">${esc(l)}</li>`)) + '<button type="button" class="wide" data-do="model">Copy the whole model</button>';
  },
};

/* ---------- 9. The Contents ----------
   The board as a list, in a column beside it: the workflows with their slices, every journey by who starts it, the specs by slice. A row leads to its place, on whichever domain's timeline that is. */
const TABS = { workflows: 'Workflows', journeys: 'Journeys', specs: 'Specs' }, MARK = { planned: '○', 'in progress': '◐', done: '●' };
let list, tab, wanted, inPart = null;                                           // wanted: whether it stands beside the board on a wide window; on a narrow one it lies over the board, until something is picked
const folds = new Map();                                                        // domain → whether its part is open, once that was said
const wide = () => innerWidth >= 1280, starts = i => regions[i].starts ??= journeysOf(regions[i].g);
const entry = (at, text, { status, small, refused, lead } = {}) => `<button type="button" class="row${lead ? ' lead' : ''}" data-at="${at}">${MARK[status] ? `<i title="${status}">${MARK[status]}</i>` : ''}<span>${name(text)}${small ? `<small>${esc(small)}</small>` : ''}${refused ? ' <em class="no">refused</em>' : ''}</span></button>`;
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
  const all = regions.map((r, i) => parts[tab](r, i).join('')), few = all.join('').split('data-at=').length <= 60;
  list.querySelectorAll('[data-tab]').forEach(b => b.setAttribute('aria-pressed', b.dataset.tab === tab));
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
function mark(fresh) {                                                          // the list follows the board. A domain's part unfolds when its timeline is entered, and is left alone after that
  if (!list) return;
  const i = cur < 0 ? now?.box?.i ?? -1 : cur, part = list.querySelector(`[data-part="${i}"]`), came = i !== inPart, on = rowsOf(now).map(at => list.querySelector(`[data-at="${at}"]`)).filter(Boolean);
  list.querySelectorAll('[aria-current]').forEach(b => b.removeAttribute('aria-current'));
  on.forEach(b => b.setAttribute('aria-current', 'true'));
  inPart = i;
  if (came && part && cur >= 0) { unfold(part, true); part.open = true; }
  const to = on.find(b => b.offsetHeight && !b.closest('details:not([open])')) || (came || fresh) && part, box = list.lastChild; if (!to || list.hidden) return;
  const r = to.getBoundingClientRect(), p = box.getBoundingClientRect();
  if (to === part ? r.top > p.top + p.height / 2 || r.bottom < p.top : r.top < p.top + 40 || r.bottom > p.bottom) box.scrollTop += r.top - p.top - (to === part ? 0 : 60);
}
function showList(open) {                                                       // the board stays where it is while the column comes and goes
  const from = scroll.getBoundingClientRect().left;
  list.hidden = !open; $('#toc').setAttribute('aria-expanded', open);
  const by = whole ? scroll.getBoundingClientRect().left - from : 0;
  if (by && cur < 0) fitLand(.6); else scroll.scrollLeft += by;
  if (open) mark(true);
}
function goTo(at) {
  const [i, kind, k] = at.split('|');
  if (!wide()) showList(false);
  if (+i !== cur) openRegion(+i);
  show(kind === 'journey' ? views.journey(starts(cur)[k]) : views[kind](g[{ chapter: 'chapters', slice: 'slices', spec: 'specs' }[kind]][k]), { lead: true });
}

/* ---------- 10. What people do ---------- */
let shut = false;                                                               // closed by hand: it stays closed until the points button or a click on something opens it
const rest = () => innerWidth > 820 && !shut ? pages[cur < 0 ? 'land' : 'points']() : '';      // while nothing is pointed at
function show(next, how = {}) {                                                 // next: one of the views below, or null. how: whether to keep the way back to what is shown now, and what reveal() asks
  settle(); seat = null; notice();
  past = how.keep && now?.shape ? [...past, now] : [];
  now = next;
  panel.innerHTML = now ? pages[now.page]() : rest();
  panel.scrollTop = 0;
  light(now?.shape, true);
  if (now?.at || now?.sp) requestAnimationFrame(() => reveal(now?.at || now?.sp, how));      // a spec of a slice that has no cards yet: to the spec itself
  remember(); mark();
}
const close = () => { if (!now?.shape) shut = true; show(null); };                // closing a card goes back to the open points; closing those leaves the panel shut
const view = (page, shape, i, more) => ({ page, shape, i, at: shape.steps[i], ...more });
const heading = q => ({ box: { ...boxOf(ruler.querySelector(q)), y: 0, h: 0 } });      // where to go for a slice or a workflow without cards: to its name, at the board's top edge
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
    return view('slice', shape, Math.max(0, shape.steps.findIndex(n => s.cards.includes(n))), { slice: s.name, status: s.status, run: s, id: s.id, ...(empty && { at: heading(`[data-slice="${g.slices.indexOf(s)}"]`) }) });
  },
  journey: ({ start, first }) => { const shape = journey(g, first); return view('card', shape, shape.steps.indexOf(start)); },
  chapter: c => { const shape = together(g.cards.filter(n => n.chapter === c.name && n.lane !== NOTES)); return view('chapter', shape, 0, { chapter: c, id: c.id, ...(!shape.steps.length && { at: heading(`[data-chapter="${g.chapters.indexOf(c)}"]`) }) }); },
  id: id => { const n = g.cards.find(n => n.id === id), s = g.specs.find(s => s.id === id); return n ? views.card(n) : s && views.spec(s); },
};
function step(i) {
  if (!now?.shape?.steps[i]) return;
  if (now.page === 'slice' || now.page === 'chapter') { past = [...past, now]; now = { ...now, page: 'card', id: undefined }; }
  now.i = i; now.at = now.shape.steps[i]; notice();
  const away = now.at.region !== m.region, kept = [now, past];
  if (away) { openRegion(regions.findIndex(r => r.m.region === now.at.region)); [now, past] = kept; }      // the walk goes on in another domain: that timeline comes up, and the walk stays
  const y = panel.scrollTop; panel.innerHTML = pages[now.page](); panel.scrollTop = y;
  const r = panel.querySelector('.now')?.getBoundingClientRect(), p = panel.getBoundingClientRect();
  if (r) panel.scrollTop += r.bottom > p.bottom ? Math.min(r.bottom - p.bottom + 14, r.top - p.top - 14) : r.top < p.top ? r.top - p.top - 14 : 0;
  light(now.shape); reveal(now.at, { jump: away }); remember(); mark();
}
function pick(what) {                                                           // the same walk, now through the command that was picked for a call, or back through the ⚙; and the step into it
  const { start, picks, offers } = now.shape, into = now.at.over[offers.get(now.at).dir].find(n => callAt(n) === what);
  now.shape = journey(regions.find(r => r.m.region === start.region).g, start, new Map([...picks, [now.at, what]]));
  step(now.shape.enters.get(into));
}
let wait = [], seat = null;
function peek(next, fill = true) {                                              // pointing at something lights it and, after a moment, describes it; pointing away brings back what is pinned
  settle();
  wait = [setTimeout(() => light((next || now)?.shape), next ? 40 : 90), fill && (now || !shut) && setTimeout(() => {
    const kept = [now, past];
    if (next) { seat ??= panel.scrollTop; [now, past] = [next, []]; }
    panel.innerHTML = now ? pages[now.page]() : rest();
    [now, past] = kept;
    panel.scrollTop = next ? 0 : seat ?? panel.scrollTop;
    if (!next) seat = null;
  }, 140)];
}
const settle = () => wait.forEach(clearTimeout);

const litHere = () => [...now?.shape?.lit || []].filter(([n, k]) => k === 'core' && n.region === m.region).map(([n]) => n);
/* Brings a card into view, and moves the board no more than that takes: down only for what doesn't fit from its top edge, sideways only for what isn't in view.
   lead: all that is lit is to be in view, as for a slice, a workflow, and whatever was picked from the Contents. Where there is no room for that, it starts at the left: what follows matters more than what came before.
   link: seen from the timeline's start, so that a link always shows the same. On a board of one domain the browser goes to a linked card by itself, and further than it takes. */
function reveal(n, { lead = ['slice', 'chapter'].includes(now?.page), link, jump } = {}) {
  if (!n?.box) return;
  pin();
  const z = zoom, w = scroll.clientWidth / z, h = scroll.clientHeight / z, all = lead ? uniq([n, ...litHere()]) : [n], buttons = $('.zoom');
  const right = o => o.box.x + o.box.w + RING, low = o => whole.top + o.box.y + o.box.h + 20 * (now?.shape?.chips?.get(o)?.length || 0) + RING;      // where a card ends, with its ring, and with the values that hang under it
  const inside = o => o.box.x - RING >= x && right(o) <= x + w, room = o => right(o) > x + buttons.offsetLeft / z ? buttons.offsetTop / z : h;      // whether it is in view sideways; and how far down it can be seen, because the zoom buttons lie over a corner
  const most = o => whole.top - cover / z + o.box.y - TAG;                       // how far down the board can go until the names cover it
  const down = (list, end) => {                                                 // where the board has to stand for these: as it is, if they are in view. When there's no room for them all, the one card counts
    const least = some => Math.max(0, ...some.map(o => low(o) - end(o))), to = least(list);
    return list.every(o => y >= low(o) - end(o) && y <= most(o)) ? y : list.every(o => to <= most(o)) ? to : Math.max(0, Math.min(least([n]), most(n)));
  };
  const y = link ? 0 : scroll.scrollTop / z; let x = link ? 0 : scroll.scrollLeft / z, top = down(all, () => h);
  if (!all.every(o => inside(o) && low(o) <= top + room(o))) {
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
let near, fitted;                                                               // the zoom that timelines open with: the last one set by hand. The Landscape always opens as large as fits the window
function zoomTo(z, mx, my) {                                                    // by hand. What Fit picks is for the one timeline, and so is zooming in from there, until it's as large as before
  setZoom(z, mx, my);
  if (cur >= 0 && (!fitted || zoom >= near)) { near = zoom; fitted = false; }
}
function fit() {                                                                // everything lit, or the whole board, under the names
  if (cur < 0) return fitLand();
  const lit = litHere(), b = (lit.length ? lit : [...g.cards, ...g.specs]).map(n => n.box).filter(Boolean);
  const x1 = Math.min(...b.map(o => o.x)), x2 = Math.max(...b.map(o => o.x + o.w)), y1 = Math.min(...b.map(o => o.y)) - 20, y2 = Math.max(...b.map(o => o.y + o.h)) + 40;
  setZoom(Math.min(1.1, (scroll.clientWidth - 40) / (x2 - x1), (scroll.clientHeight - 40) / (y2 - y1 + whole.top)));
  scroll.scrollLeft = (x1 + x2) / 2 * zoom - scroll.clientWidth / 2; scroll.scrollTop = ((y1 + y2) / 2 + whole.top) * zoom - (scroll.clientHeight + cover) / 2;
  fitted = true;
}
const KEY = 'event-model-view';
const here = () => { const at = now?.id || now?.at?.id; return land && cur >= 0 ? area(m.region) + (at ? '--' + at : '') : at || ''; };      // the address of what is shown: on a board of several domains, at least the timeline's
function remember() {                                                           // a board of one domain also comes back to it on the next visit; one of several opens on its Landscape
  const link = here();
  try { localStorage.setItem(KEY, JSON.stringify({ link: land ? undefined : link || undefined, near, list: wanted, tab })); if (link || land) history.replaceState(null, '', '#' + link); } catch {}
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
  if (to.box && land) openLand(land.boxes.find(b => b.name === to.box));
  else if (to.i >= 0) { if (to.i !== cur || !g || !to.thing) openRegion(to.i); show(to.thing ? views[to.page](to.thing) : null, { link: true }); }
  if (!quiet) notice(to.said);
  return to.i >= 0 || !!(to.box && land);
}
function notice(text) {                                                         // a line over the board for whoever came by a link; it goes with the next thing they open
  $('#notice').innerHTML = text ? `<p>${esc(text)}<button type="button" class="plain" aria-label="Close">×</button></p>` : '';
}
function level(i) {                                                             // the Landscape, or a domain's timeline
  cur = i; zoom = i < 0 ? 1 : near; fitted = false; now = null; past = [];
  document.body.classList.toggle('land', i < 0);
  scroll.setAttribute('aria-label', i < 0 ? 'Landscape of the domains' : 'Event model timeline');
}
function openLand(from) {                                                       // coming out of a timeline, its box is lit
  level(-1);
  $('#title').textContent = regions.map(r => r.m.project).find(Boolean) || 'Event model';
  const n = missing.length + loose.length + regions.reduce((n, r) => n + !!r.unsaved + r.g.broken.length, 0);
  $('#points').innerHTML = `${n} open<span> point${n === 1 ? '' : 's'}</span>`;
  panel.innerHTML ||= rest(); drawLand(); fitLand(.6);                                        // small enough to see it all, never too small to read
  scroll.scrollTo(0, 0); show(from ? views.box(from) : null);
}
function openRegion(i) {                                                        // a timeline, at its start and with nothing lit
  level(i); ({ m, g, T } = regions[i]);
  $('#title').innerHTML = regions.length > 1 ? `<select id="region" aria-label="Domain">${regions.map((r, n) => `<option value="${n}"${n === i ? ' selected' : ''}>${esc(r.m.region)}</option>`).join('')}</select>` : esc(m.region);
  $('#points').innerHTML = `${!!regions[i].unsaved + T.gaps.length + g.broken.length + loose.filter(x => touches(x, m.region)).length + [...g.cards, ...g.wide].filter(n => ['question', 'problem'].includes(n.kind)).length} open<span> points</span>`;
  scroll.scrollTo(0, 0); draw();
}

function wireUp() {
  const target = e => {
    if (cur < 0) { const el = e.target.closest?.('[data-who],.box,.sum'), b = land.boxes[el?.closest('.box')?.dataset.box]; return el && { el, next: () => !b ? views.way(land.ways[el.dataset.way]) : el.dataset.who ? views.who(el.dataset.who, b) : views.box(b) }; }
    const el = e.target.closest?.('.card,.spec,[data-slice],[data-chapter]'); if (!el) return null;
    const n = g.cards.find(n => n.dom === el), s = !n && g.specs.find(s => s.dom === el), sl = g.slices[el.dataset.slice], ch = g.chapters[el.dataset.chapter];
    return { el, next: () => n ? views.card(n) : s ? views.spec(s) : sl ? views.slice(sl) : views.chapter(ch) };
  };
  let over = null;                                                              // moves only: a board scrolling under a resting pointer lights nothing
  $('#size').addEventListener('pointermove', e => { if (e.pointerType !== 'mouse') return; const t = target(e); if (t?.el === over) return; over = t?.el; peek(t?.next()); });
  panel.addEventListener('pointermove', e => {
    const r = e.pointerType === 'mouse' ? e.target.closest('[data-spec],[data-field],[data-card]') : over; if (r === over) return; over = r;
    peek(r && (r.dataset.spec ? views.spec(g.specs[r.dataset.spec]) : r.dataset.field ? views.field(r.dataset.el, r.dataset.field) : views.id(r.dataset.card)), false);
  });
  $('#size').addEventListener('pointerleave', () => { over = null; peek(); });
  panel.addEventListener('pointerleave', () => { over = null; peek(null, false); });
  scroll.addEventListener('click', e => { const t = target(e); if (t) show(t.next()); else if (now) show(null); });
  panel.addEventListener('click', async e => {
    const b = e.target.closest('button'); if (!b) return;
    settle();
    const d = b.dataset, keep = { keep: true }, copy = async (text, said) => { try { await navigator.clipboard.writeText(text); b.textContent = said; } catch { b.textContent = 'Copying was blocked here'; } };
    if (d.go) { const [i, id] = d.go.split('|'); openRegion(+i); if (id) show(views.id(id)); else $('#points').onclick(); }
    else if (d.do === 'open') { openRegion(now.box.i); show(null); }
    else if (d.spec) show(views.spec(g.specs[d.spec]), keep);
    else if (d.field) show(views.field(d.el, d.field), keep);
    else if (d.card) show(views.id(d.card));
    else if (d.slice) show(views.slice(g.slices[d.slice]), keep);
    else if (d.step) step(+d.step);
    else if (d.pick) pick(d.pick);
    else if (d.do === 'next' || d.do === 'prev') step(now.i + (d.do === 'next' ? 1 : -1));
    else if (d.do === 'back') { const rest = past.slice(0, -1), prev = past.at(-1); show(prev); past = rest; panel.innerHTML = pages[now.page](); }
    else if (d.do === 'close') close();
    else if (d.do === 'fold') { panel.classList.toggle('peek'); panel.innerHTML = pages[now.page](); requestAnimationFrame(() => reveal(now?.at)); }
    else if (d.do === 'model') copy(regions[cur].text, 'Copied');
    else if (d.do === 'copy') {
      const n = now.at, s = now.sp, slice = (s || n).slice, [a, b] = source.get(s ? m.specs[s.i] : n.moment);
      copy(`Event model “${m.region}”${regions[cur].file ? ` (${regions[cur].file})` : ''}${slice ? `, slice “${slice}”` : ''}:\n${regions[cur].text.split('\n').slice(a, b + 1).join('\n')}\n\nChange: `, 'Copied: paste it in a chat, add the change');
    }
  });
  $('#points').onclick = () => { settle(); shut = false; if (cur >= 0) panel.classList.remove('peek'); past = []; now = { page: cur < 0 ? 'land' : 'points' }; panel.innerHTML = pages[now.page](); panel.scrollTop = 0; light(null); remember(); };
  if (land) {
    $('header').insertAdjacentHTML('afterbegin', '<button id="up" type="button" aria-label="Back to the Landscape">‹<span> Landscape</span></button>');
    $('#up').onclick = () => openLand(land.boxes.find(b => b.i === cur));
  }
  $('main').insertAdjacentHTML('beforebegin', '<div id="notice" role="status"></div>');
  const setList = open => { if (wide()) wanted = open; showList(open); remember(); };
  $('header').insertAdjacentHTML('afterbegin', '<button id="toc" type="button" aria-controls="list" aria-label="Contents">☰<span> Contents</span></button>');
  $('main').insertAdjacentHTML('afterbegin', `<nav id="list" aria-label="Contents" hidden><div class="tabs">${Object.entries(TABS).map(([t, text]) => `<button type="button" data-tab="${t}">${text}</button>`).join('')}<button type="button" class="plain" aria-label="Close">×</button></div><div class="rows"></div></nav>`);
  list = $('#list');
  $('#toc').onclick = () => setList(list.hidden);
  list.addEventListener('click', e => {
    const b = e.target.closest('button,summary'); if (!b) return;
    if (b.dataset.at) goTo(b.dataset.at);
    else if (b.dataset.tab) { tab = b.dataset.tab; drawList(); remember(); }
    else if (b.matches('summary')) unfold(b.parentNode, !b.parentNode.open);
    else setList(false);
  });
  $('#in').onclick = () => { zoomTo(zoom * 1.25); remember(); }; $('#out').onclick = () => { zoomTo(zoom / 1.25); remember(); }; $('#fit').onclick = fit;
  scroll.addEventListener('scroll', stick, { passive: true });
  new ResizeObserver(() => { pin(); stick(); }).observe(scroll);                  // the window, a phone's panel, or a line over the board
  scroll.addEventListener('wheel', e => { if (!e.ctrlKey && !e.metaKey) return; e.preventDefault(); const r = scroll.getBoundingClientRect(); zoomTo(zoom * Math.exp(-e.deltaY / 300), e.clientX - r.left, e.clientY - r.top); }, { passive: false });
  let pinch;                                                                    // two fingers zoom the board, not the page
  const two = e => { const [a, b] = e.touches, r = scroll.getBoundingClientRect(); return [Math.hypot(a.clientX - b.clientX, a.clientY - b.clientY), (a.clientX + b.clientX) / 2 - r.left, (a.clientY + b.clientY) / 2 - r.top]; };
  scroll.addEventListener('touchstart', e => { pinch = e.touches.length === 2 ? { d: two(e)[0], z: zoom } : null; }, { passive: true });
  scroll.addEventListener('touchmove', e => { if (!pinch || e.touches.length !== 2) return; e.preventDefault(); const [d, x, y] = two(e); zoomTo(pinch.z * d / pinch.d, x, y); }, { passive: false });
  scroll.addEventListener('touchend', () => { if (pinch) { pinch = null; remember(); } });

  const box = $('#find'), hits = $('#hits');
  const search = () => {
    const q = box.value.trim().toLowerCase(), seen = new Set(), has = s => s.toLowerCase().includes(q), once = n => !has(n) && formerly(m, n).find(has);      // what a name was before is found too
    const list = !q ? [] : [...g.cards.filter(n => n.lane !== NOTES && (has(n.name) || once(n.name)) && !seen.has(n.kind + n.name) && seen.add(n.kind + n.name)).map(n => ({ id: n.id, dot: n.ghost ? 'ghost' : n.kind, text: n.name, was: once(n.name) })), ...g.specs.filter(s => has(s.title) || once(s.title)).map(s => ({ id: s.id, text: 'Spec: ' + s.title, was: once(s.title) }))].sort((a, b) => !!a.was - !!b.was).slice(0, 14);
    hits.innerHTML = list.map(h => `<li><button type="button" data-id="${h.id}">${h.dot ? `<i class="dot ${h.dot}"></i>` : ''}<span>${name(h.text)}${h.was ? `<small>formerly ${esc(h.was)}</small>` : ''}</span></button></li>`).join('') || (q ? '<li><button type="button" disabled>Nothing has that name</button></li>' : '');
    hits.hidden = !q;
    return list;
  };
  const go = id => { hits.hidden = true; box.value = ''; box.blur(); show(views.id(id)); };
  box.addEventListener('input', search);
  box.addEventListener('keydown', e => { if (e.key === 'Enter') { const [h] = search(); if (h) go(h.id); } });
  hits.addEventListener('click', e => { const id = e.target.closest('button')?.dataset.id; if (id) go(id); });
  addEventListener('click', e => { if (!e.target.closest('.find')) hits.hidden = true; if (!wide() && !e.target.closest('#list,#toc')) showList(false); });
  addEventListener('keydown', e => {
    if (e.key === 'Escape' && !wide() && !list.hidden) return showList(false);
    if (e.key === 'Escape') { hits.hidden = true; box.value = ''; if (now) close(); }
    if (e.target.matches('input')) return;
    if (e.key === '/') { e.preventDefault(); box.focus(); }
    if (now?.shape && (e.key === 'ArrowRight' || e.key === 'ArrowLeft')) { e.preventDefault(); step(now.i + (e.key === 'ArrowRight' ? 1 : -1)); }
  });
  addEventListener('hashchange', () => { if (location.hash.slice(1) !== here()) openLink(location.hash.slice(1)); });
  $('#notice').onclick = e => { if (e.target.closest('button')) notice(); };
  $('#title').addEventListener('change', e => { openRegion(+e.target.value); show(null); });
  let was = wide();
  addEventListener('resize', () => { if (was !== wide()) showList((was = wide()) && wanted); if (!now) panel.innerHTML = rest(); if (cur < 0) drawLand(); });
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
async function read() {                                                         // the regions' outlines: inside this file, or beside it as the overview names them. `lost`: why one can't be had
  const held = id => $(id).textContent.replace(/<\\(?=\/|!--)/g, '<').trim(), own = held('#model'), told = saved(held('#overview'));
  if (own) return own.split(/^(?=# (?!Log\s*$))/m).map(text => ({ ...(told.find(r => text.startsWith(`# ${r.region}\n`)) || { code: told.some(r => r.code) && 'none' }), text }));
  return Promise.all(told.filter(r => r.file).map(async r => { try { const got = await fetch(r.file, { cache: 'no-cache' }); return got.ok ? { ...r, text: await got.text() } : { ...r, lost: `${r.file} can’t be read (${got.status})` }; } catch { return { ...r, lost: `${r.file} can’t be read` }; } }));
}
function alarm(board) {                                                         // what everyone should know before they trust what they see
  const lost = board.filter(r => r.lost), changed = board.filter(r => r.unsaved && !r.lost).map(r => r.m.region), one = changed.length === 1;
  return [lost.length && `${lost.map(r => r.lost).join('. ')}. The board is drawn without ${lost.length > 1 ? 'them' : 'it'}.`,
    changed.length && `${one ? changed[0] : `${changed.slice(0, -1).join(', ')} and ${changed.at(-1)}`} ${one ? 'was' : 'were'} changed without the save that checks it: something may be missing or lead nowhere. Ask Claude to check ${one ? 'it' : 'them'}.`].filter(Boolean).join(' ');
}
async function start() {
  try {
    const found = await read();
    regions = assemble(found); missing = found.filter(r => r.lost);
    loose = looseEnds(regions.map(r => r.e));
    if (!regions.length) throw new Error(missing.map(r => r.lost).join('. ') || 'the overview in the page names no outline');
    if (alarm(found)) $('main').insertAdjacentHTML('beforebegin', `<p id="alarm" role="alert">${esc(alarm(found))}</p>`);
  } catch (err) { board.innerHTML = `<p style="padding:24px;font-size:17px;max-width:70ch;white-space:pre-wrap">The board can’t be drawn. ${esc(err.message)}</p>`; board.style.position = 'static'; throw err; }
  let old = {}; try { old = JSON.parse(localStorage.getItem(KEY)) || {}; } catch {}
  zoom = near = old.near || (innerWidth > 820 ? .9 : .8);                       // up to 0.51 what Fit picked was kept as well, as `zoom`
  if (innerWidth <= 820) { panel.classList.add('peek'); $('#find').placeholder = 'Find'; }
  [tab, wanted] = [TABS[old.tab] ? old.tab : 'workflows', old.list ?? true];
  if (regions.length > 1) { land = landscape(); cur = -1; }
  wireUp(); drawList(); showList(wide() && wanted);
  const link = location.hash.slice(1), linked = openLink(link) || !land && openLink(old.link, true);      // only a link goes past the Landscape
  if (!linked && land) openLand();
  else if (!linked) { openRegion(0); show(null); }
  notice(whereTo(link, regions, missing)?.said);
  const hot = globalThis.claude?.hot;                                           // claude.ai reloads an open page for a new version: whoever is on a card stays there. That is no new visit
  hot?.snapshot?.(() => ({ link: location.hash.slice(1) })); hot?.ready?.(was => { if (land && was?.link) openLink(was.link); });
  const first = now, again = () => { measure(); reveal(now?.at || now?.sp, { link: linked && now === first }); };
  document.fonts?.ready.then(again);                                            // the typefaces change how tall everything is
  if (document.readyState !== 'complete') addEventListener('load', () => requestAnimationFrame(again));      // and until then, on a board of one domain, the browser goes to a linked card by itself
}
globalThis.eventModel = { parse, build, trail, ends, strangers, looseEnds, arrows, assemble, screensOf, lay, place, says, named, saved, fingerprint, alarm, journey, journeysOf, story, fieldPath, area, whereTo, state: () => ({ m, g, T, now, regions }) };      // for tests
if (globalThis.document) start();
