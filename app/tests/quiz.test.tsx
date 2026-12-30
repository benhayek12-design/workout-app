import { act } from 'react';
import { createRoot, type Root } from 'react-dom/client';
import { afterEach, beforeEach, expect, test, vi } from 'vitest';
import { App } from '../src/App';
import { QUESTION_COUNT, SECTIONS } from '../src/features/quiz/questions';

// jsdom has no WebGL, so a stand-in takes the place of the 3D body.
const viewer = { setLevels: vi.fn(), turnTo: vi.fn(), focusOn: vi.fn(), destroy: vi.fn() };
const { createBodyViewer, loadBody } = vi.hoisted(() => ({ createBodyViewer: vi.fn(), loadBody: vi.fn() }));
vi.mock('../src/body/BodyViewer.js', () => ({ createBodyViewer, loadBody, levelColor: () => 'red' }));

let page: HTMLElement;
let root: Root;

const button = (name: string) => [...page.querySelectorAll('button')].find((b) => b.textContent === name)!;
const press = (name: string) => act(async () => button(name).click());
const choice = (id: string, option: string) =>
  page.querySelector<HTMLInputElement>(`input[name="${id}"][value="${option}"]`)!;
const pick = (id: string, option: string) => act(async () => choice(id, option).click());
const box = (id: string) => page.querySelector<HTMLTextAreaElement>(`#quiz-${id}`)!;
const write = (id: string, words: string) => act(async () => {
  Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, 'value')!.set!.call(box(id), words);
  box(id).dispatchEvent(new Event('input', { bubbles: true }));
});
const status = () => page.querySelector('[role="status"]')!.textContent;
/** Gives the browser a share sheet or a clipboard, which jsdom does not have. */
const give = (name: 'share' | 'clipboard', value: unknown) =>
  Object.defineProperty(navigator, name, { value, configurable: true });

async function open() {
  root = createRoot(page);
  await act(async () => root.render(<App />));
  await press('Quiz');
}

beforeEach(() => {
  vi.stubGlobal('IS_REACT_ACT_ENVIRONMENT', true);
  vi.clearAllMocks();
  localStorage.clear();
  createBodyViewer.mockReturnValue(viewer);
  loadBody.mockImplementation((id: string) => Promise.resolve(id));
  page = document.body.appendChild(document.createElement('div'));
});

afterEach(() => {
  act(() => root.unmount());
  page.remove();
  Reflect.deleteProperty(navigator, 'share');
  Reflect.deleteProperty(navigator, 'clipboard');
  vi.unstubAllGlobals();
});

test('the quiz asks about each tab and the whole app, and ends with notes', async () => {
  await open();
  expect([...page.querySelectorAll('h2')].map((h) => h.textContent)).toEqual(
    ['Body tab', 'Exercises tab', 'Plan tab', 'The whole app', 'Notes', 'Send your answers']);
  expect(page.querySelectorAll('.quiz-question')).toHaveLength(QUESTION_COUNT);
  for (const area of page.querySelectorAll('textarea')) expect(area.labels).toHaveLength(1);
  expect(page.textContent).toContain(`0 of ${QUESTION_COUNT} answered`);
  const ids = SECTIONS.flatMap((s) => s.questions.map((q) => q.id));
  expect(new Set(ids).size).toBe(ids.length);
});

test('answers and notes are kept after another tab and after reopening', async () => {
  await open();
  await pick('card-add', 'My own notes');
  await pick('card-add', 'A rest timer');
  await write('notes', 'More leg videos');
  await write('exercises-missing', 'Leg press');
  await press('Plan');
  await press('Quiz');
  expect(choice('card-add', 'A rest timer').checked).toBe(true);
  expect(choice('card-add', 'My own notes').checked).toBe(false);

  act(() => root.unmount());
  await open();
  expect(choice('card-add', 'A rest timer').checked).toBe(true);
  expect(box('notes').value).toBe('More leg videos');
  expect(box('exercises-missing').value).toBe('Leg press');
  expect(page.textContent).toContain(`3 of ${QUESTION_COUNT} answered`);
});

test('a second Safari tab adds its answers here, and neither tab overwrites the other', async () => {
  await open();
  await pick('body-tap', 'Hard');
  const other = (key: string, newValue: string) => act(async () => {
    localStorage.setItem(key, newValue);
    window.dispatchEvent(new StorageEvent('storage', { key, newValue }));
  });
  await other('quiz:plan-kind', 'My own plan');
  await other('quiz:card-add', 'More videos'); // not a choice
  await other('body', 'female'); // not the quiz
  expect(choice('plan-kind', 'My own plan').checked).toBe(true);
  expect(page.textContent).toContain(`2 of ${QUESTION_COUNT} answered`);
  localStorage.setItem('quiz:app-use', 'No'); // saved, but this tab has not heard about it yet
  await write('notes', 'Nice');
  expect(['body-tap', 'plan-kind', 'app-use', 'notes'].map((id) => localStorage.getItem(`quiz:${id}`)))
    .toEqual(['Hard', 'My own plan', 'No', 'Nice']);
});

