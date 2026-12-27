import type { BodyChoice, BodyId } from '../types';

const KEY = 'body';

export const BODIES: { id: BodyId; label: string }[] = [
  { id: 'david', label: 'David' },
  { id: 'muscle', label: 'Hercules' },
  { id: 'female', label: 'Skinny Strong Girl' },
  { id: 'gym_girl', label: 'Muscular Female' },
];

/** Remembers which 3D body the user picked. If the phone blocks saving, the choice lasts until the app closes. */
export const bodyChoice: BodyChoice = {
  getBody() {
    try {
      const saved = localStorage.getItem(KEY);
      return BODIES.find(({ id }) => id === saved)?.id ?? 'david';
    } catch {
      return 'david';
    }
  },
  saveBody(id: BodyId) {
    try {
      localStorage.setItem(KEY, id);
    } catch {
      // Saving is blocked. The app still shows the picked body.
    }
  },
};
