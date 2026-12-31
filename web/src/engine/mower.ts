// The ride-on mower: it drives, steers, follows the ground, cuts the grass, and stays where it is left until the page is reloaded.
import * as THREE from 'three/webgpu';
import { Around } from './around';
import { toThree } from './coords';
import { line } from '../../server/lawn';
import type { Cut } from './cut';
import type { Grass } from './grass';
import type { Materials, Room } from './materials';
import { foliage } from './plants';
import { shove, solid, type Seat, type Solid } from './player';
import type { Sky } from './sky';
import type { Sounds } from './sound';
import { Trimmer } from './trim';
import { tsl } from './tsl';
const {
  attribute,
  clamp,
  cross,
  exp,
  faceDirection,
  float,
  max,
  mix,
  normalize,
  positionLocal,
  smoothstep,
  uniform,
  varyingProperty,
  vec3,
} = tsl;

/** at, turn: where it is parked. seat, cup: in its own axes, front toward -y. parts: the names of its objects. */
export interface MowerConfig {
  item: string;
  chunk?: string;
  at: number[];
  turn: number;
  seat: number[];
  cup: number[];
  parts: Record<string, string>;
  moving: Record<string, { axis: number[]; travel: number }>;
}
/** Half the width it mows. */
export { line };
export interface MowerWorld {
  solids: Solid[];
  grass?: Grass;
  cut?: Cut;
  sky: Sky;
  room: (p: THREE.Vector3) => Room;
  outside: Room;
  sounds: Sounds;
  renderer: THREE.WebGPURenderer;
  calm: () => boolean;
}

const FRONT = 0.64;
const REAR = -0.53;
const BASE = FRONT - REAR;
const HALF = 0.37;
const BIG = 0.25;
const SMALL = 0.19; // the axles, half the track, and the wheels, in meters
const PACE = 2.3;
const FAST = 3.4;
const BACK = 1.2;
const LOCK = THREE.MathUtils.degToRad(35); // as fast as walking, so that mowing does not drag on
const BODY = 0.4;
const ENDS = 0.5;
const CURB = 0.13; // two upright capsules stand for its body. CURB: the highest edge the wheels climb, and the highest they roll down, so that it never gets where it cannot leave.
const PIVOT = 1.0;
const CREEP = 0.6;
const STUCK = 2.2;
const TOW = 1.7; // how fast it turns away from what stops it, how slowly it goes on meanwhile, seconds without getting anywhere, and how long being pulled free takes
const q = new THREE.Quaternion();
interface Way {
  at: THREE.Vector3;
  heading: number;
}

export class Mower {
  readonly root = new THREE.Group();
  readonly solid: Solid;
  readonly seat: Seat;
  riding = false;
  /** Beds and other places it must not drive into, although a visitor may walk there. */
  fences: Solid[] = [];
  private light: Around;
  readonly at = new THREE.Vector3();
  private heading: number;
  private speed = 0;
  private steer = 0;
  private pitch = 0;
  private roll = 0;
  private heights = [0, 0, 0, 0];
  private spun = [0, 0, 0, 0];
  private lifted = 1;
  private power = 0;
  private since = 9;
  private parts = new Map<
    string,
    { object: THREE.Object3D; rest: THREE.Quaternion; at: THREE.Vector3; axis: THREE.Vector3; travel: number }
  >();
  private was: number[][] | null = null;
  private clippings: Clippings;
  private load = 0;
  private want = new THREE.Vector2();
  private fast = false;
  private sat = new THREE.Vector3();

  constructor(
    readonly cfg: MowerConfig,
    find: (n: string) => THREE.Object3D,
    parent: THREE.Group,
    private world: MowerWorld,
  ) {
    this.at.copy(toThree(cfg.at));
    this.heading = THREE.MathUtils.degToRad(cfg.turn);
    this.root.name = cfg.item;
    this.root.position.copy(this.at);
    this.root.rotation.y = this.heading;
    parent.add(this.root);
    this.root.updateMatrixWorld(true);
    const objects = Object.entries(cfg.parts).map(([n, name]) => [n, find(name)] as const);
    const all = new Set(objects.map(o => o[1]));
    for (const [, o] of objects) if (!all.has(o.parent!)) this.root.attach(o);
    for (const [n, object] of objects) {
      const m = cfg.moving[n];
      if (m)
        this.parts.set(n.replace('mower-', ''), {
          object,
          rest: object.quaternion.clone(),
          at: object.position.clone(),
          axis: toThree(m.axis).normalize(),
          travel: m.travel,
        });
    }
    this.root.updateMatrixWorld(true);
    this.solid = solid(this.meshes, this.root);
    this.light = new Around(world.room(this.at));
    this.light.follow(world.room(this.at), this.at);
    this.heights.fill(this.at.y);
    this.seat = {
      id: cfg.item,
      eye: new THREE.Vector3(),
      way: new THREE.Vector3(),
      stand: new THREE.Vector3(),
      lying: false,
      drives: true,
    };
    this.settle();
    this.clippings = new Clippings(world);
    parent.add(this.clippings.mesh);
    this.root.add(shadow());
  }
  get meshes() {
    const out: THREE.Mesh[] = [];
    this.root.traverse(o => {
      if ((o as any).isMesh && o.userData.role !== 'shade') out.push(o as THREE.Mesh);
    });
    return out;
  }
  get cup() {
    return toThree(this.cfg.cup);
  }
  get moving() {
    return Math.abs(this.speed) > 0.01;
  }
  get state() {
    return {
      x: this.at.x,
      y: -this.at.z,
      z: this.at.y,
      heading: this.heading,
      speed: this.speed,
      pitch: this.pitch,
      roll: this.roll,
      blades: this.lifted < 0.5,
    };
  }
  /** It takes its light from wherever it is. */
  async dress(materials: Materials) {
    await Promise.all(
      this.meshes.map(async m => {
        m.material = await materials.get((m.material as THREE.Material).name, { atlas: null, room: this.light });
      }),
    );
  }

