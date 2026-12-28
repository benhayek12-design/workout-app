import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { expect, test } from 'vitest';
import { boxView, decodeBodyGeometry, muscleBox, pixelsPerUnit } from '../src/body/BodyViewer';
import muscles from '../src/data/muscles.json';
import type { MuscleId } from '../src/types';

// The screen above the sheet on a small, a normal and a large iPhone.
const SCREENS = [
  { w: 375, h: 497, free: { top: 64, bottom: 158 } },
  { w: 390, h: 788, free: { top: 64, bottom: 283 } },
  { w: 430, h: 876, free: { top: 123, bottom: 321 } },
];

test.each([
  ['mesh.js', 'david'], ['mesh-muscle.js', 'muscle'],
  ['mesh-female.js', 'female'], ['mesh-gym-girl.js', 'gym_girl'],
] as const)('%s keeps each of the 28 muscles above the sheet', (file, body) => {
  const source = readFileSync(resolve(import.meta.dirname, '../src/body', file), 'utf8');
  const shape = JSON.parse(source.split('export default')[1].trim().replace(/;$/, ''));
  const geometry = decodeBodyGeometry(shape);
  for (const muscle of muscles) {
    const box = muscleBox(geometry, shape.g, muscle.id as MuscleId, muscle.faceAngle[body]);
    expect(box.top - box.bottom, muscle.id).toBeGreaterThan(.02);
    for (const { w, h, free } of SCREENS) {
      const view = boxView(box, w, h, free);
      const scale = pixelsPerUnit(w, h, view.zoom);
      expect((view.y - box.top) * scale + h / 2, muscle.id).toBeGreaterThanOrEqual(free.top);
      expect((view.y - box.bottom) * scale + h / 2, muscle.id).toBeLessThanOrEqual(free.bottom);
      expect((box.left - view.x) * scale + w / 2, muscle.id).toBeGreaterThanOrEqual(0);
      expect((box.right - view.x) * scale + w / 2, muscle.id).toBeLessThanOrEqual(w);
    }
  }
});
