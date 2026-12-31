// Fruit to eat: apples and oranges from the bowl in the nook and from the fridge, bananas from the dining table. While a piece lies where it belongs, it stays a part of the bowl it was built with.
// Once somebody takes it, its triangles there are left out and it becomes a thing in the hand. Bites, peel, and segments are shapes made here. What was eaten is there again with the rest of the house, see left.ts.
import * as THREE from 'three/webgpu';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { PEELED, SPENT, type Thing } from '../engine/carry';
import { reshape } from '../engine/flat';
import { smooth } from '../engine/hands';
import { moved } from '../engine/still';
import type { Usable, World } from '../engine/world';
import { at, carried, turned } from '../yard/shapes';
import type { Work } from './index';

type Sort = 'apple' | 'orange' | 'banana';
/** What a piece looks like, by material. */
type Look = Map<string, THREE.BufferGeometry>;
/** Triangles of one piece in a joined shape: where in the index they are, and what stood there. */
interface Cut {
  mesh: THREE.Mesh;
  at: number[];
  was: number[];
  runs: [number, number][];
}
interface Piece {
  sort: Sort;
  mid: THREE.Vector3;
  points: THREE.Vector3[];
  low: number;
  cuts: Cut[];
  whole: Look;
  thing: Thing;
  object: THREE.Object3D;
  out: boolean;
  seen: string;
}

const BOWLS: [object: string, room: string, name: string][] = [
  ['nook-fruit/fruit', 'nook', 'nook'],
  ['dining-tray/bananas', 'dining', 'tray'],
  ['fridge-fruit/fruit', 'kitchen', 'fridge'],
];
const SKIN = { apple: 'apple-skin-gala', banana: 'banana-skin' };
const FLESH = { apple: 'fruit-flesh-apple', orange: 'fruit-flesh-orange', banana: 'fruit-flesh-banana' };
const STEM = 'bark-twig-gray';
const BITES = 5;
const LONG = 0.178;
const CUT = 0.42;
const HOLD = 0.036; // a banana: its length, how far up the peel stays on, and where the hand is

const shape = (p: number[], uv: number[], index: number[], smoothed = true) => {
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  g.setIndex(index);
  if (smoothed) g.computeVertexNormals();
  return g;
};

// ------------------------------------------------ an apple

