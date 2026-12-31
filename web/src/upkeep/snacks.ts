// Quick things to eat: toast, popcorn from the microwave, a small pizza from the toaster oven, fries from the air fryer, and popsicles from the freezer in the garage. Each appliance does one thing at a time, and
// goes on when its cook walks away. What is in it follows from the state of the food, which everybody knows (carry.ts), so nothing else has to be sent.
import * as THREE from 'three/webgpu';
import { SPENT, type CarryConfig, type Thing } from '../engine/carry';
import { toThree } from '../engine/coords';
import { smooth, type Steps } from '../engine/hands';
import { reshape } from '../engine/flat';
import type { Room } from '../engine/materials';
import type { SoundName } from '../engine/sound';
import { moved } from '../engine/still';
import { tsl } from '../engine/tsl';
import type { Usable, World } from '../engine/world';
import type { Work } from '../housework/index';
import { at, box, carried, dice, settle, Shapes } from '../yard/shapes';
import art from './snacks.webp';

/** Nothing, being cooked, done, and out of the appliance: in its bag or its paper cone. */
const NONE = 0;
const COOKS = 1;
const DONE = 2;
const SERVED = 3;
const EACH = 2;
const UP = new THREE.Vector3(0, 1, 0);
const PRINT = 'paper-carton-white';
const RAW = 'food-bread';
const CRUST = 'food-bun-crust'; // how many of every snack there can be at once, so that two visitors can eat
/** What an appliance makes. spot: where the food is in it. size: of the appliance, half its width, half its depth, and its height, for aiming. door: what opens. serves: outside it looks different. press: where a finger starts it. */
interface Maker {
  id: string;
  make: string;
  say: string;
  name: string;
  kind: 'toast' | 'pizza' | 'nibbles';
  seconds: number;
  spot: number[];
  size: number[];
  door?: string;
  on?: string;
  serves?: boolean;
  press: number[];
  sound: SoundName;
  height: number;
}
const MAKERS: Maker[] = [
  {
    id: 'kitchen-toaster',
    make: 'Make toast',
    say: 'toast',
    name: 'toast',
    kind: 'toast',
    seconds: 8,
    spot: [0.075, 0.019, 0.066],
    size: [0.21, 0.095, 0.24],
    press: [0.215, 0, 0.17],
    sound: 'warmth',
    height: 0.1,
  },
  {
    id: 'kitchen-microwave',
    make: 'Make popcorn',
    say: 'popcorn',
    name: 'popcorn',
    kind: 'nibbles',
    seconds: 15,
    spot: [-0.105, 0.012, 0.067],
    size: [0.38, 0.21, 0.4],
    door: 'microwave',
    serves: true,
    press: [0.19, -0.215, 0.16],
    sound: 'microwave',
    height: 0.2,
  },
  {
    id: 'kitchen-toaster-oven',
    make: 'Bake a small pizza',
    say: 'pizza',
    name: 'pizza',
    kind: 'pizza',
    seconds: 20,
    spot: [-0.021, -0.01, 0.163],
    size: [0.2, 0.19, 0.27],
    door: 'toaster oven',
    press: [-0.04, -0.185, 0.05],
    sound: 'warmth',
    height: 0.02,
  },
  {
    id: 'kitchen-air-fryer',
    make: 'Make fries',
    say: 'fries',
    name: 'fries',
    kind: 'nibbles',
    seconds: 15,
    spot: [0, 0.017, 0.034],
    size: [0.15, 0.15, 0.29],
    door: 'air fryer',
    on: 'kitchen-air-fryer/drawer',
    serves: true,
    press: [0, -0.13, 0.225],
    sound: 'fan',
    height: 0.11,
  },
];

/** Bites from the top edge: how high an outline still is at x. at: middle and radius of every bite, with the middle on the old edge. */
const bitten = (x: number, bites: number[][]) =>
  bites.reduce(
    (h, [cx, cy, r]) => (Math.abs(x - cx) < r ? Math.min(h, cy - Math.sqrt(r * r - (x - cx) ** 2)) : h),
    Infinity,
  );
