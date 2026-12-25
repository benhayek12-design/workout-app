// Draws the 3D body in a <canvas>. No other library needed. Uses WebGL.
// See BodyViewer.d.ts for the functions. Do not add workout logic here.

// Each body is its own download, so only the picked one is fetched.
const SHAPES = { david: () => import('./mesh.js'), muscle: () => import('./mesh-muscle.js') };

export async function loadBody(id) {
  return (await SHAPES[id]()).default;
}

const vert = (groups) => `
attribute vec3 p,n;
attribute vec4 k;
uniform float yaw;
uniform vec4 v;
uniform vec3 c[${groups}];
varying vec3 N,K,P;
varying float A;
void main() {
  float a=cos(yaw), b=sin(yaw);
  vec3 q=vec3(p.x*a+p.z*b,p.y,-p.x*b+p.z*a);
  N=vec3(n.x*a+n.z*b,n.y,-n.x*b+n.z*a);
  P=p;
  A=k.x;
  K=mix(c[int(k.y+.5)],c[int(k.w+.5)],smoothstep(.12,.88,k.z));
  gl_Position=vec4(q.x*v.x,(q.y-v.z)*v.y,-q.z,1.);
}`;

const FRAG = `precision mediump float;
varying vec3 N,K;
varying float A;
void main() {
  vec3 n = normalize(N);
  float d = clamp(dot(n,normalize(vec3(-.45,.6,.75))),0.,1.);
  float f = clamp(dot(n,normalize(vec3(.8,.1,.4))),0.,1.);
  float s = (.30+.70*d+.12*f)*(.38+.62*A);
  gl_FragColor = vec4(K*s+.05*pow(d,18.),1.);
}`;

// The Muscle mesh carries local shadows in A. Light the surface in view
// space, keeping the fine stone grain attached to the model as it turns.
const STONE_FRAG = `
#ifdef GL_FRAGMENT_PRECISION_HIGH
precision highp float;
#else
precision mediump float;
#endif
varying vec3 N,K,P;
varying float A;
void main() {
  vec3 n = normalize(N);
  float key = clamp((dot(n,vec3(-.48,.68,.59))+.17)/1.188,0.,1.);
  float fill = max(dot(n,normalize(vec3(.85,.18,.52))),0.);
  float rim = max(dot(n,normalize(vec3(.73,.53,-.42))),0.);
  float highlight = pow(max(dot(n,normalize(vec3(-.259,.378,.889))),0.),22.);
  float light = .329 + .608*key + .16*fill + .22*rim*rim + .038*n.y;
  float grain = 0.;
#ifdef GL_FRAGMENT_PRECISION_HIGH
  vec3 cell = fract(floor(P * 590.) * vec3(.1031,.11369,.13787));
  cell += dot(cell,cell.yzx+19.19);
  grain = .036 * (fract((cell.x+cell.y)*cell.z)-.5);
#endif
  gl_FragColor = vec4(A * (K*(light+grain) + .033*highlight),1.);
}`;
const GREY = [0.95, 0.96, 0.97], PALE = [1, 0.74, 0.7], DEEP = [0.86, 0.05, 0.1];

function tint(level) {
  if (!level || level <= 0) return GREY;
  const t = Math.pow(Math.min(1, level), 1.15);
  return PALE.map((p, i) => p + (DEEP[i] - p) * t);
}

/** Same red as the body, as a CSS color. For legends and bars. */
export function levelColor(level) {
  return 'rgb(' + tint(level).map((x) => Math.round(x * 235)).join(',') + ')';
}

const cache = new WeakMap(); // vertex data, built once per shape and shared by every viewer
function geometry(shape) {
  if (cache.has(shape)) return cache.get(shape);
  const dec = (s, T) => { const b = atob(s), u = new Uint8Array(b.length); for (let i = 0; i < b.length; i++) u[i] = b.charCodeAt(i); return new T(u.buffer); };
  const P = dec(shape.p, Int16Array), N = dec(shape.n, Int8Array), C = dec(shape.c, Uint8Array), I = dec(shape.i, Uint8Array), K = dec(shape.k, Uint8Array), Q = dec(shape.w, Uint8Array), E = dec(shape.f, Uint16Array);
  const count = I.length, V = new Float32Array(count * 10); // must stay under 65536 points
  for (let i = 0; i < count; i++) V.set([P[i * 3] / 1e4, P[i * 3 + 1] / 1e4, P[i * 3 + 2] / 1e4, N[i * 3] / 127, N[i * 3 + 1] / 127, N[i * 3 + 2] / 127, C[i] / 255, I[i], Q[i] / 255, K[i]], i * 10);
  const made = { V, E, count };
  cache.set(shape, made);
  return made;
}

