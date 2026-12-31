// The small propane tank of the grill or of the fire pit runs out, by use or because the lot says so. Two full ones stand beside the large white tank at the corner of the house. Valve shut, hose off, tanks changed,
// hose on, valve open, and the empty one goes back to the others. How often, and what the numbers mean, is in web/server/yard.ts.
// Only two tanks are ever carried: the new one and the empty one. All others stand still and are shown or hidden, so that everybody sees the same.
import * as THREE from 'three/webgpu';
import { AGAIN, FINISHED } from '../../server/chores.ts';
import {
  BOXED,
  BURGERS,
  BURNS,
  LOOSE,
  OPEN,
  PIT,
  SHUT,
  STORE,
  SWAPPED,
  TANKS,
  tankOf,
  tankStep,
  TIGHT,
  UNBOXED,
} from '../../server/yard.ts';
import type { Chores } from '../chores';
import type { Thing } from '../engine/carry';
import { smooth, type Steps } from '../engine/hands';
import { solid, type Solid } from '../engine/player';
import type { Usable, World } from '../engine/world';
import type { Work } from '../housework/index';
import { Cutout } from './cutout';
import { at, below, box, carried, settle, Shapes, show, turned, wire } from './shapes';

const FIRE = 'deck-fire-pit';
const R = 0.14;
const HIGH = 0.445;
const NOZZLE = [0, 0.372, 0.066];
const WHEEL = 0.418;
const TELL = 20;
const PATIENCE = 8; // the tank: how wide and high, where the hose goes on, and the height of its wheel. TELL: seconds between two messages about what burned
const ASIDE = new THREE.Vector3(0, 0, -0.66);
const GRILL = 0;
const UP = new THREE.Vector3(0, 1, 0); // where the box of the fire pit stands meanwhile, from its place

