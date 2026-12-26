// The shared names and data shapes. Stage 01 copies this file to app/src/types.ts.
// Every AI uses these exact names. If one must change, change it here first, then in app/.

export type MuscleId =
  | 'chest' | 'serratus_anterior' | 'front_delts' | 'side_delts' | 'rear_delts' | 'biceps' | 'brachialis' | 'triceps'
  | 'forearm_flexors' | 'forearm_extensors' | 'brachioradialis'
  | 'abs' | 'obliques' | 'traps' | 'mid_back' | 'lats' | 'lower_back' | 'glutes'
  | 'hip_abductors' | 'hip_flexors' | 'quads' | 'outer_quads' | 'adductors' | 'hamstrings' | 'calves' | 'shins'
  | 'ankles_feet' | 'neck';

export type EquipmentId = 'dumbbells' | 'bench' | 'cable' | 'machine' | 'pull_up_bar' | 'barbell' | 'dip_station';

/** The 3D body the user picks on the Body tab. 'female' is added when its statue is built. See _shared/characters.md. */
export type BodyId = 'david' | 'muscle';

/** The switch at the top of the Plan tab. */
export type Mode = 'high_rep' | 'high_intensity';

export type Weekday = 'Mon' | 'Tue' | 'Wed' | 'Thu' | 'Fri' | 'Sat' | 'Sun';

// ---------- App files (never change on the phone) ----------

export interface Muscle { id: MuscleId; name: string; faceAngle: Record<BodyId, number> }

export interface Exercise {
  id: string;
  name: string;
  mainMuscle: MuscleId; // never outer_quads, brachialis, hip_flexors or serratus_anterior. See percentages.md
  worked: Partial<Record<MuscleId, number>>; // 1 to 100
  equipment: EquipmentId[]; // all are needed; empty = none needed
  size: 'big' | 'small';
  leg: boolean;
  description: string;
  pictures: string[]; // [start, end], or one still
  repdbId: string;
  holdSeconds?: Record<Mode, string>; // show this in place of reps
}

/** form-tips.json is Record<exercise id, FormTips>. Shown on the Exercises and Plan tabs. */
export interface FormTips { steps: string[]; mistake: string } // three steps

export interface PlanTemplate {
  id: string;
  name: string;
  goodFor: string;
  days: { id: string; name: string; weekday: Weekday; exercises: { exerciseId: string; sets: number }[] }[];
  // sets = the High rep number
}

// ---------- Saved on the phone ----------

export interface MyPlan {
  id: string;
  templateId: string | null; // null = Build my own
  name: string;
  mode: Mode;
  days: { id: string; name: string; weekday: Weekday; exercises: MyPlanExercise[] }[];
}

export interface MyPlanExercise {
  id: string; // unique in the plan, so one exercise can appear twice
  exerciseId: string;
  sets: Record<Mode, number>; // filled in when the plan is copied; the user can edit each one
}

export interface LogEntry {
  id: string;
  date: string; // local day, YYYY-MM-DD
  exerciseId: string;
  sets: number; // warm-ups are never logged
  mode: Mode;
  planExerciseId: string | null;
}

export interface UserSettings {
  activePlanId: string | null; // null on first open
  equipment: EquipmentId[]; // all on by default
}

export interface Backup { version: 1; savedAt: string; plans: MyPlan[]; log: LogEntry[]; settings: UserSettings }

// ---------- Functions other parts call ----------

/** app/src/lib/bodyChoice.ts. Remembers the picked body on this phone. Not part of a backup. */
export interface BodyChoice {
  getBody(): BodyId; // david on first open
  saveBody(id: BodyId): void;
}

/** app/src/lib/scoring.ts. Pure functions. No saving, no screen code. */
export interface Scoring {
  weekStart(date: string): string; // the Monday on or before the date
  scoreLog(entries: LogEntry[]): Partial<Record<MuscleId, number>>;
  scorePlan(plan: MyPlan): Partial<Record<MuscleId, number>>; // for the plan preview
  toLevels(scores: Partial<Record<MuscleId, number>>): Partial<Record<MuscleId, number>>; // score / fullRedScore, max 1
}

/** app/src/lib/planRules.ts. Pure functions. */
export interface PlanRules {
  setsFor(exercise: Exercise, highRepSets: number, mode: Mode): number;
  copyTemplate(template: PlanTemplate, mode: Mode, weekdays: Weekday[]): MyPlan;
  swapsFor(exerciseId: string, equipment: EquipmentId[]): Exercise[];
  missedMuscles(plan: MyPlan): MuscleId[];
}

/** app/src/lib/storage.ts. The only file that touches IndexedDB. */
export interface Storage {
  getSettings(): Promise<UserSettings>;
  saveSettings(settings: UserSettings): Promise<void>;
  getPlans(): Promise<MyPlan[]>;
  savePlan(plan: MyPlan): Promise<void>;
  deletePlan(id: string): Promise<void>;
  getLog(fromDate: string, toDate: string): Promise<LogEntry[]>; // both days included
  addLog(entry: LogEntry): Promise<void>;
  removeLog(id: string): Promise<void>;
  makeBackup(): Promise<Backup>;
  restoreBackup(data: unknown): Promise<void>; // throws and changes nothing if the file is bad
}
