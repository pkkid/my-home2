// Grown plants in small files: pack.py writes them with tools/squeeze-plant.mjs, shapes.worker.ts reads them.
// The shapes of wood and twigs are packed like those of the house (meshcodec.ts). A plant also has thousands of twigs, each with a place, a turn, a share of the wind, and a look:
//   All twigs of a branch sway together, so what they share is stored once for the branch, and their places are counted from its middle.
//   Of the four numbers of a turn the largest follows from the others.
// The twigs of a kind keep their order: any first part of the list is an even thinning.
import { lists, pack, planes, unpack, type Surface } from './meshcodec.ts';

/** A list of numbers, size of them for each point or twig. */
export interface List {
  data: any;
  size: number;
}
type Lists = Record<string, List>;
interface Scale {
  least: number[];
  step: number[];
}
interface Kind {
  name: string;
  count: number;
  look: Scale;
}
interface Head {
  shapes: Record<string, number>;
  scales: Record<string, Scale>[];
  kinds: Kind[];
  step: number;
  flex: Scale;
  branches: boolean;
}

/** Numbers for each of these: turned into whole ones, from the smallest to the largest in so many steps. */
const scale = (a: List, steps: number): Scale => {
  const least = Array(a.size).fill(Infinity);
  const most = Array(a.size).fill(-Infinity);
  for (let i = 0; i < a.data.length; i++) {
    const c = i % a.size;
    least[c] = Math.min(least[c], a.data[i]);
    most[c] = Math.max(most[c], a.data[i]);
  }
  return {
    least: least.map(v => +v.toPrecision(7)),
    step: most.map((m, c) => +((m - least[c]) / steps || 1).toPrecision(7)),
  };
};
const whole = (a: List, s: Scale) =>
  Int32Array.from(a.data as ArrayLike<number>, (v, i) => Math.round((v - s.least[i % a.size]) / s.step[i % a.size]));
const TURN = 127;
const SHAPE = new Set(['position', 'normal', 'uv']);

