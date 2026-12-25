import { existsSync, readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { expect, test } from 'vitest';

// types.ts, src/data/ and the 3D body are copies. Change _shared/ first, then copy again.
const shared = resolve(import.meta.dirname, '../../_shared');
const src = resolve(import.meta.dirname, '../src');

test.skipIf(!existsSync(shared)).each([
  ['contract.ts', 'types.ts'],
  ['data/muscles.json', 'data/muscles.json'],
  ['data/exercises.json', 'data/exercises.json'],
  ['data/plans.json', 'data/plans.json'],
  ['data/settings.json', 'data/settings.json'],
  ['body/mesh.js', 'body/mesh.js'],
  ['body/BodyViewer.js', 'body/BodyViewer.js'],
  ['body/BodyViewer.d.ts', 'body/BodyViewer.d.ts'],
])('_shared/%s matches app/src/%s', (original, copy) => {
  expect(readFileSync(`${src}/${copy}`).equals(readFileSync(`${shared}/${original}`))).toBe(true);
});
