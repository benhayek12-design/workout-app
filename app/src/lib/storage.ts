import { openDB, type DBSchema, type IDBPDatabase } from 'idb'
import exercises from '../data/exercises.json'
import plans from '../data/plans.json'
import type { Backup, EquipmentId, LogEntry, MyPlan, Storage, UserSettings } from '../types'
import { isDay } from './scoring'

interface WorkoutDB extends DBSchema {
  settings: { key: string, value: UserSettings }
  plans: { key: string, value: MyPlan }
  log: { key: string, value: LogEntry, indexes: { date: string } }
}

const exerciseIds = new Set(exercises.map(item => item.id))
const templateIds = new Set(plans.map(item => item.id))
const equipment = new Set<string>(exercises.flatMap(item => item.equipment))
const weekdays = new Set(['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'])
const stores = ['settings', 'plans', 'log'] as const
const settingsKey = 'user'

let connection: Promise<IDBPDatabase<WorkoutDB>> | undefined
function database() {
  connection ??= openDB<WorkoutDB>('workout-app', 1, {
    upgrade(db) {
      db.createObjectStore('settings')
      db.createObjectStore('plans', { keyPath: 'id' })
      db.createObjectStore('log', { keyPath: 'id' }).createIndex('date', 'date')
    },
    terminated() { connection = undefined },
  }).catch(error => {
    connection = undefined
    throw error
  })
  return connection
}

function defaults(): UserSettings {
  return { activePlanId: null, equipment: Array.from(equipment) as EquipmentId[] }
}

function fields(value: unknown, names: string[]): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value)
    && Object.keys(value).length === names.length
    && names.every(name => Object.prototype.hasOwnProperty.call(value, name))
}

function text(value: unknown): value is string {
  return typeof value === 'string' && value.trim().length > 0
}

function count(value: unknown): boolean {
  return typeof value === 'number' && Number.isSafeInteger(value) && value > 0
}

function mode(value: unknown): boolean {
  return value === 'high_rep' || value === 'high_intensity'
}

function uniqueId(ids: Set<string>, id: unknown): boolean {
  if (!text(id) || ids.has(id)) return false
  ids.add(id)
  return true
}

function validSettings(value: unknown): value is UserSettings {
  return fields(value, ['activePlanId', 'equipment'])
    && (value.activePlanId === null || text(value.activePlanId))
    && Array.isArray(value.equipment)
    && new Set(value.equipment).size === value.equipment.length
    && Array.from(value.equipment).every(id => equipment.has(id))
}

function validPlan(plan: unknown): plan is MyPlan {
  const days = new Set<string>()
  const items = new Set<string>()
  return fields(plan, ['id', 'templateId', 'name', 'mode', 'days'])
    && text(plan.id) && text(plan.name) && mode(plan.mode)
    && (plan.templateId === null || (text(plan.templateId) && templateIds.has(plan.templateId)))
    && Array.isArray(plan.days) && Array.from(plan.days).every(day =>
      fields(day, ['id', 'name', 'weekday', 'exercises'])
      && uniqueId(days, day.id) && text(day.name) && text(day.weekday) && weekdays.has(day.weekday)
      && Array.isArray(day.exercises) && Array.from(day.exercises).every(item =>
        fields(item, ['id', 'exerciseId', 'sets'])
        && uniqueId(items, item.id) && text(item.exerciseId) && exerciseIds.has(item.exerciseId)
        && fields(item.sets, ['high_rep', 'high_intensity'])
        && count(item.sets.high_rep) && count(item.sets.high_intensity)))
}

function validEntry(entry: unknown): entry is LogEntry {
  // A logged workout can outlive its plan or an exercise removed from that plan.
  return fields(entry, ['id', 'date', 'exerciseId', 'sets', 'mode', 'planExerciseId'])
    && text(entry.id) && isDay(entry.date) && text(entry.exerciseId) && exerciseIds.has(entry.exerciseId)
    && count(entry.sets) && mode(entry.mode)
    && (entry.planExerciseId === null || text(entry.planExerciseId))
}

