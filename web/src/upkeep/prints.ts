// What the 3D printer in the office can make: a whistle, a spinning top, a robin, and a flower pot. Each is built from thin layers, from the bed up, so that the printer can show the first few of them
// and add one after the other. A layer is one closed line around a middle, and for the pot a second line inside.
import * as THREE from 'three/webgpu';

/** A line around the middle: how far it is at an angle, in a layer at this height. Meters, y is up, and z is what looks at the visitor. */
type Line = (y: number, a: number) => number;
interface Body {
  from: number;
  to: number;
  middle: (y: number) => [number, number];
  out: Line;
  in?: Line;
}
/** counts: how many corners of the list belong to the first so many layers. */
export interface Print {
  say: string;
  foot: { wide: number; deep: number; high: number };
  geometry: THREE.BufferGeometry;
  counts: number[];
  layers: number;
  high: number;
  /** The top of a layer, while it is the last one. */
  lid: (layer: number, out: THREE.BufferGeometry) => void;
  /** Where the nozzle is in a layer, k from 0 to 1 around it. */
  nozzle: (layer: number, k: number) => [number, number];
  /** Its outline from the side or from above, for the small screen. */
  drawing: [number, number][];
}

const LAYER = 0.0009;
const SIDES = 56;
const RIDGE = 0.0072;
const TAU = Math.PI * 2; // how thick a layer is, how many corners a line has, and the height of the picture with the sixteen fine ridges
const mix = (a: number, b: number, k: number) => a + (b - a) * k;
const soft = (a: number, b: number, x: number) => {
  const k = Math.min(1, Math.max(0, (x - a) / (b - a)));
  return k * k * (3 - 2 * k);
};
/** Half circles at both ends of a height, so that edges are round. */
const round = (y: number, from: number, to: number, r: number) => {
  const d = Math.min(y - from, to - y);
  return d >= r ? 0 : r - Math.sqrt(Math.max(0, r * r - (r - d) ** 2));
};

// ---- shapes that are told by how far away their surface is
type Far = (x: number, y: number, z: number) => number;
const join = (a: number, b: number, r: number) => {
  const h = Math.max(r - Math.abs(a - b), 0) / r;
  return Math.min(a, b) - (h * h * r) / 4;
};
const egg = (c: number[], r: number[], tilt = 0): Far => {
  const s = Math.sin(tilt);
  const k = Math.cos(tilt);
  return (x, y, z) => {
    const v = y - c[1];
    const w = z - c[2];
    const p = [(x - c[0]) / r[0], (v * k - w * s) / r[1], (v * s + w * k) / r[2]];
    const l = Math.hypot(...p);
    const m = Math.hypot(p[0] / r[0], p[1] / r[1], p[2] / r[2]);
    return m < 1e-9 ? -Math.min(...r) : (l * (l - 1)) / m;
  };
};
/** A rod that gets thinner, flat makes it wide. */
const rod =
  (a: number[], b: number[], ra: number, rb: number, flat = 1): Far =>
  (x, y, z) => {
    const d = [b[0] - a[0], b[1] - a[1], b[2] - a[2]];
    const q = [x - a[0], y - a[1], z - a[2]];
    const k = Math.min(1, Math.max(0, (q[0] * d[0] + q[1] * d[1] + q[2] * d[2]) / (d[0] ** 2 + d[1] ** 2 + d[2] ** 2)));
    return Math.hypot((q[0] - d[0] * k) / flat, q[1] - d[1] * k, q[2] - d[2] * k) - mix(ra, rb, k);
  };
/** Goes outward from the middle until the shape ends. */
const until = (inside: (x: number, z: number) => boolean, [x, z]: [number, number], a: number) => {
  if (!inside(x, z)) return 0;
  const s = Math.sin(a);
  const c = Math.cos(a);
  let r = 0;
  while (r < 0.05 && inside(x + s * (r + 0.0008), z + c * (r + 0.0008))) r += 0.0008;
  let step = 0.0004;
  for (let i = 0; i < 6; i++, step /= 2) if (inside(x + s * (r + step), z + c * (r + step))) r += step;
  return r;
};

