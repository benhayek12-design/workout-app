import type { MuscleId } from '../types';
// The import above assumes this file sits in app/src/body/ and types.ts in app/src/.

/** 0 = grey-white, 1 = full red. A muscle you leave out is 0. */
export type MuscleLevels = Partial<Record<MuscleId, number>>;

export interface BodyViewer {
  setLevels(levels: MuscleLevels): void;
  /** Turns the short way round. Use faceAngle from muscles.json. 0 = front, 3.14 = back. */
  turnTo(angle: number): void;
  getYaw(): number;
  /** Call this when the component unmounts. */
  destroy(): void;
}

/** Throws if the phone has no WebGL. Catch it and show a muscle list instead. */
export function createBodyViewer(
  canvas: HTMLCanvasElement,
  options?: { yaw?: number; onPick?: (muscle: MuscleId) => void },
): BodyViewer;

export function levelColor(level: number): string;
