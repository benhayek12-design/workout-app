// Draws the 3D body in a <canvas>. No other library needed. Uses WebGL.
// See BodyViewer.d.ts for the functions. Do not add workout logic here.

// Each body is its own download, so only the picked one is fetched.
const SHAPES = {
  david: () => import('./mesh.js'),
  muscle: () => import('./mesh-muscle.js'),
  female: () => import('./mesh-female.js'),
  gym_girl: () => import('./mesh-gym-girl.js'),
};

// Optional high-detail modules stay separate from the normal Body download.
// A missing or invalid detail module must never prevent the standard statue.
const DETAIL_SHAPES = import.meta.glob('./mesh*.detail.js');
const DETAIL_PATH = {
  david: './mesh.detail.js', muscle: './mesh-muscle.detail.js',
  female: './mesh-female.detail.js', gym_girl: './mesh-gym-girl.detail.js',
};
const textured = new WeakMap(), wrapped = new WeakMap();
async function decodeImage(data, mime) {
  try {
    const image = new Image();
    image.src = 'data:image/' + mime + ';base64,' + data;
    await image.decode();
    return image;
  } catch { return null; }
}
async function withTextures(shape) {
  if (typeof globalThis.Image?.prototype?.decode !== 'function') return shape;
  const [image, normalImage] = await Promise.all([
    shape.stone && shape.uv && shape.profileUV ? decodeImage(shape.stone, 'jpeg') : null,
    shape.normalMap && shape.normalUV && shape.tangent ? decodeImage(shape.normalMap, 'png') : null,
  ]);
  // Cap optional maps at 2K to avoid enormous decoded textures on phones.
  return { ...shape, ...(image ? { image } : {}),
    ...(normalImage && normalImage.width <= 2048 && normalImage.height <= 2048 ? { normalImage } : {}) };
}
function prepare(shape) {
  if (!shape.stone && !shape.normalMap) return shape;
  if (!textured.has(shape)) textured.set(shape, withTextures(shape).catch(() => shape));
  return textured.get(shape);
}
export async function loadBody(id) {
  const base = await prepare((await SHAPES[id]()).default);
  const importer = DETAIL_SHAPES[DETAIL_PATH[id]];
  if (!importer) return base;
  if (!wrapped.has(base)) wrapped.set(base, { ...base,
    loadDetail: async () => prepare((await importer()).default),
  });
  return wrapped.get(base);
}

const vert = (groups, normalMapped) => `
attribute vec3 p,n,uv,profileUV;
attribute vec4 k,blocked;
uniform float yaw;
uniform vec4 v;
uniform vec4 c[${groups}];
varying vec4 K;
varying vec3 N,position,atlas,lateral;
varying float plinth;
varying float A,shadow;
${normalMapped ? 'attribute vec2 normalUV; attribute vec4 tangent; varying vec2 normalCoord; varying vec4 T;' : ''}
void main() {
  float a=cos(yaw), b=sin(yaw);
  vec3 q=vec3(p.x*a+p.z*b,p.y,-p.x*b+p.z*a);
  N=vec3(n.x*a+n.z*b,n.y,-n.x*b+n.z*a);
  plinth=step(.999,uv.z);
  position=p;
  ${normalMapped ? 'normalCoord=normalUV; T=vec4(tangent.x*a+tangent.z*b,tangent.y,-tangent.x*b+tangent.z*a,tangent.w);' : ''}
  atlas=uv;
  lateral=profileUV;
  A=k.x;
  // Each byte stores the blocked fraction of the softbox for two opposite
  // angles. Only the two nearest samples contribute, including across zero.
  vec4 delta=abs(mod(yaw*(4./3.14159265)-vec4(0.,1.,2.,3.)+4.,8.)-4.);
  shadow=(dot(mod(blocked,16.),max(1.-delta,0.))
         +dot(floor(blocked/16.),max(delta-3.,0.)))/15.;
  K=mix(c[int(k.y+.5)],c[int(k.w+.5)],k.z);
  gl_Position=vec4((q.x-v.w)*v.x,(q.y-v.z)*v.y,-q.z,1.);
}`;

