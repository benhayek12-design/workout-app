import { useState, type RefObject } from 'react';
import { useListPlace } from '../../components/ListAndCard';
import { QUESTION_COUNT, SECTIONS, answeredCount, answersText, type Question } from './questions';
import type { useQuizAnswers } from './useQuizAnswers';
import './QuizTab.css';

interface QuizTabProps {
  /** App keeps the answers, so they are still there after a visit to another tab. */
  quiz: ReturnType<typeof useQuizAnswers>;
  /** How far down the quiz is. */
  top: RefObject<number>;
}

interface AskProps {
  question: Question;
  answer?: string;
  onAnswer: (answer: string) => void;
}

function Ask({ question, answer = '', onAnswer }: AskProps) {
  const { id, ask, options, rows = 2 } = question;
  if (!options) {
    return (
      <div className="quiz-question">
        <label htmlFor={`quiz-${id}`}>{ask}</label>
        <textarea id={`quiz-${id}`} rows={rows} value={answer} onChange={(e) => onAnswer(e.target.value)} />
      </div>
    );
  }
  return (
    <fieldset className="quiz-question">
      <legend>{ask}</legend>
      <div className="quiz-options">
        {options.map((option) => (
          <label key={option} className="quiz-option" data-picked={option === answer}>
            <input type="radio" name={id} value={option} checked={option === answer} onChange={() => onAnswer(option)} />
            {option}
          </label>
        ))}
      </div>
    </fieldset>
  );
}

/** Temporary. Asks what people think of the app. Nothing leaves the phone until the user sends it. */
export function QuizTab({ quiz, top }: QuizTabProps) {
  const { answers, unsaved } = quiz;
  const place = useListPlace(top, null);
  const [result, setResult] = useState<'sent' | 'copied' | 'failed' | null>(null);
  const answered = answeredCount(answers);
  const canShare = typeof navigator.share === 'function';

  function answer(id: string, value: string) {
    setResult(null); // the last message was about the older answers
    quiz.answer(id, value);
  }

  async function copy() {
    try {
      await navigator.clipboard.writeText(answersText(answers));
      setResult('copied');
    } catch {
      setResult('failed');
    }
  }

  async function send() {
    setResult(null);
    try {
      await navigator.share({ text: answersText(answers) });
      setResult('sent');
    } catch (error) {
      // AbortError: the user closed the share sheet.
      if ((error as Error).name !== 'AbortError') setResult('failed');
    }
  }

  return (
    <div className="quiz-tab">
      <header className="quiz-header">
        <h1 className="page-title">Quiz</h1>
        <p className="quiet">{answered} of {QUESTION_COUNT} answered</p>
        {unsaved && <p className="quiz-unsaved" role="alert">Your phone cannot save all your answers. Send them before you close the app.</p>}
      </header>
      <div className="quiz-scroll" {...place}>
        <p>You can look at the other tabs at any time. Your answers stay here. Skip any question you want.</p>

        {SECTIONS.map(({ title, about, questions }) => (
          <section key={title} className="quiz-section">
            <h2>{title}</h2>
            {about && <p>{about}</p>}
            {questions.map((question) => (
              <Ask key={question.id} question={question} answer={answers[question.id]}
                onAnswer={(value) => answer(question.id, value)} />
            ))}
          </section>
        ))}

        <section className="quiz-section">
          <h2>Send your answers</h2>
          <p>
            {canShare
              ? 'Tap Send my answers and pick Messages or email. Send them to the person who gave you this app.'
              : 'Tap Copy my answers. Paste them in a message to the person who gave you this app.'}
          </p>
          <div className="quiz-buttons">
            {canShare && <button type="button" className="button main" disabled={!answered} onClick={send}>Send my answers</button>}
            <button type="button" className={canShare ? 'button' : 'button main'} disabled={!answered} onClick={copy}>Copy my answers</button>
          </div>
          <p role="status">
            {!answered && 'Answer a question first.'}
            {result === 'sent' && 'Thank you for your answers.'}
            {result === 'copied' && 'Copied. Now paste them in a message.'}
            {result === 'failed' && 'That did not work. Select the text below, copy it and send it.'}
          </p>
          {result === 'failed' && <textarea readOnly rows={8} aria-label="Your answers" value={answersText(answers)} />}
        </section>
      </div>
    </div>
  );
}
