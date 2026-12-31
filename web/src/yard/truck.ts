// The garbage truck. It comes a little after the bin was left at the curb, an arm on its right side tips the bin over the hopper, and it leaves again. Nobody can be seen in it.
// Everybody sees the same: the visitor with the lowest number leads and tells where it is, and all others drive it on between two messages. Shapes: assets/garbage-truck-side-loader.
import * as THREE from 'three/webgpu';
import { CURB } from '../../server/yard.ts';
import { bend, halo, shine } from '../engine/car';
import { NEAR_LAYER } from '../engine/camera-layers';
import { reshape } from '../engine/flat';
import { solid, type Solid } from '../engine/player';
import { tsl } from '../engine/tsl';
import type { World } from '../engine/world';
const { uniform } = tsl;

const IDLE = 0;
const COMES = 1;
const WORKS = 2;
const LEAVES = 3;
const END = 124;
const PACE = 9;
const RADIUS = 0.5;
const LANE = -18.4;
const BESIDE = -18.0;
const STOP = CURB[0];
const NOSE = 3.73;
const SILENT = 2.5; // how far the street goes to both sides, meters a second, the wheels, its lane, where it stands beside the curb, how far it reaches ahead of the arm, and after how many quiet seconds somebody else leads
const SHAFT = [-0.9, 1.95, 0];
const PIN = [-1.05, 0.535, 0.385];
const FRONT = 2.55;
const WALLS: number[][] = [
  [-1.2, 0.35, 1.36, 1.2, 3.05, 3.7],
  [-1.2, 0.45, -5.0, 1.25, 3.4, 1.36],
]; // places on it, with its front to +z and its right side to -x
/** What the arm does, as seconds and values: how far it is out in meters, how far it is turned, and how far the fingers are open, both in degrees. */
const OUT = [
  [1.0, 0],
  [2.7, 1],
  [3.7, 1],
  [5.0, 0],
  [9.9, 0],
  [11.1, 1],
  [12.3, 1],
  [13.7, 0],
];
const TURN = [
  [3.4, 0],
  [3.9, 11],
  [4.7, 13],
  [7.2, 160],
  [7.5, 151],
  [7.75, 160],
  [8.0, 151],
  [8.25, 160],
  [8.7, 160],
  [10.7, 11],
  [11.2, 11],
  [11.7, 0],
];
const OPEN = [
  [0.5, 92],
  [1.5, 42],
  [2.7, 42],
  [3.3, -2],
  [11.7, -2],
  [12.3, 42],
  [13.0, 42],
  [13.8, 92],
];
const GRAB = 3.4;
const SPILL = 6.9;
const SET = 11.7;
const LONG = 14.4;
const REACHES = [
  [0.9, 2.8],
  [10.0, 11.8],
]; // when it has the bin, when the sack falls out, when the bin stands again, when it leaves, and when nobody may stand where the arm goes
const along = (list: number[][], t: number) => {
  if (t <= list[0][0]) return list[0][1];
  for (let i = 1; i < list.length; i++)
    if (t < list[i][0]) {
      const [a, v] = list[i - 1];
      const [b, w] = list[i];
      return v + (w - v) * THREE.MathUtils.smootherstep(t, a, b);
    }
  return list.at(-1)![1];
};
const soft = THREE.MathUtils.smoothstep;
const X = new THREE.Vector3(1, 0, 0);
const DOWN = new THREE.Vector3(0, -1, 0);

/** What the truck needs from the bin. */
export interface Load {
  /** Whether it stands at the curb and is full. */
  readonly waits: boolean;
  /** Where it stands. */
  readonly pose: THREE.Matrix4;
  /** Hangs it there, with the lid this far open, or lets it go. */
  hang(at: THREE.Matrix4 | null, lid?: number): void;
  /** The sack fell out. */
  spill(): void;
  /** Tells everybody that it is empty now. */
  emptied(): void;
  sack(): THREE.Object3D;
}

