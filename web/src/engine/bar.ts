// The bar in the dining room. A visitor chooses one of three drinks, and the hand puts a glass on the bar, drops ice into it, pours, and adds what goes on the rim.
// Then the drink is held and sipped like a can of soda. The two younger characters get them without alcohol.
import * as THREE from 'three/webgpu';
import type { Thing } from './carry';
import { toThree } from './coords';
import { type Hands, smooth, type Steps } from './hands';
import type { Foot } from './landing';
import type { DoesConfig } from './scene';

/** look: which of the drinks in the glass it is. pours: bottles, and how full the glass is after each. */
interface Recipe {
  name: string;
  look: number;
  pours: [string, number][];
}
const DRINKS: { grown: Recipe; young: Recipe; stream: string }[] = [
  {
    grown: {
      name: 'a whiskey ginger',
      look: 1,
      pours: [
        ['bar-whiskey', 0.3],
        ['bar-ginger-ale', 1],
      ],
    },
    young: { name: 'a ginger ale', look: 1, pours: [['bar-ginger-ale', 1]] },
    stream: 'liquid-amber',
  },
  {
    grown: {
      name: 'a gin fizz',
      look: 2,
      pours: [
        ['bar-gin', 0.3],
        ['bar-ginger-ale', 1],
      ],
    },
    young: { name: 'a lime cooler', look: 2, pours: [['bar-ginger-ale', 1]] },
    stream: 'liquid-lime',
  },
  {
    grown: {
      name: 'a tequila sunrise',
      look: 3,
      pours: [
        ['bar-tequila', 0.25],
        ['bar-orange-soda', 1],
      ],
    },
    young: {
      name: 'an orange sunrise',
      look: 3,
      pours: [
        ['bar-grenadine', 0.12],
        ['bar-orange-soda', 1],
      ],
    },
    stream: 'liquid-orange',
  },
];
const HIGH = 0.142;
const FULL = 0.112;
const LOW = 0.012; // of the glass: its rim, a full drink, and the bottom inside
/** Which way the forearm goes from a held bottle. A hand pours by turning around it. 0.906 is the sine of the angle between the two. */
const ARM = new THREE.Vector3(0.25, -0.42, 0.85).normalize();
const NEAR = 1.3;
const Q = (axis: THREE.Vector3, angle: number) => new THREE.Quaternion().setFromAxisAngle(axis, angle);

export class Bar {
  private which = 0;
  private streams: THREE.Mesh[];
  /** young: whether this visitor gets no alcohol. spot: a clear place on the bar, and what holds things there. */
  constructor(
    private hands: Hands,
    cfg: DoesConfig,
    private young: () => boolean,
    private spot: (foot: Foot) => { point: THREE.Vector3; parent: THREE.Object3D } | null,
  ) {
    this.streams = DRINKS.map(d => {
      const m = new THREE.Mesh(new THREE.CylinderGeometry(0.0032, 0.0021, 1, 10, 1, true).translate(0, -0.5, 0));
      m.visible = false;
      m.castShadow = m.receiveShadow = false;
      m.userData.lively = true;
      void hands.carry.lit(m, d.stream, toThree(cfg.at)).then(() => hands.scene.add(m));
      return m;
    });
  }
  private get recipe() {
    const d = DRINKS[this.which];
    return this.young() ? d.young : d.grown;
  }
  /** An empty glass: the one in the hand, or one from the shelf. */
  private get glass(): Thing | null {
    const { held, things } = this.hands.carry;
    const empty = (t: Thing) => t.used >= t.kind.portions!.count;
    if (held) return held.cfg.kind === 'glass' && empty(held) ? held : null;
    return things.find(t => t.cfg.kind === 'glass' && t.holder < 0 && !t.put && (!t.state || empty(t))) ?? null;
  }

