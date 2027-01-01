// Builds docs/scene.bin.gz, the model shown by docs/index.html.
//
//   node build.mjs <SIRFA_RF.glb> <SIRFA_MB.glb> <display 1.stp> <SIRFA_RF_base.stl> <SIRFA_cover.stl>
//
// The two GLB files come from kicad-cli (see README.md in this folder). The display is the
// Waveshare 3D drawing; the base and the cover come from the scripts in mechanical/. The only positions
// set here are the ones of the display on J4; the distances between boards are measured on the
// connector bodies of the models.
import fs from 'node:fs';
import path from 'node:path';
import zlib from 'node:zlib';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { readStep } from './step.mjs';

const here = path.dirname(fileURLToPath(import.meta.url)), repo = path.join(here, '..', '..');
const [rfFile, mbFile, stepFile, baseFile, coverFile] = process.argv.slice(2);
if (!coverFile) { console.error('usage: node build.mjs SIRFA_RF.glb SIRFA_MB.glb display.stp SIRFA_RF_base.stl SIRFA_cover.stl'); process.exit(1); }

const HALF = 50;          // half of the RF board, 100 x 100 mm; the export origin is its top left corner, for both boards
const COPPER = [214, 164, 62, 200], PAD = [205, 190, 150, 170], MASK = [20, 51, 36, 0], SILK = [240, 240, 236, 0], CORE = [170, 168, 128, 0];
const srgb = (c) => Math.round(255 * (c <= 0.0031308 ? 12.92 * c : 1.055 * c ** (1 / 2.4) - 0.055));

// ---------- glTF ----------
function readGlb(file) {
  const b = fs.readFileSync(file), n = b.readUInt32LE(12), j = JSON.parse(b.subarray(20, 20 + n)), bin = b.subarray(28 + n);
  const acc = (i) => {
    const a = j.accessors[i], v = j.bufferViews[a.bufferView], T = { 5126: Float32Array, 5125: Uint32Array, 5123: Uint16Array }[a.componentType];
    if (v.byteStride && v.byteStride !== (a.type === 'VEC3' ? 12 : T.BYTES_PER_ELEMENT)) throw new Error('interleaved buffers are not supported');
    const at = bin.byteOffset + (v.byteOffset || 0) + (a.byteOffset || 0), len = a.count * (a.type === 'VEC3' ? 3 : 1);
    return new T(bin.buffer.slice(at, at + len * T.BYTES_PER_ELEMENT));
  };
  const mul = (a, b) => { const r = Array(16).fill(0); for (let c = 0; c < 4; c++) for (let i = 0; i < 4; i++) for (let k = 0; k < 4; k++) r[c * 4 + i] += a[k * 4 + i] * b[c * 4 + k]; return r; };
  const local = (n) => {
    if (n.matrix) return n.matrix;
    const [x, y, z, w] = n.rotation || [0, 0, 0, 1], s = n.scale || [1, 1, 1], t = n.translation || [0, 0, 0];
    return [(1 - 2 * (y * y + z * z)) * s[0], 2 * (x * y + z * w) * s[0], 2 * (x * z - y * w) * s[0], 0,
      2 * (x * y - z * w) * s[1], (1 - 2 * (x * x + z * z)) * s[1], 2 * (y * z + x * w) * s[1], 0,
      2 * (x * z + y * w) * s[2], 2 * (y * z - x * w) * s[2], (1 - 2 * (x * x + y * y)) * s[2], 0, ...t, 1];
  };
  // From glTF (metres, y up) to the page (mm, z up, origin in the centre of the RF board).
  const base = [1000, 0, 0, 0, 0, 0, 1000, 0, 0, -1000, 0, 0, -HALF, HALF, 0, 1];
  const meshes = [];
  const walk = (i, m, ref) => {
    const n = j.nodes[i], w = mul(m, local(n));
    if (n.mesh != null) for (const p of j.meshes[n.mesh].primitives) {
      const pos = acc(p.attributes.POSITION), nor = acc(p.attributes.NORMAL), c = j.materials[p.material]?.pbrMetallicRoughness?.baseColorFactor || [0.6, 0.6, 0.6];
      for (let k = 0; k < pos.length; k += 3) {
        const [x, y, z] = pos.subarray(k, k + 3), [a, b, d] = nor.subarray(k, k + 3);
        for (let r = 0; r < 3; r++) { pos[k + r] = w[r] * x + w[4 + r] * y + w[8 + r] * z + w[12 + r]; nor[k + r] = (w[r] * a + w[4 + r] * b + w[8 + r] * d) / 1000; }
      }
      meshes.push({ ref, name: j.meshes[n.mesh].name, pos, nor, idx: acc(p.indices), color: c.slice(0, 3).map(srgb) });
    }
    for (const c of n.children || []) walk(c, w, ref ?? j.nodes[c].name);
  };
  for (const r of j.scenes[0].nodes) walk(r, base, null);
  return meshes;
}