export class Truck {
  /** False if this house was packed without a truck. */
  readonly ready: boolean = false;
  private root = new THREE.Group();
  private slide = new THREE.Group();
  private arm = new THREE.Group();
  private fingers = [new THREE.Group(), new THREE.Group()];
  private wheels: { object: THREE.Object3D; rest: THREE.Quaternion }[] = [];
  private meshes: THREE.Mesh[] = [];
  private lights: THREE.Mesh[] = [];
  private trip = 0;
  private phase = IDLE;
  private x = 0;
  private speed = 0;
  private t = 0;
  private roll = 0;
  private lean = 0;
  private high = new Map<number, number>();
  private solid!: Solid;
  private reach = 0;
  private quiet = 0;
  private since = 0;
  private said = [0];
  private leads = true;
  private hold: THREE.Matrix4 | null = null;
  private had = false;
  private again = 0;
  private sack: THREE.Object3D | null = null;
  private fall = new THREE.Vector3();
  private night = uniform(0);
  private brake = uniform(0);
  private flash = uniform(0);
  private clock = 0;
  constructor(
    private world: World,
    private load: Load,
  ) {
    const { objects, scene } = world;
    const parts = [...objects]
      .filter(([n]) => n.startsWith('garbage-truck/'))
      .map(([, o]) => o)
      .filter((o, _, all) => !all.includes(o.parent!));
    const name = (o: THREE.Object3D) =>
      String(o.userData.name ?? o.name)
        .split('/')
        .pop()!;
    const wheels = parts.filter(o => /wheel/.test(name(o)));
    if (wheels.length < 6) return;
    // The parts stand where the layout parks it. The groups start there, too, so that every part keeps its place in it.
    const mid = (what: RegExp) => {
      const all = wheels.filter(o => what.test(name(o)));
      return all
        .reduce((s, o) => s.add(o.getWorldPosition(new THREE.Vector3())), new THREE.Vector3())
        .divideScalar(all.length);
    };
    const front = mid(/front/);
    const way = front.clone().sub(mid(/rear/)).setY(0).normalize();
    const { root, slide, arm, fingers } = this;
    root.name = 'garbage-truck';
    root.position.copy(front).addScaledVector(way, -FRONT);
    root.position.y -= RADIUS;
    root.rotation.y = Math.atan2(way.x, way.z);
    slide.position.fromArray(SHAFT);
    fingers.forEach((f, i) => f.position.set(PIN[0] - SHAFT[0], PIN[1] - SHAFT[1], i ? -PIN[2] : PIN[2]));
    root.add(slide.add(arm.add(...fingers)));
    scene.add(root);
    root.updateMatrixWorld(true);
    for (const o of parts) {
      const n = name(o);
      (/finger-front/.test(n)
        ? fingers[0]
        : /finger-back/.test(n)
          ? fingers[1]
          : /arm/.test(n)
            ? arm
            : /slide/.test(n)
              ? slide
              : root
      ).attach(o);
    }
    this.wheels = wheels.map(object => ({ object, rest: object.quaternion.clone() }));
    root.traverse(o => {
      const m = o as THREE.Mesh;
      if (!m.isMesh) return;
      this.meshes.push(m);
      delete m.userData.spot;
      m.userData.lively = true;
      m.castShadow = m.receiveShadow = true;
    });
    const keep = (m: THREE.Mesh, name: string) => {
      m.name = name;
      m.layers.set(NEAR_LAYER);
      m.castShadow = m.receiveShadow = false;
      m.userData.lively = true;
      m.renderOrder = 2;
      this.lights.push(m);
      root.add(m);
    };
    shine(
      keep,
      {
        shade: [3.1, 9.3, -0.62],
        front: 3.7,
        heads: [
          [-0.9, 1.12, 3.66],
          [0.9, 1.12, 3.66],
        ],
        tails: [
          [-1.09, 0.83, -4.94],
          [1.09, 0.83, -4.94],
        ],
      },
      this.night,
      this.brake,
    );
    halo(keep)(
      'truck-beacons',
      [
        [-0.78, 3.14, 2],
        [0.78, 3.14, 2],
      ],
      [1, 0.42, 0.05],
      0.42,
      this.flash,
      false,
    );
    const walls = WALLS.map(
      ([a, b, c, d, e, f]) =>
        new THREE.Mesh(new THREE.BoxGeometry(d - a, e - b, f - c).translate((a + d) / 2, (b + e) / 2, (c + f) / 2)),
    );
    for (const w of walls) w.applyMatrix4(root.matrixWorld), w.updateMatrixWorld(true);
    this.solid = solid(walls, root);
    this.reach = this.solid.reach;
    world.solids.push(this.solid);
    (this as { ready: boolean }).ready = true;
    this.show(false);
    world.shared.set('truck', { start: '0', news: () => this.said, hear: v => this.hear(v) });
  }
  get idle() {
    return this.phase === IDLE;
  }
  /** While its arm works, nobody can take the bin. */
  get works() {
    return this.phase === WORKS;
  }
  private show(on: boolean) {
    for (const m of [...this.meshes, ...this.lights]) m.visible = on;
    this.solid.reach = on ? this.reach : -1e9;
    reshape();
  }