/** A flat shape that stands upright: its outline, how thick it is, and what its faces and its edge are made of. */
function slab(s: Shapes, line: THREE.Vector2[], thick: number, edge: string, face?: string) {
  const shape = new THREE.Shape(line);
  const g = new THREE.ExtrudeGeometry(shape, {
    depth: thick * 0.7,
    bevelEnabled: true,
    bevelThickness: thick * 0.15,
    bevelSize: thick * 0.15,
    bevelSegments: 2,
    curveSegments: 1,
  });
  g.translate(0, 0, -thick * 0.35);
  s.add(edge, g);
  if (!face) return s;
  const mid = line.reduce((a, p) => a.add(p), new THREE.Vector2()).divideScalar(line.length);
  const f = new THREE.ShapeGeometry(new THREE.Shape(line.map(p => p.clone().sub(mid).multiplyScalar(0.94).add(mid))));
  const size = 0.1;
  const uv = f.getAttribute('uv');
  const p = f.getAttribute('position');
  for (let i = 0; i < uv.count; i++) uv.setXY(i, p.getX(i) / size, p.getY(i) / size);
  return s
    .add(face, f.clone(), at(0, 0, thick * 0.5 + 0.0004))
    .add(face, f, at(0, 0, -thick * 0.5 - 0.0004, 0, Math.PI));
}
const only = (state: number[], used?: number[]) => ({ state, ...(used && { used }) });
const till = (n: number) => Array.from({ length: n + 1 }, (_, i) => i);
type Look = { parts: THREE.Object3D[]; show: NonNullable<CarryConfig['show']> };

