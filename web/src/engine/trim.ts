// Mowing forgives (owner). Along anything the mower cannot drive on, the grass is cut along by itself, as if somebody had gone over it with a trimmer, and small tufts between
// mown grass go too. Both are ordinary strips, so everybody sees them and the service keeps them like those of the mower.
import * as THREE from 'three/webgpu';
import { GRASS } from '../../server/lawn';
import { pieces, type Cut } from './cut';
import type { Grass } from './grass';
import { shove, type Solid } from './player';

const EVERY = 0.2;
const NEAR = GRASS.half;
const FAR = 1.5;
const SIDE = GRASS.half * 2 - 0.05;
const STEP = 0.1;
const OUT = 0.45;
const SLIM = 0.05; // meters: how often it looks to both sides, from how near to how far, how far beside the mower a strip lies at most, how finely, how much farther a strip goes at its ends, and the half width of the feeler
const TUFT = 0.5;
const LOOK = 2.4;
const PAUSE = 0.8; // tufts up to so many square meters, within so many meters around the mower, looked for every so many seconds
interface Around {
  solids: Solid[];
  fences: Solid[];
  self: Solid;
  grass: Grass;
  cut: Cut;
  renderer: THREE.WebGPURenderer;
}

export class Trimmer {
  /** What it cut, for the others: x, y, heading, and 1 at the start of a run, again and again. */
  readonly told: number[] = [];
  private runs: { x: number; y: number; h: number; side: number }[][] = [[], []];
  private last: number[] | null = null;
  private since = 0;
  private a = new THREE.Vector3();
  private b = new THREE.Vector3();
  private fix = new THREE.Vector3();

  /** Whether something the mower cannot drive through is there. z: the ground under the mower. */
  private solid(w: Around, x: number, y: number, z: number) {
    if (w.grass.open(x, y)) z = w.grass.height(x, y);
    this.a.set(x, z + 0.24, -y);
    this.b.copy(this.a).setY(z + 0.6);
    return [...w.solids, ...w.fences].some(s => s !== w.self && shove(s, this.a, this.b, SLIM, this.fix));
  }

  /** The mower stands here with its blades down. */
  pass(w: Around, x: number, y: number, z: number, h: number, dt: number) {
    const far = this.last ? Math.hypot(x - this.last[0], y - this.last[1]) : Infinity;
    if (far > EVERY) {
      if (far > 1) this.stop(w);
      this.last = [x, y];
      const cx = Math.cos(h);
      const cy = Math.sin(h);
      for (const [i, s] of [1, -1].entries()) {
        let d = NEAR;
        for (; d <= FAR + 0.01; d += STEP) if (this.solid(w, x + cx * d * s, y + cy * d * s, z)) break;
        const run = this.runs[i];
        if (d > FAR + 0.01) {
          this.end(w, i);
          continue;
        }
        const c = Math.min(d + 0.05, SIDE);
        const before = run.at(-1);
        run.push({ x: x + cx * c * s, y: y + cy * c * s, h, side: s });
        if (before && Math.hypot(run.at(-1)!.x - before.x, run.at(-1)!.y - before.y) > 0.9) {
          run.pop();
          this.end(w, i);
        } else if (run.length >= 7) this.end(w, i, true);
      }
    }
    if ((this.since += dt) > PAUSE) {
      this.since = 0;
      this.tufts(w, x, y);
    }
  }
  /** The blades went up. */
  stop(w: Around) {
    for (const i of [0, 1]) this.end(w, i);
    this.last = null;
  }

  /** Cuts one run. on: it goes on after this. */
  private end(w: Around, i: number, on = false) {
    const run = this.runs[i];
    if (!run.length) return;
    const p = run[0];
    const q = run.at(-1)!;
    const n: number[] = [];
    const ahead = (o: typeof p, k: number) => [o.x + Math.sin(o.h) * k, o.y - Math.cos(o.h) * k, o.h];
    // It may drive backward: outward is away from the other end
    const way = run.length > 1 ? Math.sign((q.x - p.x) * Math.sin(p.h) - (q.y - p.y) * Math.cos(p.h)) || 1 : 1;
    n.push(...ahead(p, -OUT * way), 1);
    for (const o of run) n.push(o.x, o.y, o.h, 0);
    n.push(...ahead(q, OUT * way), 0);
    this.cut(w, n);
    this.runs[i] = on ? [q] : [];
  }
  private cut(w: Around, n: number[]) {
    const r = n.map((v, k) =>
      k % 4 === 2 ? Math.round(Math.atan2(Math.sin(v), Math.cos(v)) * 1000) / 1000 : Math.round(v * 100) / 100,
    );
    w.cut.mow(w.renderer, pieces(GRASS, r, null).all);
    if (this.told.length > 4000) this.told.length = 0;
    this.told.push(...r);
  }

  /** Finds what was left standing between mown grass, too small to go back for. */
  private tufts(w: Around, x: number, y: number) {
    const { cut, grass } = w;
    const { cell } = cut.raster;
    const n = Math.round((LOOK * 2) / cell);
    const x0 = Math.floor((x - LOOK) / cell) * cell + cell / 2;
    const y0 = Math.floor((y - LOOK) / cell) * cell + cell / 2;
    const long = new Uint8Array(n * n);
    const at = (q: number) => [x0 + (q % n) * cell, y0 + Math.floor(q / n) * cell];
    const open = new Uint8Array(n * n);
    for (let q = 0; q < n * n; q++) {
      const [u, v] = at(q);
      if (grass.open(u, v)) {
        open[q] = 1;
        if (!cut.isShort(u, v)) long[q] = 1;
      }
    }
    for (let q = 0; q < n * n; q++) {
      if (long[q] !== 1) continue;
      const all = [q];
      long[q] = 2;
      let short = 0;
      let edge = 0;
      let out = false;
      for (let k = 0; k < all.length; k++) {
        const c = all[k];
        const i = c % n;
        if (!i || i === n - 1 || c < n || c >= n * (n - 1)) {
          out = true;
          continue;
        }
        for (const d of [1, -1, n, -n]) {
          const o = c + d;
          if (long[o] === 1) {
            long[o] = 2;
            all.push(o);
          } else if (!long[o]) {
            edge++;
            if (open[o]) short++;
          }
        }
      }
      if (out || all.length * cell * cell > TUFT || short < edge * 0.3) continue;
      const P = all.map(at);
      const X = P.map(p => p[0]);
      const Y = P.map(p => p[1]);
      const a = [Math.min(...X), Math.min(...Y)];
      const b = [Math.max(...X), Math.max(...Y)];
      const lies = b[0] - a[0] > b[1] - a[1];
      const k = lies ? 0 : 1;
      const wide = b[1 - k] - a[1 - k];
      const rows = Math.max(1, Math.ceil((wide + cell) / (GRASS.half * 2)));
      for (let r = 0; r < rows; r++) {
        const across = a[1 - k] + (wide * (r + 0.5)) / rows;
        const h = lies ? Math.PI / 2 : Math.PI;
        const end = (v: number) => (lies ? [v, across] : [across, v]);
        this.cut(w, [...end(a[k] - cell), h, 1, ...end(b[k] + cell), h, 0]);
      }
    }
  }
}