/** A steel bottle with a foot ring, a collar one can hold it by, and a brass valve in the middle. Its valve points along z. */
function tank() {
  const E = 'enamel-white-outdoor';
  const s = new Shapes();
  const arc = (r: number, y0: number, y1: number, from: number, long: number) => {
    const t = 0.0014;
    const p: THREE.BufferGeometry[] = [
      new THREE.CylinderGeometry(r, r, y1 - y0, 24, 1, true, from, long),
      new THREE.CylinderGeometry(r - t, r - t, y1 - y0, 24, 1, true, from, long),
    ];
    const i = p[1].index!;
    for (let k = 0; k < i.count; k += 3) {
      const a = i.getX(k);
      i.setX(k, i.getX(k + 1));
      i.setX(k + 1, a);
    }
    const n = p[1].getAttribute('normal');
    for (let k = 0; k < n.count; k++) n.setXYZ(k, -n.getX(k), -n.getY(k), -n.getZ(k));
    for (const g of p) s.add(E, g, at(0, (y0 + y1) / 2, 0));
  };
  s.add(
    E,
    turned(
      [
        [0, 0.022],
        [0.06, 0.026],
        [0.1, 0.04],
        [0.127, 0.062],
        [0.138, 0.088],
        [R, 0.108],
        [R, 0.182],
        [R + 0.0016, 0.184],
        [R + 0.0016, 0.19],
        [R, 0.192],
        [R, 0.262],
        [0.138, 0.282],
        [0.126, 0.308],
        [0.1, 0.328],
        [0.06, 0.341],
        [0.024, 0.345],
        [0, 0.345],
      ],
      48,
    ),
  );
  arc(0.105, 0, 0.05, 0, Math.PI * 2);
  s.add(E, new THREE.TorusGeometry(0.1045, 0.003, 8, 48), at(0, 0.003, 0, Math.PI / 2));
  // The collar is open in front of the valve, and has a hole for a hand on both sides.
  const open = 0.62;
  const whole = Math.PI * 2 - 2 * open;
  arc(0.097, 0.32, 0.372, open, whole);
  for (const [from, long] of [
    [open, 0.32],
    [Math.PI - 0.62, 1.24],
    [Math.PI * 2 - open - 0.32, 0.32],
  ])
    arc(0.097, 0.372, 0.415, from, long);
  arc(0.097, 0.415, HIGH - 0.004, open, whole);
  const rim = Array.from({ length: 30 }, (_, i) => {
    const a = open + (whole * i) / 29;
    return [Math.sin(a) * 0.0965, HIGH - 0.004, Math.cos(a) * 0.0965];
  });
  s.add(E, wire(rim, 0.0045, 8));
  for (const a of [open, -open])
    s.add(
      E,
      wire(
        [
          [Math.sin(a) * 0.0965, 0.326, Math.cos(a) * 0.0965],
          [Math.sin(a) * 0.0965, 0.38, Math.cos(a) * 0.0965],
          [Math.sin(a) * 0.0965, HIGH - 0.004, Math.cos(a) * 0.0965],
        ],
        0.0035,
        8,
      ),
    );
  s.add(
    'metal-brass',
    turned(
      [
        [0, 0.34],
        [0.021, 0.34],
        [0.021, 0.352],
        [0.0145, 0.356],
        [0.0145, 0.392],
        [0.011, 0.396],
        [0.006, 0.4],
        [0.006, 0.41],
        [0, 0.41],
      ],
      20,
    ),
  )
    .add(
      'metal-brass',
      turned(
        [
          [0.0125, 0],
          [0.0125, 0.03],
          [0.017, 0.031],
          [0.017, 0.05],
          [0.0145, 0.052],
          [0, 0.052],
        ],
        20,
      ),
      at(0, NOZZLE[1], 0.012, Math.PI / 2),
    )
    .add(
      'metal-brass',
      turned(
        [
          [0, 0],
          [0.007, 0],
          [0.007, 0.024],
          [0, 0.026],
        ],
        10,
      ),
      at(0, 0.372, -0.01, -Math.PI / 2),
    );
  return s;
}
/** The wheel on the valve. */
const wheel = () => {
  const s = new Shapes()
    .add(
      'plastic-black-matte',
      turned(
        [
          [0, -0.006],
          [0.011, -0.006],
          [0.013, 0.003],
          [0.009, 0.009],
          [0, 0.0095],
        ],
        16,
      ),
    )
    .add('plastic-black-matte', new THREE.TorusGeometry(0.0245, 0.0048, 10, 28), at(0, 0, 0, Math.PI / 2));
  for (let i = 0; i < 4; i++)
    s.add(
      'plastic-black-matte',
      box(0.024, 0.005, 0.007),
      at(Math.cos((i * Math.PI) / 2) * 0.013, 0, Math.sin((i * Math.PI) / 2) * 0.013, 0, (-i * Math.PI) / 2),
    );
  return s.group('propane-wheel');
};
/** The large plastic nut at the end of the hose, along z. */
const nut = (s: Shapes, m: THREE.Matrix4) => {
  s.add(
    'plastic-black-matte',
    turned(
      [
        [0, 0],
        [0.021, 0.0005],
        [0.0235, 0.003],
        [0.0235, 0.026],
        [0.02, 0.029],
        [0.0125, 0.03],
        [0.0125, 0.043],
        [0.0085, 0.046],
        [0, 0.046],
      ],
      24,
    ),
    m.clone().multiply(at(0, 0, 0, Math.PI / 2)),
  );
  for (let i = 0; i < 10; i++)
    s.add(
      'plastic-black-matte',
      box(0.0035, 0.003, 0.02),
      m.clone().multiply(at(Math.sin(i * 0.6283) * 0.0236, Math.cos(i * 0.6283) * 0.0236, 0.0145, 0, 0, -i * 0.6283)),
    );
};

interface Place {
  p: THREE.Vector3;
  yaw: number;
  tank: THREE.Group;
  wheel: THREE.Group;
  on: THREE.Group;
  off: THREE.Group;
  solid: Solid;
  reach: number;
  say: string;
}
export class Propane implements Work {
  private places: Place[] = [];
  private store: { g: THREE.Group; solid: Solid; reach: number }[] = [];
  private full!: Thing;
  private empty!: Thing;
  private cover: Cutout | null = null;
  private tray: THREE.Group | null = null;
  private lift = 0;
  private lost = 0;
  private burned = 0;
  private since = 0;
  private grilled = 0;

