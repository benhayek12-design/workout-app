import exercises from '../data/exercises.json'
import settings from '../data/settings.json'
import type { Exercise, LogEntry, MuscleId, MyPlan, Scoring } from '../types'

type Scores = Partial<Record<MuscleId, number>>
const byId = new Map((exercises as Exercise[]).map(exercise => [exercise.id, exercise]))

export function localDate(date: Date): string {
  const month = String(date.getMonth() + 1).padStart(2, '0')
  const day = String(date.getDate()).padStart(2, '0')
  return `${String(date.getFullYear()).padStart(4, '0')}-${month}-${day}`
}

export function isDay(value: unknown): value is string {
  if (typeof value !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(value)) return false
  const day = new Date(value + 'T00:00:00Z')
  return Number.isFinite(day.getTime()) && day.toISOString().slice(0, 10) === value
}

export function weekStart(date: string): string {
  if (!isDay(date)) throw new RangeError('Invalid workout date')
  // The input is already a local calendar day. Do calendar arithmetic without DST.
  const day = new Date(date + 'T00:00:00Z')
  const first = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'].indexOf(settings.weekStartsOn)
  day.setUTCDate(day.getUTCDate() - (day.getUTCDay() - first + 7) % 7)
  return day.toISOString().slice(0, 10)
}

// Keep hundredths until the end so repeated small contributions add up exactly.
function scoreSets(entries: Pick<LogEntry, 'exerciseId' | 'sets' | 'mode'>[]): Scores {
  const scores: Scores = {}
  for (const { exerciseId, sets, mode } of entries) {
    const exercise = byId.get(exerciseId)
    if (!exercise) throw new Error(`Unknown exercise ${exerciseId}`)
    const value = settings.modes[mode].setValue[exercise.leg ? 'leg' : 'other']
    for (const id of Object.keys(exercise.worked) as MuscleId[]) {
      scores[id] = (scores[id] ?? 0) + sets * value * exercise.worked[id]!
    }
  }
  for (const id of Object.keys(scores) as MuscleId[]) scores[id] = scores[id]! / 100
  return scores
}

export function scoreLog(entries: LogEntry[]): Scores {
  return scoreSets(entries)
}

export function scorePlan({ days, mode }: MyPlan): Scores {
  return scoreSets(days.flatMap(day => day.exercises.map(item => ({
    exerciseId: item.exerciseId, sets: item.sets[mode], mode,
  }))))
}

export function toLevels(scores: Scores): Scores {
  const levels: Scores = {}
  for (const id of Object.keys(scores) as MuscleId[]) {
    levels[id] = Math.min(1, (scores[id] ?? 0) / settings.fullRedScore)
  }
  return levels
}

export const scoring: Scoring = { weekStart, scoreLog, scorePlan, toLevels }
