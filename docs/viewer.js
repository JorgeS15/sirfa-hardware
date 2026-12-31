// Viewer for scene.bin.gz (made by tools/viewer3d/build.mjs). Plain WebGL2, no dependencies.
// Units are millimetres; x to the right and y to the back of the board seen from above, z up.
import { text, translatePage } from './text.js';

const $ = (s) => document.querySelector(s);
const canvas = $('#view'), statusBox = $('#status'), partBox = $('#part');

const VS = `#version 300 es
layout(location=0) in vec4 aPos;   // xyz quantised, w = component index
layout(location=1) in vec3 aNormal;
layout(location=2) in vec4 aColor; // rgb, metalness
uniform mat4 uViewProj; uniform vec3 uScale, uOrigin; uniform float uLift, uPicked;
out vec3 vPos, vNormal, vColor; out float vMetal; flat out float vId; flat out float vHit;
void main() {
  vec3 p = aPos.xyz * uScale + uOrigin; p.z += uLift;
  vPos = p; vNormal = aNormal; vColor = aColor.rgb; vMetal = aColor.a; vId = aPos.w;
  vHit = aPos.w > 0.5 && abs(aPos.w - uPicked) < 0.5 ? 1.0 : 0.0;
  gl_Position = uViewProj * vec4(p, 1.0);
}`;
const FS = `#version 300 es
precision highp float;
in vec3 vPos, vNormal, vColor; in float vMetal; flat in float vId; flat in float vHit;
uniform vec3 uEye, uRight, uUp; uniform bool uPick; uniform float uAlpha;
out vec4 color;
vec3 lin(vec3 c) { return pow(c, vec3(2.2)); }
void main() {
  if (uPick) { color = vec4(mod(vId, 256.0) / 255.0, floor(vId / 256.0) / 255.0, 0.0, 1.0); return; }
  vec3 V = normalize(uEye - vPos), N = normalize(vNormal);
  if (dot(N, V) < 0.0) N = -N;
  vec3 base = lin(vColor);
  float gloss = mix(28.0, 60.0, vMetal);
  vec3 f0 = mix(vec3(0.04), base, vMetal);
  vec3 sum = base * (1.0 - 0.55 * vMetal) * mix(0.34, 0.62, 0.5 + 0.5 * N.z);
  vec3 dirs[3] = vec3[3](V + 0.55 * uUp - 0.45 * uRight, V + 0.9 * uRight + 0.2 * uUp, vec3(-0.3, 0.4, 1.0));
  vec3 power = vec3(0.62, 0.22, 0.30);
  for (int i = 0; i < 3; i++) {
    vec3 L = normalize(dirs[i]), H = normalize(L + V);
    float d = max(dot(N, L), 0.0);
    sum += power[i] * d * base * (1.0 - 0.55 * vMetal);
    sum += power[i] * d * f0 * pow(max(dot(N, H), 0.0), gloss) * mix(3.0, 2.6, vMetal);
  }
  sum = mix(sum, vec3(1.0, 0.42, 0.05), 0.55 * vHit);
  color = vec4(pow(min(sum, 1.0), vec3(1.0 / 2.2)), uAlpha);
}`;

const gl = canvas.getContext('webgl2', { antialias: true, alpha: true, premultipliedAlpha: false });
const state = { groups: { cover: true, display: true, posts: true, mb: true, spacers: true, rf: true, base: true }, parts: { mb: true, rf: true }, gap: 0, picked: 0 };
const cam = { yaw: -0.6, pitch: 0.62, dist: 260, target: [0, 0, 0] };
const LEVEL = { base: 0, rf: 1, spacers: 1.5, mb: 2, posts: 2.5, display: 3, cover: 4 };
let scene, draws = [], prog, U = {}, pickBuffer, queued = false;

const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];