  /** Whether something that moves, like a door, would touch it. */
  touches(s: Solid) {
    return s !== this.solid && this.capsules().some(c => shove(s, c[0], c[1], BODY - 0.01, new THREE.Vector3()));
  }

  // ------------------------------------------------ getting away from things

  /** True after a while of trying to drive without getting anywhere. */
  stuck = false;
  private tries = 0;
  private last = new THREE.Vector3();
  private lean = 0;
  private leant = 0;
  private tow: { from: Way; to: Way; k: number } | null = null;
  get towed() {
    return !!this.tow;
  }
  private free(w: Way, radius = BODY) {
    const fix = new THREE.Vector3();
    return !this.capsules(w).some(([a, b]) =>
      [...this.world.solids, ...this.fences].some(s => s !== this.solid && shove(s, a, b, radius, fix)),
    );
  }
  /** Whether something hard is so close that it could be in the way. */
  get snug() {
    const f = new THREE.Vector3(Math.sin(this.heading), 0, Math.cos(this.heading));
    return (
      !this.free(this.here, BODY + 0.3) ||
      [0.45, -0.45].some(
        k => !this.wheels({ at: this.at.clone().addScaledVector(f, k), heading: this.heading }, CURB + 0.03),
      )
    );
  }
  private get here(): Way {
    return { at: this.at.clone(), heading: this.heading };
  }
  /** The height of the ground, or null. */
  private ground(x: number, z: number, from: number) {
    const ray = new THREE.Ray(new THREE.Vector3(x, from, z), new THREE.Vector3(0, -1, 0));
    let y = -Infinity;
    for (const w of this.world.solids)
      if (!w.object) {
        const h = w.bvh.raycastFirst(ray, THREE.DoubleSide, 0, 4);
        if (h) y = Math.max(y, h.point.y);
      }
    return y > -Infinity ? y : null;
  }
  /** The nearest open spot on the lawn, facing where there is the most room. */
  private haven(): Way | null {
    const { grass, solids } = this.world;
    const all = [...solids, ...this.fences];
    const { x, y, z } = this.at;
    const fix = new THREE.Vector3();
    const LAWN = [
      [0, 0],
      [1, 0],
      [-1, 0],
      [0, 1],
      [0, -1],
    ];
    let best: { cost: number; at: THREE.Vector3 } | null = null;
    for (let far = 1; far < 14 && !(best && best.cost < far); far += 0.5)
      for (let k = 0; k < 20; k++) {
        const a = this.heading + (k * Math.PI) / 10;
        const px = x + Math.sin(a) * far;
        const pz = z + Math.cos(a) * far;
        if (!LAWN.every(([u, v]) => grass?.open(px + u, -pz + v))) continue;
        const g = this.ground(px, pz, y + 2);
        if (g === null || Math.abs(g - y) > 1.5) continue;
        const p = new THREE.Vector3(px, g, pz);
        const low = p.clone().setY(g + 1.55);
        const high = p.clone().setY(g + 1.6);
        if (
          all.some(s => s !== this.solid && shove(s, low, high, 1.35, fix)) ||
          LAWN.some(([u, v]) => Math.abs((this.ground(px + u, pz - v, g + 0.6) ?? 99) - g) > 0.3)
        )
          continue;
        // Better a little farther than straight through a bed or a tree.
        const way = p.clone().sub(this.at).setY(0);
        const long = way.length();
        way.normalize();
        let through = 0;
        for (let d = 1; d < long; d += 0.4) {
          const m = new THREE.Vector3(x, 0, z).addScaledVector(way, d);
          m.y = THREE.MathUtils.lerp(y, g, d / long) + CURB + 0.05 + BODY;
          if (all.some(s => s !== this.solid && shove(s, m, m.clone().setY(m.y + 0.2), BODY * 0.6, fix))) through++;
        }
        const cost = far + through * 1.5;
        if (!best || cost < best.cost) best = { cost, at: p };
      }
    if (!best) return null;
    const { at } = best;
    let heading = this.heading;
    let room = -1;
    for (let k = 0; k < 24; k++) {
      const a = this.heading + ((k % 2 ? 1 : -1) * Math.ceil(k / 2) * Math.PI) / 12;
      let d = 0;
      while (
        d < 8 &&
        grass!.open(at.x + Math.sin(a) * (d + 1), -(at.z + Math.cos(a) * (d + 1))) &&
        this.free(
          { at: at.clone().add(new THREE.Vector3(Math.sin(a) * d, 0, Math.cos(a) * d)), heading: a },
          BODY + 0.1,
        )
      )
        d += 0.5;
      if (d > room + 0.6) {
        room = d;
        heading = a;
      }
    }
    return { at, heading };
  }
  /** Pulls it out into the open yard. */
  pull() {
    if (this.tow || this.driven) return;
    const to = this.haven();
    if (!to) return;
    to.heading = this.heading + Math.atan2(Math.sin(to.heading - this.heading), Math.cos(to.heading - this.heading));
    this.tow = { from: this.here, to, k: 0 };
    this.led = null;
    this.stuck = false;
    this.tries = 0;
    this.speed = 0;
    this.world.sounds.play('starter', this.engine());
  }
  /** Asks anew how high the ground is under every wheel. */
  private stand() {
    this.trailed = false;
    const { at, heading } = this;
    const s = Math.sin(heading);
    const c = Math.cos(heading);
    this.heights = [
      [HALF, FRONT],
      [-HALF, FRONT],
      [HALF, REAR],
      [-HALF, REAR],
    ].map(([l, a]) => this.ground(at.x + s * a + c * l, at.z + c * a - s * l, at.y + 0.9) ?? at.y);
  }
  private haul(dt: number) {
    const t = this.tow!;
    const { from, to } = t;
    t.k = Math.min(1, t.k + dt / TOW);
    const k = t.k * t.k * (3 - 2 * t.k);
    const was = this.at.clone();
    this.heading = THREE.MathUtils.lerp(from.heading, to.heading, k);
    this.at.lerpVectors(from.at, to.at, k);
    this.stand();
    this.lie(dt);
    const way = this.at.clone().sub(was);
    const d = way.x * Math.sin(this.heading) + way.z * Math.cos(this.heading);
    this.spun = this.spun.map((a, i) => (a + d / (i < 2 ? SMALL : BIG)) % (Math.PI * 2));
    this.put();
    if (t.k === 1) {
      this.tow = null;
      this.last.copy(this.at);
    }
  }

