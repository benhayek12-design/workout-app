import exercises from '../data/exercises.json'
import muscles from '../data/muscles.json'
import settings from '../data/settings.json'
import type { EquipmentId, Exercise, Mode, MuscleId, MyPlan, PlanRules, PlanTemplate, Weekday } from '../types'
import { scorePlan } from './scoring'

const catalog = exercises as Exercise[]

function findExercise(id: string): Exercise {
  const exercise = catalog.find(item => item.id === id)
  if (!exercise) throw new Error(`Unknown exercise ${id}`)
  return exercise
}

export function setsFor(exercise: Exercise, highRepSets: number, mode: Mode): number {
  if (mode === 'high_rep' || exercise.leg) return highRepSets
  return settings.modes.high_intensity.sets[exercise.size]
}

export function copyTemplate(template: PlanTemplate, mode: Mode, weekdays: Weekday[]): MyPlan {
  const id = crypto.randomUUID()
  return {
    id, templateId: template.id, name: template.name, mode,
    days: template.days.map((day, index) => ({
      ...day,
      weekday: weekdays[index] ?? day.weekday,
      exercises: day.exercises.map(({ exerciseId, sets }, position) => ({
        id: `${id}/${day.id}/${position}`,
        exerciseId,
        sets: { high_rep: sets, high_intensity: setsFor(findExercise(exerciseId), sets, 'high_intensity') },
      })),
    })),
  }
}

export function swapsFor(exerciseId: string, equipment: EquipmentId[]): Exercise[] {
  const { mainMuscle } = findExercise(exerciseId)
  return catalog.filter(item => item.id !== exerciseId && item.mainMuscle === mainMuscle
    && item.equipment.every(piece => equipment.includes(piece)))
}

export function missedMuscles(plan: MyPlan): MuscleId[] {
  const scores = scorePlan(plan)
  return muscles.map(muscle => muscle.id as MuscleId).filter(id => !scores[id])
}

export const planRules: PlanRules = { setsFor, copyTemplate, swapsFor, missedMuscles }
