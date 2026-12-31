// A whole mile on the walker in the craft room. Whoever has done one wears a golden crown and golden sneakers until their visit ends, and everybody sees it, also those who come in later.
// The page counts the distance, and the service looks at whether that much time went by at all. It forgets a crown when the visitor leaves, and nothing of it stays in the house.
//
// What a visitor can ask for, as ["mile", what, ...]:
//   go              works on the walker. Said again and again, so that somebody who only steps does not count as asleep
//   done, seconds   a whole mile, in so many seconds of motion
import type { Play } from './play.ts';

/** Nobody does a mile faster than this, in seconds: 10 miles an hour. */
export const FASTEST = 360;
const SLOWEST = 6 * 3600;
const EARLY = 5000; // EARLY: milliseconds, because messages take different times

/** worn: who has a crown, and the best mile of each in seconds. last: who finished the last one, or -1. count: goes up with every mile. */
export interface MileTold {
  worn: [number, number][];
  last: number;
  count: number;
}
interface One {
  who: number;
  key: string;
  /** When they began the mile they are at, or 0. */
  since: number;
  /** Their best mile, or 0. */
  best: number;
}

export class Miles implements Play {
  private all: One[] = [];
  private last = -1;
  private count = 0;
  /** Somebody who is about to be another character. */
  private parted: { one: One; t: number } | null = null;
  told(): MileTold {
    return { worn: this.all.filter(o => o.best).map(o => [o.who, o.best]), last: this.last, count: this.count };
  }
  ask(who: number, key: string, [what, seconds]: unknown[], t: number): boolean {
    let one = this.all.find(o => o.who === who);
    if (what === 'go') {
      if (one?.since) return false;
      if (one) one.since = t;
      else this.all.push((one = { who, key, since: t, best: 0 }));
      return true;
    }
    if (
      what !== 'done' ||
      !one?.since ||
      typeof seconds !== 'number' ||
      !Number.isFinite(seconds) ||
      seconds < FASTEST ||
      seconds > SLOWEST ||
      t - one.since < seconds * 1000 - EARLY
    )
      return false;
    const took = Math.round(seconds);
    one.best = one.best ? Math.min(one.best, took) : took;
    one.since = t;
    this.last = who;
    this.count++;
    return true;
  }
  readonly due = null;
  tick() {
    return false;
  }
  leave(who: number, t: number) {
    const one = this.all.find(o => o.who === who);
    if (!one) return false;
    this.all = this.all.filter(o => o !== one);
    if (this.last === who) this.last = -1;
    this.parted = { one, t };
    return true;
  }
  /** The crown belongs to the visitor, so it comes along when they are another character from one moment to the next. Whoever really left is forgotten. */
  back(who: number, key: string, t: number) {
    const { parted } = this;
    this.parted = null;
    if (!parted || parted.one.key !== key || parted.t !== t) return false;
    this.all.push({ ...parted.one, who });
    return true;
  }
  /** The main breaker leaves crowns where they are. */
  playing() {
    return this.all.length > 0;
  }
  stays() {
    return false;
  }
  rest() {
    this.load(null);
  }
  save() {
    return { all: this.all, count: this.count };
  }
  load(s: unknown) {
    const { all = [], count = 0 } = (s as { all?: One[]; count?: number } | null) ?? {};
    this.all = structuredClone(all);
    this.count = count;
    this.last = -1;
    this.parted = null;
  }
}
