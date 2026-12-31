// The raised beds: they get dry, weeds come up between the vegetables, and some of it is ripe. The watering can is the one from the kitchen, weeds come out by hand, and what is picked goes into a basket that belongs in the kitchen.
import * as THREE from 'three/webgpu';
import { CANFUL } from '../../server/housework.ts';
import { BEDS, BRING, RIPE, WATER, WEED, WEEDS } from '../../server/yard.ts';
import type { Chores } from '../chores';
import type { Thing } from '../engine/carry';
import { smooth } from '../engine/hands';
import type { Usable, World } from '../engine/world';
import type { Work } from '../housework/index';
import type { Houseplants } from '../housework/plants';
import { Several } from '../housework/task';
import { at, below, carried, dice, leaf, settle, Shapes, show, turned, wire } from './shapes';

const NAMES = ['lettuce', 'peas', 'strawberries'];
const TAP = new THREE.Vector3(-0.55, 0.68, -11.32);
const BASKET = [1.62, 14.5, 0];
const SOAK = 5;
const FILL = 2.6; // the tap at the back wall, where the basket stands on the deck, seconds until a watered bed looks fresh, and until the can is full

/** Leaves in a flat star, as weeds with a taproot have them, and one stalk that goes to seed. */
function weed(seed: number) {
  const rnd = dice(seed);
  const s = new Shapes();
  for (let i = 0; i < 11; i++) {
    const l = 0.09 + rnd() * 0.07;
    s.add(
      'leaf-lettuce-green',
      leaf(l, l * 0.26, 0.15 + rnd() * 0.4, 0.25),
      at(0, 0.006, 0, -0.35 - rnd() * 0.5, i * 2.4 + rnd() * 0.4, 0),
    );
  }
  for (let i = 0; i < 6; i++)
    s.add(
      'leaf-pea',
      leaf(0.12 + rnd() * 0.06, 0.006, 0.3, 0.1),
      at(0, 0.004, 0, -0.95 - rnd() * 0.3, rnd() * 6.28, 0),
    );
  return s
    .add(
      'bark-twig-gray',
      turned(
        [
          [0.0005, -0.12],
          [0.003, -0.07],
          [0.0065, -0.015],
          [0.007, 0.004],
          [0, 0.006],
        ],
        8,
      ),
    )
    .group('weed');
}
/** A loose head of lettuce. */
function head(seed: number, r = 0.095) {
  const rnd = dice(seed);
  const s = new Shapes();
  for (let i = 0; i < 20; i++) {
    const k = i / 20;
    const l = r * (1.15 - 0.45 * k);
    s.add(
      'leaf-lettuce-green',
      leaf(l, l * 1.05, 0.1 - 0.5 * k, 0.35 + rnd() * 0.2),
      at(0, 0.006 + 0.03 * k, 0, -0.45 - 0.95 * k, i * 2.4, (rnd() - 0.5) * 0.3),
    );
  }
  return s;
}
const pod = (s: Shapes, m: THREE.Matrix4) => {
  const g = turned(
    [
      [0, 0],
      [0.002, 0.003],
      [0.0062, 0.016],
      [0.0072, 0.036],
      [0.0062, 0.057],
      [0.0015, 0.071],
      [0, 0.074],
    ],
    10,
  );
  g.scale(1, 1, 0.62);
  return s.add('stem-green', g, m);
};
const berry = (s: Shapes, m: THREE.Matrix4) => {
  s.add(
    'berry-strawberry',
    turned(
      [
        [0, 0],
        [0.006, 0.003],
        [0.0125, 0.014],
        [0.0148, 0.023],
        [0.012, 0.03],
        [0, 0.032],
      ],
      14,
    ),
    m.clone(),
  );
  for (let i = 0; i < 6; i++)
    s.add('leaf-strawberry', leaf(0.013, 0.006, 0.4, 0.1), m.clone().multiply(at(0, 0.031, 0, 0, i * 1.05, 0)));
  return s;
};

export class Garden implements Work {
  private task: Several;
  private weeds: { o: THREE.Object3D; p: THREE.Vector3 }[];
  private ripe: { o: THREE.Object3D; mid: THREE.Vector3 }[] = [];
  private basket: Thing;
  private thirst = BEDS.map(() => -1);
  private pulling = -1;
  private idle = 0;

