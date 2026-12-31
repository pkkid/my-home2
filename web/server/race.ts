// The timed run on the mower: 90 seconds, and what counts is the ground the blades went over in this run, once each, no matter how short the grass was already. So everybody has the same
// chances on the same lawn, one after the other, and nobody has to wait for grass to grow. There is only one mower, so there is only one run at a time.
//
// The page counts its own ground, because it knows where grass grows, and the service looks at the time and at what is possible at all. It keeps the best run of everybody who is in the
// house, and forgets it when they leave.
//
// What a visitor can ask for, as ["race", what, ...]:
//   go          the first grass of a run is cut
//   done, m2    the time is up: so many square meters
//   stop        got off, or has enough
import { line } from './lawn.ts';
import type { Around, Play } from './play.ts';

/** How long a run lasts, in milliseconds. */
export const RUN = 90_000;
/** More square meters than this cannot be mown in that time: 3.4 meters a second, 1.1 wide, and a tenth more for the raster. */
export const MOST = 375;
const EARLY = 3000;
const LOST = RUN * 4;
const DRIVES = 2; // messages take different times. A page on a slow computer needs longer for the same run. DRIVES: as in POSES in web/src/engine/together.ts

/** who: rides against the clock right now, or -1. runs: the best run of each character, the best one first. last: who finished the last run, and how much it was. count: goes up with every finished run. */
export interface RaceTold {
  who: number;
  runs: [number, number][];
  last: [number, number] | null;
  count: number;
}
interface Saved extends RaceTold {
  at: number;
}
const NOTHING: Saved = { who: -1, runs: [], last: null, count: 0, at: 0 };

export class Races implements Play {
  private s: Saved = structuredClone(NOTHING);
  told(): RaceTold | null {
    const { at, ...s } = this.s;
    void at;
    return s.who < 0 && !s.count ? null : structuredClone(s);
  }
  ask(who: number, _key: string, [what, much]: unknown[], t: number, around: Around): boolean {
    const { s } = this;
    const rides = (w: number) => {
      const at = around.at(w);
      return !at || at[7] === DRIVES;
    };
    if (what === 'go') {
      if (!rides(who) || (s.who >= 0 && s.who !== who && around.here.includes(s.who) && rides(s.who))) return false;
      s.who = who;
      s.at = t;
      return true;
    }
    if (s.who !== who) return false;
    if (what === 'stop') {
      s.who = -1;
      return true;
    }
    if (what !== 'done') return false;
    s.who = -1;
    if (typeof much !== 'number' || !(much >= 0 && much <= MOST) || t - s.at < RUN - EARLY) return true;
    const area = Math.round(much * 10) / 10;
    const old = s.runs.find(r => r[0] === who);
    if (!old) s.runs.push([who, area]);
    else old[1] = Math.max(old[1], area);
    s.runs.sort((a, b) => b[1] - a[1]);
    s.last = [who, area];
    s.count++;
    return true;
  }
  get due() {
    return this.s.who < 0 ? null : this.s.at + LOST;
  }
  tick(t: number) {
    if (this.due === null || t < this.due) return false;
    this.s.who = -1;
    return true;
  }
  leave(who: number) {
    const { s } = this;
    const any = s.who === who || s.runs.some(r => r[0] === who);
    if (s.who === who) s.who = -1;
    s.runs = s.runs.filter(r => r[0] !== who);
    if (s.last?.[0] === who) s.last = null;
    return any;
  }
  back() {
    return false;
  }
  playing() {
    return this.s.who >= 0;
  }
  stays() {
    return false;
  }
  rest() {
    this.load(null);
  }
  save() {
    return this.s;
  }
  load(s: unknown) {
    this.s = structuredClone((s as Saved | null) ?? NOTHING);
  }
}

/** The ground of one run. */
export class Swath {
  private seen = new Set<number>();
  private was: number[][] | null = null;
  private counts: (x: number, y: number) => boolean;
  /** counts: whether there is grass of ours at x and y of the house. */
  constructor(counts: (x: number, y: number) => boolean) {
    this.counts = counts;
  }
  /** In square meters. */
  get area() {
    return this.seen.size * CELL * CELL;
  }
  /** The blades are here now, down on the grass. */
  add(x: number, y: number, heading: number) {
    const [c, d] = line(x, y, heading);
    const [a, b] = this.was ?? [c, d];
    this.was = [c, d];
    const wide = Math.ceil((Math.hypot(d[0] - c[0], d[1] - c[1]) / CELL) * 1.5);
    const long = Math.ceil(
      (Math.max(Math.hypot(c[0] - a[0], c[1] - a[1]), Math.hypot(d[0] - b[0], d[1] - b[1])) / CELL) * 1.5,
    );
    for (let i = 0; i <= wide; i++)
      for (let j = long ? 1 : 0; j <= long; j++) {
        const u = i / wide;
        const v = long ? j / long : 1;
        const at = (k: number) => (a[k] + (b[k] - a[k]) * u) * (1 - v) + (c[k] + (d[k] - c[k]) * u) * v;
        const p = at(0);
        const q = at(1);
        const cell = Math.floor((q + 500) / CELL) * 10_000 + Math.floor((p + 500) / CELL);
        if (!this.seen.has(cell) && this.counts(p, q)) this.seen.add(cell);
      }
  }
  /** The blades are up. */
  lift() {
    this.was = null;
  }
}
const CELL = 0.1;
