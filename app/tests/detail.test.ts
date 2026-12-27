import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { afterEach, expect, test, vi } from 'vitest';
import { createBodyViewer, decodeBodyGeometry, pickBodyMuscle } from '../src/body/BodyViewer';
import muscles from '../src/data/muscles.json';

const groups = ['skin', ...muscles.map(m => m.id)];
const b64 = (a: ArrayBufferView) => Buffer.from(a.buffer, a.byteOffset, a.byteLength).toString('base64');
function synthetic(high = false) {
  const count = high ? 65680 : groups.length * 3;
  const P = new Int16Array(count * 3), N = new Int8Array(count * 3), C = new Uint8Array(count).fill(255);
  const I = new Uint8Array(count), K = new Uint8Array(count), Q = new Uint8Array(count);
  const E = high ? new Uint32Array(groups.length * 3) : new Uint16Array(groups.length * 3);
  const first = count - E.length;
  for (let g = 0; g < groups.length; g++) {
    const x = -.7 + g * .05, y = .7;
    const coords = [[x - .017, y - .015, .2], [x + .017, y - .015, .2], [x, y + .02, .2]];
    for (let j = 0; j < 3; j++) {
      const index = first + g * 3 + j;
      P.set(coords[j].map(v => Math.round(v * 10000)), index * 3);
      N[index * 3 + 2] = 127;
      I[index] = K[index] = g;
      E[g * 3 + j] = index;
    }
  }
  return { g: groups, p: b64(P), n: b64(N), c: b64(C), i: b64(I), k: b64(K), w: b64(Q), f: b64(E),
    indexBits: high ? 32 as const : 16 as const };
}

test.each([false, true])('all 28 groups, neutral skin and visible-triangle picks (32-bit: %s)', high => {
  const geo = decodeBodyGeometry(synthetic(high));
  expect(geo.E).toBeInstanceOf(high ? Uint32Array : Uint16Array);
  if (high) expect(Math.min(...geo.E)).toBeGreaterThan(65535);
  for (let g = 0; g < groups.length; g++) {
    expect(pickBodyMuscle(geo, groups, -.7 + g * .05, .7, 0)).toBe(g ? groups[g] : null);
    expect(pickBodyMuscle(geo, groups, .7 - g * .05, .7, Math.PI)).toBe(g ? groups[g] : null);
  }
});

test('rejects a 32-bit mesh incorrectly declared as 16-bit', () => {
  expect(() => decodeBodyGeometry({ ...synthetic(true), indexBits: 16 })).toThrow('Invalid body mesh');
});

// The four shipped meshes must still decode and retain every muscle ID;
// no replacement geometry is needed to use the upgraded viewer.
test.each([
  ['mesh.js', 'david'], ['mesh-muscle.js', 'muscle'],
  ['mesh-female.js', 'female'], ['mesh-gym-girl.js', 'gym_girl'],
] as const)('%s decodes and all 28 groups are selectable on the actual statue', (file, body) => {
  const source = readFileSync(resolve(import.meta.dirname, '../src/body', file), 'utf8');
  const shape = JSON.parse(source.split('export default')[1].trim().replace(/;$/, ''));
  const geo = decodeBodyGeometry(shape);
  expect(geo.E).toBeInstanceOf(Uint16Array);
  expect(shape.g.slice(1).sort()).toEqual(muscles.map(m => m.id).sort());
  expect(new Set(Array.from({ length: geo.count }, (_, i) => geo.V[i * 10 + 7])).size).toBe(29);
  const { V, E } = geo;
  // Find the centroid of a real triangle assigned predominantly to each
  // muscle, then check that the new exact visible-surface picker finds it.
  // Try the recorded view first, then nearby angles for occluded edges.
  const candidates = Array.from({ length: 29 }, () => [] as number[]);
  for (let i = 0; i < E.length; i += 3) {
    const a = V[E[i] * 10 + 7], b = V[E[i + 1] * 10 + 7], c = V[E[i + 2] * 10 + 7];
    const id = a === b || a === c ? a : b === c ? b : 0;
    if (id) candidates[id].push(i);
  }
  for (const muscle of muscles) {
    const id = shape.g.indexOf(muscle.id);
    let found = false;
    const triangles = candidates[id];
    for (const offset of [0, .45, -.45, 1.05, -1.05, Math.PI]) {
      const yaw = muscle.faceAngle[body] + offset;
      const cos = Math.cos(yaw), sin = Math.sin(yaw);
      // Sample across the entire region rather than only one mesh corner.
      const step = Math.max(1, Math.floor(triangles.length / 180));
      for (let j = 0; j < triangles.length; j += step) {
        const i = triangles[j], p = E[i] * 10, q = E[i + 1] * 10, t = E[i + 2] * 10;
        const x = ((V[p] + V[q] + V[t]) * cos + (V[p + 2] + V[q + 2] + V[t + 2]) * sin) / 3;
        const y = (V[p + 1] + V[q + 1] + V[t + 1]) / 3;
        if (pickBodyMuscle(geo, shape.g, x, y, yaw) === muscle.id) { found = true; break; }
      }
      if (found) break;
    }
    expect(found, body + ' / ' + muscle.id).toBe(true);
  }
});

