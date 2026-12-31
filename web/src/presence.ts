// Notices that somebody is really there: a key, a click, the wheel, a finger, or a mouse that goes somewhere. What the page does by itself never counts,
// and neither does a mouse that only trembles on its desk.
const FAR = 40; // pixels a mouse has to get away from where it was
const SOON = 5000; // milliseconds in which it has to get there

export function presence(there: () => void) {
  let x = 0;
  let y = 0;
  let since = 0;
  for (const e of ['keydown', 'pointerdown', 'wheel']) addEventListener(e, there, { passive: true, capture: true });
  addEventListener(
    'pointermove',
    e => {
      const t = Date.now();
      if (t - since > SOON) {
        x = y = 0;
        since = t;
      }
      x += e.movementX;
      y += e.movementY;
      if (Math.hypot(x, y) < FAR) return;
      since = 0;
      there();
    },
    { passive: true, capture: true },
  );
}