function toast(id: string): Look {
  const W = 0.052;
  const H = 0.1;
  const N = 40;
  const parts: THREE.Object3D[] = [];
  const show: Look['show'] = {};
  const bites = [
    [-0.03, 0.098, 0.022],
    [0.012, 0.094, 0.026],
    [0.045, 0.085, 0.026],
    [-0.012, 0.074, 0.026],
    [-0.045, 0.066, 0.03],
    [0.028, 0.062, 0.024],
    [-0.028, 0.045, 0.02],
    [0.005, 0.047, 0.022],
    [0.04, 0.044, 0.02],
  ];
  const eaten = [0, 3, 6, 9];
  /** A slice: straight below, with two round shoulders. */
  const line = (n: number) => {
    const p: THREE.Vector2[] = [];
    const top = (x: number) => {
      const a = Math.abs(x) / W;
      return (
        H -
        0.006 * (1 - Math.min(1, a * 2.2)) -
        (a > 0.72 ? 0.024 * (1 - Math.sqrt(Math.max(0, 1 - ((a - 0.72) / 0.28) ** 2))) : 0)
      );
    };
    p.push(new THREE.Vector2(-W * 0.92, 0.001), new THREE.Vector2(W * 0.92, 0.001));
    for (let i = 0; i <= N; i++) {
      const x = W - (2 * W * i) / N;
      p.push(new THREE.Vector2(x, Math.min(top(x), bitten(x, bites.slice(0, n)))));
    }
    return p;
  };
  const put = (name: string, s: Shapes, rule: Look['show'][string]) => {
    parts.push(s.group(`${id}-${name}`));
    show[`${id}-${name}`] = rule;
  };
  put('soft', slab(new Shapes(), line(0), 0.012, CRUST, RAW), only([COOKS]));
  eaten.forEach((n, k) =>
    put(`brown-${k}`, slab(new Shapes(), line(n), 0.012, CRUST, 'food-bun-crumb'), only([DONE, SERVED], [k])),
  );
  return { parts, show };
}
function pizza(id: string): Look {
  const R = 0.082;
  const parts: THREE.Object3D[] = [];
  const show: Look['show'] = {};
  const rnd = dice(17);
  const Q = Math.PI / 2;
  for (const done of [false, true])
    for (let k = 0; k < 4; k++) {
      const s = new Shapes();
      const a = k * Q + 0.02;
      const long = Q - 0.04;
      const ring = (r0: number, r1: number, y0: number, y1: number) => {
        const g = new THREE.LatheGeometry(
          [
            [r0, y0],
            [r1, y0],
            [r1, y1],
            [r0, y1],
            [r0, y0],
          ]
            .map(([x, y]) => new THREE.Vector2(x, y))
            .reverse(),
          14,
          a,
          long,
        );
        return g;
      };
      s.add(done ? CRUST : RAW, ring(0.0005, R * 0.9, 0.0005, 0.006))
        .add('food-pizza-sauce', ring(0.0006, R * 0.88, 0.0055, 0.0078))
        .add(done ? 'food-pizza-cheese' : RAW, ring(0.0007, R * 0.83, 0.0075, 0.0095));
      const rim = new THREE.TorusGeometry(R - 0.008, 0.0085, 10, 16, long).rotateX(Q).rotateY(a - Q + long);
      s.add(done ? CRUST : RAW, rim, at(0, 0.0088, 0, 0, 0, 0));
      for (const [r, w] of [
        [0.3, 0.5],
        [0.62, 0.2],
        [0.64, 0.78],
      ]) {
        const b = a + long * (w + (rnd() - 0.5) * 0.1);
        s.add(
          'food-pizza-sauce',
          new THREE.CylinderGeometry(0.0115, 0.0118, 0.0022, 18),
          at(Math.sin(b) * r * R, 0.0104, Math.cos(b) * r * R, (rnd() - 0.5) * 0.12, 0, (rnd() - 0.5) * 0.12),
        );
      }
      const name = `${id}-${done ? 'baked' : 'raw'}-${k}`;
      parts.push(s.group(name));
      show[name] = done ? only([DONE, SERVED], till(k)) : only([COOKS]);
    }
  return { parts, show };
}
/** Fries that lie in the basket, and in a paper cone afterwards. The cone gets emptier. */
function fries(id: string): Look {
  const rnd = dice(23);
  const lie = (m: string) => {
    const s = new Shapes();
    for (let i = 0; i < 34; i++) {
      const l = 0.055 + rnd() * 0.03;
      s.add(
        m,
        box(0.0085, 0.0085, l),
        at(
          (rnd() - 0.5) * 0.11,
          0.006 + ((0.03 * i) / 34) * rnd() + 0.004,
          (rnd() - 0.5) * 0.09,
          (rnd() - 0.5) * 0.25,
          rnd() * 6.28,
          rnd() * 1.5,
        ),
      );
    }
    return s;
  };
  const cone = new Shapes();
  const p = new THREE.CylinderGeometry(0.043, 0.028, 0.09, 32, 1, true).translate(0, 0.045, 0);
  const inner = new THREE.CylinderGeometry(0.0424, 0.0274, 0.09, 32, 1, true).translate(0, 0.0452, 0);
  inner.index!.array.reverse();
  const n = inner.getAttribute('normal');
  for (let i = 0; i < n.count; i++) n.setXYZ(i, -n.getX(i), -n.getY(i), -n.getZ(i));
  cone
    .add('plastic-red-gloss', p)
    .add(PAPER, inner)
    .add(PAPER, new THREE.CircleGeometry(0.0275, 32).rotateX(-Math.PI / 2), at(0, 0.003, 0));
  const parts = [lie(RAW).group(`${id}-raw`), lie('food-fry').group(`${id}-hot`), cone.group(`${id}-cone`)];
  const show: Look['show'] = {
    [`${id}-raw`]: only([COOKS]),
    [`${id}-hot`]: only([DONE]),
    [`${id}-cone`]: only([SERVED]),
  };
  for (let k = 0; k < 6; k++) {
    const s = new Shapes();
    for (let i = 0; i < 5; i++) {
      const a = (i / 5 + k * 0.13) * 6.283;
      const r = 0.005 + 0.017 * rnd();
      const l = 0.075 + rnd() * 0.03;
      const out = r * 6.5;
      s.add(
        'food-fry',
        box(0.0085, l, 0.0085),
        at(
          Math.cos(a) * r,
          0.022 + l / 2 + 0.014 * rnd(),
          Math.sin(a) * r,
          Math.sin(a) * out,
          a,
          -Math.cos(a) * out * 0.6,
        ),
      );
    }
    const name = `${id}-some-${k}`;
    parts.push(s.group(name));
    show[name] = only([SERVED], till(5 - k));
  }
  return { parts, show };
}
const PAPER = 'ceramic-white-satin';
/** The bag lies in the microwave, folded, and swells. Outside it stands open. */
function popcorn(id: string): Look {
  const W = 0.13;
  const H = 0.2;
  const D = 0.075;
  const rnd = dice(41);
  const pillow = (deep: number, m: THREE.Matrix4) => {
    const g = new THREE.SphereGeometry(1, 40, 24);
    const p = g.getAttribute('position');
    const uv = g.getAttribute('uv');
    for (let i = 0; i < p.count; i++) {
      const v = new THREE.Vector3().fromBufferAttribute(p, i);
      const sq = (a: number) => Math.sign(a) * Math.abs(a) ** 0.42;
      const x = (sq(v.x) * W) / 2;
      const y = (sq(v.y) * H) / 2;
      const k = Math.max(0, (1 - ((2 * x) / W) ** 4) * (1 - ((2 * y) / H) ** 4)) ** 0.5;
      const z = ((Math.sign(v.z || 1) * deep) / 2) * k * (0.94 + 0.06 * Math.sin(x * 160) * Math.sin(y * 120));
      p.setXYZ(i, x, y, z);
      uv.setXY(i, (((v.z < 0 ? -x : x) / W + 0.5) * 520) / 1248, 1 - ((0.5 - y / H) * 800) / 816);
    }
    g.computeVertexNormals();
    return new Shapes().add(PRINT, g, m);
  };
  const flat = at(0, 0, 0, -Math.PI / 2);
  const parts = [
    pillow(0.02, at(0, 0.011, 0).multiply(flat)).group(`${id}-folded`),
    pillow(D, at(0, D / 2, 0).multiply(flat)).group(`${id}-full`),
  ];
  const show: Look['show'] = { [`${id}-folded`]: only([COOKS]), [`${id}-full`]: only([DONE]) };
  // Open: four sides that lean outward a little, with a torn edge
  const open = new Shapes();
  const bag = (inside: boolean) => {
    const p: number[] = [];
    const uv: number[] = [];
    const index: number[] = [];
    const N = 48;
    const M = 6;
    const wide = (t: number) => (W / 2) * (0.93 + 0.07 * t);
    const deep = (t: number) => (D / 2) * (0.86 + 0.3 * t);
    for (let j = 0; j <= M; j++)
      for (let i = 0; i <= N; i++) {
        const t = j / M;
        const a = (i / N) * Math.PI * 2;
        const c = Math.cos(a);
        const s = Math.sin(a);
        const q = 1 / Math.max(Math.abs(c), Math.abs(s)) ** 0.8;
        const x = c * q * wide(t);
        const z = s * q * deep(t);
        const y = t * H * 0.86 + (j === M ? 0.004 * Math.sin(i * 2.7) + 0.003 * Math.sin(i * 5.1) : 0);
        p.push(x, y, z);
        uv.push((((s < 0 ? -x : x) / W + 0.5) * 520) / 1248, 1 - ((1 - y / H) * 800) / 816);
        if (i < N && j < M) {
          const k = j * (N + 1) + i;
          index.push(
            ...(inside
              ? [k, k + 1, k + N + 1, k + 1, k + N + 2, k + N + 1]
              : [k, k + N + 1, k + 1, k + 1, k + N + 1, k + N + 2]),
          );
        }
      }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3));
    g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
    g.setIndex(index);
    g.computeVertexNormals();
    return g;
  };
  open
    .add(PRINT, bag(false))
    .add(PAPER, bag(true).scale(0.985, 1, 0.985))
    .add(PRINT, box(W * 0.93, 0.0012, D * 0.86), at(0, 0.0007, 0));
  parts.push(open.group(`${id}-open`));
  show[`${id}-open`] = only([SERVED]);
  // What is in it: a heap that sinks
  for (let k = 0; k < 6; k++) {
    const s = new Shapes();
    const y = H * (0.8 - 0.115 * k);
    for (let i = 0; i < 26; i++) {
      const x = (rnd() - 0.5) * W * 0.8;
      const z = (rnd() - 0.5) * D * 0.78;
      const top = y + 0.012 * (1 - ((2 * x) / W) ** 2) - 0.008 * rnd();
      for (let q = 0; q < 3; q++)
        s.add(
          q ? 'food-popcorn' : PAPER,
          new THREE.IcosahedronGeometry(0.0052 + 0.0025 * rnd(), 1),
          at(
            x + (rnd() - 0.5) * 0.009,
            top + (rnd() - 0.5) * 0.008,
            z + (rnd() - 0.5) * 0.009,
            rnd() * 3,
            rnd() * 3,
            0,
          ),
        );
    }
    s.add('food-popcorn', box(W * 0.84, 0.002, D * 0.8), at(0, y - 0.006, 0));
    const name = `${id}-heap-${k}`;
    parts.push(s.group(name));
    show[name] = only([SERVED], [k]);
  }
  return { parts, show };
}
const LOOKS: Record<string, (id: string) => Look> = { toast, pizza, fries, popcorn };

