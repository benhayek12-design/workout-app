import { act } from 'react';
import { createRoot, type Root } from 'react-dom/client';
import { afterEach, beforeEach, expect, test, vi } from 'vitest';
import { App } from '../src/App';
import { EXERCISES, MUSCLES, MUSCLE_GROUPS, TIPS, findExercises, sectionsFor, workedMuscles } from '../src/lib/exercises';
import type { MuscleId } from '../src/types';

// jsdom has no WebGL, so a stand-in takes the place of the 3D body.
const viewer = { setLevels: vi.fn(), turnTo: vi.fn(), focusOn: vi.fn(), destroy: vi.fn() };
const { createBodyViewer, loadBody } = vi.hoisted(() => ({ createBodyViewer: vi.fn(), loadBody: vi.fn() }));
vi.mock('../src/body/BodyViewer.js', () => ({ createBodyViewer, loadBody, levelColor: () => 'red' }));

let page: HTMLElement;
let root: Root;
let reduce: boolean;

const all = (selector: string) => [...page.querySelectorAll<HTMLElement>(selector)];
const text = (selector: string) => page.querySelector(selector)?.textContent;
const button = (name: string, inside = '') =>
  all(`${inside} button`).find((b) => b.getAttribute('aria-label') === name || b.textContent === name)!;
const press = (name: string, inside?: string) => act(async () => button(name, inside).click());
const openRow = (id: string) => act(async () => page.querySelector<HTMLElement>(`[data-exercise="${id}"]`)!.click());
const tapMuscle = (id: MuscleId) => act(async () => createBodyViewer.mock.lastCall![2].onPick(id));
const names = () => all('.exercise-row-name').map((row) => row.textContent);
/** Each heading with its number of rows. */
const lists = () => all('.exercise-section').map((s) =>
  [s.querySelector('h2')!.textContent, s.querySelectorAll('.exercise-row').length]);
const filters = () => all('.filter').map((b) => b.textContent);
const search = () => page.querySelector('input')!;
const type = (words: string) => act(async () => {
  Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value')!.set!.call(search(), words);
  search().dispatchEvent(new Event('input', { bubbles: true }));
});
async function filter(from: string, to: string) {
  await press(from, '.filters');
  await press(to, '.pick');
}

beforeEach(async () => {
  reduce = false;
  vi.stubGlobal('IS_REACT_ACT_ENVIRONMENT', true);
  vi.stubGlobal('matchMedia', () => ({ matches: reduce, addEventListener() {}, removeEventListener() {} }));
  vi.stubGlobal('fetch', async () => new Response('', { status: 404 })); // no clips yet
  vi.clearAllMocks();
  localStorage.clear();
  createBodyViewer.mockReturnValue(viewer);
  loadBody.mockImplementation((id: string) => Promise.resolve(id));
  page = document.body.appendChild(document.createElement('div'));
  root = createRoot(page);
  await act(async () => root.render(<App />));
});

