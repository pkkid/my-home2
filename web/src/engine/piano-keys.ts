// The keyboard of the piano in the living room, as assets/piano-upright-black/build.py builds it: x from its middle to the right, y away from the player, z up from the floor.
export const PITCH = 0.0235,
  TOP = 0.745,
  FRONT = -0.276,
  BACK = FRONT + 0.163,
  NOTCH = FRONT + 0.0505,
  DIP = 0.0095,
  KEYS = 88,
  LOWEST = 21;
const C = -26 * PITCH + 2 * PITCH - 7 * PITCH;
const SHARP: Record<number, number> = { 1: 0.02115, 3: 0.04935, 6: 0.09065, 8: 0.1175, 10: 0.14435 };
const WHITE: Record<number, number> = { 0: 0, 2: 1, 4: 2, 5: 3, 7: 4, 9: 5, 11: 6 };

/** x: the middle of where a finger goes. tight: a white key between two black ones, narrow farther in. */
export interface Key {
  midi: number;
  x: number;
  black: boolean;
  tight: boolean;
}
export const KEY = new Map<number, Key>();
for (let midi = LOWEST; midi < LOWEST + KEYS; midi++) {
  const o = Math.floor((midi - 12) / 12);
  const n = (midi - 12) % 12;
  const black = n in SHARP;
  KEY.set(midi, {
    midi,
    black,
    x: C + o * 7 * PITCH + (black ? SHARP[n] : (WHITE[n] + 0.5) * PITCH),
    tight: n === 2 || n === 7 || n === 9,
  });
}
const whites = [...KEY.values()].filter(k => !k.black);
const blacks = [...KEY.values()].filter(k => k.black);
/** The white key a place belongs to. */
export const whiteAt = (x: number) => whites[Math.floor(x / PITCH + 26)] as Key | undefined;
export const blackNear = (x: number) => blacks.reduce((a, b) => (Math.abs(b.x - x) < Math.abs(a.x - x) ? b : a));
/** Whether a finger at this place would be over a black key. */
export const keyAt = (x: number, y: number) => y > NOTCH - 0.004 && Math.abs(blackNear(x).x - x) < 0.0105;