/** One appliance and what it makes. */
class Cooker {
  private foods: Thing[];
  private k = 0;
  private spot = new THREE.Vector3();
  private turn = 0;
  private lift = 0;
  private heat = 0;
  private glow: THREE.Mesh | null = null;
  private hot = tsl.own(0);
  private swell = tsl.own(0);
  private lever: THREE.Object3D | null = null;
  private rest = 0;
  private table: THREE.Object3D | null = null;
  private round = 0;
  private pops = 0;
  constructor(
    private world: World,
    readonly on: Maker,
    home: number[],
  ) {
    this.turn = THREE.MathUtils.degToRad(home[3]);
    this.spot = this.point(on.spot, home);
    const s = this.spot;
    this.foods = Array.from({ length: EACH }, (_, i) => {
      const item = `${on.name}-${i + 1}`;
      const { parts, show } = LOOKS[on.name](item);
      return carried(
        world,
        {
          item,
          kind: on.kind,
          say: on.say,
          room: 'kitchen',
          at: [s.x, -s.z, s.y],
          turn: home[3],
          height: on.height,
          grip:
            on.kind === 'nibbles'
              ? on.name === 'fries'
                ? [0, 0, 0.049]
                : [0.064, 0, 0.075]
              : on.kind === 'pizza'
                ? [0.08, 0, 0.008]
                : [0.05, 0, 0.032],
          show,
          ...(on.on && { on: on.on }),
        },
        parts,
        t => !(world.carry.athome(t) && t.state !== NONE),
      );
    });
    this.lever = world.objects.get(`${on.id}/lever`) ?? null;
    if (this.lever) this.rest = this.lever.position.y;
    this.table = world.objects.get(`${on.id}/turntable`) ?? null;
    this.light(home);
  }
  /** A point of the appliance in the house. */
  private point([x, y, z]: number[], [hx, hy, hz] = this.world.cfg.placed![this.on.id]) {
    return new THREE.Vector3(x, z, -y).applyAxisAngle(UP, this.turn).add(toThree([hx, hy, hz]));
  }
  /** Hot wires, and the lit window of the microwave with the shadow of the bag in it. */
  private light(home: number[]) {
    const { on, hot, swell } = this;
    const m = new THREE.MeshBasicNodeMaterial({
      transparent: true,
      depthWrite: false,
      blending: THREE.AdditiveBlending,
    });
    const s = new Shapes();
    let g: THREE.BufferGeometry | null = null;
    if (on.id === 'kitchen-toaster') {
      for (const y of [-0.019, 0.019])
        for (const side of [-1, 1])
          for (let i = 0; i < 4; i++)
            s.add('x', box(0.3, 0.0022, 0.0012), at(0, 0.09 + i * 0.022, -(y + side * 0.0115)));
      m.colorNode = tsl.vec3(1, 0.16, 0.02).mul(hot).mul(0.35) as any;
    } else if (on.id === 'kitchen-toaster-oven') {
      for (const z of [0.11, 0.238])
        for (const y of [-0.06, 0.06])
          s.add('x', new THREE.CylinderGeometry(0.0043, 0.0043, 0.3, 10).rotateZ(Math.PI / 2), at(-0.021, z, -y));
      m.colorNode = tsl.vec3(1, 0.17, 0.025).mul(hot).mul(0.08) as any;
    } else if (on.id === 'kitchen-microwave') {
      g = new THREE.PlaneGeometry(0.366, 0.216).translate(-0.154, 0.191, 0.1895);
      const p = tsl.uv().sub(tsl.vec2(0.62, 0.0)).mul(tsl.vec2(0.366, 0.216));
      const high = swell.mul(0.058).add(0.018);
      const d = tsl.length(p.div(tsl.vec2(0.092, high)));
      const holes = tsl
        .sin(tsl.uv().x.mul(420))
        .mul(tsl.sin(tsl.uv().y.mul(250)))
        .mul(0.25)
        .add(0.75);
      m.colorNode = tsl
        .vec3(1, 0.82, 0.55)
        .mul(tsl.smoothstep(0.92, 1.08, d).mul(0.85).add(0.15))
        .mul(tsl.uv().y.mul(0.5).add(0.5))
        .mul(holes)
        .mul(hot)
        .mul(0.006) as any;
    } else return;
    this.glow = new THREE.Mesh(g ?? s.meshes()[0].geometry, m);
    const { glow } = this;
    glow.name = `${on.id}-glow`;
    glow.position.copy(toThree(home));
    glow.rotation.y = this.turn;
    glow.visible = glow.castShadow = glow.receiveShadow = false;
    glow.userData.lively = true;
    glow.renderOrder = 2;
    this.world.scene.add(glow);
    glow.updateMatrixWorld(true);
  }
  private get door() {
    return this.on.door ? this.world.openings.find(o => o.cfg.id === `${this.on.id}/${this.on.door}`) : undefined;
  }
  /** What is in it now. */
  private get inside() {
    const { carry } = this.world;
    return this.foods.find(t => t.state !== NONE && carry.athome(t));
  }

