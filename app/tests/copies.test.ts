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
  ['data/form-tips.json', 'data/form-tips.json'],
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

test('optional detail meshes have matching shared copies and valid index encoding', () => {
  for (const file of meshes.map(file => file.replace(/\.js$/, '.detail.js'))) {
    const sourcePath = resolve(src, 'body', file), sharedPath = resolve(shared, 'body', file);
    const exists = existsSync(sourcePath);
    if (existsSync(shared)) expect(exists).toBe(existsSync(sharedPath));
    if (!exists) continue;
    const source = readFileSync(sourcePath, 'utf8');
    if (existsSync(shared)) expect(readFileSync(sharedPath, 'utf8')).toBe(source);
    const shape = JSON.parse(source.split('export default')[1].trim().replace(/;$/, ''));
    const base = JSON.parse(readFileSync(resolve(src, 'body', file.replace('.detail.js', '.js')), 'utf8').split('export default')[1].trim().replace(/;$/, ''));
    expect(shape.g).toEqual(base.g);
    const count = Buffer.byteLength(shape.p, 'base64') / 6;
    expect(count).toBeLessThanOrEqual(262144);
    expect(Buffer.byteLength(shape.f, 'base64') / (shape.indexBits === 32 ? 12 : 6)).toBeLessThanOrEqual(500000);
    expect(new Set(Buffer.from(shape.i, 'base64'))).toEqual(new Set(shape.g.keys()));
    if (count > 65536) expect(shape.indexBits).toBe(32);
  }
});
