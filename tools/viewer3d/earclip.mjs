// Triangulation of planar polygons with holes by ear clipping.
// loops: arrays of [u, v]; the first one is the outer contour, the others are holes.
// Returns triangles as triples of [u, v] points.
const area = (p) => {
  let a = 0;
  for (let i = 0, j = p.length - 1; i < p.length; j = i++) a += (p[j][0] - p[i][0]) * (p[i][1] + p[j][1]);
  return a / 2;
};
const cross = (a, b, c) => (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]);
const inside = (p, a, b, c) => cross(a, b, p) >= -1e-12 && cross(b, c, p) >= -1e-12 && cross(c, a, p) >= -1e-12;
const same = (a, b) => Math.abs(a[0] - b[0]) < 1e-9 && Math.abs(a[1] - b[1]) < 1e-9;

export function triangulate(loops) {
  const clean = loops.map((l) => l.filter((p, i) => !same(p, l[(i + 1) % l.length])));
  let outer = clean[0];
  if (area(outer) < 0) outer = outer.slice().reverse();
  const holes = clean.slice(1).map((h) => (area(h) > 0 ? h.slice().reverse() : h));
  // Join each hole to the outer contour, from the rightmost hole to the leftmost.
  const maxX = (h) => Math.max(...h.map((p) => p[0]));
  holes.sort((a, b) => maxX(b) - maxX(a));
  for (const h of holes) {
    let k = 0;
    h.forEach((p, i) => { if (p[0] > h[k][0]) k = i; });
    const m = h[k];
    let best = null, bx = Infinity;
    outer.forEach((a, i) => {
      const b = outer[(i + 1) % outer.length];
      if (a[1] <= m[1] && b[1] >= m[1] && a[1] !== b[1]) {
        const x = a[0] + ((m[1] - a[1]) * (b[0] - a[0])) / (b[1] - a[1]);
        if (x >= m[0] - 1e-12 && x < bx) { bx = x; best = a[0] > b[0] ? i : (i + 1) % outer.length; }
      }
    });
    if (best === null) continue;
    // A vertex inside the triangle (m, intersection, best) would block the bridge: take the one closest in angle.
    const q = [bx, m[1]], v = outer[best];
    let tan = Infinity, bridge = best;
    outer.forEach((p, i) => {
      if (p[0] <= m[0] || i === best) return;
      const t = v[1] > m[1] ? [m, q, v] : [m, v, q];
      if (cross(...t) > 1e-12 && inside(p, ...t) && !same(p, v)) {
        const s = Math.abs(p[1] - m[1]) / (p[0] - m[0]);
        if (s < tan) { tan = s; bridge = i; }
      }
    });
    outer = [...outer.slice(0, bridge + 1), ...h.slice(k), ...h.slice(0, k + 1), ...outer.slice(bridge)];
  }
  const idx = outer.map((_, i) => i), out = [];
  let guard = 0;
  while (idx.length > 3 && guard < idx.length) {
    const n = idx.length;
    const i = guard % n, a = outer[idx[(i + n - 1) % n]], b = outer[idx[i]], c = outer[idx[(i + 1) % n]];
    const cr = cross(a, b, c);
    let ear = cr > 1e-12;
    if (ear) for (const j of idx) {
      const p = outer[j];
      if (!same(p, a) && !same(p, b) && !same(p, c) && inside(p, a, b, c)) { ear = false; break; }
    }
    if (ear || Math.abs(cr) <= 1e-12) { if (ear) out.push([a, b, c]); idx.splice(i, 1); guard = 0; } else guard++;
  }
  if (idx.length === 3) out.push(idx.map((i) => outer[i]));
  return out;
}
export { area };
