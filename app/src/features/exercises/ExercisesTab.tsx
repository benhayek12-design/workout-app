import { useMemo, useState, type RefObject } from 'react';
import { ExerciseCard } from '../../components/ExerciseCard';
import { ExerciseList } from '../../components/ExerciseList';
import { Icon } from '../../components/Icon';
import { BackButton, useListPlace } from '../../components/ListAndCard';
import {
  EQUIPMENT, EXERCISES, MUSCLE_GROUPS, TIPS, equipmentName, findExercises, muscleName, sectionsFor, type EquipmentFilter,
} from '../../lib/exercises';
import type { BodyId, MuscleId } from '../../types';
import { PickSheet } from './PickSheet';
import './ExercisesTab.css';

/** What the user is looking at. App keeps it while the app is open, and it resets when the app is reopened. */
export interface Browsing {
  query: string;
  muscle: MuscleId | null;
  equipment: EquipmentFilter | null;
  /** The exercise whose card is open. */
  open: string | null;
}

export const EVERYTHING: Browsing = { query: '', muscle: null, equipment: null, open: null };

const MUSCLE_CHOICES = MUSCLE_GROUPS.map(({ title, muscles }) =>
  ({ title, choices: muscles.map((id) => ({ id, label: muscleName(id) })) }));

interface ExercisesTabProps {
  browsing: Browsing;
  onBrowse: (next: Browsing) => void;
  /** How far down the list is. */
  top: RefObject<number>;
  body: BodyId;
}

export function ExercisesTab({ browsing, onBrowse, top, body }: ExercisesTabProps) {
  const { query, muscle, equipment } = browsing;
  const [sheet, setSheet] = useState<'muscle' | 'equipment' | null>(null);
  const place = useListPlace(top, browsing.open);
  const sections = useMemo(() => sectionsFor(muscle, findExercises(query, equipment)), [query, muscle, equipment]);
  const open = EXERCISES.find((e) => e.id === browsing.open);

  /** A new search or filter starts at the top of its list. */
  function filter(change: Partial<Browsing>) {
    top.current = 0;
    if (place.ref.current) place.ref.current.scrollTop = 0;
    onBrowse({ ...browsing, ...change });
  }

  if (open) {
    return (
      <div className="exercises-tab">
        <div className="exercises-back">
          <BackButton label="Exercises" onClick={() => onBrowse({ ...browsing, open: null })} />
        </div>
        <div className="exercises-scroll" key={open.id}>
          <ExerciseCard exercise={open} body={body} tips={TIPS[open.id]} />
        </div>
      </div>
    );
  }

  const count = sections.reduce((sum, { rows }) => sum + rows.length, 0);
  return (
    <div className="exercises-tab">
      <header className="exercises-header">
        <h1 className="page-title">Exercises</h1>
        <form role="search" onSubmit={(e) => { e.preventDefault(); (document.activeElement as HTMLElement | null)?.blur(); }}>
          <input type="search" aria-label="Search exercises" placeholder="Search exercises" value={query} enterKeyHint="search"
            autoComplete="off" autoCorrect="off" autoCapitalize="off" spellCheck={false}
            onChange={(e) => filter({ query: e.target.value })} />
        </form>
        <div className="filters">
          <button type="button" className="filter" data-used={!!muscle} aria-haspopup="dialog" onClick={() => setSheet('muscle')}>
            {muscle ? muscleName(muscle) : 'All muscles'}<Icon name="Down" />
          </button>
          <button type="button" className="filter" data-used={!!equipment} aria-haspopup="dialog" onClick={() => setSheet('equipment')}>
            {equipment ? equipmentName(equipment) : 'All equipment'}<Icon name="Down" />
          </button>
        </div>
      </header>
      <p className="unseen" role="status">{count === 1 ? '1 exercise' : `${count} exercises`}</p>
      <div className="exercises-scroll" {...place}>
        {count ? (
          <ExerciseList sections={sections} onOpen={(id) => onBrowse({ ...browsing, open: id })} />
        ) : (
          <div className="no-match">
            <p>No exercises match.</p>
            <button type="button" className="button" onClick={() => filter(EVERYTHING)}>Show all exercises</button>
          </div>
        )}
      </div>
      {sheet === 'muscle' && (
        <PickSheet title="Pick a muscle" all="All muscles" groups={MUSCLE_CHOICES} picked={muscle}
          onPick={(id) => filter({ muscle: id })} onClose={() => setSheet(null)} />
      )}
      {sheet === 'equipment' && (
        <PickSheet title="Pick equipment" all="All equipment" groups={[{ choices: EQUIPMENT }]} picked={equipment}
          onPick={(id) => filter({ equipment: id })} onClose={() => setSheet(null)} />
      )}
    </div>
  );
}
