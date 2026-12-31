// The small chores that keep a house going: lint in the dryer, the grill, leaves on the porch, the drinks fridge, a bulb that burned out, and a door that squeaks.
// How often each comes back and what its numbers mean is all here. How they look and work is in web/src/upkeep.
import type { Info } from './chores.ts';

/** Days until each is on the list again. They differ, so that they do not all come due together. */
const DAYS = { lint: 9, grill: 12, porch: 7, sodas: 8, bulb: 25, hinge: 30 };
const each = (n: number) => Array<number>(n).fill(1);

/** The lamps whose bulb can burn out: those that stand on a floor or a table, where everybody can reach them. */
export const BULBS = [
  'living-floor-lamp',
  'living-lamp-left',
  'living-lamp-right',
  'family-floor-lamp',
  'office-lamp-monitor',
  'bedroom-b-desk-lamp',
  'primary-lamp-bath-side',
  'primary-lamp-window-side',
];
/** The doors whose hinges can squeak. */
export const HINGES = [
  'foyer-garage-door',
  'under-stairs-door',
  'half-bath-door',
  'hall-bath-door',
  'primary-door',
  'primary-bath-door',
  'office-door',
  'bedroom-a-door',
  'bedroom-b-door',
];
/** Where the leaves lie on the porch, x and y. The broom sends them over the front edge. */
export const HEAPS = [
  [-1.15, -1.4],
  [-0.4, -0.85],
  [-0.3, -1.6],
  [0.45, -1.4],
  [1.1, -1.7],
];
/** So many cans are missing when the drinks fridge is as empty as it gets. The front ones stay, so that there is always something to drink. */
export const CANS = 10;

export const UPKEEP: Info[] = [
  {
    id: 'porch',
    name: 'Sweep the front porch',
    short: 'Sweep the porch',
    group: 'Yard',
    place: 'front',
    needs: { relaxed: 0.06, clean: -0.05, rested: -0.04, hydrated: -0.03 },
    keep: { days: DAYS.porch, most: each(HEAPS.length), later: true },
  },
  {
    id: 'grill',
    name: 'Clean the grill',
    group: 'Yard',
    place: 'deck',
    needs: { clean: -0.12, rested: -0.03, relaxed: 0.05 },
    keep: { days: DAYS.grill, later: true },
  },
  {
    id: 'sodas',
    name: 'Fill up the drinks fridge',
    short: 'Fill the drinks fridge',
    group: 'Kitchen',
    place: 'kitchen',
    needs: { relaxed: 0.05, rested: -0.02 },
    keep: { days: DAYS.sodas, most: [CANS], later: true },
  },
  {
    id: 'lint',
    name: 'Clean the lint screen of the dryer',
    short: 'Lint in the dryer',
    group: 'Rooms',
    place: 'laundry',
    needs: { relaxed: 0.04, clean: -0.02 },
    keep: { days: DAYS.lint, later: true },
  },
  {
    id: 'bulb',
    name: 'Change a light bulb',
    group: 'Rooms',
    place: 'house',
    needs: { relaxed: 0.07, rested: -0.02 },
    keep: { days: DAYS.bulb, picks: [BULBS.length], later: true },
  },
  {
    id: 'hinge',
    name: 'Oil the squeaky door',
    group: 'Rooms',
    place: 'house',
    needs: { relaxed: 0.1, clean: -0.03 },
    keep: { days: DAYS.hinge, picks: [HINGES.length], later: true },
  },
];