  constructor(
    private world: World,
    private chores: Chores,
    private plants: Houseplants,
  ) {
    this.task = new Several(chores, 'garden');
    const { outside } = world.plan;
    const soil = (x: number, y: number) =>
      new THREE.Vector3(x, below(world, x, y, 0.55, 0.8, /^soil/)?.point.y ?? -0.2, -y);
    const rnd = dice(61);
    this.weeds = WEEDS.map(([x, y], i) => {
      const o = weed(31 + i);
      const p = soil(x, y);
      o.position.copy(p);
      o.visible = false;
      settle(world, o, outside);
      return { o, p };
    });
    const put = (o: THREE.Object3D, i: number) => {
      const [x0, y0, x1, y1] = BEDS[i];
      const mid = soil((x0 + x1) / 2, (y0 + y1) / 2);
      o.visible = false;
      settle(world, o, outside);
      this.ripe.push({ o, mid });
    };
    const heads = new THREE.Group();
    [
      [-0.57, 13.2],
      [-0.93, 13.63],
      [-0.57, 14.03],
    ].forEach(([x, y], i) => {
      const h = head(5 + i).group('lettuce');
      h.position.copy(soil(x, y));
      heads.add(h);
    });
    put(heads, 0);
    const pods = new Shapes();
    const foot = soil(-2.75, 13.6).y;
    for (let i = 0; i < 16; i++)
      pod(
        pods,
        at(
          -2.75 + (i % 2 ? 0.045 : -0.045) + (rnd() - 0.5) * 0.02,
          foot + 0.3 + rnd() * 0.55,
          -(13.05 + (i / 15) * 1.12),
          Math.PI + (rnd() - 0.5) * 0.5,
          rnd() * 6,
          (rnd() - 0.5) * 0.4,
        ),
      );
    put(pods.group('peas'), 1);
    const reds = new Shapes();
    for (let i = 0; i < 14; i++) {
      const x = (i % 2 ? -3.79 : -4.03) + (rnd() - 0.5) * 0.06;
      const y = 13.0 + (i / 13) * 1.15;
      const p = soil(x, y);
      berry(reds, at(p.x, p.y + 0.014, p.z, 1.35 + rnd() * 0.4, rnd() * 6.28, 0));
    }
    put(reds.group('strawberries'), 2);
    this.basket = this.weave();
    world.offers.push((_, p) => this.offer(p));
    world.carry.hints.set('basket', t =>
      world.carry.busy || !t.state
        ? ''
        : BEDS.some((_, i) => this.task.need(RIPE + i))
          ? 'There is more to pick'
          : 'Take it to the kitchen',
    );
  }
  /** A round basket with a handle, and what may lie in it. */
  private weave() {
    const { world } = this;
    const s = new Shapes().add(
      'seagrass-weaver',
      turned(
        [
          [0, 0],
          [0.12, 0],
          [0.128, 0.004],
          [0.15, 0.06],
          [0.165, 0.13],
          [0.172, 0.136],
          [0.17, 0.145],
          [0.16, 0.143],
          [0.143, 0.06],
          [0.118, 0.01],
          [0, 0.01],
        ],
        36,
      ),
    );
    for (const [r, y] of [
      [0.137, 0.02],
      [0.147, 0.045],
      [0.155, 0.07],
      [0.162, 0.095],
      [0.168, 0.12],
    ])
      s.add(
        'seagrass-weaver',
        wire(
          Array.from({ length: 24 }, (_, i) => {
            const a = (i / 24) * Math.PI * 2;
            return [Math.cos(a) * (r + (i % 2) * 0.004), y, Math.sin(a) * (r + (i % 2) * 0.004)];
          }),
          0.006,
          6,
          true,
        ),
      );
    const arch = (off: number) =>
      wire(
        Array.from({ length: 11 }, (_, i) => {
          const a = (Math.PI * i) / 10;
          return [Math.cos(a) * 0.166, 0.13 + Math.sin(a) * 0.165, off * Math.sin(a * 5)];
        }),
        0.0055,
      );
    s.add('seagrass-weaver', arch(0.005)).add('seagrass-weaver', arch(-0.005));
    const rnd = dice(9);
    const a = head(3, 0.085).group('basket-lettuce');
    const pods = new Shapes();
    const reds = new Shapes();
    a.position.set(-0.05, 0.03, -0.035);
    for (let i = 0; i < 11; i++)
      pod(
        pods,
        at(0.045 + (rnd() - 0.5) * 0.08, 0.055 + rnd() * 0.02, -0.055 + (rnd() - 0.5) * 0.05, 1.5, rnd() * 6.28, 0),
      );
    for (let i = 0; i < 12; i++)
      berry(
        reds,
        at(
          0.03 + (rnd() - 0.5) * 0.13,
          0.03 + rnd() * 0.03,
          0.065 + (rnd() - 0.5) * 0.05,
          1.4 + rnd(),
          rnd() * 6.28,
          0,
        ),
      );
    const deck = below(world, BASKET[0], BASKET[1], 0.6, 1)?.point.y ?? 0;
    const has = (bit: number) => ({ state: [1, 2, 3, 4, 5, 6, 7].filter(n => n & bit) });
    return carried(
      world,
      {
        item: 'garden-basket',
        kind: 'basket',
        say: 'basket',
        room: 'deck',
        at: [BASKET[0], BASKET[1], deck],
        turn: 35,
        height: 0.14,
        grip: [0, 0, 0.295],
        show: { 'basket-lettuce': has(1), 'basket-peas': has(2), 'basket-strawberries': has(4) },
      },
      [s.group('basket-body'), a, pods.group('basket-peas'), reds.group('basket-strawberries')],
    );
  }

