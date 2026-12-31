// Making the beds. Whoever lay on one leaves it ruffled, and after some days it is no longer smooth anyway: the cover is pushed down on one side, and folds run across it. One press pulls it up again
// and strokes it flat. The covers stay the ones of their room, with their light. Only their points move, and only while something changes.
import * as THREE from 'three/webgpu';
import { BEDS, LEFT } from '../../server/housework.ts';
import type { Chores } from '../chores';
import { Around } from '../engine/around';
import { toThree } from '../engine/coords';
import { reshape } from '../engine/flat';
import { smooth, type Steps } from '../engine/hands';
import { tsl } from '../engine/tsl';
import { moved } from '../engine/still';
import type { Usable, World } from '../engine/world';
import type { Work } from './index';
import { Several } from './task';

/** A bed, seen from above: u goes across it, v toward the head, both in meters from its middle. */
interface Lay {
  zone: string;
  /** Where the middle stands on the floor, in the axes of the house, and which way it is turned. */
  at: number[];
  turn: number;
  say: string;
  /** Where the upper hem of the cover lies, and its top above the floor. */
  hem: number;
  top: number;
  /** Which side is pushed down: from u on toward this side, over so many meters, and how far. */
  from: number;
  side: 1 | -1;
  over: number;
  far: number;
  /** Where the light of the window comes from: across, up, and toward the head. */
  sun: number[];
  /** What lies on the cover: from and to in u, from and to in v. Nothing moves below it. */
  calm: number[][];
  /** The cover and the sheet below it, by their materials. The large bed has shapes of its own instead. */
  cover?: string;
  sheet?: string;
  seed: number;
}
const LAYS: Lay[] = [
  {
    zone: 'primary-bedroom',
    at: [5.545, 1.376, 2.639],
    turn: 270,
    say: 'bed',
    hem: 0.57,
    top: 0.62,
    from: 0.8,
    side: -1,
    over: 1.1,
    far: 0.62,
    sun: [0.8, 0.6, 0],
    calm: [[-0.95, 0.95, 0.24, 1.2]],
    seed: 3,
  },
  {
    zone: 'bedroom-a',
    at: [-4.27, 5.316, 2.639],
    turn: 90,
    say: 'bed',
    hem: 0.63,
    top: 0.58,
    from: -0.3,
    side: -1,
    over: 0.42,
    far: 0.62,
    sun: [0, 0.6, 0.8],
    calm: [
      [-0.4, 0.16, 0.18, 0.45],
      [0.2, 0.9, 0.5, 1.2],
    ],
    cover: 'print-block-dungeon',
    sheet: 'fabric-cotton-ice',
    seed: 5,
  },
  {
    zone: 'bedroom-b',
    at: [-4.54, 0.681, 2.639],
    turn: 180,
    say: 'bed',
    hem: 0.66,
    top: 0.58,
    from: -0.32,
    side: -1,
    over: 0.42,
    far: 0.62,
    sun: [0, 0.6, 0.8],
    calm: [
      [-0.42, 0.18, 0.44, 0.9],
      [0.38, 0.8, 0.02, 0.56],
    ],
    cover: 'print-web-red',
    sheet: 'fabric-cotton-white',
    seed: 9,
  },
];
const HIGH = 0.15;
const REACH = 1.2;
const SETTLE = 1.3;
const EVERY = 0.7;
const FAR = 2.2; // the highest folds, how far below its hem the cover is pushed together, and seconds for a change that somebody else made
/** Baked light knows nothing of new folds, and light from all around hides them. So their sides away from the window get darker: a black veil on the same points, as thick as `dim` says. */
let veil: THREE.Material | null = null;
const veiled = () => {
  if (veil) return veil;
  const m = new THREE.MeshBasicNodeMaterial({
    transparent: true,
    depthWrite: false,
    polygonOffset: true,
    polygonOffsetFactor: -2,
    polygonOffsetUnits: -2,
  });
  m.colorNode = tsl.vec3(0) as any;
  m.opacityNode = tsl.varying(tsl.attribute('dim', 'float')) as any;
  return (veil = m);
};
const soft = (k: number) => {
  k = Math.min(1, Math.max(0, k));
  return k * k * (3 - 2 * k);
};
function noise(x: number, y: number, seed: number) {
  const i = Math.floor(x);
  const j = Math.floor(y);
  const a = soft(x - i);
  const b = soft(y - j);
  const h = (p: number, q: number) => {
    const s = Math.sin(p * 127.1 + q * 311.7 + seed * 74.7) * 43758.5453;
    return (s - Math.floor(s)) * 2 - 1;
  };
  return (h(i, j) * (1 - a) + h(i + 1, j) * a) * (1 - b) + (h(i, j + 1) * (1 - a) + h(i + 1, j + 1) * a) * b;
}
/** Folds of cloth: narrow on top and wide in between. */
const fold = (t: number) => (0.5 + 0.5 * Math.cos(t * Math.PI * 2)) ** 1.4;

