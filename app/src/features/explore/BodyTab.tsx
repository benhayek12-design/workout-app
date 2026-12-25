import { useMemo, useState } from 'react';
import { BodyView } from '../../body/BodyView';
import muscleData from '../../data/muscles.json';
import type { Muscle, MuscleId } from '../../types';
import './BodyTab.css';

const MUSCLES = muscleData as Muscle[];
const FRONT = 0;
const BACK = Math.PI;

interface BodyTabProps {
  selected: MuscleId | null;
  onSelect: (muscle: MuscleId) => void;
}

export function BodyTab({ selected, onSelect }: BodyTabProps) {
  const muscle = MUSCLES.find((m) => m.id === selected);
  const [turn, setTurn] = useState({ angle: muscle?.faceAngle ?? FRONT });
  const [failed, setFailed] = useState(false);
  const levels = useMemo(() => (selected ? { [selected]: 1 } : {}), [selected]);

  function pick(id: MuscleId) {
    onSelect(id);
    setTurn({ angle: MUSCLES.find((m) => m.id === id)?.faceAngle ?? FRONT });
  }

  return (
    <div className="body-tab">
      <header className="body-tab-header" aria-live="polite">
        <h1 className="page-title">{muscle?.name ?? 'Body'}</h1>
        {!muscle && <p className="quiet">Tap a muscle</p>}
      </header>

      {failed ? (
        <ul className="muscle-list">
          {MUSCLES.map((m) => (
            <li key={m.id}>
              <button type="button" className="button" aria-pressed={m.id === selected} onClick={() => pick(m.id)}>
                {m.name}
              </button>
            </li>
          ))}
        </ul>
      ) : (
        <>
          <BodyView
            levels={levels}
            turn={turn}
            label={muscle ? `3D body, ${muscle.name} shaded` : '3D body'}
            onPick={pick}
            onFail={() => setFailed(true)}
          />
          <div className="turn-buttons">
            <button type="button" className="button" onClick={() => setTurn({ angle: FRONT })}>
              Front
            </button>
            <button type="button" className="button" onClick={() => setTurn({ angle: BACK })}>
              Back
            </button>
          </div>
        </>
      )}
    </div>
  );
}
