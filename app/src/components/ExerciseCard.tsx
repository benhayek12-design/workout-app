import { useId, useState } from 'react';
import { levelColor } from '../body/BodyViewer.js';
import { equipmentText, muscleName, workedMuscles } from '../lib/exercises';
import type { BodyId, Exercise, FormTips } from '../types';
import { ExerciseMotion } from './ExerciseMotion';
import './ExerciseCard.css';

interface ExerciseCardProps {
  exercise: Exercise;
  /** The picked character. Its clip plays when there is one. */
  body: BodyId;
  /** Shows How to do it. The Body tab leaves this out. */
  tips?: FormTips;
}

function HowToDoIt({ tips }: { tips: FormTips }) {
  const [open, setOpen] = useState(false);
  const id = useId();
  return (
    <div className="how-to">
      <button type="button" className="how-to-button" aria-expanded={open} aria-controls={id} onClick={() => setOpen(!open)}>
        How to do it <span aria-hidden="true">{open ? 'Hide' : 'Show'}</span>
      </button>
      <div id={id} hidden={!open}>
        <ol>
          {tips.steps.map((step) => <li key={step}>{step}</li>)}
        </ol>
        <h3>Common mistake</h3>
        <p>{tips.mistake}</p>
      </div>
    </div>
  );
}

/** One exercise. The Body, Exercises and Plan tabs all use it, so it knows nothing about plans or saving. */
export function ExerciseCard({ exercise, body, tips }: ExerciseCardProps) {
  return (
    <article className="exercise-card" key={exercise.id}>
      <ExerciseMotion exercise={exercise} body={body} />
      <h2>{exercise.name}</h2>
      <p className="quiet">{equipmentText(exercise)}</p>
      <ul className="worked" aria-label="Muscles worked">
        {workedMuscles(exercise).map(([id, percent]) => (
          <li key={id}>
            <span className="shade" style={{ background: levelColor(percent / 100) }} />
            {muscleName(id)} <strong>{percent}%</strong>
          </li>
        ))}
      </ul>
      <p>{exercise.description}</p>
      {tips && <HowToDoIt tips={tips} />}
    </article>
  );
}
