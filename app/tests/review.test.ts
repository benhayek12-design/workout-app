import { expect, test } from 'vitest';
import {
  MAX_ZOOM, degrees, fit, project, reframe, setStrokes, unproject, type Stroke,
} from '../src/features/explore/review';

const phone = { width: 390, height: 510 };
const front = fit(0);

test('two fingers can zoom and move the same spot at once', () => {
  const start = { x: 215, y: 82 }, end = { x: 191, y: 210 };
  const jaw = unproject(start, front, phone);
  const view = reframe(front, phone, 4, start, end);
  const pixel = project(jaw, view, phone);
  expect(pixel.x).toBeCloseTo(end.x);
  expect(pixel.y).toBeCloseTo(end.y);
});

test('pan preserves the marked point at every screen size', () => {
  const point = { x: -.032, y: 1.67 };
  for (const size of [phone, { width: 375, height: 660 }, { width: 430, height: 710 }, { width: 800, height: 300 }]) {
    const current = { ...front, y: 1.63, zoom: 5 };
    const location = project(point, current, size);
    const moved = { x: location.x + 18, y: location.y + 32 };
    const camera = reframe(current, size, 1, location, moved);
    const after = unproject(moved, camera, size);
    expect(after.x).toBeCloseTo(point.x);
    expect(after.y).toBeCloseTo(point.y);
  }
});

test('zoom is bounded and returning to fit restores the original framing and angle', () => {
  const side = fit(-Math.PI / 2);
  const center = { x: 195, y: 255 };
  const close = reframe(side, phone, 100, center, { x: 5000, y: 5000 });
  expect(close.zoom).toBe(MAX_ZOOM);
  expect(Math.abs(close.x)).toBeLessThan(.4);
  expect(close.y).toBeLessThanOrEqual(1.8);
  expect(reframe(close, phone, .01, center)).toEqual(side);
  expect(degrees(side.yaw)).toBe(270);
  expect(degrees(Math.PI * 6)).toBe(0);
});

test('different angles have independent drawings and a cleared view can be restored', () => {
  const blue: Stroke = { color: 'blue', points: [{ x: 0, y: 1 }] };
  const red: Stroke = { ...blue, color: 'red' };
  const back = fit(Math.PI);
  const both = setStrokes(setStrokes([], front, [blue]), back, [red]);
  const close = { ...front, zoom: 3 };
  const more = setStrokes(both, close, [blue, red]);
  expect(more).toEqual([{ camera: close, strokes: [blue, red] }, { camera: back, strokes: [red] }]);
  const cleared = setStrokes(more, back, []);
  expect(cleared).toEqual([more[0]]);
  expect(setStrokes(cleared, back, [red])).toEqual(more);
  expect(both[0].strokes).toEqual([blue]);
});