// ---------- output ----------
const parts = [], components = [], chunks = [];
let offset = 0;
const put = (buf) => { const at = [offset, buf.length]; chunks.push(buf); offset += buf.length; const pad = -offset & 3; if (pad) { chunks.push(Buffer.alloc(pad)); offset += pad; } return at; };
class Part {
  constructor(group, kind) { Object.assign(this, { group, kind, v: [], i: [], seen: new Map() }); }
  vertex(p, n, c, id = 0) {
    const key = `${p.map((x) => x.toFixed(3))}|${n.map((x) => x.toFixed(2))}|${c}|${id}`;
    let k = this.seen.get(key);
    if (k === undefined) { k = this.v.length; this.v.push([p, n, c, id]); this.seen.set(key, k); }
    return k;
  }
  tri(P, N, c, id) {
    const t = P.map((p, k) => this.vertex(p, Array.isArray(N[0]) ? N[k] : N, c, id));
    if (t[0] !== t[1] && t[1] !== t[2] && t[0] !== t[2]) this.i.push(...t);
  }
  mesh(m, c, id, keep, dz = 0) {
    for (let k = 0; k < m.idx.length; k += 3) {
      const at = [m.idx[k], m.idx[k + 1], m.idx[k + 2]], P = at.map((a) => [m.pos[a * 3], m.pos[a * 3 + 1], m.pos[a * 3 + 2]]);
      if (keep && !keep(P)) continue;
      this.tri(P.map((p) => [p[0], p[1], p[2] + dz]), at.map((a) => [m.nor[a * 3], m.nor[a * 3 + 1], m.nor[a * 3 + 2]]), c, id);
    }
  }
  write() {
    const min = [1e9, 1e9, 1e9], max = [-1e9, -1e9, -1e9];
    for (const [p] of this.v) p.forEach((x, k) => { min[k] = Math.min(min[k], x); max[k] = Math.max(max[k], x); });
    const scale = min.map((a, k) => (max[k] - a) / 65535 || 1e-6), V = Buffer.alloc(this.v.length * 16);
    this.v.forEach(([p, n, c, id], k) => {
      p.forEach((x, r) => V.writeUInt16LE(Math.round((x - min[r]) / scale[r]), k * 16 + r * 2));
      V.writeUInt16LE(id, k * 16 + 6);
      const l = Math.hypot(...n) || 1; n.forEach((x, r) => V.writeInt8(Math.round((x / l) * 127), k * 16 + 8 + r));
      for (let r = 0; r < 4; r++) V[k * 16 + 12 + r] = c[r] ?? 0;
    });
    const I = Buffer.alloc(this.i.length * 4);
    this.i.forEach((x, k) => I.writeUInt32LE(x, k * 4));
    parts.push({ group: this.group, kind: this.kind, origin: min, scale, min, max, count: this.i.length, vertices: put(V), indices: put(I) });
    console.log(this.group, this.kind, 'triangles', this.i.length / 3, 'vertices', this.v.length);
  }
}
const flat = (P) => Math.max(P[0][2], P[1][2], P[2][2]) - Math.min(P[0][2], P[1][2], P[2][2]) < 1e-4;

