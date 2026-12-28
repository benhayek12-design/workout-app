import type { BodyId } from '../types';

/** Which exercises have a clip, for each character. See animations/_shared/app-card.md. */
export type Clips = Partial<Record<BodyId, string[]>>;

let list: Promise<Clips> | undefined;

/** Reads the list once. With no list, or no internet, the cards show their pictures. */
export function loadClips(): Promise<Clips> {
  list ??= fetch(`${import.meta.env.BASE_URL}clips/clips.json`)
    .then((reply) => (reply.ok ? (reply.json() as Promise<Clips>) : {}))
    .catch(() => {
      list = undefined; // the next card tries again
      return {};
    });
  return list;
}

/** The picked character's clip, then the one of Hercules. */
export function clipFor(clips: Clips, exerciseId: string, body: BodyId): string | undefined {
  const owner = [body, 'muscle' as const].find((id) => clips[id]?.includes(exerciseId));
  return owner && `${import.meta.env.BASE_URL}clips/${owner}/${exerciseId}`;
}