  offer(p: THREE.Vector3): Usable | null {
    const { world, on, door } = this;
    const { carry } = world;
    const home = world.cfg.placed![on.id];
    const q = p.clone().sub(toThree(home)).applyAxisAngle(UP, -this.turn);
    const [w, d, h] = on.size;
    const out = on.on && door ? door.open * 0.175 : 0;
    if (
      carry.held ||
      carry.busy ||
      Math.abs(q.x) > w + 0.03 ||
      q.z > d + 0.04 + out ||
      q.z < -d - 0.02 ||
      q.y < -0.01 ||
      q.y > h
    )
      return null;
    const also = door
      ? () => ({
          label: `${door.target ? 'Close' : 'Open'} the ${on.door}`,
          use: () => {
            door.target = door.target ? 0 : 1;
          },
        })
      : undefined;
    const say = (text: string): Usable => ({ label: () => text, use: () => {}, note: true, also });
    const { inside } = this;
    if (inside?.state === COOKS) return say(`The ${on.say} ${on.name === 'fries' ? 'are' : 'is'} not done yet`);
    if (inside) return { label: () => `Take the ${on.say}`, reach: 2, use: () => this.out(inside), also };
    if (!world.power.has('kitchen')) return say('The kitchen has no power');
    const free = this.foods.find(t => t.state === NONE) ?? this.foods.find(t => t.holder < 0 && !carry.athome(t));
    return free
      ? { label: () => on.make, reach: 2, use: () => this.start(free), also }
      : say(`Enough ${on.say} for now. Eat that first`);
  }
  /** Toward the visitor from the appliance. */
  private get front() {
    return new THREE.Vector3(0, 0, 1).applyAxisAngle(UP, this.turn);
  }
  private start(t: Thing) {
    const { world, on, spot, front } = this;
    const self = this;
    const hands = world.doing;
    const { carry, sounds } = world;
    const door = this.door;
    const turn = new THREE.Quaternion().setFromAxisAngle(UP, this.turn);
    const top = on.kind === 'toast';
    const grip = t.grip.clone().applyQuaternion(turn);
    const p = new THREE.Vector3();
    let inside = false;
    t.used = 0;
    t.state = COOKS;
    if (!carry.athome(t)) carry.home(t);
    t.state = COOKS;
    const to = () => (on.on ? t.home.parent.localToWorld(t.home.at.clone()) : spot.clone()).add(grip);
    const away = () =>
      to()
        .addScaledVector(top ? UP : front, top ? 0.17 : 0.24)
        .add(new THREE.Vector3(0, top ? 0 : on.on ? 0.17 : 0.03, 0));
    hands.gaze = spot.clone();
    hands.run(
      (function* (): Steps {
        if (door && door.t < 0.9) {
          door.target = 1;
          t.root.visible = false;
          yield* hands.over(0.75);
        }
        hands.fetch(t);
        yield* hands.over(0.45, k => hands.hold(away(), turn, smooth(k)));
        yield* hands.over(0.4, k => hands.hold(p.lerpVectors(away(), to(), smooth(k)).clone(), turn, 1));
        self.lift = 0;
        inside = true;
        carry.put(null);
        carry.pose = null;
        if (door) {
          yield* hands.over(0.15);
          door.target = 0;
          yield* hands.over(0.6);
        }
        const at = self.point(on.press);
        yield* hands.reach(
          at
            .clone()
            .add(new THREE.Vector3(-0.012, -0.075, 0))
            .addScaledVector(front, 0.03),
          hands.level,
          'open',
          () => sounds.play('click', at, top ? 0.75 : 1.1),
          0.12,
        );
      })(),
      spot,
      () => {
        if (inside) return;
        t.state = NONE;
        if (t === carry.held) carry.put(null);
        else carry.home(t);
        carry.look(t);
      },
    );
  }
  private out(t: Thing) {
    const { world, spot } = this;
    const hands = world.doing;
    const { carry } = world;
    const door = this.door;
    const { serves } = this.on;
    hands.gaze = spot.clone();
    hands.run(
      (function* (): Steps {
        if (door && door.t < 0.9) {
          door.target = 1;
          yield* hands.over(0.75);
        }
        if (serves) t.state = SERVED;
        carry.take(t);
        if (serves) world.sounds.play('rug', spot, 1.4);
        yield* hands.over(0.5);
        if (door) door.target = 0;
      })(),
      spot,
      () => {},
    );
  }

