// The cut grass that everybody sees, and how it grows back. The service keeps it here, and the page takes its numbers for growing from here too. How strips are kept: strips.ts.
import { ends, left as rest, steps, Strips, type Kind, type Mown } from './strips.ts';
export type { Mown };

// ------------------------------------------------ how grass grows. All of it is here.
/** Days until mown grass is as long as it ever gets. The owner wants an overgrown yard after two weeks. */
export const DAYS = 14;
/** Mown grass counts as mown until this share of those days is over: five days. */
export const COUNTS = 5 / DAYS;
/** Just mown and overgrown, in meters. */
export const LOW = 0.03,
  HIGH = 0.2;
/** Grass grows a little quicker at first. */
export const EARLY = 0.1;
/** How high grass stands, from how short it still is (see `left`). 7 cm after three days, 9 after five, 12 after a week. grass.ts does the same on the graphics card. */
export const tall = (left: number) => {
  const t = 1 - left;
  return LOW + (HIGH - LOW) * t * (1 + EARLY - EARLY * t);
};

export const BOUNDS = [-55, -25, 65, 45],
  MOST = 16_000; // where a mower can be at all, in meters of the house, and how many points are kept
export const GRASS: Kind = { days: DAYS, counts: COUNTS, half: 0.55, bounds: BOUNDS, most: MOST, jump: 2, cell: 0.1 };

/** Steps of real time until mown grass is long again. */
export const GROWN = steps(GRASS);
/** How short grass still is so many steps after it was mown: 1 just mown, 0 long. */
export const left = (age: number) => rest(GRASS, age);
/** Where the blades cut: the left and the right end of the line. */
export const line = (x: number, y: number, heading: number) => ends(GRASS.half, x, y, heading);

/** The job has two parts that can be finished: all of the grass is mown, and the mower is back in the shed. New grass to finish means that it is out again. */
export const MOWN = 1,
  PARKED = 2;
export class Lawn extends Strips {
  constructor() {
    super(GRASS);
  }
  override finish(part: number) {
    if (part === MOWN) {
      const again = this.finished(MOWN);
      if (!super.finish(part)) return false;
      if (!again) this.undo(PARKED);
      return true;
    }
    return part === PARKED && this.finished(MOWN) && !this.finished(PARKED) && super.finish(part, true);
  }
}