// Vias come with 30 or more segments each: redraw their rings with 12.
function vias(part, m, zs) {
  const parent = new Map(), key = (p) => `${p[0].toFixed(3)},${p[1].toFixed(3)}`;
  const find = (a) => { while (parent.get(a) !== a) { parent.set(a, parent.get(parent.get(a))); a = parent.get(a); } return a; };
  for (const z of zs) {
    parent.clear(); const pts = new Map();
    for (let k = 0; k < m.idx.length; k += 3) {
      const P = [0, 1, 2].map((q) => { const a = m.idx[k + q] * 3; return [m.pos[a], m.pos[a + 1], m.pos[a + 2]]; });
      if (!flat(P) || Math.abs(P[0][2] - z) > 1e-3) continue;
      const K = P.map(key);
      K.forEach((s, q) => { if (!parent.has(s)) { parent.set(s, s); pts.set(s, P[q]); } });
      parent.set(find(K[0]), find(K[1])); parent.set(find(K[1]), find(K[2]));
    }
    const rings = new Map();
    for (const s of parent.keys()) { const r = find(s); if (!rings.has(r)) rings.set(r, []); rings.get(r).push(pts.get(s)); }
    for (const r of rings.values()) {
      const mid = (k) => (Math.min(...r.map((p) => p[k])) + Math.max(...r.map((p) => p[k]))) / 2, x = mid(0), y = mid(1);
      const d = r.map((p) => Math.hypot(p[0] - x, p[1] - y)), R = Math.max(...d), h = Math.min(...d), n = [0, 0, z === zs[0] ? 1 : -1];
      const at = (rad, k) => [x + rad * Math.cos((k * Math.PI) / 6), y + rad * Math.sin((k * Math.PI) / 6), z];
      for (let k = 0; k < 12; k++) { part.tri([at(h, k), at(R, k), at(R, k + 1)], n, COPPER, 0); part.tri([at(h, k), at(R, k + 1), at(h, k + 1)], n, COPPER, 0); }
    }
  }
}

function values(board) { // reference -> value, from the PCB file
  const t = fs.readFileSync(path.join(repo, board, `${board}.kicad_pcb`), 'utf8'), out = {};
  for (const f of t.split(/\n\t\(footprint /).slice(1)) {
    const ref = f.match(/"Reference" "([^"]*)"/)?.[1];
    if (ref) out[ref] = { value: f.match(/"Value" "([^"]*)"/)?.[1] || '', model: /\n\t\t\(model "/.test(f), dnp: /\n\t\t\(attr [^)]*\bdnp\b/.test(f), skip: /^"([^":]*:)?(MountingHole|TestPoint)/.test(f) };
  }
  return out;
}
const dark = (m) => Math.max(...m.color) < 80;
const zRange = (meshes, ref, test) => {
  let lo = 1e9, hi = -1e9;
  for (const m of meshes) if (m.ref === ref && test(m)) for (let k = 2; k < m.pos.length; k += 3) { lo = Math.min(lo, m.pos[k]); hi = Math.max(hi, m.pos[k]); }
  return [lo, hi];
};

function board(group, name, meshes, dz) {
  const info = values(name), body = new Part(group, 'board'), mask = new Part(group, 'mask'), comp = new Part(group, 'components'), ids = {};
  const own = meshes.filter((m) => m.name.startsWith(`${name}_`));
  const shift = (m) => { for (let k = 2; k < m.pos.length; k += 3) m.pos[k] += dz; };
  meshes.forEach(shift);
  const kindOf = (m) => m.name.slice(name.length + 1), levels = {};
  for (const m of own) {
    const l = (levels[kindOf(m)] ??= [Infinity, -Infinity]);
    for (let k = 2; k < m.pos.length; k += 3) { l[0] = Math.min(l[0], m.pos[k]); l[1] = Math.max(l[1], m.pos[k]); }
  }
  for (const m of own) {
    const kind = kindOf(m), [bottom, top] = levels[kind];
    // Only the outer faces of the copper are visible.
    const outer = (P) => flat(P) && (top - P[0][2] < 0.006 || P[0][2] - bottom < 0.006);
    if (kind === 'PCB') body.mesh(m, CORE, 0);
    else if (kind === 'copper') body.mesh(m, COPPER, 0, outer);
    else if (kind === 'pad') body.mesh(m, PAD, 0, outer);
    else if (kind === 'via') vias(body, m, [top, bottom]);
    else if (kind === 'silkscreen') body.mesh(m, SILK, 0);
    else if (kind === 'soldermask') mask.mesh(m, MASK, 0);
    else throw new Error(`unknown board layer ${kind}`);
  }
  for (const m of meshes) {
    if (own.includes(m)) continue;
    if (!info[m.ref]) throw new Error(`${name}: ${m.ref} is not in the PCB file`);
    ids[m.ref] ??= components.push({ ref: m.ref, value: info[m.ref].value, group });
    const [r, g, b] = m.color, metal = Math.min(r, g, b) > 150 && r - b < 90 && r - b > 4 ? 200 : 0;
    comp.mesh(m, [...m.color, metal], ids[m.ref]);
  }
  body.write(); mask.write(); comp.write();
  return Object.keys(info).filter((r) => !ids[r] && !info[r].skip && !info[r].dnp).sort((a, b) => a.localeCompare(b, 'en', { numeric: true }));
}

