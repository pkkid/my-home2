// Watering the houseplants. A thirsty one lets its leaves hang a little, and they look duller. The can stands by the kitchen sink, holds water for a few plants, and is filled at the faucet there.
import * as THREE from 'three/webgpu';
import { CANFUL } from '../../server/housework.ts';
import type { Chores } from '../chores';
import type { Thing } from '../engine/carry';
import { NEAR_LAYER } from '../engine/camera-layers';
import { calm } from '../engine/controls';
import { toThree } from '../engine/coords';
import { smooth, type Steps } from '../engine/hands';
import type { TendConfig } from '../engine/scene';
import { moved, touch } from '../engine/still';
import { tsl } from '../engine/tsl';
import { wet } from '../engine/water';
import type { Usable, World } from '../engine/world';
import type { Work } from './index';
import { Several } from './task';

const BEND = 0.5;
const SINK = 0.05; // how far a stem of a very thirsty plant leans over, in radians, and how much lower it stands
const DULL = new THREE.Color(0.86, 0.76, 0.52);
const DROOP = 0.35;
const RISE = 7; // what is left of the color of its leaves, how thirsty it looks at least, and seconds until it has recovered
const FULL = 2.4;
const POUR = 1.7; // seconds to fill the can, and to water one plant
/** On the can, seen from the middle of its roll: the end of the spout, and the middle of its opening. */
const SPOUT = new THREE.Vector3(-0.288, -0.021, 0);
const MOUTH = 0.11;
const LOW = 0.222;
const BACK = 0.033;
const ABOVE = 0.075;
const SIZE = 0.042;
const BOB = 0.008; // the drop over a thirsty plant: how far above its leaves, half its height, and how far it goes up and down, in meters
const Y = new THREE.Vector3(0, 1, 0);
const Z = new THREE.Vector3(0, 0, 1);

/** The green of one plant, upright and drooping. */
class Green {
  private parts: { mesh: THREE.Mesh; at: THREE.BufferAttribute; up: Float32Array; down: Float32Array }[] = [];
  private looks: { m: THREE.MeshStandardMaterial; color: THREE.Color }[] = [];
  private now = -1;
  readonly box: THREE.Box3;
  readonly soil: THREE.Vector3;
  ready = false;
  /** How high the leaves reach above the soil. */
  top: number;
  constructor(readonly cfg: TendConfig) {
    const [x, y, z] = cfg.at;
    const r = Math.max(cfg.size[0], cfg.size[1]) / 2 + 0.03;
    this.box = new THREE.Box3().setFromPoints([
      toThree([x - r, y - r, z - 0.02]),
      toThree([x + r, y + r, z + cfg.size[2] + 0.04]),
    ]);
    this.soil = toThree(cfg.at);
    this.top = cfg.size[2];
  }

  /** Where it stands now, if somebody carried it to another place. Null: it is in a hand. */
  stands(way: THREE.Vector3 | null | undefined) {
    return way === undefined
      ? { box: this.box, soil: this.soil }
      : way && { box: this.box.clone().translate(way), soil: this.soil.clone().add(way) };
  }
  /** Learns once where every point goes. */
  learn(find: (n: string) => THREE.Object3D | undefined) {
    const roots = this.cfg.parts.map(find);
    if (roots.some(o => !o)) return;
    this.ready = true;
    const all: THREE.Mesh[] = [];
    const box = new THREE.Box3();
    const p = new THREE.Vector3();
    const back = new THREE.Matrix4();
    for (const o of roots) {
      box.expandByObject(o!);
      o!.traverse(q => {
        if ((q as THREE.Mesh).isMesh) all.push(q as THREE.Mesh);
      });
    }
    this.soil.y = box.min.y + 0.004;
    const tall = (this.top = box.max.y - box.min.y);
    const wide = Math.max(box.max.x - box.min.x, box.max.z - box.min.z) / 2;
    const long = Math.hypot(tall, wide);
    for (const mesh of all) {
      const g = mesh.geometry;
      const old = g.getAttribute('position');
      const up = new Float32Array(old.count * 3);
      const down = new Float32Array(old.count * 3);
      back.copy(mesh.matrixWorld).invert();
      for (let i = 0; i < old.count; i++) {
        p.fromBufferAttribute(old, i);
        p.toArray(up, i * 3);
        p.applyMatrix4(mesh.matrixWorld);
        const x = p.x - this.soil.x;
        const z = p.z - this.soil.z;
        const y = p.y - this.soil.y;
        const r = Math.hypot(x, z);
        const s = Math.hypot(r, y);
        if (y > 0 && r > 1e-5) {
          const k = Math.min(1, s / long);
          const lean = Math.min(2.5, Math.atan2(r, y) + BEND * k * THREE.MathUtils.smoothstep(r, 0, 0.3 * wide));
          const out = (s * Math.sin(lean)) / r;
          p.set(this.soil.x + x * out, this.soil.y + s * Math.cos(lean) * (1 - SINK * k), this.soil.z + z * out);
        }
        p.applyMatrix4(back).toArray(down, i * 3);
      }
      const at = new THREE.BufferAttribute(up.slice(), 3);
      g.setAttribute('position', at);
      g.computeBoundingBox();
      g.computeBoundingSphere();
      this.parts.push({ mesh, at, up, down });
      const m = mesh.material as THREE.MeshStandardMaterial;
      if (!this.looks.some(l => l.m === m)) this.looks.push({ m, color: m.color.clone() });
    }
  }
  /** thirst: 0 is fresh, 1 hangs as far as it ever does. */
  show(thirst: number) {
    if (Math.abs(thirst - this.now) < 0.002 && (thirst || !this.now)) return false;
    this.now = thirst;
    for (const { mesh, at, up, down } of this.parts) {
      const a = at.array as Float32Array;
      for (let i = 0; i < a.length; i++) a[i] = up[i] + (down[i] - up[i]) * thirst;
      at.needsUpdate = true;
      moved(mesh);
    }
    for (const { m, color } of this.looks) {
      m.color.copy(color).lerp(new THREE.Color().copy(color).multiply(DULL), thirst);
      touch(m);
    }
    return true;
  }
}