/** How far down the cover is pushed at a place, and how high its folds are there. */
function ruffled(l: Lay, u: number, v: number): [number, number] {
  const below = l.hem - v;
  const hang = 1 - 0.7 * soft((Math.abs(u) - 0.7) / 0.14);
  const free = l.calm.reduce(
    (k, [a, b, c, d]) => k * soft(Math.hypot(Math.max(a - u, 0, u - b), Math.max(c - v, 0, v - d)) / 0.14),
    1,
  );
  const pushed = l.far * soft(((u - l.from) * l.side) / l.over) * hang * (0.86 + 0.2 * noise(u * 3.1, 0.5, l.seed + 4));
  const down = pushed * (1 - soft(below / REACH));
  const tight = pushed * soft((below + 0.02) / 0.1) * (1 - soft((below - 0.25) / 0.5));
  const x = u + 0.1 * noise(u * 2.4, v * 2.4, l.seed);
  const y = v + 0.1 * noise(u * 2.4, v * 2.4, l.seed + 1);
  const much = (s: number) => soft(0.5 + 0.8 * noise(u * 1.7, v * 1.7, l.seed + s));
  const folds =
    0.75 * fold((x * 0.5 * -l.side + y * 0.86) / 0.31) * much(2) +
    0.6 * fold((x * 0.93 + y * 0.36 * l.side) / 0.25) * much(3) +
    0.4 * soft(0.5 + 1.1 * noise(u * 2.2 + 7, v * 2.2, l.seed + 5)) +
    0.7 * Math.min(1, tight / 0.16) * fold((y + 0.25 * x) / 0.135);
  return [
    down,
    HIGH *
      folds *
      free *
      soft((0.78 - Math.abs(u)) / 0.14) *
      soft((v + 0.98) / 0.22) *
      (0.35 + 0.65 * soft(below / 0.12)),
  ];
}

