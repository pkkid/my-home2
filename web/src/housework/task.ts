// One chore that is made up of several things, such as eight plants or six dirty dishes. Each has a number: 0 is done, 1 needs it most.
import { FINISHED } from '../../server/chores.ts';
import { LEFT, SOILS } from '../../server/housework.ts';
import type { Chores } from '../chores';

export class Several {
  /** own: how many of its numbers grow back by themselves. The others count even while the chore is finished. */
  constructor(
    private chores: Chores,
    readonly id: string,
    private mine = 99,
  ) {}
  private get own() {
    return this.chores.state(this.id)?.slice(2) ?? [];
  }
  /** So many of them must be done. */
  private get enough() {
    return Math.min(this.own.length, this.chores.all.find(c => c.id === this.id)?.enough ?? Infinity);
  }
  get finished() {
    return this.chores.state(this.id)?.[1] === FINISHED;
  }
  /** Whether this one is dirty, also while the chore as a whole counts as finished. */
  has(i: number) {
    return (this.own[i] ?? 0) > LEFT;
  }
  /** How much of it there is, also while the chore counts as finished. */
  much(i: number) {
    return this.own[i] ?? 0;
  }
  /** How much this one needs it, from 0 to 1. A finished chore needs nothing until it is on the list again. */
  need(i: number) {
    const v = this.own[i] ?? 0;
    return (this.finished && i < this.mine) || v <= LEFT ? 0 : v;
  }
  /** How many need nothing, with this one. */
  private count(i = -1) {
    return this.own.filter((_, k) => k === i || !this.need(k)).length;
  }
  /** This visitor took care of it. With the last one the whole chore is done. */
  done(i: number) {
    const s = this.chores.state(this.id);
    const { own } = this;
    if (!s) return;
    if (this.finished) {
      if (own[i]) this.chores.work(this.id, Math.min(SOILS, 1 - s[0]), [[i, 0]]);
      return;
    }
    const enough = this.enough;
    const last = this.count(i) >= enough;
    this.chores.work(
      this.id,
      last ? 1 - s[0] : own[i] / enough,
      last ? own.map((_, k): [number, number] => [k, 0]) : [[i, 0]],
    );
  }
  /** This visitor did a part of one: so much of it is left. */
  part(i: number, left: number) {
    const s = this.chores.state(this.id);
    const { own } = this;
    if (s) this.chores.work(this.id, this.finished ? 0 : Math.max(0, own[i] - left) / this.enough, [[i, left]]);
  }
  /** This visitor used it. */
  soil(i: number) {
    const s = this.chores.state(this.id);
    if (s && !this.has(i)) this.chores.work(this.id, -Math.min(SOILS, s[0]), [[i, 1]]);
  }
  /** Two visitors who finish at the same moment both think the other one still has something to do. */
  settle() {
    const s = this.chores.state(this.id);
    if (s && !this.finished && s[0] > 0.5 && this.count() >= this.enough)
      this.chores.work(
        this.id,
        1 - s[0],
        this.own.map((_, k) => [k, 0]),
      );
  }
}
