// The chores outdoors that are more than mowing and washing: a leak in the roof, full gutters, a ball in another yard, the raised beds, the garbage bin, and the small propane tanks.
// How often each comes back and what its numbers mean is all here. How they look and work is in web/src/yard.
import type { Info, State } from './chores.ts';
import { LEFT } from './housework.ts';

/** Days until each is on the list again. */
const DAYS = { leak: 42, gutters: 21, ball: 10, garden: 3, trash: 6, propane: 24, smores: 5 };
const each = (n: number) => Array<number>(n).fill(1);

/** Where water can drip from the ceiling: rooms right under a roof one can walk on. x, y, and floor of the bucket, where nothing else stands. */
export const LEAKS = [
  { room: 'living', at: [-4.25, 9.35, 0.812] },
  { room: 'office', at: [1.6, 1.55, 2.639] },
  { room: 'primary-bedroom', at: [3.88, 0.3, 2.639] },
  { room: 'bedroom-a', at: [-2.9, 4.2, 2.639] },
  { room: 'bedroom-b', at: [-2.35, 1.4, 2.639] },
  { room: 'family-room', at: [2.05, 8.6, 0] },
  { room: 'garage', at: [-6.75, 4.6, -0.18] },
];
/** Where the can of roof tar may stand: beside the shelf in the shed or on the workbench in the garage. x, y, about how high, and its turn. */
export const TAR = [
  [-12.6, 15.78, -0.3, 200],
  [-2.2, 3.5, 0.77, 80],
];

/** The two gutters that fill up. from, to: along x. y, z: the eave. out: 1 toward the backyard. */
export const GUTTERS = [
    { eave: 'garage-front', from: -8.22, to: -5.82 },
    { eave: 'nook-back', from: 7.06, to: 9.5 },
  ],
  PARTS = 4;

/** Where the ball or the frisbee ended up: on the short grass of the front yards next door and across the street, in plain sight from the street. x and y. After those come the front slopes of the roofs next door, where only the frisbee stays.
 *  Left and right are as seen from the street. */
export const LOST = [
    ...[
      [-22.4, -8.2],
      [-25.4, -12.2],
      [-20.8, -12.6],
    ].map(at => ({ at, where: 'next door on the left', short: 'on the left' })),
    ...[
      [28.2, -8.8],
      [32.4, -12.0],
      [37.0, -9.4],
    ].map(at => ({ at, where: 'next door on the right', short: 'on the right' })),
    ...[
      [-10.6, -25.2],
      [13.4, -26.4],
      [0.9, -26.2],
    ].map(at => ({ at, where: 'across the street', short: 'across the street' })),
    ...[
      [-22.4, -0.6],
      [-27.2, -0.9],
    ].map(at => ({ at, where: "on a neighbor's roof", short: "on a neighbor's roof" })),
    { at: [34.0, -1.5], where: "on a neighbor's roof", short: "on a neighbor's roof" },
  ],
  GROUND = 9,
  TOYS = ['ball', 'frisbee'],
  FRISBEE = 1;
/** Where it is this time. toy and lot: the two numbers of the chore. */
export const lost = (toy: number, lot: number) => LOST[toy === FRISBEE ? lot : lot % GROUND];

/** The raised beds, in the order of their numbers: x and y from, x and y to. */
export const BEDS = [
  [-1.25, 12.8, -0.25, 14.45],
  [-3.05, 12.8, -2.05, 14.45],
  [-4.72, 12.8, -3.72, 14.45],
];
/** The numbers of the garden: water for each bed, then the weeds, then what is ripe in each bed, and last the basket that has to go to the kitchen. */
export const WEEDS = [
    [-1.12, 13.0],
    [-0.4, 14.2],
    [-2.2, 13.05],
    [-2.92, 14.25],
    [-4.58, 13.1],
    [-3.86, 14.12],
  ],
  WATER = 0,
  WEED = BEDS.length,
  RIPE = WEED + WEEDS.length,
  BRING = RIPE + BEDS.length;

/** Where the garbage bin stands, x, y, and turn, and where it goes on the day of the garbage truck. SOON: seconds until the truck sets off, which then needs about 16 to get here. */
export const BIN = [-7.2, 8.3, 90],
  CURB = [-1.55, -15.55, 0],
  SOON = 8;

/** Where the small propane tanks stand, x and y: beside the grill, and in the box beside the fire pit. In the store two full ones stand beside the large white tank, and a third place is free. */
export const TANKS = { grill: [9.99, 10.535], pit: [4.95, 13.18] },
  STORE = [
    [-6.12, 10.78],
    [-6.06, 11.13],
    [-6.47, 10.9],
  ];