// All statues use the same light rig. Sample the grain in unrotated model
// space, so it sticks to the sculpture through the whole turn.
const surface = (textured, normalMapped) => `
#ifdef GL_FRAGMENT_PRECISION_HIGH
precision highp float;
#else
precision mediump float;
#endif
varying vec4 K;
varying vec3 N,position;
varying float A,shadow;
uniform sampler2D grain;
uniform float density;
${normalMapped ? 'uniform sampler2D normalMap; varying vec2 normalCoord; varying vec4 T;' : ''}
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
// Cut through a tilted, irregular bed of stone. Fade the smallest crystals
// at phone size and broaden narrow seams while preserving their contrast area.
vec3 marble(vec3 p, out float roughness) {
  vec3 q=vec3(.83*p.x+.56*p.y, .83*p.y-.56*p.x, p.z);
  float cloud=field(q*4.7);
  float band=field(q*vec3(8.,19.,12.));
  float thread=field(q*vec3(26.,58.,42.));
  float fleck=field(q*155.);
  float crystal=field(q*580.)*smoothstep(360.,1450.,density);
  float flow=q.y*3.4+q.z*1.3+.96*cloud+.51*band+.176*thread+.056*fleck+.014*crystal+.31;
  float dist=abs(fract(flow)-.5);
  float width=.018+5./density;
  float vein=(1.-smoothstep(.0,width,dist))*(.018/width)
             +.61*(1.-smoothstep(.0,.110,dist));
  float mask=field(q*6.3+13.);
  float branch=abs(fract(flow+.28*cloud-.21*mask+.08*thread)-.5);
  vein+=.57*(1.-smoothstep(0.,.04,branch));
  float mineral=vein*smoothstep(-.26,.41,mask+.45*thread+.28*fleck);
  roughness=clamp(.49+.14*band+.12*thread+.10*fleck+.07*mineral,.36,.65);
  float flecks=.017*cloud+.014*band+.016*thread+.020*fleck+.025*crystal;
  return vec3(1.+flecks)-mineral*vec3(.064,.057,.048);
}

// Soft horizon of an area light. A little extra light diffuses through
// the stone at the transition from light to shade.
float diffuse(float cosine) {
  return .5*(cosine+sqrt(cosine*cosine+.042));
}
void main() {
  vec3 n=normalize(N);
  ${normalMapped ? `
  vec3 t=normalize(T.xyz-n*dot(n,T.xyz));
  vec3 bt=cross(n,t)*sign(T.w);
  vec3 bump=texture2D(normalMap,normalCoord).xyz*2.-1.;
  n=normalize(t*bump.x+bt*bump.y+n*bump.z);
  ` : ''}
  float roughness;
  vec3 stoneColor=marble(position,roughness);
  // Match the key direction used by _tools/bake_body_light.py.
  float key=dot(n,vec3(-.621,.557,.551));
  float fill=dot(n,vec3(.710,.412,.571));
  float rim=max(0.,dot(n,vec3(.884,.448,-.136)));
  float openSky=clamp(A,0.,1.);
  // Keep fine creases visible without crushing the shaded side of the body.
  float contact=.36+.64*openSky;
  // Warm softbox, cooler skylight and a bounce from the floor. Indirect
  // light falls away faster than the key in creases and at contact points.
  vec3 bounce=vec3(.052,.065,.080)*(.90+.28*n.y)
             +vec3(.029,.025,.019)*max(-n.y,0.);
  vec3 light=(bounce+vec3(.172,.182,.199)*diffuse(fill))*mix(.55,1.,contact);
  float window=1.-.77*shadow;
  light+=vec3(.730,.680,.620)*diffuse(key)*window;
  light+=vec3(.345,.353,.360)*rim*rim;
  // A broad reflection travels over the polish as the statue turns.
  float nh=max(0.,dot(n,vec3(-.353,.316,.881)));
  float polish=pow(nh,7.6/(roughness*roughness))*(.152-.163*roughness)*window;
  polish+=.016*pow(max(0.,dot(n,vec3(.40,.232,.886))),13.);
  // Wide-angle light transmitted near the silhouette of exposed stone.
  float grazing=1.-clamp(n.z,0.,1.);
  light+=vec3(.14,.122,.088)*grazing*grazing*diffuse(key+.38)*openSky;
  vec3 value=(sqrt(light)*stoneColor+polish)*contact;
  ${textured ? `
  float carving=detail();
  value+=carving*(.52+.42*contact);
  if (plinth>.5) value*=.86;
  ` : ''}
  // Interpolate the selected fraction across the triangle before softening
  // the edge. Preserve the workout colour even for low-intensity muscles.
  vec3 tint=mix(vec3(${GREY.join(',')}),K.rgb/max(K.a,.001),smoothstep(.30,.70,K.a));
  gl_FragColor=vec4(tint*value,1.);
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

const cache = new WeakMap(); // decoded data, shared by viewers
export const MAX_DETAIL_VERTICES = 262144;
export const MAX_DETAIL_TRIANGLES = 500000;
const dec = (s, Type) => {
  const b = atob(s), u = new Uint8Array(b.length);
  for (let i = 0; i < b.length; i++) u[i] = b.charCodeAt(i);
  return new Type(u.buffer);
};

// Legacy f is Uint16. New detail assets explicitly declare indexBits: 32.
// Reject invalid data rather than silently wrapping an index at 65535.
export function decodeBodyGeometry(shape) {
  if (cache.has(shape)) return cache.get(shape);
  if (shape.indexBits !== undefined && shape.indexBits !== 16 && shape.indexBits !== 32) throw new Error('Unsupported triangle indices');
  const P = dec(shape.p, Int16Array), N = dec(shape.n, Int8Array), C = dec(shape.c, Uint8Array);
  const I = dec(shape.i, Uint8Array), K = dec(shape.k, Uint8Array), Q = dec(shape.w, Uint8Array);
  const E = dec(shape.f, shape.indexBits === 32 ? Uint32Array : Uint16Array);
  const count = I.length;
  if (!count || count > MAX_DETAIL_VERTICES || E.length % 3 || E.length > MAX_DETAIL_TRIANGLES * 3 ||
      P.length !== count * 3 || N.length !== count * 3 || C.length !== count || K.length !== count || Q.length !== count ||
      (shape.indexBits !== 32 && count > 65536) || !Array.isArray(shape.g) || shape.g.length !== 29 || shape.g[0] !== 'skin') {
    throw new Error('Invalid body mesh');
  }
  const V = new Float32Array(count * 10), present = new Set();
  for (let i = 0, p = 0, v = 0; i < count; i++, p += 3, v += 10) {
    if (I[i] >= shape.g.length || K[i] >= shape.g.length) throw new Error('Invalid muscle group');
    present.add(I[i]);
    V[v] = P[p] / 1e4; V[v + 1] = P[p + 1] / 1e4; V[v + 2] = P[p + 2] / 1e4;
    V[v + 3] = N[p] / 127; V[v + 4] = N[p + 1] / 127; V[v + 5] = N[p + 2] / 127;
    V[v + 6] = C[i] / 255; V[v + 7] = I[i]; V[v + 8] = Q[i] / 255; V[v + 9] = K[i];
  }
  for (let i = 0; i < E.length; i++) if (E[i] >= count) throw new Error('Invalid triangle index');
  if (present.size !== shape.g.length) throw new Error('Incomplete muscle assignment');
  let uv = shape.image ? dec(shape.uv, Uint16Array) : null;
  let profileUV = shape.image ? dec(shape.profileUV, Uint16Array) : null;
  if (uv?.length !== count * 3 || profileUV?.length !== count * 3) { uv = null; profileUV = null; }
  let normalUV = shape.normalImage ? dec(shape.normalUV, Uint16Array) : null;
  let tangent = shape.normalImage ? dec(shape.tangent, Int8Array) : null;
  if (normalUV?.length !== count * 2 || tangent?.length !== count * 4) { normalUV = null; tangent = null; }
  const blocked = new Uint8Array(count * 4);
  if (shape.keyOcclusion) {
    const bytes = dec(shape.keyOcclusion, Uint8Array);
    if (bytes.length !== 1024 + count) throw new Error('Invalid shadow profile');
    const palette = new Uint32Array(bytes.buffer, 0, 256);
    const profiles = new Uint32Array(blocked.buffer);
    for (let i = 0; i < count; i++) profiles[i] = palette[bytes[palette.byteLength + i]];
  }
  const made = { V, E, count, uv, profileUV, normalUV, tangent, blocked };
  cache.set(shape, made);
  return made;
}

// Index triangles by vertical height once, without changing the visible
// triangle test or barycentric muscle weights. Rotation never changes y.
const pickCache = new WeakMap();
function pickIndex(geometry) {
  if (pickCache.has(geometry)) return pickCache.get(geometry);
  const { V, E, count } = geometry;
  let low = Infinity, high = -Infinity;
  for (let i = 0; i < count; i++) {
    const y = V[i * 10 + 1];
    low = Math.min(low, y); high = Math.max(high, y);
  }
  const bins = 96, scale = bins / Math.max(high - low, .001);
  const bucket = y => Math.min(bins - 1, Math.max(0, Math.floor((y - low) * scale)));
  const triangles = Array.from({ length: bins }, () => []);
  const points = Array.from({ length: bins }, () => []);
  for (let i = 0; i < E.length; i += 3) {
    const a = V[E[i] * 10 + 1], b = V[E[i + 1] * 10 + 1], c = V[E[i + 2] * 10 + 1];
    for (let j = bucket(Math.min(a, b, c)); j <= bucket(Math.max(a, b, c)); j++) triangles[j].push(i);
  }
  for (let i = 0; i < count; i++) points[bucket(V[i * 10 + 1])].push(i);
  const index = { bucket, triangles, points };
  pickCache.set(geometry, index);
  return index;
}
export function pickBodyMuscle(geometry, groups, x, y, yaw) {
  const { V, E } = geometry;
  const { bucket, triangles, points } = pickIndex(geometry);
  const a = Math.cos(yaw), b = Math.sin(yaw);
  let depth = -Infinity, hit = -1, u = 0, v = 0;
  for (const i of triangles[bucket(y)]) {
    const p = E[i] * 10, q = E[i + 1] * 10, t = E[i + 2] * 10;
    const py = V[p + 1], qy = V[q + 1], ty = V[t + 1];
    if (y < Math.min(py, qy, ty) || y > Math.max(py, qy, ty)) continue;
    const px = V[p] * a + V[p + 2] * b;
    const dx = V[q] * a + V[q + 2] * b - px, dy = qy - py;
    const ex = V[t] * a + V[t + 2] * b - px, ey = ty - py;
    const det = dx * ey - dy * ex;
    if (!det) continue;
    const k = ((x - px) * ey - (y - py) * ex) / det;
    const l = ((y - py) * dx - (x - px) * dy) / det;
    if (k < 0 || l < 0 || k + l > 1) continue;
    const z = (1 - k - l) * (V[p + 2] * a - V[p] * b)
            + k * (V[q + 2] * a - V[q] * b) + l * (V[t + 2] * a - V[t] * b);
    if (z > depth) { depth = z; hit = i; u = k; v = l; }
  }
  if (hit >= 0) {
    const scores = new Float32Array(groups.length), weights = [1 - u - v, u, v];
    for (let j = 0; j < 3; j++) {
      const p = E[hit + j] * 10;
      scores[V[p + 7]] += weights[j] * (1 - V[p + 8]);
      scores[V[p + 9]] += weights[j] * V[p + 8];
    }
    const id = scores.indexOf(Math.max(...scores));
    return id ? groups[id] : null;
  }
  // Only snap silhouette misses. Keep the original tie-break by vertex index.
  let nearest = .035 ** 2, id = 0, winner = Infinity;
  for (let j = bucket(y - .035); j <= bucket(y + .035); j++) {
    for (const i of points[j]) {
      const p = i * 10, dx = V[p] * a + V[p + 2] * b - x, dy = V[p + 1] - y;
      const distance = dx * dx + dy * dy;
      if (distance < nearest || (distance === nearest && winner !== Infinity && i < winner)) {
        nearest = distance; id = V[p + 7]; winner = i;
      }
    }
  }
  return id ? groups[id] : null;
}

/** The box around the part of a muscle that shows from one angle, in body units. */
export function muscleBox({ V, count }, groups, muscle, yaw) {
  const id = groups.indexOf(muscle), a = Math.cos(yaw), b = Math.sin(yaw);
  // The nearest point in each 2 cm square tells which points are hidden behind it.
  const nearest = new Map(), points = [];
  for (let i = 0; i < count; i++) {
    const v = i * 10, x = V[v] * a + V[v + 2] * b, y = V[v + 1], z = V[v + 2] * a - V[v] * b;
    const square = Math.round(x * 50) * 1000 + Math.round(y * 50);
    if (!(nearest.get(square) >= z)) nearest.set(square, z);
    if ((V[v + 8] < .5 ? V[v + 7] : V[v + 9]) === id) points.push({ x, y, z, square });
  }
  const seen = points.filter(({ z, square }) => z > nearest.get(square) - .04);
  // Leave out the last 2% on each side, so a few stray points cannot move the camera.
  const range = (axis) => {
    const sorted = (seen.length ? seen : points).map((p) => p[axis]).sort((m, n) => m - n);
    const trim = Math.floor(sorted.length * .02);
    return [sorted[trim], sorted[sorted.length - 1 - trim]];
  };
  const [left, right] = range('x'), [bottom, top] = range('y');
  return { left, right, bottom, top };
}

/** The camera that shows a box in the free part of the canvas, between two heights in pixels. */
export function boxView(box, w, h, free) {
  const scale = pixelsPerUnit(w, h, 1);
  const fits = Math.min(.9 * (free.bottom - free.top) / ((box.top - box.bottom) * scale), .9 * w / ((box.right - box.left) * scale));
  const zoom = Math.min(1.3, Math.max(.6, fits));
  const pixels = pixelsPerUnit(w, h, zoom), half = .45 * w / pixels;
  return {
    zoom,
    // The body stays in the middle, unless that would push the box off the side.
    x: Math.min(box.left + half, Math.max(box.right - half, 0)),
    y: (box.bottom + box.top) / 2 + (free.top + free.bottom - h) / 2 / pixels,
  };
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
  const baseGeometry = decodeBodyGeometry(shape);
  let yaw = options.yaw ?? 0, levels = {}, raf = 0, turnRaf = 0, drag = null, dead = false;
  let review = null, moving = false;
  // The normal Body camera shows the whole body below the headroom. focusOn() brings it closer to one muscle.
  function wholeView() {
    const w = canvas.clientWidth, h = canvas.clientHeight, room = options.headroom?.() ?? 0;
    if (!room || !w || h <= room) return { x: 0, y: .9, zoom: 1 };
    const scale = pixelsPerUnit(w, h - room, 1);
    return { x: 0, y: .9 + room / 2 / scale, zoom: scale / pixelsPerUnit(w, h, 1) };
  }
  let view = wholeView(), viewRaf = 0, focus = null;

  let resources = [], baseMesh, detailMesh, detailShape, still, lost = false, lastW = 0, lastH = 0;
  let detailTimer = 0, detailRequested = false, detailFailed = false, uintIndices;
  const wantsDetail = () => !!review && review.zoom >= 2 && !moving && !drag && !turnRaf;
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

  function setupMesh(meshShape, data) {
    const { V, E, uv, profileUV, normalUV, tangent, blocked } = data;
    if (E instanceof Uint32Array && !uintIndices) throw new Error('32-bit indices unavailable');
    const mapped = !!normalUV && gl.getParameter(gl.MAX_VARYING_VECTORS) >= 10 &&
      gl.getParameter(gl.MAX_VERTEX_ATTRIBS) >= 8;
    const pr = program(vert(meshShape.g.length, mapped), surface(!!uv, mapped));
    gl.useProgram(pr);
    const vertices = buffer(gl.ARRAY_BUFFER, V);
    const elements = buffer(gl.ELEMENT_ARRAY_BUFFER, E);
    const attributes = [], slots = [];
    function attribute(name, data, size, type, normalized, stride, offset) {
      const slot = gl.getAttribLocation(pr, name);
      if (slot < 0) return;
      slots.push(slot);
      attributes.push(() => {
        gl.bindBuffer(gl.ARRAY_BUFFER, data);
        gl.enableVertexAttribArray(slot);
        gl.vertexAttribPointer(slot, size, type, normalized, stride, offset);
      });
    }
    attribute('p', vertices, 3, gl.FLOAT, false, 40, 0);
    attribute('n', vertices, 3, gl.FLOAT, false, 40, 12);
    attribute('k', vertices, 4, gl.FLOAT, false, 40, 24);
    attribute('blocked', buffer(gl.ARRAY_BUFFER, blocked), 4, gl.UNSIGNED_BYTE, false, 0, 0);
    function texture(image, unit, uniform) {
      const t = gl.createTexture();
      resources.push(() => gl.deleteTexture(t));
      gl.activeTexture(gl.TEXTURE0 + unit);
      gl.bindTexture(gl.TEXTURE_2D, t);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, image);
      gl.uniform1i(gl.getUniformLocation(pr, uniform), unit);
      gl.activeTexture(gl.TEXTURE0);
      return () => {
        gl.activeTexture(gl.TEXTURE0 + unit);
        gl.bindTexture(gl.TEXTURE_2D, t);
        gl.activeTexture(gl.TEXTURE0);
      };
    }
    if (uv) {
      attribute('uv', buffer(gl.ARRAY_BUFFER, uv), 3, gl.UNSIGNED_SHORT, true, 0, 0);
      attribute('profileUV', buffer(gl.ARRAY_BUFFER, profileUV), 3, gl.UNSIGNED_SHORT, true, 0, 0);
      attributes.push(texture(meshShape.image, 0, 'stone'));
    }
    if (mapped) {
      attribute('normalUV', buffer(gl.ARRAY_BUFFER, normalUV), 2, gl.UNSIGNED_SHORT, true, 0, 0);
      attribute('tangent', buffer(gl.ARRAY_BUFFER, tangent), 4, gl.BYTE, true, 0, 0);
      attributes.push(texture(meshShape.normalImage, 3, 'normalMap'));
    }
    gl.uniform1i(gl.getUniformLocation(pr, 'grain'), 1);
    const U = Object.fromEntries(['density', 'yaw', 'v', 'c'].map(k => [k, gl.getUniformLocation(pr, k)]));
    return { pr, U, elements, E, attributes, slots, type: E instanceof Uint32Array ? gl.UNSIGNED_INT : gl.UNSIGNED_SHORT };
  }
  function setup() {
    uintIndices = gl.getExtension('OES_element_index_uint');
    const mineral = mineralTexture(gl);
    resources.push(() => gl.deleteTexture(mineral));
    baseMesh = setupMesh(shape, baseGeometry);
    detailMesh = null;
    still = stillFrame(gl, program, buffer);
    resources.push(still.release);
  }
  function scheduleDetail() {
    clearTimeout(detailTimer);
    if (!shape.loadDetail || !uintIndices || detailRequested || detailFailed || !wantsDetail() || dead || lost) return;
    // Do not download, decode or upload the high-poly asset during a gesture.
    detailTimer = setTimeout(async () => {
      if (!wantsDetail() || dead || lost) return;
      detailRequested = true;
      try {
        const next = await shape.loadDetail();
        if (dead) return;
        if (next.g.length !== groups.length || next.g.some((name, i) => name !== groups[i])) throw new Error('Detail muscle IDs do not match');
        // Delay the expensive decode/upload until the camera rests again.
        detailShape = next;
        redraw();
      } catch { detailFailed = true; }
    }, 350);
  }
  function activeMesh() {
    if (!wantsDetail() || !detailShape || detailFailed || !uintIndices) return baseMesh;
    if (!detailMesh) {
      const start = resources.length;
      try {
        detailMesh = setupMesh(detailShape, decodeBodyGeometry(detailShape));
        if (gl.getError() !== gl.NO_ERROR) throw new Error('Detail upload failed');
      } catch {
        // A large texture, invalid mesh or exhausted GPU must not break Body.
        for (const dispose of resources.splice(start)) dispose();
        detailMesh = null;
        detailFailed = true;
        return baseMesh;
      }
    }
    return detailMesh;
  }

  const frame = () => {
    const w = canvas.clientWidth, h = canvas.clientHeight;
    const H = h / pixelsPerUnit(w, h, (review ?? view).zoom);
    return { w, h, H, W: H * w / h };
  };
  function draw() {
    raf = 0;
    const f = frame();
    if (dead || lost || !f.w || !f.h) return;
    lastW = f.w;
    lastH = f.h;
    // Reduce fragment work while rotating/pinching, then restore crisp native
    // pixels (and the existing still supersampling) after the camera settles.
    const inMotion = !!turnRaf || !!viewRaf || !!drag || moving;
    const dpr = Math.min(inMotion ? 2 : 3, window.devicePixelRatio || 1);
    const mesh = activeMesh();
    const W = Math.round(f.w * dpr), H = Math.round(f.h * dpr);
    if (canvas.width !== W || canvas.height !== H) { canvas.width = W; canvas.height = H; }

    // Reduced resolution during motion. Take the extra samples once the
    // gesture or the animated turn ends. Keep exactly the same projection.
    // A panned close-up can occupy either edge of the viewport.
    const left = review || view.x ? 0 : Math.max(0, Math.floor((W - .86 * W / f.W) / 2));
    const width = W - 2 * left;
    const refine = !inMotion && mesh === baseMesh && still.begin(width, H);
    if (!refine) gl.viewport(0, 0, W, H);
    gl.clearColor(0, 0, 0, 0);
    gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    gl.enable(gl.DEPTH_TEST);
    const { pr, U, E, elements, attributes, slots, type } = mesh;
    gl.useProgram(pr);
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, elements);
    for (const bind of attributes) bind();
    gl.uniform1f(U.density, H / f.H);
    gl.uniform1f(U.yaw, yaw);
    gl.uniform4f(U.v, 2 / f.W * (refine ? W / width : 1), 2 / f.H, (review ?? view).y, (review ?? view).x);
    gl.uniform4fv(U.c, groups.flatMap((g) => levels[g] > 0 ? [...tint(levels[g]), 1] : [0, 0, 0, 0]));
    gl.drawElements(gl.TRIANGLES, E.length, type, 0);
    for (const slot of slots) gl.disableVertexAttribArray(slot);
    if (refine) still.finish(left, width, H);
  }
  const redraw = () => { if (!dead && !raf) raf = requestAnimationFrame(draw); };

  // The app gives its own version when it is turned on the screen.
  const pointAt = options.pointAt ?? ((e) => {
    const r = canvas.getBoundingClientRect();
    return { x: e.clientX - r.left, y: e.clientY - r.top };
  });
  function muscleAt(point) {
    const f = frame();
    const x = (point.x / f.w - .5) * f.W + view.x;
    const y = (.5 - point.y / f.h) * f.H + view.y;
    // Review does not pick muscles; Body always uses the same base surface
    // for both its red overlay and the exact visible-triangle tap test.
    return pickBodyMuscle(baseGeometry, groups, x, y, yaw);
  }
  const on = {
    pointerdown(e) {
      if (review) return;
      cancelAnimationFrame(turnRaf);
      turnRaf = 0;
      drag = { x: pointAt(e).x, yaw, moved: 0 };
      try { canvas.setPointerCapture(e.pointerId); } catch { /* not capturable */ }
    },
    pointermove(e) { if (!drag) return; const dx = pointAt(e).x - drag.x; drag.moved = Math.max(drag.moved, Math.abs(dx)); if (drag.moved > 6) { yaw = drag.yaw + dx / canvas.clientWidth * 4.2; redraw(); } },
    pointerup(e) {
      if (drag && drag.moved <= 6) {
        const m = muscleAt(pointAt(e));
        if (m) options.onPick?.(m);
      }
      drag = null;
      redraw();
    },
    pointercancel() { drag = null; redraw(); },
    webglcontextlost(e) { e.preventDefault(); lost = true; clearTimeout(detailTimer); resources = []; detailMesh = null; },
    webglcontextrestored() { lost = false; setup(); scheduleDetail(); redraw(); },
  };
  for (const k in on) canvas.addEventListener(k, on[k]);
  canvas.style.touchAction = 'pan-y'; // left and right spins the body, up and down scrolls the page
  const stillWanted = () => matchMedia('(prefers-reduced-motion: reduce)').matches;
  /** Where the camera belongs now. It changes when the screen does. */
  function placeView() {
    const w = canvas.clientWidth, h = canvas.clientHeight, free = focus?.free();
    return free && w && h && free.bottom > free.top ? boxView(focus.box, w, h, free) : wholeView();
  }
  function setFocus(next) {
    focus = next && { box: muscleBox(baseGeometry, groups, next.muscle, next.yaw), free: next.free };
  }
  const ro = new ResizeObserver(() => {
    if (lastW === canvas.clientWidth && lastH === canvas.clientHeight) return;
    if (!viewRaf) view = placeView();
    redraw();
  });
  ro.observe(canvas);
  if (options.focus) { setFocus(options.focus); view = placeView(); }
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
      scheduleDetail();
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
    focusOn(next) {
      cancelAnimationFrame(viewRaf);
      viewRaf = 0;
      setFocus(next);
      const from = view, to = placeView();
      if ((from.zoom === to.zoom && from.x === to.x && from.y === to.y) || stillWanted()) { view = to; redraw(); return; }
      const t0 = performance.now();
      const step = (t) => {
        const k = Math.min(1, Math.max(0, (t - t0) / 420)), part = 1 - (1 - k) ** 3;
        const mix = (axis) => from[axis] + (to[axis] - from[axis]) * part;
        view = k < 1 ? { x: mix('x'), y: mix('y'), zoom: mix('zoom') } : to;
        viewRaf = k < 1 ? requestAnimationFrame(step) : 0;
        redraw();
      };
      viewRaf = requestAnimationFrame(step);
    },
    turnTo(target) {
      cancelAnimationFrame(turnRaf);
      turnRaf = 0;
      const from = yaw, d = Math.atan2(Math.sin(target - from), Math.cos(target - from));
      if (stillWanted()) { yaw = target; redraw(); return; }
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
      clearTimeout(detailTimer);
      cancelAnimationFrame(raf);
      cancelAnimationFrame(turnRaf);
      cancelAnimationFrame(viewRaf);
      ro.disconnect();
      for (const k in on) canvas.removeEventListener(k, on[k]);
      if (!lost) gl.useProgram(null);
      for (const dispose of resources) dispose();
      resources = [];
    },
  };
}
