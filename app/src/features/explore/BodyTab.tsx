import { useMemo, useState } from 'react';
import { BodyView, type BodyFailure } from '../../body/BodyView';
import type { BodyViewer } from '../../body/BodyViewer.js';
import { Icon, StatueReview } from './StatueReview';
import type { ReviewDraft } from './review';
import muscleData from '../../data/muscles.json';
import type { BodyId, Muscle, MuscleId } from '../../types';
import './BodyTab.css';

const MUSCLES = muscleData as Muscle[];
const FRONT = 0;
const BACK = Math.PI;
const BODIES: { id: BodyId; label: string }[] = [
  { id: 'david', label: 'David' },
  { id: 'muscle', label: 'Muscle' },
];

interface BodyTabProps {
  selected: MuscleId | null;
  onSelect: (muscle: MuscleId) => void;
  body: BodyId;
  onBody: (body: BodyId) => void;
  draft?: ReviewDraft;
  onReview: (draft: ReviewDraft) => void;
}

const unshaded = {};

export function BodyTab({ selected, onSelect, body, onBody, draft, onReview }: BodyTabProps) {
  const muscle = MUSCLES.find((m) => m.id === selected);
  const [turn, setTurn] = useState({ angle: muscle?.faceAngle[body] ?? FRONT });
  const [failure, setFailure] = useState<BodyFailure | null>(null);
  const [viewer, setViewer] = useState<BodyViewer | null>(null);
  const [reviewing, setReviewing] = useState(false);
  const levels = useMemo(() => (selected ? { [selected]: 1 } : {}), [selected]);

  function pick(id: MuscleId) {
    onSelect(id);
    setTurn({ angle: MUSCLES.find((m) => m.id === id)?.faceAngle[body] ?? FRONT });
  }

  function pickBody(id: BodyId) {
    setFailure(null); // also lets a second tap try the download again
    if (id === body) return;
    onBody(id);
    // The two bodies stand differently, so the same muscle needs its own angle on each.
    setTurn((last) => ({ angle: muscle?.faceAngle[id] ?? last.angle }));
  }

  const bodyButtons = (
    <div className="body-buttons" role="group" aria-label="Choose a body">
      {BODIES.map(({ id, label }) => (
        <button key={id} type="button" className="button" aria-pressed={id === body} onClick={() => pickBody(id)}>
          {label}
        </button>
      ))}
    </div>
  );

  return (
    <div className={reviewing ? 'body-tab reviewing' : 'body-tab'}>
      {!reviewing && <header className="body-tab-header" aria-live="polite">
        <h1 className="page-title">{muscle?.name ?? 'Body'}</h1>
        {!muscle && <p className="quiet">Tap a muscle</p>}
      </header>}

      {failure ? (
        <div className="muscle-list">
          {failure === 'download' && (
            <>
              <p>The body did not load. Check your internet, then tap David or Muscle to try again.</p>
              {bodyButtons}
            </>
          )}
          <ul>
            {MUSCLES.map((m) => (
              <li key={m.id}>
                <button type="button" className="button" aria-pressed={m.id === selected} onClick={() => pick(m.id)}>
                  {m.name}
                </button>
              </li>
            ))}
          </ul>
        </div>
      ) : (
        <>
          <BodyView
            body={body}
            levels={reviewing ? unshaded : levels}
            turn={turn}
            label={!reviewing && muscle ? `3D body, ${muscle.name} shaded` : '3D body'}
            onPick={reviewing ? undefined : pick}
            onReady={setViewer}
            onFail={(why) => { setReviewing(false); setFailure(why); }}
          />
          {reviewing ? (
            <StatueReview viewer={viewer} draft={draft} name={BODIES.find((b) => b.id === body)!.label}
              done={(next) => { onReview(next); setReviewing(false); }} />
          ) : <>
            <button type="button" className="button open-review" disabled={!viewer} onClick={() => setReviewing(true)}>
              <Icon name="Draw" />Review
            </button>
            <div className="turn-buttons">
              <button type="button" className="button" onClick={() => setTurn({ angle: FRONT })}>
                Front
              </button>
              <button type="button" className="button" onClick={() => setTurn({ angle: BACK })}>
                Back
              </button>
            </div>
            {bodyButtons}
          </>}
        </>
      )}
    </div>
  );
}