  // ------------------------------------------------ the same for everybody

  /** Whether this visitor leads. */
  private first() {
    const { world } = this;
    for (let i = 0; i < world.who; i++) if (world.dartroom.spot(i)) return this.quiet > SILENT + i;
    return true;
  }
  private tell() {
    this.since = 0;
    this.said =
      this.phase === IDLE
        ? this.trip
          ? [this.trip, IDLE]
          : [0]
        : [this.trip, this.phase, Math.round(this.x * 100), Math.round(this.speed * 100), Math.round(this.t * 100)];
  }
  private hear(v: number[]) {
    const [trip, phase = IDLE, x = 0, speed = 0, t = 0] = v;
    this.said = v;
    this.quiet = 0;
    if (
      !trip ||
      (trip < this.trip && this.trip - trip < 500) ||
      (trip === this.trip && phase < this.phase && phase !== IDLE)
    )
      return;
    if (phase === IDLE) {
      this.trip = trip;
      if (this.phase !== IDLE) this.away();
      return;
    }
    const anew = this.idle || trip !== this.trip || phase !== this.phase;
    if (anew) {
      if (this.idle) this.show(true);
      else if (this.phase === WORKS) this.free();
      this.trip = trip;
      this.phase = phase;
    }
    const dx = x / 100 - this.x;
    const dt = t / 100 - this.t;
    this.x += anew || Math.abs(dx) > 5 ? dx : dx * 0.3;
    this.t += anew || Math.abs(dt) > 1 ? dt : dt * 0.3;
    if (anew || Math.abs(dx) > 5) this.speed = speed / 100;
  }
  private next(phase: number) {
    this.phase = phase;
    this.t = 0;
    if (this.leads) this.tell();
  }
  /** Sets off. */
  come() {
    if (!this.ready || !this.idle) return;
    this.trip = (this.trip % 9999) + 1;
    this.x = END;
    this.speed = PACE;
    this.had = false;
    this.show(true);
    this.next(COMES);
    this.tell();
  }
  private free() {
    this.hold = null;
    this.load.hang(null);
  }
  private away() {
    const { sounds, life } = this.world;
    this.free();
    this.phase = IDLE;
    this.show(false);
    life.slow = null;
    sounds.hold('truck', 'truck', this.root.position, false);
    sounds.hold('truck-arm', 'hydraulic', this.root.position, false);
    if (this.sack) this.sack.visible = false;
    this.world.sky.shadows.touch();
  }

  // ------------------------------------------------ driving

