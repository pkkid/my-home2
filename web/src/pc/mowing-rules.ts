// The yard of the game Mow My Lawn as a raster, without any picture: what is grass, where the mower fits, and what it can cut from there.
// The yard itself comes from the measured house (tools/yard-map.mjs), so the game shows the real one. Meters of the house, turned into cells here.

type Point = number[];
interface Tree {
  at: Point;
  trunk: number;
  crown: number;
  dark: boolean;
}
export interface Yard {
  own: Point[];
  start: Point;
  woods: Point[];
  paved: { what: string; outline: Point[] }[];
  beds: Point[][];
  step: Point[];
  play: Point[];
  swing: { at: Point; turn: number; wide: number; deep: number };
  deck: Point[][];
  gazebo: Point[];
  umbrella: Point;
  roofs: { falls: string; outline: Point[] }[];
  chimney: Point[];
  skylight: Point[];
  shed: Point[];
  ramp: Point[];
  raised: Point[][];
  post: Point;
  trees: Tree[];
  shrubs: Tree[];
}
/** Cells to a meter, half the width of the mower, and half the width it cuts, in meters. A little wider than the real one, so that a yard is done in a few minutes. */
export const FINE = 6,
  BODY = 0.55,
  CUTS = 1.05;
export const GRASS = 1,
  PAVED = 2,
  SOLID = 3;
export const inside = (p: Point[], x: number, y: number) => {
  let on = false;
  for (let i = 0, j = p.length - 1; i < p.length; j = i++)
    if (p[i][1] > y !== p[j][1] > y && x < ((p[j][0] - p[i][0]) * (y - p[i][1])) / (p[j][1] - p[i][1]) + p[i][0])
      on = !on;
  return on;
};
/** How much room a tree or a shrub takes near the ground. */
export const stout = (t: Tree) => (t.trunk ? Math.min(1.1, 0.35 + t.trunk + t.crown * 0.03) : t.crown * 0.42);

export class Lawn {
  readonly yard: Yard;
  readonly x0: number;
  readonly y1: number;
  readonly w: number;
  readonly h: number;
  /** What every cell is: 0 is not ours. */
  readonly kind: Uint8Array;
  /** 1 where the middle of the mower can get to. */
  readonly open: Uint8Array;
  /** 1 for grass that it can cut. Only that counts. */
  readonly need: Uint8Array;
  /** 0, or how it was cut last. */
  readonly cut: Uint8Array;
  readonly total: number;
  left: number;
  private blade: [number, number][] = [];