/** A small blue drop over each plant that is thirsty. Only whoever holds the can sees them. */
class Drops {
  private mesh: THREE.InstancedMesh;
  private sizes: number[];
  private t = 0;
  private m = new THREE.Matrix4();
  private q = new THREE.Quaternion();
  constructor(world: World, n: number) {
    const line: THREE.Vector2[] = [];
    for (let i = 0; i <= 24; i++) {
      const a = (Math.PI * i) / 24;
      line.push(new THREE.Vector2(Math.sin(a) * Math.sin(a / 2) ** 1.4 * 0.74, Math.cos(a)));
    } // pointed above, round below
    const m: any = new THREE.MeshBasicNodeMaterial({ transparent: true, depthWrite: false });
    const { clamp, mix, normalView, positionViewDirection, vec3 } = tsl;
    const face = clamp(normalView.dot(positionViewDirection), 0, 1);
    const shine = clamp(normalView.dot(vec3(-0.42, 0.62, 0.66)), 0, 1).pow(38);
    m.colorNode = mix(vec3(0.01, 0.1, 0.55), vec3(0.03, 0.24, 0.95), face.mul(normalView.y.mul(0.3).add(0.7)))
      .add(shine.mul(0.8))
      .mul(world.putting.outline.light);
    m.opacityNode = mix(1, 0.88, face);
    m.name = 'thirst';
    m.fog = false;
    this.mesh = new THREE.InstancedMesh(new THREE.LatheGeometry(line.reverse(), 20), m, n);
    this.mesh.name = 'thirst';
    this.mesh.layers.set(NEAR_LAYER);
    this.mesh.frustumCulled = this.mesh.castShadow = this.mesh.receiveShadow = false;
    this.mesh.userData.lively = true;
    this.mesh.renderOrder = 6;
    this.mesh.visible = false;
    this.sizes = Array(n).fill(0);
    world.scene.add(this.mesh);
  }
  tick(dt: number, at: (i: number) => THREE.Vector3 | null) {
    if (!calm) this.t += dt;
    let any = false;
    this.sizes.forEach((was, i) => {
      const p = at(i);
      const size = (this.sizes[i] = THREE.MathUtils.clamp(was + (p ? dt : -dt) / 0.35, 0, 1));
      const k = smooth(size) * SIZE;
      if (p)
        this.m.compose(
          p.setY(p.y + ABOVE + SIZE + BOB * Math.sin(this.t * 1.9 + i * 1.7)),
          this.q,
          new THREE.Vector3(k, k, k),
        );
      else {
        this.mesh.getMatrixAt(i, this.m);
        const e = this.m.elements;
        const now = e[5];
        if (now > 1e-6) for (const j of [0, 5, 10]) e[j] = k;
      }
      any ||= size > 0;
      this.mesh.setMatrixAt(i, this.m);
    });
    if (any || this.mesh.visible) this.mesh.instanceMatrix.needsUpdate = true;
    this.mesh.visible = any;
  }
}