export function createBodyViewer(canvas, shape, options = {}) {
  const groups = shape.g; // index 0 is 'skin'
  const gl = canvas.getContext('webgl', { antialias: true, alpha: true });
  if (!gl) throw new Error('WebGL is not available');
  const { V, E, count } = geometry(shape);
  let yaw = options.yaw ?? 0, levels = {}, raf = 0, turnRaf = 0, drag = null, U, dead = false;

  function setup() {
    const pr = gl.createProgram();
    for (const [type, src] of [[gl.VERTEX_SHADER, vert(groups.length)], [gl.FRAGMENT_SHADER, shape.carvedStone ? STONE_FRAG : FRAG]]) { const h = gl.createShader(type); gl.shaderSource(h, src); gl.compileShader(h); gl.attachShader(pr, h); }
    gl.linkProgram(pr); gl.useProgram(pr);
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, V, gl.STATIC_DRAW);
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, E, gl.STATIC_DRAW);
    for (const [name, size, off] of [['p', 3, 0], ['n', 3, 12], ['k', 4, 24]]) { const l = gl.getAttribLocation(pr, name); gl.enableVertexAttribArray(l); gl.vertexAttribPointer(l, size, gl.FLOAT, false, 40, off); }
    U = { yaw: gl.getUniformLocation(pr, 'yaw'), v: gl.getUniformLocation(pr, 'v'), c: gl.getUniformLocation(pr, 'c') };
    gl.enable(gl.DEPTH_TEST);
  }
  const frame = () => { const w = canvas.clientWidth, h = canvas.clientHeight, H = Math.max(1.9, 0.86 * h / w); return { w, h, H, W: H * w / h }; };
  function draw() {
    raf = 0;
    const f = frame(); if (dead || !f.w || !f.h) return;
    const dpr = Math.min(shape.carvedStone ? 3 : 2, window.devicePixelRatio || 1), W = Math.round(f.w * dpr), H = Math.round(f.h * dpr);
    if (canvas.width !== W || canvas.height !== H) { canvas.width = W; canvas.height = H; }
    gl.viewport(0, 0, W, H); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    gl.uniform1f(U.yaw, yaw); gl.uniform4f(U.v, 2 / f.W, 2 / f.H, 0.9, 0); gl.uniform3fv(U.c, groups.flatMap((g) => tint(levels[g])));
    gl.drawElements(gl.TRIANGLES, E.length, gl.UNSIGNED_SHORT, 0);
  }
  const redraw = () => { if (!raf) raf = requestAnimationFrame(draw); };

  function muscleAt(clientX, clientY) {
    const r = canvas.getBoundingClientRect(), f = frame();
    const x = ((clientX - r.left) / r.width - 0.5) * f.W, y = (0.5 - (clientY - r.top) / r.height) * f.H + 0.9, a = Math.cos(yaw), b = Math.sin(yaw);
    for (const rad of [0.014, 0.035]) { // exact spot first, then a near miss
      let best = -9, id = 0;
      for (let i = 0; i < count; i++) { const o = i * 10, dx = V[o] * a + V[o + 2] * b - x, dy = V[o + 1] - y; if (dx * dx + dy * dy < rad * rad) { const z = -V[o] * b + V[o + 2] * a; if ((V[o + 7] || rad < 0.02) && z > best) { best = z; id = V[o + 7]; } } }
      if (id) return groups[id];
    }
    return null;
  }
  const on = {
    pointerdown(e) { cancelAnimationFrame(turnRaf); drag = { x: e.clientX, yaw, moved: 0 }; try { canvas.setPointerCapture(e.pointerId); } catch { /* not capturable */ } },
    pointermove(e) { if (!drag) return; const dx = e.clientX - drag.x; drag.moved = Math.max(drag.moved, Math.abs(dx)); if (drag.moved > 6) { yaw = drag.yaw + dx / canvas.clientWidth * 4.2; redraw(); } },
    pointerup(e) { if (drag && drag.moved <= 6) { const m = muscleAt(e.clientX, e.clientY); if (m) options.onPick?.(m); } drag = null; },
    pointercancel() { drag = null; },
    webglcontextlost(e) { e.preventDefault(); },
    webglcontextrestored() { setup(); redraw(); },
  };
  for (const k in on) canvas.addEventListener(k, on[k]);
  canvas.style.touchAction = 'pan-y'; // left and right spins the body, up and down scrolls the page
  const ro = new ResizeObserver(redraw); ro.observe(canvas);
  setup(); redraw();

  return {
    setLevels(next) { levels = next; redraw(); },
    getYaw: () => yaw,
    turnTo(target) {
      cancelAnimationFrame(turnRaf);
      const from = yaw, d = Math.atan2(Math.sin(target - from), Math.cos(target - from));
      if (matchMedia('(prefers-reduced-motion: reduce)').matches) { yaw = target; redraw(); return; }
      const t0 = performance.now();
      const step = (t) => { const k = Math.min(1, Math.max(0, (t - t0) / 420)); yaw = from + d * (1 - (1 - k) ** 3); redraw(); if (k < 1) turnRaf = requestAnimationFrame(step); };
      turnRaf = requestAnimationFrame(step);
    },
    destroy() { dead = true; cancelAnimationFrame(raf); cancelAnimationFrame(turnRaf); ro.disconnect(); for (const k in on) canvas.removeEventListener(k, on[k]); },
  };
}
