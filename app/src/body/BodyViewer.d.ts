import type { BodyId, MuscleId } from '../types';
// The import above assumes this file sits in app/src/body/ and types.ts in app/src/.

/** 0 = grey-white, 1 = full red. A muscle you leave out is 0. */
export type MuscleLevels = Partial<Record<MuscleId, number>>;

export interface ReviewCamera { yaw: number; x: number; y: number; zoom: number }
export function pixelsPerUnit(w: number, h: number, zoom: number): number;

/** One muscle to bring into view, for example while a sheet covers the lower part of the body. */
export interface BodyFocus {
  muscle: MuscleId;
  /** The angle that shows it. Use faceAngle[body] from muscles.json. */
  yaw: number;
  /** The part of the canvas that nothing covers, in CSS pixels from its top edge. Asked again when the screen changes. */
  free(): { top: number; bottom: number };
}

export interface BodyViewer {
  setLevels(levels: MuscleLevels): void;
  /** Turns the short way round. Use faceAngle[body] from muscles.json. 0 = front, 3.14 = back. */
  turnTo(angle: number): void;
  /** Moves closer to one muscle. Turning and tapping still work. null = the whole body again. */
  focusOn(focus: BodyFocus | null): void;
  getYaw(): number;
  /** Override the camera for markup, or return to the normal body view. */
  setReview(camera: ReviewCamera | null, inMotion?: boolean): void;
  snapshot(): HTMLCanvasElement;
  /** Call this when the component unmounts. */
  destroy(): void;
}

/** The shape data of one body. Only createBodyViewer reads it. */
export interface BodyShape {
  readonly g: readonly string[];
  readonly indexBits?: 16 | 32;
  readonly loadDetail?: () => Promise<BodyShape>;
}
export interface BodyGeometry {
  readonly V: Float32Array;
  readonly E: Uint16Array | Uint32Array;
  readonly count: number;
}
export const MAX_DETAIL_VERTICES: number;
export const MAX_DETAIL_TRIANGLES: number;
export function decodeBodyGeometry(shape: BodyShape): BodyGeometry;
export function pickBodyMuscle(geometry: BodyGeometry, groups: readonly string[], x: number, y: number, yaw: number): MuscleId | null;

export interface MuscleBox { left: number; right: number; bottom: number; top: number }
export function muscleBox(geometry: BodyGeometry, groups: readonly string[], muscle: MuscleId, yaw: number): MuscleBox;
export function boxView(box: MuscleBox, w: number, h: number, free: { top: number; bottom: number }): { x: number; y: number; zoom: number };

/** Gets one body's shape. Only the picked body is downloaded. Fails if it cannot be downloaded. */
export function loadBody(id: BodyId): Promise<BodyShape>;

/** Throws if the phone has no WebGL. Catch it and show a muscle list instead. */
export function createBodyViewer(
  canvas: HTMLCanvasElement,
  shape: BodyShape,
  options?: {
    yaw?: number;
    /** CSS pixels at the top of the canvas to keep clear of the whole body, for example for a title. */
    headroom?: () => number;
    /** Start close to one muscle. */
    focus?: BodyFocus | null;
    onPick?: (muscle: MuscleId) => void;
    /** Where a touch is on the canvas. Needed only if the app turns the canvas on the screen. */
    pointAt?: (event: PointerEvent) => { x: number; y: number };
  },
): BodyViewer;

export function levelColor(level: number): string;
