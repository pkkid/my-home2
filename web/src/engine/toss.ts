// What a visitor threw: it flies, tumbles, and bounces off whatever it meets. A can rolls and lies still on its side, a ball rolls longer, a flying ring glides and lies down flat, and everything else
// slides a little and lies down on its largest side. The visitor who threw it works this out, and the others are told where it is.
import * as THREE from 'three/webgpu';
import type { Picker, Seen } from './picker';

const G = 9.81;
const STEP = 1 / 120;
const UP = new THREE.Vector3(0, 1, 0);
const DOWN = new THREE.Vector3(0, -1, 0);
const SOFT = /lawn|grass|soil|mulch|rug|carpet|fabric|velvet|leather|cushion|bedding|linen|curtain/;
const q = new THREE.Quaternion();
const ray = new THREE.Ray();
const way = new THREE.Vector3();
const tip = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(1, 0, 0), Math.PI / 2);
/** How a can lies on its side, turned like this. */
export const onSide = (yaw: number, out: THREE.Quaternion) => out.setFromAxisAngle(UP, yaw).multiply(tip);

/** One way in which a thing can lie. state: its number, as in throws.ts. half: half its size then, along its own width, up, and along its depth. tip: how it is turned, before its turn around the upright axis. */
export interface Pose {
  state: number;
  half: number[];
  tip: THREE.Quaternion;
}
/** A thing that is not round, and all ways in which it can come to rest. soft: a pillow or a cloth bag. */
export interface Box {
  poses: Pose[];
  soft: boolean;
}
const TURNS = 9; // how fast a thing falls over once it is on the floor, in radians a second. Faster looks like a jump

/** What comes first along the way. */
export const nearest = (a: Seen | null, b?: Seen | null) => (b && (!a || b.distance < a.distance) ? b : a);

export class Toss {
  /** The middle of the can, how it is turned, and whether it lies still. */
  readonly turn = new THREE.Quaternion();
  done = false;
  lost = false;
  yaw = 0;
  private spin: THREE.Vector3;
  private low = false;
  /** It lies in the grass, and long blades carry it. */
  private sunk = false;
  private age = 0;
  private left = 0;
  private roll = 0;
  private stuck = 0;
  /** r, high: its size. hit: called when it strikes something, with how hard, from 0 to 1, and whether that was soft. */
  constructor(
    readonly at: THREE.Vector3,
    readonly v: THREE.Vector3,
    r: number,
    private high: number,
    private picker: Picker,
    private hit: (hard: number, soft: boolean) => void,
    private flies?: 'ball' | 'disc',
    /** Which way a roof falls at a point, or null if there is none. Balls do not stay on roofs. */
    private roof: (p: THREE.Vector3) => THREE.Vector3 | null = () => null,
    private box?: Box,
    private glazing?: Picker | null,
  ) {
    this.r = r;
    this.spin = new THREE.Vector3()
      .crossVectors(UP, v)
      .normalize()
      .multiplyScalar(11)
      .add(new THREE.Vector3(Math.random() - 0.5, Math.random() - 0.5, Math.random() - 0.5).multiplyScalar(5));
    this.yaw = Math.atan2(v.x, v.z) + Math.PI / 2;
    if (flies === 'disc') this.spin.set(0, 17, 0);
    if (box) this.spin.multiplyScalar(box.soft ? 0.3 : 0.6);
    this.sit = r;
    this.pose = box?.poses[0] ?? null;
  }
  /** How a thing that is not round lies in the end. */
  pose: Pose | null;
  /** The way to lie that is nearest to how it is turned now, so that it never spins around on the floor. Returns that turn. */
  private nearly(out: THREE.Quaternion) {
    let best = Infinity;
    for (const pose of this.box!.poses) {
      near.copy(this.turn).multiply(back.copy(pose.tip).invert());
      const yaw = 2 * Math.atan2(near.y, near.w);
      const far = near.setFromAxisAngle(UP, yaw).multiply(pose.tip).angleTo(this.turn);
      if (far < best) {
        best = far;
        this.pose = pose;
        this.yaw = yaw;
        out.copy(near);
      }
    }
    return best;
  }
  private r: number;
  /** How high the middle of a box is over the floor while it lies down. */
  private sit: number;
  private look(dir: THREE.Vector3, far: number) {
    ray.origin.copy(this.at);
    ray.direction.copy(dir);
    return nearest(this.picker.aim(ray, far), this.glazing?.aim(ray, far));
  }