const APPLE = [
  [0, 0.0075],
  [0.007, 0.004],
  [0.014, 0.0006],
  [0.021, 0.0022],
  [0.03, 0.012],
  [0.0365, 0.027],
  [0.038, 0.04],
  [0.0355, 0.053],
  [0.029, 0.064],
  [0.02, 0.0695],
  [0.012, 0.0685],
  [0.0055, 0.063],
  [0, 0.0585],
];
const MID = 0.036;
const HIGH = 0.0695; // half its outline, as in assets/kit/groceries.py
/** How far the outline is from the middle, going out at this angle from straight down. */
function reach(a: number) {
  const s = Math.sin(a);
  const c = -Math.cos(a);
  for (let i = 1; i < APPLE.length; i++) {
    const [x0, y0] = APPLE[i - 1];
    const [x1, y1] = APPLE[i];
    const u0 = y0 - MID;
    const u1 = y1 - MID;
    const f0 = x0 * c - u0 * s;
    const f1 = x1 * c - u1 * s;
    if (f0 * f1 > 0 || f0 === f1) continue;
    const k = f0 / (f0 - f1);
    const x = x0 + (x1 - x0) * k;
    const u = u0 + (u1 - u0) * k;
    const r = x * s + u * c;
    if (r > 0) return r;
  }
  return 0.02;
}
/** Where teeth went in: around the apple, up, and how deep. Every bite is a few round marks beside each other. */
const TEETH = [
  [0, 0.015, 1],
  [-1.0, 0.012, 0.95],
  [1.05, 0.008, 1],
  [-2.2, 0.01, 1.05],
];
/** The apple after so many bites. What is left in the end is little more than the core. */
function apple(bites: number): Look {
  const N = 84;
  const M = 144;
  const marks: THREE.Vector4[] = [];
  for (const [way, up, deep] of TEETH.slice(0, bites))
    for (const s of [-1, 0, 1])
      for (const v of [-1, 1]) {
        const a = way + s * 0.36;
        const R = 0.0465 - (deep - 1) * 0.02 - (s ? 0 : 0.003);
        marks.push(new THREE.Vector4(Math.sin(a) * R, up + v * 0.0095, Math.cos(a) * R, 0.0185));
      }
  const p: number[] = [];
  const uv: number[] = [];
  const deep: boolean[] = [];
  const d = new THREE.Vector3();
  for (let i = 0; i <= N; i++) {
    const a = (Math.PI * i) / N;
    const s = Math.sin(a);
    const c = -Math.cos(a);
    const full = reach(a);
    let core = 0;
    while (core < full && core * s < 0.0095 + 11 * (core * c) ** 2) core += 0.0004;
    for (let j = 0; j <= M; j++) {
      const w = (Math.PI * 2 * j) / M;
      const wave = 1 + 0.012 * Math.cos(5 * w) * (1 - i / N);
      d.set(Math.sin(w) * s, c, Math.cos(w) * s);
      let r = full * wave;
      let to = r;
      for (const q of marks) {
        const b = d.x * q.x + d.y * q.y + d.z * q.z;
        const k = b * b - (q.x * q.x + q.y * q.y + q.z * q.z) + q.w * q.w;
        if (k > 0 && b > 0) to = Math.min(to, Math.max(core, b - Math.sqrt(k)));
      }
      deep.push(to < r - 2e-4);
      r = to;
      p.push(d.x * r, MID + d.y * r, d.z * r);
      const x = r * s;
      const y = MID + d.y * r;
      uv.push(
        j / M,
        x > 0.021 || y < HIGH / 2 ? THREE.MathUtils.clamp(y / HIGH, 0.005, 0.995) : 1 - (0.02 * (0.021 - x)) / 0.021,
      );
    }
  }
  const skin: number[] = [];
  const flesh: number[] = [];
  for (let i = 0; i < N; i++)
    for (let j = 0; j < M; j++) {
      const a = i * (M + 1) + j;
      const b = a + M + 1;
      for (const t of [
        [a, a + 1, b],
        [a + 1, b + 1, b],
      ])
        (t.some(q => deep[q]) ? flesh : skin).push(...t);
    }
  const inside = p.flatMap((_, i) => (i % 3 ? [] : [(p[i] + p[i + 2] * 0.6) / 0.05, p[i + 1] / 0.05]));
  const out: Look = new Map([
    [SKIN.apple, shape(p, uv, skin)],
    [
      STEM,
      turned(
        [
          [0.0014, 0],
          [0.0011, 0.01],
          [0.0016, 0.019],
          [0, 0.0195],
        ],
        8,
      ).applyMatrix4(at(0, 0.058, 0, 0.16, 0.6)),
    ],
  ]);
  if (flesh.length) out.set(FLESH.apple, shape(p, inside, flesh));
  return out;
}

// ------------------------------------------------ an orange without its peel

/** So many pairs of segments are eaten. */
function segments(eaten: number): Look {
  const all: THREE.BufferGeometry[] = [];
  const A = (Math.PI * 2) / 10;
  const N = 18;
  const M = 8;
  const R = 0.0335;
  for (let k = eaten; k < 10 - eaten; k++) {
    const mid = (k + 0.5) * A;
    const ox = Math.sin(mid) * 0.0006;
    const oz = Math.cos(mid) * 0.0006;
    const p: number[] = [];
    const uv: number[] = [];
    const index: number[] = [];
    const put = (r: number, lat: number, w: number, u: number) => {
      p.push(
        ox + Math.sin(mid + w) * Math.sin(lat) * r,
        R * 0.95 - Math.cos(lat) * r * 0.95,
        oz + Math.cos(mid + w) * Math.sin(lat) * r,
      );
      uv.push(u, lat / Math.PI);
      return p.length / 3 - 1;
    };
    for (let i = 0; i <= N; i++)
      for (let j = 0; j <= M; j++) {
        const s = (j / M) * 2 - 1;
        put(R * (1 - 0.055 * Math.abs(s) ** 3), (Math.PI * i) / N, s * A * 0.485, 0.5 + s * 0.42);
      }
    for (let i = 0; i < N; i++)
      for (let j = 0; j < M; j++) {
        const a = i * (M + 1) + j;
        const b = a + M + 1;
        index.push(a, a + 1, b, a + 1, b + 1, b);
      }
    for (const s of [-1, 1]) {
      const from = p.length / 3;
      for (let i = 0; i <= N; i++)
        for (const q of [0, 1]) put(q ? R * 0.945 : 0.0025, (Math.PI * i) / N, s * A * 0.485, q ? 0.9 : 0.4);
      for (let i = 0; i < N; i++) {
        const a = from + i * 2;
        const t = [
          [a, a + 1, a + 2],
          [a + 1, a + 3, a + 2],
        ];
        for (const [x, y, z] of t) index.push(...(s > 0 ? [x, z, y] : [x, y, z]));
      }
    }
    all.push(shape(p, uv, index));
  }
  return new Map([[FLESH.orange, mergeGeometries(all)!]]);
}

