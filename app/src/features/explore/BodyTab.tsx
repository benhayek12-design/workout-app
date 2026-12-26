import { useMemo, useRef, useState } from 'react';
import { BodyView, type BodyFailure } from '../../body/BodyView';
import type { BodyViewer } from '../../body/BodyViewer.js';
import { Icon, StatueReview } from './StatueReview';
import type { ReviewDraft } from './review';
import { BODIES } from '../../lib/bodyChoice';
import muscleData from '../../data/muscles.json';
import type { BodyId, Muscle, MuscleId } from '../../types';
import './BodyTab.css';

const MUSCLES = muscleData as Muscle[];
const FRONT = 0;
const BACK = Math.PI;

interface BodyTabProps {
  selected: MuscleId | null;
  onSelect: (muscle: MuscleId) => void;
  body: BodyId;
  onBody: (body: BodyId) => void;
  draft?: ReviewDraft;
  onReview: (draft: ReviewDraft) => void;
}

const unshaded = {};

function CharacterPicker({ body, onBody, retry }: Pick<BodyTabProps, 'body' | 'onBody'> & { retry?: boolean }) {
  const [open, setOpen] = useState(false);
  const trigger = useRef<HTMLButtonElement>(null);

  function close() {
    setOpen(false);
    trigger.current?.focus({ preventScroll: true });
  }

  const choices = (
    <div className="body-buttons" role="group" aria-label="Characters">
      {BODIES.map(({ id, label }) => (
        <button key={id} type="button" className="button" aria-pressed={id === body}
          onClick={() => { close(); onBody(id); }}>
          {label}
          {!retry && id === body && <Icon name="Check" />}
        </button>
      ))}
    </div>
  );

  // If the model didn't download, keep the retry choices directly accessible.
  if (retry) return choices;

  return (
    <div className="character-picker"
      onKeyDown={(e) => { if (open && e.key === 'Escape') close(); }}
      onBlur={(e) => {
        if (e.relatedTarget && !e.currentTarget.contains(e.relatedTarget)) setOpen(false);
      }}>
      {/* Catch outside taps before they reach the muscle picker on the canvas. */}
      {open && <div className="character-dismiss" aria-hidden="true" onClick={close} />}
      <button ref={trigger} type="button" className="button character-toggle"
        aria-label={`Choose character, ${BODIES.find((b) => b.id === body)!.label} selected`}
        aria-expanded={open}
        onClick={(e) => {
          e.currentTarget.focus({ preventScroll: true });
          setOpen(!open);
        }}>
        <Icon name="Person" />
        <Icon name="Chevron" />
      </button>
      {open && choices}
    </div>
  );
}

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
    // Each pose has its own viewing angle for the selected muscle.
    setTurn((last) => ({ angle: muscle?.faceAngle[id] ?? last.angle }));
  }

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
              <p>The body did not load. Check your internet, then tap a body to try again.</p>
              <CharacterPicker body={body} onBody={pickBody} retry />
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
            <CharacterPicker body={body} onBody={pickBody} />
          </>}
        </>
      )}
    </div>
  );
}