afterEach(() => {
  vi.useRealTimers();
  vi.unstubAllGlobals();
});
function fakeViewer(extended: boolean) {
  let seq = 0, frames = new Map<number, FrameRequestCallback>();
  vi.stubGlobal('requestAnimationFrame', (fn: FrameRequestCallback) => { frames.set(++seq, fn); return seq; });
  vi.stubGlobal('cancelAnimationFrame', (id: number) => frames.delete(id));
  vi.stubGlobal('ResizeObserver', class { observe() {} disconnect() {} });
  const flush = () => { const current = [...frames.values()]; frames = new Map(); for (const fn of current) fn(performance.now()); };
  const draws: number[][] = [], constants = new Map<string, number>();
  let n = 1;
  const vals: Record<string, unknown> = {
    NO_ERROR: 0, getError: () => 0, getExtension: () => extended ? {} : null,
    getParameter: () => 4096, getProgramParameter: () => true,
    getAttribLocation: (_: unknown, k: string) => ['p', 'n', 'k', 'blocked', 'uv', 'profileUV', 'normalUV', 'tangent', 'corner'].indexOf(k),
    getUniformLocation: (_: unknown, k: string) => k,
    checkFramebufferStatus: () => gl.FRAMEBUFFER_COMPLETE,
    drawElements: (...args: number[]) => { draws.push(args); },
  };
  const gl: Record<string, unknown> = new Proxy(vals, { get(t, k) {
    if (typeof k !== 'string') return undefined;
    if (k in t) return t[k];
    if (k.toUpperCase() === k) {
      if (!constants.has(k)) constants.set(k, n++);
      return constants.get(k);
    }
    return () => ({});
  } });
  const canvas = { clientWidth: 390, clientHeight: 690, width: 0, height: 0, style: {},
    getContext: () => gl, addEventListener() {}, removeEventListener() {} } as unknown as HTMLCanvasElement;
  return { gl, canvas, draws, flush };
}

test.each([true, false])('loads high detail only at rest and falls back without 32-bit support: %s', async extended => {
  vi.useFakeTimers();
  const { gl, canvas, draws, flush } = fakeViewer(extended);
  const loadDetail = vi.fn(async () => synthetic(true));
  const viewer = createBodyViewer(canvas, { ...synthetic(), loadDetail });
  try {
    flush();
    expect(draws.at(-1)?.[2]).toBe(gl.UNSIGNED_SHORT);
    expect(loadDetail).not.toHaveBeenCalled();
    viewer.setReview({ yaw: 0, x: 0, y: .9, zoom: 3 }, true);
    flush();
    await vi.advanceTimersByTimeAsync(400);
    expect(loadDetail).not.toHaveBeenCalled();
    viewer.setReview({ yaw: 0, x: 0, y: .9, zoom: 3 });
    flush();
    await vi.advanceTimersByTimeAsync(400);
    flush();
    expect(loadDetail).toHaveBeenCalledTimes(extended ? 1 : 0);
    expect(draws.at(-1)?.[2]).toBe(extended ? gl.UNSIGNED_INT : gl.UNSIGNED_SHORT);
    viewer.setReview({ yaw: 0, x: 0, y: .9, zoom: 4 }, true);
    flush();
    expect(draws.at(-1)?.[2]).toBe(gl.UNSIGNED_SHORT);
    viewer.setReview(null);
    flush();
    expect(draws.at(-1)?.[2]).toBe(gl.UNSIGNED_SHORT);
  } finally { viewer.destroy(); }
});

test('invalid detail data leaves standard geometry available', async () => {
  vi.useFakeTimers();
  const { gl, canvas, draws, flush } = fakeViewer(true);
  const viewer = createBodyViewer(canvas, { ...synthetic(), loadDetail: async () => ({ ...synthetic(true), g: ['skin'] }) });
  try {
    flush();
    viewer.setReview({ yaw: 0, x: 0, y: .9, zoom: 3 });
    await vi.advanceTimersByTimeAsync(400);
    flush();
    expect(draws.at(-1)?.[2]).toBe(gl.UNSIGNED_SHORT);
  } finally { viewer.destroy(); }
});