  mount() {
    this.stuck = false;
    this.tries = 0;
    this.last.copy(this.at);
    this.riding = true;
    if (this.trailed) this.stand();
    this.led = null;
    this.since = 0;
    this.settle();
    this.world.sounds.play('starter', this.engine());
  }
  /** Where the visitor can get off, or null if there is no room on any side. */
  exit(free: (p: THREE.Vector3) => number | null) {
    for (const [x, z] of [
      [0.95, -0.1],
      [-0.98, -0.1],
      [0.95, 0.6],
      [-0.98, 0.6],
      [0, -1.35],
      [0.8, -1.1],
      [-0.8, -1.1],
      [0, 1.4],
    ]) {
      const p = this.root.localToWorld(new THREE.Vector3(x, 0, z));
      const y = free(p);
      if (y !== null) return p.setY(y);
    }
    return null;
  }
  dismount() {
    this.riding = false;
    this.want.set(0, 0);
  }
  /** Everything another visitor needs to see it the same way. */
  get pose() {
    return [
      this.at.x,
      this.at.y,
      this.at.z,
      this.heading,
      this.pitch,
      this.roll,
      this.steer,
      this.lifted < 0.5 ? 1 : 0,
    ];
  }
  /** Somebody else drives it, or drove it here. */
  follow(p: number[], instant = false) {
    if (this.riding) return;
    this.tow = null;
    this.led = p;
    this.trailed = true;
    this.quiet = 0;
    if (instant) {
      this.at.set(p[0], p[1], p[2]);
      [this.heading, this.pitch, this.roll] = [p[3], p[4], p[5]];
      this.put();
    }
  }
  /** Back where it stood at the start. */
  park() {
    if (this.riding || this.driven) return;
    const { x, y, z } = toThree(this.cfg.at);
    this.follow([x, y, z, THREE.MathUtils.degToRad(this.cfg.turn), 0, 0, 0, 0], true);
  }
  private led: number[] | null = null;
  private quiet = 0;
  /** Somebody else left it here, so nobody knows yet what its wheels stand on. */
  private trailed = false;
  /** Glides toward the last place heard of. */
  private trail(dt: number) {
    const p = this.led!;
    const { at, world } = this;
    const was = at.clone();
    const k = 1 - Math.exp(-dt * 9);
    const near = (a: number, b: number) => a + Math.atan2(Math.sin(b - a), Math.cos(b - a)) * k;
    if (at.distanceTo(this.sat.set(p[0], p[1], p[2])) > 4) at.copy(this.sat);
    else at.lerp(this.sat, k);
    this.heading = near(this.heading, p[3]);
    this.pitch += (p[4] - this.pitch) * k;
    this.roll += (p[5] - this.roll) * k;
    this.steer += (p[6] - this.steer) * k;
    const v = at
      .clone()
      .sub(was)
      .dot(new THREE.Vector3(Math.sin(this.heading), 0, Math.cos(this.heading)));
    this.speed = Math.abs(v) > 1e-4 ? v / Math.max(dt, 1e-3) : 0;
    this.spun = this.spun.map((a, i) => (a + v / (i < 2 ? SMALL : BIG)) % (Math.PI * 2));
    this.heights.fill(at.y);
    this.put();
    this.quiet += dt;
    this.power = THREE.MathUtils.damp(
      this.power,
      this.driven ? 0.62 + 0.38 * Math.min(1, Math.abs(this.speed) / 1.2) : 0,
      4,
      dt,
    );
    this.lifted = THREE.MathUtils.clamp(this.lifted + (this.driven && p[7] ? -dt : dt) / 0.6, 0, 1);
    this.load = THREE.MathUtils.damp(this.load, this.driven && p[7] && Math.abs(this.speed) > 0.3 ? 0.7 : 0, 3, dt);
    if (this.load > 0.2 && !world.calm()) this.clippings.throw(this.root, this.load * 110 * dt, at.y);
    if (!this.driven && this.quiet > 1.5) {
      this.led = null;
      this.speed = 0;
      this.stand();
    }
  }
  /** Another visitor sits on it. */
  driven = false;

