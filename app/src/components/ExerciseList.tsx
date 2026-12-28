import { equipmentText, type ExerciseSection } from '../lib/exercises';
import { Picture } from './Picture';
import './ExerciseList.css';

interface ExerciseListProps {
  sections: ExerciseSection[];
  onOpen: (exerciseId: string) => void;
}

/** The rows on the Body sheet and the Exercises tab. */
export function ExerciseList({ sections, onOpen }: ExerciseListProps) {
  return sections.map(({ title, rows }) => (
    <section key={title} className="exercise-section">
      <h2>{title}</h2>
      <ul>
        {rows.map(({ exercise, percent }) => (
          <li key={exercise.id}>
            <button type="button" className="exercise-row" data-exercise={exercise.id} onClick={() => onOpen(exercise.id)}>
              <Picture src={exercise.pictures[0]} alt="" lazy />
              <span className="exercise-row-text">
                <span className="exercise-row-name">{exercise.name}</span>{' '}
                <span className="quiet">{equipmentText(exercise)}</span>
              </span>
              {percent !== undefined && <>{' '}<span className="exercise-row-percent">{percent}%</span></>}
            </button>
          </li>
        ))}
      </ul>
    </section>
  ));
}