// ------------------------------------------------ a banana, upright, with its stalk at the top

const WIDE = [
  [0, 0.003],
  [0.015, 0.0042],
  [0.045, 0.005],
  [0.09, 0.0085],
  [0.18, 0.0136],
  [0.32, 0.017],
  [0.5, 0.0176],
  [0.68, 0.0158],
  [0.8, 0.011],
  [0.88, 0.0062],
  [0.95, 0.005],
  [1, 0.0052],
];
const thick = (t: number) => {
  const i = Math.max(
    1,
    WIDE.findIndex(q => q[0] >= t),
  );
  const [a, r] = WIDE[i - 1];
  const [b, s] = WIDE[i];
  const k = THREE.MathUtils.clamp((t - a) / (b - a), 0, 1);
  return r + (s - r) * k * k * (3 - 2 * k);
};
/** The middle of it at a height from 0 to 1: it bends toward whoever eats it. */
const bend = (t: number) => new THREE.Vector3(0, t * LONG * 0.97, 0.03 * (2 * t - 1) ** 2 - 0.03);
const along = (t: number) =>
  bend(Math.min(1, t + 0.01))
    .sub(bend(Math.max(0, t - 0.01)))
    .normalize();
/** Rings around the middle from one height to another. */
function tube(
  from: number,
  to: number,
  wide: (t: number, a: number) => number,
  uvOf: (t: number, k: number) => [number, number],
  end?: 'round' | 'bitten',
) {
  const N = Math.max(4, Math.round((to - from) * 40));
  const M = 20;
  const p: number[] = [];
  const uv: number[] = [];
  const index: number[] = [];
  const ring = (t: number, by: number, up = 0) => {
    const c = bend(t);
    const d = along(t);
    const x = new THREE.Vector3(1, 0, 0);
    const z = x.clone().cross(d);
    for (let j = 0; j <= M; j++) {
      const a = (Math.PI * 2 * j) / M;
      const r = wide(t, a) * by;
      const q = c
        .clone()
        .addScaledVector(d, up + (end === 'bitten' && by < 1 ? 0.0016 * Math.sin(3 * a + 1) * by : 0))
        .addScaledVector(x, Math.sin(a) * r)
        .addScaledVector(z, Math.cos(a) * r);
      p.push(q.x, q.y, q.z);
      uv.push(...uvOf(t, j / M));
    }
  };
  for (let i = 0; i <= N; i++) ring(from + ((to - from) * i) / N, 1);
  let rows = N;
  if (end)
    for (const [by, up] of end === 'round'
      ? [
          [0.8, 0.003],
          [0.5, 0.005],
          [0.2, 0.006],
          [0.01, 0.0061],
        ]
      : [
          [0.93, 0.0004],
          [0.7, -0.0022],
          [0.4, -0.0036],
          [0.01, -0.0038],
        ]) {
      ring(to, by, up);
      rows++;
    }
  for (let i = 0; i < rows; i++)
    for (let j = 0; j < M; j++) {
      const a = i * (M + 1) + j;
      const b = a + M + 1;
      index.push(a, a + 1, b, a + 1, b + 1, b);
    }
  return shape(p, uv, index);
}
const ridge = (t: number, a: number) => thick(t) * (1 + 0.045 * Math.cos(5 * a));
const skinUv = (t: number, k: number): [number, number] => [0.996 - 0.992 * t, (0.06 + 0.88 * k) / 4];
/** How high the fruit still is after so many bites, from 0 to 1. */
const tall = (eaten: number) => 0.93 - (eaten * (0.93 - CUT - 0.06)) / (BITES - 1);
/** The peel in four strips that hang down, and the fruit in the middle. */
function peeled(eaten: number): Look {
  const skins = [tube(0, CUT, ridge, skinUv)];
  const pale: THREE.BufferGeometry[] = [];
  const fruit = (t: number) =>
    Math.max(0.0022, thick(Math.min(t, 0.86)) * (t > 0.82 ? 1 - 0.55 * ((t - 0.82) / 0.11) ** 2 : 1) - 0.0022);
  for (let s = 0; s < 4; s++) {
    const way = (s * Math.PI) / 2 + 0.5;
    const c = bend(CUT);
    const out = new THREE.Vector3(Math.sin(way), 0, Math.cos(way));
    const side = new THREE.Vector3(out.z, 0, -out.x);
    const r0 = ridge(CUT, 0);
    const long = LONG * (0.44 + 0.05 * Math.sin(s * 2.3));
    const R = 0.014 + (0.004 * ((s * 7) % 3)) / 2;
    const N = 18;
    const M = 6;
    const over = 2.55 + 0.2 * Math.sin(s * 1.7);
    for (const inner of [false, true]) {
      const p: number[] = [];
      const uv: number[] = [];
      const index: number[] = [];
      for (let i = 0; i <= N; i++) {
        const l = (long * i) / N;
        const a = Math.min(l / R, over);
        const rest = Math.max(0, l - R * over);
        const x = R * (1 - Math.cos(a)) + Math.sin(a) * rest;
        const y = R * Math.sin(a) + Math.cos(a) * rest;
        const w = 0.785 * (1 - (i / N) ** 2.2 * 0.8);
        const flat = 1 - 0.55 * smooth(Math.min(1, l / 0.05));
        const nx = -Math.cos(a);
        const ny = Math.sin(a);
        for (let j = 0; j <= M; j++) {
          const q = ((j / M) * 2 - 1) * w;
          const dx = Math.sin(q) * r0;
          const dz = (Math.cos(q) * r0 - r0) * flat;
          const thin = inner ? 0.0017 * (1 - 0.6 * ((2 * j) / M - 1) ** 2) : 0;
          const v = c
            .clone()
            .addScaledVector(out, r0 + x + dz * -nx + nx * thin)
            .addScaledVector(side, dx)
            .add(new THREE.Vector3(0, y + dz * -ny + ny * thin, 0));
          p.push(v.x, v.y, v.z);
          if (inner) uv.push(l / 0.08, dx / 0.08);
          else uv.push(...skinUv(CUT + l / LONG, (s + j / M) / 4));
        }
      }
      for (let i = 0; i < N; i++)
        for (let j = 0; j < M; j++) {
          const a = i * (M + 1) + j;
          const b = a + M + 1;
          index.push(...(inner ? [a, b, a + 1, a + 1, b, b + 1] : [a, a + 1, b, a + 1, b + 1, b]));
        }
      (inner ? pale : skins).push(shape(p, uv, index));
    }
  }
  pale.push(
    tube(
      CUT - 0.03,
      tall(eaten),
      t => fruit(t),
      (t, k) => [(t * LONG) / 0.08, k * 1.2],
      eaten ? 'bitten' : 'round',
    ),
  );
  return new Map([
    [SKIN.banana, mergeGeometries(skins)!],
    [FLESH.banana, mergeGeometries(pale)!],
  ]);
}
const closed = (): Look => new Map([[SKIN.banana, mergeGeometries([tube(0, 1, ridge, skinUv, 'round')])!]]);