function validBackup(data: unknown): data is Backup {
  const planIds = new Set<string>()
  const logIds = new Set<string>()
  return fields(data, ['version', 'savedAt', 'plans', 'log', 'settings'])
    && data.version === 1 && text(data.savedAt)
    && isDay(data.savedAt.slice(0, 10))
    && /^\d{4}-\d{2}-\d{2}T([01]\d|2[0-3]):[0-5]\d:[0-5]\d(\.\d{3})?Z$/.test(data.savedAt)
    && Array.isArray(data.plans)
    && Array.from(data.plans).every(plan => validPlan(plan) && uniqueId(planIds, plan.id))
    && Array.isArray(data.log)
    && Array.from(data.log).every(entry => validEntry(entry) && uniqueId(logIds, entry.id))
    && validSettings(data.settings)
    && (data.settings.activePlanId === null || planIds.has(data.settings.activePlanId))
}

export async function getSettings(): Promise<UserSettings> {
  const db = await database()
  return (await db.get('settings', settingsKey)) ?? defaults()
}

export async function saveSettings(settings: UserSettings): Promise<void> {
  if (!validSettings(settings)) throw new Error('Invalid settings')
  const snapshot = { activePlanId: settings.activePlanId, equipment: [...settings.equipment] }
  const tx = (await database()).transaction(['settings', 'plans'], 'readwrite')
  async function save() {
    if (snapshot.activePlanId !== null && !await tx.objectStore('plans').get(snapshot.activePlanId)) {
      throw new Error('Active plan does not exist')
    }
    await tx.objectStore('settings').put(snapshot, settingsKey)
  }
  await Promise.all([save(), tx.done])
}

export async function getPlans(): Promise<MyPlan[]> {
  return (await database()).getAll('plans')
}

export async function savePlan(plan: MyPlan): Promise<void> {
  const db = await database()
  if (!validPlan(plan)) throw new Error('Invalid plan')
  await db.put('plans', plan)
}

export async function deletePlan(id: string): Promise<void> {
  const tx = (await database()).transaction(['settings', 'plans'], 'readwrite')
  async function clearActivePlan() {
    const store = tx.objectStore('settings')
    const settings = await store.get(settingsKey)
    if (settings?.activePlanId === id) await store.put({ ...settings, activePlanId: null }, settingsKey)
  }
  await Promise.all([tx.objectStore('plans').delete(id), clearActivePlan(), tx.done])
}

export async function getLog(fromDate: string, toDate: string): Promise<LogEntry[]> {
  if (!isDay(fromDate) || !isDay(toDate) || fromDate > toDate) throw new RangeError('Invalid date range')
  return (await database()).getAllFromIndex('log', 'date', IDBKeyRange.bound(fromDate, toDate))
}

export async function addLog(entry: LogEntry): Promise<void> {
  const db = await database()
  if (!validEntry(entry)) throw new Error('Invalid workout')
  await db.add('log', entry)
}

export async function removeLog(id: string): Promise<void> {
  await (await database()).delete('log', id)
}

export async function makeBackup(): Promise<Backup> {
  const tx = (await database()).transaction(stores)
  const [settings, plans, log] = await Promise.all([
    tx.objectStore('settings').get(settingsKey),
    tx.objectStore('plans').getAll(),
    tx.objectStore('log').getAll(),
    tx.done,
  ])
  return { version: 1, savedAt: new Date().toISOString(), plans, log, settings: settings ?? defaults() }
}

export async function restoreBackup(input: unknown): Promise<void> {
  // Validate the same snapshot that will be written, even if opening the DB takes time.
  const data: unknown = structuredClone(input)
  if (!validBackup(data)) throw new Error('Invalid workout backup')
  const tx = (await database()).transaction(stores, 'readwrite')
  const planStore = tx.objectStore('plans')
  const logStore = tx.objectStore('log')
  // Queue every change in the same transaction. A failed request rolls it all back.
  await Promise.all([
    tx.done, planStore.clear(), logStore.clear(),
    ...data.plans.map(plan => planStore.add(plan)),
    ...data.log.map(entry => logStore.add(entry)),
    tx.objectStore('settings').put(data.settings, settingsKey),
  ])
}

export const storage: Storage = {
  getSettings, saveSettings, getPlans, savePlan, deletePlan,
  getLog, addLog, removeLog, makeBackup, restoreBackup,
}