  /** What the driver wants: x to the right, y ahead, each from -1 to 1. */
  drive(want: THREE.Vector2, fast: boolean) {
    this.want.copy(want);
    this.fast = fast;
  }

  /** Returns how far it turned, so that the driver turns along. */
  update(dt: number) {
    if (!dt) return 0;
    const { want, world } = this;
    if (this.led && !this.riding) {
      this.trail(dt);
      this.show(dt);
      this.clippings.tick(dt);
      this.light.follow(world.room(this.at), this.sat.copy(this.at).setY(this.at.y + 0.6), dt);
      this.hear();
      return 0;
    }
    this.since += dt;
    const ready = this.riding && this.since > 0.95;
    const wish = ready ? want.y : 0;
    if (wish * this.way <= 0) {
      this.backing = -9;
      this.tries = 0;
    }
    this.way = wish;
    const go = this.backing > 0 && wish ? -wish * 0.8 : wish;
    const before = this.heading;
    this.backing = wish && !want.x ? this.backing - dt : -9;
    const near =
      Math.abs(this.speed) > 1.3 &&
      !this.free(
        {
          at: this.at
            .clone()
            .add(
              this.sat
                .set(Math.sin(this.heading), 0, Math.cos(this.heading))
                .multiplyScalar(Math.sign(this.speed) * 0.6),
            ),
          heading: this.heading,
        },
        BODY - 0.04,
      ); // slows down before something hard
    const goal = go * (go < 0 ? BACK : near ? 1.3 : this.fast ? FAST : PACE);
    const quick = Math.abs(goal) < Math.abs(this.speed) || goal * this.speed < 0 ? 3.6 : 1.7;
    this.speed += THREE.MathUtils.clamp(goal - this.speed, -quick * dt, quick * dt);
    if (!go && Math.abs(this.speed) < 0.02) this.speed = 0;
    // Whoever holds straight on toward something hard gets steered past it a little, before it stops them
    if (this.backing > 0) this.aside = this.lean = 0;
    else if (!near || !go || Math.abs(want.x) > 0.1) this.aside = this.asked = 0;
    else if ((this.asked -= dt) <= 0) {
      this.asked = 0.25;
      this.aside = this.lean || this.aside || (this.outside ? this.roomier(Math.sign(this.speed)) : 0);
    }
    this.steer = THREE.MathUtils.damp(
      this.steer,
      (this.backing > 0 ? this.off * Math.sign(this.speed) * LOCK : this.aside * Math.sign(this.speed) * LOCK * 0.4) -
        THREE.MathUtils.clamp(ready ? want.x : 0, -1, 1) * LOCK * (1 - 0.35 * Math.min(1, Math.abs(this.speed) / FAST)),
      ready && (want.x || this.aside || this.backing > 0) ? 4.5 : 3,
      dt,
    );
    if (this.tow) this.haul(dt);
    else if (this.speed || go) this.roll4(dt, go);
    if (Math.abs(wish) < 0.3 || this.tow || this.at.distanceTo(this.last) > 0.3) {
      this.tries = 0;
      this.last.copy(this.at);
      this.stuck = false;
    } else if ((this.tries += dt) > STUCK) this.stuck = true;
    else if (this.tries > 0.7 && this.backing < -0.7 && Math.abs(want.x) < 0.1 && this.outside) {
      this.backing = 0.9;
      this.off = this.roomier(Math.sign(wish)) || 1;
    } // jammed in a corner: it backs out a little while turning, and goes on
    const turned = this.heading - before;
    const still = !this.speed && !this.riding && this.power < 0.01;
    this.power = THREE.MathUtils.damp(
      this.power,
      ready ? 0.62 + 0.38 * Math.min(1, Math.abs(this.speed) / 1.2 + this.load * 0.2) : 0,
      ready ? 5 : 2.6,
      dt,
    );
    this.cutting(dt);
    this.show(dt);
    this.clippings.tick(dt);
    this.light.follow(world.room(this.at), this.sat.copy(this.at).setY(this.at.y + 0.6), dt);
    this.hear();
    return still ? 0 : turned;
  }
  /** True while its shadow changes. */
  get stirs() {
    return this.moving || this.towed || Math.abs(this.steer) > 0.01 || (this.lifted > 0.01 && this.lifted < 0.99);
  }

