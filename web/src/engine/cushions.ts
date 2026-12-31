// Sofas and padded armchairs give way under whoever sits down, and come back slowly once they are up. The seat stays part of its room, with its light map: only its
// points move, and only while something changes. Everything around the spot follows one smooth field, so seams, the cushions behind, and pillows keep touching each other.
import * as THREE from 'three/webgpu';
import type { Seat } from './player';
import { moved } from './still';

/** deep: how far a seat sinks, in meters. wide, long: half the size of the hollow, across and along. ahead: how far in front of the eyes its middle is. */
interface Give {
  deep: number;
  wide: number;
  long: number;
  ahead: number;
}
const SOFT: [RegExp, Give][] = [
  [/(^|-)sofa(-\d+)?$/, { deep: 0.042, wide: 0.36, long: 0.44, ahead: 0.06 }],
  [/^chaise$/, { deep: 0.028, wide: 0.36, long: 0.5, ahead: 0.36 }],
  [/^bean-bag$/, { deep: 0.06, wide: 0.42, long: 0.46, ahead: 0 }],
  [/^massage-chair$/, { deep: 0.014, wide: 0.3, long: 0.36, ahead: 0.06 }],
  [/^porch-chair/, { deep: 0.018, wide: 0.27, long: 0.3, ahead: 0.02 }],
];
const THICK = 0.17;
const FLAT = 0.1;
const OVER = 0.55; // how far down the filling gives, and above the seat: up to where all of it follows, and where nothing does any more
const WAIT = 0.4;
const IN = 4.2;
const QUICK = 1.5;
const SLOW = 0.42; // seconds until somebody has sat down, and how fast it goes in and comes back: most of it soon, the rest slowly

const soft = (k: number) => {
  k = Math.min(1, Math.max(0, k));
  return k * k * (3 - 2 * k);
};

/** The points of one shape that move with any seat of a sofa. */
interface Piece {
  mesh: THREE.Mesh;
  at: THREE.BufferAttribute | THREE.InterleavedBufferAttribute;
  normal: THREE.BufferAttribute | THREE.InterleavedBufferAttribute | null;
  index: Uint32Array;
  rest: Float32Array;
  ways: Float32Array;
  /** For every seat and point: how far down, and how the surface tips. */
  gives: Float32Array[];
  up: THREE.Vector3;
  tips: THREE.Matrix3;
}
interface Hollow {
  seat: Seat;
  eye: number;
  mid: THREE.Vector3;
  way: THREE.Vector3;
  give: Give;
  k: number;
  users: number;
  since: number;
}

class Soft {
  private hollows: Hollow[] = [];
  private pieces: Piece[] | null = null;
  private learning: Generator<void> | null = null;
  busy = false;
  constructor(
    readonly item: string,
    seats: Seat[],
    give: Give,
    private meshes: THREE.Mesh[],
    private shades: THREE.Mesh[],
    private top: (p: THREE.Vector3) => number | null,
  ) {
    for (const seat of seats) {
      const way = seat.way.clone().setY(0).normalize();
      this.hollows.push({
        seat,
        eye: seat.eye.y,
        mid: seat.eye.clone().addScaledVector(way, give.ahead),
        way,
        give,
        k: 0,
        users: 0,
        since: 0,
      });
    }
  }
  press(seat: Seat, on: boolean) {
    const h = this.hollows.find(h => h.seat === seat);
    if (!h) return;
    h.users = Math.max(0, h.users + (on ? 1 : -1));
    h.since = 0;
    this.busy = true;
    if (on && !this.pieces) {
      this.pieces = [];
      this.learning = this.learn();
    }
  }