  tick(dt: number) {
    const { world, on, inside, spot, lever, table, glow } = this;
    const { sounds, carry } = world;
    const cooks =
      inside?.state === COOKS && (!this.door || this.door.t < 0.02 || this.k > 0) && world.power.has('kitchen');
    // Eaten from and put back, or served and put back: that one is gone, and the appliance is free
    if (inside && !carry.busy && inside !== carry.held && (inside.used > 0 || inside.state === SERVED)) {
      carry.renew(inside);
      return;
    }
    if (cooks) {
      this.k = Math.min(1, this.k + dt / on.seconds);
      if (this.k === 1) {
        this.k = 0;
        inside!.state = DONE;
        carry.look(inside!);
        sounds.play(
          on.kind === 'toast' ? 'breaker' : 'ready',
          spot,
          on.kind === 'toast' ? 1.5 : on.name === 'popcorn' ? 1.7 : 1.3,
          on.kind === 'toast' ? 0.5 : 0.5,
        );
        this.pops = 0;
      }
    } else if (!inside) this.k = 0;
    const now = inside?.state === COOKS && cooks;
    sounds.hold(`cooks:${on.id}`, on.sound, spot, now);
    if (on.name === 'popcorn') {
      const rush = now
        ? THREE.MathUtils.smoothstep(this.k, 0.25, 0.5) * (1 - 0.92 * THREE.MathUtils.smoothstep(this.k, 0.78, 0.98))
        : 0;
      this.pops += dt * rush * 13;
      while (this.pops > 1) {
        this.pops -= 0.3 + 1.4 * Math.random();
        sounds.play('pop', spot, 0.8 + 0.5 * Math.random(), 0.25 + 0.4 * Math.random());
      }
      this.swell.value = now ? THREE.MathUtils.smoothstep(this.k, 0.28, 0.85) : inside ? 1 : 0;
      if (now && this.k > 0.8) {
        const full = inside!.parts.find(q => q.object.name.endsWith('-full'));
        const folded = inside!.parts.find(q => q.object.name.endsWith('-folded'));
        if (full && folded && !full.object.visible) {
          full.object.visible = true;
          for (const c of full.object.children) c.visible = true;
          folded.object.visible = false;
          reshape();
        }
      }
    }
    const warm = now ? 1 : 0;
    const was = this.heat;
    this.heat = on.id === 'kitchen-microwave' ? warm : THREE.MathUtils.damp(this.heat, warm, warm ? 0.9 : 0.6, dt);
    if (glow) {
      this.hot.value = this.heat;
      const shows = this.heat > 0.02;
      if (glow.visible !== shows) {
        glow.visible = shows;
        reshape();
      }
    }
    if (!now && was < 1e-3 && !inside && !this.lift) {
      if (!lever || lever.position.y === this.rest) return;
    }
    if (lever) {
      const goal = now ? 0 : 1;
      const y = (this.lift = goal ? Math.min(1, this.lift + dt / 0.09) : Math.max(0, this.lift - dt / 0.35));
      const low = this.rest - 0.07 * (1 - y);
      if (Math.abs(lever.position.y - low) > 1e-5) {
        lever.position.y = low;
        lever.updateMatrixWorld(true);
        moved(lever);
      }
      if (inside && !inside.parts.every(q => !q.object.visible)) {
        inside.root.position.copy(inside.home.at);
        inside.root.position.y += 0.058 * y + (y > 0 && y < 1 && goal ? 0.01 : 0);
        inside.root.updateMatrixWorld(true);
      }
    }
    if (table && now) {
      this.round += dt * 0.63;
      table.rotation.y = this.round;
      table.updateMatrixWorld(true);
      inside!.root.quaternion.copy(inside!.home.turn).multiply(TURN.setFromAxisAngle(UP, this.round));
      inside!.root.updateMatrixWorld(true);
    }
  }
}
const TURN = new THREE.Quaternion();

