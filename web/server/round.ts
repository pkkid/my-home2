// The rounds of chores. While something is still to do, every chore comes back in its own time (condition.ts). But an hour after the last one was done, also with nobody there, all of them
// start over, one after the other over about a minute. The main breaker starts them over at once, but only when all are done. Two or three of the rare ones are mixed into each round, and not the same ones as the last time.
//
// The service cannot see how much of the lawn or of a floor is done, because only a page works that out. So a page says when its list is empty, and the service checks what it knows itself.
// Without the service, the page runs the same thing.
import type { Chore } from './condition.ts';

/** Milliseconds from the last chore to the new round, and over how long it comes back. */
export const REST = 36e5,
  OVER = 60_000;
/** Those that come up only now and then, by their ids. The rest of a round is all the others. */
export const RARE = ['bulb', 'hinge', 'boiler', 'leak', 'gutters', 'breaker', 'propane'];
/** In so many steps grass, dust, and pollen come back. */
const PARTS: Record<string, number> = { lawn: 5 };
const FEW = 3;

/** left: seconds until all of it starts over, or null if something is still to do. back: it comes back right now. party: the last one was done in this moment. */
export interface RoundTold {
  left: number | null;
  back: boolean;
  party?: boolean;
}
/** What a round starts over. */
export interface Rest {
  /** All chores that come back with every round, and in how many parts. */
  usual: string[];
  /** Which of these come back bit by bit. */
  worn: string[];
  /** Whether everything the service knows of is done. */
  done: () => boolean;
  /** One chore, or a part of it, is to be done again. parts: in how many parts it comes back. */
  again: (id: string, parts: number) => void;
}

export class Rounds implements Chore {
  readonly version = 1;
  dirty = false;
  private since = 0;
  private last: string[] = [];
  private queue: string[] = [];
  private next = 0;
  private gap = 0;
  private what: Rest;
  private chance: () => number;
  constructor(what: Rest, chance: () => number = Math.random) {
    this.what = what;
    this.chance = chance;
  }
  told(t: number): RoundTold {
    return {
      left: this.since ? Math.max(0, Math.ceil((this.since + REST - t) / 1000)) : null,
      back: this.queue.length > 0,
    };
  }
  /** A page says that nothing is left to do. Returns whether that is so, and new. */
  finish(t: number) {
    if (this.since || this.queue.length || !this.what.done()) return false;
    this.since = t;
    return (this.dirty = true);
  }
  /** Whether everything is done and the hour runs. */
  get waits() {
    return this.since > 0;
  }
  /** The main breaker does not wait for the hour. Returns false if something is still to do: then no chore starts over. */
  hurry(t: number) {
    if (!this.since) return false;
    this.since = t - REST;
    return (this.dirty = true);
  }
  /** When there is something to do next, or null. */
  get due() {
    return this.queue.length ? this.next : this.since ? this.since + REST : null;
  }
  /** Whether a round waits or comes back. */
  get on() {
    return this.due !== null;
  }

  /** Brings back what is due. here: whether anybody is there. If not, all of it comes at once. Returns the names of what came back, and whether the round has just begun or ended. */
  tick(t: number, here: boolean): { again: string[]; turned: boolean } {
    const again: string[] = [];
    let turned = false;
    if (this.since && t >= this.since + REST) {
      this.since = 0;
      this.start();
      this.next = t;
      turned = this.dirty = true;
    }
    while (this.queue.length && (!here || t >= this.next)) {
      const id = this.queue.shift()!;
      this.what.again(id, this.parts(id));
      again.push(id);
      this.next += this.gap;
      this.dirty = true;
      if (!this.queue.length) turned = true;
    }
    return { again, turned };
  }
  private parts(id: string) {
    return this.what.worn.includes(id) ? (PARTS[id] ?? FEW) : 1;
  }
  private shuffle<T>(all: T[]) {
    const out = [...all];
    for (let i = out.length - 1; i > 0; i--) {
      const j = Math.min(i, Math.floor(this.chance() * (i + 1)));
      [out[i], out[j]] = [out[j], out[i]];
    }
    return out;
  }
  /** Those that were not in the last round come first. */
  private rare() {
    const { last } = this;
    const fresh = RARE.filter(r => !last.includes(r));
    const n = this.chance() < 0.5 ? 2 : 3;
    return [...this.shuffle(fresh), ...this.shuffle(last)].slice(0, n);
  }
  private start() {
    this.last = this.rare();
    this.queue = this.shuffle(
      [...this.what.usual, ...this.what.worn, ...this.last].flatMap(id => Array<string>(this.parts(id)).fill(id)),
    );
    this.gap = OVER / Math.max(1, this.queue.length);
  }

  pass() {}
  save() {
    return this.since || this.queue.length || this.last.length
      ? { since: this.since, last: this.last, queue: this.queue }
      : null;
  }
  load(data: unknown) {
    const d = data as { since?: unknown; last?: unknown; queue?: unknown } | null;
    const words = (v: unknown, all: string[], most: number): v is string[] =>
      Array.isArray(v) && v.length <= most && v.every(q => all.includes(q));
    if (
      !d ||
      typeof d.since !== 'number' ||
      !Number.isFinite(d.since) ||
      d.since < 0 ||
      !words(d.last, RARE, 3) ||
      !Array.isArray(d.queue) ||
      d.queue.length > 200
    )
      return false;
    this.since = d.since;
    this.last = [...d.last];
    const known = [...this.what.usual, ...this.what.worn, ...RARE];
    this.queue = d.queue.filter(q => known.includes(q));
    this.gap = OVER / Math.max(1, this.queue.length);
    this.next = 0;
    return true;
  }
}
