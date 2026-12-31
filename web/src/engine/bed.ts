// The adjustable bed. Deck, mattress, sheets, and pillows bend together around two hinge lines, by the rule its asset was built and checked with
// (assets/bed-base-adjustable-king-black/bend.py). Only while it moves are the points worked out again.
import * as THREE from 'three/webgpu';
import { toThree } from './coords';
import type { Picker } from './picker';
import type { Sounds } from './sound';
import { moved } from './still';

/** at: the middle of the bed on the floor. hinge: height of the hinges. back, knees: where along the bed (head at +y) and how far, in degrees. */
export interface BedConfig {
  item: string;
  room: string;
  at: number[];
  turn: number;
  hinge: number;
  blend: number;
  grow: number;
  back: { y: number; most: number };
  knees: { y: number; most: number };
  parts: string[];
  remote: string[];
  chunk?: string;
}
interface Piece {
  mesh: THREE.Mesh;
  into: THREE.Matrix4;
  out: THREE.Matrix4;
  outN: THREE.Matrix3;
  p: Float32Array;
  n: Float32Array;
  at: THREE.BufferAttribute;
  normal: THREE.BufferAttribute;
}

const step = (t: number) => {
  t = Math.min(1, Math.max(0, t));
  return t * t * (3 - 2 * t);
};
const SECONDS = 9;
/** How much of its full travel the bed uses. The owner wants it to stop halfway, and to take just as long. */
const HALF = 0.5;

export class Bed {
  /** Where the bed goes, and where it is: 0 flat, 1 raised. */
  up = false;
  t = 0;
  private pieces: Piece[] = [];
  private frame = new THREE.Matrix4();
  private back = new THREE.Matrix4();
  readonly middle: THREE.Vector3;
  /** Set when the bed was moved to another place. */
  moved: THREE.Matrix4 | null = null;

  readonly cfg: BedConfig;
  constructor(
    cfg: BedConfig,
    meshes: THREE.Mesh[],
    private picker: Picker,
    private sounds: Sounds,
  ) {
    this.cfg = {
      ...cfg,
      back: { ...cfg.back, most: cfg.back.most * HALF },
      knees: { ...cfg.knees, most: cfg.knees.most * HALF },
    };
    // Bed axes: x across, y toward the head, z up. Three.js: x, z up, -y.
    this.frame.makeRotationY(THREE.MathUtils.degToRad(cfg.turn)).setPosition(toThree(cfg.at));
    this.back.copy(this.frame).invert();
    this.middle = toThree(cfg.at).add(new THREE.Vector3(0, 0.6, 0));
    for (const mesh of meshes) {
      mesh.updateWorldMatrix(true, false);
      const old = mesh.geometry;
      const g = old.clone();
      const P = old.getAttribute('position');
      const N = old.getAttribute('normal');
      const n = P.count;
      const v = new THREE.Vector3();
      const into = this.back.clone().multiply(mesh.matrixWorld);
      const out = into.clone().invert();
      const turn = new THREE.Matrix3().getNormalMatrix(into);
      const p = new Float32Array(n * 3);
      const q = new Float32Array(n * 3);
      for (let i = 0; i < n; i++) {
        v.fromBufferAttribute(P as any, i)
          .applyMatrix4(into)
          .toArray(p, i * 3);
        v.fromBufferAttribute(N as any, i)
          .applyMatrix3(turn)
          .normalize()
          .toArray(q, i * 3);
      }
      const at = new THREE.BufferAttribute(new Float32Array(n * 3), 3);
      const normal = new THREE.BufferAttribute(new Float32Array(n * 3), 3);
      at.setUsage(THREE.DynamicDrawUsage);
      normal.setUsage(THREE.DynamicDrawUsage);
      g.setAttribute('position', at);
      g.setAttribute('normal', normal);
      mesh.geometry = g;
      this.pieces.push({ mesh, into, out, outN: new THREE.Matrix3().getNormalMatrix(out), p, n: q, at, normal });
    }
    this.place();
    for (const { mesh } of this.pieces) {
      const g = mesh.geometry;
      g.computeBoundingSphere();
      g.boundingSphere!.radius += 0.9;
      g.boundingBox = null;
    }
  }