  constructor(
    private world: World,
    private chores: Chores,
  ) {
    const shapes = tank().group('propane');
    const at3 = ([x, y]: number[], z: number) =>
      new THREE.Vector3(x, below(world, x, y, z + 0.4, 1.2)?.point.y ?? z, -y);
    const stand = (p: THREE.Vector3, yaw: number) => {
      const g = new THREE.Group();
      g.name = 'propane-tank';
      g.add(...shapes.children.map(o => o.clone()));
      g.position.copy(p);
      g.rotation.y = yaw;
      return g;
    };
    const firm = (g: THREE.Group) => {
      const m = new THREE.Mesh(new THREE.CylinderGeometry(R, R, HIGH, 12).translate(0, HIGH / 2, 0));
      m.position.copy(g.position);
      m.updateMatrixWorld(true);
      const o = new THREE.Object3D();
      o.position.copy(g.position);
      o.updateMatrixWorld(true);
      const s = solid([m], o);
      world.solids.push(s);
      return { solid: s, reach: s.reach };
    };
    const place = (
      q: number[],
      z: number,
      yaw: number,
      say: string,
      hose: number[][],
      loose: number[][],
      end: THREE.Matrix4,
    ): Place => {
      const p = z === null ? at3(q, 0) : new THREE.Vector3(q[0], z, -q[1]);
      const g = stand(p, yaw);
      const w = wheel();
      const on = new Shapes();
      const off = new Shapes();
      w.position.y = WHEEL;
      g.add(w);
      settle(world, g, world.plan.outside);
      world.picker.add(g, [], meshes(g));
      nut(on, at(0, NOZZLE[1], NOZZLE[2] - 0.012));
      on.add('rubber-black', wire([[0, NOZZLE[1], NOZZLE[2] + 0.03], ...hose], 0.0062, 8));
      nut(off, end);
      off.add('rubber-black', wire(loose, 0.0062, 8));
      const sets = [on.group('propane-hose'), off.group('propane-hose')];
      for (const h of sets) {
        h.position.copy(p);
        h.rotation.y = yaw;
        h.visible = false;
        settle(world, h, world.plan.outside);
      }
      return { p, yaw, tank: g, wheel: w, on: sets[0], off: sets[1], ...firm(g), say };
    };
    // In the axes of the tank: its valve points along z, which is the front of the grill. The hose goes under the grill, whose cabinet is on the side of +x, 15 cm from the middle of the tank.
    const deck = at3(TANKS.grill, 0).y;
    const pit = at3([TANKS.pit[0] + 0.5, TANKS.pit[1] - 0.5], 0).y;
    this.places = [
      place(
        TANKS.grill,
        deck,
        -Math.PI / 2,
        'grill',
        [
          [-0.004, 0.375, 0.135],
          [0.018, 0.42, 0.17],
          [0.055, 0.5, 0.15],
          [0.095, 0.575, 0.08],
          [0.135, 0.6, 0.03],
          [0.17, 0.6, 0.02],
        ],
        [
          [0.17, 0.6, 0.02],
          [0.138, 0.595, 0.035],
          [0.115, 0.53, 0.11],
          [0.11, 0.42, 0.17],
          [0.1, 0.25, 0.205],
          [0.075, 0.115, 0.215],
          [0.045, 0.062, 0.215],
        ],
        at(0.0, 0.034, 0.215, 0.5, Math.PI / 2),
      ),
      place(
        TANKS.pit,
        pit + 0.016,
        -Math.PI / 2,
        'fire pit',
        [
          [0.012, 0.35, 0.128],
          [0.045, 0.27, 0.166],
          [0.04, 0.17, 0.172],
          [0.03, 0.118, 0.2],
        ],
        [
          [0.03, 0.118, 0.2],
          [0.06, 0.2, 0.18],
          [0.11, 0.33, 0.16],
          [0.15, 0.4, 0.115],
          [0.172, 0.33, 0.06],
          [0.178, 0.22, 0.045],
        ],
        at(0.178, 0.17, 0.045, -Math.PI / 2),
      ),
    ];
    this.store = STORE.map((q, i) => {
      const g = stand(at3(q, 0.1), [0.5, -0.4, 1.4][i]);
      settle(world, g, world.plan.outside);
      world.picker.add(g, [], meshes(g));
      return { g, ...firm(g) };
    });
    const thing = (item: string, say: string, home: THREE.Vector3, yaw: number) =>
      carried(
        world,
        {
          item,
          kind: 'propane',
          say,
          room: 'deck',
          at: [home.x, -home.z, home.y],
          turn: THREE.MathUtils.radToDeg(yaw),
          height: HIGH,
          grip: [0, 0.0965, HIGH - 0.004],
        },
        shapes.children.map((o, i) => {
          const m = o.clone();
          m.name = `propane-${i}`;
          return m;
        }),
      );
    this.full = thing('propane-full', 'full propane tank', this.store[0].g.position, 0.5);
    this.empty = thing('propane-empty', 'empty propane tank', this.places[GRILL].p, -Math.PI / 2);
    world.offers.unshift((_, p) => this.offer(p));
    world.dry = what => {
      const s = this.due;
      if (!s || tankStep(s) >= OPEN) return '';
      const k = tankOf(s);
      return k === PIT && what === FIRE
        ? 'The fire pit is out of propane'
        : k === GRILL && what === 'grill'
          ? 'The grill is out of propane'
          : '';
    };
    world.carry.hints.set('propane', t => {
      const s = this.due;
      if (!s || world.carry.busy) return '';
      if (t === this.empty) return 'The empty tank goes to the large white one, at the corner of the house';
      const q = this.places[tankOf(s)];
      return tankStep(s) < LOOSE ? `Unscrew the old tank of the ${q.say} first` : `Take it to the ${q.say} on the deck`;
    });
  }
  /** The numbers of the chore while there is something to do. */
  private get due() {
    const s = this.chores.tour ? null : this.chores.state('propane');
    return s && s[1] !== FINISHED ? s : null;
  }
  /** Whether the new tank is out of the store, and the empty one out of its place. */
  private get taken() {
    return this.full.state > 0;
  }
  private get removed() {
    return this.empty.state > 0;
  }
  private back(s: number[]) {
    return s[1] === 1 && s[3] < 0.7;
  }
  /** So far it is. home: where the empty one is now, if that changed. */
  private go(k: number, home?: number) {
    const s = this.due;
    if (!s) return;
    if (k === OPEN && tankOf(s) === GRILL) k = BOXED;
    const back = home !== undefined || this.back(s);
    const end = k >= BOXED && back;
    const goal = (k + (back ? 1 : 0)) / (BOXED + 1);
    this.chores.work(
      'propane',
      end ? 1 - s[0] : Math.min(0.97 - s[0], Math.max(0.01, goal - s[0])),
      end
        ? [
            [0, 0],
            [1, 0],
            [2, 0],
          ]
        : [
            [0, 1 - k / BOXED],
            [1, home ?? (back ? s[3] : 1)],
          ],
    );
    if (end) this.world.sounds.play('chime', this.world.doing.eye, 1.5, 0.35);
  }