  /** One small step: rolls on, and slides along what it touches. Null if there is no way there. */
  private step(from: Way, far: number, turn: number): { way: Way; ground: number[]; went: number } | null {
    const w: Way = { at: from.at.clone(), heading: from.heading };
    const ahead = () => new THREE.Vector3(Math.sin(w.heading), 0, Math.cos(w.heading));
    const fix = new THREE.Vector3();
    const rear = w.at.clone().addScaledVector(ahead(), REAR).addScaledVector(ahead(), far);
    w.heading += turn;
    w.at.copy(rear).addScaledVector(ahead(), -REAR);
    w.at.y = from.at.y;
    let any = true;
    for (let k = 0; k < 5 && any; k++) {
      any = false;
      const f = ahead();
      const side = new THREE.Vector3(f.z, 0, -f.x); // side: to the driver's left
      this.capsules(w).forEach(([a, b], end) => {
        for (const s of [...this.world.solids, ...this.fences])
          if (s !== this.solid && shove(s, a, b, BODY, fix)) {
            fix.y = 0;
            if (fix.lengthSq() < 1e-8) continue;
            any = true;
            a.add(fix);
            b.add(fix);
            w.at.addScaledVector(fix, 0.6);
            w.heading += (fix.dot(side) * (end ? -1 : 1) * 0.5) / ENDS;
          }
      });
    }
    // Between two things it may touch both a little.
    if (any && this.deep(w) > 0.004) return null;
    const ground = this.wheels(w);
    return ground && { way: w, ground, went: w.at.clone().sub(from.at).dot(ahead()) * Math.sign(far) };
  }
  private aside = 0;
  private asked = 0;
  /** Seconds left of backing out by itself, and which way it turns meanwhile. */
  private backing = -9;
  private off = 0;
  /** The key held before, so that the other one ends it at once. */
  private way = 0;
  /** Whether all of it is out in the open, and not in a doorway. */
  private get outside() {
    return [1.3, 0, -1.3].every(
      k =>
        this.world.room(
          this.at.clone().add(new THREE.Vector3(Math.sin(this.heading) * k, 0, Math.cos(this.heading) * k)),
        ) === this.world.outside,
    );
  }
  /** Which way there is more room to turn: 1 to the left, -1 to the right, 0 where there is none, or inside the shed. */
  private roomier(sign: number) {
    if (this.world.room(this.at) !== this.world.outside) return 0;
    const far = (turn: number) => Math.max(open(turn * 0.9), open(turn * 1.6));
    const open = (turn: number) => {
      const heading = this.heading + turn;
      const d = new THREE.Vector3(Math.sin(heading), 0, Math.cos(heading));
      let n = 0;
      for (; n < 6; n++) {
        const way = { at: this.at.clone().addScaledVector(d, sign * (n + 1) * 0.4), heading };
        if (!this.free(way, BODY - 0.05) || !this.wheels(way, CURB + 0.05)) break;
      }
      return n;
    };
    const l = far(1);
    const r = far(-1);
    return !l && !r ? 0 : l === r ? this.lean || 1 : l > r ? 1 : -1;
  }
  /** Drives on in small steps. Where something is in the way, it slides along it and turns away from it, like somebody who steers would. */
  private roll4(dt: number, go: number) {
    if (!this.speed) this.speed = Math.sign(go) * 0.02;
    const n = Math.max(1, Math.ceil((Math.abs(this.speed) * dt) / 0.035));
    const h = dt / n;
    this.leant -= dt;
    if (this.leant < 0) this.lean = 0;
    for (let i = 0; i < n && this.speed; i++) {
      const { here } = this;
      const far = this.speed * h;
      const sign = Math.sign(far);
      const steered = (far * Math.tan(this.steer)) / BASE;
      let next = this.step(here, far, steered);
      if (go && sign === Math.sign(go) && (!next || next.went < Math.abs(far) * 0.35)) {
        // as good as stopped
        const wish =
          Math.abs(this.want.x) > 0.1 && Math.abs(this.steer) > 0.12
            ? Math.sign(steered)
            : this.lean || this.roomier(sign);
        this.lean = wish;
        this.leant = 0.7;
        if (!wish) {
          this.speed = 0;
          break;
        }
        const crawl = sign * CREEP * h;
        let found: typeof next = null;
        for (const [k, t] of [
          [1, 1],
          [0.4, 1],
          [0, 1],
          [-0.7, 1],
          [1, -1],
          [0.4, -1],
          [0, -1],
          [-0.7, -1],
        ]) {
          // the last ones back out of a corner a little while turning
          const s = this.step(here, crawl * k || crawl * 1e-3, wish * t * PIVOT * h);
          if (!s) continue;
          found ??= s;
          if ((s.way.heading - here.heading) * wish * t > 0.4 * PIVOT * h) {
            found = s;
            if (t < 0) this.lean = -wish;
            break;
          }
        }
        next = found ?? next;
      }
      if (!next) next = this.escape(here, far);
      if (!next) {
        this.speed = 0;
        break;
      }
      this.at.copy(next.way.at).setY(here.at.y);
      this.heading = next.way.heading;
      next.ground.forEach((y, k) => {
        this.heights[k] = y;
      });
      this.lie(h);
      if (next.went < Math.abs(far) * 0.98)
        this.speed =
          sign *
          Math.max(
            Math.abs(this.speed) * THREE.MathUtils.clamp(next.went / Math.abs(far), 0, 1),
            go && sign === Math.sign(go) ? CREEP * 0.6 : 0,
          );
      const v = far;
      const t = (Math.tan(this.steer) * HALF) / BASE;
      [
        (v * (1 - t)) / Math.cos(this.steer) / SMALL,
        (v * (1 + t)) / Math.cos(this.steer) / SMALL,
        (v * (1 - t)) / BIG,
        (v * (1 + t)) / BIG,
      ].forEach((a, k) => {
        this.spun[k] = (this.spun[k] + a) % (Math.PI * 2);
      });
    }
    this.put();
  }
  /** How far it reaches into things, all of them together. */
  private deep(w: Way) {
    return this.capsules(w).reduce((sum, [a, b]) => {
      const fix = new THREE.Vector3();
      for (const s of [...this.world.solids, ...this.fences])
        if (s !== this.solid && shove(s, a, b, BODY, fix)) sum += Math.hypot(fix.x, fix.z);
      return sum;
    }, 0);
  }
  /** Something came too close by itself, such as a door, or a wheel stands beyond an edge: whatever brings it farther out is allowed. */
  private escape(here: Way, far: number) {
    const was = this.deep(here);
    const ground = this.wheels(here, Infinity) ?? this.heights;
    const legal = !!this.wheels(here);
    if (was < 1e-4 && legal) return null;
    let best: { way: Way; ground: number[]; went: number } | null = null;
    let least = was + (legal ? 0 : 1e-4);
    for (let k = 0; k < 12; k++) {
      const a = here.heading + (k * Math.PI) / 6 + (far < 0 ? Math.PI : 0);
      const way = {
        at: here.at.clone().add(new THREE.Vector3(Math.sin(a) * 0.012, 0, Math.cos(a) * 0.012)),
        heading: here.heading,
      };
      const b = this.deep(way);
      if (b < least - 1e-5) {
        least = b;
        best = { way, ground, went: 0 };
      }
    }
    return best;
  }
  /** Settles on the ground under its wheels. */
  private lie(h: number) {
    const [fl, fr, rl, rr] = this.heights;
    this.at.y = THREE.MathUtils.damp(
      this.at.y,
      ((fl + fr) / 2) * (-REAR / BASE) + ((rl + rr) / 2) * (FRONT / BASE),
      16,
      h,
    );
    this.pitch = THREE.MathUtils.damp(this.pitch, Math.atan2((rl + rr - fl - fr) / 2, BASE), 12, h);
    this.roll = THREE.MathUtils.damp(this.roll, Math.atan2((fl + rl - fr - rr) / 2, 2 * HALF), 12, h);
  }
  private put() {
    this.root.position.copy(this.at);
    this.root.rotation.set(this.pitch, this.heading, this.roll, 'YXZ');
    this.root.updateMatrixWorld(true);
    this.settle();
  }
  private capsules({ at: { x, y, z }, heading }: Way = this.here) {
    const s = Math.sin(heading);
    const c = Math.cos(heading);
    return [ENDS, -ENDS].map(k => [
      new THREE.Vector3(x + s * k, y + CURB + 0.05 + BODY, z + c * k),
      new THREE.Vector3(x + s * k, y + CURB + 0.05 + BODY + 0.2, z + c * k),
    ]);
  }
  /** The ground under each wheel, front left first, or null where an edge is higher than the limit, up or down. */
  private wheels({ at, heading }: Way, limit = CURB) {
    const s = Math.sin(heading);
    const c = Math.cos(heading);
    const out: number[] = [];
    const ray = new THREE.Ray(new THREE.Vector3(), new THREE.Vector3(0, -1, 0));
    for (const [k, [l, a]] of [
      [HALF, FRONT],
      [-HALF, FRONT],
      [HALF, REAR],
      [-HALF, REAR],
    ].entries()) {
      const from = this.heights[k];
      let y = -Infinity;
      for (const [d, e] of [
        [0, 0],
        [0.07, 0],
        [-0.07, 0],
        [0, 0.04],
        [0, -0.04],
      ]) {
        // a wheel rolls over a narrow gap, such as the one between the doorstep and the ramp, or along one between two boards
        if (e && y > from - 0.06) break;
        ray.origin.set(at.x + s * (a + d) + c * (l + e), from + 0.35, at.z + c * (a + d) - s * (l + e));
        for (const w of this.world.solids)
          if (!w.object) {
            const h = w.bvh.raycastFirst(ray, THREE.DoubleSide, 0, 0.8);
            if (h) y = Math.max(y, h.point.y);
          }
      }
      if (y > from + limit || y < from - limit) return null;
      out.push(y > -Infinity ? y : from);
    }
    return out;
  }
  /** Puts the driver's eyes where the seat is now. */
  private settle() {
    const [x, y, z] = this.cfg.seat;
    const { eye, way } = this.seat;
    eye.set(x, z, -y).applyMatrix4(this.root.matrixWorld);
    way.set(Math.sin(this.heading), 0, Math.cos(this.heading));
  }