function axes() {
  const { yaw, pitch } = cam, cp = Math.cos(pitch), sp = Math.sin(pitch);
  const back = [Math.sin(yaw) * cp, -Math.cos(yaw) * cp, sp];
  const right = [Math.cos(yaw), Math.sin(yaw), 0];
  return { back, right, up: cross(back, right) };
}
const FOV = 30 * Math.PI / 180;
function matrices() {
  const { back, right, up } = axes();
  const eye = cam.target.map((t, i) => t + back[i] * cam.dist);
  const near = Math.max(1, cam.dist - 220), far = cam.dist + 400, f = 1 / Math.tan(FOV / 2), asp = canvas.width / canvas.height;
  const r = [right, up, back].map((a) => [...a, -dot(a, eye)]);
  const A = (far + near) / (near - far), B = (2 * far * near) / (near - far);
  const rows = [r[0].map((v) => (v * f) / asp), r[1].map((v) => v * f), r[2].map((v, i) => v * A + (i === 3 ? B : 0)), r[2].map((v) => -v)];
  const m = new Float32Array(16);
  rows.forEach((row, i) => row.forEach((v, j) => { m[j * 4 + i] = v; }));
  return { m, eye, right, up };
}
const shown = (p) => state.groups[p.group] && (p.kind !== 'components' || state.parts[p.group] !== false);
const lift = (p) => LEVEL[p.group] * state.gap;

function render(pick) {
  const { m, eye, right, up } = matrices();
  gl.bindFramebuffer(gl.FRAMEBUFFER, pick ? pickBuffer.fb : null);
  gl.viewport(0, 0, canvas.width, canvas.height);
  gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
  gl.enable(gl.DEPTH_TEST); gl.useProgram(prog);
  gl.uniformMatrix4fv(U.uViewProj, false, m); gl.uniform3fv(U.uEye, eye); gl.uniform3fv(U.uRight, right); gl.uniform3fv(U.uUp, up);
  gl.uniform1i(U.uPick, pick ? 1 : 0); gl.uniform1f(U.uPicked, state.picked);
  for (const d of draws) {
    if (!shown(d.part)) continue;
    gl.uniform3fv(U.uScale, d.part.scale); gl.uniform3fv(U.uOrigin, d.part.origin); gl.uniform1f(U.uLift, lift(d.part));
    // The solder mask lets some of the copper show through; it comes last in the list.
    const mask = d.part.kind === 'mask' && !pick;
    if (mask) { gl.enable(gl.BLEND); gl.blendFuncSeparate(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA, gl.ONE, gl.ONE); } else gl.disable(gl.BLEND);
    gl.uniform1f(U.uAlpha, mask ? 0.8 : 1);
    gl.bindVertexArray(d.vao); gl.drawElements(gl.TRIANGLES, d.part.count, gl.UNSIGNED_INT, 0);
  }
  gl.bindVertexArray(null);
}
function redraw() {
  if (queued || !scene) return;
  queued = true;
  requestAnimationFrame(() => { queued = false; resize(); render(false); });
}
function resize() {
  const r = Math.min(devicePixelRatio || 1, 2), w = Math.max(1, Math.round(canvas.clientWidth * r)), h = Math.max(1, Math.round(canvas.clientHeight * r));
  if (canvas.width !== w || canvas.height !== h) { canvas.width = w; canvas.height = h; }
}
function pickAt(x, y) {
  const w = canvas.width, h = canvas.height;
  if (!pickBuffer || pickBuffer.w !== w || pickBuffer.h !== h) {
    if (pickBuffer) { gl.deleteFramebuffer(pickBuffer.fb); gl.deleteRenderbuffer(pickBuffer.c); gl.deleteRenderbuffer(pickBuffer.d); }
    const fb = gl.createFramebuffer(), c = gl.createRenderbuffer(), d = gl.createRenderbuffer();
    gl.bindFramebuffer(gl.FRAMEBUFFER, fb);
    gl.bindRenderbuffer(gl.RENDERBUFFER, c); gl.renderbufferStorage(gl.RENDERBUFFER, gl.RGBA8, w, h);
    gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.RENDERBUFFER, c);
    gl.bindRenderbuffer(gl.RENDERBUFFER, d); gl.renderbufferStorage(gl.RENDERBUFFER, gl.DEPTH_COMPONENT24, w, h);
    gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.RENDERBUFFER, d);
    pickBuffer = { fb, c, d, w, h };
  }
  render(true);
  const px = new Uint8Array(4), b = canvas.getBoundingClientRect();
  gl.readPixels(Math.floor(((x - b.left) / b.width) * w), Math.floor((1 - (y - b.top) / b.height) * h), 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px);
  gl.bindFramebuffer(gl.FRAMEBUFFER, null);
  return px[0] + 256 * px[1];
}
function select(id) { state.picked = id; describe(); redraw(); }
function describe() {
  const c = scene.components[state.picked - 1];
  partBox.hidden = !c;
  if (c) {
    const b = document.createElement('b'), s = document.createElement('span');
    b.textContent = c.ref; s.textContent = [c.value, text(c.group)].filter(Boolean).join(' · ');
    partBox.replaceChildren(b, s);
  }
}

