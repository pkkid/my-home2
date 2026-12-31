// Breakfast and drinks. Milk and juice from the fridge are poured into a glass or over cereal, the boxes from the pantry into a bowl, and a spoon goes in. Milk, juice, and cereal never run out.
import * as THREE from 'three/webgpu';
import type { Thing } from '../engine/carry';
import { smooth, type Steps } from '../engine/hands';
import { Around } from '../engine/around';
import { CEREALS, inBowl, isDirty, JUICE, meal, MILK, served, USED, USED_MILK } from '../engine/tableware';
import type { Usable, World } from '../engine/world';
import type { Dishes } from './dishes';

/** Which way the forearm goes from what is poured. The hand turns around it, as at the bar. */
const ARM = new THREE.Vector3(0.25, -0.42, 0.85).normalize();
const GRAINS = 9;
const DROP = 0.12;
const Q = (axis: THREE.Vector3, angle: number) => new THREE.Quaternion().setFromAxisAngle(axis, angle);

export class Meals {
  private streams = new Map<string, THREE.Mesh>();
  private grains = new Map<string, THREE.Mesh[]>();
  /** The light on what is poured, taken anew each time: at the start it is still that of a closed fridge. */
  private light: Around | null = null;
  constructor(
    private world: World,
    private dishes: Dishes,
  ) {
    const { carry, doing } = world;
    const milk = carry.things.find(t => t.cfg.item === 'fridge-milk');
    if (!milk) return;
    const at = milk.root.getWorldPosition(new THREE.Vector3());
    const light = new Around(world.plan.roomAt(at) ?? world.plan.outside);
    const plain = (m: THREE.Mesh) => {
      m.visible = m.castShadow = m.receiveShadow = false;
      m.userData.lively = true;
      return m;
    };
    for (const what of ['liquid-milk', 'liquid-orange']) {
      const m = plain(new THREE.Mesh(new THREE.CylinderGeometry(0.0045, 0.003, 1, 10, 1, true).translate(0, -0.5, 0)));
      void carry.lit(m, what, at, light).then(() => doing.scene.add(m));
      this.streams.set(what, m);
    }
    const ring = new THREE.TorusGeometry(0.0055, 0.0026, 6, 10);
    for (const what of ['food-cereal-golden', 'food-cereal-cocoa'])
      this.grains.set(
        what,
        Array.from({ length: GRAINS }, () => {
          const m = plain(new THREE.Mesh(ring));
          void carry.lit(m, what, at, light).then(() => doing.scene.add(m));
          return m;
        }),
      );
    world.offers.push(o => this.offer(o));
    this.light = light;
    carry.hints.set('carton', t =>
      carry.busy ? '' : t.cfg.item === 'fridge-milk' ? 'Pour it into a glass, or over cereal' : 'Pour it into a glass',
    );
    carry.hints.set('box', () => (carry.busy ? '' : 'Pour it into a bowl'));
    carry.hints.set('spoon', () => (carry.busy ? '' : 'Put it into a bowl of cereal'));
  }

  private offer(o: THREE.Object3D | null): Usable | null {
    const { carry } = this.world;
    const { held } = carry;
    if (!held || carry.busy || !o) return null;
    const { kind, item } = held.cfg;
    const aim = carry.things.find(t => {
      for (let q: THREE.Object3D | null = o; q; q = q.parent) if (q === t.root) return true;
      return false;
    });
    if (!aim) return null;
    const into = aim.cfg.kind;
    const say = (label: string): Usable => ({ label: () => label, use: () => {} });
    if ((kind === 'tumbler' || kind === 'bowl') && (into === 'carton' || into === 'box') && this.dishes.empty(held))
      return say(`Put the ${held.cfg.say} down first`);
    if (
      (kind !== 'carton' && kind !== 'box' && kind !== 'spoon') ||
      (into !== 'tumbler' && into !== 'bowl') ||
      !aim.put
    )
      return null;
    const { state } = aim;
    const clean = this.dishes.empty(aim);
    const m = meal(state); // in a cupboard it is taken, not filled
    if (into === 'tumbler') {
      if (kind !== 'carton') return null;
      const milk = item === 'fridge-milk';
      const to = milk ? MILK : JUICE;
      return clean || state === (milk ? USED_MILK : USED)
        ? {
            label: () => `Pour ${milk ? 'milk' : 'juice'} into the glass`,
            use: () =>
              this.pour(held, aim, to, milk ? 'drink-milk' : 'drink-juice', milk ? 'liquid-milk' : 'liquid-orange'),
          }
        : isDirty(state)
          ? say('That glass has to be washed first')
          : null;
    }
    if (!clean && !inBowl(state)) return say('That bowl has to be washed first');
    if (kind === 'spoon')
      return m.spoon
        ? null
        : {
            label: () => 'Put the spoon in',
            use: () => {
              aim.state = served({ ...m, spoon: true });
              carry.look(aim);
              carry.put(null);
              this.world.sounds.play('clink', aim.root.getWorldPosition(new THREE.Vector3()), 1.3, 0.6);
            },
          };
    if (kind === 'box') {
      const k = CEREALS.findIndex(c => item === `cereal-${c}`);
      return k < 0 || m.cereal >= 0 || m.milk
        ? null
        : {
            label: () => `Pour ${held.cfg.say} into the bowl`,
            use: () =>
              this.pour(
                held,
                aim,
                served({ ...m, cereal: k }),
                `cereal-${CEREALS[k]}`,
                k === 3 ? 'food-cereal-cocoa' : 'food-cereal-golden',
              ),
          };
    }
    return item !== 'fridge-milk' || m.milk
      ? null
      : m.cereal < 0
        ? say('The cereal goes in first')
        : {
            label: () => 'Pour milk over the cereal',
            use: () => this.pour(held, aim, served({ ...m, milk: true }), 'milk', 'liquid-milk'),
          };
  }

