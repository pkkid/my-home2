// How a swing swings: a real pendulum, as long as its chains, and a rider who gives it a small push all the time. A push along the way it goes makes it higher, one against it takes
// some away. So nothing here has to judge whether W and S come in time. Without three.js, so that tools/swing.test.mjs can check the rules.
const G = 9.81;
const STEP = 1 / 120;
/** Of a rider's push, in radians per second squared, and how fast a swing calms down with somebody on it and without. */
export const PUSH = 0.27,
  DRAG = 0.085,
  EMPTY = 0.4;
/** How high it can be pumped, in degrees: at a visitor's own wish, and with reduced motion. */
export const HIGH = 50,
  GENTLE = 15;

export interface Swings {
  /** In radians, and radians per second. */
  angle: number;
  speed: number;
}
/** How far it would go from here with nobody pushing, in radians. */
export const reach = (s: Swings, long: number) =>
  Math.acos(Math.max(-1, 1 - ((s.speed * s.speed * long) / (2 * G) + 1 - Math.cos(s.angle))));

/** push: from -1 to 1, along the way that the angle grows. most: the highest it can be pumped, in radians. */
export function swing(s: Swings, dt: number, long: number, push: number, drag: number, most: number) {
  for (let left = Math.min(dt, 0.25); left > 1e-6; left -= STEP) {
    const h = Math.min(left, STEP);
    const high = reach(s, long);
    const t = Math.min(1, Math.max(0, (high / most - 0.86) / 0.14));
    const helps = push * s.speed >= 0;
    const k = helps ? 1 - t * t * (3 - 2 * t) : 1; // near the top, pushing helps less and less
    s.speed +=
      ((-G / long) * Math.sin(s.angle) + push * PUSH * k - s.speed * (drag + (high > most * 1.02 ? 0.6 : 0))) * h;
    s.angle += s.speed * h;
  }
}

/** A board that hangs from two pairs of chains which lean apart, like the glider. up: how far apart the chains are at the top, from the middle. low: the same at the bottom. deep: how far below that is. */
export interface Rack {
  up: number;
  low: number;
  deep: number;
}
/** Where such a board is when the chains stand at `angle` on average. chains: the angle of the one ahead (positive side) and the other. tilt, side, high: how the board turned and moved. */
export function rack({ up, low, deep }: Rack, angle: number) {
  const end = (s: number, a: number) => {
    const w = s * (low - up);
    const c = Math.cos(a);
    const n = Math.sin(a);
    return [s * up + w * c + deep * n, w * n - deep * c];
  }; // along, and up. A positive angle goes to the positive side
  const miss = (d: number) => {
    const p = end(1, angle + d);
    const q = end(-1, angle - d);
    return Math.hypot(p[0] - q[0], p[1] - q[1]) - 2 * low;
  };
  let d = 0;
  for (let i = 0; i < 12; i++) {
    const m = miss(d);
    if (Math.abs(m) < 1e-7) break;
    d -= (m * 1e-4) / (miss(d + 1e-4) - m);
  }
  const p = end(1, angle + d);
  const q = end(-1, angle - d);
  return {
    chains: [angle + d, angle - d],
    tilt: Math.atan2(p[1] - q[1], p[0] - q[0]),
    side: (p[0] + q[0]) / 2,
    high: (p[1] + q[1]) / 2 + deep,
  };
}
