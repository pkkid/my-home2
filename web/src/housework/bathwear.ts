// Swim shirt and shorts, worn by themselves as long as the water of a shower or tub runs over the visitor. Everybody in the house sees it, like all clothes. No closet offers them.
import type { World } from '../engine/world';
import type { Work } from './index';
import { bathing } from './washing';

const ON = 0.3;
const OFF = 1.2;
const KEY = 'dressed'; // seconds until they change, and how long after the water they keep it on

export class Bathwear implements Work {
  private swim: number[] = [];
  private asked = new Set<number>();
  private before = new Map<number, number>();
  private wet = 0;
  private dry = 9;
  private who = -1;
  constructor(private world: World) {
    try {
      const [who, n] = (sessionStorage.getItem(KEY) ?? '').split(',').map(Number);
      if (n > 0) this.before.set(who, n);
    } catch {
      /* a private window */
    }
  }

  tick(dt: number) {
    const { crowd, who } = this.world;
    if (who !== this.who) {
      if (this.who >= 0) this.dress(this.who);
      this.who = who;
      this.wet = 0;
    }
    if (bathing.now) {
      this.wet += dt;
      this.dry = 0;
    } else {
      this.wet = 0;
      this.dry += dt;
    }
    const now = crowd.wears[who];
    if (this.wet > ON && this.swim[who] === undefined) this.look(who);
    const n = this.swim[who];
    if (this.wet > ON && n > 0 && now !== n) {
      this.before.set(who, now);
      this.keep(who, now);
      crowd.change(who, n);
    } else if (this.dry > OFF && now > 0) {
      if (n === undefined) this.look(who);
      else this.dress(who);
    }
  }
  /** Back into what they wore, also after a reload in the shower. */
  private dress(who: number) {
    const { crowd } = this.world;
    const n = this.swim[who];
    if (n > 0 && crowd.wears[who] === n) crowd.change(who, this.before.get(who) ?? 0);
  }
  /** Finds out which outfit it is. */
  private look(who: number) {
    if (this.asked.has(who)) return;
    this.asked.add(who);
    this.world.crowd.outfits(who).then(
      all => {
        this.swim[who] = all.findIndex(o => o.for === 'shower');
      },
      () => {
        this.asked.delete(who);
      },
    );
  }
  private keep(who: number, n: number) {
    try {
      sessionStorage.setItem(KEY, `${who},${n}`);
    } catch {
      /* they come back in their first outfit */
    }
  }
}