export class Houseplants implements Work {
  private task: Several;
  private plants: { green: Green; k: number }[];
  private stream: THREE.Mesh | null = null;
  private drops: Drops | null = null;
  private since = 0;
  constructor(
    private world: World,
    private chores: Chores,
  ) {
    this.task = new Several(chores, 'plants');
    this.plants = [...(world.cfg.tend ?? [])].sort((a, b) => a.n - b.n).map(cfg => ({ green: new Green(cfg), k: -1 }));
    if (!this.can) return;
    const s = new THREE.Mesh(
      new THREE.BufferGeometry(),
      wet(world.plan.roomAt(this.plants[0].green.soil) ?? world.plan.outside, tslWhite),
    );
    this.pour(s, new THREE.Vector3(), 0.1);
    s.visible = false;
    s.frustumCulled = false;
    s.castShadow = s.receiveShadow = false;
    s.renderOrder = 3;
    s.userData.lively = true;
    world.scene.add(s);
    this.stream = s;
    this.drops = new Drops(world, this.plants.length);
    world.offers.push((_, at) => this.offer(at));
    world.carry.hints.set('can', t =>
      t.state || world.carry.busy ? '' : 'The can is empty. Fill it at the kitchen sink or the tap behind the house',
    );
  }
  private get can(): Thing | null {
    return this.world.carry.things.find(t => t.cfg.kind === 'can') ?? null;
  }
  private get tap() {
    return this.world.taps.find(t => t.cfg.room === 'kitchen' && t.cfg.kind === 'stream') ?? null;
  }

  private offer(at: THREE.Vector3): Usable | null {
    const { carry } = this.world;
    const can = carry.held;
    if (can?.cfg.kind !== 'can' || carry.busy) return null;
    const { eye } = this.world.doing;
    const far = eye.distanceTo(at) + 0.05;
    const ray = new THREE.Ray(eye, at.clone().sub(eye).normalize()); // between two leaves the look goes through to the wall
    let i = -1;
    let best = far;
    this.plants.forEach((_, k) => {
      const now = this.task.need(k) ? this.at(k) : null;
      if (!now) return;
      const hit = ray.intersectBox(now.box, new THREE.Vector3());
      const d = hit?.distanceTo(eye) ?? Infinity;
      if (d < best) {
        best = d;
        i = k;
      }
    });
    if (i >= 0 && can.state) return { label: () => 'Water the plant', use: () => this.water(can, i) };
    const { tap } = this;
    if (!tap || can.state >= CANFUL) return null;
    const [x, y, z] = tap.cfg.at;
    if (Math.hypot(at.x - x, at.z + y) > 0.42 || at.y > z + 0.35 || at.y < z - 0.5) return null;
    return {
      label: () => 'Fill the watering can',
      use: () => this.fill(can),
      also: () => ({ label: tap.label(), use: () => tap.use() }),
    };
  }

  private at(i: number) {
    const { green } = this.plants[i];
    return green.stands(this.world.small.way(green.cfg.item));
  }
  /** The can stands in the sink while the water runs into it. */
  private fill(can: Thing) {
    const { world } = this;
    const hands = world.doing;
    const tap = this.tap!;
    const [x, y, z] = tap.cfg.at;
    const below = world.picker.aim(new THREE.Ray(new THREE.Vector3(x, z - 0.02, -y), new THREE.Vector3(0, -1, 0)), 0.7);
    if (!below) return;
    let mine = false;
    const put = new THREE.Vector3(x - MOUTH, below.point.y + 0.002, -y + BACK);
    const over = put.clone().add(new THREE.Vector3(MOUTH, LOW, 0));
    const level = new THREE.Quaternion();
    const shut = () => {
      if (mine && tap.on) tap.use();
      mine = false;
    };
    const steps = function* (): Steps {
      yield* hands.over(0.6, k =>
        hands.hold(
          over.clone().add(new THREE.Vector3(0, 0.22 * (1 - smooth(Math.max(0, k * 2 - 1))), 0.03 * (1 - k))),
          level,
          smooth(Math.min(1, k * 1.6)),
        ),
      );
      hands.carry.put({ point: put, yaw: 0, parent: can.home.parent });
      hands.carry.pose = null;
      if (!tap.on) {
        tap.use();
        mine = true;
      }
      yield* hands.over(FULL * (1 - (can.state / CANFUL) * 0.7));
      can.state = CANFUL;
      hands.carry.look(can);
      shut();
      yield* hands.over(0.35);
      hands.carry.take(can);
    };
    hands.run(steps(), over, shut);
  }

