// Cleaning the aquariums: algae on the front glass of both, and new water for the large one. What is kept of it is a few numbers, so that somebody else can go on where the last visitor stopped.
// Which parts of the glass are wiped is kept in coarse squares, twelve of them in one number. The page wipes much finer and only tells about squares that are clean.
import { LEFT, TANKS } from './housework.ts';

/** Its numbers: the algae on both, how cloudy the water of the large one is, how far its water was let out, and then the wiped squares. */
export const CLOUDY = TANKS.length,
  LOW = CLOUDY + 1,
  FIRST = LOW + 1;
const PACK = 12;
const ALL = 1 << PACK; // squares in one number, which has to survive being rounded to four digits
/** The squares on each front glass, across and down. */
export const SQUARES = [
    [12, 4],
    [6, 2],
  ],
  packs = SQUARES.map(([x, y]) => Math.ceil((x * y) / PACK));
const start = (tank: number) => FIRST + packs.slice(0, tank).reduce((a, b) => a + b, 0);
/** How much of the whole job each part is. */
const PARTS = [0.35, 0.15, 0.5];
const DRAIN = 0.4;

/** The wiped squares of a tank, row by row from the upper left. */
export const squares = (own: number[], tank: number) =>
  Array.from(
    { length: SQUARES[tank][0] * SQUARES[tank][1] },
    (_, i) => !!((Math.round((own[start(tank) + Math.floor(i / PACK)] ?? 0) * ALL) >> (i % PACK)) & 1),
  );
/** The same as numbers to send. */
export const packed = (wiped: boolean[], tank: number) =>
  Array.from({ length: packs[tank] }, (_, k): [number, number] => [
    start(tank) + k,
    wiped.slice(k * PACK, (k + 1) * PACK).reduce((sum, w, i) => sum + (w ? 1 << i : 0), 0) / ALL,
  ]);

/** How far the whole job is. What nobody has looked after for longer counts for more, as with every chore. */
export function share(own: number[]) {
  const wiped = (t: number) => {
    const all = squares(own, t);
    return all.filter(Boolean).length / all.length;
  };
  const left = (i: number) => (own[i] > LEFT ? own[i] : 0);
  return (
    1 -
    TANKS.reduce((sum, _, t) => sum + PARTS[t] * left(t) * (1 - wiped(t)), 0) -
    PARTS[CLOUDY] * left(CLOUDY) * (1 - DRAIN * own[LOW])
  );
}
/** What to tell the service when some of the numbers change: how much was done, and all that changed. With the last part everything is done, and all numbers go to 0. */
export function step(state: number[], set: [number, number][]): { add: number; set: [number, number][] } {
  const own = state.slice(2);
  for (const [i, v] of set) own[i] = v;
  for (let t = 0; t < TANKS.length; t++) if (own[t] <= LEFT) set = [...set, ...packed([], t)];
  if ([...TANKS, 0].every((_, i) => own[i] <= LEFT)) return { add: 1 - state[0], set: own.map((_, i) => [i, 0]) };
  return { add: Math.min(0.99 - state[0], Math.max(0, share(own) - state[0])), set };
}
