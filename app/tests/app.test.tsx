import { act } from 'react';
import { createRoot, type Root } from 'react-dom/client';
import { afterEach, beforeEach, expect, test, vi } from 'vitest';
import muscles from '../src/data/muscles.json';
import { App } from '../src/App';
import type { MuscleId } from '../src/types';

// jsdom has no WebGL, so a stand-in takes the place of the 3D body.
const viewer = { setLevels: vi.fn(), turnTo: vi.fn(), getYaw: () => 0, setReview: vi.fn(), destroy: vi.fn() };
const { createBodyViewer, loadBody } = vi.hoisted(() => ({ createBodyViewer: vi.fn(), loadBody: vi.fn() }));
vi.mock('../src/body/BodyViewer.js', () => ({ createBodyViewer, loadBody }));

let page: HTMLElement;
let root: Root;

const title = () => page.querySelector('h1')?.textContent;
const button = (name: string) => [...page.querySelectorAll('button')].find((b) => b.textContent === name)!;
const press = (name: string) => act(async () => button(name).click());
/** Which body is on screen. */
const shape = () => createBodyViewer.mock.lastCall![1];
const tapMuscle = (id: MuscleId) => act(() => createBodyViewer.mock.lastCall![2].onPick(id));

beforeEach(() => {
  vi.stubGlobal('IS_REACT_ACT_ENVIRONMENT', true);
  vi.clearAllMocks();
  localStorage.clear();
  createBodyViewer.mockReturnValue(viewer);
  loadBody.mockImplementation((id: string) => Promise.resolve(id)); // the name stands in for the shape
  page = document.body.appendChild(document.createElement('div'));
  root = createRoot(page);
});

afterEach(() => {
  act(() => root.unmount());
  page.remove();
  vi.unstubAllGlobals();
});

const open = () => act(async () => root.render(<App />));

test.each([
  ['chest', 'Chest', 0],
  ['lats', 'Lats', 2.7],
  ['quads', 'Quads', 0],
  ['calves', 'Calves', 2.8],
] as const)('tapping %s names it, shades it and turns the body to it', async (id, name, angle) => {
  await open();
  tapMuscle(id);
  expect(title()).toBe(name);
  expect(viewer.setLevels).toHaveBeenLastCalledWith({ [id]: 1 });
  expect(viewer.turnTo).toHaveBeenLastCalledWith(angle);
});

test('Front and Back turn the body, even when pressed twice', async () => {
  await open();
  await press('Back');
  expect(viewer.turnTo).toHaveBeenLastCalledWith(Math.PI);
  await press('Front');
  expect(viewer.turnTo).toHaveBeenLastCalledWith(0);
  viewer.turnTo.mockClear();
  await press('Front'); // the user may have dragged the body since
  expect(viewer.turnTo).toHaveBeenCalledWith(0);
});

test('leaving the Body tab destroys the viewer and coming back keeps the muscle', async () => {
  await open();
  tapMuscle('lats');
  await press('Plan');
  expect(title()).toBe('Plan');
  expect(viewer.destroy).toHaveBeenCalledTimes(1);
  await press('Body');
  expect(title()).toBe('Lats');
  expect(createBodyViewer.mock.lastCall![2].yaw).toBe(2.7);
});

test('the body is drawn again if iOS drops the drawing', async () => {
  await open();
  await act(async () => void page.querySelector('canvas')!.dispatchEvent(new Event('webglcontextlost')));
  expect(viewer.destroy).toHaveBeenCalledTimes(1);
  expect(createBodyViewer).toHaveBeenCalledTimes(2);
  expect(page.querySelectorAll('canvas')).toHaveLength(1);
});

test('a list of all 28 muscles shows if the 3D body fails', async () => {
  createBodyViewer.mockImplementation(() => {
    throw new Error('no WebGL');
  });
  await open();
  expect(page.querySelectorAll('.muscle-list li')).toHaveLength(28);
  expect(button('Review')).toBeUndefined();
  await press('Calves');
  expect(title()).toBe('Calves');
  expect(button('Calves').getAttribute('aria-pressed')).toBe('true');
});

