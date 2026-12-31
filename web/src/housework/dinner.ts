// Dinner from the fridge: eggs with peppers, and cheese for those who like it. The steel pan from the cupboard goes on the stove, then in go the eggs, and then the peppers. It sets by itself, faster when
// somebody shakes the pan, and never burns. There is enough for two plates. Pan and plates are dirty afterwards and belong to the dishes. What is in the pan is its `state`, see engine/tableware.ts,
// so everybody sees the same and anybody can go on.
import * as THREE from 'three/webgpu';
import { Around } from '../engine/around';
import type { Thing } from '../engine/carry';
import { Smoke } from '../engine/cooking';
import { toThree } from '../engine/coords';
import { smooth, type Steps } from '../engine/hands';
import { reshape } from '../engine/flat';
import {
  CLEAN,
  cooks,
  DINNER,
  DINNER_CHEESE,
  DONE,
  EGGS,
  HALF,
  HOT,
  isDirty,
  RAW,
  SETTING,
  USED,
  WITH_CHEESE,
} from '../engine/tableware';
import { tsl } from '../engine/tsl';
import type { Usable, World } from '../engine/world';
import type { Dishes } from './dishes';
import type { Work } from './index';

const WARM = 9;
const SET = 15; // seconds until it is half set, and from there until it is done by itself
/** The right front burner, seen by whoever stands there, and which way the handle points: toward them, and a little to their right. */
const BURNER = toThree([3.632, 3.908, 0.9138]);
const HANDLE = -2.557;
const TOP = new THREE.Box3().setFromPoints([toThree([3.46, 3.49, 0.89]), toThree([4.19, 4.066, 0.99])]);
const Y = new THREE.Vector3(0, 1, 0);
const Z = new THREE.Vector3(0, 0, 1);
const TURN = new THREE.Quaternion().setFromAxisAngle(Y, HANDLE);
const Q = (axis: THREE.Vector3, a: number) => new THREE.Quaternion().setFromAxisAngle(axis, a);

export class Dinner implements Work {
  private pan: Thing | null;
  private since = 0;
  private was = -1;
  private glow = tsl.own(0);
  private ring: THREE.Mesh | null = null;
  private steam: Smoke | null = null;
  private bits = new Map<string, THREE.Mesh[]>();
  constructor(
    private world: World,
    private dishes: Dishes,
  ) {
    const { carry, doing } = world;
    this.pan = carry.things.find(t => t.cfg.item === 'cupboard-pan') ?? null;
    const room = world.plan.roomAt(BURNER.clone().add(new THREE.Vector3(0, 0.2, 0)));
    const group = world.kept.get('kitchen')?.group;
    if (!this.pan || !room || !group) return;
    // A radiant burner glows red through the glass around the pan.
    const m = new THREE.MeshBasicNodeMaterial({
      transparent: true,
      depthWrite: false,
      blending: THREE.AdditiveBlending,
    });
    const far = tsl.length(tsl.uv().sub(0.5)).mul(2);
    m.colorNode = tsl
      .vec3(1, 0.1, 0.012)
      .mul(tsl.smoothstep(1, 0.9, far))
      .mul(tsl.sin(far.mul(95)).mul(0.3).add(0.7))
      .mul(this.glow)
      .mul(0.16) as any;
    const ring = (this.ring = new THREE.Mesh(new THREE.CircleGeometry(0.119, 48).rotateX(-Math.PI / 2), m));
    ring.position.copy(BURNER);
    ring.position.y += 0.0004;
    this.steam = new Smoke(BURNER.clone().add(new THREE.Vector3(0, 0.02, 0)), room);
    this.steam.mesh.scale.setScalar(0.62);
    ring.name = 'burner';
    ring.visible = ring.castShadow = ring.receiveShadow = false;
    ring.userData.lively = true;
    ring.renderOrder = 1;
    for (const q of [ring, this.steam.mesh]) {
      group.add(q);
      q.updateMatrixWorld(true);
      world.view.include('kitchen', q);
    }
    reshape();
    world.putting.absorbed.push(
      () => this.on && this.stage >= HOT && this.stage < DONE && world.doing.eye.distanceTo(BURNER) < 1.6,
    );
    // What falls into the pan.
    const light = new Around(room);
    const put = (name: string, many: number, geometry: (i: number) => THREE.BufferGeometry, material: string) => {
      this.bits.set(
        name,
        Array.from({ length: many }, (_, i) => {
          const b = new THREE.Mesh(geometry(i));
          b.visible = b.castShadow = b.receiveShadow = false;
          b.userData.lively = true;
          void carry.lit(b, material, BURNER, light).then(() => doing.scene.add(b));
          return b;
        }),
      );
    };
    const cube = [0.125, 0.375].map(u => {
      const g = new THREE.BoxGeometry(0.011, 0.0035, 0.008);
      const a = g.getAttribute('uv');
      for (let i = 0; i < a.count; i++) a.setXY(i, u + (a.getX(i) - 0.5) * 0.015, 0.625 + (a.getY(i) - 0.5) * 0.015);
      return g;
    });
    const egg = new THREE.SphereGeometry(0.017, 16, 10).scale(1, 0.8, 1);
    const slice = new THREE.BoxGeometry(0.075, 0.003, 0.075);
    put('fridge-eggs', 3, () => egg, 'food-egg-yolk');
    put('fridge-peppers', 14, i => cube[+(i % 3 === 1)], 'produce-skins');
    put('burger-cheese', 3, () => slice, 'food-cheese-american');
    world.offers.push((o, at) => this.offer(o, at));
    this.hints();
  }

