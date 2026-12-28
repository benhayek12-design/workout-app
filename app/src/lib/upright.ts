/** Keeps the app upright on a sideways phone. An iPhone does not let a web app lock the screen, so when the
    screen flips, index.css turns the app back by a quarter turn. Tablets and computers are left alone. */

interface Spot { clientX: number; clientY: number }

const SIDEWAYS = '(orientation: landscape) and (max-height: 520px) and (pointer: coarse)';

/** The side of the screen where the top of a sideways phone is. */
const phoneTop = () => document.documentElement.dataset.phoneTop;

export function keepUpright() {
  const sideways = window.matchMedia(SIDEWAYS);
  function update() {
    const angle = window.orientation ?? screen.orientation?.angle ?? 0;
    const top = !sideways.matches ? '' : angle === 90 ? 'left' : angle === -90 || angle === 270 ? 'right' : '';
    if (top) document.documentElement.dataset.phoneTop = top;
    else delete document.documentElement.dataset.phoneTop;
  }
  update();
  window.addEventListener('resize', update);
  window.addEventListener('orientationchange', update);
}

/** The size of an element as the user sees it. */
export function sizeOf(element: Element) {
  const { width, height } = element.getBoundingClientRect();
  return phoneTop() ? { width: height, height: width } : { width, height };
}

/** Where a touch is on an element, from the element's own top left corner. */
export function pointOn(element: Element, { clientX, clientY }: Spot) {
  const box = element.getBoundingClientRect();
  if (phoneTop() === 'left') return { x: box.bottom - clientY, y: clientX - box.left };
  if (phoneTop() === 'right') return { x: clientY - box.top, y: box.right - clientX };
  return { x: clientX - box.left, y: clientY - box.top };
}
