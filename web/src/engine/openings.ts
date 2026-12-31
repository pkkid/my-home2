// Everything that opens and closes: doors, sliding panels, lids, fridges, and ovens. Parts turn or slide around their own origin.
import * as THREE from 'three/webgpu';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { toThree } from './coords';
import { solid, type Solid } from './player';
import type { CoverConfig } from './covers';
import { Unfold } from './unfold';
import { WOES } from '../needs';

/** frames: the way of a part that follows a track, in even steps from closed to open: how far it moves back and up, how far it turns, and how long it is (pipeline/bl/sectional.py). */
export interface Part {
  object: string;
  type: string;
  axis: number[];
  travel: number;
  frames?: number[][];
}
/** say: what it is called. door: the doorway it hangs in. start: 1 for doors that begin open. into: the closet behind it. outdoors: daylight comes in.
 *  by: the buttons that work it, if the thing itself cannot be used. seconds: how long it takes. returns: it goes back up when it would close on somebody. cover: no door but a shade or a curtain. */
export interface OpeningConfig {
  id: string;
  say: string;
  room: string;
  start: number;
  parts: Part[];
  door?: string;
  outdoors?: boolean;
  into?: string;
  cover?: CoverConfig;
  chunk?: string;
  by?: string[];
  /** Light was baked without it. */
  unlit?: boolean;
  seconds?: number;
  returns?: boolean;
  /** Lower than the eyes and in a narrow place: it neither waits for a visitor nor stops one. */
  free?: boolean;
}

export const ease = (t: number) => t * t * (3 - 2 * t);
/** A motor: soft at both ends and steady in between. */
const steady = (t: number, soft = 0.12) => {
  const v = 1 / (1 - soft);
  const ramp = (x: number) => (v * x * x) / (2 * soft);
  return t < soft ? ramp(t) : t > 1 - soft ? 1 - ramp(1 - t) : v * (t - soft / 2);
};
const turn = new THREE.Quaternion();
const step = new THREE.Vector3();
const SIDE = new THREE.Vector3(1, 0, 0);

export class Opening {
  /** A glass door shows what is behind it. */
  clear = false;
  /** What unfolds, such as an umbrella, and its straps, which are gone while it is open. Closed, its cloth stops visitors. */
  readonly folds: Unfold[] = [];
  private straps: THREE.Object3D[] = [];
  private bundle: THREE.Object3D | null = null;
  private height = 0;
  /** It is slammed. */
  hasty = false;
  target: number;
  t: number;
  readonly solids: Solid[] = [];
  readonly parts: {
    object: THREE.Object3D;
    rest: THREE.Quaternion;
    at: THREE.Vector3;
    axis: THREE.Vector3;
    travel: number;
    slides: boolean;
    frames?: number[][];
  }[];
  constructor(
    readonly cfg: OpeningConfig,
    find: (n: string) => THREE.Object3D,
  ) {
    this.target = this.t = cfg.start;
    for (const p of cfg.parts)
      if (p.type === 'loosen') this.straps.push(find(p.object));
      else if (p.type === 'unfold') {
        const object = find(p.object);
        const meshes: THREE.Mesh[] = [];
        object.traverse(o => {
          if ((o as any).isMesh) meshes.push(o as THREE.Mesh);
        });
        if (!this.bundle) {
          this.bundle = new THREE.Object3D();
          this.bundle.matrixWorld.copy(object.matrixWorld);
          this.height = object.matrixWorld.elements[13];
          this.solids.push(solid(meshes, this.bundle));
        }
        this.folds.push(new Unfold(meshes, p.travel, !!this.folds.length));
      }
    this.parts = cfg.parts
      .filter(p => !['unfold', 'loosen', 'stay'].includes(p.type))
      .map(p => {
        const object = find(p.object);
        const slides = p.type === 'slide';
        const meshes: THREE.Mesh[] = [];
        object.traverse(o => {
          if (o.userData.role === 'glass') this.clear = true;
          if ((o as any).isMesh && !o.name.startsWith('hinge')) meshes.push(o as THREE.Mesh);
        });
        this.solids.push(solid(meshes, object));
        if (cfg.outdoors && p.type === 'hinge')
          seal(
            object,
            meshes.filter(m => !m.name.startsWith('handle')),
          );
        return {
          object,
          rest: object.quaternion.clone(),
          at: object.position.clone(),
          axis: toThree(p.axis).normalize(),
          travel: slides ? p.travel : THREE.MathUtils.degToRad(p.travel),
          slides,
          frames: p.frames,
        };
      });
    this.place();
  }
  get open() {
    return this.cfg.seconds ? steady(this.t) : ease(this.t);
  }
  get moving() {
    return this.t !== this.target;
  }
  get name() {
    return this.cfg.door ?? this.cfg.id;
  }
  owns(o: THREE.Object3D | null) {
    for (; o; o = o.parent) if (this.parts.some(p => p.object === o)) return true;
    return false;
  }