  /** Where the driver cuts grass right now: x and y of the house, and the way it faces. Null while the blades are up, or while it is pulled free. */
  get cuts(): [number, number, number] | null {
    return this.was && !this.tow ? [this.at.x, -this.at.z, this.heading] : null;
  }
  /** Blades come down on the lawn by themselves and go up again when it leaves. */
  private cutting(dt: number) {
    const { grass, cut, renderer } = this.world;
    const f = [Math.sin(this.heading), -Math.cos(this.heading)];
    const x = this.at.x;
    const y = -this.at.z;
    const on = (a: number, l: number) => {
      const u = x + f[0] * a - f[1] * l;
      const v = y + f[1] * a + f[0] * l;
      return !!grass?.open(u, v) && (!cut || cut.ours(u, v));
    }; // the neighbors' grass is short already
    const down =
      this.riding &&
      this.since > 0.95 &&
      [
        [0.25, 0.3],
        [0.25, -0.3],
        [-0.25, 0],
        [0.7, 0],
      ].filter(([a, l]) => on(a, l)).length > 2;
    this.lifted = THREE.MathUtils.clamp(this.lifted + (down ? -dt : dt) / 0.6, 0, 1);
    let fell = 0;
    if (cut) {
      cut.over.value.set(x, y, f[0], f[1]);
      const now = line(x, y, this.heading);
      if (this.lifted > 0.3 || !this.riding) this.was = null;
      else if (!this.was) this.was = now;
      else if (Math.max(...now.map((p, i) => Math.hypot(p[0] - this.was![i][0], p[1] - this.was![i][1]))) > 0.03) {
        const s = Math.sign(this.speed) || 1;
        fell = cut.mow(renderer, [{ was: this.was, now, way: [f[0] * s, f[1] * s] }]);
        this.was = now;
      }
      if (grass) {
        const around = { solids: this.world.solids, fences: this.fences, self: this.solid, grass, cut, renderer };
        if (this.was) this.trimmer.pass(around, x, y, this.at.y, this.heading, dt);
        else this.trimmer.stop(around);
      }
    }
    this.load = THREE.MathUtils.damp(this.load, Math.min(1, fell / Math.max(dt, 0.001) / 1.6), fell ? 6 : 2.2, dt);
    if (this.load > 0.05 && !this.world.calm()) this.clippings.throw(this.root, this.load * 150 * dt, this.heights[1]);
  }

