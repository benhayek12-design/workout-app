import exerciseData from '../data/exercises.json';
import tipData from '../data/form-tips.json';
import muscleData from '../data/muscles.json';
import type { EquipmentId, Exercise, FormTips, Muscle, MuscleId } from '../types';

export const EXERCISES = exerciseData as Exercise[];
export const MUSCLES = muscleData as Muscle[];
export const TIPS = tipData as Record<string, FormTips>;

export const muscleName = (id: MuscleId) => MUSCLES.find((m) => m.id === id)!.name;

/** The order of the muscle filter and of the full exercise list. */
export const MUSCLE_GROUPS: { title: string; muscles: MuscleId[] }[] = [
  { title: 'Arms', muscles: ['biceps', 'brachialis', 'triceps', 'brachioradialis', 'forearm_flexors', 'forearm_extensors'] },
  { title: 'Chest and shoulders', muscles: ['chest', 'serratus_anterior', 'front_delts', 'side_delts', 'rear_delts'] },
  { title: 'Back and neck', muscles: ['traps', 'mid_back', 'lats', 'lower_back', 'neck'] },
  { title: 'Core', muscles: ['abs', 'obliques'] },
  {
    title: 'Hips and legs',
    muscles: ['glutes', 'hip_abductors', 'hip_flexors', 'adductors', 'quads', 'outer_quads', 'hamstrings', 'calves',
      'shins', 'ankles_feet'],
  },
];

export type EquipmentFilter = EquipmentId | 'none';

export const EQUIPMENT: { id: EquipmentFilter; label: string }[] = [
  { id: 'dumbbells', label: 'Dumbbells' },
  { id: 'bench', label: 'Bench' },
  { id: 'cable', label: 'Cable' },
  { id: 'machine', label: 'Machine' },
  { id: 'pull_up_bar', label: 'Pull-up bar' },
  { id: 'barbell', label: 'Barbell' },
  { id: 'dip_station', label: 'Dip station' },
  { id: 'none', label: 'No equipment' },
];

export const equipmentName = (id: EquipmentFilter) => EQUIPMENT.find((e) => e.id === id)!.label;

/** For example "Dumbbells and bench". */
export function equipmentText({ equipment }: Exercise) {
  const text = (equipment.length ? equipment : ['none' as const]).map(equipmentName).join(' and ');
  return text[0] + text.slice(1).toLowerCase();
}

/** Every muscle an exercise works, highest % first. */
export const workedMuscles = ({ worked }: Exercise) =>
  (Object.entries(worked) as [MuscleId, number][]).sort((a, b) => b[1] - a[1]);

// An iPhone types a curly apostrophe, and "pull up" should find Pull-up.
const plain = (text: string) => text.toLowerCase().replace(/[‘’]/g, "'").replace(/[-\s]+/g, ' ').trim();

export function findExercises(query: string, equipment: EquipmentFilter | null) {
  const wanted = plain(query);
  return EXERCISES.filter((e) => plain(e.name).includes(wanted)
    && (!equipment || (equipment === 'none' ? !e.equipment.length : e.equipment.includes(equipment))));
}

export interface ExerciseSection {
  title: string;
  /** percent is for the chosen muscle. It is left out when no muscle is chosen. */
  rows: { exercise: Exercise; percent?: number }[];
}

/** Main exercises first, then Also works. With no muscle: every exercise, by body area. Leaves out empty sections. */
export function sectionsFor(muscle: MuscleId | null, exercises: Exercise[]): ExerciseSection[] {
  let sections: ExerciseSection[];
  if (muscle) {
    // Outer quads copies Quads and has no main exercise of its own.
    const main = muscle === 'outer_quads' ? 'quads' : muscle;
    const rows = exercises.filter((e) => e.worked[muscle]).map((exercise) => ({ exercise, percent: exercise.worked[muscle]! }));
    sections = [
      { title: 'Main exercises', rows: rows.filter(({ exercise }) => exercise.mainMuscle === main) },
      {
        title: `Also works ${muscleName(muscle).toLowerCase()}`,
        rows: rows.filter(({ exercise }) => exercise.mainMuscle !== main).sort((a, b) => b.percent - a.percent),
      },
    ];
  } else {
    sections = MUSCLE_GROUPS.map(({ title, muscles }) => ({
      title,
      rows: muscles.flatMap((id) => exercises.filter((e) => e.mainMuscle === id)).map((exercise) => ({ exercise })),
    }));
  }
  return sections.filter(({ rows }) => rows.length);
}