/** Points that go along with the covers of one bed, as they are when it is made and how each of them changes. */
class Points {
  private down: Float32Array;
  private up: Float32Array;
  private ways: Float32Array;
  private when: Float32Array;
  /** p and n: bed axes, u, height, and -v. rigid: a pillow, which only slides and turns a little as a whole. */
  constructor(
    private lay: Lay,
    private p: Float32Array,
    private n: Float32Array | null,
    private rigid?: { at: number[]; turn: number; by: number[] },
  ) {
    const many = p.length / 3;
    const e = 0.006;
    this.down = new Float32Array(many);
    this.up = new Float32Array(many);
    this.when = new Float32Array(many);
    this.ways = new Float32Array(n ? many * 3 : 0);
    if (rigid) return;
    for (let i = 0; i < many; i++) {
      const u = p[i * 3];
      const v = -p[i * 3 + 2];
      const [d, h] = ruffled(lay, u, v);
      this.down[i] = d;
      this.up[i] = h;
      this.when[i] = Math.min(1, Math.max(0, (lay.hem - v) / 1.5));
      if (!n) continue;
      const a = ruffled(lay, u + e, v);
      const b = ruffled(lay, u, v + e);
      this.ways.set([(a[1] - h) / e, (b[1] - h) / e, (b[0] - d) / e], i * 3); // how steep the folds are, and how much the cloth is pushed together
    }
  }
  /** pushed: how much of the way down the cover is. folds: how much of the folds is there. stroked: how far they are stroked away, from the hem to the foot. */
  write(pushed: number, folds: number, stroked: number, p: Float32Array, n: Float32Array | null, dim?: Float32Array) {
    const { rigid: r } = this;
    const [sx, sy, sv] = this.lay.sun;
    if (r) {
      const c = Math.cos(r.turn * pushed);
      const s = Math.sin(r.turn * pushed);
      for (let i = 0; i < p.length; i += 3) {
        const x = this.p[i] - r.at[0];
        const z = this.p[i + 2] - r.at[1];
        p[i] = r.at[0] + x * c + z * s + r.by[0] * pushed;
        p[i + 1] = this.p[i + 1];
        p[i + 2] = r.at[1] - x * s + z * c + r.by[1] * pushed;
        if (n) {
          const a = this.n![i];
          const b = this.n![i + 2];
          n[i] = a * c + b * s;
          n[i + 1] = this.n![i + 1];
          n[i + 2] = -a * s + b * c;
        }
      }
      return;
    }
    for (let k = 0, i = 0; k < this.down.length; k++, i += 3) {
      const f = folds * (1 - soft(stroked * 1.35 - this.when[k]));
      const d = this.down[k] * pushed;
      p[i] = this.p[i];
      p[i + 1] = this.p[i + 1] + this.up[k] * f;
      p[i + 2] = this.p[i + 2] + d;
      if (!n) continue;
      const [a, b, c] = [this.ways[i], this.ways[i + 1], this.ways[i + 2]];
      const x = this.n![i];
      const y = this.n![i + 1];
      const z = this.n![i + 2] / Math.max(0.35, 1 - c * pushed);
      const nx = x - a * f * y;
      const nz = z + b * f * y;
      const l = Math.hypot(nx, y, nz) || 1;
      n[i] = nx / l;
      n[i + 1] = y / l;
      n[i + 2] = nz / l;
      if (dim)
        dim[k] = Math.min(
          0.55,
          Math.max(
            0,
            ((this.n![i] - n[i]) * sx + (this.n![i + 1] - n[i + 1]) * sy - (this.n![i + 2] - n[i + 2]) * sv) * 0.8,
          ),
        );
    }
  }
}

class Cover {
  readonly task: Several;
  /** How ruffled it looks, from 0 to 1. */
  level = 0;
  busy = false;
  readonly middle: THREE.Vector3;
  private frame = new THREE.Matrix4();
  private back: THREE.Matrix4;
  private parts: ((pushed: number, folds: number, stroked: number) => void)[] | null = null;
  private bare: THREE.Mesh | null = null;
  private light: Around | null = null;
  private veils: THREE.Mesh[] = [];
  private dusk: THREE.Mesh | null = null;
  constructor(
    private world: World,
    chores: Chores,
    readonly i: number,
    readonly lay: Lay,
  ) {
    this.task = new Several(chores, 'beds');
    this.frame.makeRotationY(THREE.MathUtils.degToRad(lay.turn)).setPosition(toThree(lay.at));
    this.back = this.frame.clone().invert();
    this.middle = this.spot(0, 0);
  }
  /** A place on top of the cover. */
  spot(u: number, v: number, up = 0) {
    return new THREE.Vector3(u, this.lay.top + up, -v).applyMatrix4(this.frame);
  }
  holds(at: THREE.Vector3) {
    const p = at.clone().applyMatrix4(this.back);
    return Math.abs(p.x) < 1.05 && p.z > -1.1 && p.z < 1.25 && p.y > 0.1 && p.y < 1.05;
  }