  /** How far down a place is when somebody sits there, from 0 to 1. */
  private field(h: Hollow, x: number, y: number, z: number) {
    const dx = x - h.mid.x;
    const dz = z - h.mid.z;
    const a = (dx * h.way.x + dz * h.way.z) / h.give.long;
    const s = (dz * h.way.x - dx * h.way.z) / h.give.wide;
    const r = (Math.abs(a) ** 2.6 + Math.abs(s) ** 2.6) ** (1 / 2.6);
    if (r >= 1) return 0;
    const up = y - h.mid.y;
    return (
      soft((1 - r) / 0.72) * (up < 0 ? soft(1 + up / THICK) : up < FLAT ? 1 : soft(1 - (up - FLAT) / (OVER - FLAT)))
    );
  }
  private near(h: Hollow, box: THREE.Box3) {
    return (
      box.max.y > h.mid.y - THICK &&
      box.min.y < h.mid.y + OVER &&
      Math.hypot(
        Math.max(box.min.x - h.mid.x, 0, h.mid.x - box.max.x),
        Math.max(box.min.z - h.mid.z, 0, h.mid.z - box.max.z),
      ) < Math.max(h.give.long, h.give.wide)
    );
  }

  /** Finds the points around every seat, when somebody sits down for the first time. A little in every frame, because there are many. */
  private *learn(): Generator<void> {
    for (const h of this.hollows) {
      const y = this.top(h.mid.clone().setY(h.eye - 0.3));
      h.mid.y = y !== null && y > h.eye - 1 ? y : h.eye - 0.72;
    }
    const p = new THREE.Vector3();
    const n = new THREE.Vector3();
    const box = new THREE.Box3();
    const e = 0.004;
    for (const mesh of [...this.meshes, ...this.shades]) {
      const g = mesh.geometry;
      const at = g.getAttribute('position') as Piece['at'];
      const normal = (g.getAttribute('normal') ?? null) as Piece['normal'];
      const m = mesh.matrixWorld;
      if (!g.boundingBox) g.computeBoundingBox();
      box.copy(g.boundingBox!).applyMatrix4(m);
      const some = this.hollows.map(h => this.near(h, box));
      if (!some.includes(true)) continue;
      const index: number[] = [];
      const rest: number[] = [];
      const ways: number[] = [];
      const gives: number[][] = this.hollows.map(() => []);
      const turn = new THREE.Matrix3().setFromMatrix4(m);
      for (let i = 0; i < at.count; i++) {
        if (i % 256 === 255) yield;
        p.fromBufferAttribute(at, i).applyMatrix4(m);
        const all = this.hollows.map((h, k) => (some[k] ? this.field(h, p.x, p.y, p.z) : 0));
        if (!all.some(v => v > 1e-3)) continue;
        index.push(i);
        rest.push(at.getX(i), at.getY(i), at.getZ(i));
        if (normal) {
          n.fromBufferAttribute(normal, i).applyMatrix3(turn).normalize();
          ways.push(n.x, n.y, n.z);
        }
        this.hollows.forEach((h, k) => {
          const v = all[k];
          gives[k].push(
            v,
            normal && v ? (this.field(h, p.x + e, p.y, p.z) - this.field(h, p.x - e, p.y, p.z)) / (2 * e) : 0,
            normal && v ? (this.field(h, p.x, p.y + e, p.z) - this.field(h, p.x, p.y - e, p.z)) / (2 * e) : 0,
            normal && v ? (this.field(h, p.x, p.y, p.z + e) - this.field(h, p.x, p.y, p.z - e)) / (2 * e) : 0,
          );
        });
      }
      if (index.length)
        this.pieces!.push({
          mesh,
          at,
          normal,
          index: Uint32Array.from(index),
          rest: Float32Array.from(rest),
          ways: Float32Array.from(ways),
          gives: gives.map(v => Float32Array.from(v)),
          up: new THREE.Vector3(0, 1, 0).applyMatrix3(turn.clone().invert()),
          tips: turn.clone().transpose(),
        });
    }
  }

  /** How far down the surface is at a place. */
  sag(p: THREE.Vector3, y: number) {
    let d = 0;
    for (const h of this.hollows) if (h.k > 0) d += h.k * h.give.deep * this.field(h, p.x, y, p.z);
    return d;
  }

