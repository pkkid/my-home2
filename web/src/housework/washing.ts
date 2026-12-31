// Soap. A visitor pumps some into the hand, or rubs the bar, and washes under running water: the hands at a sink, or all of themselves in a tub or under a shower. Soap without water does nothing,
// and neither does water without soap. All of it belongs to this visitor and is never sent. How much cleaner it makes them is in needs.ts.
import * as THREE from 'three/webgpu';
import { toThree } from '../engine/coords';
import { smooth, type Steps } from '../engine/hands';
import type { SoapConfig } from '../engine/scene';
import { Levers, wet, type Tap } from '../engine/water';
import { bathes, type Usable, type World } from '../engine/world';
import { needs } from '../needs';
import type { Work } from './index';

const HANDS = 30;
const BODY = 40;
const WASH = 4; // seconds until soap on the hands is gone, how long it lasts under a shower, and how long it takes to wash the hands
const NEAR = 0.9;
const TIPS = 0.075;
const BUBBLES = 150; // how close a faucet has to run to go on with it at once, and how far the finger tips are from the origin of the hand, in meters

/** THIS VISITOR IS SHOWERING OR BATHING, and where: set while they stand in a tub or under a shower and its water runs, or else null. The one place that says so. soap: seconds of soap left on them. */
export const bathing: { now: { kind: 'shower' | 'tub'; room: string; tap: Tap } | null; soap: number } = {
  now: null,
  soap: 0,
};

export class Washing implements Work {
  /** Seconds of soap left on the hands. */
  hands = 0;
  private pumps = new Map<string, Levers>();
  private pressed = '';
  private foam: THREE.InstancedMesh;
  private seeds = Array.from({ length: BUBBLES }, (_, i) => [
    i * 2.39996,
    ((i * 0.7549) % 1) * 2 - 1,
    0.35 + ((i * 0.5698) % 1) * 0.65,
  ]);
  constructor(private world: World) {
    const at = world.cfg.soaps?.[0]?.at;
    const m = (this.foam = new THREE.InstancedMesh(
      new THREE.IcosahedronGeometry(1, 1),
      wet((at && world.plan.roomAt(toThree(at))) ?? world.plan.outside, white),
      BUBBLES,
    ));
    m.visible = m.frustumCulled = m.castShadow = m.receiveShadow = false;
    m.renderOrder = 4;
    m.userData.lively = true;
    world.carry.wear(m);
    world.offers.push((o, at) => this.offer(o, at));
  }

  private offer(o: THREE.Object3D | null, at: THREE.Vector3): Usable | null {
    const { world } = this;
    if (world.carry.busy || world.carry.held || !o) return null;
    const on = (parts: string[]) => {
      const all = parts.map(n => world.objects.get(n));
      for (let q: THREE.Object3D | null = o; q; q = q.parent) if (all.includes(q)) return true;
      return false;
    };
    const soap = world.cfg.soaps?.find(s => on(s.parts));
    if (soap)
      return { label: () => (this.inside ? 'Wash with the soap' : 'Take some soap'), use: () => this.take(soap) };
    if (this.hands <= 0) return null;
    const tap =
      world.taps.find(t => t.cfg.kind === 'stream' && !t.cfg.knob && on(t.cfg.parts)) ??
      world.taps.find(
        t =>
          t.cfg.kind === 'stream' &&
          !t.cfg.knob &&
          toThree(t.cfg.at).setY(at.y).distanceTo(at) < 0.12 &&
          Math.abs(at.y - t.cfg.at[2]) < 0.4,
      );
    return tap
      ? {
          label: () => 'Wash your hands',
          use: () => this.wash(tap),
          also: () => ({ label: tap.label(), use: () => tap.use() }),
        }
      : null;
  }
  /** Whether the visitor stands in a tub or a shower, wet or dry. */
  private get inside() {
    const { eye } = this.world.doing;
    return this.world.cfg.baths?.find(b => bathes(b, eye)) ?? null;
  }

  private take(soap: SoapConfig) {
    const { world } = this;
    const doing = world.doing;
    const top = toThree(soap.at);
    const turn = doing.level;
    const back = new THREE.Vector3(-0.02, 0, TIPS).applyQuaternion(turn);
    const at = top
      .clone()
      .add(back)
      .add(new THREE.Vector3(0, soap.pump ? 0 : -0.01, 0));
    const body = !!this.inside;
    const self = this;
    const steps = function* (): Steps {
      yield* doing.reach(
        at,
        turn,
        'open',
        () => {
          if (soap.pump) {
            self.pressed = soap.item;
            world.sounds.play('squirt', top);
          } else world.sounds.play('lather', top, 1.1, 0.7);
        },
        soap.pump ? 0.4 : 0.7,
      );
      self.pressed = '';
      if (body) {
        bathing.soap = BODY;
        world.sounds.play('lather', doing.eye.add(new THREE.Vector3(0, -0.4, 0)));
        return;
      }
      self.hands = HANDS;
      const near = world.taps.find(
        t => t.cfg.kind === 'stream' && !t.cfg.knob && t.running && toThree(t.cfg.at).distanceTo(top) < NEAR,
      );
      if (near) yield* self.rinse(near, () => {});
    };
    doing.run(steps(), top, () => {
      this.pressed = '';
      this.foam.visible = false;
    });
  }