const made = new Map<string, Look>();
const look = (name: string, make: () => Look) => {
  let l = made.get(name);
  if (!l) made.set(name, (l = make()));
  return l;
};

// ------------------------------------------------ the pieces in their bowls

interface Span {
  mesh: THREE.Mesh;
  from: number;
  to: number;
}
/** Where the triangles of an item are: in meshes of its own, or side by side in the joined shapes of its room, see small.ts. */
function spans(world: World, name: string, room: string): Span[] {
  const own: Span[] = [];
  world.objects.get(name)?.traverse(o => {
    const m = o as THREE.Mesh;
    if (m.isMesh && m.geometry.index) own.push({ mesh: m, from: 0, to: m.geometry.index.count });
  });
  if (own.length) return own;
  const item = name.split('/')[0];
  for (const mesh of world.kept.get(room)?.meshes ?? []) {
    const { parent } = mesh;
    const mine = mesh.userData.cuts;
    const cuts = (mine ?? parent?.userData.cuts) as [string, ...number[][]] | undefined;
    if (!cuts || !mesh.geometry.index) continue;
    const counts = cuts[
      mine ? 1 : 1 + parent!.children.filter(c => (c as THREE.Mesh).isMesh).indexOf(mesh)
    ] as number[];
    let at = 0;
    cuts[0].split(' ').forEach((n, i) => {
      const many = (counts[i] ?? 0) * 3;
      if (n === item && many) own.push({ mesh, from: at, to: at + many });
      at += many;
    });
  }
  return own;
}
/** What hangs together in the shapes of a bowl. */
function parts(spans: Span[]) {
  const all: { box: THREE.Box3; tris: Map<THREE.Mesh, number[]>; points: THREE.Vector3[] }[] = [];
  const v = new THREE.Vector3();
  for (const { mesh, from, to } of spans) {
    const index = mesh.geometry.index!;
    mesh.updateWorldMatrix(true, false);
    const pos = mesh.geometry.getAttribute('position');
    const names = new Map<string, number>();
    const up: number[] = [];
    const id: number[] = [];
    const at3: THREE.Vector3[] = [];
    const top = (i: number) => {
      while (up[i] !== i) i = up[i] = up[up[i]];
      return i;
    };
    for (let i = 0; i < pos.count; i++) {
      v.fromBufferAttribute(pos as THREE.BufferAttribute, i).applyMatrix4(mesh.matrixWorld);
      const key = `${Math.round(v.x * 1e4)},${Math.round(v.y * 1e4)},${Math.round(v.z * 1e4)}`;
      let k = names.get(key);
      if (k === undefined) {
        names.set(key, (k = up.length));
        up.push(k);
        at3.push(v.clone());
      }
      id.push(k);
    }
    for (let i = from; i < to; i += 3) {
      const a = top(id[index.getX(i)]);
      up[top(id[index.getX(i + 1)])] = a;
      up[top(id[index.getX(i + 2)])] = top(a);
    }
    const mine = new Map<number, (typeof all)[number]>();
    for (let i = from; i < to; i += 3) {
      const r = top(id[index.getX(i)]);
      let q = mine.get(r);
      if (!q) {
        mine.set(r, (q = { box: new THREE.Box3(), tris: new Map([[mesh, []]]), points: [] }));
        all.push(q);
      }
      q.tris.get(mesh)!.push(i);
    }
    at3.forEach((p, i) => {
      const q = mine.get(top(i));
      if (q) {
        q.box.expandByPoint(p);
        q.points.push(p);
      }
    });
  }
  return all;
}