  /** True while it moves. */
  tick(dt: number) {
    if (!this.busy) return false;
    if (this.learning) {
      for (const t = performance.now(); performance.now() - t < 3; )
        if (this.learning.next().done) {
          this.learning = null;
          break;
        }
      if (this.learning) return false;
    }
    let still = true;
    for (const h of this.hollows) {
      h.since += dt;
      const goal = h.users ? 1 : 0;
      if (h.k === goal) continue;
      still = false;
      if (goal && h.since < WAIT) continue;
      h.k +=
        (goal - h.k) * (1 - Math.exp(-dt * (goal ? IN : h.k > 0.35 ? QUICK : SLOW + (h.k * (QUICK - SLOW)) / 0.35)));
      if (Math.abs(goal - h.k) < 0.006) h.k = goal;
      h.seat.eye.y = h.eye - h.k * h.give.deep;
    }
    this.place();
    this.busy = !still;
    return true;
  }
  private place() {
    const v = new THREE.Vector3();
    for (const { mesh, at, normal, index, rest, ways, gives, up, tips } of this.pieces ?? []) {
      for (let i = 0; i < index.length; i++) {
        let d = 0;
        let x = 0;
        let y = 0;
        let z = 0;
        this.hollows.forEach((h, k) => {
          if (!h.k) return;
          const q = gives[k];
          const s = h.k * h.give.deep;
          d += s * q[i * 4];
          x += s * q[i * 4 + 1];
          y += s * q[i * 4 + 2];
          z += s * q[i * 4 + 3];
        });
        at.setXYZ(index[i], rest[i * 3] - up.x * d, rest[i * 3 + 1] - up.y * d, rest[i * 3 + 2] - up.z * d);
        if (normal) {
          const ny = ways[i * 3 + 1] / (1 - y);
          v.set(ways[i * 3] + x * ny, ny, ways[i * 3 + 2] + z * ny)
            .applyMatrix3(tips)
            .normalize();
          normal.setXYZ(index[i], v.x, v.y, v.z);
        }
      }
      for (const a of new Set(
        [at, normal].map(
          a =>
            a &&
            ((a as THREE.InterleavedBufferAttribute).isInterleavedBufferAttribute
              ? (a as THREE.InterleavedBufferAttribute).data
              : (a as THREE.BufferAttribute)),
        ),
      ))
        if (a) {
          // only the stretch with these points goes to the graphics card
          const size = (a as THREE.InterleavedBuffer).stride ?? (a as THREE.BufferAttribute).itemSize;
          const first = index[0];
          const last = index[index.length - 1];
          a.clearUpdateRanges();
          a.addUpdateRange(first * size, (last - first + 1) * size);
          a.needsUpdate = true;
        }
      moved(mesh);
    }
  }
}

export class Cushions {
  private all: Soft[] = [];
  /** Off for visitors who asked for less motion. */
  rest = false;
  /** top: the height of what is below a place. */
  constructor(private top: (p: THREE.Vector3) => number | null) {}
  /** Somewhere to sit. meshes: what it is made of, with its pillows. shades: the joined shadows of its room. */
  add(item: string, seats: Seat[], meshes: THREE.Mesh[], shades: THREE.Mesh[]) {
    const give = SOFT.find(([fits]) => fits.test(item))?.[1];
    if (give) this.all.push(new Soft(item, seats, give, meshes, shades, this.top));
  }
  /** Somebody sat down there, or got up: this visitor or another one. */
  press(seat: Seat, on: boolean) {
    if (!this.rest) for (const s of this.all) s.press(seat, on);
  }
  /** How far down a seat is at a place, so that whoever sits there goes down with it. */
  sag = (p: THREE.Vector3, y: number) => {
    let d = 0;
    for (const s of this.all) d += s.sag(p, y);
    return d;
  };
  /** True while something moves. */
  tick(dt: number) {
    let any = false;
    for (const s of this.all) if (s.tick(dt)) any = true;
    return any;
  }
}