  tick(dt: number) {
    if (this.done) return;
    this.left = Math.min(this.left + dt, 0.1);
    while (this.left >= STEP && !this.done) {
      this.left -= STEP;
      this.step();
    }
    if (this.age > 12 && !this.done) {
      this.done = this.age > 40 || !(this.flies === 'ball' && this.roof(this.at));
      this.lost = this.age > 40;
    }
  }

  /** Half its height when it lies, for a ball its radius. */
  private get rise() {
    return this.box ? this.sit : this.flies === 'disc' ? this.high / 2 : this.r;
  }
  private step() {
    const { at, v, flies, rise } = this;
    this.age += STEP;
    if (at.y < -8 || at.length() > 200) {
      this.done = this.lost = true;
      return;
    }
    if (this.low) {
      // On the floor: it rolls out, and falls again where the floor ends.
      const off = flies === 'ball' ? this.roof(at) : null;
      const under = this.look(DOWN, rise + (off ? 0.06 : 0.012));
      if (!under) this.low = false;
      else if (off) {
        at.y = under.point.y + rise * 1.1;
        v.y = 0;
        v.addScaledVector(off, G * 0.4 * STEP).clampLength(0, 5);
        if (v.length() > 0.2) this.stuck = 0;
        else if ((this.stuck += STEP) > 0.2) {
          this.stuck = 0;
          this.low = false;
          v.copy(off)
            .multiplyScalar(0.9 + Math.random() * 0.6)
            .add(way.set(Math.random() - 0.5, 0, Math.random() - 0.5))
            .setY(1.7);
          at.y += 0.02;
        }
      } // it rolls off, and hops over the rim of a gutter
      else {
        at.y = under.point.y + rise;
        this.sunk = /lawn/.test(name(under.object));
        v.y = 0;
        const pace = v.length();
        const next = Math.max(
          0,
          pace -
            (SOFT.test(name(under.object))
              ? flies === 'ball'
                ? 3
                : 6
              : flies === 'ball'
                ? 0.7
                : this.box
                  ? this.box.soft
                    ? 6
                    : 4.5
                  : flies
                    ? 4
                    : 1.7) *
              STEP,
        );
        if (this.box) {
          const off = this.nearly(q);
          const high = this.pose!.half[1];
          this.sit += (high - this.sit) * (1 - Math.exp(-STEP * 14));
          this.turn.rotateTowards(q, Math.min(TURNS, Math.max(1.5, off * 14)) * STEP);
          if (next < 0.04 && (this.turn.angleTo(q) > 0.02 || Math.abs(this.sit - high) > 0.002)) {
            v.set(0, 0, 0);
            return;
          }
        }
        if (next < 0.04) {
          this.rest();
          return;
        }
        v.multiplyScalar(next / pace);
      }
    }
    if (!this.low) v.y -= G * STEP;
    if (!this.low && flies === 'disc') {
      const flat = Math.hypot(v.x, v.z);
      v.y += Math.min(0.86, (flat / 9.5) ** 2) * G * STEP;
      v.multiplyScalar(1 - 0.38 * STEP);
    } // it rides on the air until it gets slow
    const pace = v.length();
    if (pace < 1e-5) return;
    way.copy(v).divideScalar(pace);
    const r = flies === 'disc' ? THREE.MathUtils.lerp(this.r, rise, Math.abs(way.y)) : this.r;
    const seen = this.look(way, pace * STEP + r);
    if (seen) {
      const n = seen.normal;
      if (n.dot(way) > 0) n.negate();
      const into = -v.dot(n);
      const soft = SOFT.test(name(seen.object));
      const back_ =
        into > 0.45
          ? this.box
            ? this.box.soft
              ? 0.1
              : soft
                ? 0.12
                : 0.3
            : flies === 'disc'
              ? 0.12
              : soft
                ? flies
                  ? 0.24
                  : 0.14
                : flies
                  ? 0.56
                  : 0.44
          : 0;
      v.addScaledVector(n, into)
        .multiplyScalar(soft ? 0.55 : 0.8)
        .addScaledVector(n, into * back_);
      at.copy(seen.point).addScaledVector(n, r * 1.001);
      if (into > 0.35) this.hit(Math.min(1, into / 5), soft);
      if (flies === 'disc') this.spin.multiplyScalar(0.6);
      else if (this.box) {
        // off a floor it turns toward the way it will lie, over the time of the hop. Off a wall it only tumbles on
        if (n.y > 0.75) {
          this.nearly(q);
          q.multiply(near.copy(this.turn).invert());
          if (q.w < 0) q.set(-q.x, -q.y, -q.z, -q.w);
          const s = Math.hypot(q.x, q.y, q.z);
          const a = 2 * Math.atan2(s, q.w);
          const hop = Math.max(0.12, (2 * into * back_) / G);
          if (s > 1e-4) this.spin.set(q.x, q.y, q.z).multiplyScalar(Math.min(TURNS, a / hop) / s);
          else this.spin.set(0, 0, 0);
        } else
          this.spin
            .multiplyScalar(0.4)
            .addScaledVector(way.crossVectors(n, v), 0.08 / r)
            .clampLength(0, TURNS);
      } else
        this.spin
          .set((Math.random() - 0.5) * 6, (Math.random() - 0.5) * 9, (Math.random() - 0.5) * 6)
          .addScaledVector(way.crossVectors(n, v), 0.2 / r);
      if (n.y > (flies === 'ball' ? 0.66 : 0.75) && into * back_ < 0.5) {
        this.low = true;
        v.y = 0;
      }
    } else at.addScaledVector(v, STEP);
    if (flies) {
      if (this.low && flies === 'ball') {
        const far = Math.hypot(v.x, v.z);
        if (far > 0.02)
          this.turn.premultiply(q.setFromAxisAngle(way.set(v.z / far, 0, -v.x / far), (far / rise) * STEP));
      } else {
        const w = this.spin.length();
        if (this.low) this.spin.multiplyScalar(1 - 5 * STEP);
        if (w > 1e-3) this.turn.premultiply(q.setFromAxisAngle(way.copy(this.spin).divideScalar(w), w * STEP));
      }
    } else if (this.box) {
      if (!this.low) this.whirl();
    } else if (this.low) {
      const flat = Math.hypot(v.x, v.z);
      if (flat > 0.02) this.yaw = Math.atan2(v.x, v.z) + Math.PI / 2;
      this.roll += (flat / r) * STEP;
      onSide(this.yaw, q).multiply(ROLL.setFromAxisAngle(UP, this.roll));
      this.turn.slerp(q, 1 - Math.exp(-STEP * 16));
    } else {
      const w = this.spin.length();
      if (w > 1e-3) this.turn.premultiply(q.setFromAxisAngle(way.copy(this.spin).divideScalar(w), w * STEP));
    }
  }
  private whirl() {
    const w = this.spin.length();
    if (w > 1e-3) this.turn.premultiply(q.setFromAxisAngle(way.copy(this.spin).divideScalar(w), w * STEP));
  }
  /** No end may stick in a wall. */
  private rest() {
    this.done = true;
    if (this.box) {
      this.turn.setFromAxisAngle(UP, this.yaw).multiply(this.pose!.tip);
      if (this.sunk) this.at.y += 0.02;
      for (const [a, half] of [
        [0, this.pose!.half[0]],
        [Math.PI / 2, this.pose!.half[2]],
      ])
        for (const side of [1, -1]) {
          way.set(Math.cos(this.yaw + a) * side, 0, -Math.sin(this.yaw + a) * side);
          const h = this.look(way, half + 0.004);
          if (h) this.at.addScaledVector(way, h.distance - half - 0.004);
        }
      return;
    }
    if (this.flies) {
      if (this.sunk) this.at.y += this.flies === 'disc' ? 0.055 : 0.02;
      this.yaw = new THREE.Euler().setFromQuaternion(this.turn, 'YXZ').y;
      return;
    }
    for (const side of [1, -1]) {
      way.set(Math.sin(this.yaw) * side, 0, Math.cos(this.yaw) * side);
      const h = this.look(way, this.high / 2 + 0.004);
      if (h) this.at.addScaledVector(way, h.distance - this.high / 2 - 0.004);
    }
    onSide(this.yaw, this.turn);
  }
}
const near = new THREE.Quaternion();
const back = new THREE.Quaternion();
const ROLL = new THREE.Quaternion();
const name = (o: THREE.Object3D) => ((o as THREE.Mesh).material as THREE.Material | undefined)?.userData?.id ?? '';