function bounds() {
  const lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9];
  for (const { part } of draws) if (shown(part)) for (let i = 0; i < 3; i++) {
    const z = i === 2 ? lift(part) : 0;
    lo[i] = Math.min(lo[i], part.min[i] + z); hi[i] = Math.max(hi[i], part.max[i] + z);
  }
  return lo[0] > hi[0] ? null : { lo, hi };
}
function fit() { // centres what is visible and moves the camera back until all of it is in view
  const b = bounds();
  if (!b) return;
  cam.target = b.lo.map((l, i) => (l + b.hi[i]) / 2);
  const { back, right, up } = axes(), t = Math.tan(FOV / 2), asp = canvas.clientWidth / canvas.clientHeight;
  let dist = 0;
  for (let k = 0; k < 8; k++) {
    const p = [0, 1, 2].map((i) => ((k >> i) & 1 ? b.hi[i] : b.lo[i]) - cam.target[i]);
    dist = Math.max(dist, dot(p, back) + Math.max(Math.abs(dot(p, up)) / t, Math.abs(dot(p, right)) / (t * asp)));
  }
  cam.dist = dist * 1.08;
}

function syncControls() {
  document.querySelectorAll('[data-group]').forEach((e) => { e.checked = state.groups[e.dataset.group]; });
  document.querySelectorAll('[data-parts]').forEach((e) => { e.checked = state.parts[e.dataset.parts]; e.disabled = !state.groups[e.dataset.parts]; });
  const now = Object.keys(state.groups).filter((g) => state.groups[g]).sort().join(' ');
  document.querySelectorAll('[data-show]').forEach((e) => e.setAttribute('aria-pressed', e.dataset.show.split(' ').sort().join(' ') === now));
}
function changed(refit) {
  const c = scene.components[state.picked - 1];
  if (c && !shown({ group: c.group, kind: 'components' })) select(0);
  syncControls(); if (refit) fit(); redraw();
}
const VIEWS = { iso: [-0.6, 0.62], side: [0, 0], top: [0, Math.PI / 2], bottom: [Math.PI, -Math.PI / 2] };

function controls() {
  document.querySelectorAll('[data-group]').forEach((e) => e.addEventListener('change', () => { state.groups[e.dataset.group] = e.checked; changed(false); }));
  document.querySelectorAll('[data-parts]').forEach((e) => e.addEventListener('change', () => { state.parts[e.dataset.parts] = e.checked; changed(false); }));
  document.querySelectorAll('[data-show]').forEach((e) => e.addEventListener('click', () => {
    const on = e.dataset.show.split(' ');
    for (const g in state.groups) state.groups[g] = on.includes(g);
    changed(true);
  }));
  document.querySelectorAll('[data-view]').forEach((e) => e.addEventListener('click', () => { [cam.yaw, cam.pitch] = VIEWS[e.dataset.view]; fit(); redraw(); }));
  $('#gap').addEventListener('input', (e) => { state.gap = +e.target.value; fit(); redraw(); });

  const ptr = new Map();
  let moved = 0, spread = 0;
  const orbit = (dx, dy) => { cam.yaw -= dx * 0.008; cam.pitch = Math.max(-Math.PI / 2, Math.min(Math.PI / 2, cam.pitch + dy * 0.008)); };
  const pan = (dx, dy) => {
    const { right, up } = axes(), s = (2 * cam.dist * Math.tan(FOV / 2)) / canvas.clientHeight;
    cam.target = cam.target.map((t, i) => t - right[i] * dx * s + up[i] * dy * s);
  };
  const zoom = (f) => { cam.dist = Math.max(12, Math.min(900, cam.dist * f)); };
  canvas.addEventListener('pointerdown', (e) => {
    canvas.setPointerCapture(e.pointerId); ptr.set(e.pointerId, [e.clientX, e.clientY]);
    if (ptr.size === 1) moved = 0; else moved = 99;
    spread = 0; canvas.classList.add('dragging');
  });
  canvas.addEventListener('pointermove', (e) => {
    const old = ptr.get(e.pointerId);
    if (!old) return;
    const dx = e.clientX - old[0], dy = e.clientY - old[1];
    ptr.set(e.pointerId, [e.clientX, e.clientY]); moved += Math.abs(dx) + Math.abs(dy);
    if (ptr.size === 1) { if (e.buttons & 6 || e.shiftKey) pan(dx, dy); else orbit(dx, dy); }
    else if (ptr.size === 2) {
      const [a, b] = [...ptr.values()], d = Math.hypot(a[0] - b[0], a[1] - b[1]);
      if (spread) zoom(spread / d);
      spread = d; pan(dx / 2, dy / 2);
    }
    redraw();
  });
  const release = (e) => {
    if (!ptr.delete(e.pointerId)) return;
    spread = 0;
    if (!ptr.size) canvas.classList.remove('dragging');
    if (e.type === 'pointerup' && moved < 5 && e.button === 0 && scene) select(pickAt(e.clientX, e.clientY));
  };
  canvas.addEventListener('pointerup', release); canvas.addEventListener('pointercancel', release);
  canvas.addEventListener('contextmenu', (e) => e.preventDefault());
  canvas.addEventListener('wheel', (e) => { e.preventDefault(); zoom(Math.exp(Math.max(-60, Math.min(60, e.deltaY)) * 0.0022)); redraw(); }, { passive: false });
  canvas.addEventListener('keydown', (e) => {
    const k = { ArrowLeft: () => orbit(-15, 0), ArrowRight: () => orbit(15, 0), ArrowUp: () => orbit(0, -15), ArrowDown: () => orbit(0, 15), '+': () => zoom(0.9), '=': () => zoom(0.9), '-': () => zoom(1.1), Escape: () => select(0) }[e.key];
    if (k) { e.preventDefault(); k(); redraw(); }
  });
  new ResizeObserver(redraw).observe(canvas);
}

