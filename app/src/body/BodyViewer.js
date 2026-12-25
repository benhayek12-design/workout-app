// Draws the 3D body in a <canvas>. No other library needed. Uses WebGL.
// See BodyViewer.d.ts for the functions. Do not add workout logic here.

// Each body is its own download, so only the picked one is fetched.
const SHAPES = { david: () => import('./mesh.js'), muscle: () => import('./mesh-muscle.js') };

// Decode the optional stone atlas once, even when several views request it.
// Keep the original mesh usable if the browser cannot decode the texture.
const textured = new WeakMap();
async function withStone(shape) {
  const image = new Image();
  image.src = 'data:image/jpeg;base64,' + shape.stone;
  await image.decode();
  return { ...shape, image };
}

export async function loadBody(id) {
  const shape = (await SHAPES[id]()).default;
  if (!shape.stone || !shape.uv || !shape.profileUV || typeof globalThis.Image?.prototype?.decode !== 'function') return shape;
  if (!textured.has(shape)) textured.set(shape, withStone(shape).catch(() => shape));
  return textured.get(shape);
}

const vert = (groups) => `
attribute vec3 p,n,uv,profileUV;
attribute vec4 k;
uniform float yaw;
uniform vec4 v;
uniform vec3 c[${groups}];
varying vec3 N,K,position,atlas,lateral;
varying float plinth;
varying float A;
void main() {
  float a=cos(yaw), b=sin(yaw);
  vec3 q=vec3(p.x*a+p.z*b,p.y,-p.x*b+p.z*a);
  N=vec3(n.x*a+n.z*b,n.y,-n.x*b+n.z*a);
  plinth=step(.999,uv.z);
  position=p;
  atlas=uv;
  lateral=profileUV;
  A=k.x;
  K=mix(c[int(k.y+.5)],c[int(k.w+.5)],smoothstep(.12,.88,k.z));
  gl_Position=vec4((q.x-v.w)*v.x,(q.y-v.z)*v.y,-q.z,1.);
}`;

// Both stones use the same light rig. Sample the grain in unrotated model
// space, so it sticks to the sculpture through the whole turn.
const surface = (textured) => `
#ifdef GL_FRAGMENT_PRECISION_HIGH
precision highp float;
#else
precision mediump float;
#endif
varying vec3 N,K,position;
varying float A;
uniform sampler2D grain;
uniform float density;
${textured ? `
uniform sampler2D stone;
varying vec3 atlas,lateral;
varying float plinth;
// The two UV channels store signed relief about mid-grey. The light
// source is shared with David and follows the actual 3D normals.
float relief(vec2 uv) {
  return (texture2D(stone,uv).r-.502)*.571;
}
float detail() {
  float side=clamp(2.*atlas.z-1.,-1.,1.);
  float face=abs(side);
  float profile=clamp(lateral.z,0.,1.-face);
  vec2 uv=vec2((side<0. ? 1.-atlas.x : atlas.x)*.8,atlas.y);
  return relief(uv)*face + relief(lateral.xy)*profile;
}
` : ''}

// Red and green store adjacent z slices of the same periodic volume.
// Hardware filtering interpolates the other two axes in a single read.
float field(vec3 p) {
  vec3 cell=floor(p), f=fract(p);
  f=f*f*(3.-2.*f);
  vec2 uv=mod(cell.xy+vec2(37.,17.)*cell.z,256.)+f.xy;
  vec2 pair=texture2D(grain,(uv+.5)/256.).rg;
  return mix(pair.r,pair.g,f.z)-.5;
}
float marble(vec3 p) {
  vec3 q=vec3(.84*p.x+.54*p.y, .84*p.y-.54*p.x, p.z);
  float cloud=field(q*8.2);
  float drift=field(q*26.);
  float fleck=field(q*78.);
  float sand=field(q*237.);
  float crystal=field(q*625.);
  float fault=q.y*6.2 + q.z*1.55 + cloud*.86 + drift*.31 + fleck*.094 + sand*.029;
  float line=abs(fract(fault)-.5);
  float vein=(1.-smoothstep(.0,.023+8./density,line))+.47*(1.-smoothstep(.01,.105,line));
  float mottling=cloud*.020+drift*.017+fleck*.014+sand*.025+crystal*.044;
  return mottling - vein*(.022+.033*drift);
}
void main() {
  vec3 n=normalize(N);
  float key=dot(n,vec3(-.420,.616,.666));
  float fill=dot(n,vec3(.797,.229,.559));
  float edge=max(dot(n,vec3(.581,.712,-.393)),0.);
  float wrap=max(0.,.8*key+.2);
  float occlusion=.32+.68*clamp(A,0.,1.);
  float light=.298+.548*wrap+.136*max(fill,0.)+.208*edge*edge+.016*n.y;
  float sheen=pow(max(0.,dot(n,vec3(-.29,.403,.868))),17.);
  float stoneLight=(light+.030*sheen)*occlusion;
  ${textured ? `
  float carving=detail();
  stoneLight+=carving*(.51+.40*occlusion);
  if (plinth>.5) stoneLight=.45+.16*n.z+.18*n.y+.69*carving;
  ` : ''}
  float textureLight=marble(position);
  float value=stoneLight+textureLight*(.44+.82*stoneLight);
  vec3 white=mix(vec3(1.017,1.020,1.031),vec3(1.057,1.035,1.018),smoothstep(.31,.90,stoneLight));
  gl_FragColor=vec4(K*value*white,1.);
}`;