  private offer(p: THREE.Vector3): Usable | null {
    const { world, full, empty } = this;
    const { carry } = world;
    const s = this.due;
    if (!s || carry.busy || !world.fairly()) return null;
    const { held } = carry;
    const k = tankStep(s);
    const who = tankOf(s);
    const q = this.places[who];
    const only = (text: string): Usable => ({ label: () => text, use: () => {} });
    const flat = (a: THREE.Vector3) => Math.hypot(p.x - a.x, p.z - a.z);
    const near = (a: THREE.Vector3, r: number) => flat(a) < r && p.y > a.y - 0.06 && p.y < a.y + 0.68;
    if (near(this.store[0].g.position.clone().lerp(this.store[1].g.position, 0.5), 0.5)) {
      if (held === empty)
        return {
          label: () => 'Leave the empty tank here',
          reach: 2.3,
          use: () => {
            const home = k < SWAPPED && !this.taken ? 0.5 : 0;
            this.place(this.store[home ? 2 : 0].g, empty, () => this.go(k, home));
          },
        };
      if (held === full)
        return {
          label: () => 'Put the full tank back',
          reach: 2.3,
          use: () => this.place(this.store[0].g, full, () => {}),
        };
      if (held) return null;
      return k < SWAPPED && !this.taken
        ? { label: () => 'Take a full tank', reach: 2.3, use: () => this.pick(full, this.store[0].g) }
        : null;
    }
    const spot = near(q.p, who === GRILL || k === UNBOXED - 1 || k >= BOXED - 1 ? 0.32 : 0.27);
    const moved = who === PIT && k >= OPEN && k < BOXED && near(q.p.clone().add(ASIDE), 0.3);
    if ((!spot && !moved) || k >= BOXED) return null;
    if (k === LOOSE) {
      if (!this.removed && !this.back(s))
        return held === full
          ? only('Take the empty tank out first. Put this one down beside it')
          : held
            ? null
            : { label: () => 'Take the empty tank out', reach: 2.3, use: () => this.pick(empty, q.tank) };
      return held === full
        ? {
            label: () => 'Put the full tank in its place',
            reach: 2.3,
            use: () => this.place(q.tank, full, () => this.go(SWAPPED)),
          }
        : held
          ? null
          : only('This needs a full tank. They stand beside the large white one, at the corner of the house');
    }
    if (held) return only('This needs a free hand');
    if (k < UNBOXED) return { label: () => 'Lift the box off the tank', reach: 2.3, use: () => this.box(UNBOXED) };
    if (k === OPEN) return { label: () => 'Put the box back over the tank', reach: 2.3, use: () => this.box(BOXED) };
    const act = (
      label: string,
      at: number[],
      seconds: number,
      turn: number,
      next: number,
      end: () => void,
    ): Usable => ({
      label: () => label,
      reach: 2.3,
      use: () =>
        this.twist(q, at, seconds, turn, () => {
          end();
          this.go(next);
        }),
    });
    const { sounds } = world;
    const hiss = (v: number) => sounds.play('fizz', q.p, 0.8, v);
    if (k === UNBOXED) return act('Close the valve', [0, WHEEL, 0], 1.5, 1, SHUT, () => sounds.play('click', q.p, 0.8));
    if (k === SHUT) return act('Unscrew the hose', NOZZLE, 1.7, 1, LOOSE, () => hiss(0.5));
    return k === SWAPPED
      ? act('Screw the hose on', NOZZLE, 1.7, -1, TIGHT, () => sounds.play('clink', q.p, 0.9, 0.7))
      : act('Open the valve', [0, WHEEL, 0], 1.5, -1, OPEN, () => hiss(0.3));
  }
  /** Takes a tank by its collar. It stood there as a still one until now. */
  private pick(t: Thing, from: THREE.Group) {
    const { carry, sounds } = this.world;
    t.root.position.copy(from.position);
    t.root.quaternion.copy(from.quaternion);
    t.root.updateMatrixWorld(true);
    carry.take(t);
    t.state = 1;
    carry.look(t);
    sounds.play('clink', from.position, 0.6, 0.8);
    this.update();
  }
  /** Lowers the tank in the hand onto its place, where the still one stands from then on. */
  private place(to: THREE.Group, t: Thing, then: () => void) {
    const { world } = this;
    const hands = world.doing;
    const { carry, sounds } = world;
    const turn = to.quaternion.clone();
    const end = to.position.clone().add(t.grip.clone().applyQuaternion(turn));
    let done = false;
    const put = () => {
      if (done) return;
      done = true;
      carry.put(null);
      then();
      this.update();
    };
    hands.run(
      (function* (): Steps {
        yield* hands.over(0.75, k =>
          hands.hold(end.clone().setY(end.y + 0.16 * (1 - smooth(k))), turn, smooth(Math.min(1, k * 1.3))),
        );
        carry.pose = null;
        sounds.play('clink', to.position, 0.55, 0.9);
        put();
      })(),
      end,
      () => {},
    );
  }
  /** The wheel or the nut is turned a few times, and the hand lets go in between. way: 1 closes the valve and loosens the nut. */
  private twist(q: Place, spot: number[], seconds: number, way: number, then: () => void) {
    const { world } = this;
    const hands = world.doing;
    const { carry, sounds } = world;
    const mid = q.tank.localToWorld(new THREE.Vector3(...spot));
    const top = spot[2] === 0;
    const level = hands.level;
    const p = new THREE.Vector3();
    const above = new THREE.Vector3(0, top ? 0.03 : 0.02, 0).addScaledVector(
      mid.clone().sub(hands.eye).setY(0).normalize(),
      -0.035,
    );
    const self = this;
    const was = q.wheel.rotation.y;
    const base = level
      .clone()
      .multiply(new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(1, 0, 0), top ? -0.75 : -0.45));
    const swing = (a: number) =>
      base.clone().multiply(new THREE.Quaternion().setFromAxisAngle(top ? UP : new THREE.Vector3(0, 0, 1), a));