function robin(): Body[] {
  const body = egg([0, 0.0205, -0.001], [0.0128, 0.0125, 0.0185], -0.42);
  const head = egg([0, 0.0365, 0.0105], [0.0092, 0.0088, 0.0098]);
  const beak = rod([0, 0.0362, 0.018], [0, 0.0352, 0.0262], 0.0027, 0.0006);
  const tail = rod([0, 0.0165, -0.014], [0, 0.0128, -0.0345], 0.0032, 0.0021, 2.1);
  const foot = rod([0, 0.0, 0.001], [0, 0.0095, 0.001], 0.0072, 0.0062);
  const wings = [-1, 1].map(s => egg([s * 0.0112, 0.0205, -0.0055], [0.0031, 0.0078, 0.0158], -0.38));
  const eyes = [-1, 1].map(s => egg([s * 0.0076, 0.0385, 0.0142], [0.0016, 0.0016, 0.0016]));
  const far: Far = (x, y, z) => {
    let d = join(body(x, y, z), head(x, y, z), 0.008);
    d = join(d, tail(x, y, z), 0.005);
    d = join(d, foot(x, y, z), 0.003);
    for (const w of wings) d = join(d, w(x, y, z), 0.0012);
    d = join(d, beak(x, y, z), 0.0012);
    for (const e of eyes) d = Math.min(d, e(x, y, z));
    return d;
  };
  const middle = (y: number): [number, number] => [0, mix(0.001, 0.0105, soft(0.022, 0.034, y))];
  return [{ from: 0, to: 0.0452, middle, out: (y, a) => until((x, z) => far(x, y, z) < 0, middle(y), a) }];
}
/** It is printed lying on its side: the round chamber, the mouthpiece along z, the slot the air leaves by, and an eye for a string. */
function whistle(): Body[] {
  const H = 0.0165;
  const C = [0.0045, 0.003];
  const shape = (x: number, z: number, cut: number) => {
    const r = 0.0112 - cut;
    const tube = z > 0 && z < 0.031 - cut && x > 0.0032 + cut + z * 0.025 && x < 0.0112 - cut - z * 0.03;
    const slot = z > 0.0085 && z < 0.0085 + 0.0042 * soft(0.0045, 0.0112, x) && x > 0.0055;
    return (Math.hypot(x, z) < r || tube) && !slot;
  };
  const eye =
    (y: number): Body['out'] =>
    (_, a) =>
      0.0043 - round(y, 0.005, 0.0115, 0.0008) + 0 * a;
  return [
    {
      from: 0,
      to: H,
      middle: () => C as [number, number],
      out: (y, a) => until((x, z) => shape(x, z, round(y, 0, H, 0.0009)), C as [number, number], a),
    },
    { from: 0.005, to: 0.0115, middle: () => [-0.0035, -0.0138], out: (y, a) => eye(y)(y, a), in: () => 0.0021 },
  ];
}
const top = (): Body[] => [
  {
    from: 0,
    to: 0.036,
    middle: () => [0, 0],
    out: (y, a) => {
      const cone = 0.0007 + 0.0185 * Math.min(1, y / 0.0155) ** 0.86;
      const r =
        y < 0.0155
          ? cone
          : y < 0.0185
            ? 0.0192 - round(y, 0.0145, 0.0185, 0.0012)
            : y < 0.0225
              ? mix(0.0175, 0.0036, soft(0.0182, 0.0225, y))
              : 0.0032 + 0.0011 * soft(0.027, 0.033, y) - round(y, 0.01, 0.036, 0.0016);
      return y > 0.009 && y < 0.019 ? r * (1 - 0.075 * Math.max(0, Math.cos(6 * a)) ** 6) : r;
    },
  },
];
const pot = (): Body[] => {
  const wall = (y: number) => 0.0142 + (0.0052 * y) / 0.031;
  return [
    {
      from: 0,
      to: 0.0405,
      middle: () => [0, 0],
      out: (y, a) =>
        y < 0.0305
          ? wall(y) - round(y, 0, 1, 0.0012) + 0.00045 * Math.cos(18 * a)
          : 0.0226 - round(y, 0.0302, 0.0405, 0.0011),
      in: y => (y < 0.0022 ? 0 : wall(Math.min(y, 0.031)) - 0.0021 + Math.max(0, y - 0.031) * 0.1),
    },
  ];
};

