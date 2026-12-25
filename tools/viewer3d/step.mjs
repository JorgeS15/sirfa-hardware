// Minimal STEP (AP203) reader: planar and cylindrical faces bounded by lines and circles.
// This is all the Waveshare display model uses. Returns one triangle list per solid.
import { triangulate, area } from './earclip.mjs';

const sub = (a, b) => a.map((x, i) => x - b[i]);
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const crs = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const unit = (a) => { const l = Math.hypot(...a); return a.map((x) => x / l); };

export function readStep(text, segments = 48) {
  const ent = new Map();
  for (const m of text.replace(/\r?\n/g, '').matchAll(/#(\d+)=([A-Z0-9_]+)\((.*?)\);(?=#|ENDSEC)/g)) ent.set(+m[1], [m[2], m[3]]);
  const refs = (id) => [...ent.get(id)[1].matchAll(/#(\d+)/g)].map((m) => +m[1]);
  const nums = (id) => ent.get(id)[1].match(/\(([^)]*)\)/)[1].split(',').map(Number);
  const last = (id) => Number(ent.get(id)[1].split(',').pop());
  const frame = (id) => { // AXIS2_PLACEMENT_3D
    const [o, z, x] = refs(id);
    const Z = unit(nums(z)); let X = nums(x);
    X = unit(sub(X, Z.map((c) => c * dot(X, Z))));
    return { o: nums(o), x: X, y: crs(Z, X), z: Z };
  };
  const angle = (f, p) => Math.atan2(dot(sub(p, f.o), f.y), dot(sub(p, f.o), f.x));
  const edge = (id, forward) => { // points from the start vertex, without the end one
    const [v1, v2, c] = refs(id), sense = ent.get(id)[1].trim().endsWith('.T.');
    const a = nums(refs(v1)[0]), b = nums(refs(v2)[0]);
    let pts = [a, b];
    const [type] = ent.get(c);
    if (type === 'CIRCLE') {
      const f = frame(refs(c)[0]), r = last(c), t0 = angle(f, a);
      let d = angle(f, b) - t0;
      if (sense) while (d <= 1e-9) d += 2 * Math.PI; else while (d >= -1e-9) d -= 2 * Math.PI;
      const n = Math.max(2, Math.round((Math.abs(d) / 2 / Math.PI) * segments));
      pts = [];
      for (let i = 0; i <= n; i++) {
        const t = t0 + (d * i) / n;
        pts.push(f.o.map((o, k) => o + r * (Math.cos(t) * f.x[k] + Math.sin(t) * f.y[k])));
      }
      pts[0] = a; pts[n] = b;
    } else if (type !== 'LINE') throw new Error(`curve ${type}`);
    return (forward ? pts : pts.reverse()).slice(0, -1);
  };
  const solids = [];
  for (const [id, [type]] of ent) {
    if (type !== 'MANIFOLD_SOLID_BREP') continue;
    const tris = [];
    for (const face of refs(refs(id)[0])) {
      const r = refs(face), surf = r.pop(), sense = ent.get(face)[1].trim().endsWith('.T.');
      const loops = r.map((b) => refs(refs(b)[0]).flatMap((oe) => edge(refs(oe)[0], ent.get(oe)[1].trim().endsWith('.T.'))));
      const f = frame(refs(surf)[0]), kind = ent.get(surf)[0];
      if (kind === 'PLANE') {
        const uv = loops.map((l) => l.map((p) => [dot(sub(p, f.o), f.x), dot(sub(p, f.o), f.y)]));
        uv.sort((a, b) => Math.abs(area(b)) - Math.abs(area(a)));
        for (const t of triangulate(uv)) {
          const p = t.map(([u, v]) => f.o.map((o, k) => o + u * f.x[k] + v * f.y[k]));
          tris.push(sense ? p : p.reverse());
        }
      } else if (kind === 'CYLINDRICAL_SURFACE') {
        const R = last(surf), pts = loops.flat();
        const h = pts.map((p) => dot(sub(p, f.o), f.z)), h0 = Math.min(...h), h1 = Math.max(...h);
        // Angular range: walk along the arc points at one end.
        const ang = pts.filter((_, i) => Math.abs(h[i] - h0) < 1e-6).map((p) => angle(f, p)).sort((a, b) => a - b);
        let gap = -1, at = 0;
        ang.forEach((a, i) => { const g = (i + 1 < ang.length ? ang[i + 1] : ang[0] + 2 * Math.PI) - a; if (g > gap) { gap = g; at = i; } });
        const t = [...ang.slice(at + 1), ...ang.slice(0, at + 1).map((a) => a + 2 * Math.PI)];
        const P = (a, z) => f.o.map((o, k) => o + R * (Math.cos(a) * f.x[k] + Math.sin(a) * f.y[k]) + z * f.z[k]);
        for (let i = 0; i + 1 < t.length; i++) {
          if (t[i + 1] - t[i] < 1e-7) continue;
          const [a, b, c, d] = [P(t[i], h0), P(t[i + 1], h0), P(t[i + 1], h1), P(t[i], h1)];
          for (const q of [[a, b, c], [a, c, d]]) tris.push(sense ? q : q.reverse());
        }
      } else throw new Error(`surface ${kind}`);
    }
    solids.push(tris);
  }
  return solids;
}
