// Feeding the fish. A tin of food stands at each aquarium. A few shakes, the flakes drift down, and the fish come up for them. They are never ill, only a little more eager.
import * as THREE from 'three/webgpu';
import { TANKS } from '../../server/housework.ts';
import type { Chores } from '../chores';
import type { Shoal } from '../engine/fish';
import type { Steps } from '../engine/hands';
import { smooth } from '../engine/hands';
import type { Usable, World } from '../engine/world';
import type { Work } from './index';
import { Several } from './task';

const COUNT = 34;
const SIZE = 0.0042;
const SHAKES = 3;
const FLOAT = 1.6;
const SINK = 0.013; // seconds a flake lies on the water, and how fast it sinks then, in meters a second

interface Flake {
  at: THREE.Vector3;
  gone: boolean;
  born: number;
  turn: THREE.Euler;
  spin: number;
  size: number;
}
/** The food in one aquarium: one shape for all flakes, whose points are set anew while there are any. */
class Flakes {
  readonly mesh: THREE.Mesh;
  private all: Flake[] = [];
  private t = 0;
  private at = new THREE.Float32BufferAttribute(new Float32Array(COUNT * 24), 3);
  private normal = new THREE.Float32BufferAttribute(new Float32Array(COUNT * 24), 3);
  constructor(private shoal: Shoal) {
    const g = new THREE.BufferGeometry();
    const index: number[] = [];
    const uv: number[] = [];
    for (let i = 0; i < COUNT; i++) {
      const a = i * 8;
      index.push(a, a + 1, a + 2, a, a + 2, a + 3, a + 6, a + 5, a + 4, a + 7, a + 6, a + 4);
      uv.push(...Array.from({ length: 8 }, (_, k) => [(i % 7) / 7 + (k % 2) * 0.05, (i % 5) / 5]).flat());
    }
    g.setAttribute('position', this.at);
    g.setAttribute('normal', this.normal);
    g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
    g.setIndex(index);
    this.mesh = new THREE.Mesh(g);
    this.mesh.visible = false;
    this.mesh.frustumCulled = false;
    this.mesh.castShadow = this.mesh.receiveShadow = false;
    this.mesh.userData.lively = true;
  }
  /** Some more fall in here. */
  drop(p: THREE.Vector3, n: number) {
    const { water } = this.shoal;
    const r = (a: number) => (Math.random() - 0.5) * a;
    for (let i = 0; i < n && this.all.length < COUNT; i++)
      this.all.push({
        at: new THREE.Vector3(p.x + r(0.13), water.max.y - 0.001, p.z + r(0.07)).clamp(
          water.min.clone().addScalar(0.02),
          water.max.clone().addScalar(-0.001),
        ),
        gone: false,
        born: this.t + Math.random() * 0.35,
        turn: new THREE.Euler(r(0.5), r(6), r(0.5)),
        spin: r(1.6),
        size: SIZE * (0.6 + Math.random() * 0.9),
      });
    this.shoal.food = this.all;
  }
  tick(dt: number) {
    if (!this.all.length) return;
    this.t += dt;
    const { water } = this.shoal;
    this.all = this.all.filter(f => !f.gone && f.at.y > water.min.y + 0.03);
    this.shoal.food = this.all;
    this.mesh.visible = this.all.length > 0;
    const p = new THREE.Vector3();
    const n = new THREE.Vector3();
    for (let i = 0; i < COUNT; i++) {
      const f = this.all[i];
      const here = !!f && this.t >= f.born;
      if (here) {
        const age = this.t - f.born;
        const sinks = Math.max(0, age - FLOAT);
        if (sinks > 0) {
          f.at.y -= SINK * Math.min(1, sinks) * (0.7 + 0.6 * (f.size / SIZE)) * dt;
          f.turn.x += f.spin * dt;
          f.turn.z += f.spin * 0.7 * dt;
        }
        f.at.x += Math.sin(age * 1.3 + i) * 0.003 * dt;
        f.at.z += Math.cos(age * 1.1 + i * 2) * 0.003 * dt;
        n.set(0, 1, 0).applyEuler(f.turn);
      }
      for (let k = 0; k < 8; k++) {
        const c = k % 4;
        if (here)
          p.set((c === 0 || c === 3 ? -1 : 1) * f.size, 0, (c < 2 ? -0.7 : 0.8) * f.size)
            .applyEuler(f.turn)
            .add(f.at);
        else p.copy(water.min);
        this.at.setXYZ(i * 8 + k, p.x, p.y, p.z);
        const s = k < 4 ? -1 : 1;
        this.normal.setXYZ(i * 8 + k, n.x * s, n.y * s, n.z * s);
      }
    }
    this.at.needsUpdate = this.normal.needsUpdate = true;
  }
}

