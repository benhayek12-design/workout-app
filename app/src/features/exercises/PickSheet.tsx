import { useEffect, useRef, type KeyboardEvent } from 'react';
import { Icon } from '../../components/Icon';
import './PickSheet.css';

interface PickSheetProps<Id extends string> {
  title: string;
  /** The choice that clears this filter, for example "All muscles". */
  all: string;
  groups: { title?: string; choices: { id: Id; label: string }[] }[];
  picked: Id | null;
  onPick: (id: Id | null) => void;
  onClose: () => void;
}

/** A sheet of choices over the whole app. It stays inside .app, so it turns with it on a sideways phone. */
export function PickSheet<Id extends string>({ title, all, groups, picked, onPick, onClose }: PickSheetProps<Id>) {
  const sheet = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const opener = document.activeElement as HTMLElement | null;
    sheet.current?.focus({ preventScroll: true });
    return () => opener?.focus({ preventScroll: true });
  }, []);

  function onKeyDown(e: KeyboardEvent) {
    if (e.key === 'Escape') onClose();
    if (e.key !== 'Tab') return;
    // Keep the focus in the sheet.
    const buttons = sheet.current!.querySelectorAll('button');
    const edge = e.shiftKey ? buttons[0] : buttons[buttons.length - 1];
    if (document.activeElement === edge || (e.shiftKey && document.activeElement === sheet.current)) {
      e.preventDefault();
      buttons[e.shiftKey ? buttons.length - 1 : 0].focus();
    }
  }

  const choice = (id: Id | null, label: string) => (
    <button key={label} type="button" className="chip" aria-pressed={id === picked} onClick={() => { onPick(id); onClose(); }}>
      {label}
    </button>
  );

  return (
    <div className="pick" onKeyDown={onKeyDown}>
      <div className="pick-backdrop" aria-hidden="true" onClick={onClose} />
      <div ref={sheet} className="pick-sheet" role="dialog" aria-modal="true" aria-label={title} tabIndex={-1}>
        <header>
          <h2>{title}</h2>
          {choice(null, all)}
          <button type="button" className="close-button" aria-label="Close" onClick={onClose}><Icon name="Close" /></button>
        </header>
        <div className="pick-choices">
          {groups.map((group, i) => (
            <div key={i} role="group" aria-label={group.title ?? title}>
              {group.title && <h3>{group.title}</h3>}
              <div className="chips">{group.choices.map(({ id, label }) => choice(id, label))}</div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