test('if the phone cannot save, the quiz says so and keeps the answers while the app is open', async () => {
  // The phone is full: the older answer can be read, but nothing new can be saved.
  vi.stubGlobal('localStorage', {
    getItem: (key: string) => (key === 'quiz:body-tap' ? 'Easy' : null),
    setItem() { throw new Error('full'); },
  });
  await open();
  expect(page.querySelector('[role="alert"]')).toBeNull();
  await pick('body-tap', 'Hard');
  await pick('plan-kind', 'My own plan');
  expect(page.querySelector('[role="alert"]')!.textContent).toContain('cannot save all');
  await press('Plan');
  await press('Quiz');
  expect(page.querySelector('[role="alert"]')).not.toBeNull();
  expect(choice('body-tap', 'Hard').checked).toBe(true); // not the older Easy
  expect(choice('plan-kind', 'My own plan').checked).toBe(true);
});

test('a saved answer that is no longer a choice is left out', async () => {
  localStorage.setItem('quiz:card-add', 'More videos');
  localStorage.setItem('quiz:gone', 'Yes');
  localStorage.setItem('quiz:plan-kind', 'No plan');
  await open();
  expect(page.textContent).toContain(`1 of ${QUESTION_COUNT} answered`);
  expect(choice('plan-kind', 'No plan').checked).toBe(true);
});

test('Send opens the share sheet with only what was answered', async () => {
  const share = vi.fn().mockResolvedValue(undefined);
  give('share', share);
  await open();
  expect(button('Send my answers').disabled).toBe(true);
  await pick('body-tap', 'Easy');
  await pick('plan-kind', 'My own plan');
  await write('app-broken', 'The search');
  await write('app-more', '   '); // only spaces
  await write('notes', '  Add a timer ');
  await press('Send my answers');
  expect(share).toHaveBeenCalledExactlyOnceWith({
    text: [
      'Workout app quiz',
      'Body tab\n- How easy was it to tap the muscle you wanted? Easy',
      'Plan tab\n- Which plan would you use? My own plan',
      'The whole app\n- What broke or confused you? The search',
      'Notes\n- What would you change, add or take out? Add a timer',
    ].join('\n\n'),
  });
  expect(status()).toContain('Thank you');
  await pick('plan-kind', 'No plan'); // the thanks was for the older answers
  expect(status()).toBe('');
});

test('closing the share sheet does not copy or say thank you', async () => {
  const writeText = vi.fn();
  give('share', vi.fn().mockResolvedValueOnce(undefined).mockRejectedValue(new DOMException('closed', 'AbortError')));
  give('clipboard', { writeText });
  await open();
  await pick('app-use', 'Yes');
  await press('Send my answers');
  expect(status()).toContain('Thank you');
  await press('Send my answers'); // opened again, then closed
  expect(writeText).not.toHaveBeenCalled();
  expect(status()).toBe('');
});

test('if sharing fails the text shows, and the clipboard is left alone', async () => {
  const writeText = vi.fn();
  give('share', vi.fn().mockRejectedValue(new DOMException('no', 'NotAllowedError')));
  give('clipboard', { writeText });
  await open();
  await pick('app-use', 'Yes');
  await press('Send my answers');
  expect(writeText).not.toHaveBeenCalled();
  expect(page.querySelector<HTMLTextAreaElement>('[aria-label="Your answers"]')!.value).toContain('Would you use this app for your workouts? Yes');
});

test('without a share sheet the answers can be copied', async () => {
  const writeText = vi.fn().mockResolvedValue(undefined);
  give('clipboard', { writeText });
  await open();
  expect(button('Send my answers')).toBeUndefined();
  await write('notes', 'Only a note');
  await press('Copy my answers');
  expect(writeText).toHaveBeenCalledExactlyOnceWith('Workout app quiz\n\nNotes\n- What would you change, add or take out? Only a note');
  expect(status()).toContain('Copied');
});

test('if copying is blocked the text shows, so nothing is lost', async () => {
  give('clipboard', { writeText: vi.fn().mockRejectedValue(new Error('blocked')) });
  await open();
  await pick('app-use', 'Maybe');
  await press('Copy my answers');
  expect(page.querySelector<HTMLTextAreaElement>('[aria-label="Your answers"]')!.value)
    .toBe('Workout app quiz\n\nThe whole app\n- Would you use this app for your workouts? Maybe');
});
