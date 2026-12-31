// The laundry. The clothes go from the basket into the washer, from there into the dryer, and are folded in the basket at the end. One number says how far they are,
// so that somebody else can go on. A machine runs in every visitor's house by itself. Whoever started it says when it is ready, and if they are gone, somebody else does.
import * as THREE from 'three/webgpu';
import { FINISHED, WAITS } from '../../server/chores.ts';
import { CYCLE } from '../../server/housework.ts';
import type { Chores } from '../chores';
import type { Thing } from '../engine/carry';
import { smooth, type Steps } from '../engine/hands';
import type { Opening } from '../engine/openings';
import type { Usable, World } from '../engine/world';
import type { Work } from './index';

/** How far the clothes are. */
const BASKET = 0;
const WASHER = 1;
const WASHING = 2;
const DRYER = 4;
const DRYING = 5;
const DRY = 6;
const FOLDED = 7;
const LATE = 3; // LATE: seconds the others wait for the one who started it
const Y = new THREE.Vector3(0, 1, 0);

interface Machine {
  say: string;
  door: Opening;
  box: THREE.Box3;
  /** Where the clothes lie in it. */
  in: THREE.Vector3;
  sound: 'washing' | 'drying';
  runs: number;
}

export class Laundry implements Work {
  private load: Thing | null;
  private stack: Thing | null;
  private machines: Machine[] = [];
  private basket = new THREE.Box3();
  private left = 0;
  private mine = false;
  private was = -1;
  private folding = 0;
  private power = true;
  constructor(
    private world: World,
    private chores: Chores,
  ) {
    const { carry } = world;
    const thing = (id: string) => carry.things.find(t => t.cfg.item === id) ?? null;
    this.load = thing('laundry-load');
    this.stack = thing('laundry-folded');
    if (!this.load || !this.stack) return;
    // Seen from the front of a machine: its middle, how far the clothes lie behind that, and how high.
    for (const [id, say, forward, up, low, high, runs] of [
      ['laundry-washer', 'washer', 0.1, 0.6, 0.5, 1.12, WASHING],
      ['laundry-dryer', 'dryer', 0.15, 0.342, 0.22, 0.92, DRYING],
    ] as const) {
      const door = world.openings.find(o => o.cfg.id === `${id}/${say}`);
      const at = world.cfg.placed?.[id];
      if (!door || !at) continue;
      const turn = THREE.MathUtils.degToRad(at[3] ?? 0);
      const put = (x: number, y: number, z: number) =>
        new THREE.Vector3(x, z, -y).applyAxisAngle(Y, turn).add(new THREE.Vector3(at[0], at[2], -at[1]));
      this.machines.push({
        say,
        door,
        box: new THREE.Box3().setFromPoints([put(-0.34, say === 'dryer' ? -0.85 : -0.39, low), put(0.34, 0.2, high)]),
        in: put(0, -forward, up),
        sound: say === 'washer' ? 'washing' : 'drying',
        runs,
      });
    }
    const { at } = this.stack.home;
    this.basket.set(
      new THREE.Vector3(at.x - 0.24, at.y - 0.03, at.z - 0.24),
      new THREE.Vector3(at.x + 0.24, at.y + 0.32, at.z + 0.24),
    );
    world.offers.push((_, at) => this.offer(at));
    carry.hints.set('load', () =>
      carry.busy
        ? ''
        : ([
            'The clothes go into the washer',
            '',
            '',
            'The clothes go into the dryer',
            '',
            '',
            'Fold the clothes at the basket',
          ][this.step] ?? ''),
    );
  }

  get step() {
    const s = this.chores.state('laundry');
    return !s
      ? -1
      : s[1] === FINISHED
        ? FOLDED
        : s[1] === WAITS
          ? BASKET
          : Math.min(DRY, Math.max(BASKET, Math.round((1 - s[2]) * FOLDED)));
  }
  private go(k: number) {
    const s = this.chores.state('laundry');
    if (s)
      this.chores.work('laundry', k === FOLDED ? 1 - s[0] : Math.min(0.97 - s[0], Math.max(0.01, k / FOLDED - s[0])), [
        [0, 1 - k / FOLDED],
      ]);
  }

  private offer(at: THREE.Vector3): Usable | null {
    const { step, load, world } = this;
    const { carry, doing } = world;
    const { eye } = doing;
    if (carry.busy || !load || step < 0 || step === FOLDED || (carry.held && carry.held !== load)) return null;
    const ray = new THREE.Ray(eye, at.clone().sub(eye).normalize());
    const far = eye.distanceTo(at) + 0.05;
    const aims = (b: THREE.Box3) => {
      const p = ray.intersectBox(b, new THREE.Vector3());
      return !!p && p.distanceTo(eye) < far;
    };
    const has = carry.held === load;
    const away = load.holder >= 0 || !!load.put;
    if (has && step === DRY && (this.basket.containsPoint(at) || aims(this.basket)))
      return { label: () => 'Fold the clothes', use: () => this.fold(load) };
    for (const [i, m] of this.machines.entries()) {
      if (!aims(m.box)) continue;
      const open = !!m.door.target;
      const from = i ? DRYER : WASHER;
      const also = () => ({
        label: `${open ? 'Close' : 'Open'} the ${m.say}`,
        use: () => {
          m.door.target = open ? 0 : 1;
        },
      });
      if (step === m.runs) return { label: () => `The ${m.say} is running`, use: () => {} };
      if (has)
        return open && step === from - 1
          ? { label: () => `Put the clothes into the ${m.say}`, use: () => this.fill(load, m, from), also }
          : null;
      if (step === from && !open)
        return {
          label: () => `Start the ${m.say}`,
          use: () => {
            if (!world.power.try('laundry')) return;
            this.mine = true;
            world.sounds.play('click', m.in, 0.9);
            this.go(m.runs);
          },
          also,
        };
      if (step === m.runs + 1 && open && !away)
        return {
          label: () => 'Take the clothes out',
          use: () => {
            carry.take(load);
            carry.look(load);
          },
          also,
        };
    }
    return null;
  }

