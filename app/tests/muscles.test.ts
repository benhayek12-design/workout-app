import { expect, test } from 'vitest';
import exercises from '../src/data/exercises.json';
import muscles from '../src/data/muscles.json';
import plans from '../src/data/plans.json';
import type { BodyId } from '../src/types';

const ids = muscles.map(muscle => muscle.id).sort();
const bodies: BodyId[] = ['david', 'muscle'];

test('both statues have a viewing angle for each of the 28 distinct muscle groups', () => {
  expect(new Set(ids).size).toBe(28);
  expect(ids).toHaveLength(28);
  expect(ids).toEqual(expect.arrayContaining([
    'forearm_flexors', 'forearm_extensors', 'brachioradialis', 'outer_quads', 'ankles_feet',
  ]));
  for (const muscle of muscles) {
    for (const body of bodies) {
      expect(Number.isFinite(muscle.faceAngle[body]), muscle.id + ' / ' + body).toBe(true);
    }
  }
});

test('each muscle opens a card and all exercise contributions use current IDs', () => {
  expect([...new Set(exercises.map(exercise => exercise.mainMuscle))].sort()).toEqual(ids.filter(id => !['outer_quads', 'brachialis', 'hip_flexors', 'serratus_anterior'].includes(id)));
  for (const exercise of exercises) {
    for (const id of Object.keys(exercise.worked)) expect(ids, exercise.id).toContain(id);
    // Heel-to-toe walk is a balance drill with no 100% muscle. Outer quads copies Quads.
    expect(exercise.worked, exercise.id).toHaveProperty(exercise.mainMuscle, exercise.id === 'heel-to-toe-walk' ? 40 : 100);
    const worked: Record<string, number | undefined> = exercise.worked;
    expect(worked.outer_quads, exercise.id).toBe(worked.quads);
  }
});

test.each(plans)('$name covers all groups including secondary muscle work', plan => {
  const covered = new Set<string>();
  for (const day of plan.days) {
    for (const entry of day.exercises) {
      const exercise = exercises.find(item => item.id === entry.exerciseId);
      if (!exercise) throw new Error('Unknown exercise ' + entry.exerciseId);
      if (entry.sets <= 0) continue;
      for (const [id, percent] of Object.entries(exercise.worked)) {
        if (percent > 0) covered.add(id);
      }
    }
  }
  expect([...covered].sort()).toEqual(ids);
});