export class Fruit implements Work {
  private pieces: Piece[] = [];
  constructor(private world: World) {
    for (const [name, room, short] of BOWLS) this.learn(name, room, short);
    const { carry } = world;
    const was = carry.absent;
    const mine = new Map(this.pieces.map(p => [p.thing, p]));
    carry.absent = t => {
      const p = mine.get(t);
      return was(t) || (!!p && (t.state === SPENT || (!t.state && !t.used) || !shown(p.object)));
    };
    world.offers.push((_, p) => this.offer(p));
    this.tick();
    carry.shut();
  }
  private learn(name: string, room: string, short: string) {
    const { world } = this;
    const of = spans(world, name, room);
    if (!of.length) return;
    const object = of[0].mesh;
    const all = parts(of);
    const size = new THREE.Vector3();
    const found: { sort: Sort; own: typeof all }[] = [];
    for (const q of all) {
      const dims = q.box
        .getSize(size)
        .toArray()
        .sort((a, b) => a - b);
      if (dims[2] < 0.05) continue;
      if (short === 'tray') {
        if (dims[2] > 0.1) found.push({ sort: 'banana', own: [q] });
        continue;
      }
      if (dims[1] < dims[2] * 0.82 || dims[2] > 0.1) continue; // lemons
      const mid = q.box.getCenter(new THREE.Vector3());
      const small = all.filter(
        o =>
          o !== q &&
          o.box.getSize(new THREE.Vector3()).length() < 0.04 &&
          o.box.getCenter(new THREE.Vector3()).distanceTo(mid) < 0.054,
      );
      found.push({
        sort:
          [...q.tris.keys()].some(m => (m.material as THREE.Material).userData.id === SKIN.apple) ||
          small.some(o => o.box.getSize(new THREE.Vector3()).length() > 0.012)
            ? 'apple'
            : 'orange',
        own: [q, ...small],
      });
    }
    const key = (q: (typeof found)[number]) => {
      const c = q.own[0].box.getCenter(new THREE.Vector3());
      return Math.round(c.x * 500) * 1e6 + Math.round(c.z * 500) * 1e3 + Math.round(c.y * 500);
    };
    found.sort((a, b) => key(a) - key(b));
    found.forEach(({ sort, own }, i) => {
      const { box, points } = own[0];
      const mid = box.getCenter(new THREE.Vector3());
      const base = new THREE.Vector3(mid.x, box.min.y, mid.z);
      const whole: Look = sort === 'banana' ? look('banana', closed) : new Map();
      const cuts: Cut[] = [];
      for (const q of own)
        for (const [mesh, tris] of q.tris) {
          const { index } = mesh.geometry;
          const list = tris.flatMap(i => [i, i + 1, i + 2]);
          const corners = list.map(i => index!.getX(i));
          const many = [...new Set(corners)].sort((a, b) => a - b);
          const runs: [number, number][] = [];
          for (const k of many) {
            const last = runs[runs.length - 1];
            if (last && last[1] === k) last[1]++;
            else runs.push([k, k + 1]);
          }
          cuts.push({ mesh, at: list, was: corners, runs });
          if (sort === 'banana') continue;
          const id = (mesh.material as THREE.Material).userData.id ?? mesh.userData.material;
          const one = lifted(mesh, corners, base);
          const had = whole.get(id);
          whole.set(id, had ? mergeGeometries([had, one])! : one);
        }
      const looks =
        sort === 'banana'
          ? [look('banana', closed), look('peeled-0', () => peeled(0))]
          : sort === 'apple'
            ? [whole, look('apple-1', () => apple(1))]
            : [whole, look('orange-0', () => segments(0))];
      const ids = [...new Set(looks.flatMap(l => [...l.keys()]))];
      const body = new THREE.Group();
      body.name = 'fruit';
      for (const id of ids) {
        const m = new THREE.Mesh(whole.get(id) ?? looks[1].get(id)!, new THREE.MeshBasicMaterial({ name: id }));
        m.userData.lively = true;
        m.userData.material = id;
        m.castShadow = m.receiveShadow = true;
        body.add(m);
      }
      const thing = carried(
        world,
        {
          item: `fruit-${short}-${i + 1}`,
          kind: sort === 'banana' ? 'banana' : 'apple',
          say: sort,
          room,
          at: [base.x, -base.z, base.y],
          turn: 0,
          height: sort === 'banana' ? LONG : box.max.y - box.min.y,
          grip: [0, 0, sort === 'banana' ? HOLD : 0],
        },
        [body],
        t => !!t,
      );
      thing.kind.lift = thing.kind.lift.clone();
      if (sort !== 'apple')
        world.carry.works.set(thing.cfg.item, () =>
          thing.state === PEELED || world.carry.busy ? null : { label: 'Peel it', use: () => this.peel(thing) },
        );
      this.pieces.push({ sort, mid, points, low: box.min.y, cuts, whole, thing, object, out: false, seen: '' });
    });
  }
  private peel(t: Thing) {
    const { carry, sounds, doing } = this.world;
    const p = doing.eye;
    t.state = PEELED;
    carry.look(t);
    carry.laid(t);
    sounds.play('chalk', p, 0.7, 0.6);
    setTimeout(() => sounds.play('chalk', p, 0.85, 0.5), 260);
  }

