// The number lock on the shed, and the yellow note with its code. It is part of the game and has nothing to do with the real shed.
// With every reset of the house the code changes and the note lies somewhere else. Once somebody opened the lock, it stays open for everybody until the next reset.
import type { Chore } from './condition.ts';

/** Where the note can lie. at: the middle of its underside in house coordinates, in meters. turn: degrees. drawer: it lies in this drawer and moves with it, and the drawer has to be open. room: for the light. */
export interface Hiding {
  room: string;
  at: [number, number, number];
  turn: number;
  drawer?: string;
}
export const HIDINGS: Hiding[] = [
  { room: 'primary-bedroom', at: [6.22, 2.7, 3.349], turn: 278 },
  { room: 'office', at: [1.71, 0.03, 3.377], turn: 172 },
  { room: 'family-room', at: [3.42, 7.27, 0.75], turn: 97 },
  { room: 'garage', at: [-2.2, 3.22, 0.76], turn: 262 },
  { room: 'dining', at: [5.55, 2.05, 1.1], turn: 82 },
  { room: 'office', at: [1.9, 0.067, 3.2325], turn: 176, drawer: 'office-drawers-front-right/drawer' },
  { room: 'family-room', at: [3.466, 7.717, 0.645], turn: 94, drawer: 'family-desk/drawer' },
];
/** What everybody is told. */
export interface LockTold {
  code: number[];
  place: number;
  open: boolean;
}
/** Where the lock hangs, as in ["at", ...], and how close one has to be, in centimeters. */
const DOOR = [-989, -34, -1413];
const REACH = 350;
export const nearLock = (at: number[] | null) => !at || Math.hypot(at[0] - DOOR[0], at[2] - DOOR[2]) < REACH;
/** Whether somebody is in the shed, or right in its doorway. */
export const inShed = ([x, , z]: number[]) => x > -1310 && x < -960 && z > -1670 && z < -1295;

const digit = (v: unknown): v is number => Number.isInteger(v) && (v as number) >= 0 && (v as number) <= 9;
const dull = (c: number[]) => c.every(d => d === c[0]) || c.join('') === '123'; // includes 000

export class Lock implements Chore {
  readonly version = 1;
  dirty = true;
  private s: LockTold = { code: [], place: -1, open: false };
  /** It closes as soon as nobody is in the shed. */
  private later = false;
  private chance: () => number;
  private busy: () => boolean;
  constructor(chance: () => number = Math.random, busy: () => boolean = () => false) {
    this.chance = chance;
    this.busy = busy;
    this.fresh();
  }
  told(): LockTold {
    return { ...this.s, code: [...this.s.code] };
  }
  get open() {
    return this.s.open;
  }

  private fresh() {
    const pick = (n: number) => Math.min(n - 1, Math.floor(this.chance() * n));
    const old = this.s.place;
    let code = [0, 0, 0];
    for (let i = 0; dull(code) && i < 20; i++) code = [pick(10), pick(10), pick(10)];
    if (dull(code)) code = [4, 0, 7];
    let place = pick(old < 0 ? HIDINGS.length : HIDINGS.length - 1);
    if (old >= 0 && place >= old) place++;
    this.s = { code, place, open: this.s.open };
    this.dirty = true;
  }
  /** Somebody turned the wheels to these numbers. Returns whether it sprang open. */
  try(code: unknown) {
    if (
      this.s.open ||
      !Array.isArray(code) ||
      code.length !== 3 ||
      !code.every(digit) ||
      code.join() !== this.s.code.join()
    )
      return false;
    this.s.open = true;
    this.dirty = true;
    return true;
  }
  /** The start of a new round of the house: another code, the note somewhere else, and the lock closed. busy: somebody is in the shed or rides the mower, and nobody is ever locked in. */
  start(busy: boolean) {
    this.fresh();
    this.later = this.s.open && busy;
    if (!busy) this.s.open = false;
  }
  /** Closes it as soon as that locks nobody in. Returns whether it did. */
  tick(busy: boolean) {
    if (!this.later || busy) return false;
    this.later = false;
    this.s.open = false;
    this.dirty = true;
    return true;
  }

  pass() {}
  renew() {
    this.start(this.busy());
  }
  away() {
    return this.s.open;
  }
  save() {
    return { ...this.told(), later: this.later };
  }
  load(data: unknown) {
    const d = data as (Partial<LockTold> & { later?: unknown }) | null;
    if (
      !d ||
      !Array.isArray(d.code) ||
      d.code.length !== 3 ||
      !d.code.every(digit) ||
      !Number.isInteger(d.place) ||
      !HIDINGS[d.place!] ||
      typeof d.open !== 'boolean'
    )
      return false;
    this.s = { code: [...d.code], place: d.place!, open: d.open };
    this.later = d.later === true;
    this.dirty = false;
    return true;
  }
}
