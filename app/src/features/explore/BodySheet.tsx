import { useMemo, type Ref, type RefObject } from 'react';
import { ExerciseCard } from '../../components/ExerciseCard';
import { ExerciseList } from '../../components/ExerciseList';
import { Icon } from '../../components/Icon';
import { BackButton, useListPlace } from '../../components/ListAndCard';
import { EXERCISES, muscleName, sectionsFor } from '../../lib/exercises';
import type { BodyId, Exercise, MuscleId } from '../../types';
import './BodySheet.css';

interface BodySheetProps {
  ref: Ref<HTMLElement>;
  muscle: MuscleId;
  exercise?: Exercise;
  onOpen: (exerciseId: string | null) => void;
  onClose: () => void;
  /** How far down the list is. */
  top: RefObject<number>;
  body: BodyId;
}

/** Slides up over the lower part of the body: the exercises for one muscle, or one exercise. */
export function BodySheet({ ref, muscle, exercise, onOpen, onClose, top, body }: BodySheetProps) {
  const sections = useMemo(() => sectionsFor(muscle, EXERCISES), [muscle]);
  const place = useListPlace(top, exercise?.id ?? null);
  return (
    <section ref={ref} className="body-sheet" aria-label={`${muscleName(muscle)} exercises`}
      onKeyDown={(e) => { if (e.key === 'Escape') onClose(); }}>
      {exercise ? (
        <>
          <BackButton label={muscleName(muscle)} onClick={() => onOpen(null)} />
          <div className="body-sheet-scroll" key={exercise.id}>
            <ExerciseCard exercise={exercise} body={body} />
          </div>
        </>
      ) : (
        <div className="body-sheet-scroll" key={muscle} {...place}>
          <ExerciseList sections={sections} onOpen={onOpen} />
        </div>
      )}
      <button type="button" className="close-button" aria-label="Close exercises" onClick={onClose}>
        <Icon name="Close" />
      </button>
    </section>
  );
}