afterEach(() => {
  act(() => root.unmount());
  page.remove();
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

test('the muscle filter has all 28 muscles in five groups, and every exercise has tips', () => {
  expect(MUSCLE_GROUPS.map((g) => g.title)).toEqual(['Arms', 'Chest and shoulders', 'Back and neck', 'Core', 'Hips and legs']);
  expect(MUSCLE_GROUPS.flatMap((g) => g.muscles).sort()).toEqual(MUSCLES.map((m) => m.id).sort());
  expect(EXERCISES).toHaveLength(69);
  expect(Object.keys(TIPS).sort()).toEqual(EXERCISES.map((e) => e.id).sort());
});

test.each(MUSCLES)('$name lists its main exercises first, then the others by %', ({ id, name }) => {
  const sections = sectionsFor(id, EXERCISES);
  const main = sections.find((s) => s.title === 'Main exercises')?.rows ?? [];
  const also = sections.find((s) => s.title === `Also works ${name.toLowerCase()}`)?.rows ?? [];
  expect(sections.flatMap((s) => s.rows)).toEqual([...main, ...also]);
  expect(main.every((r) => r.exercise.mainMuscle === (id === 'outer_quads' ? 'quads' : id))).toBe(true);
  expect(main.length > 0).toBe(!['hip_flexors', 'serratus_anterior'].includes(id));
  expect([...main, ...also].map((r) => r.exercise.id).sort()).toEqual(EXERCISES.filter((e) => e.worked[id]).map((e) => e.id).sort());
  expect(also.map((r) => r.percent)).toEqual(also.map((r) => r.percent!).sort((a, b) => b - a));
  for (const { exercise, percent } of [...main, ...also]) expect(percent).toBe(exercise.worked[id]);
});

test('the special muscles list the right exercises', () => {
  const first = (id: MuscleId) => sectionsFor(id, EXERCISES)[0];
  expect(first('brachialis').rows.map((r) => r.exercise.name).sort()).toEqual(['Cross-body hammer curl', 'Hammer curl']);
  expect(first('outer_quads').rows.map((r) => r.exercise.id)).toEqual(first('quads').rows.map((r) => r.exercise.id));
  expect(first('hip_flexors')).toMatchObject({ title: 'Also works hip flexors', rows: [{ exercise: { name: 'Hanging leg raise' } }, {}, {}] });
  expect(first('serratus_anterior').rows[0].exercise.name).toBe('Push-up');
  expect(first('ankles_feet').rows).toMatchObject([{ exercise: { name: 'Heel-to-toe walk' }, percent: 40 }]);
});

test('search ignores capitals, spaces at the end, curly apostrophes and hyphens', () => {
  expect(findExercises('CURL ', null)).toHaveLength(9);
  expect(findExercises('farmer’s', null).map((e) => e.name)).toEqual(["Farmer's walk"]);
  expect(findExercises('pull up', null).map((e) => e.name)).toEqual(['Pull-up']);
  expect(findExercises('', 'none').every((e) => !e.equipment.length)).toBe(true);
});

test('a tapped muscle opens its list, moves the body and opens a card with its shading', async () => {
  await tapMuscle('biceps');
  expect(lists()).toEqual([['Main exercises', 3], ['Also works biceps', 10]]);
  expect(viewer.focusOn).toHaveBeenLastCalledWith(expect.objectContaining({ muscle: 'biceps', yaw: 0 }));

  await openRow('pull-up');
  const pullUp = EXERCISES.find((e) => e.id === 'pull-up')!;
  expect(text('.exercise-card h2')).toBe('Pull-up');
  expect(all('.worked li').map((li) => li.textContent)).toHaveLength(workedMuscles(pullUp).length);
  expect(text('.worked li')).toContain('Lats 100%');
  expect(viewer.setLevels).toHaveBeenLastCalledWith(expect.objectContaining({ lats: 1, biceps: pullUp.worked.biceps! / 100 }));
  expect(page.querySelector('.how-to')).toBeNull(); // the Body card stays short

  await press('Biceps', '.body-sheet');
  expect(lists()).toHaveLength(2);
  expect(document.activeElement?.getAttribute('data-exercise')).toBe('pull-up');
  await press('Close exercises');
  expect(page.querySelector('.body-sheet')).toBeNull();
  expect(text('h1')).toBe('Biceps');
  expect(viewer.focusOn).toHaveBeenLastCalledWith(null);
});

test('a new character and a visit to another tab keep the muscle and the open card', async () => {
  await tapMuscle('lats');
  await openRow('pull-up');
  await press('Choose character, David selected');
  await press('Athena', '.character-picker');
  expect(text('h1')).toBe('Lats');
  expect(text('.exercise-card h2')).toBe('Pull-up');
  const lats = MUSCLES.find((m) => m.id === 'lats')!;
  expect(createBodyViewer.mock.lastCall![2].focus).toMatchObject({ muscle: 'lats', yaw: lats.faceAngle.gym_girl });
  await press('Plan');
  await press('Body');
  expect(text('.exercise-card h2')).toBe('Pull-up');
});

test('the list goes back to where it was, and a new muscle starts at the top', async () => {
  const list = () => page.querySelector('.body-sheet-scroll')!;
  await tapMuscle('biceps');
  await act(async () => { list().scrollTop = 200; list().dispatchEvent(new Event('scroll')); });
  await openRow('pull-up');
  await press('Biceps', '.body-sheet');
  expect(list().scrollTop).toBe(200);
  await tapMuscle('chest');
  expect(list().scrollTop).toBe(0);
});

test('Week shows an empty body until a workout is checked off', async () => {
  await tapMuscle('chest');
  await press('Week');
  expect(viewer.setLevels).toHaveBeenLastCalledWith({});
  expect(text('.body-tab-header')).toContain('Nothing checked off yet');
  await press('Exercise');
  expect(viewer.setLevels).toHaveBeenLastCalledWith({ chest: 1 });
});

test('the Exercises tab searches and filters together, and Show all exercises clears all three', async () => {
  await press('Exercises');
  expect(lists().map(([title]) => title)).toEqual(MUSCLE_GROUPS.map((g) => g.title));
  expect(names()).toHaveLength(69);
  expect(page.querySelector('.exercise-row-percent')).toBeNull();

  await type('curl');
  expect(names()).toHaveLength(9);
  await filter('All muscles', 'Biceps');
  expect(names()).toHaveLength(6);
  await type('');
  await filter('All equipment', 'Dumbbells');
  expect(lists()).toEqual([['Main exercises', 1], ['Also works biceps', 4]]);

  await openRow('hammer-curl');
  await press('Exercises', '.exercises-back');
  expect(filters()).toEqual(['Biceps', 'Dumbbells']);
  expect(names()).toHaveLength(5);

  await filter('Dumbbells', 'Dip station');
  expect(page.textContent).toContain('No exercises match.');
  await type('zzz');
  await press('Show all exercises');
  expect(names()).toHaveLength(69);
  expect(search().value).toBe('');
  expect(filters()).toEqual(['All muscles', 'All equipment']);
});

test('a filter sheet closes without a choice with Close, Escape or a tap outside', async () => {
  await press('Exercises');
  const ways = [
    () => press('Close', '.pick'),
    () => act(async () => page.querySelector('.pick-sheet')!.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true }))),
    () => act(async () => page.querySelector<HTMLElement>('.pick-backdrop')!.click()),
  ];
  for (const close of ways) {
    button('All muscles', '.filters').focus();
    await press('All muscles', '.filters');
    expect(all('.pick-choices .chip')).toHaveLength(28);
    await close();
    expect(page.querySelector('.pick')).toBeNull();
    expect(document.activeElement).toBe(button('All muscles', '.filters'));
  }
});