  private offer(p: THREE.Vector3): Usable | null {
    const { world, task, basket } = this;
    const { carry } = world;
    const { held } = carry;
    if (carry.busy || this.chores.tour || !world.fairly()) return null;
    const can = held?.cfg.kind === 'can' ? held : null;
    if (can && can.state < CANFUL && p.distanceTo(TAP) < 0.42)
      return { label: () => 'Fill the watering can', use: () => this.fill(can) };
    const x = p.x;
    const y = -p.z;
    const i = BEDS.findIndex(([x0, y0, x1, y1]) => x > x0 - 0.12 && x < x1 + 0.12 && y > y0 - 0.12 && y < y1 + 0.12);
    if (i < 0 || p.y < -0.45 || p.y > 1.2) return null;
    const dry = task.need(WATER + i);
    const ripe = task.need(RIPE + i);
    if (can)
      return can.state && dry
        ? {
            label: () => 'Water the bed',
            reach: 2.4,
            use: () =>
              this.plants.sprinkle(
                can,
                this.ripe[i].mid
                  .clone()
                  .setX(THREE.MathUtils.clamp(x, BEDS[i][0] + 0.25, BEDS[i][2] - 0.25))
                  .setZ(-THREE.MathUtils.clamp(y, BEDS[i][1] + 0.25, BEDS[i][3] - 0.25)),
                0.26,
                () => task.done(WATER + i),
              ),
          }
        : null;
    if (held === basket)
      return ripe ? { label: () => `Pick the ${NAMES[i]}`, reach: 2.4, use: () => this.pick(i, p) } : null;
    if (held) return null;
    const near = this.weeds
      .map((w, k) => ({ w, k, d: Math.hypot(w.p.x - p.x, w.p.z - p.z) }))
      .filter(q => q.d < 0.5 && task.need(WEED + q.k))
      .sort((a, b) => a.d - b.d)[0];
    if (near) return { label: () => 'Pull the weed', reach: 2.4, use: () => this.pull(near.k) };
    return dry
      ? { label: () => 'This bed is dry. It needs the watering can or the hose', use: () => {} }
      : ripe
        ? { label: () => `The ${NAMES[i]} can be picked. The basket is on the deck`, use: () => {} }
        : null;
  }
  private pull(k: number) {
    const { world, task } = this;
    const { o, p } = this.weeds[k];
    const hands = world.doing;
    const turn = hands.level.multiply(new THREE.Quaternion().setFromEuler(new THREE.Euler(-0.7, 0, -0.3)));
    const grab = p.clone().add(new THREE.Vector3(0, 0.05, 0));
    const q = new THREE.Vector3();
    let out = false;
    this.pulling = k;
    const end = () => {
      this.pulling = -1;
      show(world, o, false);
      o.position.copy(p);
      o.rotation.set(0, 0, 0);
      if (out) task.done(WEED + k);
    };
    hands.run(
      (function* () {
        const from = hands.below;
        world.carry.come(from, turn);
        yield* hands.over(0.4, t => hands.hold(q.lerpVectors(from, grab, smooth(t)), turn, 1, 'open'));
        world.sounds.play('swish', p, 0.8, 0.6);
        yield* hands.over(0.45, t => {
          q.copy(grab);
          q.x += 0.008 * Math.sin(t * 30);
          q.y += 0.02 * t;
          hands.hold(q, turn, 1, 'open');
          o.rotation.z = 0.12 * Math.sin(t * 30);
          o.position.y = p.y + 0.02 * t;
        });
        out = true;
        world.sounds.play('thud', p, 1.8, 0.35);
        yield* hands.over(0.5, t => {
          q.lerpVectors(grab, hands.below, smooth(t));
          q.y += 0.12 * Math.sin(Math.PI * t);
          hands.hold(q, turn, 1, 'open');
          o.position.copy(q);
          o.position.y -= 0.05;
          o.rotation.z = 0.5 * t;
        });
        end();
      })(),
      p,
      end,
    );
  }
  /** The basket is held to the plants, and what is ripe goes in. */
  private pick(i: number, p: THREE.Vector3) {
    const { world, basket, task } = this;
    const hands = world.doing;
    const turn = hands.level;
    const near = p.clone().addScaledVector(p.clone().sub(hands.eye).setY(0).normalize(), -0.22);
    const to = near.setY(Math.max(this.ripe[i].mid.y + 0.42, p.y + 0.2));
    let got = false;
    hands.run(
      (function* () {
        yield* hands.over(0.5, k => hands.hold(to, turn, smooth(k)));
        for (let n = 0; n < 3; n++) {
          world.sounds.play('swish', to, 0.9 + n * 0.1, 0.5);
          yield* hands.over(0.32, k => {
            const q = to.clone();
            q.y += 0.014 * Math.sin(k * Math.PI);
            hands.hold(q, turn, 1);
          });
        }
        got = true;
        basket.state |= 1 << i;
        world.carry.look(basket);
        task.done(RIPE + i);
        world.sounds.play('thud', to, 1.5, 0.35);
        yield* hands.over(0.4, k => hands.hold(to, turn, 1 - smooth(k)));
      })(),
      to,
      () => {
        if (!got) hands.carry.pose = null;
      },
    );
  }
  /** Under the tap at the back wall. */
  private fill(can: Thing) {
    const { world } = this;
    const hands = world.doing;
    const ground = below(world, TAP.x, -TAP.z + 0.16, TAP.y - 0.15, 1.6);
    const put = new THREE.Vector3(TAP.x, ground?.point.y ?? -0.3, TAP.z - 0.18);
    const over = put.clone().add(new THREE.Vector3(0, 0.24, 0));
    const level = new THREE.Quaternion();
    const stop = () => world.sounds.hold('watering', 'pour', TAP, false);
    hands.run(
      (function* () {
        yield* hands.over(0.6, k => hands.hold(over.clone().setY(over.y + 0.2 * (1 - k)), level, smooth(k)));
        world.carry.put({ point: put, yaw: 0, parent: can.home.parent });
        world.carry.pose = null;
        world.sounds.play('click', TAP, 0.8);
        world.sounds.hold('watering', 'pour', TAP, true);
        yield* hands.over(FILL * (1 - (can.state / CANFUL) * 0.7));
        can.state = CANFUL;
        world.carry.look(can);
        stop();
        world.sounds.play('click', TAP, 0.7);
        yield* hands.over(0.3);
        world.carry.take(can);
      })(),
      over,
      stop,
    );
  }

