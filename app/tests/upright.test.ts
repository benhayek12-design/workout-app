import { afterEach, beforeEach, expect, test, vi } from 'vitest';
import { keepUpright, pointOn, sizeOf } from '../src/lib/upright';

let matches: boolean;
const turn = (angle: number, sideways = angle % 180 !== 0) => {
  matches = sideways;
  vi.stubGlobal('orientation', angle);
  window.dispatchEvent(new Event('orientationchange'));
};
const top = () => document.documentElement.dataset.phoneTop;

beforeEach(() => {
  matches = false;
  vi.stubGlobal('orientation', 0);
  vi.stubGlobal('matchMedia', () => ({ get matches() { return matches; } }));
  keepUpright();
});

afterEach(() => {
  turn(0);
  vi.unstubAllGlobals();
});

test('the app turns back on a sideways phone, both ways, and is normal again upright', () => {
  expect(top()).toBeUndefined();
  turn(90);
  expect(top()).toBe('left');
  turn(-90);
  expect(top()).toBe('right');
  turn(270);
  expect(top()).toBe('right');
  turn(0);
  expect(top()).toBeUndefined();
});

test('a tablet, a computer and an open keyboard do not turn the app', () => {
  turn(90, false);
  expect(top()).toBeUndefined();
  turn(0, true);
  expect(top()).toBeUndefined();
});

// The app is 300 wide and 700 tall. A sideways phone draws it 700 wide and 300 tall, 10 from the top.
test.each([
  [90, 700, 300, { clientX: 200, clientY: 260 }],
  [-90, 700, 300, { clientX: 500, clientY: 60 }],
  [0, 300, 700, { clientX: 50, clientY: 210 }],
])('at %i degrees a touch and the size are the same as on an upright phone', (angle, width, height, touch) => {
  turn(angle);
  const element = document.createElement('div');
  element.getBoundingClientRect = () =>
    ({ left: 0, top: 10, right: width, bottom: 10 + height, width, height }) as DOMRect;
  expect(sizeOf(element)).toEqual({ width: 300, height: 700 });
  expect(pointOn(element, touch)).toEqual({ x: 50, y: 200 });
});
