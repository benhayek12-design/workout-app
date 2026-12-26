import react from '@vitejs/plugin-react';
import { defineConfig } from 'vitest/config';

export default defineConfig({
  // GitHub Pages serves the app from /<repository name>/. Change this if the repository is renamed.
  base: '/workout-app/',
  plugins: [react()],
  // Each statue loads separately. David fits below this limit. Muscle includes a relief atlas and still triggers a warning.
  build: { chunkSizeWarningLimit: 2300 },
  test: { environment: 'jsdom', include: ['tests/**/*.test.{ts,tsx}'] },
});
