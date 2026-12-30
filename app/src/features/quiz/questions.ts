/** Temporary. The words of the quiz and the text that gets sent. See _shared/product.md. */

export interface Question {
  /** Answers are saved under this, so keep it when the words change. */
  id: string;
  ask: string;
  /** Without options, the user writes the answer. */
  options?: readonly string[];
  /** Lines in the text box of a written question. */
  rows?: number;
}

/** Question ID to the picked option or the written answer. */
export type Answers = Record<string, string>;

const EASY = ['Easy', 'Sometimes hard', 'Hard'];

// Ben wants it short. Ask only what tells him what to change or build next, so no scores from 1 to 5.
export const SECTIONS: { title: string; about?: string; questions: Question[] }[] = [
  {
    title: 'Body tab',
    questions: [
      { id: 'body-tap', ask: 'How easy was it to tap the muscle you wanted?', options: EASY },
    ],
  },
  {
    title: 'Exercises tab',
    questions: [
      { id: 'exercises-find', ask: 'How easy was it to find an exercise?', options: EASY },
      { id: 'card-length', ask: 'Open an exercise. How is the length of the text?', options: ['Too short', 'Just right', 'Too long'] },
      { id: 'card-clear', ask: 'Is “How to do it” clear?', options: ['Yes', 'Sort of', 'No'] },
      { id: 'card-video', ask: 'Hammer curl has a video. Does every exercise need one?', options: ['Yes', 'No, pictures are enough'] },
      { id: 'card-add', ask: 'What would you add to an exercise first?', options: ['My own notes', 'The weight I used', 'A rest timer', 'Nothing'] },
      { id: 'exercises-missing', ask: 'Which exercise is missing?' },
    ],
  },
  {
    title: 'Plan tab',
    about: 'This tab is empty for now. You will pick a weekly plan there and check off each exercise.',
    questions: [
      { id: 'plan-kind', ask: 'Which plan would you use?', options: ['A ready-made plan', 'My own plan', 'No plan'] },
      { id: 'plan-want', ask: 'What should the Plan tab do?' },
    ],
  },
  {
    title: 'The whole app',
    questions: [
      { id: 'app-broken', ask: 'What broke or confused you?' },
      { id: 'app-use', ask: 'Would you use this app for your workouts?', options: ['Yes', 'Maybe', 'No'] },
      { id: 'app-more', ask: 'What would make you use it more?' },
    ],
  },
  {
    title: 'Notes',
    questions: [
      { id: 'notes', ask: 'What would you change, add or take out?', rows: 5 },
    ],
  },
];

export const QUESTIONS = SECTIONS.flatMap((section) => section.questions);
export const QUESTION_COUNT = QUESTIONS.length;
export const answeredCount = (answers: Answers) => QUESTIONS.filter(({ id }) => answers[id]?.trim()).length;

/** The message that the user sends. It leaves out what was skipped. */
export function answersText(answers: Answers) {
  const parts = SECTIONS.map(({ title, questions }) => {
    const lines = questions.filter(({ id }) => answers[id]?.trim()).map(({ id, ask }) => `- ${ask} ${answers[id].trim()}`);
    return lines.length ? [title, ...lines].join('\n') : '';
  });
  return ['Workout app quiz', ...parts].filter(Boolean).join('\n\n');
}