  constructor(yard: Yard) {
    this.yard = yard;
    const X = yard.own.map(p => p[0]);
    const Y = yard.own.map(p => p[1]);
    this.x0 = Math.min(...X);
    this.y1 = Math.max(...Y);
    const w = (this.w = Math.ceil((Math.max(...X) - this.x0) * FINE));
    const h = (this.h = Math.ceil((this.y1 - Math.min(...Y)) * FINE));
    const kind = (this.kind = new Uint8Array(w * h));
    this.fill(yard.own, GRASS);
    for (const p of yard.paved) this.fill(p.outline, PAVED);
    for (const b of yard.beds) this.fill(b, SOLID);
    this.fill(yard.step, GRASS);
    for (const p of [
      ...yard.deck,
      yard.play,
      ...yard.roofs.map(r => r.outline),
      yard.chimney,
      yard.shed,
      yard.ramp,
      ...yard.raised,
    ])
      this.fill(p, SOLID);
    this.fill([[-1e3, 1e3], ...yard.woods, [1e3, 1e3]], SOLID);
    for (const t of [...yard.trees, ...yard.shrubs]) this.round(t.at, stout(t), SOLID);
    this.round(yard.post, 0.2, SOLID);
    // Where it fits: no solid cell within half its width. Then everything that can be reached from the shed.
    const r = BODY * FINE;
    const wide = this.disc(r);
    const fits = new Uint8Array(w * h).fill(1);
    for (let j = 0; j < h; j++)
      for (let i = 0; i < w; i++) {
        const k = kind[j * w + i];
        if (k === GRASS || k === PAVED) continue;
        if (
          i > 0 &&
          i < w - 1 &&
          j > 0 &&
          j < h - 1 &&
          [1, -1, w, -w].every(d => {
            const q = kind[j * w + i + d];
            return q === 0 || q === SOLID;
          })
        ) {
          fits[j * w + i] = 0;
          continue;
        }
        for (const [a, b] of wide)
          if (i + a >= 0 && i + a < w && j + b >= 0 && j + b < h) fits[(j + b) * w + i + a] = 0;
      }
    for (let j = 0; j < h; j++)
      for (let i = 0; i < w; i++) if (i < r || j < r || i >= w - r || j >= h - r) fits[j * w + i] = 0;
    this.open = new Uint8Array(w * h);
    const [sx, sy] = this.cell(yard.start);
    const list = [Math.floor(sy) * w + Math.floor(sx)];
    if (fits[list[0]]) this.open[list[0]] = 1;
    else list.pop();
    while (list.length) {
      const q = list.pop()!;
      for (const d of [1, -1, w, -w])
        if (fits[q + d] && !this.open[q + d]) {
          this.open[q + d] = 1;
          list.push(q + d);
        }
    }
    this.blade = this.disc(CUTS * FINE);
    this.need = new Uint8Array(w * h);
    this.cut = new Uint8Array(w * h);
    let n = 0;
    for (let j = 0; j < h; j++)
      for (let i = 0; i < w; i++) {
        if (!this.open[j * w + i]) continue;
        for (const [a, b] of this.blade) {
          const q = (j + b) * w + i + a;
          if (i + a >= 0 && i + a < w && j + b >= 0 && j + b < h && kind[q] === GRASS && !this.need[q]) {
            this.need[q] = 1;
            n++;
          }
        }
      }
    this.total = this.left = n;
  }
  private disc(r: number) {
    const all: [number, number][] = [];
    const n = Math.floor(r);
    for (let b = -n; b <= n; b++) for (let a = -n; a <= n; a++) if (a * a + b * b <= r * r) all.push([a, b]);
    return all;
  }
  /** A place of the house, in cells. North, the back yard, is up. */
  cell([x, y]: Point): [number, number] {
    return [(x - this.x0) * FINE, (this.y1 - y) * FINE];
  }
  private fill(p: Point[], what: number) {
    const q = p.map(c => this.cell(c));
    const { w, h, kind } = this;
    const lo = (a: number) => Math.max(0, Math.floor(Math.min(...q.map(c => c[a]))));
    const hi = (a: number, most: number) => Math.min(most, Math.ceil(Math.max(...q.map(c => c[a]))));
    for (let j = lo(1); j < hi(1, h); j++)
      for (let i = lo(0); i < hi(0, w); i++)
        if (inside(q, i + 0.5, j + 0.5) && (what === GRASS || kind[j * w + i])) kind[j * w + i] = what;
  }
  private round(at: Point, r: number, what: number) {
    const [x, y] = this.cell(at);
    const { w, h, kind } = this;
    r *= FINE;
    for (let j = Math.max(0, Math.floor(y - r)); j < Math.min(h, y + r); j++)
      for (let i = Math.max(0, Math.floor(x - r)); i < Math.min(w, x + r); i++)
        if ((i + 0.5 - x) ** 2 + (j + 0.5 - y) ** 2 <= r * r && kind[j * w + i]) kind[j * w + i] = what;
  }

  fits(x: number, y: number) {
    const i = Math.floor(x);
    const j = Math.floor(y);
    return i >= 0 && j >= 0 && i < this.w && j < this.h && this.open[j * this.w + i] === 1;
  }
  /** Cuts everything under the mower. how: 1 or more, which way it drives. Returns how many cells of long grass fell, and calls back for every cell that looks different now. */
  mow(x: number, y: number, how: number, changed?: (q: number) => void) {
    const i = Math.floor(x);
    const j = Math.floor(y);
    const { w, h, cut, need } = this;
    let fell = 0;
    for (const [a, b] of this.blade) {
      if (i + a < 0 || i + a >= w || j + b < 0 || j + b >= h) continue;
      const q = (j + b) * w + i + a;
      if (!need[q] || cut[q] === how) continue;
      if (!cut[q]) {
        fell++;
        this.left--;
      }
      cut[q] = how;
      changed?.(q);
    }
    return fell;
  }
  /** Takes away tufts too small to go back for. Returns how many cells fell. */
  tidy(most: number, how: number, changed?: (q: number) => void) {
    const { w, h, cut, need } = this;
    const seen = new Uint8Array(w * h);
    let fell = 0;
    for (let q = 0; q < w * h; q++) {
      if (!need[q] || cut[q] || seen[q]) continue;
      const all = [q];
      seen[q] = 1;
      for (let k = 0; k < all.length; k++)
        for (const d of [1, -1, w, -w]) {
          const n = all[k] + d;
          if (n >= 0 && n < w * h && need[n] && !cut[n] && !seen[n]) {
            seen[n] = 1;
            all.push(n);
          }
        }
      if (all.length <= most)
        for (const n of all) {
          cut[n] = how;
          this.left--;
          fell++;
          changed?.(n);
        }
    }
    return fell;
  }
  /** The nearest long grass. */
  nearest(x: number, y: number): [number, number] | null {
    let best = -1;
    let least = Infinity;
    const { w } = this;
    for (let q = 0; q < this.cut.length; q++)
      if (this.need[q] && !this.cut[q]) {
        const d = ((q % w) - x) ** 2 + (Math.floor(q / w) - y) ** 2;
        if (d < least) {
          least = d;
          best = q;
        }
      }
    return best < 0 ? null : [best % w, Math.floor(best / w)];
  }
}
