// Everything that visitors clear strip by strip and that everybody sees at once: the mown lawn, vacuumed floors, the washed driveway. And how it wears off again.
//
// The way of the tool is a list of points. Between two of them it cleared a strip. Points that no strip needs any more, because it was cleared again later or has worn off, are dropped, and
// straight ways need few points. So the list stays small however long somebody goes on.
//
// Once somebody has done all that counts of a part, such as a room, the few places they missed are done too. So every part can also be whole, and that wears off like a strip.
import { STEP, type Chore } from './condition.ts';

/** What the page gets. cut: x, y, heading, and 1 where the tool came down anew, again and again. old: runs of [points, steps since they were cleared]. All points after them are new. whole: parts that were finished, and how many steps ago. */
export interface Mown {
  cut: number[];
  old: [number, number][];
  whole?: [number, number][];
}

export interface Kind {
  /** Days until nothing of it is left. */
  days: number;
  /** It counts as done until this much has come back, from 0 to 1. */
  counts: number;
  /** Half the width of a strip, in meters. */
  half: number;
  /** Where the tool can be at all: x and y from, x and y to, in meters of the house. */
  bounds: number[];
  /** How many points are kept. */
  most: number;
  /** The longest strip a page can tell. */
  jump: number;
  /** The raster that finds strips under newer ones. */
  cell: number;
}

/** Steps of real time until nothing is left. */
export const steps = (k: Kind) => Math.round((k.days * 24 * 36e5) / STEP);
/** How much is left so many steps later: 1 just cleared, 0 nothing. */
export const left = (k: Kind, age: number) => Math.min(1, Math.max(0, 1 - age / steps(k)));
/** The left and the right end of the tool. */
export const ends = (half: number, x: number, y: number, heading: number) =>
  [1, -1].map(s => [
    x + Math.sin(heading) * 0.02 + Math.cos(heading) * half * s,
    y - Math.cos(heading) * 0.02 + Math.sin(heading) * half * s,
  ]);

const LONG = 4;
const OFF = 0.015;
const TURN = 0.05;
const SLIP = 0.0125;
const BYTES = 8;
const WHOLE = 32000; // the longest strip that is kept, in meters. How far a strip may be from the real way, how much it may turn, how much its heading may be off, and the heading that says that a point stands for a whole part

/** fresh: the tool came down here, so no strip leads to this point. age: steps since it was cleared. */
interface Point {
  x: number;
  y: number;
  h: number;
  fresh: boolean;
  age: number;
}
const far = (a: Point, b: Point) => Math.hypot(a.x - b.x, a.y - b.y);
const turn = (a: number, b: number) => Math.atan2(Math.sin(b - a), Math.cos(b - a));
/** 1 forward, -1 backward. */
const sense = (a: Point, b: Point) => Math.sign((b.x - a.x) * Math.sin(b.h) - (b.y - a.y) * Math.cos(b.h)) || 1;

export class Strips implements Chore {
  readonly version = 1;
  dirty = false;
  /** How many meters the last news brought. */
  went = 0;
  private points: Point[] = [];
  /** The parts that were finished, and how many steps ago. */
  private whole = new Map<number, number>();
  private grown: number;
  readonly kind: Kind;
  constructor(kind: Kind) {
    this.kind = kind;
    this.grown = steps(kind);
  }
  private within(x: number, y: number) {
    const [x0, y0, x1, y1] = this.kind.bounds;
    return x >= x0 && y >= y0 && x <= x1 && y <= y1;
  }