  /** The veil over one of the covers. It shares its points. */
  private shade(m: THREE.Mesh, group: THREE.Object3D) {
    const g = new THREE.BufferGeometry();
    const from = m.geometry;
    const dim = new THREE.BufferAttribute(new Float32Array(from.getAttribute('position').count), 1);
    const v = new THREE.Mesh(g, veiled());
    g.setAttribute('position', from.getAttribute('position'));
    g.setAttribute('dim', dim);
    g.setIndex(from.index);
    v.name = 'folds';
    v.castShadow = v.receiveShadow = v.visible = false;
    v.frustumCulled = false;
    v.renderOrder = 1;
    v.userData.lively = true;
    group.add(v);
    m.updateWorldMatrix(true, false);
    v.matrixAutoUpdate = false;
    v.matrix.copy(group.matrixWorld).invert().multiply(m.matrixWorld);
    v.updateMatrixWorld(true);
    this.world.view.include(this.lay.zone, v);
    reshape();
    this.veils.push(v);
    return dim;
  }

  /** Learns the points of the covers, when they change for the first time. */
  private learn() {
    const { world, lay, frame, back } = this;
    const out: NonNullable<Cover['parts']> = [];
    this.parts = out;
    const kept = world.kept.get(world.cfg.zones[lay.zone].chunk ?? lay.zone);
    if (!kept) {
      this.parts = null;
      return;
    }
    if (!lay.cover) {
      // the adjustable bed bends what is written here
      const bed = world.beds[0]?.bed;
      const all = new Map<THREE.Mesh, Points>();
      const dims = new Map<THREE.Mesh, THREE.BufferAttribute>();
      if (!bed) return;
      out.push((a, b, c) =>
        bed.ruffle((m, p, n) => {
          let q = all.get(m);
          if (!q) {
            let name = '';
            for (let o: THREE.Object3D | null = m; o; o = o.parent) name += `${o.name} `;
            if (/primary-(mattress|bed-base)/.test(name)) return;
            const soft = /primary-(sham|pillow)[a-z-]*(\d)/.exec(name);
            let rigid;
            if (soft) {
              const box = [0, 2].map(k => {
                let lo = 1e9;
                let hi = -1e9;
                for (let i = k; i < p.length; i += 3) {
                  lo = Math.min(lo, p[i]);
                  hi = Math.max(hi, p[i]);
                }
                return (lo + hi) / 2;
              });
              const s = Math.sign(box[0]);
              rigid = {
                at: box,
                turn: s * (soft[1] === 'sham' ? (s === lay.side ? 0.55 : -0.2) : s === lay.side ? -0.12 : 0.1),
                by: soft[1] === 'sham' ? (s === lay.side ? [-0.05 * s, 0.17] : [0.03 * s, 0.05]) : [0, 0],
              };
            }
            all.set(m, (q = new Points(lay, p.slice(), n.slice(), rigid)));
            if (!rigid) dims.set(m, this.shade(m, kept.group));
          }
          const dim = dims.get(m);
          q.write(a, b, c, p, n, dim?.array as Float32Array);
          if (dim) dim.needsUpdate = true;
        }),
      );
      return;
    }
    const v = new THREE.Vector3();
    const near = new Set<string>();
    const key = (x: number, y: number, z: number) =>
      `${Math.floor(x / 0.02)},${Math.floor(y / 0.02)},${Math.floor(z / 0.02)}`;
    const turn = new THREE.Matrix3().setFromMatrix4(back);
    const away = new THREE.Matrix3().setFromMatrix4(frame);
    const cover = kept.meshes.filter(m => (m.material as THREE.Material).userData?.id === lay.cover);
    const learn = (m: THREE.Mesh, some: ((x: number, y: number, z: number) => boolean) | null) => {
      const at = m.geometry.getAttribute('position') as THREE.BufferAttribute;
      const normal = some ? null : (m.geometry.getAttribute('normal') as THREE.BufferAttribute);
      const into = back.clone().multiply(m.matrixWorld);
      const from = into.clone().invert();
      const index: number[] = [];
      const p: number[] = [];
      const n: number[] = [];
      for (let i = 0; i < at.count; i++) {
        v.fromBufferAttribute(at, i).applyMatrix4(into);
        if (some && !some(v.x, v.y, v.z)) continue;
        index.push(i);
        p.push(v.x, v.y, v.z);
        if (normal) {
          v.fromBufferAttribute(normal, i).applyMatrix3(turn);
          n.push(v.x, v.y, v.z);
        }
      }
      if (!index.length) return;
      const points = new Points(lay, Float32Array.from(p), normal ? Float32Array.from(n) : null);
      const P = new Float32Array(p.length);
      const N = normal ? new Float32Array(p.length) : null;
      const dim = normal ? this.shade(m, kept.group) : null;
      out.push((a, b, c) => {
        points.write(a, b, c, P, N, dim?.array as Float32Array);
        if (dim) dim.needsUpdate = true;
        index.forEach((i, k) => {
          v.fromArray(P, k * 3).applyMatrix4(from);
          at.setXYZ(i, v.x, v.y, v.z);
          if (N) {
            v.fromArray(N, k * 3).applyMatrix3(away);
            normal!.setXYZ(i, v.x, v.y, v.z);
          }
        });
        for (const q of [at, normal])
          if (q) {
            q.clearUpdateRanges();
            q.addUpdateRange(index[0] * 3, (index[index.length - 1] - index[0] + 1) * 3);
            q.needsUpdate = true;
          }
        moved(m);
      });
      return p;
    };
    for (const m of cover) {
      const p = learn(m, null)!;
      for (let i = 0; i < p.length; i += 3)
        for (const a of [-0.02, 0, 0.02])
          for (const b of [-0.02, 0, 0.02])
            for (const c of [-0.02, 0, 0.02]) near.add(key(p[i] + a, p[i + 1] + b, p[i + 2] + c));
    }
    for (const m of kept.shades)
      learn(m, (x, y, z) => Math.abs(x) < 1.1 && Math.abs(z) < 1.4 && near.has(key(x, y, z))); // the shadows are shapes of their own
    this.uncover(kept.group);
  }

