// Decides when the house is written down and when it has to wake up. Visitors hear of everything at once, from memory. What is written down only matters after the service was started
// anew, and Cloudflare counts every write, so most of it waits: who is in the house is written down at once, everything else once a minute.
import type { Saved } from './visitors.ts';

/** Milliseconds between two times that the house is written down while something goes on in it. */
export const CALM = 60_000;

/** The house, as visitors.ts has it. */
export interface Kept {
  dirty: boolean;
  loose: boolean;
  readonly due: number | null;
  save(): Saved | null;
  tick(): void;
}
/** Every one of these but `now`, `timer`, and `stop` is a write that counts. */
export interface Shelf {
  put(s: Saved): Promise<void>;
  clear(): Promise<void>;
  alarm(t: number): Promise<void>;
  silence(): Promise<void>;
  now(): number;
  /** Calls `keep` later. As long as one is set, the service does not go to sleep and forgets nothing. */
  timer(act: () => void, ms: number): unknown;
  stop(timer: unknown): void;
}

export class Keeper {
  private house: Kept;
  private shelf: Shelf;
  private saved: number;
  private wake: number;
  private there: boolean;
  private timer: unknown = null;
  private at = 0;
  /** wake: when the alarm rings that is already set, or 0. there: whether something is written down. */
  constructor(house: Kept, shelf: Shelf, wake = 0, there = true) {
    this.house = house;
    this.shelf = shelf;
    this.wake = wake;
    this.there = there;
    this.saved = shelf.now();
  }
  /** The alarm rang. */
  async rang() {
    this.wake = 0;
    this.house.tick();
    await this.keep();
  }
  /** Call after everything that happens. alone: nobody is connected, so all of it is written down now, and only the alarm is sure to come. */
  async keep(alone = false) {
    const { house, shelf } = this;
    const { due } = house;
    const t = shelf.now();
    if (due === null) {
      this.halt();
      house.dirty = house.loose = false;
      const { there, wake } = this;
      this.there = false;
      this.wake = 0;
      if (there) await shelf.clear();
      if (wake) await shelf.silence();
      return;
    }
    if (house.dirty || (house.loose && (alone || t - this.saved >= CALM))) {
      this.saved = t;
      const s = house.save();
      if (s) {
        this.there = true;
        await shelf.put(s);
      }
    }
    // What is due soon needs no alarm, because a timer costs nothing. The alarm is for everything later, and in case the service is started anew.
    const next = house.loose ? Math.min(due, this.saved + CALM) : due;
    if (next - t < CALM) this.soon(Math.max(next, t + 50), t);
    else this.halt();
    const ring = Math.max(due, t + (alone ? 500 : CALM));
    if (!this.wake || ring < this.wake || this.wake < t) {
      this.wake = ring;
      await shelf.alarm(ring);
    }
  }
  private soon(at: number, t: number) {
    if (this.timer !== null && this.at === at) return;
    this.halt();
    this.at = at;
    this.timer = this.shelf.timer(() => {
      this.timer = null;
      if (this.house.due !== null && this.house.due <= this.shelf.now()) this.house.tick();
      void this.keep();
    }, at - t);
  }
  private halt() {
    if (this.timer !== null) this.shelf.stop(this.timer);
    this.timer = null;
  }
}
