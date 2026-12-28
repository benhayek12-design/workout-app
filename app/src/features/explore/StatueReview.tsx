import { useEffect, useLayoutEffect, useRef, useState } from 'react';
import type { BodyViewer, ReviewCamera } from '../../body/BodyViewer.js';
import { sizeOf } from '../../lib/upright';
import { ReviewPad } from './ReviewPad';
import {
  COLORS, MAX_ZOOM, degrees, fit, markedImage, reframe, setStrokes,
  type ReviewDraft, type Stroke, type Tool,
} from './review';
import './StatueReview.css';

const paths = {
  Person: 'M16 7a4 4 0 1 1-8 0 4 4 0 0 1 8 0ZM4 21v-1a6 6 0 0 1 6-6h4a6 6 0 0 1 6 6v1',
  Chevron: 'M5 15.5 12 8.5l7 7',
  Draw: 'M4 16 16.5 3.5a2.83 2.83 0 0 1 4 4L8 20l-5 1 1-5ZM14 6l4 4M4 16l4 4',
  Move: 'M12 2v20M2 12h20M9 5l3-3 3 3M9 19l3 3 3-3M5 9l-3 3 3 3M19 9l3 3-3 3',
  Rotate: 'M21 4v6h-6m6 0a9 9 0 1 0-2 8',
  Undo: 'M8 5 3 10l5 5M3 10h11a6 6 0 0 1 6 6v3',
  Redo: 'M16 5l5 5-5 5m5-5H10a6 6 0 0 0-6 6v3',
  Clear: 'M3 6h18M9 6V3h6v3M6 6l1 15h10l1-15M10 10v7m4-7v7',
  Save: 'M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5',
  Check: 'M5 12l5 5L20 7',
  Plus: 'M5 12h14M12 5v14',
  Minus: 'M5 12h14',
};

export function Icon({ name }: { name: keyof typeof paths }) {
  return <svg aria-hidden="true" width="20" height="20" viewBox="0 0 24 24" fill="none"
    stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
    <path d={paths[name]} />
  </svg>;
}

function SaveView({ file, close }: { file: File; close: () => void }) {
  const dialog = useRef<HTMLDialogElement>(null);
  const [src, setSrc] = useState('');
  const [error, setError] = useState(false);
  const canShare = typeof navigator.share === 'function' && navigator.canShare?.({ files: [file] });

  useEffect(() => {
    const el = dialog.current!;
    const url = URL.createObjectURL(file);
    setSrc(url);
    el.showModal();
    return () => { el.close(); URL.revokeObjectURL(url); };
  }, [file]);

  async function share() {
    try {
      await navigator.share({ files: [file] });
    } catch (err) {
      if (!(err instanceof Error && err.name === 'AbortError')) setError(true);
    }
  }

  return <dialog className="save-view" ref={dialog} onCancel={close} aria-label="Save marked view">
    {src && <img src={src} alt="Marked statue ready to save" />}
    <p className="quiet">{error && 'Sharing unavailable. '}Save the image and attach it in chat. On iPhone you can also touch and hold it.</p>
    <div>
      <button type="button" className="button" onClick={close}>Back</button>
      {canShare && <button type="button" className="button" onClick={share}>Share</button>}
      <a className="button solid" href={src} download={file.name}>Download</a>
    </div>
  </dialog>;
}

interface Props {
  name: string;
  viewer: BodyViewer | null;
  draft?: ReviewDraft;
  done: (draft: ReviewDraft) => void;
}

type Edit = { camera: ReviewCamera; before: Stroke[]; after: Stroke[] };
const tools: Tool[] = ['Rotate', 'Move', 'Draw'];
const empty: Stroke[] = [];