  private hints() {
    const { carry } = this.world;
    const before = (kind: string, say: (t: Thing) => string) => {
      const old = carry.hints.get(kind);
      carry.hints.set(kind, t => (carry.busy ? '' : say(t) || (old?.(t) ?? '')));
    };
    before('pan', t =>
      t !== this.pan
        ? ''
        : t.state > HOT
          ? 'It goes back on the stove'
          : this.dishes.empty(t)
            ? 'Put it on the stove to make dinner'
            : '',
    );
    before('plate', t =>
      this.dishes.empty(t) && this.on && this.stage >= DONE ? 'Dinner is in the pan on the stove' : '',
    );
    before('thing', t =>
      t.cfg.item === 'fridge-eggs'
        ? this.on && this.stage === HOT
          ? 'Crack them into the pan'
          : this.on
            ? ''
            : 'For dinner, put the steel pan on the stove'
        : t.cfg.item === 'fridge-peppers'
          ? this.on && this.stage === EGGS
            ? 'They go into the pan with the eggs'
            : this.on
              ? ''
              : 'For dinner, start with eggs in the steel pan'
          : '',
    );
  }
  private get stage() {
    return cooks(this.pan!.state).stage;
  }
  /** Whether the pan stands on its burner. */
  private get on() {
    const t = this.pan!;
    const p = t.put;
    return (
      t.holder < 0 &&
      t !== this.world.carry.held &&
      p?.[0] === 1 &&
      Math.hypot(p[1] - BURNER.x, p[3] - BURNER.z) < 0.03 &&
      Math.abs(p[2] - BURNER.y) < 0.02
    );
  }
  private get power() {
    return this.world.power.has('kitchen');
  }