  private height(x: number) {
    const at = (k: number) => {
      let h = this.high.get(k);
      if (h === undefined) {
        const a = k * 4;
        const y = this.lane(a);
        h = this.world.picker.aim(new THREE.Ray(new THREE.Vector3(a, 1.5, -y), DOWN), 4)?.point.y ?? -0.93;
        this.high.set(k, h);
      }
      return h;
    };
    const k = Math.floor(x / 4);
    return THREE.MathUtils.lerp(at(k), at(k + 1), x / 4 - k);
  }
  /** Where it drives. It pulls over to the curb for the bin. */
  private lane(x: number) {
    return THREE.MathUtils.lerp(BESIDE, LANE, soft(Math.abs(x - STOP), 3, 17)) + bend(x);
  }
  /** How far it can go before it is too close to somebody on foot, the mower, the ladder, or the car. */
  private room() {
    const { world } = this;
    const all = world.life.walkers(world.eyes.position);
    const { ladder, life } = world;
    if (ladder) all.push(ladder.root.getWorldPosition(new THREE.Vector3()));
    let room = Infinity;
    for (const p of all) {
      const ahead = this.x - p.x;
      const side = Math.abs(-p.z - this.lane(p.x));
      if (ahead > -5.4 && p.y < 2 && side < (ahead > NOSE ? 2.5 : 1.75)) room = Math.min(room, ahead - NOSE - 2.6);
    }
    if (life.car?.close && life.car.at.x < this.x) room = Math.min(room, this.x - life.car.at.x - NOSE - 5);
    return room;
  }
  /** Whether somebody stands where the arm goes. */
  private crowded() {
    const { world } = this;
    return world.life
      .walkers(world.eyes.position)
      .some(p => Math.abs(p.x - this.x) < 1.0 && -p.z > -17.2 && -p.z < CURB[1] + 0.42 && p.y < 2.2);
  }

  tick(dt: number) {
    if (!this.ready) return;
    this.quiet += dt;
    if (this.idle) return;
    const { world, load } = this;
    const { sounds } = world;
    const was = this.speed;
    this.leads = this.first();
    this.clock += dt;
    if (this.phase === WORKS) this.work(dt);
    else {
      const left = this.x - STOP;
      if (this.phase === COMES && (!load.waits || left < -0.5)) this.next(LEAVES);
      const comes = this.phase === COMES;
      const goal = Math.max(
        0,
        Math.min(
          PACE,
          comes ? Math.sqrt(2 * 1.5 * Math.max(0, left)) + 0.08 : PACE,
          Math.sqrt(2 * 2.2 * Math.max(0, this.room())),
        ),
      );
      this.speed = goal < was ? Math.max(goal, was - 5 * dt) : Math.min(goal, was + 1.15 * dt);
      this.x -= comes ? Math.min(this.speed * dt, Math.max(0, left)) : this.speed * dt;
      if (comes && this.x - STOP < 0.004) {
        this.x = STOP;
        this.speed = 0;
        this.next(WORKS);
        sounds.play('airbrake', this.root.position);
      }
      if (this.x < -END) {
        this.away();
        if (this.leads) this.tell();
        return;
      }
      if (this.leads && this.had && this.phase === LEAVES && (this.again += dt) > 1) {
        this.again = 0;
        load.emptied();
      }
    }
    if (this.leads && (this.since += dt) > 0.25) this.tell();
    const slows = (was - this.speed) / Math.max(dt, 1e-4);
    this.brake.value = THREE.MathUtils.damp(this.brake.value, slows > 0.3 || this.speed < 0.05 ? 1 : 0, 14, dt);
    this.lean = THREE.MathUtils.damp(this.lean, THREE.MathUtils.clamp(slows, -2, 4) * 0.0035, 4, dt);
    const near = this.phase === WORKS || Math.abs(this.x - STOP) < 45;
    const beat = (this.clock * 1.4) % 1;
    this.night.value = world.light.moon;
    this.flash.value = near
      ? world.putting.outline.light.value *
        (world.still_
          ? 0.35
          : 0.9 * (Math.max(0, 1 - Math.abs(beat - 0.2) * 9) + 0.8 * Math.max(0, 1 - Math.abs(beat - 0.42) * 9)))
      : 0;
    this.place(this.speed * dt);
    this.drop(dt);
    world.life.slow =
      this.phase === LEAVES && this.x < STOP - 60 ? null : new THREE.Vector3(this.x + 5, 0, -this.lane(this.x + 5));
    if (!world.day.night && this.root.position.distanceTo(world.eyes.position) < 45) world.sky.shadows.touch();
    sounds.hold('truck', 'truck', this.root.position, sounds.awake);
    const pull = this.speed / PACE;
    const busy = this.phase === WORKS && this.busy(this.t);
    sounds.tune(
      'truck',
      this.root.position,
      0.82 + 0.5 * pull + (was < this.speed ? 0.16 : 0) + (busy ? 0.1 : 0),
      (0.5 + 0.5 * pull) * soft(END - Math.abs(this.x), 0, 35),
    );
    sounds.hold('truck-arm', 'hydraulic', this.arm.getWorldPosition(new THREE.Vector3()), busy && sounds.awake);
  }
  private busy(t: number) {
    return [
      [0.5, 5],
      [5.05, 8.5],
      [8.7, 13.8],
    ].some(([a, b]) => t > a && t < b);
  }