/** The steps of changing a tank: the box is off (only the fire pit has one), valve shut, hose off, new tank in, hose on, valve open, box back on. The first number of the chore is how much of that is left. The second is where the empty one is: 1 still away, 0.5 in the free place of the store, 0 in the
 *  place of the one that was taken. The third is which one ran out by being used: 0 for the lot, 0.5 for the grill, 1 for the fire pit. */
export const UNBOXED = 1,
  SHUT = 2,
  LOOSE = 3,
  SWAPPED = 4,
  TIGHT = 5,
  OPEN = 6,
  BOXED = 7;
/** Minutes a tank burns in the fire pit, and burgers it is enough for. */
export const BURNS = 45,
  BURGERS = 12;
export const PIT = 1,
  tankOf = (s: State) => (s[4] > 0.75 ? PIT : s[4] > 0.25 ? 0 : s[5]);
export const tankStep = (s: State) => {
  const k = s[1] === 0 ? 0 : Math.round((1 - s[2]) * BOXED);
  return tankOf(s) === PIT ? k : k === 0 ? UNBOXED : k === OPEN ? BOXED : k;
};
function tanks(s: State): [string, string?] {
  const k = tankStep(s);
  const it = tankOf(s) === PIT ? 'fire pit' : 'grill';
  return k < LOOSE
    ? [`Change the propane tank of the ${it}`, `Propane: the ${it}`]
    : k < SWAPPED
      ? [`Bring a full propane tank to the ${it}`, `Full tank to the ${it}`]
      : k < BOXED
        ? [`Connect the new tank of the ${it}`, `Connect the ${it}`]
        : ['Take the empty propane tank back', 'Take the empty tank back'];
}

/** What the vegetable beds need next. */
function tending(s: State): [string] | null {
  if (s[1] !== 1) return null;
  const needs = (from: number, to: number) => s.slice(2 + from, 2 + to).some(v => v > LEFT);
  return needs(WATER, WEED)
    ? ['Water the vegetable beds']
    : needs(WEED, RIPE)
      ? ['Weed the vegetable beds']
      : needs(RIPE, BRING)
        ? ['Pick the ripe vegetables']
        : ['Take the basket to the kitchen'];
}

export const YARDWORK: Info[] = [
  {
    id: 'leak',
    name: 'Fix the leaky roof',
    group: 'Yard',
    place: 'yard',
    needs: { clean: -0.15, rested: -0.1, hydrated: -0.08, relaxed: 0.1 },
    keep: { days: DAYS.leak, picks: [LEAKS.length, TAR.length] },
  },
  {
    id: 'gutters',
    name: 'Clean the gutters',
    group: 'Yard',
    place: 'yard',
    needs: { clean: -0.2, rested: -0.12, hydrated: -0.08, relaxed: 0.06 },
    keep: { days: DAYS.gutters, most: each(GUTTERS.length * PARTS) },
  },
  {
    id: 'ball',
    name: 'Bring a lost toy home',
    short: 'Lost toy',
    step: s => {
      const p = lost(s[2], s[3]);
      const toy = TOYS[s[2]];
      return [`Get the ${toy} back: it is ${p.where}`, `${toy[0].toUpperCase()}${toy.slice(1)}: ${p.short}`];
    },
    group: 'Yard',
    place: 'yard',
    needs: { relaxed: 0.12, rested: -0.03 },
    keep: { days: DAYS.ball, picks: [TOYS.length, LOST.length] },
  },
  {
    id: 'garden',
    name: 'Look after the vegetable beds',
    short: 'Vegetable beds',
    step: tending,
    group: 'Yard',
    place: 'yard',
    needs: { relaxed: 0.12, clean: -0.1, rested: -0.05, hydrated: -0.04 },
    keep: { days: DAYS.garden, most: each(BRING + 1) },
  },
  {
    id: 'trash',
    name: 'Take the garbage to the curb',
    short: 'Garbage to the curb',
    step: s => (s[1] === 1 && s[2] <= LEFT ? ['Bring the empty garbage can back', 'Bring the empty can back'] : null),
    group: 'Yard',
    place: 'yard',
    needs: { clean: -0.08, rested: -0.04, relaxed: 0.05 },
    keep: { days: DAYS.trash, most: [1] },
  },
  {
    id: 'propane',
    name: 'Change a propane tank',
    step: tanks,
    group: 'Yard',
    place: 'deck',
    needs: { rested: -0.08, clean: -0.05, relaxed: 0.06, hydrated: -0.03 },
    keep: { days: DAYS.propane, most: [1, 1], spare: 1, picks: [2], home: true, later: true },
  },
  // Its numbers are the four seats at the fire pit: 1 with their cushions on. That one has to bring them first is for visitors to find out.
  {
    id: 'smores',
    name: "Make s'mores at the fire pit",
    short: "Make s'mores",
    group: 'Yard',
    place: 'deck',
    needs: { relaxed: 0.12, rested: -0.02 },
    keep: { days: DAYS.smores, spare: 4, tidy: true },
  },
];