  private offer(o: THREE.Object3D | null, at: THREE.Vector3): Usable | null {
    const { world, dishes, on } = this;
    const pan = this.pan!;
    const { carry } = world;
    const { held } = carry;
    if (carry.busy || !o) return null;
    let aimed = false;
    for (let q: THREE.Object3D | null = o; q; q = q.parent) if (q === pan.root) aimed = true;
    const stove = TOP.containsPoint(at);
    if (!(aimed && on) && !stove) return null;
    const say = (label: string): Usable => ({ label: () => label, use: () => {} });
    const { stage, cheese } = cooks(pan.state);
    if (held?.cfg.kind === 'pan')
      return held !== pan
        ? held.cfg.item === 'kitchen-pan'
          ? say('For dinner, take the steel pan from the cupboard')
          : null
        : dishes.empty(pan) || pan.state >= HOT
          ? { label: () => 'Put the pan on the stove', use: () => this.place() }
          : say('That pan has to be washed first');
    const { action } = carry;
    if (held?.cfg.kind === 'plate' && action) return { label: () => action.label, use: action.use }; // eating goes on, also in front of the stove
    if (!on || pan.state < HOT) return null;
    const take = () => ({ label: `Take the ${pan.cfg.say}`, use: () => carry.take(pan) });
    const next = !this.power
      ? 'The stove has no power'
      : stage === HOT
        ? 'It needs eggs from the fridge'
        : stage === EGGS
          ? 'It needs peppers from the fridge'
          : stage === RAW
            ? 'It has to set a little'
            : stage === DONE
              ? 'Dinner is ready. Get a clean plate'
              : 'There is enough for one more plate';
    if (!held) {
      return stage === SETTING
        ? {
            label: () => `Shake the pan${cheese ? '' : '<small>Cheese would be nice too</small>'}`,
            use: () => this.shake(),
            also: take,
          }
        : { ...say(next), also: take };
    }
    const { item } = held.cfg;
    if (item === 'fridge-eggs')
      return stage === HOT
        ? { label: () => 'Crack three eggs into the pan', use: () => this.add(held, EGGS) }
        : say(next);
    if (item === 'fridge-peppers')
      return stage === EGGS
        ? { label: () => 'Add the peppers', use: () => this.add(held, RAW) }
        : stage === HOT
          ? say('The eggs go in first')
          : say(next);
    if (item === 'burger-cheese')
      return cheese || stage === HALF
        ? say(next)
        : stage < RAW
          ? say('Cheese comes last')
          : { label: () => 'Put cheese on it', use: () => this.add(held, 0) };
    if (held.cfg.kind !== 'plate') return null;
    return !dishes.empty(held)
      ? isDirty(held.state) || !held.state
        ? say('That plate has to be washed first')
        : null
      : stage >= DONE
        ? { label: () => 'Serve dinner', use: () => this.serve(held) }
        : say('It is not ready yet');
  }

  private to(state: number) {
    const t = this.pan!;
    t.state = state;
    t.used = 0;
    this.world.carry.look(t);
    this.since = 0;
  }
  private place() {
    const { world } = this;
    const t = this.pan!;
    const { state } = t;
    world.power.try('kitchen');
    const hands = world.doing;
    const over = BURNER.clone().add(new THREE.Vector3(0, 0.05, 0));
    const at = (p: THREE.Vector3) => p.clone().add(t.grip.clone().applyQuaternion(TURN));
    const self = this;
    hands.run(
      (function* (): Steps {
        yield* hands.over(0.45, k => hands.hold(at(over), TURN, smooth(k)));
        yield* hands.over(0.15, k => hands.hold(at(over.clone().lerp(BURNER, k)), TURN));
        hands.carry.pose = null;
        world.carry.put({ point: BURNER.clone(), yaw: HANDLE, parent: world.kept.get('kitchen')!.group });
        self.to(state >= HOT ? state : HOT);
        world.sounds.play('click', BURNER, 0.8);
      })(),
      BURNER.clone(),
      () => {},
    );
  }

