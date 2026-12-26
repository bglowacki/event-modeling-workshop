/* Draws a board of notes in three dimensions, with WebGL 2 and no library: plates (notes, lanes, boxes), letters that stay sharp at any size, and lines that draw themselves.
   What stands on the board comes once, as lists. How each note lies, stands or flies comes anew with every frame, as its pose. x goes right and y down, as on the board, and z towards the reader. */
function Painter(canvas) {
  const gl = canvas.getContext('webgl2', { alpha: false, antialias: devicePixelRatio < 1.5, powerPreference: 'high-performance' });
  if (!gl) return null;
  const NOTES = 256, WAYS = 128;                                                // how many poses and lines there can be

  /* ---- the shaders ---- */
  const COMMON = `#version 300 es
    precision highp float; precision highp int; precision highp sampler2D;
    uniform vec4 u_cam;                                                         // the point looked at, its distance, and how strongly the lens enlarges
    uniform vec4 u_turn;                                                        // sine and cosine of the tilt and of the turn
    uniform vec4 u_view;                                                        // half the window, and where in it that point is to lie, in pixels
    uniform vec2 u_deep;
    uniform sampler2D u_pose;
    float away(vec3 p) { vec2 r = p.xy - u_cam.xy; return u_cam.z - (r.x * u_turn.z + r.y * u_turn.w) * u_turn.x - p.z * u_turn.y; }
    vec4 seen(vec3 p) {
      vec2 r = p.xy - u_cam.xy; r = vec2(r.x * u_turn.w - r.y * u_turn.z, r.x * u_turn.z + r.y * u_turn.w);
      float y = r.y * u_turn.y - p.z * u_turn.x, far = u_cam.z - r.y * u_turn.x - p.z * u_turn.y;
      return vec4((r.x * u_cam.w + u_view.z * far) / u_view.x, -(y * u_cam.w + u_view.w * far) / u_view.y, u_deep.x * far + u_deep.y, far); }
    vec4 pose(int note, int row) { return texelFetch(u_pose, ivec2(note, row), 0); }
    // A point of a note, once the note is bent, rolled, stood up on its foot, spun and moved; and how much light falls on it there.
    vec3 posed(vec2 at, float up, int note, out float light) {
      vec4 box = pose(note, 0), turn = pose(note, 1), look = pose(note, 2), move = pose(note, 3);
      vec2 q = (at - box.xy) * look.y; float u = q.x / max(1., box.z * .5 * look.y);
      vec3 v = vec3(q, up + look.z * (u * u - .33) * box.z * .16), n = normalize(vec3(-look.z * u * .64, 0., 1.));
      float c = cos(turn.z), s = sin(turn.z); v = vec3(v.x * c + v.z * s, v.y, v.z * c - v.x * s); n = vec3(n.x * c + n.z * s, n.y, n.z * c - n.x * s);
      float foot = box.w * .5 * look.y; c = cos(turn.y); s = sin(turn.y); v.y -= foot; v = vec3(v.x, v.y * c + v.z * s + foot, v.z * c - v.y * s); n = vec3(n.x, n.y * c + n.z * s, n.z * c - n.y * s);
      c = cos(turn.w); s = sin(turn.w); v.xy = vec2(v.x * c - v.y * s, v.x * s + v.y * c); n.xy = vec2(n.x * c - n.y * s, n.x * s + n.y * c);
      light = clamp(1. + (dot(n, vec3(-.36, .30, .88)) - .88) * .26, .87, 1.03);
      return vec3(box.xy + move.xy, turn.x) + v; }`;
  const PLATE = [`${COMMON}
    layout(location=0) in vec2 corner; layout(location=1) in vec4 rect; layout(location=2) in vec4 fill; layout(location=3) in vec4 edge; layout(location=4) in vec4 form; layout(location=5) in vec2 of;
    out vec2 v_at; flat out vec2 v_half; flat out vec4 v_fill, v_edge, v_form; out float v_light;
    void main() {
      int note = int(of.x); vec4 look = pose(note, 2); vec2 mid = rect.xy + rect.zw * .5; float l;
      float px = u_cam.w / max(1., away(posed(mid, 0., note, l))), pad = form.z + 1.5 / max(px * look.y, 1e-6);
      vec2 at = mid + (corner - .5) * (rect.zw + 2. * pad); gl_Position = look.x < .004 ? vec4(2., 2., 2., 1.) : seen(posed(at, of.y, note, v_light));
      v_at = at - mid; v_half = rect.zw * .5; v_fill = fill; v_edge = edge; v_form = form; v_fill.a *= look.x; v_edge.a *= look.x; if (form.z > 0.) v_light = 1.; }`, `#version 300 es
    precision highp float; uniform vec4 u_haze; in vec2 v_at; flat in vec2 v_half; flat in vec4 v_fill, v_edge, v_form; in float v_light; out vec4 color;
    void main() {
      float r = min(v_form.x, min(v_half.x, v_half.y)); vec2 q = abs(v_at) - v_half + r; float d = length(max(q, 0.)) + min(max(q.x, q.y), 0.) - r;
      if (v_form.z > 0.) { float a = v_fill.a * (1. - smoothstep(-v_form.z, v_form.z, d)); if (a < .003) discard; color = vec4(mix(v_fill.rgb, u_haze.rgb, u_haze.a), a); return; }      // a shadow
      float w = max(fwidth(d), 1e-5), a = clamp(.5 - d / w, 0., 1.), e = v_form.y > 0. ? clamp(.5 + (d + v_form.y) / w, 0., 1.) : 0.;
      if (v_form.w > 0.) e *= step(.42, fract((abs(v_at.x) / v_half.x > abs(v_at.y) / v_half.y ? v_at.y : v_at.x) / v_form.w));      // a dashed edge
      vec4 c = mix(v_fill, v_edge, e * v_edge.a); c.a = max(v_fill.a, v_edge.a * e) * a; if (c.a < .01) discard; color = vec4(mix(c.rgb * v_light, u_haze.rgb, u_haze.a), c.a); }`];
  const LETTER = [`${COMMON}
    layout(location=0) in vec2 corner; layout(location=1) in vec4 rect; layout(location=2) in vec4 cut; layout(location=3) in vec4 ink; layout(location=4) in vec2 of;
    out vec2 v_cut; flat out vec4 v_ink;
    void main() {
      int note = int(of.x); vec4 look = pose(note, 2); float l, px = u_cam.w / max(1., away(posed(rect.xy, 0., note, l))) * look.y * rect.w;
      v_ink = ink; v_ink.a *= look.x * pose(note, 3).z * smoothstep(7., 12., px);      // too small to be read is left out: the note's colour says enough
      gl_Position = v_ink.a < .004 ? vec4(2., 2., 2., 1.) : seen(posed(rect.xy + corner * rect.zw, of.y, note, l)); v_cut = cut.xy + corner * cut.zw; }`, `#version 300 es
    precision highp float; uniform vec4 u_haze; in vec2 v_cut; flat in vec4 v_ink; uniform sampler2D u_letters; out vec4 color;
    void main() { float v = texture(u_letters, v_cut).r, w = max(fwidth(v) * .72, .004), a = smoothstep(.5 - w, .5 + w, v) * v_ink.a; if (a < .01) discard; color = vec4(mix(v_ink.rgb, u_haze.rgb, u_haze.a), a); }`];
  const LINE = [`${COMMON}
    layout(location=0) in vec2 corner; layout(location=1) in vec4 ends; layout(location=2) in vec4 run; layout(location=3) in vec4 tone; layout(location=4) in vec4 lit; layout(location=5) in vec2 of;
    uniform sampler2D u_ways; out vec2 v_at; flat out vec4 v_run, v_tone, v_lit, v_way; flat out float v_wide, v_long, v_head;
    void main() {
      vec4 way = texelFetch(u_ways, ivec2(int(of.x), 0), 0); vec2 a = ends.xy, b = ends.zw, d = b - a; v_long = max(length(d), 1e-4); d /= v_long; vec2 n = vec2(-d.y, d.x);
      float px = u_cam.w / max(1., away(vec3((a + b) * .5, 0.))); v_head = of.y; v_wide = of.y > 0. ? of.y * max(1., 5.5 / (of.y * px)) : max(run.w * mix(1., 1.9, step(.001, way.y)), 1.3 / px) * .5;
      float more = of.y > 0. ? v_wide - of.y + 1. / px : v_wide + 1. / px; vec2 at = vec2(mix(-more, v_long + 1. / px + (of.y > 0. ? 0. : v_wide), corner.x), (corner.y * 2. - 1.) * (v_wide + 1. / px));
      gl_Position = way.z < .004 || way.x <= 0. ? vec4(2., 2., 2., 1.) : seen(vec3(a + d * at.x + n * at.y, .2)); v_at = at; v_run = run; v_tone = tone; v_lit = lit; v_way = way; }`, `#version 300 es
    precision highp float; uniform vec4 u_haze; in vec2 v_at; flat in vec4 v_run, v_tone, v_lit, v_way; flat in float v_wide, v_long, v_head; out vec4 color;
    void main() {
      float at = v_run.x + clamp(v_at.x, 0., v_long), d; if (at > v_way.x * v_run.z + .01 || (v_head > 0. && v_way.x < .995)) discard;
      if (v_head > 0.) d = max(abs(v_at.y) - v_wide * (1. - v_at.x / v_long), -v_at.x - (v_wide - v_head)); else d = length(vec2(v_at.x - clamp(v_at.x, 0., v_long), v_at.y)) - v_wide;
      vec4 c = at < v_way.y * v_run.z || (v_head > 0. && v_way.y > .98) ? v_lit : v_tone; float a = clamp(.5 - d / max(fwidth(d), 1e-5), 0., 1.) * c.a * v_way.z; if (a < .01) discard; color = vec4(mix(c.rgb, u_haze.rgb, u_haze.a), a); }`];

  const built = ([vs, fs]) => {
    const p = gl.createProgram();
    for (const [kind, text] of [[gl.VERTEX_SHADER, vs], [gl.FRAGMENT_SHADER, fs]]) { const s = gl.createShader(kind); gl.shaderSource(s, text); gl.compileShader(s); if (!gl.getShaderParameter(s, gl.COMPILE_STATUS) && !gl.isContextLost()) throw new Error(gl.getShaderInfoLog(s)); gl.attachShader(p, s); }
    gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS) && !gl.isContextLost()) throw new Error(gl.getProgramInfoLog(p));
    const u = {}; for (let i = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); i--;) { const n = gl.getActiveUniform(p, i).name; u[n] = gl.getUniformLocation(p, n); }
    return { p, u };
  };
  const programs = { plate: built(PLATE), letter: built(LETTER), line: built(LINE) };
  const SHAPE = { plate: [4, 4, 4, 4, 2], letter: [4, 4, 4, 2], line: [4, 4, 4, 4, 2] };

  /* ---- what stands on the board: lists of numbers, one row for each thing ---- */
  const strip = (cols) => { const v = []; for (let c = 0; c <= cols; c++) v.push(c / cols, 0, c / cols, 1); const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(v), gl.STATIC_DRAW); return { b, n: v.length / 2 }; };
  const mesh = { plate: strip(10), letter: strip(1), line: strip(1) };             // a note is bent, so it has some folds
  function list(kind, rows, often) {
    const vao = gl.createVertexArray(), b = gl.createBuffer(), wide = SHAPE[kind].reduce((a, n) => a + n), l = { kind, vao, n: 0, set(rows) { l.n = rows.length / wide; gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(rows), often ? gl.DYNAMIC_DRAW : gl.STATIC_DRAW); } };
    gl.bindVertexArray(vao); gl.bindBuffer(gl.ARRAY_BUFFER, mesh[kind].b); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
    l.set(rows); let at = 0; SHAPE[kind].forEach((n, i) => { gl.enableVertexAttribArray(i + 1); gl.vertexAttribPointer(i + 1, n, gl.FLOAT, false, wide * 4, at * 4); gl.vertexAttribDivisor(i + 1, 1); at += n; });
    gl.bindVertexArray(null); return l;
  }

  /* ---- letters: each is drawn once, and kept as the distance to its outline, so it is sharp at any size ---- */
  const EM = 64, ROOM = 9, TALL = Math.ceil(EM * 1.22) + 2 * ROOM, WIDE = 2048, HIGH = 1536, FAR = 1e20;
  const pen = document.createElement('canvas').getContext('2d', { willReadFrequently: true }), known = new Map(); pen.canvas.width = EM * 2; pen.canvas.height = TALL;
  const font = weight => `${weight} ${EM}px "Barlow Semi Condensed", "Roboto Condensed", "Arial Narrow", system-ui, sans-serif`;
  const sheet = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, sheet); gl.texStorage2D(gl.TEXTURE_2D, 1, gl.R8, WIDE, HIGH);
  for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v);
  let put = [0, 0];
  const f = new Float64Array(256), z = new Float64Array(257), v = new Uint16Array(256);
  const across = (g, at, step, n) => {                                          // Felzenszwalb and Huttenlocher: the squared distance to the nearest point, along one row
    v[0] = 0; z[0] = -FAR; z[1] = FAR; f[0] = g[at];
    for (let q = 1, k = 0, s; q < n; q++) { f[q] = g[at + q * step]; do { const r = v[k]; s = (f[q] - f[r] + q * q - r * r) / (q - r) / 2; } while (s <= z[k] && --k > -1); k++; v[k] = q; z[k] = s; z[k + 1] = FAR; }
    for (let q = 0, k = 0; q < n; q++) { while (z[k + 1] < q) k++; const r = v[k]; g[at + q * step] = f[r] + (q - r) * (q - r); }
  };
  function letter(sign, weight) {
    const key = weight + sign; if (known.has(key)) return known.get(key);
    pen.font = font(weight); pen.textBaseline = 'alphabetic'; const wide = Math.min(EM * 2 - 2 * ROOM, Math.ceil(pen.measureText(sign).width) + 2), w = wide + 2 * ROOM;
    if (put[0] + w > WIDE) put = [0, put[1] + TALL]; if (put[1] + TALL > HIGH) return null;
    pen.clearRect(0, 0, w, TALL); pen.fillText(sign, ROOM + 1, ROOM + EM * .98); const shot = pen.getImageData(0, 0, w, TALL).data, out = new Float64Array(w * TALL), into = new Float64Array(w * TALL), bytes = new Uint8Array(w * TALL);
    for (let i = 0; i < out.length; i++) { const a = shot[i * 4 + 3] / 255; out[i] = a === 1 ? 0 : a === 0 ? FAR : Math.max(0, .5 - a) ** 2; into[i] = a === 1 ? FAR : a === 0 ? 0 : Math.max(0, a - .5) ** 2; }
    for (const g of [out, into]) { for (let x = 0; x < w; x++) across(g, x, w, TALL); for (let y = 0; y < TALL; y++) across(g, y * w, 1, w); }
    for (let i = 0; i < bytes.length; i++) bytes[i] = Math.max(0, Math.min(255, Math.round(255 * (.5 - (Math.sqrt(out[i]) - Math.sqrt(into[i])) / (2 * ROOM)))));
    gl.bindTexture(gl.TEXTURE_2D, sheet); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1); gl.texSubImage2D(gl.TEXTURE_2D, 0, put[0], put[1], w, TALL, gl.RED, gl.UNSIGNED_BYTE, bytes);
    const l = { cut: [put[0] / WIDE, put[1] / HIGH, w / WIDE, TALL / HIGH], w }; known.set(key, l); put[0] += w; return l;
  }
  /* The rows for a line of text whose foot stands at x, y. */
  function written(text, x, y, size, weight, ink, note, up = .5) {
    const rows = [], k = size / EM, signs = [...text]; pen.font = font(weight); let said = '';
    for (const s of signs) { const l = s !== ' ' && letter(s, weight); pen.font = font(weight); if (l) rows.push(x + pen.measureText(said).width * k - (ROOM + 1) * k, y - (ROOM + EM * .98) * k, l.w * k, TALL * k, ...l.cut, ...ink, note, up); said += s; }
    return rows;
  }

  /* ---- poses and lines, sent anew with every frame ---- */
  const poses = new Float32Array(NOTES * 4 * 4), ways = new Float32Array(WAYS * 4);
  const table = (w, h) => { const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.texStorage2D(gl.TEXTURE_2D, 1, gl.RGBA32F, w, h); for (const k of [gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER]) gl.texParameteri(gl.TEXTURE_2D, k, gl.NEAREST); return t; };
  const poseSheet = table(NOTES, 4), waySheet = table(WAYS, 1);
  /* How a note lies: where it is and how large (once), then lift, how far it stands up, rolls and spins, alpha, size, bend, and where it has moved to. */
  function pose(i, { box, lift = 0, stand = 0, roll = 0, spin = 0, alpha = 1, size = 1, bend = 0, dx = 0, dy = 0, words = 1 }) {
    if (box) poses.set([box[0] + box[2] / 2, box[1] + box[3] / 2, box[2], box[3]], i * 4);
    poses.set([lift, stand, roll, spin], (NOTES + i) * 4); poses.set([alpha, size, bend, 0], (NOTES * 2 + i) * 4); poses.set([dx, dy, words, 0], (NOTES * 3 + i) * 4);
  }
  const way = (i, drawn, lit = 0, alpha = 1) => ways.set([drawn, lit, alpha, 0], i * 4);

  function fit() {
    const r = Math.min(devicePixelRatio || 1, 2), w = Math.round(canvas.clientWidth * r), h = Math.round(canvas.clientHeight * r);
    if (canvas.width !== w || canvas.height !== h) { canvas.width = w; canvas.height = h; }
  }
  /* One frame, in a haze if one is given (its colour, and how thick it is). The camera: the point looked at (x, y), how large one unit is there (s), tilt and turn, and where in the window that point is to lie (ax, ay, from its middle). */
  function paint(ground, { x, y, s, tilt = 0, turn = 0, ax = 0, ay = 0, lens }, order, haze = [0, 0, 0, 0]) {
    const w = canvas.clientWidth, h = canvas.clientHeight, far = lens / s, near = Math.max(.5, far * .06), back = far * 30;
    gl.viewport(0, 0, canvas.width, canvas.height); gl.depthMask(true); gl.clearColor(ground[0], ground[1], ground[2], 1); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    gl.enable(gl.BLEND); gl.blendFuncSeparate(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA, gl.ONE, gl.ONE_MINUS_SRC_ALPHA); gl.depthFunc(gl.LEQUAL);
    for (const [unit, t, data, tw, th] of [[0, poseSheet, poses, NOTES, 4], [1, waySheet, ways, WAYS, 1]]) { gl.activeTexture(gl.TEXTURE0 + unit); gl.bindTexture(gl.TEXTURE_2D, t); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, tw, th, gl.RGBA, gl.FLOAT, data); }
    gl.activeTexture(gl.TEXTURE2); gl.bindTexture(gl.TEXTURE_2D, sheet); gl.activeTexture(gl.TEXTURE0 + 3);
    for (const { p, u } of Object.values(programs)) {
      gl.useProgram(p); gl.uniform4f(u.u_cam, x, y, far, lens); gl.uniform4f(u.u_turn, Math.sin(tilt), Math.cos(tilt), Math.sin(turn), Math.cos(turn)); gl.uniform4f(u.u_view, w / 2, h / 2, ax, ay);
      gl.uniform2f(u.u_deep, (back + near) / (back - near), -2 * back * near / (back - near)); gl.uniform1i(u.u_pose, 0); gl.uniform4f(u.u_haze, ...haze); if (u.u_ways) gl.uniform1i(u.u_ways, 1); if (u.u_letters) gl.uniform1i(u.u_letters, 2);
    }
    for (const [l, deep] of order) {                                            // deep: 0 lies on the board, 1 stands in the way of what is behind it, 2 is hidden behind that and hides nothing
      if (!l.n) continue; deep ? gl.enable(gl.DEPTH_TEST) : gl.disable(gl.DEPTH_TEST); gl.depthMask(deep === 1);
      gl.useProgram(programs[l.kind].p); gl.bindVertexArray(l.vao); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, mesh[l.kind].n, l.n);
    }
    gl.bindVertexArray(null);
  }
  /* Where a point of the board stands in the window, for words that go with it. */
  function where(px, py, pz, { x, y, s, tilt = 0, turn = 0, ax = 0, ay = 0, lens }) {
    let rx = px - x, ry = py - y; const c = Math.cos(turn), n = Math.sin(turn); [rx, ry] = [rx * c - ry * n, rx * n + ry * c];
    const far = lens / s - ry * Math.sin(tilt) - pz * Math.cos(tilt); return [canvas.clientWidth / 2 + ax + rx * lens / far, canvas.clientHeight / 2 + ay + (ry * Math.cos(tilt) - pz * Math.sin(tilt)) * lens / far, lens / far];
  }
  return { gl, list, written, pose, way, fit, paint, where };
}
