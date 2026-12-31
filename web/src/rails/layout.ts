// Where everything lies on the board of the train game, in meters from its middle: x to the right, y to the front. The painter, the wooden cars, and the pointer all use it.
import { CITIES, project, ROUTES } from '../../server/rails-map.ts';

export const BOARD: [number, number] = [1.06, 0.68],
  MAP = 0.915,
  CAR: [number, number] = [0.0292, 0.0092],
  GAP = 0.0056,
  DOT = 0.0072; // MAP: how wide the map is from the first city to the last one. GAP: how far the two lines of a double one lie from their middle
const LEFT = -0.472;
const TOP = -0.268;
export const place = ([x, y]: readonly [number, number]): [number, number] => [LEFT + x * MAP, TOP + y * MAP];
export const spot = (lat: number, lon: number) => place(project(lat, lon));
export const TOWNS = CITIES.map(([, x, y]) => place([x, y]));
/** One car's length of a route: its middle, and how it is turned. */
export interface Slot {
  x: number;
  y: number;
  turn: number;
}

export const SLOTS: readonly (readonly Slot[])[] = ROUTES.map(([a, b, long, , pair]) => {
  const [x, y] = TOWNS[a];
  const [u, v] = TOWNS[b];
  const d = Math.hypot(u - x, v - y);
  const dx = (u - x) / d;
  const dy = (v - y) / d;
  const off = pair ? (pair * 2 - 3) * GAP : 0;
  const free = d - 2 * DOT;
  const step = Math.min(free / long, CAR[0] + 0.0075);
  const from = d / 2 - (step * (long - 1)) / 2;
  return Array.from({ length: long }, (_, k) => ({
    x: x + dx * (from + k * step) - dy * off,
    y: y + dy * (from + k * step) + dx * off,
    turn: Math.atan2(dy, dx),
  }));
});
/** How long a car may be here, because some towns are close to each other. */
export const LONG = ROUTES.map(([a, b, long]) =>
  Math.min(CAR[0], (Math.hypot(TOWNS[a][0] - TOWNS[b][0], TOWNS[a][1] - TOWNS[b][1]) - 2 * DOT) / long - 0.0015),
);
/** The route below a point, or -1. */
export function routeAt(x: number, y: number, most = 0.011) {
  let best = most;
  let at = -1;
  SLOTS.forEach((all, i) => {
    for (const s of all) {
      const dx = x - s.x;
      const dy = y - s.y;
      const c = Math.cos(s.turn);
      const n = Math.sin(s.turn);
      const along = Math.max(0, Math.abs(dx * c + dy * n) - LONG[i] / 2);
      const side = Math.abs(dy * c - dx * n);
      const d = Math.hypot(along, side);
      if (d < best) {
        best = d;
        at = i;
      }
    }
  });
  return at;
}
export const middle = (route: number): [number, number] => {
  const s = SLOTS[route];
  const a = s[0];
  const b = s[s.length - 1];
  return [(a.x + b.x) / 2, (a.y + b.y) / 2];
};