  /** Cuts along edges, see trim.ts. */
  readonly trimmer = new Trimmer();

  private show(dt: number) {
    const set = (n: string, angle: number, slide = 0) => {
      const p = this.parts.get(n);
      if (!p) return;
      if (slide) p.object.position.copy(p.at).addScaledVector(p.axis, slide);
      else {
        p.object.position.copy(p.at);
        p.object.quaternion.copy(p.rest).multiply(q.setFromAxisAngle(p.axis, angle));
      }
    };
    set('knuckle-left', this.steer);
    set('knuckle-right', this.steer);
    set('steering-wheel', this.steer * 5);
    ['wheel-front-left', 'wheel-front-right', 'wheel-rear-left', 'wheel-rear-right'].forEach((n, k) =>
      set(n, this.spun[k]),
    );
    const lift = this.riding || this.driven || this.lifted < 1 ? this.lifted : 0;
    const k = lift * lift * (3 - 2 * lift);
    this.raised = THREE.MathUtils.damp(this.raised, k, 9, dt);
    const deck = this.parts.get('deck');
    const lever = this.parts.get('lift-lever');
    if (deck) deck.object.position.copy(deck.at).addScaledVector(deck.axis, deck.travel * this.raised);
    if (lever) set('lift-lever', THREE.MathUtils.degToRad(lever.travel) * this.raised);
    if (this.riding) this.settle();
    if (this.power > 0.01 && !this.world.calm()) {
      this.shake += dt * 26 * this.power;
      const w = this.parts.get('steering-wheel');
      if (w) w.object.position.y += Math.sin(this.shake * 6.283) * 0.0005;
      this.seat.eye.y += Math.sin(this.shake * 3.1) * 0.0006 * this.power;
    }
    if (this.riding || this.moving || this.driven) this.root.updateMatrixWorld(true);
  }
  private raised = 0;
  private shake = 0;
  private engine() {
    return this.root.localToWorld(new THREE.Vector3(0, 0.6, 0.55));
  }
  private hear() {
    const { sounds } = this.world;
    const at = this.engine();
    const on = this.driven || (this.riding && this.since > 0.85);
    sounds.hold('mower', 'engine', at, on);
    sounds.tune('mower', at, 0.72 + 0.5 * this.power - 0.06 * this.load, 0.7 + 0.3 * this.power);
    const spin = on && this.lifted < 0.6;
    sounds.hold('blades', 'blades', at, spin);
    sounds.tune('blades', at, 0.92 + 0.14 * this.power, 0.55 + this.load * 0.9);
  }
}

/** The soft dark patch that anything standing this close to the ground leaves on it. */
function shadow() {
  const m: any = new THREE.NodeMaterial();
  m.transparent = true;
  m.depthWrite = false;
  m.polygonOffset = true;
  m.polygonOffsetFactor = m.polygonOffsetUnits = -4;
  const along = positionLocal.y.abs();
  const side = positionLocal.x.abs();
  m.fragmentNode = tsl.vec4(
    0,
    0,
    0,
    float(1)
      .sub(clamp(smoothstep(0.55, 1.15, along).add(smoothstep(0.3, 0.72, side)), 0, 1))
      .mul(0.72),
  );
  const mesh = new THREE.Mesh(new THREE.PlaneGeometry(1.5, 2.4), m);
  mesh.rotation.x = -Math.PI / 2;
  mesh.position.y = 0.012;
  mesh.userData.role = 'shade';
  mesh.renderOrder = 1;
  return mesh;
}

