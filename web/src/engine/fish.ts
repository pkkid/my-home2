// Fish in an aquarium. Each one drifts from place to place on its own, turns gently, and bends its body as it swims.
import * as THREE from 'three/webgpu';
import { tsl } from './tsl';
const { positionLocal, smoothstep, uniform, vec3 } = tsl;

interface Fish {
  object: THREE.Object3D;
  to: THREE.Vector3;
  yaw: number;
  pitch: number;
  speed: number;
  rush: number;
  rest: number;
  phase: number;
  beat: any;
  bend: any;
}
const EDGE = 0.045;
const RISE = 0.016;
const BITE = 0.03; // meters: how far they stay away from the glass, how close they come to the surface for food, and how near a bite has to be

export class Shoal {
  private fish: Fish[] = [];
  private lo = new THREE.Vector3();
  private hi = new THREE.Vector3();
  private keep: THREE.Box3[] = [];
  private seed = 7;
  private full: number;
  /** Something to eat in the water, in the same space as the fish. Whoever gets there takes it, and `gone` says so. */
  food: { at: THREE.Vector3; gone: boolean }[] = [];
  /** The top of the water, and how much room there is around the middle. */
  readonly water: THREE.Box3;
  /** objects: the fish. room: the water, in the space of their parent. keep: wood and stones to swim around. */
  constructor(objects: THREE.Object3D[], room: THREE.Box3, keep: THREE.Box3[]) {
    this.water = room.clone();
    this.full = room.max.y;
    this.lo.copy(room.min).addScalar(EDGE);
    this.hi.copy(room.max).addScalar(-EDGE);
    this.keep = keep.map(b => b.clone().expandByScalar(0.015));
    for (const object of objects) {
      const way = new THREE.Vector3(0, 0, 1).applyQuaternion(object.quaternion);
      const beat = uniform(0);
      const bend = uniform(0);
      const f: Fish = {
        object,
        to: this.spot(object.position),
        yaw: Math.atan2(way.x, way.z),
        pitch: 0,
        speed: 0.015,
        rush: 0,
        rest: this.chance() * 3,
        phase: this.chance() * 9,
        beat,
        bend,
      };
      this.fish.push(f);
      object.traverse(o => {
        const m = (o as THREE.Mesh).material as any;
        if (!m) return;
        const g = (o as THREE.Mesh).geometry;
        g.computeBoundingBox();
        const { min, max } = g.boundingBox!;
        const long = max.z - min.z;
        const back: any = smoothstep(max.z - long * 0.25, min.z, positionLocal.z);
        const wave: any = back
          .mul(back)
          .mul(positionLocal.z.div(long).mul(5).add(beat).sin())
          .mul(long * 0.1);
        m.positionNode = positionLocal.add(vec3(wave.add(back.mul(bend).mul(long * 0.35)), 0, 0));
      });
      object.rotation.order = 'YXZ';
    }
  }
  /** Lets the water stand lower by so much. The fish go down with it and never leave it. */
  lower(by: number) {
    const top = this.full - by;
    if (top === this.water.max.y) return;
    this.water.max.y = top;
    this.hi.y = top - EDGE;
    for (const f of this.fish) {
      f.object.position.y = Math.min(f.object.position.y, this.hi.y);
      f.to.y = Math.min(f.to.y, this.hi.y);
    }
  }
  private chance() {
    this.seed = (this.seed * 16807) % 2147483647;
    return this.seed / 2147483647;
  }
  private blocked(p: THREE.Vector3) {
    return this.keep.some(b => b.containsPoint(p));
  }
  /** A new place to go, mostly level and not too far. */
  private spot(from: THREE.Vector3) {
    const p = new THREE.Vector3();
    for (let i = 0; i < 12; i++) {
      p.set(
        this.lo.x + (this.hi.x - this.lo.x) * this.chance(),
        from.y + (this.chance() - 0.5) * 0.14,
        this.lo.z + (this.hi.z - this.lo.z) * this.chance(),
      ).clamp(this.lo, this.hi);
      if (!this.blocked(p) && p.distanceTo(from) > 0.12) break;
    }
    return p;
  }

  /** Goes for the nearest bite, each fish at its own pace, so that they do not move as one. */
  private hunt(f: Fish, food: { at: THREE.Vector3; gone: boolean }[]) {
    const mouth = new THREE.Vector3(Math.sin(f.yaw), 0, Math.cos(f.yaw)).multiplyScalar(0.012).add(f.object.position);
    let best: (typeof food)[0] | null = null;
    let far = Infinity;
    for (const q of food) {
      const d = q.at.distanceTo(mouth);
      if (!q.gone && d < far) {
        far = d;
        best = q;
      }
    }
    if (!best) return;
    if (far < BITE) {
      best.gone = true;
      f.rest = 0.3 + this.chance() * 0.9;
      f.rush = 0;
      f.to = this.spot(f.object.position);
      return;
    }
    if (f.rest <= 0) {
      f.to.copy(best.at).clamp(this.lo, this.hi);
      f.rush = Math.max(f.rush, 0.035 + 0.03 * Math.abs(Math.sin(f.phase)));
    }
  }

  tick(dt: number) {
    const way = new THREE.Vector3();
    const step = new THREE.Vector3();
    const food = this.food.filter(q => !q.gone);
    const top = this.hi.y;
    if (food.length) this.hi.y = this.water.max.y - RISE; // they come up to the surface for it
    for (const f of this.fish) {
      const p = f.object.position;
      if (food.length) this.hunt(f, food);
      way.subVectors(f.to, p);
      const far = way.length();
      if (far < 0.05 || this.blocked(f.to)) {
        f.to = this.spot(p);
        f.rest = this.chance() < 0.4 ? 1 + this.chance() * 4 : 0;
        f.rush = this.chance() < 0.12 ? 0.06 : 0;
      }
      f.rest -= dt;
      const goal = f.rest > 0 ? 0.004 : 0.022 + 0.014 * Math.sin(f.phase * 0.13) + f.rush;
      f.speed = THREE.MathUtils.damp(f.speed, goal, 1.6, dt);
      f.rush = Math.max(0, f.rush - dt * 0.03);
      let turn = Math.atan2(way.x, way.z) - f.yaw;
      turn = Math.atan2(Math.sin(turn), Math.cos(turn));
      const rate = THREE.MathUtils.clamp(turn * 1.4, -1.5, 1.5) * Math.min(1, 0.25 + f.speed * 25);
      f.yaw += rate * dt;
      f.pitch = THREE.MathUtils.damp(
        f.pitch,
        THREE.MathUtils.clamp(-way.y / Math.max(far, 0.05), -0.35, 0.35),
        1.2,
        dt,
      );
      step
        .set(Math.sin(f.yaw) * Math.cos(f.pitch), -Math.sin(f.pitch), Math.cos(f.yaw) * Math.cos(f.pitch))
        .multiplyScalar(f.speed * dt);
      p.add(step);
      if (this.blocked(p)) {
        p.sub(step);
        f.to = this.spot(p);
      }
      p.clamp(this.lo, this.hi);
      f.phase += dt * (2.5 + f.speed * 190);
      f.beat.value = f.phase;
      f.bend.value = THREE.MathUtils.damp(f.bend.value, -rate * 0.5, 3, dt);
      f.object.rotation.set(f.pitch, f.yaw + Math.sin(f.phase + 2) * 0.03, 0);
    }
    this.hi.y = top;
  }
}