test('review hides workout shading, uses the existing viewer and restores the selected muscle', async () => {
  vi.stubGlobal('ResizeObserver', class { observe() {} disconnect() {} });
  const context = vi.spyOn(HTMLCanvasElement.prototype, 'getContext').mockReturnValue(null);
  try {
    await open();
    await press('Muscle');
    tapMuscle('chest');
    await press('Review');
    expect(viewer.setLevels).toHaveBeenLastCalledWith({});
    expect(viewer.setReview).toHaveBeenLastCalledWith({ x: 0, y: 0.9, zoom: 1, yaw: 0 }, false);
    expect(page.querySelector('.review-pad')).not.toBeNull();
    expect(button('Back')).toBeUndefined();
    await press('Draw');
    expect(button('Draw').getAttribute('aria-pressed')).toBe('true');
    await press('Done');
    expect(title()).toBe('Chest');
    expect(viewer.setLevels).toHaveBeenLastCalledWith({ chest: 1 });
    expect(viewer.setReview).toHaveBeenLastCalledWith(null);
    expect(createBodyViewer).toHaveBeenCalledTimes(2);
  } finally {
    context.mockRestore();
  }
});

test('the app opens with David and remembers a switch to the muscle body', async () => {
  await open();
  expect(shape()).toBe('david');
  expect(button('David').getAttribute('aria-pressed')).toBe('true');
  expect(loadBody).not.toHaveBeenCalledWith('muscle'); // not downloaded until it is picked

  await press('Muscle');
  expect(shape()).toBe('muscle');
  expect(button('Muscle').getAttribute('aria-pressed')).toBe('true');
  expect(page.querySelectorAll('canvas')).toHaveLength(1);

  act(() => root.unmount());
  root = createRoot(page);
  loadBody.mockClear();
  await open();
  expect(shape()).toBe('muscle');
  expect(loadBody).not.toHaveBeenCalledWith('david');
});

test.each([
  ['Female', 'female'],
  ['Gym Girl', 'gym_girl'],
] as const)('%s loads on demand, keeps the muscle and is restored after reopening', async (label, id) => {
  await open();
  expect(loadBody).not.toHaveBeenCalledWith(id);
  tapMuscle('lats');
  await press(label);
  expect(shape()).toBe(id);
  expect(title()).toBe('Lats');
  expect(viewer.setLevels).toHaveBeenLastCalledWith({ lats: 1 });
  expect(createBodyViewer.mock.lastCall![2].yaw).toBe(muscles.find(m => m.id === 'lats')!.faceAngle[id]);

  act(() => root.unmount());
  root = createRoot(page);
  loadBody.mockClear();
  await open();
  expect(loadBody).toHaveBeenCalledExactlyOnceWith(id);
  expect(button(label).getAttribute('aria-pressed')).toBe('true');
});

test('an unknown saved body falls back to David', async () => {
  localStorage.setItem('body', 'missing');
  await open();
  expect(shape()).toBe('david');
});

test('switching bodies keeps the muscle and turns to its angle on the new body', async () => {
  await open();
  tapMuscle('side_delts');
  await press('Muscle');
  expect(title()).toBe('Side shoulders');
  expect(viewer.setLevels).toHaveBeenLastCalledWith({ side_delts: 1 });
  expect(createBodyViewer.mock.lastCall![2].yaw).toBe(-1.3);
  await press('David');
  expect(createBodyViewer.mock.lastCall![2].yaw).toBe(1.3);
});

test('a slow download is ignored once the user picks the other body', async () => {
  let arrive = (_: string) => {};
  loadBody.mockImplementationOnce(() => new Promise((done) => (arrive = done)));
  await open();
  expect(page.textContent).toContain('Loading the body');
  await press('Muscle');
  expect(page.textContent).not.toContain('Loading the body');
  await act(async () => arrive('david'));
  expect(createBodyViewer).toHaveBeenCalledTimes(1);
  expect(shape()).toBe('muscle');
});

test('a failed download shows the list, and another tap tries again', async () => {
  await open();
  loadBody.mockRejectedValueOnce(new Error('offline'));
  await press('Muscle');
  expect(page.textContent).toContain('The body did not load');
  expect(page.querySelectorAll('.muscle-list li')).toHaveLength(28);
  await press('Muscle');
  expect(page.querySelector('.muscle-list')).toBeNull();
  expect(shape()).toBe('muscle');
});