  /** Something from the fridge goes in. Its tray is held over the pan and tips. state: what the pan is then, or 0 for cheese, which goes with any. */
  private add(t: Thing, state: number) {
    const { world } = this;
    const hands = world.doing;
    const face = hands.level;
    const bits = this.bits.get(t.cfg.item)!;
    const eggs = state === EGGS;
    const side = new THREE.Vector3(0.13, 0.13, 0.02).applyQuaternion(face);
    const from = BURNER.clone().add(side);
    const middle = new THREE.Vector3(t.foot.x, t.foot.low + t.foot.high / 2, t.foot.z);
    const seconds = eggs ? 1.8 : 1.1;
    const end = () => {
      for (const b of bits) b.visible = false;
    };
    const hold = (tip: number, k: number, up = 0) => {
      const turn = face.clone().multiply(Q(Z, tip));
      hands.hold(
        from
          .clone()
          .add(new THREE.Vector3(0, up, 0))
          .add(t.grip.clone().sub(middle).applyQuaternion(turn)),
        turn,
        k,
      );
    };
    const self = this;
    let last = -1;
    hands.run(
      (function* (): Steps {
        yield* hands.over(0.5, k => hold(0, smooth(k)));
        yield* hands.over(seconds, k => {
          hold(
            eggs ? 0.1 : 0.55 * smooth(Math.min(1, k * 3)),
            1,
            eggs ? 0.012 * Math.abs(Math.sin(k * Math.PI * 3)) : 0.006 * Math.sin(k * 22),
          );
          bits.forEach((b, i) => {
            const start = eggs ? i / 3 : (i / bits.length) * 0.62;
            const f = (k - start) / (eggs ? 0.2 : 0.3);
            const a = i * 2.4 + 0.6;
            const r = bits.length > 3 ? 0.075 * Math.sqrt((i + 0.5) / bits.length) : 0.04;
            b.visible = f > 0 && f < 1;
            if (i > last && f > 0) {
              last = i;
              world.sounds.play(eggs ? 'click' : 'thud', BURNER, eggs ? 0.62 : 1.9, eggs ? 0.8 : 0.16);
            }
            if (!b.visible) return;
            b.position
              .copy(BURNER)
              .add(new THREE.Vector3(r * Math.cos(a), 0.012, r * Math.sin(a)))
              .addScaledVector(side, (1 - f) * 0.75);
            b.position.y = BURNER.y + 0.012 + 0.11 * (1 - f * f);
            b.rotation.set(eggs ? 0 : f * 5 + i, i, eggs ? 0 : f * 3);
            b.updateMatrixWorld();
          });
          if (
            k > (eggs ? 0.75 : 0.55) &&
            self.pan!.state < 40 &&
            self.stage !== state &&
            !(!state && cooks(self.pan!.state).cheese)
          ) {
            const now = self.pan!.state;
            const { since } = self;
            self.to(state || now + WITH_CHEESE);
            if (!state) self.since = since;
            world.sounds.play('sizzle', BURNER, 1.1, 1.2);
          }
        });
        end();
        yield* hands.over(0.3, k => hold(0, 1 - smooth(k)));
      })(),
      BURNER.clone(),
      end,
    );
  }

  /** The hand takes the handle and tosses what is in the pan. */
  private shake() {
    const { world } = this;
    const t = this.pan!;
    const hands = world.doing;
    const way = new THREE.Vector3(Math.sin(HANDLE), 0, Math.cos(HANDLE));
    const axis = Y.clone().cross(way);
    const grip = t.grip.clone().applyQuaternion(TURN);
    const rest = t.root.position.clone();
    const from = hands.below;
    const self = this;
    const back = () => {
      t.root.position.copy(rest);
      t.root.quaternion.copy(TURN);
      t.root.updateMatrixWorld(true);
    };
    hands.run(
      (function* (): Steps {
        hands.carry.come(from, TURN);
        yield* hands.over(0.42, k =>
          hands.hold(from.clone().lerp(BURNER.clone().add(grip), smooth(k)), TURN, 1, 'remote'),
        );
        let n = 0;
        yield* hands.over(1.5, k => {
          const s = k * 3;
          const a = Math.sin(s * Math.PI * 2) * Math.min(1, (1 - k) * 5);
          const off = way
            .clone()
            .multiplyScalar(0.032 * a)
            .add(new THREE.Vector3(0, 0.012 * (1 - Math.cos(s * Math.PI * 2)) * Math.min(1, (1 - k) * 5), 0));
          const turn = Q(axis, 0.11 * a).multiply(TURN);
          t.root.position.copy(rest).add(off);
          t.root.quaternion.copy(turn);
          t.root.updateMatrixWorld(true);
          hands.hold(BURNER.clone().add(off).add(t.grip.clone().applyQuaternion(turn)), turn, 1, 'remote');
          if (s >= n) {
            n++;
            world.sounds.play('sizzle', BURNER, 1.2, 1.5);
            world.sounds.play('click', BURNER, 0.55, 0.35);
          }
        });
        back();
        if (self.stage === SETTING) self.to(t.state + 1);
        yield* hands.over(0.34, k =>
          hands.hold(BURNER.clone().add(grip).lerp(hands.below, smooth(k)), TURN, 1, 'remote'),
        );
        hands.carry.pose = null;
      })(),
      BURNER.clone(),
      back,
    );
  }