  /** The baked light of the sheet is black where the cover lies. So the part that shows gets a sheet that takes its light from the room. */
  private uncover(group: THREE.Group) {
    const { lay, world } = this;
    const p: number[] = [];
    const uv: number[] = [];
    const index: number[] = [];
    const M = 22;
    const line: number[][] = [];
    const hi = 0.5545;
    const R = 0.047;
    const X = 0.7625;
    const end = lay.from - 0.03 * lay.side;
    const v0 = lay.hem - lay.far - 0.12;
    const v1 = lay.hem + 0.035;
    line.push([X, 0.33]);
    for (let k = 0; k <= 6; k++) {
      const a = ((k / 6) * Math.PI) / 2;
      line.push([X - R + R * Math.cos(a), hi - R + R * Math.sin(a)]);
    }
    for (let k = 1; k <= 12; k++) line.push([X - R + ((Math.abs(end) - X + R) * k) / 12, hi]);
    let s = 0;
    line.forEach(([u, y], i) => {
      if (i) s += Math.hypot(u - line[i - 1][0], y - line[i - 1][1]);
      for (let j = 0; j <= M; j++) {
        const v = v0 + ((v1 - v0) * j) / M;
        const flat = y > hi - 0.002 ? 1 : 0;
        const w =
          flat *
          (0.0035 * soft(0.5 + noise(u * 9, v * 6, lay.seed + 6)) +
            0.004 * fold((v + u * 0.7 + 0.03 * noise(u * 5, v * 5, 2)) / 0.11) * soft((v1 - v) / 0.06));
        const under = soft((lay.hem - ruffled(lay, u * lay.side, lay.hem)[0] - 0.02 - v) / 0.05);
        p.push((u - 0.014 * under * (1 - flat)) * lay.side, y + w - 0.025 * under * flat, -v);
        uv.push(s / 0.5, v / 0.5);
      }
    });
    const row = M + 1;
    for (let i = 0; i + 1 < line.length; i++)
      for (let j = 0; j < M; j++) {
        const a = i * row + j;
        const b = a + 1;
        const c = a + row;
        const d = c + 1;
        index.push(...(lay.side < 0 ? [a, c, b, b, c, d] : [a, b, c, b, d, c]));
      }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3));
    g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
    g.setIndex(index);
    g.applyMatrix4(this.frame);
    g.computeVertexNormals();
    const m = (this.bare = new THREE.Mesh(g, new THREE.MeshBasicNodeMaterial({ visible: false })));
    const at = this.spot(0.55 * lay.side, lay.hem - 0.1, 0.12);
    m.name = 'sheet';
    m.castShadow = m.visible = false;
    m.receiveShadow = true;
    m.userData.lively = true;
    this.light = new Around(world.rooms.get(lay.zone)!);
    void world.carry.lit(m, lay.sheet!, at, this.light).then(() => {
      m.updateMatrixWorld(true);
      group.add(m);
      world.view.include(lay.zone, m);
      reshape();
    });
    const dim = this.shade(m, group);
    const row0 = M + 1;
    this.dusk = this.veils.pop()!;
    for (let i = 0; i < dim.count; i++) {
      const j = i % row0;
      dim.setX(i, 0.26 + 0.2 * soft((v0 + ((v1 - v0) * j) / M - lay.hem + 0.06) / 0.08));
    } // as dark as the baked sheet beside it
  }
  /** The light on the sheet, which may have changed. */
  lit() {
    if (this.bare?.visible)
      this.light!.follow(
        this.world.rooms.get(this.lay.zone)!,
        this.spot(0.55 * this.lay.side, this.lay.hem - 0.1, 0.12),
      );
  }

  /** level: how ruffled. pulled: how far the cover is up again, and stroked: how far down it is smooth again. */
  show(level: number, pulled = 0, stroked = 0) {
    if (!this.parts) {
      if (level < 0.004) return;
      this.learn();
      if (!this.parts) return;
    }
    const pushed = soft((level - 0.3) / 0.6) * (1 - pulled);
    for (const f of this.parts as NonNullable<Cover['parts']>) f(pushed, soft(level * 1.1), stroked);
    const on = level > 0.02 && stroked < 1.45;
    if (this.veils.some(v => v.visible !== on)) {
      for (const v of this.veils) v.visible = on;
      reshape();
    }
    if (this.bare && this.bare.visible !== pushed > 0.01) {
      this.bare.visible = this.dusk!.visible = pushed > 0.01;
      reshape();
    }
    this.world.carry.stirs();
  }

  /** One hand takes the hem, pulls it up to the pillows, and strokes the cover flat down to the foot. */
  *make(done: () => void): Steps {
    const { world, lay } = this;
    const hands = world.doing;
    const from = this.level;
    const away = this.spot(lay.side * 0.62, lay.hem - 0.03 - lay.far * soft((from - 0.3) / 0.6), 0.03);
    const here = hands.eye.applyMatrix4(this.back);
    const side = Math.sign(here.x) || 1;
    const u = side === lay.side ? side * 0.6 : side * 0.5;
    const start = side === lay.side ? away : this.spot(u, lay.hem - 0.04, 0.03);
    const flat = new THREE.Quaternion();
    const to = new THREE.Vector3();
    const hold = (p: THREE.Vector3, how: string, k = 1) => {
      const { eye } = hands;
      const way = p.clone().sub(eye);
      const far = way.length();
      flat.setFromAxisAngle(new THREE.Vector3(0, 1, 0), Math.atan2(-way.x, -way.z));
      hands.hold(eye.addScaledVector(way, Math.min(1, REACH / far)).lerp(hands.below, 1 - k), flat, 1, how);
    };
    hands.carry.come(hands.below, hands.level);
    yield* hands.over(0.4, k => hold(start, 'open', smooth(k)));
    world.sounds.play('drape', start, 1.25, 0.8);
    const up = this.spot(u, lay.hem + 0.02, 0.05);
    yield* hands.over(0.75, k => {
      const e = smooth(k);
      hold(
        to.lerpVectors(start, up, e).addScaledVector(new THREE.Vector3(0, 1, 0), 0.07 * Math.sin(k * Math.PI)),
        'open',
      );
      this.show(from, e, 0);
    });
    const foot = this.spot(u * 0.75, -0.55, 0.03);
    const over = this.spot(u * 0.4, lay.hem - 0.1, 0.03);
    world.sounds.play('drape', up, 0.95, 0.6);
    yield* hands.over(1.05, k => {
      const e = smooth(k);
      hold(k < 0.2 ? to.lerpVectors(up, over, k / 0.2) : to.lerpVectors(over, foot, (k - 0.2) / 0.8), 'open');
      this.show(from, 1, e * 1.5);
    });
    this.level = 0;
    this.show(0);
    done();
    yield* hands.over(0.35, k => hold(foot, 'open', 1 - smooth(k)));
    hands.carry.pose = null;
  }
}