  /** from: what is poured. to: into what, and `state` afterwards. part: what rises in it. */
  private pour(from: Thing, to: Thing, state: number, part: string, what: string) {
    const { doing: hands, carry, sounds } = this.world;
    const face = hands.level;
    const right = new THREE.Vector3(1, 0, 0).applyQuaternion(face);
    const p = to.root.getWorldPosition(new THREE.Vector3());
    const rim = p.y + to.foot.low + (part.startsWith('drink') ? 0.12 : 0.063);
    const mouth = p
      .clone()
      .addScaledVector(right, 0.006)
      .setY(rim + 0.05);
    const low = p.y + 0.012;
    const tall = from.foot.low + from.foot.high - from.grip.y;
    const room = this.world.plan.roomAt(mouth);
    if (room) this.light?.follow(room, mouth);
    const stream = this.streams.get(what);
    const grains = this.grains.get(what) ?? [];
    const sound = stream ? 'pour' : 'cereal';
    const seconds = stream ? (part === 'milk' ? 1.2 : 1.6) : 1.5;
    const lean = (deg: number, k: number) => {
      const turn = face
        .clone()
        .multiply(Q(ARM, 2 * Math.asin(Math.min(1, Math.sin(THREE.MathUtils.degToRad(deg / 2)) / 0.906))));
      hands.hold(mouth.clone().sub(new THREE.Vector3(0, tall, 0).applyQuaternion(turn)), turn, k);
    };
    const end = () => {
      sounds.hold('serve', sound, p, false);
      if (stream) stream.visible = false;
      for (const g of grains) g.visible = false;
      from.state = 0;
      to.level = 1;
      to.rising = '';
      carry.look(from);
      carry.look(to);
    };
    const steps = function* (): Steps {
      from.state = 1;
      carry.look(from);
      yield* hands.over(0.5, k => lean(20 + 78 * smooth(k), smooth(Math.min(1, k * 1.3))));
      sounds.hold('serve', sound, p, true);
      to.state = state;
      to.used = 0;
      to.rising = part;
      if (stream) {
        stream.position.copy(mouth);
        stream.visible = true;
      }
      let t = 0;
      yield* hands.over(seconds, k => {
        lean(98 + 14 * k, 1);
        to.level = Math.max(0.001, k);
        carry.look(to);
        t = k * seconds;
        if (stream)
          stream.scale.set(1, Math.max(0.01, (mouth.y - low - (rim - low) * 0.75 * k) * Math.min(1, k * 6)), 1);
        for (const [i, g] of grains.entries()) {
          const f = ((t / DROP) * 0.55 + i / GRAINS) % 1;
          const n = Math.floor((t / DROP) * 0.55 + i / GRAINS) * 7 + i * 3;
          g.visible = f <= k * 12;
          g.position.set(
            mouth.x + 0.013 * Math.sin(n * 2.4),
            mouth.y - (mouth.y - low - 0.02) * f * f,
            mouth.z + 0.013 * Math.cos(n * 1.7),
          );
          g.rotation.set(n, n * 2 + f * 5, 0);
          g.updateMatrixWorld();
        }
      });
      end();
      yield* hands.over(0.35, k => lean(112 - 85 * smooth(k), 1 - smooth(k) * 0.4));
    };
    hands.run(steps(), p, end);
  }
}