// A small deterministic noise texture keeps the mineral detail independent
// of the resolution and avoids another download.
function mineralTexture(gl) {
  const pixels = new Uint8Array(256 * 256 * 4);
  let seed = 8317;
  for (let i = 0; i < pixels.length; i += 4) {
    seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
    pixels[i] = seed >>> 24;
  }
  for (let y = 0; y < 256; y++) for (let x = 0; x < 256; x++) {
    pixels[(y * 256 + x) * 4 + 1] = pixels[(((y + 17) & 255) * 256 + ((x + 37) & 255)) * 4];
  }
  const texture = gl.createTexture();
  gl.activeTexture(gl.TEXTURE1);
  gl.bindTexture(gl.TEXTURE_2D, texture);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, 256, 256, 0, gl.RGBA, gl.UNSIGNED_BYTE, pixels);
  gl.activeTexture(gl.TEXTURE0);
  return texture;
}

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
  const uv = shape.image ? dec(shape.uv, Uint16Array) : null;
  const profileUV = shape.image ? dec(shape.profileUV, Uint16Array) : null;
  const made = { V, E, count, uv, profileUV };
  cache.set(shape, made);
  return made;
}

// Render only the central 0.86 m occupied by the figure and base. Reuse
// a depth buffer and colour texture across turns. The screen retains its
// native pixel size for gestures, even when the resting view is supersampled.
function stillFrame(gl, program, buffer) {
  const limit = Math.min(3840, gl.getParameter(gl.MAX_TEXTURE_SIZE), gl.getParameter(gl.MAX_RENDERBUFFER_SIZE));
  const pass = program(`
    attribute vec2 corner;
    varying vec2 uv;
    void main() {
      uv=corner*.5+.5;
      gl_Position=vec4(corner,0.,1.);
    }`, `
    #ifdef GL_FRAGMENT_PRECISION_HIGH
    precision highp float;
    #else
    precision mediump float;
    #endif
    uniform sampler2D frame;
    uniform vec2 pixel;
    varying vec2 uv;

    void main() {
      // Four bilinear samples integrate the high-resolution pixel footprint.
      // Keep edges premultiplied so filtering never produces a dark outline.
      vec2 d=pixel*.25;
      vec4 centre=.25*(texture2D(frame,uv+d)+texture2D(frame,uv-d)
                      +texture2D(frame,uv+vec2(d.x,-d.y))+texture2D(frame,uv+vec2(-d.x,d.y)));
      vec2 x=vec2(pixel.x,0.), y=vec2(0.,pixel.y);
      vec4 ring=.25*(texture2D(frame,uv+x)+texture2D(frame,uv-x)
                    +texture2D(frame,uv+y)+texture2D(frame,uv-y));
      vec3 relief=clamp(.30*(centre.rgb-ring.rgb),vec3(-.028),vec3(.028));
      gl_FragColor=vec4(centre.rgb+relief*step(.999,ring.a*centre.a),centre.a);
    }`);
  const corners = buffer(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]));
  const slot = gl.getAttribLocation(pass, 'corner');
  const pixel = gl.getUniformLocation(pass, 'pixel');
  gl.useProgram(pass);
  gl.uniform1i(gl.getUniformLocation(pass, 'frame'), 2);
  const fbo = gl.createFramebuffer(), colour = gl.createTexture(), depth = gl.createRenderbuffer();
  let w = 0, h = 0, failed = !fbo || !colour || !depth;
  function begin(width, height) {
    const H = Math.min(limit, Math.floor(limit * height / width), Math.round(height * 2.25));
    if (failed || H < height * 1.15) return false;
    const W = Math.round(width * H / height);
    gl.bindFramebuffer(gl.FRAMEBUFFER, fbo);
    if (w !== W || h !== H) {
      gl.activeTexture(gl.TEXTURE2);
      gl.bindTexture(gl.TEXTURE_2D, colour);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, W, H, 0, gl.RGBA, gl.UNSIGNED_BYTE, null);
      gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, colour, 0);
      gl.bindRenderbuffer(gl.RENDERBUFFER, depth);
      gl.renderbufferStorage(gl.RENDERBUFFER, gl.DEPTH_COMPONENT16, W, H);
      gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.RENDERBUFFER, depth);
      gl.activeTexture(gl.TEXTURE0);
      if (gl.checkFramebufferStatus(gl.FRAMEBUFFER) !== gl.FRAMEBUFFER_COMPLETE) {
        gl.bindFramebuffer(gl.FRAMEBUFFER, null);
        failed = true;
        release();
        return false;
      }
      w = W;
      h = H;
    }
    gl.viewport(0, 0, w, h);
    return true;
  }
  function finish(left, width, height) {
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    gl.viewport(left, 0, width, height);
    gl.clear(gl.COLOR_BUFFER_BIT);
    gl.disable(gl.DEPTH_TEST);
    gl.useProgram(pass);
    gl.bindBuffer(gl.ARRAY_BUFFER, corners);
    gl.enableVertexAttribArray(slot);
    gl.vertexAttribPointer(slot, 2, gl.FLOAT, false, 0, 0);
    gl.uniform2f(pixel, 1 / width, 1 / height);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
    gl.disableVertexAttribArray(slot);
  }
  function release() {
    gl.deleteFramebuffer(fbo);
    gl.deleteTexture(colour);
    gl.deleteRenderbuffer(depth);
  }
  return { begin, finish, release };
}