  tick(dt: number) {
    const { world, chores, task, basket } = this;
    const raw = chores.tour ? [] : (chores.state('garden')?.slice(2) ?? []);
    task.settle();
    BEDS.forEach((_, i) => {
      const need = task.need(WATER + i);
      const goal = need && 0.4 + 0.6 * need;
      const was = this.thirst[i];
      const now = (this.thirst[i] =
        was < 0 ? goal : was + Math.sign(goal - was) * Math.min(Math.abs(goal - was), dt / SOAK));
      if (world.plots) world.plots.thirst[i].value = smooth(now);
      if (!(world.carry.busy && this.ripe[i].o.visible)) show(world, this.ripe[i].o, !!task.need(RIPE + i));
      else if (!task.need(RIPE + i)) show(world, this.ripe[i].o, false);
    });
    this.weeds.forEach(({ o }, k) => {
      if (k === this.pulling) return;
      const v = raw[WEED + k] ?? 0;
      show(world, o, v > 0.25);
      if (o.visible) o.scale.setScalar(0.3 + 0.7 * v);
    });
    if (
      !task.need(BRING) ||
      BEDS.some((_, i) => task.need(RIPE + i)) ||
      basket === world.carry.held ||
      basket.holder >= 0
    ) {
      this.idle = 0;
      return;
    }
    // All is picked: it counts when the basket stands in the kitchen. If the basket went home in between, somebody else took care of it.
    const p = basket.root.getWorldPosition(new THREE.Vector3());
    if (basket.put && basket.state && world.plan.zoneAt(p) === (world.cfg.zone_of?.kitchen ?? 'kitchen')) {
      if ((this.idle += dt) > 0.3 + world.who * 0.4) {
        this.idle = 0;
        task.done(BRING);
        world.sounds.play('chime', p, 1.5, 0.35);
      }
    } else if (!basket.put && !basket.state) {
      if ((this.idle += dt) > PATIENCE + world.who) {
        this.idle = 0;
        task.done(BRING);
      }
    } else this.idle = 0;
  }
}
const PATIENCE = 8;