    hands.run(
      (function* (): Steps {
        const from = hands.below;
        carry.come(from, base);
        yield* hands.over(0.4, k =>
          hands.hold(p.lerpVectors(from, mid.clone().add(above), smooth(k)), swing(0), 1, 'burger'),
        );
        const N = 3;
        for (let n = 0; n < N; n++) {
          sounds.play('ratchet', mid, 0.7 + 0.05 * n, 0.35);
          yield* hands.over((seconds / N) * 0.65, k => {
            const a = (0.5 - smooth(k)) * 1.2 * way;
            hands.hold(mid.clone().add(above), swing(a), 1, 'burger');
            if (top) {
              q.wheel.rotation.y = was - way * (n + smooth(k)) * 1.2;
              q.wheel.updateMatrixWorld(true);
            }
          });
          if (n < N - 1)
            yield* hands.over((seconds / N) * 0.35, k =>
              hands.hold(
                mid
                  .clone()
                  .add(above)
                  .add(p.set(0, 0.012 * Math.sin(Math.PI * k), 0)),
                swing((smooth(k) - 0.5) * 1.2 * way),
                1,
                'burger',
              ),
            );
        }
        then();
        self.update();
        yield* hands.over(0.35, k =>
          hands.hold(p.lerpVectors(mid.clone().add(above), hands.below, smooth(k)), base, 1, 'burger'),
        );
        carry.pose = null;
      })(),
      mid,
      () => {},
    );
  }
  /** The box of the fire pit goes beside it, or back. The hand has it by the hole in its lid. */
  private box(k: number) {
    const { world } = this;
    const hands = world.doing;
    const { carry, sounds } = world;
    const q = this.places[PIT];
    const off = k === UNBOXED;
    const hole = new THREE.Vector3(-0.105, 0.6, 0);
    const at3 = (l: number) => q.p.clone().add(this.over(l)).add(hole);
    const turn = hands.level;
    const self = this;
    const from = off ? 0 : 1;
    this.split();
    let done = false;
    this.moving = true;
    hands.run(
      (function* (): Steps {
        const start = hands.below;
        const p = new THREE.Vector3();
        carry.come(start, turn);
        yield* hands.over(0.4, t => hands.hold(p.lerpVectors(start, at3(from), smooth(t)), turn, 1, 'edge'));
        sounds.play('thud', q.p, 1.3, 0.4);
        yield* hands.over(1.5, t => {
          self.lift = off ? t : 1 - t;
          self.shift();
          hands.hold(at3(self.lift), turn, 1, 'edge');
        });
        sounds.play('thud', at3(1 - from), 0.9, 0.6);
        done = true;
        self.moving = false;
        self.go(k);
        yield* hands.over(0.3, t => hands.hold(p.lerpVectors(at3(1 - from), hands.below, smooth(t)), turn, 1, 'edge'));
        carry.pose = null;
      })(),
      q.p.clone().setY(q.p.y + 0.5),
      () => {
        this.moving = false;
        if (!done) this.lift = from;
      },
    );
  }
  private moving = false;
  /** Up, over, and down again. */
  private over(l: number) {
    const s = smooth(THREE.MathUtils.clamp((l - 0.3) / 0.4, 0, 1));
    const y = l < 0.5 ? smooth(Math.min(1, l / 0.38)) : smooth(Math.min(1, (1 - l) / 0.38));
    return ASIDE.clone()
      .multiplyScalar(s)
      .setY(y * 0.52);
  }
  private split() {
    const { world } = this;
    const q = this.places[PIT];
    if (this.cover || !world.kept.has('outside')) return;
    const [w, d] = [0.212, 0.203];
    this.cover = new Cutout(
      world,
      'outside',
      new THREE.Box3(
        new THREE.Vector3(q.p.x - w, q.p.y - 0.019, q.p.z - d),
        new THREE.Vector3(q.p.x + w, q.p.y + 0.6, q.p.z + d),
      ),
      q.p,
    );
    this.tray = settle(
      world,
      new Shapes().add('powder-bronze-outdoor', box(0.404, 0.012, 0.384), at(0, -0.009, 0)).group('propane-tray'),
      world.plan.outside,
    ) as THREE.Group;
    this.tray.position.copy(q.p);
    this.tray.updateMatrixWorld(true);
  }
  private shift() {
    const { cover, lift, world } = this;
    if (!cover) return;
    cover.apart(lift > 0);
    if (this.tray) show(world, this.tray, lift > 0);
    cover.group.position.copy(this.places[PIT].p).add(this.over(lift));
    cover.group.updateMatrixWorld(true);
    world.sky.shadows.touch();
  }

  /** What stands where now. */
  private update() {
    const s = this.due;
    const k = s ? tankStep(s) : BOXED;
    const who = s ? tankOf(s) : -1;
    const back = !!s && this.back(s);
    const spare = back && s![3] > 0.3;
    const firm = (q: { solid: Solid; reach: number }, on: boolean) => {
      q.solid.reach = on ? q.reach : -1e9;
    };
    this.places.forEach((q, i) => {
      const mine = i === who;
      const there = !mine || k !== LOOSE || (!this.removed && !back);
      const seen = i !== PIT || this.lift > 0;
      const loose = mine && k >= LOOSE && k < TIGHT;
      show(this.world, q.tank, there && seen);
      show(this.world, q.on, !loose && seen);
      show(this.world, q.off, loose && seen);
      firm(q, there && i === GRILL);
    });
    const out = !!s && (this.taken || k >= SWAPPED);
    [!out || (back && !spare), true, spare].forEach((on, i) => {
      show(this.world, this.store[i].g, on);
      firm(this.store[i], on);
    });
  }
  tick(dt: number) {
    const { world, chores, full, empty } = this;
    const { carry } = world;
    const s = this.due;
    const first = !Array.from({ length: world.who }, (_, i) => i).some(i => world.dartroom.spot(i));
    if ((this.since += dt) > 0.15) {
      this.since = 0;
      this.update();
    }
    // The box follows what somebody else did with it.
    const k = s ? tankStep(s) : BOXED;
    const goal = s && tankOf(s) === PIT && k >= UNBOXED && k < BOXED ? 1 : 0;
    if (!this.moving && this.lift !== goal) {
      this.split();
      if (this.cover) {
        this.lift = goal > this.lift ? Math.min(1, this.lift + dt / 1.5) : Math.max(0, this.lift - dt / 1.5);
        this.shift();
      }
    }
    if (s) {
      const q = this.places[tankOf(s)];
      const home = k >= SWAPPED ? this.store[0].g.position : q.p;
      if (empty !== carry.held && !empty.state) {
        empty.home.at.copy(home);
      }
      if (k >= OPEN || tankOf(s) !== PIT) {
        /* it burns again */
      } else if (world.day.lit.includes(FIRE)) world.day.setLamp(FIRE, false);
      // Somebody put the empty one down right beside the others, or it went home by itself: that counts, too.
      const lies = empty.state && empty.put && empty.root.position.distanceTo(this.store[0].g.position) < 0.9;
      if (
        k >= LOOSE &&
        !this.back(s) &&
        (lies || (k >= SWAPPED && !empty.state && empty.holder < 0 && empty !== carry.held))
      ) {
        if ((this.lost += dt) > (lies ? 0.5 : PATIENCE) + world.who) {
          this.lost = 0;
          if (lies) {
            carry.home(empty);
          }
          this.go(k, k < SWAPPED && !this.taken ? 0.5 : 0);
        }
      } else this.lost = 0;
    } else {
      for (const t of [full, empty]) if (t.state && t !== carry.held && t.holder < 0) carry.home(t);
    } // nothing is left of a job that somebody else finished
    // What burns, one visitor counts for all: the one with the lowest number.
    const now = chores.tour ? null : chores.state('propane');
    const { started } = world.cook;
    if (started !== this.grilled) {
      this.burned += ((started - this.grilled) * (1 - AGAIN)) / BURGERS;
      this.grilled = started;
    }
    if (!now || now[1] !== FINISHED) {
      this.burned = 0;
      return;
    }
    const lit = world.day.lit.includes(FIRE);
    if (lit && first) this.burned += (dt * (1 - AGAIN)) / (BURNS * 60);
    if (!this.burned || (lit && this.burned < (TELL * (1 - AGAIN)) / (BURNS * 60))) return;
    const left = now[0] - this.burned;
    this.burned = 0;
    if (left < AGAIN)
      chores.work('propane', -now[0], [
        [0, 1],
        [1, 1],
        [2, lit ? 1 : 0.5],
      ]);
    else chores.work('propane', left - now[0]);
  }
}
const meshes = (g: THREE.Object3D) => {
  const out: THREE.Mesh[] = [];
  g.traverse(o => {
    if ((o as THREE.Mesh).isMesh) out.push(o as THREE.Mesh);
  });
  return out;
};