  // ------------------------------------------------ the arm

  private work(dt: number) {
    const {
      load,
      world: { sounds },
    } = this;
    const was = this.t;
    const passes = (t: number) => was < t && this.t >= t;
    const here = () => this.arm.getWorldPosition(new THREE.Vector3());
    if (REACHES.some(([a, b]) => was >= a && was < b) && this.crowded()) return;
    this.t += dt;
    // The bin keeps its place in the arm from the moment the fingers are closed. Somebody who comes later finds the same.
    if (this.t >= GRAB && this.t < SET && !this.hold && load.waits) {
      this.pose(2.9);
      this.place(0, false);
      this.hold = this.arm.matrixWorld.clone().invert().multiply(load.pose);
      this.had = true;
      sounds.play('thud', here(), 1.2, 0.6);
    }
    if (passes(SPILL) && this.hold) {
      load.spill();
      this.sack ??= this.world.scene.add(load.sack()).children.at(-1)!;
      const m = this.arm.matrixWorld.clone().multiply(this.hold);
      this.sack.visible = true;
      this.sack.position.set(0, 0.9, 0).applyMatrix4(m);
      this.sack.quaternion.setFromRotationMatrix(m);
      this.fall.set(0, 1.5, 0).transformDirection(m).multiplyScalar(1.5);
      if (this.leads) load.emptied();
    }
    for (const t of [7.5, 8.0]) if (passes(t)) sounds.play('clatter', here(), 0.7, 0.7);
    if (passes(SET)) {
      sounds.play('thud', here(), 0.9, 0.8);
      this.free();
    }
    if (passes(13.9)) sounds.play('airbrake', this.root.position, 1.15, 0.8);
    if (this.t >= LONG) {
      this.free();
      this.next(LEAVES);
    }
  }
  private pose(t: number) {
    const open = THREE.MathUtils.degToRad(along(OPEN, t));
    this.slide.position.x = SHAFT[0] - along(OUT, t);
    this.arm.rotation.z = -THREE.MathUtils.degToRad(along(TURN, t));
    this.fingers[0].rotation.y = open;
    this.fingers[1].rotation.y = -open;
  }
  private place(step: number, arm = true) {
    const { root, x, load } = this;
    const a = this.height(x + 3.2);
    const b = this.height(x - 2.6);
    const slope = (this.lane(x + 2.5) - this.lane(x - 2.5)) / 5;
    const turn = this.phase === WORKS ? along(TURN, this.t) : 0;
    root.position.set(x, (a * 2.6 + b * 3.2) / 5.8, -this.lane(x));
    root.rotation.set(
      -Math.atan2(b - a, 5.8) + this.lean,
      Math.atan2(-1, slope),
      0.007 * Math.sin(THREE.MathUtils.degToRad(Math.min(turn, 180))),
      'YXZ',
    );
    if (arm) this.pose(this.phase === WORKS ? this.t : 0);
    this.roll = (this.roll + step / RADIUS) % (Math.PI * 2);
    for (const w of this.wheels) w.object.quaternion.setFromAxisAngle(X, this.roll).multiply(w.rest);
    root.updateMatrixWorld(true);
    if (arm && this.hold)
      load.hang(this.arm.matrixWorld.clone().multiply(this.hold), THREE.MathUtils.degToRad(Math.max(6, turn - 90)));
  }
  /** The sack falls into the hopper. */
  private drop(dt: number) {
    const { sack, fall } = this;
    if (!sack?.visible) return;
    fall.y -= 9.8 * dt;
    sack.position.addScaledVector(fall, dt);
    sack.rotateX(1.6 * dt);
    sack.updateMatrixWorld(true);
    if (sack.position.y < this.root.position.y + 1.45) {
      sack.visible = false;
      this.world.sounds.play('thud', sack.position, 0.6, 0.7);
    }
  }
}