/** Eight popsicles in an open box in the freezer. */
const TASTES = ['cherry', 'orange', 'lime'];
const BOX = [0.18, 0.1, 0.1];
const FREEZER = 'garage-freezer';
const AGAIN = 30;
function popsicle(id: string, taste: string): Look {
  const W = 0.0235;
  const TOP = 0.15;
  const LOW = 0.052;
  const parts: THREE.Object3D[] = [];
  const show: Look['show'] = {};
  const s = new Shapes();
  const stick = Array.from({ length: 24 }, (_, i) => {
    const a = (i / 24) * Math.PI * 2;
    return new THREE.Vector2(0.0052 * Math.cos(a), (Math.sin(a) > 0 ? 0.088 : 0.0055) + 0.0052 * Math.sin(a));
  });
  slab(s, stick, 0.0024, 'wood-birch-amber');
  parts.push(s.group(`${id}-stick`));
  show[`${id}-stick`] = only([0]);
  const bites = [
    [0.012, 0.15, 0.017],
    [-0.012, 0.142, 0.016],
    [0.01, 0.126, 0.018],
    [-0.013, 0.116, 0.017],
    [0.011, 0.099, 0.018],
    [-0.011, 0.092, 0.016],
    [0.012, 0.075, 0.016],
    [-0.011, 0.073, 0.015],
  ];
  for (let k = 0; k < 5; k++) {
    const line: THREE.Vector2[] = [
      new THREE.Vector2(-W + 0.004, LOW),
      new THREE.Vector2(W - 0.004, LOW),
      new THREE.Vector2(W, LOW + 0.004),
    ];
    const cut = bites.slice(0, k * 2);
    for (let i = 0; i <= 30; i++) {
      const x = W - (2 * W * i) / 30;
      const y = TOP - W + Math.sqrt(Math.max(0, W * W - x * x));
      line.push(new THREE.Vector2(x, Math.max(LOW + 0.006, Math.min(y, bitten(x, cut)))));
    }
    line.push(new THREE.Vector2(-W, LOW + 0.004));
    const g = slab(new Shapes(), line, 0.0155, `food-ice-${taste}`).group(`${id}-ice-${k}`);
    parts.push(g);
    show[g.name] = only([0], [k]);
  }
  return { parts, show };
}

