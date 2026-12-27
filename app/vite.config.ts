import react from '@vitejs/plugin-react';
import { defineConfig } from 'vitest/config';

export default defineConfig({
  // GitHub Pages serves the app from /<repository name>/. Change this if the repository is renamed.
  base: '/workout-app/',
  plugins: [react()],
  // Each statue loads separately. Gym Girl includes a relief atlas and exceeds this limit.
  build: { chunkSizeWarningLimit: 2300 },
  test: { environment: 'jsdom', include: ['tests/**/*.test.{ts,tsx}'] },
});
