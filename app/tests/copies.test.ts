import { existsSync, readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { expect, test } from 'vitest';

// types.ts, src/data/ and the 3D body are copies. Change _shared/ first, then copy again.
const shared = resolve(import.meta.dirname, '../../_shared');
const src = resolve(import.meta.dirname, '../src');
const meshes = ['mesh.js', 'mesh-muscle.js', 'mesh-female.js', 'mesh-gym-girl.js'];

test.skipIf(!existsSync(shared)).each([
  ['contract.ts', 'types.ts'],
  ['data/muscles.json', 'data/muscles.json'],
  ['data/exercises.json', 'data/exercises.json'],
  ['data/plans.json', 'data/plans.json'],
  ['data/settings.json', 'data/settings.json'],
  ...meshes.map(file => [`body/${file}`, `body/${file}`]),
  ['body/BodyViewer.js', 'body/BodyViewer.js'],
  ['body/BodyViewer.d.ts', 'body/BodyViewer.d.ts'],
])('_shared/%s matches app/src/%s', (original, copy) => {
  expect(readFileSync(`${src}/${copy}`).equals(readFileSync(`${shared}/${original}`))).toBe(true);
});

test.each(meshes)('%s maps every muscle and has a shadow profile for each vertex', (file) => {
  const source = readFileSync(`${src}/body/${file}`, 'utf8');
  const mesh = JSON.parse(source.split('export default')[1].trim().replace(/;$/, ''));
  const muscles = JSON.parse(readFileSync(`${src}/data/muscles.json`, 'utf8')) as { id: string }[];
  expect(mesh.g[0]).toBe('skin');
  expect(mesh.g.slice(1).sort()).toEqual(muscles.map(m => m.id).sort());

  const count = Buffer.byteLength(mesh.p, 'base64') / 6; // three Int16 coordinates
  expect(count).toBeLessThan(65536);
  const primary = Buffer.from(mesh.i, 'base64');
  expect(primary.length).toBe(count);
  expect(new Set(primary)).toEqual(new Set(mesh.g.keys()));
  // 256 four-byte profiles, followed by one palette index per vertex.
  expect(Buffer.byteLength(mesh.keyOcclusion, 'base64')).toBe(1024 + count);
});