test('How to do it opens and closes for all 69 exercises', async () => {
  await press('Exercises');
  for (const { id, name } of EXERCISES) {
    await openRow(id);
    expect(text('.exercise-card h2')).toBe(name);
    const toggle = page.querySelector<HTMLElement>('.how-to-button')!;
    const panel = page.querySelector<HTMLElement>('.how-to-button + div')!;
    expect(panel.hidden, id).toBe(true);
    await act(async () => toggle.click());
    expect(panel.hidden, id).toBe(false);
    expect([...panel.querySelectorAll('li')].map((li) => li.textContent), id).toEqual(TIPS[id].steps);
    expect(panel.querySelector('p')!.textContent, id).toBe(TIPS[id].mistake);
    await act(async () => toggle.click());
    expect(panel.hidden, id).toBe(true);
    await press('Exercises', '.exercises-back');
  }
});

test('start and end pictures take turns about once a second', async () => {
  await press('Exercises');
  vi.useFakeTimers();
  await openRow('pull-up');
  const shown = () => all('.motion img').filter((img) => !img.classList.contains('waiting')).map((img) => img.getAttribute('src'));
  expect(shown()).toEqual([expect.stringContaining('pull-up-start')]);
  await act(async () => vi.advanceTimersByTime(1000));
  expect(shown()).toEqual([expect.stringContaining('pull-up-end')]);
  await act(async () => vi.advanceTimersByTime(1000));
  expect(shown()).toEqual([expect.stringContaining('pull-up-start')]);
});

test('Reduce Motion shows both pictures side by side, and a single still alone', async () => {
  reduce = true;
  await press('Exercises');
  await openRow('pull-up');
  expect(all('.side-by-side img').map((img) => img.getAttribute('alt'))).toEqual(['Pull-up, start', 'Pull-up, end']);
  await press('Exercises', '.exercises-back');
  const stills = EXERCISES.filter((e) => e.pictures.length === 1);
  expect(stills.map((e) => e.name).sort()).toEqual(["Farmer's walk", 'Heel-to-toe walk', 'Plank', 'Side neck hold']);
  for (const { id, name } of stills) {
    await openRow(id);
    expect(all('.motion img').map((img) => img.getAttribute('alt'))).toEqual([name]);
    await press('Exercises', '.exercises-back');
  }
});

test('a picture that does not load leaves a plain box', async () => {
  await press('Exercises');
  await act(async () => void page.querySelector('.exercise-row img')!.dispatchEvent(new Event('error')));
  expect(page.querySelector('.exercise-row')!.querySelector('img')).toBeNull();
  expect(page.querySelector('.exercise-row span.picture')).not.toBeNull();
});