  private fill(t: Thing, m: Machine, step: number) {
    const hands = this.world.doing;
    const face = hands.level;
    const to = m.in
      .clone()
      .add(t.grip.clone().applyQuaternion(face))
      .add(new THREE.Vector3(0, 0.05, 0));
    const front = m.box.getCenter(new THREE.Vector3());
    const above = m.say === 'washer';
    const from = above
      ? to.clone().setY(m.box.max.y + 0.16)
      : to
          .clone()
          .lerp(new THREE.Vector3(hands.eye.x, to.y, hands.eye.z), 0.5)
          .setY(Math.max(to.y, front.y));
    const self = this;
    const steps = function* (): Steps {
      yield* hands.over(0.45, k => hands.hold(from, face, smooth(k)));
      yield* hands.over(0.4, k => hands.hold(from.clone().lerp(to, smooth(k)), face));
      hands.carry.pose = null;
      self.go(step);
      self.place(t, m.in);
      self.world.sounds.play('thud', m.in, 1.5, 0.35);
    };
    hands.run(steps(), m.in, () => {});
  }
  private fold(t: Thing) {
    const hands = this.world.doing;
    const face = hands.level;
    const { at } = this.stack!.home;
    const over = at
      .clone()
      .add(new THREE.Vector3(0, 0.27, 0))
      .add(t.grip.clone().applyQuaternion(face));
    const self = this;
    const { sounds } = this.world;
    const steps = function* (): Steps {
      yield* hands.over(0.45, k => hands.hold(over, face, smooth(k)));
      for (let n = 0; n < 3; n++) {
        yield* hands.over(0.62, k =>
          hands.hold(
            over.clone().add(new THREE.Vector3(0, -0.13 * Math.sin(k * Math.PI), 0)),
            face
              .clone()
              .multiply(
                new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 0, 1), 0.35 * Math.sin(k * Math.PI * 2)),
              ),
          ),
        );
        sounds.play('thud', at, 1.6, 0.25);
        if (n === 1) {
          self.folding = 1;
        }
      }
      yield* hands.over(0.3, k => hands.hold(over.clone().add(new THREE.Vector3(0, -0.2 * k, 0)), face));
      hands.carry.pose = null;
      self.go(FOLDED);
      self.place(t, null);
      self.folding = 0;
    };
    hands.run(steps(), at, () => {
      self.folding = 0;
    });
  }
  /** Into a machine, or away. */
  private place(t: Thing, at: THREE.Vector3 | null) {
    this.world.carry.stow(t, t.home.parent, at ?? t.home.at, t.home.turn);
    if (!at) this.show(t, false);
  }
  private show(t: Thing, on: boolean) {
    if (t.root.visible === on) return;
    t.root.visible = on;
    this.world.carry.laid(t);
    this.world.sky.shadows.touch();
  }

  tick(dt: number) {
    const { load: t, stack, step, world, machines } = this;
    if (!t || !stack || step < 0 || machines.length < 2) return;
    const { carry, sounds } = world;
    const i = step >= DRYER ? 1 : 0;
    const m = machines[i];
    if (step !== this.was) {
      for (const q of machines) sounds.hold(q.sound, q.sound, q.in, this.power && step === q.runs);
      if (step === this.was + 1 && (this.was === WASHING || this.was === DRYING)) sounds.play('ready', m.in);
      if (step === m.runs) {
        this.left = CYCLE;
        m.door.target = 0;
      } else this.mine = false;
      this.was = step;
    }
    const power = world.power.has('laundry');
    if (power !== this.power) {
      this.power = power;
      for (const q of machines) sounds.hold(q.sound, q.sound, q.in, power && step === q.runs);
    } // it stops, and goes on when the power is back
    if (power && step === m.runs && (this.left -= dt) < (this.mine ? 0 : -LATE)) this.go(step + 1);
    this.show(stack, step === FOLDED || !!this.folding);
    world.picker.skip.add(stack.root);
    if (t.holder >= 0) return;
    if (t === carry.held) {
      if (step === FOLDED && !carry.busy) carry.put(null);
      else return;
    }
    if (step === FOLDED) {
      if (t.put) carry.home(t);
      this.show(t, false);
      world.picker.skip.add(t.root);
      return;
    }
    if (t.put) return;
    if (step === BASKET) {
      if (t.root.userData.stowed || !t.root.position.equals(t.home.at)) carry.home(t);
      world.picker.skip.delete(t.root);
      this.show(t, true);
      return;
    }
    if (!t.root.userData.stowed || !t.root.position.equals(m.in)) this.place(t, m.in);
    this.show(t, m.door.t > 0);
    world.picker.skip.add(t.root);
  }
}