const rf = readGlb(rfFile), mb = readGlb(mbFile);
const face = (meshes, name, end) => { // outer face of the solder mask, top (1) or bottom (0)
  const [lo, hi] = [Infinity, -Infinity].map((x, k) => meshes.filter((m) => m.name === `${name}_soldermask`).reduce((a, m) => { for (let q = 2; q < m.pos.length; q += 3) a = (k ? Math.max : Math.min)(a, m.pos[q]); return a; }, x));
  if (!Number.isFinite(lo)) throw new Error(`${name} has no solder mask in the export`);
  return end ? hi : lo;
};
// Motherboard height: its sockets rest on the plastic of the RF board headers, or the board rests on
// the walls of the base if they are higher.
const pairs = ['J8', 'J9', 'J10', 'J13', 'J14', 'J15', 'J16', 'J17', 'J18'].map((r) => {
  const plastic = (m) => dark(m);
  return [r, zRange(rf, r, plastic)[1] - zRange(mb, r, plastic)[0]];
});
console.log('gap per connector', pairs.map(([r, d]) => `${r} ${d.toFixed(2)}`).join(', '));
const baseStl = fs.readFileSync(baseFile);
let wall = 0;
for (let at = 96; at < baseStl.length; at += 50) for (const o of [8, 20, 32]) wall = Math.max(wall, baseStl.readFloatLE(at + o));
const mbZ = Math.max(...pairs.map((p) => p[1]), face(rf, 'SIRFA_RF', 0) + wall - face(mb, 'SIRFA_MB', 0));
const j4 = zRange(mb, 'J4', dark)[1] + mbZ;
const missing = { rf: board('rf', 'SIRFA_RF', rf, 0), mb: board('mb', 'SIRFA_MB', mb, mbZ) };

