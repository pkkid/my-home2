// Dust on the floors and pollen on the driveway and the deck: how fast they come back, where they are, and the chores that clear them. The service keeps both as strips, see strips.ts.
import type { Info } from './chores.ts';
import { Strips, type Kind } from './strips.ts';

// ------------------------------------------------ the numbers. All of them are here.
/** Days until a vacuumed floor is as dusty as it ever gets, and until the driveway and the deck are. They count as clean until COUNTS of that is back, so these chores are due again after a bit more than two days. */
const DUSTY_AFTER = 3;
const POLLEN_AFTER = 3.5;
const COUNTS = 0.72;
/** Half the width that the vacuum and the fan of water clear, in meters. */
export const HEAD = 0.13,
  FAN = 0.23;
/** So much of what can be reached counts as all of it, so that nobody has to hunt for the last speck. */
export const ENOUGH = 0.88;

/** The map of the floors: rooms of both levels side by side. Everything higher than UPSTAIRS (meters) is moved to the left by ASIDE, where nothing else is. */
export const UPSTAIRS = 2,
  ASIDE = -8.5;
export const flat = (x: number, y: number, z: number) => [z > UPSTAIRS ? x + ASIDE : x, y];

/** A place that is cleaned as one chore. zone: the room, '' outdoors. box: x and y from, x and y to, in the house. floor: its height. plan: only this part of the box. */
export interface Area {
  id: string;
  zone: string;
  job: Job;
  label: number;
  floor: number;
  box: number[];
  plan?: number[][];
}
export type Job = 'floors' | 'drive' | 'deck';
export const AREAS: Area[] = [
  { id: 'vacuum-living', zone: 'living', job: 'floors', label: 1, floor: 0.812, box: [-5.41, 6.294, 0.11, 11.084] },
  { id: 'vacuum-craft', zone: 'family-room', job: 'floors', label: 2, floor: 0, box: [0.224, 6.294, 4.925, 10.383] },
  { id: 'vacuum-dining', zone: 'dining', job: 'floors', label: 3, floor: 0, box: [1.841, 0.08, 6.591, 3.306] },
  {
    id: 'vacuum-bedroom',
    zone: 'primary-bedroom',
    job: 'floors',
    label: 4,
    floor: 2.639,
    box: [2.311, -0.5, 6.591, 4.466],
    plan: [
      [2.959, -0.5],
      [6.591, -0.5],
      [6.591, 4.466],
      [2.311, 4.466],
      [2.311, 3.41],
      [2.959, 3.41],
    ],
  },
  {
    id: 'wash-driveway',
    zone: '',
    job: 'drive',
    label: 1,
    floor: -0.5,
    box: [-10.1, -16.31, -2.2, -0.08],
    plan: [
      [-8.1, -0.085],
      [-7.75, -6],
      [-8.3, -10],
      [-9, -14],
      [-10, -16.3],
      [-2.807, -16.3],
      [-2.267, -0.085],
    ],
  },
  {
    id: 'wash-deck',
    zone: '',
    job: 'deck',
    label: 1,
    floor: 0,
    box: [1.23, 7.25, 10.465, 14.9],
    plan: [
      [1.23, 10.56],
      [6.756, 10.56],
      [6.756, 7.25],
      [10.465, 7.25],
      [10.465, 10.65],
      [8.75, 10.65],
      [8, 12.2],
      [8, 14.9],
      [1.23, 14.9],
    ],
  },
];
/** Whether a spot is within an outline. */
export const inside = (p: number[][], x: number, y: number) => {
  let on = false;
  for (let i = 0, j = p.length - 1; i < p.length; j = i++) {
    const [a, b] = p[i];
    const [c, d] = p[j];
    if (b > y !== d > y && x < ((c - a) * (y - b)) / (d - b) + a) on = !on;
  }
  return on;
};
/** How high the driveway is, from the garage to the street: y and height. */
export const SLOPE = [
  [-0.1, -0.19],
  [-6, -0.44],
  [-16.3, -0.84],
];
/** How high the deck is. Its part beside the nook lies a little lower. */
export const deckTop = (x: number) => (x > 5.9 ? -0.035 : 0);

export const KINDS: Record<Job, Kind> = {
  floors: {
    days: DUSTY_AFTER,
    counts: COUNTS,
    half: HEAD,
    bounds: [-6.4, -0.8, 6.8, 11.3],
    most: 5000,
    jump: 0.7,
    cell: 0.05,
  },
  drive: {
    days: POLLEN_AFTER,
    counts: COUNTS,
    half: FAN,
    bounds: [-10.6, -16.8, -1.8, 0.2],
    most: 3000,
    jump: 1.2,
    cell: 0.1,
  },
  deck: {
    days: POLLEN_AFTER,
    counts: COUNTS,
    half: FAN,
    bounds: [0.9, 6.9, 10.8, 15.3],
    most: 2000,
    jump: 1.2,
    cell: 0.1,
  },
};
export const JOBS = Object.keys(KINDS) as Job[];
export const isJob = (n: unknown): n is Job => typeof n === 'string' && Object.hasOwn(KINDS, n);
/** What the service keeps of them, by the names of their parts in the condition of the house. */
export const strips = () => Object.fromEntries(JOBS.map(j => [j, new Strips(KINDS[j])])) as Record<Job, Strips>;

/** For the list of chores. How far they are is measured by the page, as for the lawn. */
export const FLOOR_CHORES: Info[] = [
  {
    id: 'vacuum-living',
    name: 'Vacuum the living room',
    short: 'Vacuum living room',
    group: 'Rooms',
    place: 'living',
    needs: { rested: -0.08, clean: -0.06, hydrated: -0.05, relaxed: 0.05 },
  },
  {
    id: 'vacuum-craft',
    name: 'Vacuum the craft room',
    short: 'Vacuum craft room',
    group: 'Rooms',
    place: 'family-room',
    needs: { rested: -0.05, clean: -0.05, hydrated: -0.03, relaxed: 0.03 },
  },
  {
    id: 'vacuum-dining',
    name: 'Vacuum the dining room',
    short: 'Vacuum dining room',
    group: 'Rooms',
    place: 'dining',
    needs: { rested: -0.04, clean: -0.04, hydrated: -0.03, relaxed: 0.03 },
  },
  {
    id: 'vacuum-bedroom',
    name: 'Vacuum the primary bedroom',
    short: 'Vacuum bedroom',
    group: 'Rooms',
    place: 'primary-bedroom',
    needs: { rested: -0.05, clean: -0.05, hydrated: -0.03, relaxed: 0.03 },
  },
];
export const WASH_CHORES: Info[] = [
  {
    id: 'wash-driveway',
    name: 'Wash the driveway',
    group: 'Yard',
    place: 'yard',
    needs: { rested: -0.2, clean: -0.25, hydrated: -0.2, relaxed: 0.1 },
  },
  {
    id: 'wash-deck',
    name: 'Wash the deck',
    group: 'Yard',
    place: 'deck',
    needs: { rested: -0.12, clean: -0.18, hydrated: -0.12, relaxed: 0.08 },
  },
];