/** Cut grass that flies out of the side and stays lying for a while. */
class Clippings {
  readonly mesh: THREE.Mesh;
  private geo = new THREE.InstancedBufferGeometry();
  private time = uniform(0);
  private next = 0;
  private owed = 0;
  private from: THREE.InstancedBufferAttribute;
  private way: THREE.InstancedBufferAttribute;
  private last = -99;

  constructor(
    world: MowerWorld,
    private count = 420,
  ) {
    const n = count;
    const f = (k: number) => {
      const a = new THREE.InstancedBufferAttribute(new Float32Array(n * k), k);
      a.setUsage(THREE.DynamicDrawUsage);
      return a;
    };
    this.from = f(4);
    this.way = f(4);
    this.geo.setAttribute(
      'position',
      new THREE.BufferAttribute(new Float32Array([-0.0021, 0, 0, 0.0021, 0, 0, 0.0004, 1, 0.12]), 3),
    );
    this.geo.setAttribute('start', this.from);
    this.geo.setAttribute('way', this.way);
    this.geo.instanceCount = 0;
    for (let i = 0; i < n; i++) this.from.setW(i, -99);
    const m: any = new THREE.NodeMaterial();
    m.side = THREE.DoubleSide;
    m.name = 'clippings';
    const from = attribute('start', 'vec4');
    const way = attribute('way', 'vec4');
    const shape = attribute('position', 'vec3');
    const nrm = varyingProperty('vec3', 'vClip');
    const tint = varyingProperty('float', 'vClipTint');
    m.positionNode = tsl.Fn(() => {
      const age = this.time.sub(from.w).toVar();
      const own = way.w.fract().toVar();
      const low = way.w.floor().div(1000).sub(8).toVar();
      const drag = float(1)
        .sub(exp(age.mul(-2.6)))
        .div(2.6)
        .toVar(); // way.w: the height of the ground in millimeters, plus a number of its own
      const y = from.y
        .add(way.y.mul(drag))
        .sub(age.sub(drag).mul(9.8 / 2.6))
        .toVar();
      const land = low.add(own.mul(0.02).add(0.012));
      const lies = smoothstep(0.0, 0.04, land.add(0.04).sub(y)).toVar();
      const spin = mix(age.mul(own.mul(14).add(6)), 0, lies)
        .add(own.mul(40))
        .toVar();
      const flat = own.mul(77).toVar();
      const dir = normalize(
        mix(
          vec3(spin.sin().mul(flat.cos()), spin.cos(), spin.sin().mul(flat.sin())),
          vec3(flat.cos(), 0.12, flat.sin()),
          lies,
        ),
      ).toVar();
      const side = normalize(cross(dir, vec3(0.3, 0.9, 0.2))).toVar();
      nrm.assign(cross(side, dir));
      tint.assign(own);
      const size = smoothstep(0, 0.03, age).mul(float(1).sub(smoothstep(5, 7.5, age)));
      const long = own.mul(0.018).add(0.014);
      return vec3(from.x.add(way.x.mul(drag)), max(y, land), from.z.add(way.z.mul(drag))).add(
        dir.mul(shape.y.mul(long)).add(side.mul(shape.x)).mul(size),
      );
    })();
    const c = new THREE.Color('#5f8a30');
    const d = new THREE.Color('#93b356');
    m.fragmentNode = foliage(world.sky, world.outside, {
      color: mix(vec3(c.r, c.g, c.b), vec3(d.r, d.g, d.b), tint),
      normal: normalize(mix(normalize(nrm).mul(faceDirection), vec3(0, 1, 0), 0.4)),
      open: float(0.9),
      thick: float(0.1),
      gloss: 0.4,
    });
    this.mesh = new THREE.Mesh(this.geo, m);
    this.mesh.frustumCulled = false;
    this.mesh.visible = false;
    this.mesh.userData.role = 'plant';
  }
  tick(dt: number) {
    this.time.value += dt;
    this.mesh.visible = this.time.value - this.last < 7.6;
  }
  /** Throws some more. ground: the height under the chute. */
  throw(mower: THREE.Object3D, many: number, ground: number) {
    this.owed += many;
    if (this.owed < 1) return;
    const p = new THREE.Vector3();
    const v = new THREE.Vector3();
    const r = (a: number, b: number) => a + Math.random() * (b - a);
    for (; this.owed >= 1; this.owed--) {
      const i = this.next;
      this.next = (this.next + 1) % this.count;
      p.set(-0.58, r(0.07, 0.15), r(-0.12, 0.12)).applyMatrix4(mower.matrixWorld);
      v.set(-r(1.6, 4.2), r(0.3, 1.9), r(-0.9, 0.6)).transformDirection(mower.matrixWorld).multiplyScalar(r(1.8, 4.2));
      this.from.setXYZW(i, p.x, p.y, p.z, this.time.value - Math.random() * 0.03);
      this.way.setXYZW(i, v.x, v.y, v.z, Math.floor((ground + 8) * 1000) + r(0.02, 0.98));
    }
    this.last = this.time.value;
    this.geo.instanceCount = this.count;
    this.from.needsUpdate = this.way.needsUpdate = true;
  }
}
