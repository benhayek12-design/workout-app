import { expect, test } from 'vitest';
import exercises from '../src/data/exercises.json';
import muscles from '../src/data/muscles.json';
import plans from '../src/data/plans.json';
import type { BodyId } from '../src/types';

const ids = muscles.map(muscle => muscle.id).sort();
const bodies: BodyId[] = ['david', 'muscle'];

test('both statues have a viewing angle for each of the 25 distinct muscle groups', () => {
  expect(new Set(ids).size).toBe(25);
  expect(ids).toHaveLength(25);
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
  expect([...new Set(exercises.map(exercise => exercise.mainMuscle))].sort()).toEqual(ids);
  for (const exercise of exercises) {
    for (const id of Object.keys(exercise.worked)) expect(ids, exercise.id).toContain(id);
    expect(exercise.worked, exercise.id).toHaveProperty(exercise.mainMuscle, 100);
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
