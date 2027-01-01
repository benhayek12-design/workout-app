import { expect, it } from 'vitest'
import expected from '../../_shared/data/expected-scores.json'
import exercises from '../src/data/exercises.json'
import muscles from '../src/data/muscles.json'
import plans from '../src/data/plans.json'
import type { Exercise, Mode, PlanTemplate } from '../src/types'
import { planRules } from '../src/lib/planRules'
import { localDate, scoring } from '../src/lib/scoring'

const { weekStart, scoreLog, scorePlan, toLevels } = scoring
const { copyTemplate, swapsFor, missedMuscles, setsFor } = planRules
const templates = plans as PlanTemplate[]
const catalog = exercises as Exercise[]
const entry = (exerciseId: string, sets: number, mode: Mode = 'high_rep') => ({
  id: exerciseId, date: '2027-01-03', exerciseId, sets, mode, planExerciseId: null,
})

it('matches the two worked examples and keeps the three forearm scores separate', () => {
  expect(scoreLog([entry('pull-up', 4), entry('cable-row', 2)])).toEqual({
    lats: 5.6, mid_back: 5.2, biceps: 3.7, brachioradialis: 2.5,
    forearm_flexors: 2.2, rear_delts: 2.1, abs: 1, brachialis: 3.3,
  })
  const intense = scoreLog([entry('pull-up', 2, 'high_intensity')])
  expect(intense.lats).toBe(4)
  expect(intense).toEqual(scoreLog([entry('pull-up', 4)]))
  expect(scoreLog([entry('reverse-curl', 1)])).toMatchObject({
    forearm_flexors: 0.2, forearm_extensors: 0.35, brachioradialis: 1, brachialis: 0.8,
  })
})

it('scores secondary muscles and the balance drill using their own percentages', () => {
  expect(scoreLog([entry('heel-to-toe-walk', 1, 'high_intensity')])).toEqual({
    ankles_feet: 0.4, calves: 0.3, hip_abductors: 0.3, shins: 0.25,
  })
  expect(scoreLog([entry('hanging-leg-raise', 1), entry('push-up', 1)])).toMatchObject({
    hip_flexors: 0.75, serratus_anterior: 0.5, quads: 0.35, outer_quads: 0.35,
  })
  for (const exercise of catalog) {
    const scores = scoreLog([entry(exercise.id, 1)])
    expect(scores.outer_quads).toBe(scores.quads)
  }
})

it('caps the color level without capping or changing the raw score', () => {
  const scores = { lats: 13, chest: 10, mid_back: 5, triceps: 0 }
  expect(toLevels(scores)).toEqual({ lats: 1, chest: 1, mid_back: 0.5, triceps: 0 })
  expect(scores.lats).toBe(13)
  expect(scoreLog([])).toEqual({})
})

it('uses the local Sunday night and the same Monday across New Year', () => {
  const sunday = localDate(new Date(2027, 0, 3, 23, 59, 59))
  expect(sunday).toBe('2027-01-03')
  for (const day of ['2026-12-28', '2026-12-31', '2027-01-01', sunday]) {
    expect(weekStart(day)).toBe('2026-12-28')
  }
  expect(weekStart('2027-01-04')).toBe('2027-01-04')
  expect(weekStart('2024-02-29')).toBe('2024-02-26')
  expect(() => weekStart('2027-02-29')).toThrow()
})

it('includes all reference plans and muscles', () => {
  expect(templates).toHaveLength(4)
  expect(muscles).toHaveLength(28)
  expect(templates.map(template => template.id).sort()).toEqual(Object.keys(expected).sort())
})

for (const template of templates) {
  for (const mode of ['high_rep', 'high_intensity'] as const) {
    it(`matches all 28 scores for ${template.name} in ${mode}, in preview and log`, () => {
      const plan = copyTemplate(template, mode, [])
      const reference = expected[template.id as keyof typeof expected][mode]
      const entries = plan.days.flatMap(day => day.exercises.map(item => ({
        ...entry(item.exerciseId, item.sets[mode], mode), id: item.id, planExerciseId: item.id,
      })))
      expect(entries.reduce((sum, item) => sum + item.sets, 0)).toBe(reference.totalSets)
      const scores = scorePlan(plan)
      expect(scoreLog(entries)).toEqual(scores)
      expect(missedMuscles(plan)).toEqual([])
      expect(scores.outer_quads).toBe(scores.quads)
      const rounded = Object.fromEntries(Object.entries(scores).map(([id, value]) =>
        [id, Math.round(value * 10) / 10]))
      expect(Object.keys(rounded)).toHaveLength(28)
      expect(rounded).toEqual(reference.scores)
    })
  }
}

it('uses the plan count for legs and the size rule for other exercises', () => {
  for (const exercise of catalog) {
    expect(setsFor(exercise, 5, 'high_rep')).toBe(5)
    expect(setsFor(exercise, 5, 'high_intensity')).toBe(exercise.leg ? 5 : exercise.size === 'big' ? 2 : 1)
  }
})

it('copies repeated exercises independently and respects edited sets in each mode', () => {
  const template: PlanTemplate = {
    id: 'custom', name: 'Two rows', goodFor: '', days: [{
      id: 'a', name: 'A', weekday: 'Mon',
      exercises: [{ exerciseId: 'cable-row', sets: 3 }, { exerciseId: 'cable-row', sets: 4 }],
    }],
  }
  const plan = copyTemplate(template, 'high_intensity', ['Sat'])
  expect(plan.id).not.toBe(copyTemplate(template, 'high_intensity', []).id)
  expect(plan.days[0]!.weekday).toBe('Sat')
  const items = plan.days[0]!.exercises
  expect(items[0]!.id).not.toBe(items[1]!.id)
  items[0]!.sets.high_intensity = 5
  expect(scorePlan(plan).mid_back).toBe(14)
  plan.mode = 'high_rep'
  expect(scorePlan(plan).mid_back).toBe(7)
  expect(template.days[0]!.weekday).toBe('Mon')
  expect(template.days[0]!.exercises[0]!.sets).toBe(3)
  expect(missedMuscles(plan)).toContain('chest')
  expect(missedMuscles(plan)).not.toContain('brachialis')
})

it('swaps only within the main muscle and requires every piece of equipment', () => {
  expect(swapsFor('cable-fly', []).map(item => item.id)).toEqual(['push-up'])
  expect(swapsFor('push-up', ['dumbbells'])).toEqual([])
  expect(swapsFor('push-up', ['dumbbells', 'bench']).map(item => item.id).sort())
    .toEqual(['dumbbell-bench-press', 'incline-dumbbell-press'])
  expect(swapsFor('pull-up', ['pull_up_bar', 'cable']).map(item => item.id)).toEqual(['chin-up'])
})