export class Snacks implements Work {
  private cookers: Cooker[];
  private pops: Thing[] = [];
  private box: THREE.Group | null = null;
  private wait = 0;
  private print: THREE.Texture | null = null;
  private papers = new Map<Room, Promise<THREE.Material>>();
  private worn = new WeakMap<THREE.Mesh, THREE.Material>();
  private bags: Thing[] = [];
  constructor(private world: World) {
    const { placed = {} } = world.cfg;
    this.cookers = MAKERS.filter(m => placed[m.id]).map(m => new Cooker(world, m, placed[m.id]));
    world.offers.push((_, p) => {
      for (const c of this.cookers) {
        const q = c.offer(p);
        if (q) return q;
      }
      return null;
    });
    this.bags = world.carry.things.filter(t => /^popcorn-/.test(t.cfg.item));
    this.freeze(placed[FREEZER]);
  }
  private freeze(home?: number[]) {
    if (!home) return;
    const { world } = this;
    const [W, H, D] = BOX;
    const z = 0.8605;
    const garage = world.plan.roomOf('garage')!;
    const s = new Shapes();
    const Q = Math.PI / 2;
    const side = (u: number, v: number, w: number, wide: number, m: THREE.Matrix4) => {
      const g = new THREE.PlaneGeometry(wide, H);
      const uv = g.getAttribute('uv');
      for (let i = 0; i < 4; i++) uv.setXY(i, (u + uv.getX(i) * w) / 1248, 1 - (v + (1 - uv.getY(i)) * 400) / 816);
      s.add(PRINT, g, m).add('cardboard-gray', box(wide, H, 0.0008), m.clone().multiply(at(0, 0, -0.0006)));
    };
    side(528, 0, 720, W, at(0, H / 2, D / 2));
    side(528, 0, 720, W, at(0, H / 2, -D / 2, 0, Math.PI));
    side(528, 408, 400, D, at(W / 2, H / 2, 0, 0, Q));
    side(528, 408, 400, D, at(-W / 2, H / 2, 0, 0, -Q));
    s.add('cardboard-gray', box(W, 0.0008, D), at(0, 0.0005, 0));
    const g = (this.box = s.group('popsicle-box'));
    const x = home[0] - 0.05;
    const y = home[1] - 0.02;
    g.position.copy(toThree([x, y, home[2] + z]));
    g.rotation.y = 0.06;
    settle(world, g, garage);
    for (let i = 0; i < 8; i++) {
      const taste = TASTES[(i * 2) % 3];
      const item = `popsicle-${i + 1}`;
      const { parts, show } = popsicle(item, taste);
      const t = carried(
        world,
        {
          item,
          kind: 'popsicle',
          say: `${taste} popsicle`,
          room: 'garage',
          at: [
            x + ((i % 4) - 1.5) * 0.041 + 0.002 * Math.sin(i * 5),
            y + (i < 4 ? -0.024 : 0.024),
            home[2] + z + 0.0015 + 0.004 * (i % 3 === 1 ? 1 : 0),
          ],
          turn: 3 + 9 * Math.sin(i * 7),
          height: 0.15,
          grip: [0, 0, 0.03],
          show,
          behind: `${FREEZER}/garage freezer`,
        },
        parts,
        t => t.state !== SPENT,
      );
      this.pops.push(t);
    }
  }
  /** The print on the bags and on the box, in the light of the room each is in. */
  private paper(room: Room) {
    const had = this.papers.get(room);
    if (had) return had;
    const { world } = this;
    const made = (async () => {
      if (!this.print) {
        this.print = await new THREE.TextureLoader().loadAsync(art);
        this.print.colorSpace = THREE.SRGBColorSpace;
        this.print.anisotropy = 16;
      }
      const m = (await world.materials.get(PRINT, {
        atlas: null,
        room,
        own: `snacks-${this.papers.size}`,
      } as any)) as any;
      m.colorNode = tsl.texture(this.print!, tsl.uv()).rgb.mul(0.85);
      m.roughnessNode = tsl.float(0.5);
      m.needsUpdate = true;
      return m as THREE.Material;
    })();
    this.papers.set(room, made);
    return made;
  }
  private dress(g: THREE.Object3D, room: Room) {
    g.traverse(o => {
      const m = o as THREE.Mesh;
      if (!m.isMesh || m.userData.material !== PRINT) return;
      const want = this.worn.get(m);
      if ((want && m.material === want) || m.userData.asked) return;
      m.userData.asked = true;
      void this.paper(room).then(x => {
        m.userData.asked = false;
        m.material = x;
        this.worn.set(m, x);
        m.visible = m.parent!.visible;
        reshape();
      });
    });
  }

  tick(dt: number) {
    for (const c of this.cookers) c.tick(dt);
    if (this.box) this.dress(this.box, this.world.plan.roomOf('garage')!);
    for (const t of this.bags) if (t.state && t.light) this.dress(t.root, t.light as unknown as Room);
    // A new box, once all are eaten and the door has been shut for a while
    const { pops, world } = this;
    if (!pops.length || !pops.every(t => t.state === SPENT)) {
      this.wait = 0;
      return;
    }
    const door = world.openings.find(o => o.cfg.id.startsWith(`${FREEZER}/`));
    if (door?.t) this.wait = 0;
    else if ((this.wait += dt) > AGAIN) {
      this.wait = 0;
      for (const t of pops) world.carry.renew(t);
    }
  }
}
