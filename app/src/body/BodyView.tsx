import { useEffect, useRef, useState } from 'react';
import type { MuscleId } from '../types';
import { createBodyViewer, type BodyViewer, type MuscleLevels } from './BodyViewer.js';

interface BodyViewProps {
  levels: MuscleLevels;
  /** Pass a new object to turn the body, even if the angle is the same as last time. */
  turn: { angle: number };
  /** Read out by VoiceOver. */
  label: string;
  onPick?: (muscle: MuscleId) => void;
  /** Called if the phone cannot draw the 3D body. Show a list of muscles instead. */
  onFail?: () => void;
}

/** The 3D body. It fills its parent. */
export function BodyView({ levels, turn, label, onPick, onFail }: BodyViewProps) {
  const holder = useRef<HTMLDivElement>(null);
  const viewer = useRef<BodyViewer | null>(null);
  // Goes up by one to draw the body again after iOS drops the drawing (it can do so in the background).
  const [restarts, setRestarts] = useState(0);

  const latest = useRef({ levels, turn, onPick, onFail });
  useEffect(() => {
    latest.current = { levels, turn, onPick, onFail };
  });

  useEffect(() => {
    // A fresh canvas each time, because a canvas cannot be used again after destroy().
    const canvas = document.createElement('canvas');
    const lost = () => setRestarts((n) => n + 1);
    canvas.addEventListener('webglcontextlost', lost);
    holder.current!.append(canvas);

    try {
      viewer.current = createBodyViewer(canvas, {
        yaw: latest.current.turn.angle,
        onPick: (muscle) => latest.current.onPick?.(muscle),
      });
      viewer.current.setLevels(latest.current.levels);
    } catch {
      latest.current.onFail?.();
    }

    return () => {
      canvas.removeEventListener('webglcontextlost', lost);
      viewer.current?.destroy();
      viewer.current = null;
      canvas.remove();
    };
  }, [restarts]);

  useEffect(() => viewer.current?.setLevels(levels), [levels]);
  useEffect(() => viewer.current?.turnTo(turn.angle), [turn]);

  return <div ref={holder} className="body-view" role="img" aria-label={label} />;
}
