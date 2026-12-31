// Brushing teeth at the mirror of a bathroom. Only for the visitor, so nothing of it is sent.
import * as THREE from 'three/webgpu';
import type { Thing } from '../engine/carry';
import { toThree } from '../engine/coords';
import { smooth, type Steps } from '../engine/hands';
import type { Tap } from '../engine/water';
import type { Usable, World } from '../engine/world';
import type { Work } from '../housework/index';
import { needs } from '../needs';
import { at, box, carried, Shapes, turned } from '../yard/shapes';

const BATHS = ['hall-bath', 'primary-bath'];
const BRUSH = 9;
const AGAIN = 240; // seconds of brushing, and until the teeth can use it again

export class Teeth implements Work {
  private brush: Thing;
  private clean = 0;
  constructor(private world: World) {
    const s = new Shapes()
      .add(
        'plastic-blue-satin',
        turned(
          [
            [0, -0.07],
            [0.004, -0.0695],
            [0.0055, -0.062],
            [0.006, -0.03],
            [0.0052, 0.02],
            [0.0032, 0.05],
            [0.0028, 0.075],
          ],
          14,
        ),
      )
      .add('plastic-blue-satin', box(0.0105, 0.027, 0.004), at(0, 0.088, 0));
    for (let x = 0; x < 4; x++)
      for (let y = 0; y < 9; y++)
        s.add(
          y % 4 === 3 ? 'plastic-sky-blue' : 'plastic-white',
          new THREE.CylinderGeometry(0.0011, 0.0011, 0.0105, 5),
          at((x - 1.5) * 0.0025, 0.0772 + y * 0.0027, 0.007, Math.PI / 2),
        );
    s.add('ceramic-white-satin', new THREE.SphereGeometry(0.0042, 12, 8).scale(1, 2.2, 0.7), at(0, 0.088, 0.0135));
    const where = world.cfg.placed?.['hall-bath-mirror-cabinet'] ?? [0, 0, 0];
    this.brush = carried(
      world,
      {
        item: 'toothbrush',
        kind: 'tool',
        say: 'toothbrush',
        room: 'hall-bath',
        at: [where[0], where[1], -5],
        turn: 0,
        height: 0.17,
        grip: [0, 0, -0.03],
      },
      [s.group('toothbrush')],
    );
    this.brush.root.visible = false;
    world.offers.push((_, p) => this.offer(p));
  }
  private offer(p: THREE.Vector3): Usable | null {
    const { world } = this;
    const { carry } = world;
    if (carry.held || carry.busy || !world.fairly()) return null;
    for (const room of BATHS) {
      const c = world.cfg.placed?.[`${room}-mirror-cabinet`];
      if (!c) continue;
      const q = p
        .clone()
        .sub(toThree(c))
        .applyAxisAngle(new THREE.Vector3(0, 1, 0), -THREE.MathUtils.degToRad(c[3]));
      if (Math.abs(q.x) > 0.4 || q.z < -0.12 || q.z > 0.25 || q.y < -0.05 || q.y > 0.8) continue;
      const tap = world.taps.filter(t => t.cfg.room === room && t.cfg.kind === 'stream' && t.cfg.say === 'faucet')[0];
      return this.clean > 0 ? null : { label: () => 'Brush your teeth', reach: 1.8, use: () => this.go(tap ?? null) };
    }
    return null;
  }
  private go(tap: Tap | null) {
    const { world, brush } = this;
    const hands = world.doing;
    const { carry, sounds } = world;
    const self = this;
    const mine = { on: false };
    const at0 = hands.eye;
    const water = (on: boolean) => {
      if (tap && tap.on !== on && (on || mine.on)) {
        tap.use();
        mine.on = on;
      }
    };
    const sink = tap ? toThree(tap.cfg.at).add(new THREE.Vector3(0, -0.05, 0)) : hands.below;
    const p = new THREE.Vector3();
    const head = new THREE.Vector3(0, 0.118, 0);
    const clear = () => {
      sounds.hold('teeth', 'brushing', at0, false);
      water(false);
      brush.root.visible = false;
    };
    // Upright under the water, and lying across in front of the mouth, just below the view.
    const wet = hands.level.multiply(new THREE.Quaternion().setFromEuler(new THREE.Euler(-1.15, 0, 0.1)));
    const mouth = (t: number) => {
      const q = hands.camera().quaternion.clone();
      const side = Math.floor(t / 2.2) % 2 ? -1 : 1;
      const turn = q
        .clone()
        .multiply(
          new THREE.Quaternion().setFromEuler(new THREE.Euler(0.15 * Math.sin(t * 2.1), 0.12, 1.02 + 0.12 * side)),
        );
      const at = hands.eye.add(
        p
          .set(0.115 + 0.012 * Math.sin(t * 17) + 0.012 * side, -0.172 + 0.004 * Math.sin(t * 9), -0.25)
          .applyQuaternion(q),
      );
      return { at, turn };
    };
    hands.run(
      (function* (): Steps {
        yield* hands.reach(
          hands.eye.add(p.set(0.1, -0.12, -0.42).applyQuaternion(hands.level)).clone(),
          hands.level,
          'dart',
          () => sounds.play('click', at0, 1.3, 0.4),
        );
        hands.fetch(brush);
        water(true);
        const over = sink.clone().sub(head.clone().applyQuaternion(wet));
        yield* hands.over(0.5, k => hands.hold(over, wet, smooth(k)));
        yield* hands.over(0.5, () => hands.hold(over, wet, 1));
        water(false);
        let t = 0;
        yield* hands.over(0.45, k => {
          const m = mouth(0);
          hands.hold(over.clone().lerp(m.at, smooth(k)), wet.clone().slerp(m.turn, smooth(k)), 1);
        });
        yield* hands.over(BRUSH, k => {
          t = k * BRUSH;
          const m = mouth(t);
          const rest = t % 2.2 > 1.95;
          hands.hold(m.at, m.turn, 1);
          sounds.hold('teeth', 'brushing', hands.eye.add(p.set(0, -0.1, -0.12).applyQuaternion(hands.level)), !rest);
          if (!rest) sounds.tune('teeth', at0, 1.7 + 0.15 * Math.sin(t * 5), 0.5);
        });
        sounds.hold('teeth', 'brushing', at0, false);
        needs.did('teeth');
        self.clean = AGAIN;
        water(true);
        yield* hands.over(0.45, k => {
          const m = mouth(BRUSH);
          hands.hold(m.at.lerp(over, smooth(k)), m.turn.clone().slerp(wet, smooth(k)), 1);
        });
        yield* hands.over(1.1, k => hands.hold(over.clone().add(p.set(0.012 * Math.sin(k * 30), 0, 0)), wet, 1));
        sounds.play('sip', at0, 0.9, 0.8);
        water(false);
        yield* hands.over(0.35, k => hands.hold(over, wet, 1 - smooth(k)));
        carry.put(null);
        carry.pose = null;
        clear();
      })(),
      at0,
      clear,
    );
  }
  tick(dt: number) {
    this.clean = Math.max(0, this.clean - dt);
  }
}