  /** Moves one point, given and returned in bed axes (x across, y up, z toward the foot). Returns how far the surface there turned. */
  private bend(p: { x: number; y: number; z: number }, back: number, knees: number) {
    const { cfg } = this;
    const along = -p.z;
    const h = p.y - cfg.hinge;
    let y = along;
    let z = p.y;
    let spun = 0;
    for (const [hinge, angle, side, grow] of [
      [cfg.back.y, back, 1, cfg.grow],
      [cfg.knees.y, knees, -1, cfg.grow * 0.5],
    ]) {
      if (!angle) continue;
      const w = cfg.blend + grow * Math.max(h, 0);
      const a = angle * step(0.5 + (side * (along - hinge)) / w);
      if (!a) continue;
      const d = along - hinge;
      const c = Math.cos(a);
      const s = Math.sin(a);
      y += d * c - side * h * s - d;
      z += side * d * s + h * c - h;
      spun += side * a;
    }
    p.y = z;
    p.z = -y;
    return spun;
  }
  get meshes() {
    return this.pieces.map(q => q.mesh);
  }
  private angles() {
    const k = step(this.t);
    return [
      THREE.MathUtils.degToRad(this.cfg.back.most) * k,
      THREE.MathUtils.degToRad(this.cfg.knees.most) * k,
    ] as const;
  }

  private place() {
    const [back, knees] = this.angles();
    const v = new THREE.Vector3();
    const m = new THREE.Vector3();
    for (const q of this.pieces) {
      const a = q.at.array as Float32Array;
      const b = q.normal.array as Float32Array;
      for (let i = 0; i < a.length; i += 3) {
        v.set(q.p[i], q.p[i + 1], q.p[i + 2]);
        const spun = this.bend(v, back, knees);
        const c = Math.cos(spun);
        const s = Math.sin(spun);
        const ny = q.n[i + 1];
        const nz = -q.n[i + 2];
        m.set(q.n[i], ny * c + nz * s, -(nz * c - ny * s))
          .applyMatrix3(q.outN)
          .normalize();
        v.applyMatrix4(q.out);
        a[i] = v.x;
        a[i + 1] = v.y;
        a[i + 2] = v.z;
        b[i] = m.x;
        b[i + 1] = m.y;
        b[i + 2] = m.z;
      }
      q.at.needsUpdate = q.normal.needsUpdate = true;
    }
  }
  /** Somebody ruffled the covers or makes the bed. change gets the points and normals of every part in bed axes, as they are when it lies flat, and writes new ones. */
  ruffle(change: (mesh: THREE.Mesh, p: Float32Array, n: Float32Array) => void) {
    for (const q of this.pieces) change(q.mesh, q.p, q.n);
    this.place();
    this.pieces.forEach(q => moved(q.mesh));
  }
  /** Where a spot that rests on the bed is now, such as the eyes of someone who lies there. */
  carry(rest: THREE.Vector3, to: THREE.Vector3) {
    const [back, knees] = this.angles();
    to.copy(rest).applyMatrix4(this.back);
    this.bend(to, back, knees);
    to.applyMatrix4(this.frame);
    return this.moved ? to.applyMatrix4(this.moved) : to;
  }

  get label() {
    return this.up ? 'Lower the bed' : 'Raise the bed';
  }
  press() {
    this.up = !this.up;
    this.sounds.play('click', this.middle);
  }

  /** True while it moves. */
  tick(dt: number) {
    const goal = this.up ? 1 : 0;
    this.sounds.hold(this.cfg.item, 'whirr', this.middle, this.t !== goal);
    if (this.t === goal) return false;
    this.t += Math.sign(goal - this.t) * Math.min(Math.abs(goal - this.t), dt / SECONDS);
    this.place();
    if (this.t === goal) for (const { mesh } of this.pieces) this.picker.refresh(mesh);
    return true;
  }
}