  /** Whether it lies in its bowl as it did in the beginning. */
  private there(p: Piece) {
    return this.world.carry.athome(p.thing) && !p.thing.state && !p.thing.used;
  }
  /** What lies on top comes first, or it would float. */
  private offer(at3: THREE.Vector3): Usable | null {
    const { carry } = this.world;
    if (carry.held || carry.busy) return null;
    const free = this.pieces.filter(p => this.there(p) && shown(p.object));
    let best: Piece | null = null;
    let far = 0.014;
    for (const p of free) {
      if (p.mid.distanceTo(at3) > 0.13) continue;
      for (const q of p.points) {
        const d = q.distanceTo(at3);
        if (d < far) {
          far = d;
          best = p;
        }
      }
    }
    if (!best) return null;
    for (
      let on: Piece | undefined = best;
      on;
      on = free.find(
        q =>
          q !== best &&
          q.mid.y > best!.mid.y + 0.018 &&
          Math.hypot(q.mid.x - best!.mid.x, q.mid.z - best!.mid.z) < (q.sort === 'banana' ? 0.045 : 0.062),
      )
    )
      best = on;
    const p = best;
    return { label: () => `Take ${/^[aeio]/.test(p.sort) ? 'an' : 'a'} ${p.sort}`, use: () => carry.take(p.thing) };
  }