/** Stacks the layers. Corners are shared along a line, and the lines at the edge of a layer by both of its neighbors. */
function stack(say: string, bodies: Body[], drawing: (rows: [number, number, number][]) => [number, number][]): Print {
  const P: number[] = [];
  const N: number[] = [];
  const UV: number[] = [];
  const rows: number[][] = [];
  const outlines: [number, number, number][] = [];
  const high = Math.max(...bodies.map(b => b.to));
  const layers = Math.ceil(high / LAYER - 1e-6);
  const lines = new Map<string, number>();
  const height = (b: Body, i: number) => Math.min(b.to - 1e-6, Math.max(b.from, i * LAYER));
  bodies.forEach((b, n) => {
    const first = Math.floor(b.from / LAYER + 1e-6);
    const last = Math.ceil(b.to / LAYER - 1e-6);
    for (const [which, line] of [
      ['out', b.out],
      ['in', b.in],
    ] as const) {
      if (!line) continue;
      const rings: THREE.Vector3[][] = [];
      for (let i = first; i <= last; i++) {
        const y = height(b, i);
        const [mx, mz] = b.middle(y);
        rings.push(
          Array.from({ length: SIDES }, (_, k) => {
            const a = (k / SIDES) * TAU;
            const r = line(y, a);
            return new THREE.Vector3(mx + Math.sin(a) * r, Math.min(b.to, y), mz + Math.cos(a) * r);
          }),
        );
      }
      const u = new THREE.Vector3();
      const v = new THREE.Vector3();
      const out = which === 'out' ? 1 : -1;
      rings.forEach((ring, q) => {
        lines.set(`${n}${which}${first + q}`, P.length / 3);
        let run = 0;
        for (let k = 0; k <= SIDES; k++) {
          const p = ring[k % SIDES];
          const below = rings[Math.max(0, q - 1)][k % SIDES];
          const above = rings[Math.min(rings.length - 1, q + 1)][k % SIDES];
          u.subVectors(ring[(k + 1) % SIDES], ring[(k + SIDES - 1) % SIDES]);
          v.subVectors(above, below);
          u.cross(v).multiplyScalar(-out);
          if (u.lengthSq() < 1e-18) u.set(0, q ? 1 : -1, 0);
          u.normalize();
          if (k) run += p.distanceTo(ring[k - 1]);
          P.push(p.x, p.y, p.z);
          N.push(u.x, u.y, u.z);
          UV.push(run / 0.05, p.y / RIDGE);
          if (which === 'out' && k < SIDES) outlines.push([p.x, p.y, p.z]);
        }
      });
      for (let i = first; i < last; i++) {
        const a = lines.get(`${n}${which}${i}`)!;
        const b_ = a + SIDES + 1;
        const list = (rows[i] ??= []);
        for (let k = 0; k < SIDES; k++)
          if (out > 0) list.push(a + k, a + k + 1, b_ + k, a + k + 1, b_ + k + 1, b_ + k);
          else list.push(a + k, b_ + k, a + k + 1, a + k + 1, b_ + k, b_ + k + 1);
      }
    }
  });
  /** A flat end of a body, or what its last layer looks like from above. */
  const flat = (b: Body, i: number, up: boolean) => {
    const y = height(b, i);
    const [mx, mz] = b.middle(y);
    const at: number[] = [];
    const ix: number[] = [];
    for (let k = 0; k <= SIDES; k++) {
      const a = (k / SIDES) * TAU;
      const r = b.out(y, a);
      const q = Math.min(r, b.in ? b.in(y, a) : 0);
      for (const d of [q, r]) at.push(mx + Math.sin(a) * d, Math.min(b.to, y), mz + Math.cos(a) * d);
    }
    for (let k = 0; k < SIDES * 2; k += 2)
      ix.push(...(up ? [k, k + 1, k + 2, k + 1, k + 3, k + 2] : [k, k + 2, k + 1, k + 1, k + 2, k + 3]));
    return { at, ix };
  };
  const close = (b: Body, i: number, up: boolean) => {
    const { at, ix } = flat(b, i, up);
    const base = P.length / 3;
    for (let k = 0; k < at.length; k += 3) {
      P.push(at[k], at[k + 1], at[k + 2]);
      N.push(0, up ? 1 : -1, 0);
      UV.push(at[k] / 0.05, at[k + 2] / RIDGE);
    }
    return ix.map(q => q + base);
  };
  for (const b of bodies) {
    const first = Math.floor(b.from / LAYER + 1e-6);
    const last = Math.ceil(b.to / LAYER - 1e-6);
    rows[first] = [...close(b, first, false), ...rows[first]];
    rows[last - 1] = [...rows[last - 1], ...close(b, last, true)];
  }
  const counts = [0];
  const index: number[] = [];
  for (const r of rows) {
    for (const q of r ?? []) index.push(q);
    counts.push(index.length);
  }
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(P, 3));
  geometry.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3));
  geometry.setAttribute('uv', new THREE.Float32BufferAttribute(UV, 2));
  geometry.setIndex(index);
  geometry.computeBoundingBox();
  geometry.computeBoundingSphere();
  const box = geometry.boundingBox!;
  const big = (SIDES + 1) * 2 * bodies.length;
  const on = (b: Body, i: number) => i * LAYER > b.from && (i - 1) * LAYER < b.to - 1e-6;
  return {
    say,
    geometry,
    counts,
    layers,
    high,
    foot: { wide: box.max.x - box.min.x, deep: box.max.z - box.min.z, high },
    drawing: drawing(outlines),
    lid: (layer, out) => {
      if (!out.getAttribute('position')) {
        out.setAttribute('position', new THREE.Float32BufferAttribute(new Float32Array(big * 3), 3));
        out.setAttribute(
          'normal',
          new THREE.Float32BufferAttribute(Array.from({ length: big }, () => [0, 1, 0]).flat(), 3),
        );
        out.setAttribute('uv', new THREE.Float32BufferAttribute(new Float32Array(big * 2), 2));
        out.setIndex(new THREE.BufferAttribute(new Uint16Array(SIDES * 6 * bodies.length), 1));
      }
      const p = out.getAttribute('position');
      const t = out.getAttribute('uv');
      const ix = out.index!;
      let v = 0;
      let c = 0;
      for (const b of bodies) {
        if (!on(b, layer)) continue;
        const f = flat(b, layer, true);
        const base = v;
        for (let k = 0; k < f.at.length; k += 3, v++) {
          p.setXYZ(v, f.at[k], f.at[k + 1], f.at[k + 2]);
          t.setXY(v, f.at[k] / 0.05, f.at[k + 2] / RIDGE);
        }
        for (const q of f.ix) ix.setX(c++, base + q);
      }
      out.setDrawRange(0, c);
      p.needsUpdate = t.needsUpdate = ix.needsUpdate = true;
    },
    nozzle: (layer, k) => {
      const all = bodies.filter(b => on(b, layer + 1));
      const b = all[Math.min(all.length - 1, Math.floor(k * all.length))] ?? bodies[0];
      const y = height(b, layer + 1);
      const [mx, mz] = b.middle(y);
      const a = ((k * all.length) % 1) * TAU;
      const r = b.out(y, a) * 0.97;
      return [mx + Math.sin(a) * r, mz + Math.cos(a) * r];
    },
  };
}
/** The outline from the side, along x or z. */
const beside = (axis: 0 | 2) => (points: [number, number, number][]) => {
  const low = new Map<number, number>();
  const high = new Map<number, number>();
  for (const p of points) {
    const v = p[axis];
    low.set(p[1], Math.min(low.get(p[1]) ?? 1, v));
    high.set(p[1], Math.max(high.get(p[1]) ?? -1, v));
  }
  const ys = [...low.keys()].sort((a, b) => a - b);
  return [
    ...ys.map((y): [number, number] => [low.get(y)!, y]),
    ...ys.reverse().map((y): [number, number] => [high.get(y)!, y]),
  ];
};
const above = (points: [number, number, number][]) => {
  const y = points[SIDES * 8][1];
  return points
    .filter(p => p[1] === y)
    .slice(0, SIDES)
    .map(([x, , z]): [number, number] => [z, x]);
};

/** Made when somebody first needs them. */
let made: Print[] | null = null;
export const prints = () =>
  (made ??= [
    stack('whistle', whistle(), above),
    stack('spinning top', top(), beside(0)),
    stack('robin', robin(), beside(2)),
    stack('flower pot', pot(), beside(0)),
  ]);
