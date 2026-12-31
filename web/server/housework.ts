// The small chores indoors: houseplants, fish, dishes, laundry, glass, beds, and counters. What each of them needs is counted in a few numbers of its own, from 0, looked after, to 1, neglected.
// They grow back slowly, so that after some days there is something to do again, and never more than the house starts with. All numbers of these chores are here.
import type { Info } from './chores.ts';

/** Days until each is on the list again. */
const DAYS = {
  plants: 2.5,
  fish: 2,
  dishes: 2,
  laundry: 3,
  boiler: 30,
  windows: 8,
  mirrors: 5,
  beds: 3,
  counters: 2,
  aquarium: 7,
};
/** Below this a thing still counts as looked after, although a little time has gone by. */
export const LEFT = 0.25;
/** How many houseplants there are (`tend` in house/layout), and how many of them one can of water is enough for. */
export const PLANTS = 8,
  CANFUL = 5;
/** The chore is done after any so many of them (owner). The others are fresh again then, too. */
const WATERED = 5;
/** The aquariums, in the order of their numbers. */
export const TANKS = ['foyer-aquarium', 'bedroom-a-aquarium'];

/** The dishes, in the order of their numbers. */
export const DISHES = [
  'kitchen-plate-1',
  'kitchen-plate-2',
  'kitchen-bowl',
  'kitchen-tumbler-1',
  'kitchen-tumbler-2',
  'kitchen-pan',
];
/** Clean ones from the cupboards. They are on the list only after a visitor used them. */
export const SPARE = [
  ...[1, 2, 3, 4, 5, 6].map(n => `cupboard-glass-${n}`),
  ...[1, 2, 3].map(n => `cupboard-bowl-${n}`),
  'cupboard-pan',
];
/** How much of the chore one of them undoes. After four of them it is on the list again. */
export const SOILS = 0.15;
/** Seconds the dishwasher runs, and until clean dishes find their way back into the cupboards by themselves. */
export const WASH = 60,
  UNLOAD = 240;

/** Seconds the washer and the dryer run. */
export const CYCLE = 75;

/** The rooms with windows that can be cleaned, and the mirrors, in the order of their numbers. Closet doors with mirrors stay clean. */
export const WINDOWS = [
  'dining',
  'nook',
  'living',
  'family-room',
  'office',
  'primary-bedroom',
  'bedroom-a',
  'bedroom-b',
];
export const MIRRORS = [
  'foyer-mirror',
  'half-bath-mirror',
  'hall-bath-mirror-cabinet',
  'primary-dresser-mirror',
  'primary-bath-mirror-cabinet',
  'bedroom-a-dresser-mirror',
  'bedroom-b-dresser-mirror',
];
/** The beds, by the beginning of the names of their seats, and the kitchen counters: left of the sink, right of it, and beside the range. */
export const BEDS = ['primary-mattress', 'bedroom-a-bed', 'bedroom-b-bed'],
  COUNTERS = 3;

/** What the laundry needs next, by how far it is, see laundry.ts. */
const LAUNDRY = [
  '',
  'Start the washer',
  'Laundry: the washer is running',
  'Move the laundry to the dryer',
  'Start the dryer',
  'Laundry: the dryer is running',
  'Fold the laundry',
];
const each = (n: number) => Array<number>(n).fill(1);
export const HOUSEWORK: Info[] = [
  {
    id: 'plants',
    name: 'Water the houseplants',
    short: 'Water the plants',
    group: 'Fish and plants',
    place: 'nook',
    needs: { relaxed: 0.12, hydrated: -0.02 },
    enough: WATERED,
    keep: { days: DAYS.plants, most: each(PLANTS) },
  },
  {
    id: 'fish',
    name: 'Feed the fish',
    group: 'Fish and plants',
    place: 'foyer',
    needs: { relaxed: 0.1 },
    keep: { days: DAYS.fish, most: each(TANKS.length) },
  },
  {
    id: 'aquarium',
    name: 'Clean the aquariums',
    group: 'Fish and plants',
    place: 'foyer',
    needs: { relaxed: 0.14, clean: -0.03, rested: -0.03 },
    keep: { days: DAYS.aquarium, most: each(TANKS.length + 1), spare: 6, clean: true },
  }, // its numbers: aquarium.ts
  {
    id: 'dishes',
    name: 'Do the dishes',
    group: 'Kitchen',
    place: 'kitchen',
    needs: { relaxed: 0.05 },
    keep: { days: DAYS.dishes, most: each(DISHES.length), spare: SPARE.length },
  },
  {
    id: 'laundry',
    name: 'Do the laundry',
    step: s => {
      const now = s[1] === 1 ? LAUNDRY[Math.round((1 - s[2]) * 7)] : '';
      return now ? [now] : null;
    },
    group: 'Rooms',
    place: 'laundry',
    needs: { relaxed: 0.08 },
    keep: { days: DAYS.laundry, most: [1] },
  },
  {
    id: 'counters',
    name: 'Wipe the counters',
    group: 'Kitchen',
    place: 'kitchen',
    needs: { relaxed: 0.04 },
    keep: { days: DAYS.counters, most: each(COUNTERS), clean: true },
  },
  {
    id: 'beds',
    name: 'Make the beds',
    group: 'Rooms',
    place: 'primary-bedroom',
    needs: { relaxed: 0.06 },
    keep: { days: DAYS.beds, most: each(BEDS.length), clean: true },
  },
  {
    id: 'windows',
    name: 'Clean the windows',
    group: 'Rooms',
    place: 'living',
    needs: { relaxed: 0.08, rested: -0.04 },
    keep: { days: DAYS.windows, most: each(WINDOWS.length), clean: true },
  },
  {
    id: 'mirrors',
    name: 'Clean the mirrors',
    group: 'Rooms',
    place: 'hall-bath',
    needs: { relaxed: 0.06 },
    keep: { days: DAYS.mirrors, most: each(MIRRORS.length), clean: true },
  },
  {
    id: 'boiler',
    name: 'Service the boiler',
    step: s => (s[1] === 1 ? ['Finish servicing the boiler', 'Finish the boiler'] : null),
    group: 'Rooms',
    place: 'basement',
    needs: { clean: -0.22, rested: -0.06 },
    keep: { days: DAYS.boiler, most: [1], home: true },
  }, // one number for how far it is, see boiler.ts
];
