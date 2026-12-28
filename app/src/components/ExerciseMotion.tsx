import { useEffect, useState, useSyncExternalStore } from 'react';
import { clipFor, loadClips, type Clips } from '../lib/clips';
import type { BodyId, Exercise } from '../types';
import { Picture } from './Picture';

const REDUCE = '(prefers-reduced-motion: reduce)';

function useReducedMotion() {
  return useSyncExternalStore(
    (changed) => {
      const query = matchMedia(REDUCE);
      query.addEventListener('change', changed);
      return () => query.removeEventListener('change', changed);
    },
    () => matchMedia(REDUCE).matches,
  );
}

/** Start and end pictures that take turns, about once a second. */
function Turns({ exercise }: { exercise: Exercise }) {
  const [end, setEnd] = useState(false);
  useEffect(() => {
    const timer = setInterval(() => setEnd((now) => !now), 1000);
    return () => clearInterval(timer);
  }, []);
  return (
    <div className="motion" role="img" aria-label={`${exercise.name}, start and end`}>
      {exercise.pictures.map((src, i) => (
        <Picture key={src} src={src} alt="" className={(i === 1) === end ? '' : 'waiting'} />
      ))}
    </div>
  );
}

function Pictures({ exercise, still }: { exercise: Exercise; still: boolean }) {
  const [start, end] = exercise.pictures;
  if (!end) return <div className="motion"><Picture src={start} alt={exercise.name} /></div>;
  if (!still) return <Turns exercise={exercise} />;
  return (
    <div className="motion side-by-side">
      <Picture src={start} alt={`${exercise.name}, start`} />
      <Picture src={end} alt={`${exercise.name}, end`} />
    </div>
  );
}

/** The character's clip, or the exercise's pictures when there is no clip. */
export function ExerciseMotion({ exercise, body }: { exercise: Exercise; body: BodyId }) {
  const still = useReducedMotion();
  const [clips, setClips] = useState<Clips>({});
  const [failed, setFailed] = useState<string>();
  useEffect(() => {
    let left = false;
    loadClips().then((list) => { if (!left) setClips(list); });
    return () => { left = true; };
  }, []);

  const clip = clipFor(clips, exercise.id, body);
  if (still || !clip || clip === failed) return <Pictures exercise={exercise} still={still} />;
  return (
    <div className="motion clip">
      {/* No controls. A tap pauses it, or starts it if Low Power Mode stopped it. */}
      <video key={clip} src={`${clip}.mp4`} poster={`${clip}.webp`} width="720" height="720"
        autoPlay muted loop playsInline disablePictureInPicture aria-label={`${exercise.name}, start to end`}
        onClick={({ currentTarget: video }) => { if (video.paused) void video.play(); else video.pause(); }}
        onError={() => setFailed(clip)} />
    </div>
  );
}