  place() {
    const k = this.open;
    for (const f of this.folds) f.place(k);
    for (const s of this.straps) s.visible = !this.t;
    if (this.bundle) this.bundle.matrixWorld.elements[13] = this.height + (this.t > 0.3 ? 1000 : 0);
    for (const p of this.parts) {
      if (p.frames) follow(p.object, p.frames, k, p.rest, p.at);
      else if (p.slides)
        p.object.position
          .copy(p.axis)
          .multiplyScalar(p.travel * k)
          .applyQuaternion(p.rest)
          .add(p.at);
      else p.object.quaternion.copy(p.rest).multiply(turn.setFromAxisAngle(p.axis, p.travel * k));
      p.object.updateMatrixWorld(true);
    }
  }
  /** Moves on. True when something changed. A door that would push into the visitor waits until they step back, or goes back up by itself. */
  tick(dt: number, blocked: (s: Solid) => boolean) {
    if (this.t === this.target) {
      this.hasty = false;
      return false;
    }
    const before = this.t;
    this.t +=
      Math.sign(this.target - this.t) *
      Math.min(
        Math.abs(this.target - this.t),
        (dt * (this.hasty ? WOES.relaxed.slam : 1)) / (this.cfg.seconds ?? (this.folds.length ? 1.7 : 0.85)),
      );
    this.place();
    if (!this.cfg.free && this.solids.some(blocked)) {
      this.t = before;
      this.place();
      if (this.cfg.returns && !this.target) this.target = 1;
      return false;
    }
    return true;
  }
}

/** Puts a part where it is after a share k of its way. */
function follow(o: THREE.Object3D, frames: number[][], k: number, rest: THREE.Quaternion, at: THREE.Vector3) {
  const f = k * (frames.length - 1);
  const i = Math.min(frames.length - 2, Math.floor(f));
  const a = frames[i];
  const b = frames[i + 1];
  const mid = (n: number) => a[n] + (b[n] - a[n]) * (f - i);
  o.position.copy(step.set(0, mid(1), -mid(0)).applyQuaternion(rest)).add(at);
  o.quaternion.copy(rest).multiply(turn.setFromAxisAngle(SIDE, THREE.MathUtils.degToRad(mid(2))));
  if (a.length > 3) o.scale.set(1, mid(3), 1);
}

/** Weatherstripping keeps the sun out of the gap around a real outside door. A slightly larger shadow does here. */
function seal(leaf: THREE.Object3D, meshes: THREE.Mesh[]) {
  const all = new THREE.Box3();
  const back = leaf.matrixWorld.clone().invert();
  const at = new THREE.Matrix4();
  for (const m of meshes) {
    m.geometry.computeBoundingBox();
    all.union(m.geometry.boundingBox!.clone().applyMatrix4(at.multiplyMatrices(back, m.matrixWorld)));
  }
  const w = all.max.x - all.min.x + 0.016;
  const h = all.max.y - all.min.y + 0.016;
  const deep = (all.max.z - all.min.z) * 0.4;
  const rim = 0.06;
  const strip = (x: number, y: number, sx: number, sy: number) =>
    new THREE.BoxGeometry(sx, sy, deep).translate(x, y, 0);
  const s = new THREE.Mesh(
    mergeGeometries([
      strip((rim - w) / 2, 0, rim, h),
      strip((w - rim) / 2, 0, rim, h),
      strip(0, (rim - h) / 2, w, rim),
      strip(0, (h - rim) / 2, w, rim),
    ])!,
    new THREE.MeshBasicNodeMaterial({ colorWrite: false, depthWrite: false }),
  );
  all.getCenter(s.position);
  s.castShadow = true;
  leaf.add(s);
}