// Project annotations in the same units as the orthographic camera.
export function pixelsPerUnit(w, h, zoom) {
  return h * zoom / Math.max(1.9, 0.86 * h / w);
}

export function createBodyViewer(canvas, shape, options = {}) {
  const groups = shape.g; // index 0 is 'skin'
  const gl = canvas.getContext('webgl', { antialias: false, alpha: true });
  if (!gl) throw new Error('WebGL is not available');
  const { V, E, count, uv, profileUV } = geometry(shape);
  let yaw = options.yaw ?? 0, levels = {}, raf = 0, turnRaf = 0, drag = null, U, dead = false;
  let review = null, moving = false;

  let resources = [], attributes = [], pr, still, lost = false, lastW = 0, lastH = 0;
  function program(vertex, fragment) {
    const result = gl.createProgram();
    resources.push(() => gl.deleteProgram(result));
    for (const [type, src] of [[gl.VERTEX_SHADER, vertex], [gl.FRAGMENT_SHADER, fragment]]) {
      const shader = gl.createShader(type);
      gl.shaderSource(shader, src);
      gl.compileShader(shader);
      gl.attachShader(result, shader);
      gl.deleteShader(shader);
    }
    gl.linkProgram(result);
    if (!gl.getProgramParameter(result, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(result));
    return result;
  }

  function buffer(target, data) {
    const b = gl.createBuffer();
    resources.push(() => gl.deleteBuffer(b));
    gl.bindBuffer(target, b);
    gl.bufferData(target, data, gl.STATIC_DRAW);
    return b;
  }

  function setup() {
    pr = program(vert(groups.length), surface(!!uv));
    gl.useProgram(pr);
    const vertices = buffer(gl.ARRAY_BUFFER, V);
    buffer(gl.ELEMENT_ARRAY_BUFFER, E);
    function attribute(name, data, size, type, stride, offset) {
      const slot = gl.getAttribLocation(pr, name);
      attributes.push(() => {
        gl.bindBuffer(gl.ARRAY_BUFFER, data);
        gl.enableVertexAttribArray(slot);
        gl.vertexAttribPointer(slot, size, type, type === gl.UNSIGNED_SHORT, stride, offset);
      });
      resources.push(() => gl.disableVertexAttribArray(slot));
    }
    attribute('p', vertices, 3, gl.FLOAT, 40, 0);
    attribute('n', vertices, 3, gl.FLOAT, 40, 12);
    attribute('k', vertices, 4, gl.FLOAT, 40, 24);
    if (uv) {
      attribute('uv', buffer(gl.ARRAY_BUFFER, uv), 3, gl.UNSIGNED_SHORT, 0, 0);
      attribute('profileUV', buffer(gl.ARRAY_BUFFER, profileUV), 3, gl.UNSIGNED_SHORT, 0, 0);
      const atlas = gl.createTexture();
      resources.push(() => gl.deleteTexture(atlas));
      gl.activeTexture(gl.TEXTURE0);
      gl.bindTexture(gl.TEXTURE_2D, atlas);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, shape.image);
      gl.uniform1i(gl.getUniformLocation(pr, 'stone'), 0);
    }
    const mineral = mineralTexture(gl);
    resources.push(() => gl.deleteTexture(mineral));
    gl.uniform1i(gl.getUniformLocation(pr, 'grain'), 1);
    U = Object.fromEntries(['density', 'yaw', 'v', 'c'].map(k => [k, gl.getUniformLocation(pr, k)]));
    still = stillFrame(gl, program, buffer);
    resources.push(still.release);
  }

  const frame = () => {
    const w = canvas.clientWidth, h = canvas.clientHeight;
    const H = h / pixelsPerUnit(w, h, review?.zoom ?? 1);
    return { w, h, H, W: H * w / h };
  };
  function draw() {
    raf = 0;
    const f = frame();
    if (dead || lost || !f.w || !f.h) return;
    lastW = f.w;
    lastH = f.h;
    const dpr = Math.min(3, window.devicePixelRatio || 1);
    const W = Math.round(f.w * dpr), H = Math.round(f.h * dpr);
    if (canvas.width !== W || canvas.height !== H) { canvas.width = W; canvas.height = H; }

    // Native resolution during motion. Take the extra samples once the
    // gesture or the animated turn ends. Keep exactly the same projection.
    // A panned close-up can occupy either edge of the viewport.
    const left = review ? 0 : Math.max(0, Math.floor((W - .86 * W / f.W) / 2));
    const width = W - 2 * left;
    const refine = !turnRaf && !drag && !moving && still.begin(width, H);
    if (!refine) gl.viewport(0, 0, W, H);
    gl.clearColor(0, 0, 0, 0);
    gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    gl.enable(gl.DEPTH_TEST);
    gl.useProgram(pr);
    for (const bind of attributes) bind();
    gl.uniform1f(U.density, H / f.H);
    gl.uniform1f(U.yaw, yaw);
    gl.uniform4f(U.v, 2 / f.W * (refine ? W / width : 1), 2 / f.H, review?.y ?? 0.9, review?.x ?? 0);
    gl.uniform3fv(U.c, groups.flatMap((g) => tint(levels[g])));
    gl.drawElements(gl.TRIANGLES, E.length, gl.UNSIGNED_SHORT, 0);
    if (refine) still.finish(left, width, H);
  }
  const redraw = () => { if (!dead && !raf) raf = requestAnimationFrame(draw); };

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
    pointerdown(e) {
      if (review) return;
      cancelAnimationFrame(turnRaf);
      turnRaf = 0;
      drag = { x: e.clientX, yaw, moved: 0 };
      try { canvas.setPointerCapture(e.pointerId); } catch { /* not capturable */ }
    },
    pointermove(e) { if (!drag) return; const dx = e.clientX - drag.x; drag.moved = Math.max(drag.moved, Math.abs(dx)); if (drag.moved > 6) { yaw = drag.yaw + dx / canvas.clientWidth * 4.2; redraw(); } },
    pointerup(e) {
      if (drag && drag.moved <= 6) {
        const m = muscleAt(e.clientX, e.clientY);
        if (m) options.onPick?.(m);
      }
      drag = null;
      redraw();
    },
    pointercancel() { drag = null; redraw(); },
    webglcontextlost(e) { e.preventDefault(); lost = true; resources = []; attributes = []; },
    webglcontextrestored() { lost = false; setup(); redraw(); },
  };
  for (const k in on) canvas.addEventListener(k, on[k]);
  canvas.style.touchAction = 'pan-y'; // left and right spins the body, up and down scrolls the page
  const ro = new ResizeObserver(() => {
    if (lastW !== canvas.clientWidth || lastH !== canvas.clientHeight) redraw();
  });
  ro.observe(canvas);
  setup(); redraw();

  return {
    setLevels(next) { levels = next; redraw(); },
    getYaw: () => yaw,
    setReview(camera, inMotion = false) {
      cancelAnimationFrame(turnRaf);
      turnRaf = 0;
      drag = null;
      review = camera;
      moving = inMotion;
      if (camera) yaw = camera.yaw;
      redraw();
    },
    snapshot() {
      if (dead || lost || gl.isContextLost()) throw new Error('Body unavailable');
      // Read the freshly drawn frame in this task, before WebGL discards it.
      cancelAnimationFrame(raf);
      draw();
      const image = document.createElement('canvas');
      image.width = canvas.width;
      image.height = canvas.height;
      const ctx = image.getContext('2d');
      if (!ctx) throw new Error('Image unavailable');
      ctx.drawImage(canvas, 0, 0);
      return image;
    },
    turnTo(target) {
      cancelAnimationFrame(turnRaf);
      turnRaf = 0;
      const from = yaw, d = Math.atan2(Math.sin(target - from), Math.cos(target - from));
      if (matchMedia('(prefers-reduced-motion: reduce)').matches) { yaw = target; redraw(); return; }
      const t0 = performance.now();
      const step = (t) => {
        const k = Math.min(1, Math.max(0, (t - t0) / 420));
        yaw = from + d * (1 - (1 - k) ** 3);
        turnRaf = k < 1 ? requestAnimationFrame(step) : 0;
        redraw();
      };
      turnRaf = requestAnimationFrame(step);
    },
    destroy() {
      dead = true;
      cancelAnimationFrame(raf);
      cancelAnimationFrame(turnRaf);
      ro.disconnect();
      for (const k in on) canvas.removeEventListener(k, on[k]);
      if (!lost) gl.useProgram(null);
      for (const dispose of resources) dispose();
      resources = [];
    },
  };
}