export class Beds implements Work {
  private covers: Cover[];
  private lay = '';
  private asking = false;
  private since = 0;
  constructor(
    private world: World,
    chores: Chores,
  ) {
    this.covers = LAYS.map((l, i) => new Cover(world, chores, i, l));
    world.offers.push((o, at) => this.offer(o, at));
  }

  /** Lying down stays possible: then it is the second thing to do. */
  private offer(o: THREE.Object3D | null, at: THREE.Vector3): Usable | null {
    const { world } = this;
    if (this.asking || !o || world.carry.busy || world.carry.held || world.seated()) return null;
    const c = this.covers.find(c => c.level > LEFT && c.holds(at));
    if (!c || BEDS.some((b, i) => i === c.i && [0, 1].some(k => world.taken(`${b}#${k}`)))) return null;
    this.asking = true;
    const other = world.usable(o, at);
    this.asking = false;
    if (other && (other.take || !/bed$/.test(other.label()))) return null; // a plush or a pillow on it comes first
    const make = () => {
      c.busy = true;
      world.doing.run(
        c.make(() => {
          c.busy = false;
          c.task.done(c.i);
        }),
        at.clone(),
        () => {
          c.busy = false;
          c.show(c.level);
        },
      );
    };
    return {
      reach: FAR,
      label: () => `Make the ${c.lay.say}`,
      use: make,
      also: () => other && { label: other.label(), use: other.use },
    };
  }
  tick(dt: number) {
    const { world } = this;
    const seat = world.perch();
    const now = seat?.lying ? (seat.id ?? '') : '';
    if (this.lay && this.lay !== now) {
      const i = BEDS.findIndex(b => this.lay.startsWith(`${b}#`));
      if (i >= 0) this.covers[i].task.soil(i);
    }
    this.lay = now;
    this.since += dt;
    const look = this.since > EVERY;
    if (look) {
      this.since = 0;
      this.covers[0].task.settle();
    }
    for (const c of this.covers) {
      if (look) c.lit();
      if (c.busy) continue;
      const goal = c.task.much(c.i);
      if (Math.abs(goal - c.level) < 0.004) continue;
      const step = Math.min(Math.abs(goal - c.level), dt / SETTLE);
      c.level += Math.sign(goal - c.level) * step;
      c.show(c.level);
    }
  }
}