/** list: all numbers of a plant by name, as pipeline/grow.py names them. encode: encodeIndexBuffer and decodeIndexBuffer from meshoptimizer. */
export function packPlant(
  list: Lists,
  names: string[],
  tall: boolean,
  encode: {
    pack: (index: Uint8Array, count: number, size: number) => Uint8Array;
    read: (to: Uint8Array, count: number, size: number, from: Uint8Array) => void;
  },
): Uint8Array {
  const head: Head = {
    shapes: {},
    scales: [],
    kinds: [],
    step: tall ? 0.005 : 0.001,
    flex: { least: [], step: [] },
    branches: true,
  };
  const surfaces: Surface[] = [];
  const known = new Map<string, number>();
  for (const k of Object.keys(list).filter(k => k.endsWith('.index'))) {
    const base = k.slice(0, -6);
    const wood = base.startsWith('wood');
    const parts = Object.keys(list).filter(
      q => q.startsWith(`${base}.`) && q !== k && !q.slice(base.length + 1).includes('.'),
    );
    const same = JSON.stringify([k, ...parts].map(q => Array.from(list[q].data as number[])));
    if (known.has(same)) {
      head.shapes[base] = known.get(same)!;
      continue;
    }
    known.set(same, (head.shapes[base] = surfaces.length));
    const scales: Record<string, Scale> = {};
    const s: Surface = {
      index: Uint32Array.from(list[k].data),
      points: list[`${base}.position`].data.length / 3,
      parts: {},
    };
    for (const q of parts) {
      const kind = q.slice(base.length + 1);
      const a = list[q];
      if (!SHAPE.has(kind)) {
        s.parts[kind] = { size: a.size, bits: 0, data: whole(a, (scales[kind] = scale(a, 255))) };
        continue;
      }
      const bits =
        kind === 'position' ? (wood ? (tall ? 9 : 11) : 12) : kind === 'normal' ? (wood ? 6 : 7) : wood ? 8 : 13;
      s.parts[NAMES[kind]] = {
        size: a.size,
        bits,
        data: Int32Array.from(a.data as number[], v => Math.round(v * 2 ** bits)),
      };
    }
    surfaces.push(s);
    head.scales.push(scales);
  }
  const all = new Uint32Array(surfaces.reduce((n, s) => n + s.index.length, 0));
  let at = 0;
  for (const s of surfaces) {
    all.set(s.index, at);
    at += s.index.length;
  }
  const index = encode.pack(new Uint8Array(all.buffer), all.length, 4);
  if (all.length) encode.read(new Uint8Array(all.buffer), all.length, 4, index);
  at = 0;
  for (const s of surfaces) s.index = all.subarray(at, (at += s.index.length));

  const total = names.reduce((n, b) => n + list[`${b}.offset`].data.length / 3, 0);
  const columns = Array.from({ length: 13 }, () => new Int32Array(total));
  const [branch, x, y, z, limb, side, large, ta, tb, tc, ...looks] = columns;
  const offsets = new Int32Array(total * 3);
  const flexes = new Int32Array(total * 4);
  looks.push(new Int32Array(total));
  const joined = new Float64Array(total * 4);
  at = 0;
  for (const b of names) {
    joined.set(list[`${b}.flex`].data, at);
    at += list[`${b}.flex`].data.length;
  }
  head.flex = total ? scale({ data: joined, size: 4 }, 255) : head.flex;
  flexes.set(whole({ data: joined, size: 4 }, head.flex));
  let i = 0;
  for (const b of names) {
    const o = list[`${b}.offset`].data;
    const t = list[`${b}.turn`].data;
    const look = list[`${b}.look`];
    const n = o.length / 3;
    const kind: Kind = { name: b, count: n, look: scale(look, 63) };
    const l = whole(look, kind.look);
    head.kinds.push(kind);
    if (look.size !== 4) throw new Error('a look has four numbers');
    for (let j = 0; j < n; j++, i++) {
      for (let c = 0; c < 3; c++) offsets[i * 3 + c] = Math.round(o[j * 3 + c] / head.step);
      for (let c = 0; c < 4; c++) looks[c][i] = l[j * 4 + c];
      let most = 0;
      for (let c = 1; c < 4; c++) if (Math.abs(t[j * 4 + c]) > Math.abs(t[j * 4 + most])) most = c;
      const len = Math.hypot(t[j * 4], t[j * 4 + 1], t[j * 4 + 2], t[j * 4 + 3]) || 1;
      const sign = t[j * 4 + most] < 0 ? -1 : 1;
      const rest = [0, 1, 2, 3].filter(c => c !== most).map(c => Math.round((t[j * 4 + c] / len) * sign * TURN));
      large[i] = most;
      [ta[i], tb[i], tc[i]] = rest;
    }
  }
  const of = new Map<number, number[]>();
  for (let j = 0; j < total; j++) {
    const k = flexes[j * 4 + 1] * 1024 + flexes[j * 4 + 3];
    const q = of.get(k);
    if (q) q.push(j);
    else of.set(k, [j]);
  }
  const table: number[][] = [[], [], [], [], [], [], []];
  head.branches = of.size < total / 4;
  const groups = head.branches ? [...of.values()].sort((a, b) => b.length - a.length) : [];
  groups.forEach((g, id) => {
    const mean = (a: Int32Array, w: number, c: number) =>
      Math.round(g.reduce((s, j) => s + a[j * w + c], 0) / g.length);
    const m = [
      mean(offsets, 3, 0),
      mean(offsets, 3, 1),
      mean(offsets, 3, 2),
      mean(flexes, 4, 0),
      mean(flexes, 4, 2),
      flexes[g[0] * 4 + 1],
      flexes[g[0] * 4 + 3],
    ];
    m.forEach((v, c) => table[c].push(v));
    for (const j of g) {
      branch[j] = id;
      [x, y, z].forEach((a, c) => {
        a[j] = offsets[j * 3 + c] - m[c];
      });
      limb[j] = flexes[j * 4] - m[3];
      side[j] = flexes[j * 4 + 2] - m[4];
    }
  });
  const more = head.branches
    ? table.map(t => Int32Array.from(t))
    : [
        Int32Array.from({ length: total }, (_, j) => flexes[j * 4 + 1]),
        Int32Array.from({ length: total }, (_, j) => flexes[j * 4 + 3]),
      ];
  if (!head.branches)
    for (let j = 0; j < total; j++) {
      [x, y, z].forEach((a, c) => {
        a[j] = offsets[j * 3 + c];
      });
      limb[j] = flexes[j * 4];
      side[j] = flexes[j * 4 + 2];
    }
  return pack(head, surfaces, index, planes([branch, x, y, z, limb, side, large, ta, tb, tc, ...looks, ...more]));
}
const NAMES: Record<string, string> = { position: 'POSITION', normal: 'NORMAL', uv: 'TEXCOORD_0' };
const BACK: Record<string, string> = Object.fromEntries(Object.entries(NAMES).map(([a, b]) => [b, a]));

