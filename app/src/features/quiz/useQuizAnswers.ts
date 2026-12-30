import { useEffect, useState } from 'react';
import { QUESTIONS, type Answers } from './questions';

const PREFIX = 'quiz:';

/** False for an answer to a question or an option that is gone. */
function fits(id: string, answer: string) {
  const question = QUESTIONS.find((q) => q.id === id);
  return !!question && (!question.options || question.options.includes(answer));
}

function savedAnswers() {
  const answers: Answers = {};
  try {
    for (const { id } of QUESTIONS) {
      const answer = localStorage.getItem(PREFIX + id);
      if (answer && fits(id, answer)) answers[id] = answer;
    }
  } catch {
    // Reading is blocked. The quiz starts empty.
  }
  return answers;
}

/** The answers, kept on this phone. Each one is saved in its own place, so the app can be open in two Safari tabs
    without one tab overwriting the answers of the other. */
export function useQuizAnswers() {
  const [answers, setAnswers] = useState(savedAnswers);
  /** The phone could not save every answer. They last until the app closes. */
  const [unsaved, setUnsaved] = useState(false);

  // The browser sends this event when another tab saves.
  useEffect(() => {
    function hear({ key, newValue }: StorageEvent) {
      if (!key?.startsWith(PREFIX) || newValue === null) return;
      const id = key.slice(PREFIX.length);
      if (fits(id, newValue)) setAnswers((last) => ({ ...last, [id]: newValue }));
    }
    window.addEventListener('storage', hear);
    return () => window.removeEventListener('storage', hear);
  }, []);

  function answer(id: string, value: string) {
    setAnswers((last) => ({ ...last, [id]: value }));
    try {
      localStorage.setItem(PREFIX + id, value);
    } catch {
      setUnsaved(true);
    }
  }

  return { answers, unsaved, answer };
}
