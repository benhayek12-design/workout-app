import { useEffect, useRef, useState, useSyncExternalStore } from 'react';
import { clipFor, loadClips, type Clips } from '../lib/clips';
import type { BodyId, Exercise } from '../types';
import { Icon } from './Icon';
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

/** A clip that repeats. Only the button pauses it, so touching the character does nothing. */
function Clip({ clip, name, onFail }: { clip: string; name: string; onFail: () => void }) {
  const video = useRef<HTMLVideoElement>(null);
  const [playing, setPlaying] = useState(false); // Low Power Mode can keep it from starting
  function toggle() {
    if (playing) video.current?.pause();
    else void video.current?.play();
  }
  return (
    <div className="motion clip">
      <video ref={video} src={`${clip}.mp4`} poster={`${clip}.webp`} width="720" height="720"
        autoPlay muted loop playsInline disablePictureInPicture aria-label={`${name}, start to end`}
        onPlay={() => setPlaying(true)} onPause={() => setPlaying(false)} onError={onFail} />
      <button type="button" className="pause-button" aria-label={playing ? 'Pause video' : 'Play video'} onClick={toggle}>
        <Icon name={playing ? 'Pause' : 'Play'} />
      </button>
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
  return <Clip key={clip} clip={clip} name={exercise.name} onFail={() => setFailed(clip)} />;
}