  /** What the visitor can do at the bar, or null while the hands are full. */
  offer() {
    if (this.hands.carry.busy || !this.glass) return null;
    return {
      reach: NEAR,
      label: () => `Make ${this.recipe.name}`,
      use: () => {
        const glass = this.glass;
        const spot = glass && this.spot(glass.foot);
        if (glass && spot) this.make(glass, spot);
      },
      also: () => ({
        label: 'Something else',
        use: () => {
          this.which = (this.which + 1) % DRINKS.length;
        },
      }),
    };
  }
  private make(glass: Thing, spot: { point: THREE.Vector3; parent: THREE.Object3D }) {
    this.hands.run(this.mix(glass, this.recipe, spot.point, spot.parent), spot.point, () => {
      this.streams.forEach(s => {
        s.visible = false;
      });
      glass.level = 1;
      if (this.hands.carry.held === glass) this.hands.carry.put(null);
      glass.state = glass.used = 0;
      this.hands.carry.look(glass);
    });
  }
  private *mix(glass: Thing, r: Recipe, p: THREE.Vector3, parent: THREE.Object3D): Steps {
    const { hands } = this;
    const { carry, sounds } = hands;
    const face = hands.level;
    const right = new THREE.Vector3(1, 0, 0).applyQuaternion(face);
    const yaw = new THREE.Euler().setFromQuaternion(face, 'YXZ').y;
    const over = (x: number, y: number) =>
      p
        .clone()
        .addScaledVector(right, x)
        .setY(p.y + y);
    // Everything that is not in the glass yet stays hidden, whatever the state of the glass says.
    const ice = glass.parts.filter(q => /^ice-/.test(q.name)).sort((a, b) => a.name.localeCompare(b.name));
    const garnish = glass.parts.filter(q => q.name === `garnish-${r.look}`);
    const drop = [9, 9, 9];
    let cubes = 0;
    let trim = 0;
    const show = () => {
      carry.look(glass);
      ice.forEach((q, i) => {
        q.object.visible = i < cubes;
        q.object.position.y += Math.max(0, drop[i]);
      });
      for (const q of garnish) q.object.visible = trim > 0;
    };
    if (carry.held !== glass) hands.fetch(glass);
    glass.state = r.look;
    glass.used = 0;
    glass.level = 0;
    show();
    yield* hands.over(0.5, k => {
      hands.hold(over(0, 0.07 * (1 - smooth(k))), face, smooth(k));
      show();
    });
    carry.put({ point: p.clone(), yaw, parent });
    carry.pose = null;
    show();
    yield* hands.over(0.1);
    const fall = function* (): Steps {
      for (let i = 0; i < 3; i++) {
        cubes = i + 1;
        yield* hands.over(0.15, k => {
          drop[i] = 0.17 * (1 - k * k);
          show();
        });
        drop[i] = 0;
        show();
        sounds.play('ice', p, 0.92 + i * 0.07 + Math.random() * 0.04);
        yield* hands.over(0.06);
      }
    };
    const falls = fall();
    let done = false;
    yield* hands.reach(over(0.045, HIGH + 0.15), face, 'open', () => {}, 0.02);
    while (!done) done = !!falls.next(yield).done;
    const stream = this.streams[DRINKS.findIndex(d => d.grown === r || d.young === r)];
    let level = 0;
    for (const [id, to] of r.pours) {
      const bottle = carry.things.find(t => t.cfg.item === id);
      if (!bottle) continue;
      hands.fetch(bottle);
      bottle.state = 1;
      carry.look(bottle);
      const tall = bottle.foot.high - bottle.grip.y;
      const mouth = over(0.004, HIGH + 0.045);
      const from = level;
      const seconds = 0.55 + 0.9 * (to - from);
      const lean = (deg: number, k: number) => {
        const turn = face
          .clone()
          .multiply(Q(ARM, 2 * Math.asin(Math.min(1, Math.sin(THREE.MathUtils.degToRad(deg / 2)) / 0.906))));
        hands.hold(mouth.clone().sub(new THREE.Vector3(0, tall, 0).applyQuaternion(turn)), turn, k);
      };
      yield* hands.over(0.42, k => lean(25 + 72 * smooth(k), smooth(Math.min(1, k * 1.3))));
      sounds.hold('pour', 'pour', p, true);
      stream.visible = true;
      stream.position.copy(mouth);
      yield* hands.over(seconds, k => {
        lean(97 + 12 * k, 1);
        level = from + (to - from) * k;
        glass.level = Math.max(0.001, level);
        show();
        stream.scale.set(1, Math.max(0.01, (HIGH + 0.045 - LOW - (FULL - LOW) * level) * Math.min(1, k * 6)), 1);
      });
      sounds.hold('pour', 'pour', p, false);
      stream.visible = false;
      yield* hands.over(0.3, k => lean(109 - 80 * smooth(k), 1 - smooth(k) * 0.3));
      carry.put(null);
      carry.pose = null;
    }
    glass.level = 1;
    trim = 1;
    const rest = garnish.map(q => q.rest.y);
    show();
    yield* hands.over(0.16, k =>
      garnish.forEach((q, i) => {
        q.object.position.y = rest[i] + 0.07 * (1 - k * k);
      }),
    );
    garnish.forEach((q, i) => {
      q.object.position.y = rest[i];
    });
    sounds.play('ice', p, 0.7, 0.35);
    yield* hands.over(0.28);
    carry.take(glass);
  }
}
