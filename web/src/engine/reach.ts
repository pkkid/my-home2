// Which part of our own lawn the mower can get to at all. Only that counts when the page says how much is mown.
import * as THREE from 'three/webgpu';
import { shove, type Solid } from './player';

const STEP = 0.4;
const BODY = 0.43;
const CUTS = 0.55;
const CLIMB = 0.16; // meters: the raster of the search, half the width of the mower, half the width it mows, and the highest edge between two places of the raster

/** Looks around the yard from a place in the open, a little in every frame. */
export class Reach {
  /** Places the mower can stand at: x and y of the house, again and again. */
  readonly spots: number[] = [];
  done = false;
  private queue: [number, number, number][] = [];
  private seen = new Set<number>();
  private ray = new THREE.Ray(new THREE.Vector3(), new THREE.Vector3(0, -1, 0));
  private a = new THREE.Vector3();
  private b = new THREE.Vector3();
  private fix = new THREE.Vector3();
  private box = new THREE.Box2();

  constructor(
    private solids: Solid[],
    private own: number[][],
    start: number[],
  ) {
    for (const p of own) this.box.expandByPoint(new THREE.Vector2(p[0], p[1]));
    this.box.expandByScalar(2);
    for (let far = 0; far < 6 && !this.queue.length; far++)
      for (let k = 0; k < 12; k++) {
        const x = start[0] + Math.cos(k * 0.5236) * far;
        const y = start[1] + Math.sin(k * 0.5236) * far;
        const z = this.ground(x, y, 1.5);
        if (z !== null && this.fits(x, y, z)) {
          this.add(Math.round(x / STEP), Math.round(y / STEP), z);
          break;
        }
      }
    if (!this.queue.length) this.done = true;
  }
  private ground(x: number, y: number, from: number) {
    this.ray.origin.set(x, from, -y);
    let z = -Infinity;
    for (const s of this.solids)
      if (!s.object) {
        const h = s.bvh.raycastFirst(this.ray, THREE.DoubleSide, 0, 6);
        if (h) z = Math.max(z, h.point.y);
      }
    return z > -Infinity ? z : null;
  }
  private fits(x: number, y: number, z: number) {
    this.a.set(x, z + 0.18 + BODY, -y);
    this.b.copy(this.a).setY(this.a.y + 0.2);
    return !this.solids.some(s => !s.object && shove(s, this.a, this.b, BODY, this.fix));
  }
  private add(i: number, j: number, z: number) {
    const key = (i + 2000) * 5000 + j + 2000;
    if (this.seen.has(key)) return;
    this.seen.add(key);
    this.queue.push([i, j, z]);
  }

  /** Goes on for so many milliseconds. */
  tick(ms: number) {
    for (const t0 = performance.now(); this.queue.length && performance.now() - t0 < ms; ) {
      const [i, j, near] = this.queue.pop()!;
      const x = i * STEP;
      const y = j * STEP;
      if (!this.box.containsPoint(new THREE.Vector2(x, y))) continue;
      const z = this.ground(x, y, near + 0.5);
      if (z === null || Math.abs(z - near) > CLIMB || !this.fits(x, y, z)) {
        this.seen.delete((i + 2000) * 5000 + j + 2000);
        if (z !== null && Math.abs(z - near) <= CLIMB) this.seen.add((i + 2000) * 5000 + j + 2000);
        continue;
      } // too high from here may still be all right from another side
      this.spots.push(x, y);
      for (const [u, v] of [
        [1, 0],
        [-1, 0],
        [0, 1],
        [0, -1],
      ])
        this.add(i + u, j + v, z);
    }
    this.done = !this.queue.length;
    return this.done;
  }

  private marked = 0;
  /** Marks the cells of a raster that it can mow and that are ours, for so many milliseconds. Says whether it is through. */
  mark(
    cells: Uint8Array,
    nx: number,
    area: number[],
    cell: number,
    open: (x: number, y: number) => boolean,
    ms: number,
  ) {
    const r = Math.ceil(CUTS / cell);
    const ny = cells.length / nx;
    for (
      const t0 = performance.now();
      this.marked < this.spots.length && performance.now() - t0 < ms;
      this.marked += 2
    ) {
      const i0 = Math.floor((this.spots[this.marked] - area[0]) / cell);
      const j0 = Math.floor((this.spots[this.marked + 1] - area[1]) / cell);
      for (let j = Math.max(0, j0 - r); j <= Math.min(ny - 1, j0 + r); j++)
        for (let i = Math.max(0, i0 - r); i <= Math.min(nx - 1, i0 + r); i++) {
          const q = j * nx + i;
          if (cells[q] || (i - i0) ** 2 + (j - j0) ** 2 > r * r) continue;
          const x = area[0] + (i + 0.5) * cell;
          const y = area[1] + (j + 0.5) * cell;
          if (open(x, y) && inside(this.own, x, y)) cells[q] = 1;
        }
    }
    return this.marked >= this.spots.length;
  }
}
const inside = (p: number[][], x: number, y: number) => {
  let on = false;
  for (let i = 0, j = p.length - 1; i < p.length; j = i++)
    if (p[i][1] > y !== p[j][1] > y && x < ((p[j][0] - p[i][0]) * (y - p[i][1])) / (p[j][1] - p[i][1]) + p[i][0])
      on = !on;
  return on;
};