export class Aquariums implements Work {
  private task: Several;
  private tanks: { box: THREE.Box3; flakes: Flakes; tin: string; was: number; mine: boolean }[] = [];
  private since = 0;
  constructor(
    private world: World,
    chores: Chores,
  ) {
    this.task = new Several(chores, 'fish');
    for (const [i, item] of TANKS.entries()) {
      const s = world.shoals.find(s => s.item === item);
      const tin = `${item.replace(/-aquarium$/, '')}-fish-food`;
      const lid = world.carry.things.find(t => t.cfg.item === tin);
      if (!s || !lid) continue;
      const flakes = new Flakes(s.shoal);
      void world.carry.lit(flakes.mesh, 'petal-mum-orange', s.at).then(() => world.scene.add(flakes.mesh));
      this.tanks[i] = {
        box: s.shoal.water
          .clone()
          .expandByPoint(lid.home.at.clone().add(new THREE.Vector3(0, 0.1, 0)))
          .expandByPoint(lid.home.at)
          .expandByScalar(0.05),
        flakes,
        tin,
        was: -1,
        mine: false,
      };
    }
    world.offers.push((o, at) => this.offer(o, at));
  }
  /** What feeding the fish offers here. */
  offer(o: THREE.Object3D | null, at: THREE.Vector3): Usable | null {
    const { world } = this;
    const { carry } = world;
    if (carry.busy || carry.held) return null;
    const i = this.tanks.findIndex((t, i) => t && this.task.need(i) && t.box.containsPoint(at));
    return i < 0
      ? null
      : {
          label: () => 'Feed the fish',
          use: () => this.feed(i),
          also: () => {
            const lamp = world.usual(o, at);
            return lamp && { label: lamp.label(), use: lamp.use };
          },
        }; // the tank is also the switch of its lamp
  }
  /** The hand takes the tin, tips it over the water, and shakes it a few times. */
  private feed(i: number) {
    const { world, task } = this;
    const hands = world.doing;
    const tank = this.tanks[i];
    const tin = hands.carry.things.find(t => t.cfg.item === tank.tin)!;
    const { water } = this.world.shoals.find(s => s.item === TANKS[i])!.shoal;
    const face = hands.level;
    const eye = hands.eye;
    const over = eye
      .clone()
      .addScaledVector(new THREE.Vector3(0, 0, -1).applyQuaternion(face), 0.5)
      .clamp(water.min.clone().addScalar(0.1), water.max.clone().addScalar(-0.1))
      .setY(water.max.y + 0.17);
    const arm = new THREE.Vector3(0.25, -0.42, 0.85).normalize();
    const lean = (deg: number, k: number, up = 0) =>
      hands.hold(
        over.clone().setY(over.y + up),
        face.clone().multiply(new THREE.Quaternion().setFromAxisAngle(arm, THREE.MathUtils.degToRad(deg))),
        k,
      );
    tank.mine = true;
    const steps = function* (): Steps {
      hands.carry.take(tin);
      yield* hands.over(0.6, k => lean(20 + 120 * smooth(k), smooth(k)));
      for (let n = 0; n < SHAKES; n++) {
        yield* hands.over(0.13, k => lean(140, 1, -0.022 * k));
        world.sounds.play('shake', over, 0.94 + Math.random() * 0.12);
        tank.flakes.drop(over, Math.ceil(COUNT / SHAKES));
        yield* hands.over(0.2, k => lean(140, 1, -0.022 * (1 - k)));
      }
      task.done(i);
      yield* hands.over(0.4, k => lean(140 - 125 * smooth(k), 1 - 0.7 * smooth(k)));
      hands.carry.put(null);
    };
    hands.run(steps(), over, () => {
      tank.mine = false;
    });
  }
  tick(dt: number) {
    if ((this.since += dt) > 1) {
      this.since = 0;
      this.task.settle();
    }
    this.tanks.forEach((t, i) => {
      if (!t) return;
      const need = this.task.need(i);
      if (t.was > 0 && !need) {
        if (!t.mine) {
          const { water } = this.world.shoals.find(s => s.item === TANKS[i])!.shoal;
          t.flakes.drop(water.getCenter(new THREE.Vector3()), 22);
        }
        t.mine = false;
      }
      t.was = need;
      t.flakes.tick(dt);
    }); // somebody else fed them
  }
}