  /** The tool went on. Takes only what a real one can do and returns that, for the other visitors. */
  hear(n: number[]): number[] {
    this.went = 0;
    if (n.length % 4) return [];
    const out: number[] = [];
    let before = this.points.at(-1);
    for (let i = 0; i < n.length; i += 4) {
      const x = Math.round(n[i] * 100) / 100;
      const y = Math.round(n[i + 1] * 100) / 100;
      const h = Math.round(turn(0, n[i + 2]) * 1000) / 1000;
      if (!this.within(x, y)) {
        before = undefined;
        continue;
      }
      const p: Point = { x, y, h, fresh: true, age: 0 };
      p.fresh = !!n[i + 3] || !before || far(before, p) > this.kind.jump;
      if (!p.fresh) this.went += far(before!, p);
      this.points.push(p);
      before = p;
      out.push(x, y, h, +p.fresh);
    }
    if (out.length) this.dirty = true;
    if (this.points.length > this.kind.most * 2) this.tidy();
    return out;
  }
  get size() {
    return this.points.length;
  }
  /** All that counts of a part is done, so what was missed there is done too. Returns false if nothing was done lately, because then it cannot be. */
  /** later: it counts although nothing was cleared lately. */
  finish(part: number, later = false) {
    if (!Number.isInteger(part) || part < 1 || part > 99 || (!later && !this.points.some(p => !p.fresh && p.age < 2)))
      return false;
    this.whole.set(part, 0);
    this.dirty = true;
    return true;
  }
  protected undo(part: number) {
    this.whole.delete(part);
  }
  /** Whether a part was finished and still counts as done. */
  finished(part: number) {
    const age = this.whole.get(part);
    return age !== undefined && left(this.kind, age) > 1 - this.kind.counts;
  }
  /** How long all strips are together that still count, in meters. Those that lie under newer ones are left out. */
  get length() {
    this.tidy();
    return this.points.reduce(
      (sum, p, i) =>
        sum + (p.fresh || !i || left(this.kind, p.age) <= 1 - this.kind.counts ? 0 : far(this.points[i - 1], p)),
      0,
    );
  }
  show(): Mown {
    const old: [number, number][] = [];
    for (const { age } of this.points)
      if (old.length && old[old.length - 1][1] === age) old[old.length - 1][0]++;
      else old.push([1, age]);
    return {
      cut: this.points.flatMap(p => [p.x, p.y, p.h, +p.fresh]),
      old,
      ...(this.whole.size ? { whole: [...this.whole] } : {}),
    };
  }

  pass(steps: number) {
    for (const [part, age] of this.whole)
      if (age + steps >= this.grown) {
        this.whole.delete(part);
        this.dirty = true;
      } else this.whole.set(part, age + steps);
    if (!this.points.length) return;
    for (const p of this.points) p.age = Math.min(this.grown, p.age + steps);
    this.keep(p => p.age < this.grown);
    if (!this.points.length) this.dirty = true;
  }

  /** A part of all that is left wears off at once: a new round of chores has begun. After so many times nothing is left. */
  wear(times: number) {
    if (!this.points.length && !this.whole.size) return;
    this.pass(Math.ceil(this.grown / times));
    this.dirty = true;
  }

  /** Drops the strips that are not wanted. A strip needs the point before it, too. The last point stays while there is anything, because the tool may go on from there. */
  private keep(want: (p: Point, i: number) => boolean) {
    const all = this.points;
    const on = all.map((p, i) => !p.fresh && want(p, i));
    if (!on.includes(true) && all.every(p => p.age >= this.grown)) {
      this.points = [];
      return;
    }
    this.points = all.filter((p, i) => {
      if (on[i]) return true;
      if (!on[i + 1] && i < all.length - 1) return false;
      p.fresh = true;
      return true;
    });
  }

