import { useEffect, useRef, useState } from 'react';
import type { BodyId, MuscleId } from '../types';
import { pointOn } from '../lib/upright';
import { createBodyViewer, loadBody, type BodyFocus, type BodyViewer, type MuscleLevels } from './BodyViewer.js';

/** download = the shape did not arrive. draw = the phone cannot draw 3D. */
export type BodyFailure = 'download' | 'draw';

interface BodyViewProps {
  body: BodyId;
  levels: MuscleLevels;
  /** Pass a new object to turn the body, even if the angle is the same as last time. */
  turn: { angle: number };
  /** Moves closer to one muscle. Leave it out, or pass null, for the whole body. */
  focus?: BodyFocus | null;
  /** Read out by VoiceOver. */
  label: string;
  onPick?: (muscle: MuscleId) => void;
  /** Called if the 3D body cannot be shown. Show a list of muscles instead. */
  onFail?: (why: BodyFailure) => void;
}

/** The 3D body. It fills its parent. */
export function BodyView({ body, levels, turn, focus = null, label, onPick, onFail }: BodyViewProps) {
  const holder = useRef<HTMLDivElement>(null);
  const viewer = useRef<BodyViewer | null>(null);
  // Goes up by one to draw the body again after iOS drops the drawing (it can do so in the background).
  const [restarts, setRestarts] = useState(0);
  const [shown, setShown] = useState<BodyId | null>(null);

  const latest = useRef({ levels, turn, focus, onPick, onFail });
  useEffect(() => {
    latest.current = { levels, turn, focus, onPick, onFail };
  });

  useEffect(() => {
    // A fresh canvas each time, because a canvas cannot be used again after destroy().
    const canvas = document.createElement('canvas');
    const lost = () => setRestarts((n) => n + 1);
    canvas.addEventListener('webglcontextlost', lost);
    let left = false; // true once the user has moved on, so a late download is ignored

    loadBody(body).then(
      (shape) => {
        if (left) return;
        holder.current!.append(canvas);
        try {
          viewer.current = createBodyViewer(canvas, shape, {
            yaw: latest.current.turn.angle,
            headroom: () => -canvas.offsetTop,
            focus: latest.current.focus,
            pointAt: (e) => pointOn(canvas, e),
            onPick: (muscle) => latest.current.onPick?.(muscle),
          });
          viewer.current.setLevels(latest.current.levels);
          setShown(body);
        } catch {
          latest.current.onFail?.('draw');
        }
      },
      () => {
        if (!left) latest.current.onFail?.('download');
      },
    );

    return () => {
      left = true;
      canvas.removeEventListener('webglcontextlost', lost);
      viewer.current?.destroy();
      viewer.current = null;
      canvas.remove();
    };
  }, [body, restarts]);

  useEffect(() => viewer.current?.setLevels(levels), [levels]);
  useEffect(() => viewer.current?.turnTo(turn.angle), [turn]);
  useEffect(() => viewer.current?.focusOn(focus), [focus]);

  return (
    <>
      <div ref={holder} className="body-view" role="img" aria-label={label} />
      {shown !== body && <p className="body-loading quiet">Loading the body</p>}
    </>
  );
}
