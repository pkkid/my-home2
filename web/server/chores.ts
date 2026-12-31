// All chores of the house, and how far each of them is. The service keeps that between visits, and a page without the service keeps it for itself. How to add one: docs/chores.md.
// Nothing here says who did something or when. Like the lawn, a chore only knows how it looks now, and it gets a little worse with every step of real time (condition.ts).
import type { Effect } from '../src/needs.ts';
import { STEP, type Chore } from './condition.ts';
import { FLOOR_CHORES, WASH_CHORES } from './floors.ts';
import { HOUSEWORK } from './housework.ts';
import { MAIL } from './mail.ts';
import { UPKEEP } from './upkeep.ts';
import { YARDWORK } from './yard.ts';

export const GROUPS = ['Yard', 'Kitchen', 'Rooms', 'Fish and plants'] as const;
export interface Info {
  id: string;
  name: string;
  /** A shorter name for the note on the fridge. */
  short?: string;
  group: (typeof GROUPS)[number];
  /** Where it is: a room or area in the `places` of the house, like kitchen or deck, `yard` for all of the outdoors, or `house` if it is another room each time. */
  place: string;
  /** What the whole job does to the needs of whoever does it. Half the job, half of this. */
  needs: Effect;
  /** It is done when so many of its numbers are at 0, and the note counts them. Left out: all of them. */
  enough?: number;
  /** How the service keeps it. Left out if it has a part of its own there, as the lawn does. */
  keep?: Keep;
  /** For a chore with several steps, or one that differs each time: what is to do now, and a shorter name of it, from its state. Nothing means the usual name. A finished chore always has that one. */
  step?: (state: State) => [name: string, short?: string] | null;
}
export interface Keep {
  /** Days until a finished chore is on the list again. After twice as long the house is as messy as it ever gets. */
  days: number;
  /** A few numbers of its own, such as how many plates are dirty: the most there can ever be of each. They grow back to that, and a fresh house starts there. At most 16. */
  most?: number[];
  /** So many more numbers for things that only visitors make dirty. They start at 0 and never grow by themselves. 16 with the others. */
  spare?: number;
  /** What visitors changed, in the numbers of `spare`, is back at 0 once it is to be done again. */
  tidy?: true;
  /** Left half done, it starts over when everything in the house goes home. */
  home?: true;
  /** A fresh house starts with this one finished, and its own numbers at 0. */
  clean?: true;
  /** What is drawn by lot every time it is due, such as which room has the leak: from how many each. They come after its own numbers and never change in between. */
  picks?: number[];
  /** The lot draws only once. After that these numbers count on, one by one. */
  turns?: boolean;
  /** A fresh house starts somewhere on the way to the next time, so that not all chores are due at once. About every third is. */
  later?: boolean;
}

/** How much of the lawn is done once all of it is mown and only the mower is still out. */
export const UNPARKED = 0.995;
/** The chores that exist. The note shows only these. */
export const CHORES: Info[] = [
  {
    id: 'lawn',
    name: 'Mow the lawn',
    step: s => (s[0] === UNPARKED ? ['Put the mower back in the shed', 'Mower back in the shed'] : null),
    group: 'Yard',
    place: 'yard',
    needs: { hydrated: -0.45, clean: -0.45, rested: -0.3, fed: -0.15 },
  },
  ...FLOOR_CHORES,
  ...WASH_CHORES,
  ...HOUSEWORK,
  ...YARDWORK,
  ...UPKEEP,
  MAIL,
  // One of the breakers in the basement trips once in a long while. power.ts keeps how they stand, and the page measures it.
  { id: 'breaker', name: 'Reset the breaker', group: 'Rooms', place: 'basement', needs: { rested: -0.02 } },
];
/** A finished chore is to be done again when this much of it is left. */
export const AGAIN = 0.5;

/** done from 0 to 1, whether it waits, was begun, or is finished, and then its own numbers. */
export type State = number[];
export type Told = Record<string, State>;
export const WAITS = 0,
  BEGUN = 1,
  FINISHED = 2;
/** What a chore is called now, and its name for the note on the fridge. */
export function called(c: Info, s: State | null): [name: string, short: string] {
  const now = s && s[1] !== FINISHED ? c.step?.(s) : null;
  return now ? [now[0], now[1] ?? now[0]] : [c.name, c.short ?? c.name];
}
const DAY = 864e5;
const round = (v: number) => Math.round(v * 1e4) / 1e4;
const real = (v: unknown): v is number => typeof v === 'number' && Number.isFinite(v);

/** One chore, kept between visits. */
export class Task implements Chore {
  readonly version = 1;
  dirty = false;
  private done = 0;
  private stage = WAITS;
  private own: number[];
  private most: number[];
  private fall: number;
  private start: number[];
  private spare: number;
  private picks: number[];
  private drawn: number[] = [];
  private turns = false;
  private home: boolean;
  private tidy: boolean;
  private clean: boolean;
  private grows: number;
  private late: boolean;
  constructor(keep: Keep) {
    const own = keep.most ?? [];
    this.home = !!keep.home;
    this.tidy = !!keep.tidy;
    this.most = [...own, ...Array<number>(keep.spare ?? 0).fill(1)].slice(0, 16);
    this.spare = Math.max(0, this.most.length - own.length);
    this.grows = own.length;
    this.clean = !!keep.clean;
    this.start = this.most.map((v, i) => (i < own.length && !this.clean ? v : 0));
    this.own = [...this.start];
    if (this.clean) {
      this.done = 1;
      this.stage = FINISHED;
    }
    this.fall = ((1 - AGAIN) * STEP) / (keep.days * DAY);
    this.picks = keep.picks ?? [];
    this.drawn = this.draw();
    this.turns = !!keep.turns;
    this.late = !!keep.later;
    if (this.late) this.age(0.25 + 0.75 * Math.random());
    this.dirty = this.clean || this.late || !!this.picks.length;
  }
  /** As if it had been finished a while ago. left: how much of that is left. */
  private age(left: number) {
    if (left < AGAIN) return;
    this.done = round(left);
    this.stage = FINISHED;
    this.own = this.start.map(v => v * (1 - left));
  }
  private draw() {
    return this.picks.map((n, i) => (this.turns ? (this.drawn[i] + 1) % n : Math.floor(Math.random() * n)));
  }
  get state(): State {
    return [round(this.done), this.stage, ...this.own.map(round), ...this.drawn];
  }
  /** Whether nothing happened since the beginning. One that starts finished gets older from the first day on, so it is written down at once. */
  private get fresh() {
    return (
      !this.clean &&
      !this.picks.length &&
      !this.late &&
      !this.done &&
      !this.stage &&
      this.own.every((v, i) => v === this.start[i])
    );
  }