  /** The shape for what is left of it. */
  private dress(p: Piece) {
    const { thing: t, sort } = p;
    const { state, used } = t;
    const key = `${state} ${used}`;
    if (key === p.seen) return;
    p.seen = key;
    const n = Math.min(used, BITES - 1);
    const l =
      sort === 'apple'
        ? n
          ? look(`apple-${n}`, () => apple(n))
          : p.whole
        : state !== PEELED
          ? p.whole
          : sort === 'orange'
            ? look(`orange-${n}`, () => segments(n))
            : look(`peeled-${n}`, () => peeled(n));
    for (const m of t.meshes) {
      const g = l.get(m.userData.material);
      m.visible = !!g;
      if (g) m.geometry = g;
    }
    if (sort === 'banana') {
      const high = state === PEELED ? bend(tall(n)).y : LONG * 0.97;
      t.kind.lift.y = -0.05 - (high - HOLD) * 0.75;
      t.kind.lift.z = -0.12 - (high - HOLD) * 0.5;
      t.grasp.foot.high = high;
    }
    reshape();
    this.world.carry.shut();
  }
  tick() {
    let any = false;
    for (const p of this.pieces) {
      this.dress(p);
      const out = !this.there(p);
      if (out === p.out) continue;
      p.out = any = true;
      p.out = out;
      for (const { mesh, at, was, runs } of p.cuts) {
        const index = mesh.geometry.index!;
        at.forEach((i, k) => index.setX(i, out ? was[0] : was[k]));
        index.needsUpdate = true;
        moved(mesh);
        if (runs.length < 40) for (const [a, b] of runs) this.world.picker.hole(mesh, a, b, out);
      }
    }
    if (any) {
      this.world.carry.shut();
      this.world.sky.shadows.touch();
    }
  }
}
/** Whether something and all that holds it is there. */
const shown = (o: THREE.Object3D | null) => {
  for (; o; o = o.parent) if (!o.visible && !(o as THREE.Scene).isScene) return false;
  return true;
};
/** Some triangles of a mesh as a shape of their own, around a point of the house. */
function lifted(mesh: THREE.Mesh, corners: number[], base: THREE.Vector3) {
  const g = mesh.geometry;
  const p = g.getAttribute('position');
  const n = g.getAttribute('normal');
  const t = g.getAttribute('uv');
  const known = new Map<number, number>();
  const pos: number[] = [];
  const nor: number[] = [];
  const uv: number[] = [];
  const v = new THREE.Vector3();
  const turn = new THREE.Matrix3().getNormalMatrix(mesh.matrixWorld);
  const index = corners.map(i => {
    let k = known.get(i);
    if (k === undefined) {
      known.set(i, (k = known.size));
      v.fromBufferAttribute(p as THREE.BufferAttribute, i)
        .applyMatrix4(mesh.matrixWorld)
        .sub(base);
      pos.push(v.x, v.y, v.z);
      v.fromBufferAttribute(n as THREE.BufferAttribute, i)
        .applyMatrix3(turn)
        .normalize();
      nor.push(v.x, v.y, v.z);
      uv.push(t.getX(i), t.getY(i));
    }
    return k;
  });
  const out = shape(pos, uv, index, false);
  out.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3));
  return out;
}
