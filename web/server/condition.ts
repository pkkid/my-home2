// The condition of the house: what stays between visits, even when nobody is there. Every chore keeps its own small part and is written down by itself, so a damaged part
// never spoils another one. Nothing here says who did something or when they were there. Real time counts in whole steps, and only the number of the last step is kept.
//
// Most chores (dust, laundry, trash) need only a few numbers: they are entries in chores.ts. One that needs more, like the lawn, is a class with the interface below. Add it where
// visitors.ts makes its Condition, and tell visitors about it in show().

/** Milliseconds. Time passes for every chore in steps of this length. */
export const STEP = 3 * 36e5;

export interface Chore {
  /** Raise it when what `save` returns looks different. What an older version wrote is then forgotten. */
  readonly version: number;
  /** Something changed that has to be written down. Time alone does not count, because it can be worked out again. */
  dirty: boolean;
  /** So many steps went by. */
  pass(steps: number): void;
  /** What has to be kept, at most 2 MB, or null while everything is as in a fresh house. */
  save(): unknown;
  /** Everything in the house went back to its start: nobody was there for hours, or somebody held the main breaker. Most chores stay as they are and leave this out. */
  renew?(): void;
  /** Whether `renew` would bring something back. The empty house waits for that. */
  away?(): boolean;
  /** Takes over what `save` once returned. Trusts nothing. Returns false, and stays as in a fresh house, if it makes no sense. */
  load(data: unknown): boolean;
}
export interface Entry {
  v: number;
  step: number;
  data: unknown;
}

export class Condition {
  private step: number;
  private chores: Record<string, Chore>;
  private now: () => number;
  constructor(chores: Record<string, Chore>, now: () => number) {
    this.chores = chores;
    this.now = now;
    this.step = this.today;
  }
  private get today() {
    return Math.floor(this.now() / STEP);
  }
  get names() {
    return Object.keys(this.chores);
  }
  get dirty() {
    return Object.values(this.chores).some(c => c.dirty);
  }

  /** Lets time catch up. Returns whether anything can look different now. */
  pass() {
    const n = this.today - this.step;
    if (n <= 0) return false;
    this.step += n;
    for (const c of Object.values(this.chores)) c.pass(n);
    return true;
  }

  /** Whether something waits to go back to its start. */
  get away() {
    return Object.values(this.chores).some(c => c.away?.());
  }
  /** Everything went back to its start. */
  renew() {
    for (const c of Object.values(this.chores)) c.renew?.();
  }

  /** What changed since the last time, by name. null: nothing to keep any more. Lets no time pass, or whoever is there would not hear of it. */
  save(): [string, Entry | null][] {
    return Object.entries(this.chores)
      .filter(([, c]) => c.dirty)
      .map(([name, c]) => {
        c.dirty = false;
        const data = c.save();
        return [name, data === null ? null : { v: c.version, step: this.step, data }];
      });
  }
  /** It could not be written down, so it has to be tried again. */
  again(name: string) {
    this.chores[name].dirty = true;
  }

  /** Takes over one part. Returns false if it is damaged or from another version. That part then starts afresh. */
  load(name: string, entry: unknown) {
    const c = this.chores[name];
    const e = entry as Entry | null;
    const { today } = this;
    if (
      !c ||
      !e ||
      typeof e !== 'object' ||
      e.v !== c.version ||
      !Number.isInteger(e.step) ||
      e.step < 0 ||
      e.step > today + 1
    )
      return false; // from the future, apart from a clock that is a little off
    this.pass();
    try {
      if (!c.load(e.data)) return false;
    } catch {
      return false;
    }
    if (e.step < today) c.pass(today - e.step);
    return true;
  }
}
