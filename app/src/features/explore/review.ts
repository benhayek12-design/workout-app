import { pixelsPerUnit, type ReviewCamera } from '../../body/BodyViewer.js';

export type Point = { x: number; y: number };
export type Stroke = { color: string; points: Point[] };
export type MarkedView = { camera: ReviewCamera; strokes: Stroke[] };
export type Tool = 'Rotate' | 'Move' | 'Draw';
export type ReviewDraft = { views: MarkedView[]; camera: ReviewCamera; color: string };
export const MAX_ZOOM = 10;
export const COLORS = [
  ['Red', '#e42039'], ['Orange', '#ff8900'], ['Green', '#009363'],
  ['Blue', '#1264eb'], ['Purple', '#8a31db'],
] as const;

export function fit(yaw: number): ReviewCamera {
  return { x: 0, y: 0.9, zoom: 1, yaw };
}

export function degrees(yaw: number) {
  const d = Math.round(yaw * 180 / Math.PI);
  return ((d % 360) + 360) % 360;
}

type Size = { width: number; height: number };
export function project(p: Point, view: ReviewCamera, size: Size): Point {
  const scale = pixelsPerUnit(size.width, size.height, view.zoom);
  return { x: (p.x - view.x) * scale + size.width / 2, y: (view.y - p.y) * scale + size.height / 2 };
}

export function unproject(p: Point, view: ReviewCamera, size: Size): Point {
  const scale = pixelsPerUnit(size.width, size.height, view.zoom);
  return { x: view.x + (p.x - size.width / 2) / scale, y: view.y - (p.y - size.height / 2) / scale };
}

const clamp = (n: number, limit: number) => Math.max(-limit, Math.min(limit, n));

// Keep the original subject under the moving pinch midpoint, including when
// the user stops spreading their fingers and simply moves both together.
export function reframe(view: ReviewCamera, size: Size, scale: number, from: Point, to = from): ReviewCamera {
  const zoom = Math.min(MAX_ZOOM, Math.max(1, view.zoom * scale));
  if (zoom === 1) return fit(view.yaw);
  const start = unproject(from, view, size);
  const end = unproject(to, { ...view, zoom }, size);
  return {
    yaw: view.yaw, zoom,
    x: clamp(view.x + start.x - end.x, Math.min(0.32, (zoom - 1) * 0.44)),
    y: 0.9 + clamp(view.y - 0.9 + start.y - end.y, Math.min(0.9, (zoom - 1) * 0.9)),
  };
}

export function setStrokes(views: MarkedView[], camera: ReviewCamera, strokes: Stroke[]): MarkedView[] {
  const index = views.findIndex((view) => view.camera.yaw === camera.yaw);
  if (!strokes.length) return views.filter((_, i) => i !== index);
  const next = views.slice();
  next[index === -1 ? next.length : index] = { camera, strokes };
  return next;
}

// Store ink in the plane of the marked angle. A circle can extend beyond the
// silhouette and still follow the model during zoom, pan and screen resize.
export function drawInk(ctx: CanvasRenderingContext2D, size: Size, view: ReviewCamera, strokes: Stroke[]) {
  const scale = ctx.canvas.width / size.width;
  ctx.setTransform(scale, 0, 0, ctx.canvas.height / size.height, 0, 0);
  ctx.lineCap = ctx.lineJoin = 'round';
  for (const { points, color } of strokes) {
    const first = project(points[0], view, size);
    ctx.beginPath();
    ctx.moveTo(first.x, first.y);
    if (points.length === 1) ctx.lineTo(first.x + 0.01, first.y);
    for (let i = 1; i < points.length; i++) {
      const p = project(points[i], view, size);
      ctx.lineTo(p.x, p.y);
    }
    ctx.lineWidth = points.length === 1 ? 13 : 6;
    ctx.strokeStyle = '#ffffffdf';
    ctx.stroke();
    ctx.lineWidth -= 2;
    ctx.strokeStyle = color;
    ctx.stroke();
  }
}

export async function markedImage(
  frame: HTMLCanvasElement, size: Size, name: string, camera: ReviewCamera, strokes: Stroke[],
) {
  const ctx = frame.getContext('2d');
  if (!ctx) throw new Error('Image unavailable');
  ctx.globalCompositeOperation = 'destination-over';
  ctx.fillStyle = '#dde1e4';
  ctx.fillRect(0, 0, frame.width, frame.height);
  ctx.globalCompositeOperation = 'source-over';
  drawInk(ctx, size, camera, strokes);
  // Keep the caption outside the drawing so it never hides the exact issue.
  const out = document.createElement('canvas');
  const ratio = frame.width / size.width;
  out.width = frame.width;
  out.height = frame.height + Math.round(44 * ratio);
  const caption = out.getContext('2d');
  if (!caption) throw new Error('Image unavailable');
  caption.drawImage(frame, 0, 0);
  caption.scale(ratio, ratio);
  const y = frame.height / ratio;
  caption.fillStyle = 'white';
  caption.fillRect(0, y, size.width, 45);
  caption.font = '600 16px Barlow, sans-serif';
  caption.fillStyle = '#171b1f';
  caption.fillText(name, 16, y + 28);
  caption.textAlign = 'right';
  const angle = degrees(camera.yaw);
  caption.fillText(angle + '°  ·  ' + camera.zoom.toFixed(1) + '×', size.width - 16, y + 28);
  const blob = await new Promise<Blob | null>((resolve) => out.toBlob(resolve, 'image/png'));
  if (!blob) throw new Error('Could not save image');
  return new File([blob], name + '-' + angle + 'deg.png', { type: 'image/png' });
}
