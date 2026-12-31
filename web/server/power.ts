// The electric panel in the basement: a breaker for every room, and the big one that resets the house. The breakers belong to the house like its doors, so everybody sees the same.
// They are kept between visits. Once in a long while one of them trips by itself, and somebody has to go down and reset it. The pages run the same thing by themselves without the service.
import { STEP, type Chore } from './condition.ts';

/** rooms: ids of house.json whose power hangs on this breaker. box: where nobody may be when it trips, in centimeters: x from and to, z from and to, and the height of the floor. */
export interface Circuit {
  name: string;
  rooms: string[];
  box: [number, number, number, number, number] | null;
}
/** In the order of the breakers, 1 at the top left, 2 at the top right. The list on the door of the panel says the same (materials/label-basement/make.py). */
export const CIRCUITS: Circuit[] = [
  { name: 'Kitchen', rooms: ['kitchen', 'pantry'], box: [184, 659, -618, -342, 0] },
  {
    name: 'Main bedroom',
    rooms: ['primary-bedroom', 'closet-primary-front', 'closet-primary-back'],
    box: [224, 659, -447, 50, 264],
  },
  { name: 'Dining room', rooms: ['dining'], box: [184, 659, -331, -8, 0] },
  { name: 'Main bath', rooms: ['primary-bath', 'shower'], box: [527, 659, -710, -458, 264] },
  { name: 'Nook', rooms: ['nook'], box: [676, 924, -705, -342, 0] },
  { name: 'Office', rooms: ['office', 'closet-office'], box: [-116, 284, -331, 50, 264] },
  { name: 'Laundry and small bath', rooms: ['laundry', 'half-bath'], box: [504, 659, -1038, -629, 0] },
  { name: 'Loft', rooms: ['loft', 'closet-loft'], box: [-288, 220, -618, -244, 264] },
  { name: 'Craft room', rooms: ['family-room'], box: [22, 492, -1038, -629, 0] },
  { name: 'Hall bath', rooms: ['hall-bath'], box: [231, 516, -618, -458, 264] },
  {
    name: 'Foyer and stairs',
    rooms: ['foyer', 'stairs', 'closet-foyer-left', 'closet-foyer-right'],
    box: [-173, 173, -618, -8, 0],
  },
  { name: 'Back bedroom', rooms: ['bedroom-a', 'closet-bedroom-a'], box: [-541, -196, -618, -252, 264] },
  { name: 'Garage', rooms: ['garage'], box: [-794, -184, -618, -8, -18] },
  { name: 'Front bedroom', rooms: ['bedroom-b', 'closet-bedroom-b'], box: [-541, -127, -304, 50, 264] },
  { name: 'Living room', rooms: ['living'], box: [-541, 11, -1108, -629, 81] },
  {
    name: 'Outdoors',
    rooms: ['outside', 'front', 'porch', 'deck', 'driveway', 'backyard', 'side-yard', 'shed'],
    box: null,
  }, // it never trips by itself: somebody is out there most of the time
  { name: 'Basement', rooms: ['basement'], box: null }, // nor does this one, or it would be dark at the panel
];
/** Which breaker a room hangs on, or -1. */
export const circuitOf = (room: string) => CIRCUITS.findIndex(c => c.rooms.includes(room));

/** How a breaker stands. TRIPPED: halfway. It has to go off first, and that is LATCHED: off, and the chore is done as soon as it is on again. */
export const ON = 0,
  OFF = 1,
  TRIPPED = 2,
  LATCHED = 3;
/** Days until one trips by itself, on average. */
export const DAYS = 14;
/** Where the panel is, as in ["at", ...], and how close one has to be, in centimeters. */
const PANEL = [-387, -169, -640];
const REACH = 320;
export const nearPanel = (at: number[] | null) =>
  !at || (Math.hypot(at[0] - PANEL[0], at[2] - PANEL[2]) < REACH && Math.abs(at[1] - PANEL[1]) < 150);

/** What everybody is told: how every breaker stands. */
export type PowerTold = number[];
const fresh = () => CIRCUITS.map(() => ON);
const whole = (v: unknown, most: number): v is number =>
  Number.isInteger(v) && (v as number) >= 0 && (v as number) <= most;

export class Power implements Chore {
  readonly version = 1;
  dirty = false;
  private state = fresh();
  /** One will trip as soon as nobody is in its room. */
  private due = false;
  private chance: () => number;
  constructor(chance: () => number = Math.random) {
    this.chance = chance;
  }
  told(): PowerTold {
    return [...this.state];
  }
  /** Whether a room has power. What is on no breaker always has. */
  has(room: string) {
    const i = circuitOf(room);
    return i < 0 || this.state[i] === ON;
  }
  /** The breaker that waits for somebody, or -1. */
  get tripped() {
    return this.state.findIndex(s => s >= TRIPPED);
  }

  /** A hand on the breaker. Returns whether it moved. */
  flip(i: number) {
    if (!whole(i, CIRCUITS.length - 1)) return false;
    this.state[i] = [OFF, ON, LATCHED, ON][this.state[i]];
    this.dirty = true;
    return true;
  }
  /** Nobody was there for hours: what somebody switched off is on again. One that tripped still waits for a hand. */
  renew() {
    this.state = this.state.map(s => (s >= TRIPPED ? TRIPPED : ON));
    this.dirty = true;
  }
  away() {
    return this.state.some(s => s === OFF || s === LATCHED);
  }
  /** After the big one: all of them are on, the tripped one too. */
  start() {
    this.state = fresh();
    this.due = false;
    this.dirty = true;
  }

  pass(steps: number) {
    if (!this.due && this.tripped < 0 && this.chance() < 1 - (1 - STEP / (DAYS * 864e5)) ** steps) {
      this.due = true;
      this.dirty = true;
    }
  }
  /** One trips as soon as nobody is in its room: a new round of chores wants it. */
  soon() {
    if (this.tripped < 0) this.due = this.dirty = true;
  }
  /** Trips one if it is time. people: where everybody is, as in ["at", ...]. Returns whether it did. */
  trip(people: number[][], playing: boolean) {
    if (!this.due || playing || this.tripped >= 0) return false;
    const inside = ([x, y, z]: number[], b: number[]) =>
      x > b[0] - 60 && x < b[1] + 60 && z > b[2] - 60 && z < b[3] + 60 && y > b[4] - 80 && y < b[4] + 200;
    const free = CIRCUITS.flatMap((c, i) =>
      c.box && this.state[i] === ON && !people.some(p => inside(p, c.box!)) ? [i] : [],
    );
    if (!free.length) return false;
    this.state[free[Math.min(free.length - 1, Math.floor(this.chance() * free.length))]] = TRIPPED;
    this.due = false;
    this.dirty = true;
    return true;
  }

  save() {
    return this.due || this.state.some(s => s !== ON) ? { state: this.state, due: this.due } : null;
  }
  load(data: unknown) {
    const d = data as { state?: unknown; due?: unknown } | null;
    if (
      !d ||
      !Array.isArray(d.state) ||
      d.state.length !== CIRCUITS.length ||
      !d.state.every(s => whole(s, LATCHED)) ||
      d.state.filter(s => s >= TRIPPED).length > 1
    )
      return false;
    this.state = [...(d.state as number[])];
    this.due = d.due === true;
    return true;
  }
}