  private water(can: Thing, i: number) {
    const now = this.at(i);
    if (now)
      this.sprinkle(can, now.soil, Math.min(0.2, Math.max(0.07, (now.box.max.y - now.soil.y) * 0.6)), () =>
        this.task.done(i),
      );
  }
  /** Waters a spot from this high above it. */
  sprinkle(can: Thing, soil: THREE.Vector3, high: number, wet: () => void) {
    const { world } = this;
    const hands = world.doing;
    const stream = this.stream!;
    const face = hands.level;
    const right = new THREE.Vector3(1, 0, 0).applyQuaternion(face);
    const near = new THREE.Vector3(0, 0, 1).applyQuaternion(face);
    const tip = soil
      .clone()
      .addScaledVector(right, 0.045)
      .addScaledVector(near, 0.035)
      .setY(soil.y + high);
    const stop = () => {
      stream.visible = false;
      world.sounds.hold('watering', 'pour', soil, false);
    };
    const lean = (deg: number, k: number, up = 0) => {
      const turn = face.clone().multiply(new THREE.Quaternion().setFromAxisAngle(Z, THREE.MathUtils.degToRad(deg)));
      hands.hold(tip.clone().addScaledVector(Y, up).sub(SPOUT.clone().applyQuaternion(turn)), turn, k);
    };
    const steps = function* (): Steps {
      yield* hands.over(0.55, k => lean(4, smooth(k), 0.05));
      yield* hands.over(0.35, k => lean(4 + 28 * smooth(k), 1, 0.05 * (1 - smooth(k))));
      stream.visible = true;
      world.sounds.hold('watering', 'pour', soil, true);
      let done = false;
      yield* hands.over(POUR, k => {
        lean(32 + 5 * k, 1);
        draw(Math.min(1, k * 7));
        if (k > 0.55 && !done) {
          done = true;
          can.state--;
          hands.carry.look(can);
          wet();
        }
      });
      stop();
      yield* hands.over(0.45, k => lean(37 - 33 * smooth(k), 1 - smooth(k) * 0.6, 0.04 * k));
    };
    const draw = (k: number) => {
      this.pour(stream, right, high * k);
      stream.position.copy(tip);
    };
    draw(0.05);
    hands.run(steps(), soil, stop);
  }
  /** Water that falls from the spout, a little to the left, and gets thinner on the way. */
  private pour(m: THREE.Mesh, right: THREE.Vector3, far: number) {
    const N = 10;
    const S = 8;
    const p: number[] = [];
    const n: number[] = [];
    const index: number[] = [];
    for (let i = 0; i <= N; i++) {
      const y = (far * i) / N;
      const x = -0.16 * Math.sqrt((2 * y) / 9.81);
      const r = 0.0034 - (0.0014 * i) / N;
      for (let k = 0; k <= S; k++) {
        const a = (k / S) * Math.PI * 2;
        const c = Math.cos(a);
        const s = Math.sin(a);
        p.push(right.x * x + c * r, -y, right.z * x + s * r);
        n.push(c, 0, s);
        if (i < N && k < S) {
          const j = i * (S + 1) + k;
          index.push(j, j + 1, j + S + 1, j + 1, j + S + 2, j + S + 1);
        }
      }
    }
    const g = m.geometry;
    if (g.index) {
      (g.getAttribute('position') as THREE.BufferAttribute).copyArray(p).needsUpdate = true;
      return;
    }
    g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3));
    g.setAttribute('normal', new THREE.Float32BufferAttribute(n, 3));
    g.setIndex(index);
  }

  tick(dt: number) {
    if ((this.since += dt) > 1) {
      this.since = 0;
      this.task.settle();
    }
    const known = !!this.chores.state('plants');
    const holds = this.world.carry.held?.cfg.kind === 'can';
    this.drops?.tick(dt, i => {
      const p = holds && known && this.task.need(i) ? this.at(i) : null;
      return p && p.box.getCenter(new THREE.Vector3()).setY(this.plants[i].green.top + p.soil.y);
    });
    this.plants.forEach((p, i) => {
      if (!p.green.ready) p.green.learn(n => this.world.objects.get(n));
      if (!p.green.ready || !known) return;
      const need = this.task.need(i);
      const goal = need && DROOP + (1 - DROOP) * need;
      if (p.k === goal) return;
      p.k = p.k < 0 ? goal : p.k + Math.sign(goal - p.k) * Math.min(Math.abs(goal - p.k), dt / RISE);
      if (p.green.show(smooth(p.k))) this.world.sky.shadows.touch();
    });
  }
}
const tslWhite = 0.3;