  /** Half of it slides from the tipped pan onto the plate in the hand. */
  private serve(plate: Thing) {
    const { world } = this;
    const t = this.pan!;
    const hands = world.doing;
    const face = hands.level;
    const rest = t.root.position.clone();
    const toward = new THREE.Vector3(0, 0, 1).applyQuaternion(face);
    const beside = BURNER.clone()
      .add(new THREE.Vector3(0, 0.035, 0))
      .addScaledVector(toward, 0.235);
    const axis = Y.clone().cross(toward);
    const self = this;
    let done = false;
    const back = () => {
      t.root.position.copy(rest);
      t.root.quaternion.copy(TURN);
      t.root.updateMatrixWorld(true);
    };
    const hold = (k: number) => hands.hold(beside.clone().add(plate.grip.clone().applyQuaternion(face)), face, k);
    hands.run(
      (function* (): Steps {
        yield* hands.over(0.5, k => hold(smooth(k)));
        yield* hands.over(1.1, k => {
          hold(1);
          const a = Math.sin(Math.PI * Math.min(1, k)) ** 0.8;
          t.root.position
            .copy(rest)
            .add(new THREE.Vector3(0, 0.1 * a, 0))
            .addScaledVector(toward, 0.05 * a);
          t.root.quaternion.copy(Q(axis, 0.62 * a)).multiply(TURN);
          t.root.updateMatrixWorld(true);
          if (k > 0.5 && !done) {
            done = true;
            const { stage, cheese } = cooks(t.state);
            plate.state = cheese ? DINNER_CHEESE : DINNER;
            plate.used = 0;
            world.carry.look(plate);
            world.sounds.play('thud', beside, 1.6, 0.35);
            if (stage === HALF) {
              self.to(USED);
              world.carry.emptied(t);
            } else self.to(HALF + (cheese ? WITH_CHEESE : 0));
          }
        });
        back();
        world.sounds.play('clink', BURNER, 0.7, 0.4);
        yield* hands.over(0.3, k => hold(1 - smooth(k)));
      })(),
      BURNER.clone(),
      back,
    );
  }

  tick(dt: number) {
    const { pan, world, ring } = this;
    if (!pan || !ring) return;
    const { on } = this;
    const { stage } = this;
    const hot = on && pan.state >= HOT && this.power;
    const idle = pan.holder < 0 && pan !== world.carry.held;
    if (pan.state !== this.was) {
      this.was = pan.state;
      this.since = 0;
    }
    if (idle && !on && pan.state === HOT) {
      pan.state = CLEAN;
      world.carry.look(pan);
    } // taken off the stove again, with nothing in it
    if (hot && !world.carry.busy) {
      this.since += dt;
      if ((stage === RAW && this.since > WARM) || (stage === SETTING && this.since > SET)) this.to(pan.state + 1);
    }
    const { glow } = this;
    glow.value = THREE.MathUtils.damp(glow.value, hot ? 1 : 0, hot ? 0.8 : 0.35, dt);
    const shows = glow.value > 0.01;
    if (ring.visible !== shows) {
      ring.visible = shows;
      reshape();
    }
    const fries = hot && stage >= EGGS;
    world.sounds.hold('stove', 'sizzle', BURNER, fries);
    this.steam!.tick(dt, fries ? (stage >= DONE ? 0.3 : 0.2) : 0);
  }
}