function setup() {
  const shader = (type, src) => {
    const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s);
    if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s));
    return s;
  };
  prog = gl.createProgram();
  gl.attachShader(prog, shader(gl.VERTEX_SHADER, VS)); gl.attachShader(prog, shader(gl.FRAGMENT_SHADER, FS)); gl.linkProgram(prog);
  for (const n of ['uViewProj', 'uScale', 'uOrigin', 'uLift', 'uPicked', 'uEye', 'uRight', 'uUp', 'uPick', 'uAlpha']) U[n] = gl.getUniformLocation(prog, n);
  draws = scene.parts.sort((a, b) => (a.kind === 'mask') - (b.kind === 'mask')).map((part) => {
    const vao = gl.createVertexArray(); gl.bindVertexArray(vao);
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
    gl.bufferData(gl.ARRAY_BUFFER, new Uint8Array(scene.data, part.vertices[0], part.vertices[1]), gl.STATIC_DRAW);
    gl.vertexAttribPointer(0, 4, gl.UNSIGNED_SHORT, false, 16, 0);
    gl.vertexAttribPointer(1, 3, gl.BYTE, true, 16, 8);
    gl.vertexAttribPointer(2, 4, gl.UNSIGNED_BYTE, true, 16, 12);
    [0, 1, 2].forEach((i) => gl.enableVertexAttribArray(i));
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, gl.createBuffer());
    gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint8Array(scene.data, part.indices[0], part.indices[1]), gl.STATIC_DRAW);
    gl.bindVertexArray(null);
    return { part, vao };
  });
}

async function start() {
  if (!gl) throw new Error(text('webgl'));
  const res = await fetch('scene.bin.gz');
  if (!res.ok) throw new Error(text('http', res.status));
  let buf = await res.arrayBuffer();
  const magic = new Uint8Array(buf, 0, 2);
  // Some servers already undo the gzip through Content-Encoding.
  if (magic[0] === 0x1f && magic[1] === 0x8b) buf = await new Response(new Blob([buf]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
  const size = new DataView(buf).getUint32(0, true);
  scene = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 4, size)));
  scene.data = buf.slice(4 + size);
  setup(); controls(); syncControls(); resize(); fit(); redraw();
  labels();
  statusBox.hidden = true;
}
canvas.addEventListener('webglcontextlost', (e) => { e.preventDefault(); statusBox.textContent = text('lost'); statusBox.hidden = false; });
function labels() {
  canvas.setAttribute('aria-label', text('canvas'));
  if (!scene) return;
  $('#source').textContent = text('source', scene); $('#notes').textContent = text('missing', scene.missing);
  describe();
}
translatePage(labels);
start().catch((e) => { statusBox.textContent = e.message; });
