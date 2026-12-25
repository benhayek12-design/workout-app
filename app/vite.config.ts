import react from '@vitejs/plugin-react';
import { defineConfig } from 'vitest/config';

export default defineConfig({
  // GitHub Pages serves the app from /<repository name>/. Change this if the repository is renamed.
  base: '/workout-app/',
  plugins: [react()],
  // Each 3D body is one file of shape data, just under 2 MB, so the usual 500 KB warning would always show.
  build: { chunkSizeWarningLimit: 2300 },
  test: { environment: 'jsdom', include: ['tests/**/*.test.{ts,tsx}'] },
});
