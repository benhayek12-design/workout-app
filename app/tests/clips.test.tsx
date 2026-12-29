import { act } from 'react';
import { createRoot, type Root } from 'react-dom/client';
import { afterEach, beforeEach, expect, test, vi } from 'vitest';
import { ExerciseMotion } from '../src/components/ExerciseMotion';
import { clipFor } from '../src/lib/clips';
import { EXERCISES } from '../src/lib/exercises';
import type { BodyId } from '../src/types';

const clips = { female: ['hammer-curl'], muscle: ['hammer-curl', 'push-up'] };
const fetched = vi.fn(async () => ({ ok: true, json: async () => clips }));
let page: HTMLElement;
let root: Root;
let reduce: boolean;

const show = (id: string, body: BodyId) => act(async () =>
  root.render(<ExerciseMotion key={id} exercise={EXERCISES.find((e) => e.id === id)!} body={body} />));
const video = () => page.querySelector('video');
const pictures = () => page.querySelectorAll('img').length;

beforeEach(() => {
  reduce = false;
  vi.stubGlobal('IS_REACT_ACT_ENVIRONMENT', true);
  vi.stubGlobal('matchMedia', () => ({ matches: reduce, addEventListener() {}, removeEventListener() {} }));
  vi.stubGlobal('fetch', fetched);
  page = document.body.appendChild(document.createElement('div'));
  root = createRoot(page);
});

afterEach(() => {
  act(() => root.unmount());
  page.remove();
  vi.unstubAllGlobals();
});

test('the picked character plays, then Hercules, then the pictures', async () => {
  await show('hammer-curl', 'female');
  expect(video()!.getAttribute('src')).toMatch(/clips\/female\/hammer-curl\.mp4$/);
  expect(video()!.getAttribute('poster')).toMatch(/clips\/female\/hammer-curl\.webp$/);
  expect(video()!.muted).toBe(true);
  expect(video()!.controls).toBe(false);
  await show('hammer-curl', 'david'); // a new character with the card open
  expect(video()!.getAttribute('src')).toMatch(/clips\/muscle\/hammer-curl\.mp4$/);
  await show('pull-up', 'david');
  expect(video()).toBeNull();
  expect(pictures()).toBe(2);
  expect(fetched).toHaveBeenCalledTimes(1); // the list is read once
});

test('only the button pauses the clip', async () => {
  const play = vi.spyOn(HTMLMediaElement.prototype, 'play').mockResolvedValue();
  const pause = vi.spyOn(HTMLMediaElement.prototype, 'pause').mockReturnValue();
  await show('hammer-curl', 'female');
  const button = () => page.querySelector('button')!;
  const says = (type: string) => act(async () => void video()!.dispatchEvent(new Event(type)));
  expect(button().getAttribute('aria-label')).toBe('Play video'); // it has not started yet
  await says('play');
  expect(button().getAttribute('aria-label')).toBe('Pause video');
  await act(async () => video()!.click());
  expect(pause).not.toHaveBeenCalled();
  await act(async () => button().click());
  expect(pause).toHaveBeenCalledOnce();
  await says('pause');
  await act(async () => button().click());
  expect(play).toHaveBeenCalledOnce();
  vi.restoreAllMocks();
});

test('a clip that does not load, or Reduce Motion, shows the pictures', async () => {
  await show('push-up', 'muscle');
  await act(async () => void video()!.dispatchEvent(new Event('error')));
  expect(video()).toBeNull();
  expect(pictures()).toBe(2);
  reduce = true;
  await show('hammer-curl', 'female');
  expect(video()).toBeNull();
  expect(page.querySelector('.side-by-side')).not.toBeNull();
});

test('no list means no clip', () => {
  expect(clipFor({}, 'hammer-curl', 'david')).toBeUndefined();
});