// ---------- spacers ----------
// Hexagonal spacers with a hole: from the RF board to the motherboard at each hole that both boards
// have at the same place, and from the motherboard to the spacers of the display (further down).
function hexagon(part, x, y, from, to, across, bore, turn, id) { // turn: direction of a flat side
  const N = 24, color = [196, 192, 182, 200], step = Math.PI / 3;
  const hex = (k) => { const a = (k * 2 * Math.PI) / N, r = across / 2 / Math.cos(((a + step / 2) % step) - step / 2); return [x + r * Math.cos(a + turn), y + r * Math.sin(a + turn)]; };
  const hole = (k) => { const a = (k * 2 * Math.PI) / N + turn; return [x + (bore / 2) * Math.cos(a), y + (bore / 2) * Math.sin(a)]; };
  const quad = (a, b, c, d, n) => { part.tri([a, b, c], n, color, id); part.tri([a, c, d], n, color, id); };
  for (let k = 0; k < N; k++) {
    const side = Math.round(((k + 0.5) * 6) / N) * step + turn, a = ((k + 0.5) * 2 * Math.PI) / N + turn;
    const [p, q, u, v] = [hex(k), hex(k + 1), hole(k), hole(k + 1)];
    quad([...p, from], [...q, from], [...q, to], [...p, to], [Math.cos(side), Math.sin(side), 0]);
    quad([...u, from], [...v, from], [...v, to], [...u, to], [-Math.cos(a), -Math.sin(a), 0]);
    quad([...p, to], [...q, to], [...v, to], [...u, to], [0, 0, 1]);
    quad([...p, from], [...q, from], [...v, from], [...u, from], [0, 0, -1]);
  }
}
function holes(board) { // mounting holes: "x y" in the page -> reference
  const t = fs.readFileSync(path.join(repo, board, `${board}.kicad_pcb`), 'utf8'), out = new Map();
  for (const f of t.split(/\n\t\(footprint /).slice(1)) {
    const at = f.match(/\n\t\t\(at ([\d.]+) ([\d.]+)/);
    if (/^"([^":]*:)?MountingHole/.test(f)) out.set(`${(+at[1] - 100 - HALF).toFixed(2)} ${(HALF + 50 - at[2]).toFixed(2)}`, f.match(/"Reference" "([^"]*)"/)[1]);
  }
  return out;
}
const spacers = new Part('spacers', 'board'), from = face(rf, 'SIRFA_RF', 1), to = face(mb, 'SIRFA_MB', 0), shared = holes('SIRFA_MB');
const placed = [...holes('SIRFA_RF')].filter(([at]) => shared.has(at));
if (!placed.length) throw new Error('the boards have no mounting hole in common');
for (const [at, ref] of placed) {
  const id = components.push({ ref, value: `M3, ${(to - from).toFixed(1)} mm`, group: 'spacers' });
  hexagon(spacers, ...at.split(' ').map(Number), from, to, 5.5, 3.2, 0, id);
}
spacers.write();
console.log(`spacers at ${placed.map((p) => p[1]).join(', ')}: ${(to - from).toFixed(2)} mm between the boards`);

// ---------- display ----------
const j4at = fs.readFileSync(path.join(repo, 'SIRFA_MB', 'SIRFA_MB.kicad_pcb'), 'utf8').split(/\n\t\(footprint /).find((f) => /"Reference" "J4"/.test(f)).match(/\n\t\t\(at ([\d.]+) ([\d.]+) 180\)/);
if (!j4at) throw new Error('J4 moved or turned: check the position of the display');
const row = [+j4at[1] - 1.27, +j4at[2] - 9.5 * 2.54]; // middle of the 2x20 socket
const HEADER_X = 49.1, PLASTIC = 2.6;                  // header centre and plastic height in the Waveshare model
const dx = row[0] - 100 - HALF - HEADER_X, dy = -(row[1] - 50 - HALF), dz = j4 + PLASTIC;
const lcd = new Part('display', 'board'), id = components.push({ ref: 'Display', value: 'Waveshare 4.3inch Capacitive Touch LCD', group: 'display' });
const feet = {}; // spacers fixed to the display module: corner -> x, y and z limits
readStep(fs.readFileSync(stepFile, 'latin1')).forEach((tris, solid) => {
  for (const P of tris) {
    const zs = P.map((p) => p[2]), lo = Math.min(...zs), hi = Math.max(...zs), xs = P.map((p) => p[0]), far = (p) => Math.hypot(Math.abs(p[0]) - 49.1, Math.abs(p[1]) - 30.05) < 2.8;
    let c;
    if (solid === 1) c = lo > 8.7 && hi < 8.76 ? [16, 20, 27, 0] : [8, 9, 11, 0];            // glass: active area and frame
    else if (solid === 2) c = [188, 192, 196, 160];                                            // LCD
    else if (hi > 0) c = [24, 62, 104, 0];                                                     // module board
    else if (P.every(far)) {                                                                   // spacers
      c = [214, 188, 120, 200];
      const f = (feet[`${P[0][0] > 0} ${P[0][1] > 0}`] ??= [[1e9, -1e9], [1e9, -1e9], [1e9, -1e9]]);
      for (const p of P) f.forEach((l, k) => { const v = p[k] + [dx, dy, dz][k]; l[0] = Math.min(l[0], v); l[1] = Math.max(l[1], v); });
    }
    else if (Math.min(...xs) > 46.5) c = lo < -2.65 ? [214, 188, 120, 200] : [22, 22, 24, 0];  // 2x20 header
    else if (lo > -1e-6) c = [24, 62, 104, 0];
    else c = [226, 222, 208, 0];                                                               // flat cable connectors
    const [a, b, d] = P, u = b.map((x, k) => x - a[k]), v = d.map((x, k) => x - a[k]);
    const n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]], l = Math.hypot(...n);
    if (l < 1e-9) continue;
    lcd.tri(P.map((p) => [p[0] + dx, p[1] + dy, p[2] + dz]), n.map((x) => x / l), c, id);
  }
});
lcd.write();
console.log(`motherboard at ${mbZ.toFixed(2)} mm, display at ${dz.toFixed(2)} mm, x ${dx.toFixed(2)}, y ${dy.toFixed(2)}`);

