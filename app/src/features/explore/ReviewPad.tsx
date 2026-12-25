import { useLayoutEffect, useReducer, useRef, type PointerEvent, type RefObject } from 'react';
import type { ReviewCamera } from '../../body/BodyViewer.js';
import { drawInk, fit, reframe, unproject, type Point, type Stroke, type Tool } from './review';

interface PadProps {
  pad: RefObject<HTMLCanvasElement | null>;
  view: ReviewCamera;
  tool: Tool;
  color: string;
  strokes: Stroke[];
  change: (view: ReviewCamera, moving?: boolean) => void;
  commit: (stroke: Stroke) => void;
}

function pair(a: Point, b: Point) {
  return {
    midpoint: { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 },
    distance: Math.max(1, Math.hypot(a.x - b.x, a.y - b.y)),
  };
}

export function ReviewPad({ pad, view, tool, color, strokes, change, commit }: PadProps) {
  const fingers = useRef(new Map<number, Point>());
  const gesture = useRef<{
    view: ReviewCamera; start: Point; pinch?: ReturnType<typeof pair>; ink?: Stroke;
  } | null>(null);

  function paint() {
    const canvas = pad.current;
    const ctx = canvas?.getContext('2d');
    if (!canvas || !ctx || !canvas.clientWidth || !canvas.clientHeight) return;
    const ratio = Math.min(devicePixelRatio || 1, 3);
    const width = Math.round(canvas.clientWidth * ratio), height = Math.round(canvas.clientHeight * ratio);
    if (canvas.width !== width || canvas.height !== height) {
      canvas.width = width;
      canvas.height = height;
    }
    ctx.resetTransform();
    ctx.clearRect(0, 0, width, height);
    const ink = gesture.current?.ink;
    drawInk(ctx, canvas.getBoundingClientRect(), view, ink ? [...strokes, ink] : strokes);
  }

  // Repaint after a resize without recreating the observer for every pinch event.
  const [, resized] = useReducer((n: number) => n + 1, 0);
  useLayoutEffect(paint);
  useLayoutEffect(() => {
    const observer = new ResizeObserver(() => resized());
    observer.observe(pad.current!);
    return () => observer.disconnect();
  }, [pad]);

  useLayoutEffect(() => {
    const canvas = pad.current!;
    const wheel = (event: WheelEvent) => {
      event.preventDefault();
      const r = canvas.getBoundingClientRect();
      const anchor = { x: event.clientX - r.left, y: event.clientY - r.top };
      change(reframe(view, r, Math.exp(-event.deltaY * .0025), anchor));
    };
    canvas.addEventListener('wheel', wheel, { passive: false });
    return () => canvas.removeEventListener('wheel', wheel);
  }, [change, view, pad]);

  function point(e: PointerEvent<HTMLCanvasElement>): Point {
    const r = e.currentTarget.getBoundingClientRect();
    return { x: e.clientX - r.left, y: e.clientY - r.top };
  }

  function down(e: PointerEvent<HTMLCanvasElement>) {
    const touches = fingers.current;
    if (e.button !== 0 || touches.size >= 2 || (touches.size && !gesture.current)) return;
    e.currentTarget.setPointerCapture(e.pointerId);
    const start = point(e);
    touches.set(e.pointerId, start);
    const [a, b] = touches.values();
    const size = e.currentTarget.getBoundingClientRect();
    // The second finger cancels the pending pen stroke, including its initial dot.
    gesture.current = b ? { view, start, pinch: pair(a, b) } : {
      view, start,
      ink: tool === 'Draw' ? { color, points: [unproject(start, view, size)] } : undefined,
    };
    paint();
  }

  function move(e: PointerEvent<HTMLCanvasElement>) {
    const g = gesture.current, touches = fingers.current;
    if (!g || !touches.has(e.pointerId)) return;
    const p = point(e), size = e.currentTarget.getBoundingClientRect();
    touches.set(e.pointerId, p);
    if (g.pinch) {
      const [a, b] = touches.values();
      const next = pair(a, b);
      change(reframe(g.view, size, next.distance / g.pinch.distance, g.pinch.midpoint, next.midpoint), true);
    } else if (g.ink) {
      if (g.ink.points.length === 1 && Math.hypot(p.x - g.start.x, p.y - g.start.y) < 2) return;
      const last = g.ink.points[g.ink.points.length - 1];
      const next = unproject(p, g.view, size);
      if (Math.hypot(last.x - next.x, last.y - next.y) > .00015 / g.view.zoom) {
        g.ink.points.push(next);
        paint();
      }
    } else if (tool === 'Move') {
      change(reframe(g.view, size, 1, g.start, p), true);
    } else {
      // A light tap should not accidentally leave a marked angle.
      const dx = p.x - g.start.x;
      const yaw = Math.abs(dx) < 4 ? g.view.yaw :
        g.view.yaw + dx * 4.2 / (size.width * Math.sqrt(g.view.zoom));
      change({ ...g.view, yaw }, true);
    }
  }

  function finish(e: PointerEvent<HTMLCanvasElement>) {
    const g = gesture.current;
    if (!fingers.current.has(e.pointerId)) return;
    if (e.type === 'pointerup' && g?.ink) move(e);
    fingers.current.delete(e.pointerId);
    if (!g) return;
    gesture.current = null;
    if (g?.ink && e.type === 'pointerup') commit(g.ink);
    else {
      change(view);
      paint();
    }
  }

  return (
    <canvas ref={pad} className="review-pad" data-tool={tool}
      aria-label="Statue markup. Pinch to zoom and move, or use the zoom buttons."
      onPointerDown={down} onPointerMove={move} onPointerUp={finish}
      onPointerCancel={finish} onLostPointerCapture={finish}
      onDoubleClick={(e) => {
        if (tool === 'Draw') return;
        const r = e.currentTarget.getBoundingClientRect();
        change(view.zoom > 1 ? fit(view.yaw) : reframe(view, r, 3,
          { x: e.clientX - r.left, y: e.clientY - r.top }, { x: r.width / 2, y: r.height / 2 }));
      }}
    />
  );
}