  /** Makes the list as short as it can be without looking different. */
  tidy() {
    // From the newest to the oldest: a strip that lies completely under newer ones is gone
    const { half, cell, bounds, most } = this.kind;
    const line = (p: Point) => ends(half, p.x, p.y, p.h);
    const NX = Math.round((bounds[2] - bounds[0]) / cell);
    const NY = Math.round((bounds[3] - bounds[1]) / cell);
    const seen = new Uint8Array(NX * NY);
    const shows = new Uint8Array(this.points.length);
    for (let i = this.points.length - 1; i > 0; i--) {
      const p = this.points[i];
      const q = this.points[i - 1];
      if (p.fresh) continue;
      const [a, b] = line(q);
      const [c, d] = line(p);
      const n = Math.ceil(((half * 2) / cell) * 1.5);
      const m = Math.max(
        1,
        Math.ceil((Math.max(Math.hypot(c[0] - a[0], c[1] - a[1]), Math.hypot(d[0] - b[0], d[1] - b[1])) / cell) * 1.5),
      );
      for (let u = 0; u <= n; u++)
        for (let v = 0; v <= m; v++) {
          const at = (k: number) =>
            (a[k] + ((b[k] - a[k]) * u) / n) * (1 - v / m) + ((c[k] + ((d[k] - c[k]) * u) / n) * v) / m;
          const x = Math.floor((at(0) - bounds[0]) / cell);
          const y = Math.floor((at(1) - bounds[1]) / cell);
          if (x < 0 || y < 0 || x >= NX || y >= NY) continue;
          const k = y * NX + x;
          if (!seen[k]) seen[k] = shows[i] = 1;
        }
    }
    this.keep((_, i) => !!shows[i]);
    // Straight on: one long strip instead of many short ones
    const all = this.points;
    const out: Point[] = [];
    for (let i = 0; i < all.length; i++) {
      out.push(all[i]);
      let j = i + 1;
      while (j + 1 < all.length && this.straight(all, i, j + 1)) j++;
      if (j > i + 1) i = j - 1;
    }
    if (out.length > most) {
      out.splice(0, out.length - most);
      out[0].fresh = true;
    }
    this.points = out; // the oldest goes first
  }
  /** Whether one strip from a to b would look like all the strips between them. */
  private straight(all: Point[], a: number, b: number) {
    const p = all[a];
    const q = all[b];
    const l = far(p, q);
    const all2 = turn(p.h, q.h);
    const way = sense(p, q);
    if (l > LONG || l < 0.01 || Math.abs(all2) > TURN) return false;
    let last = 0;
    for (let k = a + 1; k <= b; k++) {
      const r = all[k];
      const along = ((r.x - p.x) * (q.x - p.x) + (r.y - p.y) * (q.y - p.y)) / l;
      const side = ((r.x - p.x) * (q.y - p.y) - (r.y - p.y) * (q.x - p.x)) / l;
      if (
        r.fresh ||
        r.age !== q.age ||
        along < last ||
        Math.abs(side) > OFF ||
        Math.abs(turn(p.h, r.h) - (all2 * along) / l) > SLIP ||
        sense(all[k - 1], r) !== way
      )
        return false;
      last = along;
    }
    return true;
  }

  /** 8 bytes for every point: x and y in centimeters, the heading in thousandths, and its age with a mark where the tool came down. Whole parts follow, with their number as x. */
  save() {
    this.tidy();
    const all = this.points.some(p => !p.fresh) ? this.points : [];
    const n = all.length;
    if (!n && !this.whole.size) return null;
    const v = new DataView(new ArrayBuffer((n + this.whole.size) * BYTES));
    all.forEach((p, i) =>
      [p.x * 100, p.y * 100, p.h * 1000, p.age + (p.fresh ? 256 : 0)].forEach((n, k) =>
        v.setInt16(i * BYTES + k * 2, Math.round(n), true),
      ),
    );
    [...this.whole].forEach(([part, age], i) =>
      [part, 0, WHOLE, age].forEach((q, k) => v.setInt16((n + i) * BYTES + k * 2, q, true)),
    );
    return v.buffer;
  }
  load(data: unknown) {
    if (
      !(data instanceof ArrayBuffer) ||
      !data.byteLength ||
      data.byteLength % BYTES ||
      data.byteLength > (this.kind.most + 99) * BYTES
    )
      return false;
    const v = new DataView(data);
    const points: Point[] = [];
    const whole = new Map<number, number>();
    for (let o = 0; o < data.byteLength; o += BYTES) {
      const [x, y, h, mark] = [0, 2, 4, 6].map(k => v.getInt16(o + k, true));
      if (h === WHOLE) {
        if (x < 1 || x > 99 || y || mark < 0 || mark >= this.grown) return false;
        whole.set(x, mark);
        continue;
      }
      const p: Point = { x: x / 100, y: y / 100, h: h / 1000, fresh: mark >= 256, age: mark % 256 };
      const before = points.at(-1);
      if (
        !this.within(p.x, p.y) ||
        Math.abs(h) > 3142 ||
        mark < 0 ||
        mark >= 512 ||
        p.age > this.grown ||
        (!p.fresh && (!before || far(before, p) > LONG + 0.05))
      )
        return false;
      points.push(p);
    }
    this.points = points;
    this.whole = whole;
    return true;
  }
}
