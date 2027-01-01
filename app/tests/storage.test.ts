import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import plans from '../src/data/plans.json'
import type { Backup, LogEntry, PlanTemplate } from '../src/types'
import { copyTemplate } from '../src/lib/planRules'
import { scoreLog } from '../src/lib/scoring'
import { storage } from '../src/lib/storage'

// Vitest runs without a phone database. Model the idb calls, including value copies.
function memoryStore() {
  const rows = new Map<string, unknown>()
  return {
    async get(id: string) { return structuredClone(rows.get(id)) },
    async getAll() { return structuredClone([...rows.values()]) },
    async add(row: { id: string }) {
      if (rows.has(row.id)) throw new Error('Duplicate key')
      rows.set(row.id, structuredClone(row))
    },
    async put(row: { id: string }, id = row.id) { rows.set(id, structuredClone(row)) },
    async delete(id: string) { rows.delete(id) },
    async clear() { rows.clear() },
  }
}

const stores = { settings: memoryStore(), plans: memoryStore(), log: memoryStore() }
type StoreName = keyof typeof stores
const transaction = vi.fn(() => ({
  objectStore: (name: StoreName) => stores[name],
  done: Promise.resolve(),
}))
const db = {
  transaction,
  get: (name: StoreName, id: string) => stores[name].get(id),
  getAll: (name: StoreName) => stores[name].getAll(),
  put: (name: StoreName, row: { id: string }) => stores[name].put(row),
  add: (name: StoreName, row: { id: string }) => stores[name].add(row),
  delete: (name: StoreName, id: string) => stores[name].delete(id),
  async getAllFromIndex(name: StoreName, key: keyof LogEntry, range: [string, string]) {
    const entries = await stores[name].getAll() as LogEntry[]
    return entries.filter(entry => String(entry[key]) >= range[0] && String(entry[key]) <= range[1])
  },
}
vi.mock('idb', () => ({ openDB: async () => db }))

beforeEach(async () => {
  vi.stubGlobal('IDBKeyRange', { bound: (start: string, end: string) => [start, end] })
  for (const store of Object.values(stores)) await store.clear()
  transaction.mockClear()
})
afterEach(() => { vi.unstubAllGlobals() })

function workout(date: string): LogEntry {
  return { id: date, date, exerciseId: 'pull-up', sets: 2, mode: 'high_intensity', planExerciseId: null }
}

function sample(): Backup {
  const plan = copyTemplate(plans[0] as PlanTemplate, 'high_rep', [])
  const item = plan.days[0]!.exercises[0]!
  return {
    version: 1, savedAt: '2027-01-04T00:00:00.000Z', plans: [plan],
    settings: { activePlanId: plan.id, equipment: ['bench', 'dumbbells'] },
    log: [{ ...workout('2027-01-03'), exerciseId: item.exerciseId, planExerciseId: item.id }],
  }
}

it('starts with all equipment and no active plan, and keeps history after deleting a plan', async () => {
  const defaults = await storage.getSettings()
  expect(defaults.activePlanId).toBeNull()
  expect(defaults.equipment.sort()).toEqual([
    'barbell', 'bench', 'cable', 'dip_station', 'dumbbells', 'machine', 'pull_up_bar',
  ])
  const data = sample()
  const plan = data.plans[0]!
  await storage.savePlan(plan)
  await storage.saveSettings(data.settings)
  await storage.addLog(data.log[0]!)
  plan.name = 'Updated'
  await storage.savePlan(plan)
  expect(await storage.getPlans()).toEqual([plan])
  expect(await storage.getSettings()).toEqual(data.settings)
  await storage.deletePlan(plan.id)
  expect(await storage.getPlans()).toEqual([])
  expect(await storage.getSettings()).toEqual({ ...data.settings, activePlanId: null })
  const backup = await storage.makeBackup()
  expect(backup.log).toEqual(data.log)
  await storage.restoreBackup(backup)
  await expect(storage.saveSettings(data.settings)).rejects.toThrow()
})

it('includes Monday and Sunday only within the requested week and removes a single entry', async () => {
  for (const day of ['2026-12-27', '2026-12-28', '2027-01-03', '2027-01-04']) {
    await storage.addLog(workout(day))
  }
  const week = () => storage.getLog('2026-12-28', '2027-01-03')
  expect(scoreLog(await week()).lats).toBe(8)
  await storage.removeLog('2027-01-03')
  expect(await week()).toEqual([workout('2026-12-28')])
  expect(scoreLog(await week()).lats).toBe(4)
  expect(await storage.getLog('2027-01-04', '2027-01-04')).toEqual([workout('2027-01-04')])
})

it('replaces all three stores together and exports only version 1 workout data', async () => {
  const data = sample()
  await storage.savePlan(sample().plans[0]!)
  await storage.addLog(workout('2026-12-28'))
  await storage.restoreBackup(JSON.parse(JSON.stringify(data)))
  expect(transaction).toHaveBeenCalledTimes(1)
  expect(transaction).toHaveBeenCalledWith(['settings', 'plans', 'log'], 'readwrite')
  const backup = await storage.makeBackup()
  expect(backup).toEqual({ ...data, savedAt: expect.any(String) })
  expect(new Date(backup.savedAt).toISOString()).toBe(backup.savedAt)
})

it('rejects damaged backups before starting a write and preserves the original data', async () => {
  const original = sample()
  await storage.restoreBackup(original)
  transaction.mockClear()
  const data = sample()
  const plan = data.plans[0]!
  const day = plan.days[0]!
  const item = day.exercises[0]!
  const log = data.log[0]!
  const badDay = (changes: object) => ({ ...data, plans: [{ ...plan, days: [{ ...day, ...changes }] }] })
  const badItem = (changes: object) => badDay({ exercises: [{ ...item, ...changes }] })
  const damaged = [
    null, [], {}, { ...data, version: 2 }, { ...data, savedAt: '2027-02-29T12:00:00Z' },
    { ...data, savedAt: 'yesterday' }, { ...data, body: 'female' }, { ...data, log: {} },
    { ...data, plans: [plan, plan] }, { ...data, log: [log, log] },
    ...[{ id: '' }, { templateId: 'missing' }, { name: 5 }, { mode: 'easy' },
      { days: null }, { days: [day, day] }].map(change => ({ ...data, plans: [{ ...plan, ...change }] })),
    badDay({ weekday: 'Monday' }), badDay({ id: null }), badDay({ name: ' ' }),
    badDay({ exercises: [item, item] }), badDay({ exercises: null }),
    badItem({ exerciseId: 'missing' }), badItem({ id: 4 }), badItem({ sets: { high_rep: 2 } }),
    badItem({ sets: { high_rep: 2, high_intensity: 0 } }),
    badItem({ sets: { high_rep: 1.5, high_intensity: 1 } }),
    ...[{ id: '' }, { date: '2027-02-29' }, { exerciseId: 'missing' }, { sets: -1 },
      { sets: Infinity }, { mode: 'easy' }, { planExerciseId: 7 }].map(change =>
      ({ ...data, log: [log, { ...log, id: 'second', ...change }] })),
    ...[{ activePlanId: 'missing' }, { equipment: ['chair'] }, { equipment: ['cable', 'cable'] },
      { equipment: null }].map(change => ({ ...data, settings: { ...data.settings, ...change } })),
  ]
  for (const input of damaged) await expect(storage.restoreBackup(input)).rejects.toThrow()
  expect(transaction).not.toHaveBeenCalled()
  expect(await storage.makeBackup()).toEqual({ ...original, savedAt: expect.any(String) })
})
