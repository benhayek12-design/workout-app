import { useMemo, useRef, useState, type RefObject } from 'react';
import { BodyView, type BodyFailure } from '../../body/BodyView';
import { Icon } from '../../components/Icon';
import { Switch } from '../../components/Switch';
import { BODIES } from '../../lib/bodyChoice';
import { EXERCISES, MUSCLES } from '../../lib/exercises';
import type { BodyId, MuscleId } from '../../types';
import { BodySheet } from './BodySheet';
import './BodyTab.css';

const FRONT = 0;
const BACK = Math.PI;
/** The character and turn buttons sit on the body, just above the sheet. */
const BUTTON_ROW = 56;

const SHADES = [
  { id: 'exercise', label: 'Exercise' },
  { id: 'week', label: 'Week' },
] as const;

/** What the user is looking at. App keeps it, so it is still there after a visit to another tab. */
export interface Exploring {
  muscle: MuscleId | null;
  /** The sheet with the exercises for that muscle is up. */
  sheet: boolean;
  /** The exercise whose card is open in the sheet. */
  open: string | null;
}

interface BodyTabProps {
  exploring: Exploring;
  onExplore: (next: Exploring) => void;
  /** How far down the list in the sheet is. */
  top: RefObject<number>;
  body: BodyId;
  onBody: (body: BodyId) => void;
}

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

export function BodyTab({ exploring, onExplore, top, body, onBody }: BodyTabProps) {
  const muscle = MUSCLES.find((m) => m.id === exploring.muscle);
  const exercise = exploring.sheet ? EXERCISES.find((e) => e.id === exploring.open) : undefined;
  const [turn, setTurn] = useState({ angle: muscle?.faceAngle[body] ?? FRONT });
  const [failure, setFailure] = useState<BodyFailure | null>(null);
  const [shade, setShade] = useState<(typeof SHADES)[number]['id']>('exercise');
  const tab = useRef<HTMLDivElement>(null);
  const sheet = useRef<HTMLElement>(null);

  const levels = useMemo(() => {
    if (shade === 'week') return {}; // stage 04 fills this with what was checked off
    if (exercise) return Object.fromEntries(Object.entries(exercise.worked).map(([id, percent]) => [id, percent / 100]));
    return muscle ? { [muscle.id]: 1 } : {};
  }, [shade, exercise, muscle]);

  const focus = useMemo(() => (exploring.sheet && muscle ? {
    muscle: muscle.id,
    yaw: muscle.faceAngle[body],
    free() {
      const titleEnd = tab.current?.querySelector<HTMLElement>('.body-view')?.offsetTop ?? 0;
      return { top: titleEnd, bottom: (sheet.current?.offsetTop ?? 0) - BUTTON_ROW };
    },
  } : null), [exploring.sheet, muscle, body]);

  function pick(id: MuscleId) {
    if (id !== muscle?.id) top.current = 0; // a new list starts at its top
    onExplore({ muscle: id, sheet: true, open: null });
    setTurn({ angle: MUSCLES.find((m) => m.id === id)?.faceAngle[body] ?? FRONT });
  }

  function pickBody(id: BodyId) {
    setFailure(null); // also lets a second tap try the download again
    if (id === body) return;
    onBody(id);
    // Each pose has its own viewing angle for the selected muscle.
    setTurn((last) => ({ angle: muscle?.faceAngle[id] ?? last.angle }));
  }

  const title = muscle?.name ?? 'Body';
  const shaded = shade === 'week' ? 'nothing checked off yet' : exercise ? `muscles of ${exercise.name} shaded`
    : muscle && `${muscle.name} shaded`;

  return (
    <div ref={tab} className={exploring.sheet ? 'body-tab with-sheet' : 'body-tab'}>
      <header className="body-tab-header" aria-live="polite">
        <h1 className={title.length > 9 ? 'page-title long' : 'page-title'}>{title}</h1>
        {shade === 'week' ? <p className="quiet">Nothing checked off yet</p> : !muscle && <p className="quiet">Tap a muscle</p>}
      </header>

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
                <button type="button" className="button" aria-pressed={m === muscle} onClick={() => pick(m.id)}>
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
            levels={levels}
            turn={turn}
            focus={focus}
            label={shaded ? `3D body, ${shaded}` : '3D body'}
            onPick={pick}
            onFail={setFailure}
          />
          <Switch label="Shade the body by" options={SHADES} value={shade} onChange={setShade} />
          <div className="turn-buttons">
            <button type="button" className="button" onClick={() => setTurn({ angle: FRONT })}>
              Front
            </button>
            <button type="button" className="button" onClick={() => setTurn({ angle: BACK })}>
              Back
            </button>
          </div>
          <CharacterPicker body={body} onBody={pickBody} />
        </>
      )}

      {exploring.sheet && muscle && (
        <BodySheet ref={sheet} muscle={muscle.id} exercise={exercise} top={top} body={body}
          onOpen={(open) => onExplore({ ...exploring, open })}
          onClose={() => onExplore({ ...exploring, sheet: false, open: null })} />
      )}
    </div>
  );
}