export function StatueReview({ name, viewer, draft, done }: Props) {
  const pad = useRef<HTMLCanvasElement>(null);
  const [view, setView] = useState(() => {
    const yaw = viewer?.getYaw() ?? 0;
    return draft?.camera.yaw === yaw ? draft.camera : fit(yaw);
  });
  const [moving, setMoving] = useState(false);
  const [tool, setTool] = useState<Tool>('Rotate');
  const [color, setColor] = useState<string>(draft?.color ?? COLORS[0][1]);
  const [views, setViews] = useState(draft?.views ?? []);
  const [undo, setUndo] = useState<Edit[]>([]);
  const [redo, setRedo] = useState<Edit[]>([]);
  const [file, setFile] = useState<File>();
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState(false);
  const strokes = views.find((v) => v.camera.yaw === view.yaw)?.strokes ?? empty;

  useLayoutEffect(() => {
    viewer?.setReview(view, moving);
  }, [viewer, view, moving]);
  useLayoutEffect(() => () => viewer?.setReview(null), [viewer]);

  function change(next: ReviewCamera, active = false) {
    setMoving(active);
    setView(next);
    if (next.zoom === 1 && tool === 'Move') setTool('Rotate');
  }

  function zoom(factor: number) {
    const r = sizeOf(pad.current!);
    change(reframe(view, r, factor, { x: r.width / 2, y: r.height / 2 }));
    if (tool !== 'Draw' && factor > 1) setTool('Move');
  }

  function edit(after: Stroke[]) {
    setUndo([...undo.slice(-59), { camera: view, before: strokes, after }]);
    setRedo([]);
    setViews(setStrokes(views, view, after));
  }

  function replay(forward: boolean) {
    const source = forward ? redo : undo;
    const step = source[source.length - 1];
    if (!step) return;
    change(step.camera);
    setViews(setStrokes(views, step.camera, forward ? step.after : step.before));
    setUndo(forward ? [...undo, step] : undo.slice(0, -1));
    setRedo(forward ? redo.slice(0, -1) : [...redo, step]);
  }

  async function save() {
    if (!viewer || !pad.current) return;
    setSaving(true);
    setError(false);
    try {
      const frame = viewer.snapshot();
      setFile(await markedImage(frame, sizeOf(pad.current), name, view, strokes));
    } catch {
      setError(true);
    } finally {
      setSaving(false);
    }
  }

  return <>
    <header className="review-header">
      <button className="done-review" type="button" onClick={() => done({ views, camera: view, color })}>Done</button>
      <h1>{name} <span>{degrees(view.yaw)}°</span></h1>
      <button type="button" className="button solid" disabled={!viewer || saving} onClick={save}>
        <Icon name="Save" />{saving ? 'Saving' : 'Save'}
      </button>
    </header>
    <ReviewPad pad={pad} view={view} tool={tool} color={color} strokes={strokes}
      change={change} commit={(stroke) => edit([...strokes, stroke])} />
    <div className="review-tools">
      {error ? <p className="review-hint" role="alert">Save failed. Try again or take a screenshot.</p>
        : views.length ? <div className="marked-views" role="group" aria-label="Marked angles">
          <span>Marked</span>
          {views.map(({ camera, strokes: marks }, i) =>
            <button type="button" key={camera.yaw} aria-pressed={camera.yaw === view.yaw}
              aria-label={'View ' + (i + 1) + ' at ' + degrees(camera.yaw) + ' degrees'}
              onClick={() => change(camera)}>
              <i style={{ background: marks[0].color }} />{degrees(camera.yaw)}°
            </button>)}
        </div> : <p className="review-hint">{tool === 'Draw' ? 'Tap or draw to mark' : tool === 'Move' ? 'Drag to move' : 'Drag to rotate'} · Pinch to zoom</p>}
      <div className="review-row">
        <div className="review-modes" role="group" aria-label="One finger controls">
          {tools.map((t) => <button type="button" key={t} aria-pressed={tool === t}
            disabled={t === 'Move' && view.zoom === 1} onClick={() => setTool(t)}><Icon name={t} />{t}</button>)}
        </div>
        <div className="review-history">
          <button type="button" aria-label="Undo" title="Undo" disabled={!undo.length} onClick={() => replay(false)}><Icon name="Undo" /></button>
          <button type="button" aria-label="Redo" title="Redo" disabled={!redo.length} onClick={() => replay(true)}><Icon name="Redo" /></button>
          <button type="button" aria-label="Clear this angle" title="Clear this angle" disabled={!strokes.length} onClick={() => edit([])}><Icon name="Clear" /></button>
        </div>
      </div>
      <div className="review-row">
        <div className="review-colors" role="group" aria-label="Pen color">
          {COLORS.map(([label, value]) => <button type="button" key={value} aria-label={label} title={label}
            aria-pressed={color === value && tool === 'Draw'} onClick={() => { setColor(value); setTool('Draw'); }}>
            <span style={{ background: value }}>{color === value && tool === 'Draw' && <Icon name="Check" />}</span>
          </button>)}
        </div>
        <div className="review-zoom" role="group" aria-label="Zoom">
          <button type="button" aria-label="Zoom out" disabled={view.zoom === 1} onClick={() => zoom(.5)}><Icon name="Minus" /></button>
          <button type="button" aria-label="Fit statue" title="Fit statue" onClick={() => change(fit(view.yaw))}>{+view.zoom.toFixed(1)}×</button>
          <button type="button" aria-label="Zoom in" disabled={view.zoom === MAX_ZOOM} onClick={() => zoom(2)}><Icon name="Plus" /></button>
        </div>
      </div>
    </div>
    {file && <SaveView file={file} close={() => setFile(undefined)} />}
  </>;
}
