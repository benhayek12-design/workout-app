import type { BodyChoice, BodyId } from '../types';

const KEY = 'body';

/** Remembers which 3D body the user picked. If the phone blocks saving, the choice lasts until the app closes. */
export const bodyChoice: BodyChoice = {
  getBody() {
    try {
      return localStorage.getItem(KEY) === 'muscle' ? 'muscle' : 'david';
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