// ---------- spacers of the display ----------
// They continue the ones of the display module down to the motherboard, where it has a hole. At
// most 5 mm across the flats, turned 30 degrees: the head of the M2 screw H16 is next to H6.
const posts = new Part('posts', 'board'), top = face(mb, 'SIRFA_MB', 1), heights = [];
for (const [xs, ys, zs] of Object.values(feet)) {
  const mid = [xs, ys].map(([a, b]) => (a + b) / 2);
  const hole = [...shared].find(([at]) => { const [x, y] = at.split(' ').map(Number); return Math.hypot(x - mid[0], y - mid[1]) < 0.6; });
  if (!hole) continue;
  const height = zs[0] - top, id = components.push({ ref: hole[1], value: `${height.toFixed(1)} mm`, group: 'posts' });
  hexagon(posts, ...hole[0].split(' ').map(Number), top, zs[0], 5, 2.7, Math.PI / 6, id);
  heights.push(`${hole[1]} ${height.toFixed(2)}`);
}
if (!heights.length) throw new Error('no hole of the motherboard is under a spacer of the display');
posts.write();
console.log(`spacers of the display, mm: ${heights.join(', ')}`);

// ---------- aluminium base and printed cover ----------
function solid(group, file, z0, color, ref, value) { // binary STL, with z = 0 at the height z0
  const part = new Part(group, 'board'), stl = fs.readFileSync(file), id = components.push({ ref, value, group });
  for (let k = 0, at = 84; k < stl.readUInt32LE(80); k++, at += 50) {
    const v = (q) => [0, 4, 8].map((o) => stl.readFloatLE(at + q * 12 + o));
    part.tri([1, 2, 3].map((q) => { const [x, y, z] = v(q); return [x - HALF, y - HALF, z + z0]; }), v(0), color, id);
  }
  part.write();
}
// The base touches the bottom of the RF board and the cover stands on the top of the motherboard.
solid('base', baseFile, face(rf, 'SIRFA_RF', 0), [196, 200, 206, 120], 'RF base', 'Aluminium');
solid('cover', coverFile, face(mb, 'SIRFA_MB', 1), [58, 64, 72, 0], 'Cover', 'PLA');
for (const p of parts) if (p.kind === 'board') console.log(p.group, ['x', 'y', 'z'].map((a, k) => `${a} ${p.min[k].toFixed(2)} to ${p.max[k].toFixed(2)}`).join(', '));

const git = (...a) => execFileSync('git', ['-C', repo, ...a], { encoding: 'utf8' }).trim();
const src = ['SIRFA_RF/SIRFA_RF.kicad_pcb', 'SIRFA_MB/SIRFA_MB.kicad_pcb'];
const head = {
  commit: process.env.SOURCE_COMMIT || git('log', '-1', '--format=%h', '--', ...src),
  date: process.env.SOURCE_DATE || git('log', '-1', '--format=%cs', '--', ...src),
  missing,
  parts, components,
};
console.log(head.commit, head.date, 'without 3D model:', JSON.stringify(missing));
let json = Buffer.from(JSON.stringify(head));
json = Buffer.concat([json, Buffer.alloc(-(json.length + 4) & 3, 32)]);
const size = Buffer.alloc(4); size.writeUInt32LE(json.length);
const out = zlib.gzipSync(Buffer.concat([size, json, ...chunks]), { level: 9 });
fs.writeFileSync(path.join(repo, 'docs', 'scene.bin.gz'), out);
console.log(`docs/scene.bin.gz ${(out.length / 1e6).toFixed(2)} MB`);
