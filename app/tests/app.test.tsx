import { act } from 'react';
import { createRoot, type Root } from 'react-dom/client';
import { afterEach, beforeEach, expect, test, vi } from 'vitest';
import { App } from '../src/App';
import type { MuscleId } from '../src/types';

// jsdom has no WebGL, so a stand-in takes the place of the 3D body.
const viewer = { setLevels: vi.fn(), turnTo: vi.fn(), getYaw: () => 0, destroy: vi.fn() };
const createBodyViewer = vi.hoisted(() => vi.fn());
vi.mock('../src/body/BodyViewer.js', () => ({ createBodyViewer }));

let page: HTMLElement;
let root: Root;

const title = () => page.querySelector('h1')?.textContent;
const button = (name: string) => [...page.querySelectorAll('button')].find((b) => b.textContent === name)!;
const press = (name: string) => act(() => button(name).click());
const tapMuscle = (id: MuscleId) => act(() => createBodyViewer.mock.lastCall![1].onPick(id));

beforeEach(() => {
  vi.stubGlobal('IS_REACT_ACT_ENVIRONMENT', true);
  vi.clearAllMocks();
  createBodyViewer.mockReturnValue(viewer);
  page = document.body.appendChild(document.createElement('div'));
  root = createRoot(page);
});

afterEach(() => {
  act(() => root.unmount());
  page.remove();
});

const open = () => act(() => root.render(<App />));

test.each([
  ['chest', 'Chest', 0],
  ['lats', 'Lats', 2.7],
  ['quads', 'Quads', 0],
  ['calves', 'Calves', 2.8],
] as const)('tapping %s names it, shades it and turns the body to it', (id, name, angle) => {
  open();
  tapMuscle(id);
  expect(title()).toBe(name);
  expect(viewer.setLevels).toHaveBeenLastCalledWith({ [id]: 1 });
  expect(viewer.turnTo).toHaveBeenLastCalledWith(angle);
});

test('Front and Back turn the body, even when pressed twice', () => {
  open();
  press('Back');
  expect(viewer.turnTo).toHaveBeenLastCalledWith(Math.PI);
  press('Front');
  expect(viewer.turnTo).toHaveBeenLastCalledWith(0);
  viewer.turnTo.mockClear();
  press('Front'); // the user may have dragged the body since
  expect(viewer.turnTo).toHaveBeenCalledWith(0);
});

test('leaving the Body tab destroys the viewer and coming back keeps the muscle', () => {
  open();
  tapMuscle('lats');
  press('Plan');
  expect(title()).toBe('Plan');
  expect(viewer.destroy).toHaveBeenCalledTimes(1);
  press('Body');
  expect(title()).toBe('Lats');
  expect(createBodyViewer.mock.lastCall![1].yaw).toBe(2.7);
});

test('the body is drawn again if iOS drops the drawing', () => {
  open();
  act(() => void page.querySelector('canvas')!.dispatchEvent(new Event('webglcontextlost')));
  expect(viewer.destroy).toHaveBeenCalledTimes(1);
  expect(createBodyViewer).toHaveBeenCalledTimes(2);
  expect(page.querySelectorAll('canvas')).toHaveLength(1);
});

test('a list of all 25 muscles shows if the 3D body fails', () => {
  createBodyViewer.mockImplementation(() => {
    throw new Error('no WebGL');
  });
  open();
  expect(page.querySelectorAll('.muscle-list button')).toHaveLength(25);
  press('Calves');
  expect(title()).toBe('Calves');
  expect(button('Calves').getAttribute('aria-pressed')).toBe('true');
});