  /** The hand holds itself under the faucet, which it turns on for that. The foam grows, and the water takes it away. */
  private wash(tap: Tap) {
    let mine = false;
    const shut = () => {
      if (mine && tap.on) tap.use();
      mine = false;
    };
    const self = this;
    this.world.doing.run(
      (function* (): Steps {
        if (!tap.on) {
          tap.use();
          mine = true;
        }
        yield* self.rinse(tap, shut);
      })(),
      toThree(tap.cfg.at),
      () => {
        shut();
        this.foam.visible = false;
      },
    );
  }
  private *rinse(tap: Tap, shut: () => void): Steps {
    const { world, foam } = this;
    const doing = world.doing;
    const turn = doing.level;
    const front = new THREE.Vector3(0, 0, 1);
    const side = new THREE.Vector3(1, 0, 0);
    const under = toThree(tap.cfg.at).add(new THREE.Vector3(0, -0.085, 0));
    const from = doing.below;
    const wrist = new THREE.Vector3();
    const now = new THREE.Quaternion();
    const m = new THREE.Matrix4();
    const p = new THREE.Vector3();
    let clean = false;
    const hold = (k: number, s: number, much: number) => {
      now
        .copy(turn)
        .multiply(new THREE.Quaternion().setFromAxisAngle(front, 0.4 * Math.sin(s * 5)))
        .multiply(new THREE.Quaternion().setFromAxisAngle(side, 0.12 * Math.sin(s * 7)));
      const goal = under.clone().add(p.set(-0.025, -0.03, 0.02 * Math.sin(s * 6)).applyQuaternion(now));
      wrist.lerpVectors(from, goal, k);
      doing.hold(wrist, now, 1, 'open');
      foam.visible = much > 0.01;
      if (foam.visible) {
        this.seeds.forEach(([a, h, r], i) => {
          p.copy(MIDDLE).add(
            p2.set(Math.cos(a) * 0.04 * Math.sqrt(1 - h * h), Math.sin(a) * 0.05 * Math.sqrt(1 - h * h), h * 0.045),
          );
          const size = Math.max(1e-4, 0.012 * r * Math.min(1, Math.max(0, much * 1.7 - (i % 7) / 10)));
          m.makeScale(size, size, size);
          foam.setMatrixAt(i, m.setPosition(p));
        });
        foam.instanceMatrix.needsUpdate = true;
      }
    };
    doing.carry.come(from, turn);
    yield* doing.over(0.45, k => hold(smooth(k), 0, 0));
    world.sounds.play('lather', under);
    yield* doing.over(WASH, k => {
      hold(1, k * WASH, k < 0.35 ? k / 0.35 : Math.max(0, 1 - (k - 0.5) / 0.4));
      if (k > 0.85 && !clean) {
        clean = true;
        this.hands = 0;
        needs.did('hands');
      }
    });
    foam.visible = false;
    shut();
    yield* doing.over(0.36, k => {
      from.copy(doing.below);
      hold(1 - smooth(k), WASH * (1 - k), 0);
    });
    doing.carry.pose = null;
  }

  tick(dt: number, eye: { x: number; y: number; z: number }) {
    this.hands = Math.max(0, this.hands - (this.world.carry.busy ? 0 : dt));
    const { world } = this;
    const p = here.set(eye.x, eye.y, eye.z);
    const bath = world.cfg.baths?.find(b => bathes(b, p));
    const tap =
      bath &&
      world.taps.find(t => t.running && t.cfg.room === bath.room && (t.cfg.kind === 'spray' || t.cfg.say === 'tub'));
    bathing.now = tap ? { kind: tap.cfg.kind === 'spray' ? 'shower' : 'tub', room: bath!.room, tap } : null;
    if (bathing.now || !bath) bathing.soap = Math.max(0, bathing.soap - dt); // it waits for the water
    for (const s of world.cfg.soaps ?? [])
      if (s.pump) {
        let l = this.pumps.get(s.item);
        if (!l) {
          const o = world.objects.get(s.pump.object);
          if (!o) continue;
          this.pumps.set(s.item, (l = new Levers([s.pump], () => o)));
        }
        l.to(this.pressed === s.item ? 1 : 0, dt);
      }
  }
}
/** The middle of the hand, seen from its origin. */
const MIDDLE = new THREE.Vector3(0.025, 0.05, 0.005);
const p2 = new THREE.Vector3();
const white = 0.9;
const here = new THREE.Vector3();