/** The lists again, by the same names. */
export function unpackPlant(raw: Uint8Array, readIndex: Parameters<typeof unpack>[1]): Lists {
  const { head, surfaces, more } = unpack(raw, readIndex) as { head: Head; surfaces: Surface[]; more: Uint8Array };
  const out: Lists = {};
  const back = (a: Int32Array, size: number, s: Scale) => {
    const f = new Float32Array(a.length);
    for (let i = 0; i < f.length; i++) f[i] = s.least[i % size] + a[i] * s.step[i % size];
    return f;
  };
  const made = surfaces.map((s, i) => {
    const l: Lists = { index: { data: s.points < 65536 ? Uint16Array.from(s.index) : s.index.slice(), size: 1 } };
    for (const [k, a] of Object.entries(s.parts))
      l[BACK[k] ?? k] = {
        size: a.size,
        data: BACK[k] ? Float32Array.from(a.data, v => v * 2 ** -a.bits) : back(a.data, a.size, head.scales[i][k]),
      };
    return l;
  });
  for (const [base, i] of Object.entries(head.shapes))
    for (const [k, a] of Object.entries(made[i])) out[`${base}.${k}`] = a;
  const [branch, x, y, z, limb, side, large, ta, tb, tc, l0, l1, l2, l3, ...rest] = lists(more);
  const { step, flex } = head;
  let i = 0;
  for (const { name, count, look } of head.kinds) {
    const o = new Float32Array(count * 3);
    const t = new Float32Array(count * 4);
    const f = new Float32Array(count * 4);
    const l = new Float32Array(count * 4);
    for (let j = 0; j < count; j++, i++) {
      const b = branch[i];
      const m = head.branches ? rest.map(c => c[b]) : [0, 0, 0, 0, 0, rest[0][i], rest[1][i]];
      o[j * 3] = (x[i] + m[0]) * step;
      o[j * 3 + 1] = (y[i] + m[1]) * step;
      o[j * 3 + 2] = (z[i] + m[2]) * step;
      const whole = [limb[i] + m[3], m[5], side[i] + m[4], m[6]];
      const looks = [l0[i], l1[i], l2[i], l3[i]];
      for (let c = 0; c < 4; c++) {
        f[j * 4 + c] = flex.least[c] + whole[c] * flex.step[c];
        l[j * 4 + c] = look.least[c] + looks[c] * look.step[c];
      }
      const turn = [ta[i] / TURN, tb[i] / TURN, tc[i] / TURN];
      const left = 1 - turn[0] * turn[0] - turn[1] * turn[1] - turn[2] * turn[2];
      for (let c = 0, k = 0; c < 4; c++) t[j * 4 + c] = c === large[i] ? Math.sqrt(Math.max(left, 0)) : turn[k++];
    }
    out[`${name}.offset`] = { data: o, size: 3 };
    out[`${name}.turn`] = { data: t, size: 4 };
    out[`${name}.flex`] = { data: f, size: 4 };
    out[`${name}.look`] = { data: l, size: 4 };
  }
  return out;
}