  /** Somebody did a part of it, or undid it if add is below 0. set: some of its own numbers, as pairs of which one and what it is now. */
  work(add: number, set: [number, number][] = []) {
    const was = this.state.join();
    this.done = Math.min(1, Math.max(0, this.done + add));
    if (this.done > 0.9999) this.done = 1;
    for (const [i, v] of set) if (i in this.most) this.own[i] = Math.min(this.most[i], Math.max(0, v));
    this.stage = this.done === 1 ? FINISHED : add > 0 && this.settled() !== FINISHED ? BEGUN : this.settled();
    const now = this.state.join() !== was;
    if (now) this.dirty = true;
    return now;
  }
  private settled() {
    return this.stage === FINISHED && this.done >= AGAIN
      ? FINISHED
      : this.stage === BEGUN && this.done > 0
        ? BEGUN
        : WAITS;
  }
  pass(steps: number) {
    if (this.fresh) return;
    const was = this.stage;
    this.done = Math.max(0, this.done - this.fall * steps);
    if (this.done < 1e-9) this.done = 0;
    this.own = this.own.map((v, i) =>
      i < this.grows ? Math.min(this.most[i], v + this.most[i] * this.fall * steps) : v,
    );
    this.stage = this.settled();
    if (this.home && was !== WAITS && this.stage === WAITS) {
      this.done = 0;
      this.own = [...this.start];
    }
    if (this.tidy && was === FINISHED && this.stage !== FINISHED)
      this.own = this.own.map((v, i) => (i < this.grows ? v : 0));
    if (was === FINISHED && this.stage !== FINISHED && this.picks.length) {
      this.drawn = this.draw();
      this.dirty = true;
    }
    if (this.fresh) this.dirty = true;
  }
  /** It is to be done again right now, as after a long time: a new round has begun, see round.ts. */
  again() {
    this.done = 0;
    this.stage = WAITS;
    this.own = this.most.map((v, i) => (i < this.grows ? v : 0));
    const was = this.drawn.join();
    for (let i = 0; i < 9 && this.drawn.join() === was; i++) this.drawn = this.draw();
    this.dirty = true;
  }
  /** One that must not stay half done, such as a boiler that lies open, starts over with the rest of the house. */
  renew() {
    if (!this.home || this.stage !== BEGUN) return;
    this.done = 0;
    this.stage = WAITS;
    this.own = [...this.start];
    this.dirty = true;
  }
  away() {
    return this.home && this.stage === BEGUN;
  }
  save() {
    return this.fresh ? null : this.state;
  }
  load(data: unknown) {
    if (Array.isArray(data) && this.spare && data.length === 2 + this.most.length - this.spare)
      data = [...data, ...Array(this.spare).fill(0)]; // from before there were any
    if (!Array.isArray(data) || data.length !== 2 + this.most.length + this.picks.length || !data.every(real))
      return false;
    const [done, stage, ...rest] = data;
    const own = rest.slice(0, this.most.length);
    const drawn = rest.slice(own.length);
    if (drawn.some((v, i) => !Number.isInteger(v) || v < 0 || v >= this.picks[i])) return false;
    if (
      done < 0 ||
      done > 1 ||
      ![WAITS, BEGUN, FINISHED].includes(stage) ||
      own.some((v, i) => v < 0 || v > this.most[i])
    )
      return false;
    this.done = done;
    this.stage = stage;
    this.own = own;
    this.drawn = drawn;
    return true;
  }
}

/** All of them that are kept here, by their ids. */
export class Tasks {
  readonly all: Record<string, Task>;
  constructor(chores: Info[] = CHORES) {
    this.all = Object.fromEntries(chores.flatMap(c => (c.keep ? [[c.id, new Task(c.keep)]] : [])));
  }
  /** Whether nothing is left to do of those that are kept here. */
  get done() {
    return Object.values(this.all).every(t => t.state[1] === FINISHED);
  }
  get any() {
    return Object.keys(this.all).length > 0;
  }
  show(ids = Object.keys(this.all)): Told {
    return Object.fromEntries(ids.map(i => [i, this.all[i].state]));
  }
  /** What a visitor says: ["chore", id, how much more is done, [which number, what it is now, ...]]. Returns what changed, for everybody. */
  hear([id, add, set = []]: unknown[]): Told | null {
    if (
      typeof id !== 'string' ||
      !Object.hasOwn(this.all, id) ||
      !real(add) ||
      Math.abs(add) > 1 ||
      !Array.isArray(set) ||
      set.length > 32 ||
      set.length % 2 ||
      !set.every(real)
    )
      return null;
    const pairs = Array.from({ length: set.length / 2 }, (_, i): [number, number] => [set[i * 2], set[i * 2 + 1]]);
    return this.all[id].work(add, pairs) ? this.show([id]) : null;
  }
}
