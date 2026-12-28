import { useEffect, useLayoutEffect, useRef, type RefObject } from 'react';
import { Icon } from './Icon';

/** Puts a list back where it was after its card closes. `top` lives in App, so a visit to another tab keeps it too.
    Spread the result on the element that scrolls the list. */
export function useListPlace(top: RefObject<number>, open: string | null) {
  const list = useRef<HTMLDivElement>(null);
  const last = useRef(open);
  useLayoutEffect(() => {
    if (!open && list.current) {
      list.current.scrollTop = top.current;
      if (last.current) {
        list.current.querySelector<HTMLElement>(`[data-exercise="${last.current}"]`)?.focus({ preventScroll: true });
      }
    }
    last.current = open;
  }, [open, top]);
  return { ref: list, onScroll: () => { if (list.current) top.current = list.current.scrollTop; } };
}

/** Closes a card. It takes the focus, so a keyboard or VoiceOver starts at the top of the card. */
export function BackButton({ label, onClick }: { label: string; onClick: () => void }) {
  const button = useRef<HTMLButtonElement>(null);
  useEffect(() => button.current?.focus({ preventScroll: true }), []);
  return (
    <button ref={button} type="button" className="back-button" onClick={onClick}>
      <Icon name="Back" />{label}
    </button>
  );
}
