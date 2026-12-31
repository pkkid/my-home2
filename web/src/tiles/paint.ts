// The faces of the tiles, painted by code like a map from the Renaissance: sepia ink, engraved hatching, and thin faded washes on parchment. Cities of clay roofs and domes behind battlements, ploughed
// strips and vineyards, round trees and cypresses, and monasteries with a dome and a cloister. The colors are quiet on purpose, because the bright meeples have to stand out. Everything a player has to read is
// drawn the same way on every tile: roads leave at the middle of an edge, and cities fill it from corner to corner.
import { EDGES, PARTS, type Part } from '../../server/steeple.ts';

type G = CanvasRenderingContext2D;
type P = [number, number];
const TAU = Math.PI * 2;
const ROAD = 0.052;
const DEEP = 0.47; // half the width of a road, and how far the wall of a city reaches into the tile
const INK = '#3b2c1d';
const FIELD = '#84995f';
const CLAY = ['#a03e27', '#b34e30', '#8c3322', '#b85c3a', '#983a28'];
const LEAD = '#8d9793';
const PLASTER = ['#eadcc0', '#e0cda9', '#f0e5cd'];
const LEAF = ['#4f6338', '#5a6b3c', '#455833'];

/** Always the same numbers for the same tile. */
const dice = (seed: number) => {
  let s = seed * 7919 + 13;
  return () => (s = (s * 48271) % 2147483647) / 2147483647;
};
/** The middle of an edge, and a corner: 0 is where the north edge begins. */
const MID: P[] = [
  [0.5, 0],
  [1, 0.5],
  [0.5, 1],
  [0, 0.5],
];
const CORNER: P[] = [
  [0, 0],
  [1, 0],
  [1, 1],
  [0, 1],
];
const bend = (a: P, b: P, c: P, t: number): P => {
  const u = 1 - t;
  return [u * u * a[0] + 2 * u * t * b[0] + t * t * c[0], u * u * a[1] + 2 * u * t * b[1] + t * t * c[1]];
};
const line = (a: P, b: P, c: P, n = 24) => Array.from({ length: n + 1 }, (_, i) => bend(a, b, c, i / n));

/** Where the walls of a city run, and the ground inside. */
function city(part: Part): { walls: P[][]; ground: P[] } {
  const on = new Set(part.ports);
  const walls: P[][] = [];
  const ground: P[] = [];
  for (let e = 0; e < 4; e++)
    if (on.has(e) && !on.has((e + 3) % 4)) {
      // one piece of city begins here and goes clockwise
      let last = e;
      while (on.has((last + 1) % 4) && (last + 1) % 4 !== e) last = (last + 1) % 4;
      ground.push(CORNER[e]);
      for (let i = e; ; i = (i + 1) % 4) {
        ground.push(CORNER[(i + 1) % 4]);
        if (i === last) break;
      }
      let end = (last + 1) % 4;
      let next = end;
      while (!on.has(next)) next = (next + 1) % 4;
      const from = CORNER[end];
      const to = CORNER[next];
      const gap = (next - end + 4) % 4 || 4;
      const m: P =
        gap === 1
          ? toward(MID[end], 0.42)
          : gap === 2
            ? part.ports.length === 2
              ? [
                  0.5 + (from[0] + to[0] - 1) * 0 + (CORNER[(end + 1) % 4][0] - 0.5) * 0.1,
                  0.5 + (CORNER[(end + 1) % 4][1] - 0.5) * 0.1,
                ]
              : [0.5, 0.5]
            : toward(MID[e], DEEP);
      const w = line(from, m, to);
      walls.push(w);
      ground.push(...w.slice(1));
      end = next;
    }
  if (part.ports.length === 4) ground.push(...CORNER);
  return { walls, ground };
}
/** A point on the way from an edge into the tile. */
const toward = ([x, y]: P, k: number): P => [x + (0.5 - x) * 2 * k, y + (0.5 - y) * 2 * k];
/** Where the wall lies that a road from this edge meets in the middle of the tile. */
const gate = (parts: Part[], e: number): P => {
  for (let k = 0; k < 1; k += 0.01) {
    const p = toward(MID[e], k);
    if (parts.some(q => q.kind === 'city' && inside(p, city(q).ground))) return toward(MID[e], k - 0.012);
  }
  return [0.5, 0.5];
};
export function inside([x, y]: P, poly: P[]) {
  let odd = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const [a, b] = poly[i];
    const [c, d] = poly[j];
    if (b > y !== d > y && x < ((c - a) * (y - b)) / (d - b) + a) odd = !odd;
  }
  return odd;
}

/** The way of a road over the tile. */
function road(kind: number, part: Part): P[] {
  const parts = PARTS[kind];
  const [a, b] = part.ports;
  const monastery = parts.some(p => p.kind === 'monastery');
  const roads = parts.filter(p => p.kind === 'road').length;
  if (b === undefined)
    return line(
      MID[a],
      toward(MID[a], 0.5),
      monastery ? toward(MID[a], 0.42) : roads > 2 ? [0.5, 0.5] : gate(parts, a),
    );
  if ((a + 2) % 4 !== b) return line(MID[a], [0.5, 0.5], MID[b]);
  const free = [0, 1, 2, 3].filter(e => e !== a && e !== b && EDGES[kind][e] === 'field');
  const off = monastery ? 0.32 : free.length === 1 ? 0.14 : 0;
  const side = monastery ? (a + 1) % 4 : (free[0] ?? 0);
  const m = MID[side];
  const c: P = [0.5 + (m[0] - 0.5) * 2 * off, 0.5 + (m[1] - 0.5) * 2 * off];
  {
    const w: P[] = [];
    for (let i = 0; i <= 30; i++) {
      const t = i / 30;
      const s = off ? 0 : Math.sin(t * TAU) * 0.035 * Math.sin(t * Math.PI);
      const q = off * Math.sin(t * Math.PI) ** 2;
      const p: P = [MID[a][0] + (MID[b][0] - MID[a][0]) * t, MID[a][1] + (MID[b][1] - MID[a][1]) * t];
      w.push([
        p[0] + (a % 2 ? 0 : s) + ((c[0] - 0.5) * q) / (off || 1),
        p[1] + (a % 2 ? s : 0) + ((c[1] - 0.5) * q) / (off || 1),
      ]);
    }
    return w;
  }
}
const near = ([x, y]: P, way: P[]) => Math.min(...way.map(([a, b]) => Math.hypot(a - x, b - y)));

/** Where a meeple stands on this part of the tile, from 0 to 1, and for a farmer, who lies in the grass, the way to the head. Both are chosen so that nobody can doubt what it stands on: in the middle of
 *  a road, on a square inside the walls, and in the grass with as much of the body as possible away from roads and walls. */
export const STANDS: P[][] = [],
  LIES: number[][] = [];
PARTS.forEach((parts, kind) => {
  const cities = parts.map(p => (p.kind === 'city' ? city(p).ground : null));
  const roads = parts.flatMap(p => (p.kind === 'road' ? [road(kind, p)] : []));
  const hub = roads.length > 2;
  const church = parts.some(p => p.kind === 'monastery');
  const owner = regions(kind);
  const lies: number[] = [];
  const N = 50;
  STANDS.push(
    parts.map((part, i): P => {
      lies.push(0);
      if (part.kind === 'monastery') {
        const [x, y] = spotOf(kind);
        return [x - 0.19, y + 0.14];
      }
      if (part.kind === 'road') {
        const w = road(kind, part);
        const z = w[w.length - 1];
        const a = w[0];
        const half = hub ? 0.4 : 0.5;
        return part.ports.length > 1 ? w[w.length >> 1] : [a[0] + (z[0] - a[0]) * half, a[1] + (z[1] - a[1]) * half];
      }
      const room = new Float32Array(N * N).fill(-0.3);
      for (let k = 0; k < N * N; k++) {
        const p: P = [((k % N) + 0.5) / N, (Math.floor(k / N) + 0.5) / N];
        const [x, y] = p;
        if (owner(p) !== i) continue;
        let d = Math.min(x, y, 1 - x, 1 - y) * 1.2;
        for (const w of roads) d = Math.min(d, near(p, w) - ROAD);
        if (hub) d = Math.min(d, Math.hypot(x - 0.5, y - 0.5) - 0.1);
        for (const g of cities) if (g) d = Math.min(d, near(p, g) - 0.02);
        if (church) d = Math.min(d, Math.hypot(x - spotOf(kind)[0], y - spotOf(kind)[1]) - 0.24);
        room[k] = d;
      }
      const at = (x: number, y: number) =>
        x < 0 || y < 0 || x >= 1 || y >= 1 ? -0.3 : room[Math.floor(y * N) * N + Math.floor(x * N)];
      let best: P = [0.5, 0.5];
      let most = -9;
      for (let k = 0; k < N * N; k++) {
        const x = ((k % N) + 0.5) / N;
        const y = (Math.floor(k / N) + 0.5) / N;
        const d = room[k];
        if (d < 0) continue;
        if (part.kind === 'city') {
          const fits = d - Math.hypot(x - 0.5, y - 0.5) * 0.04;
          if (fits > most) {
            most = fits;
            best = [x, y];
          }
          continue;
        }
        for (let q = 0; q < 16; q++) {
          const a = (q / 16) * TAU;
          const u = Math.sin(a);
          const v = Math.cos(a);
          const body = Math.min(
            at(x + u * 0.15, y + v * 0.15) - 0.03,
            at(x - u * 0.16 + v * 0.07, y - v * 0.16 - u * 0.07),
            at(x - u * 0.16 - v * 0.07, y - v * 0.16 + u * 0.07),
            at(x + v * 0.15, y - u * 0.15),
            at(x - v * 0.15, y + u * 0.15),
          );
          const fits = Math.min(body, 0.03) * 3 + d * 0.5 + Math.abs(u) * 0.01;
          if (fits > most) {
            most = fits;
            best = [x, y];
            lies[i] = a;
          }
        }
      }
      return best;
    }),
  );
  LIES.push(lies);
});
function spotOf(kind: number): P {
  return PARTS[kind].some(p => p.kind === 'road' && p.ports.length > 1) ? [0.3, 0.46] : [0.5, 0.46];
}

/** Which part of the tile lies at a point, or -1 on a road or wall. Fields are told apart by filling them from their edges. */
export function regions(kind: number): (p: P) => number {
  const N = 72;
  const parts = PARTS[kind];
  const map = new Int8Array(N * N).fill(-2);
  const cities = parts.map(p => (p.kind === 'city' ? city(p).ground : null));
  const roads = parts.flatMap(p => (p.kind === 'road' ? [road(kind, p)] : []));
  const hub = roads.length > 2;
  for (let j = 0; j < N; j++)
    for (let i = 0; i < N; i++) {
      const p: P = [(i + 0.5) / N, (j + 0.5) / N];
      const t = cities.findIndex(g => g && inside(p, g));
      if (t >= 0) map[j * N + i] = t;
      else if (roads.some(w => near(p, w) < ROAD * 0.75) || (hub && Math.hypot(p[0] - 0.5, p[1] - 0.5) < 0.06))
        map[j * N + i] = -1;
    }
  parts.forEach((part, n) => {
    if (part.kind !== 'field') return;
    const todo = part.ports.map(h => {
      const e = h >> 1;
      const k = h & 1 ? 0.78 : 0.22;
      const at = [
        [k, 0],
        [1, k],
        [1 - k, 1],
        [0, 1 - k],
      ][e];
      return [Math.min(N - 1, Math.floor(at[0] * N)), Math.min(N - 1, Math.floor(at[1] * N))];
    });
    while (todo.length) {
      const [i, j] = todo.pop()!;
      if (i < 0 || j < 0 || i >= N || j >= N || map[j * N + i] !== -2) continue;
      map[j * N + i] = n;
      todo.push([i + 1, j], [i - 1, j], [i, j + 1], [i, j - 1]);
    }
  });
  return ([x, y]) =>
    map[Math.min(N - 1, Math.max(0, Math.floor(y * N))) * N + Math.min(N - 1, Math.max(0, Math.floor(x * N)))];
}

const trace = (g: G, w: P[], close = false) => {
  g.beginPath();
  w.forEach(([x, y], i) => (i ? g.lineTo(x, y) : g.moveTo(x, y)));
  if (close) g.closePath();
};
const pick = <T>(all: T[], r: () => number) => all[Math.floor(r() * all.length)];
const fill = (g: G, color: string, w: P[], ink = 0.0042) => {
  trace(g, w, true);
  g.fillStyle = color;
  g.fill();
  if (ink) {
    g.strokeStyle = INK;
    g.lineWidth = ink;
    g.stroke();
  }
};
/** Fine parallel lines between two edges of a shape, as an engraver shades it. */
const hatch = (g: G, a: P, b: P, c: P, d: P, n: number, see = 0.4, wide = 0.0024) => {
  g.strokeStyle = `rgb(84 67 47 / ${see * 100}%)`;
  g.lineWidth = wide;
  for (let i = 1; i < n; i++) {
    const t = i / n;
    g.beginPath();
    g.moveTo(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t);
    g.lineTo(d[0] + (c[0] - d[0]) * t, d[1] + (c[1] - d[1]) * t);
    g.stroke();
  }
};
const opening = (g: G, x: number, y: number, w: number, h: number) => {
  g.fillStyle = '#6b5641';
  g.beginPath();
  g.arc(x, y + w / 2, w / 2, Math.PI, 0);
  g.lineTo(x + w / 2, y + h);
  g.lineTo(x - w / 2, y + h);
  g.fill();
};

/** A house as in an old view of a city: its front, its shaded side, and a roof of clay tiles between them. x, y: the middle of its foot. */
export function house(g: G, x: number, y: number, w: number, r: () => number) {
  const wall = w * (0.42 + r() * 0.3);
  const roof = w * 0.44;
  const side = w * 0.42;
  const l = x - (w + side) / 2;
  const m = l + w;
  const e = l + w + side;
  const up = side * 0.32;
  const top = y - wall;
  const clay = pick(CLAY, r);
  g.fillStyle = 'rgb(84 67 47 / 24%)';
  trace(
    g,
    [
      [l + w * 0.2, y],
      [e + w * 0.22, y - up + 0.004],
      [e + w * 0.1, y - up - 0.016],
      [m, y - 0.004],
    ],
    true,
  );
  g.fill();
  if (r() < 0.55) {
    fill(g, pick(PLASTER, r), [
      [l, y],
      [l, top],
      [l + w / 2, top - roof],
      [m, top],
      [m, y],
    ]);
    fill(g, '#b9a88a', [
      [m, y],
      [m, top],
      [e, top - up],
      [e, y - up],
    ]);
    hatch(g, [m, top], [e, top - up], [e, y - up], [m, y], 7, 0.35);
    const q: P[] = [
      [l + w / 2, top - roof],
      [l + w / 2 + side, top - roof - up],
      [e + 0.004, top - up + 0.004],
      [m + 0.002, top + 0.004],
    ];
    fill(g, clay, q);
    hatch(g, q[0], q[1], q[2], q[3], 7, 0.42);
  } else {
    fill(g, pick(PLASTER, r), [
      [l, y],
      [l, top],
      [m, top],
      [m, y],
    ]);
    fill(g, '#b9a88a', [
      [m, y],
      [m, top],
      [m + side / 2, top - roof * 0.7],
      [e, top - up],
      [e, y - up],
    ]);
    const q: P[] = [
      [l - 0.003, top + 0.003],
      [l + side / 2, top - roof * 0.7],
      [m + side / 2, top - roof * 0.7],
      [m, top + 0.003],
    ];
    hatch(g, [m, top], [e, top - up], [e, y - up], [m, y], 7, 0.35);
    fill(g, clay, q);
    hatch(g, q[1], q[2], q[3], q[0], 9, 0.42);
  }
  for (const k of w > 0.05 ? [0.27, 0.68] : [0.48]) opening(g, l + w * k, top + wall * 0.3, w * 0.13, wall * 0.32);
}
/** A slim tower with a pointed roof. */
export function tower(g: G, x: number, y: number, w: number, h: number, roof = CLAY[2]) {
  fill(g, PLASTER[0], [
    [x - w / 2, y],
    [x - w / 2, y - h],
    [x + w * 0.14, y - h],
    [x + w * 0.14, y],
  ]);
  fill(g, '#b3a285', [
    [x + w * 0.14, y],
    [x + w * 0.14, y - h],
    [x + w / 2, y - h],
    [x + w / 2, y],
  ]);
  hatch(g, [x + w * 0.14, y - h], [x + w * 0.14, y], [x + w / 2, y], [x + w / 2, y - h], 14, 0.35);
  fill(
    g,
    '#cbbb9c',
    [
      [x - w * 0.6, y - h * 0.68],
      [x - w * 0.6, y - h * 0.73],
      [x + w * 0.6, y - h * 0.73],
      [x + w * 0.6, y - h * 0.68],
    ],
    0.003,
  );
  opening(g, x - w * 0.17, y - h * 0.94, w * 0.26, h * 0.17);
  fill(g, roof, [
    [x - w * 0.62, y - h],
    [x, y - h - w * 1.05],
    [x + w * 0.62, y - h],
  ]);
  hatch(g, [x, y - h - w * 1.05], [x, y - h - w * 1.05], [x + w * 0.62, y - h], [x, y - h], 5, 0.5);
}
/** A dome on its drum, with a lantern on top. */
export function dome(g: G, x: number, y: number, w: number, color = CLAY[0]) {
  const h = w * 0.3;
  fill(g, PLASTER[2], [
    [x - w / 2, y],
    [x - w / 2, y - h],
    [x + w / 2, y - h],
    [x + w / 2, y],
  ]);
  for (let i = -1; i < 2; i++) opening(g, x + i * w * 0.27, y - h * 0.8, w * 0.1, h * 0.55);
  const at = (t: number, k: number): P => [x + Math.cos(t) * w * 0.53 * k, y - h - Math.sin(t) * w * 0.6];
  const rim = Array.from({ length: 17 }, (_, i) => at((Math.PI * i) / 16, 1));
  fill(g, color, rim);
  g.strokeStyle = 'rgb(84 67 47 / 55%)';
  g.lineWidth = 0.003;
  for (const k of [-0.62, -0.22, 0.22, 0.62]) {
    trace(
      g,
      Array.from({ length: 9 }, (_, i) => at(((Math.PI / 2) * i) / 8, k)),
    );
    g.stroke();
  }
  g.save();
  trace(g, rim, true);
  g.clip();
  hatch(g, [x + w * 0.1, y - w], [x + w * 0.6, y - w], [x + w * 0.6, y - h], [x + w * 0.1, y - h], 12, 0.3);
  g.restore();
  const t = y - h - w * 0.58;
  fill(
    g,
    PLASTER[2],
    [
      [x - w * 0.07, t],
      [x - w * 0.07, t - w * 0.15],
      [x + w * 0.07, t - w * 0.15],
      [x + w * 0.07, t],
    ],
    0.003,
  );
  fill(
    g,
    LEAD,
    [
      [x - w * 0.1, t - w * 0.15],
      [x, t - w * 0.3],
      [x + w * 0.1, t - w * 0.15],
    ],
    0.003,
  );
}

export function tree(g: G, x: number, y: number, s: number, r: () => number) {
  g.fillStyle = 'rgb(84 67 47 / 24%)';
  g.beginPath();
  g.ellipse(x + s * 0.7, y + s * 0.1, s * 1.15, s * 0.36, 0, 0, TAU);
  g.fill();
  const c = pick(LEAF, r);
  if (r() < 0.42) {
    const h = s * 3.4;
    const w = s * 0.52;
    const q = [
      ...Array.from(
        { length: 9 },
        (_, i): P => [x - w * Math.sin(Math.PI * Math.sqrt(i / 8)) ** 0.8, y - h * (1 - i / 8)],
      ),
      ...Array.from(
        { length: 9 },
        (_, i): P => [x + w * Math.sin(Math.PI * Math.sqrt(1 - i / 8)) ** 0.8, y - (h * i) / 8],
      ),
    ];
    fill(g, c, q, 0.0035);
    g.save();
    trace(g, q, true);
    g.clip();
    hatch(g, [x, y - h], [x, y], [x + w, y], [x + w, y - h], 15, 0.45);
    g.restore();
    return;
  }
  g.strokeStyle = INK;
  g.lineWidth = s * 0.2;
  g.beginPath();
  g.moveTo(x, y);
  g.lineTo(x, y - s);
  g.stroke();
  const q = Array.from({ length: 28 }, (_, i): P => {
    const a = (i / 28) * TAU;
    const k = s * (0.94 + 0.12 * Math.abs(Math.sin(a * 3.5 + x * 40)));
    return [x + Math.cos(a) * k, y - s * 1.5 + Math.sin(a) * k * 0.92];
  });
  fill(g, c, q, 0.0035);
  g.save();
  trace(g, q, true);
  g.clip();
  hatch(
    g,
    [x + s * 0.05, y - s * 2.6],
    [x + s * 1.2, y - s * 1.6],
    [x + s * 0.9, y],
    [x - s * 0.5, y - s * 0.6],
    9,
    0.5,
  );
  g.restore();
}
/** A few strips side by side, cut unevenly, as families shared a field. */
function lots(g: G, [x, y]: P, w: number, h: number, a: number, r: () => number) {
  const cut = 0.36 + r() * 0.28;
  const put = (u: number, v: number, ww: number, hh: number, q: number) =>
    strip(g, [x + u * Math.cos(a) - v * Math.sin(a), y + u * Math.sin(a) + v * Math.cos(a)], ww, hh, a + q, r);
  put(-w / 2 + (w * cut) / 2, 0, w * cut, h, 0);
  const rest = w * (1 - cut);
  const mid = w / 2 - rest / 2;
  const low = 0.42 + r() * 0.2;
  put(mid, -h / 2 + (h * low) / 2, h * low, rest, Math.PI / 2);
  put(mid, h / 2 - (h * (1 - low)) / 2, rest, h * (1 - low) * (0.75 + r() * 0.25), 0);
}
/** A strip of ploughed land or a vineyard, tilted a little, in the washes of an old map. */
export function strip(g: G, [x, y]: P, w: number, h: number, a: number, r: () => number) {
  g.save();
  g.translate(x, y);
  g.rotate(a);
  const vines = r() < 0.4;
  g.fillStyle = pick(['#b49f69', '#a8955f', '#8f9560', '#bba877'], r);
  g.fillRect(-w / 2, -h / 2, w, h);
  g.strokeStyle = 'rgb(84 67 47 / 45%)';
  g.lineWidth = 0.0024;
  for (let k = -h / 2 + 0.009; k < h / 2; k += 0.0115) {
    g.beginPath();
    for (let i = 0; i <= 12; i++) {
      const q = -w / 2 + (w * i) / 12;
      g.lineTo(q, k + Math.sin(i * 0.5) * 0.0016);
    }
    if (vines) {
      g.setLineDash([0.002, 0.0085]);
      g.lineWidth = 0.0068;
      g.strokeStyle = 'rgb(111 117 84 / 80%)';
    }
    g.stroke();
  }
  g.setLineDash([]);
  g.strokeStyle = 'rgb(84 67 47 / 60%)';
  g.lineWidth = 0.003;
  g.strokeRect(-w / 2, -h / 2, w, h);
  g.restore();
}

export function monastery(g: G, [x, y]: P, yard = true) {
  if (yard) {
    g.fillStyle = '#c6b992';
    g.strokeStyle = INK;
    g.lineWidth = 0.006;
    g.beginPath();
    g.rect(x - 0.2, y - 0.075, 0.4, 0.225);
    g.fill();
    g.stroke();
    g.strokeStyle = '#d9cdb0';
    g.lineWidth = 0.0032;
    g.stroke();
  }
  // The cloister: a square court with a well, and arches around it
  fill(g, CLAY[1], [
    [x + 0.005, y + 0.02],
    [x + 0.17, y + 0.02],
    [x + 0.17, y + 0.125],
    [x + 0.005, y + 0.125],
  ]);
  hatch(g, [x + 0.005, y + 0.02], [x + 0.17, y + 0.02], [x + 0.17, y + 0.125], [x + 0.005, y + 0.125], 26, 0.35);
  fill(g, '#a3a37b', [
    [x + 0.033, y + 0.042],
    [x + 0.142, y + 0.042],
    [x + 0.142, y + 0.092],
    [x + 0.033, y + 0.092],
  ]);
  g.strokeStyle = '#d3c6a5';
  g.lineWidth = 0.008;
  g.beginPath();
  g.moveTo(x + 0.0875, y + 0.044);
  g.lineTo(x + 0.0875, y + 0.09);
  g.moveTo(x + 0.035, y + 0.067);
  g.lineTo(x + 0.14, y + 0.067);
  g.stroke();
  g.fillStyle = LEAD;
  g.strokeStyle = INK;
  g.lineWidth = 0.003;
  g.beginPath();
  g.arc(x + 0.0875, y + 0.067, 0.0095, 0, TAU);
  g.fill();
  g.stroke();
  fill(g, PLASTER[0], [
    [x + 0.005, y + 0.108],
    [x + 0.17, y + 0.108],
    [x + 0.17, y + 0.136],
    [x + 0.005, y + 0.136],
  ]);
  for (let i = 0; i < 8; i++) opening(g, x + 0.018 + i * 0.02, y + 0.113, 0.012, 0.023);
  // The church: a nave with its front to the south, the dome over its choir, and the bell tower
  tower(g, x + 0.05, y + 0.012, 0.044, 0.165);
  dome(g, x - 0.062, y - 0.045, 0.112);
  const q: P[] = [
    [x - 0.13, y + 0.045],
    [x - 0.112, y - 0.05],
    [x - 0.012, y - 0.05],
    [x + 0.006, y + 0.045],
  ];
  fill(g, CLAY[0], q);
  hatch(g, q[1], q[2], q[3], q[0], 15, 0.42);
  fill(g, PLASTER[2], [
    [x - 0.125, y + 0.136],
    [x - 0.125, y + 0.05],
    [x - 0.062, y - 0.002],
    [x + 0.001, y + 0.05],
    [x + 0.001, y + 0.136],
  ]);
  for (const k of [-0.115, -0.085, -0.039, -0.009]) {
    g.strokeStyle = 'rgb(84 67 47 / 55%)';
    g.lineWidth = 0.0035;
    g.beginPath();
    g.moveTo(x + k, y + 0.062);
    g.lineTo(x + k, y + 0.136);
    g.stroke();
  }
  g.strokeStyle = INK;
  g.lineWidth = 0.003;
  g.beginPath();
  g.moveTo(x - 0.125, y + 0.06);
  g.lineTo(x + 0.001, y + 0.06);
  g.stroke();
  g.fillStyle = '#8d9793';
  g.beginPath();
  g.arc(x - 0.062, y + 0.036, 0.0125, 0, TAU);
  g.fill();
  g.stroke();
  opening(g, x - 0.062, y + 0.083, 0.027, 0.053);
}
/** The shield of a city, which counts extra: our own arms, parted in madder and ivory with a gold band. */
function shield(g: G, [x, y]: P, s = 0.078) {
  const rim = [
    ...line([x - s * 0.82, y - s], [x, y - s * 0.86], [x + s * 0.82, y - s], 8),
    ...line([x + s * 0.84, y - s], [x + s * 0.95, y + s * 0.55], [x, y + s * 1.12], 12),
    ...line([x, y + s * 1.12], [x - s * 0.95, y + s * 0.55], [x - s * 0.84, y - s], 12),
  ];
  g.save();
  g.translate(0.008, 0.01);
  g.fillStyle = 'rgb(60 45 30 / 40%)';
  trace(g, rim, true);
  g.fill();
  g.restore();
  fill(g, '#eee4cc', rim, 0);
  g.save();
  trace(g, rim, true);
  g.clip();
  g.fillStyle = '#8e3f35';
  g.fillRect(x - s, y - s * 1.2, s, s * 2.5);
  g.strokeStyle = INK;
  g.lineWidth = s * 0.44;
  g.beginPath();
  g.moveTo(x - s * 1.1, y - s * 0.75);
  g.lineTo(x + s * 1.1, y + s * 0.65);
  g.stroke();
  g.strokeStyle = '#c59a45';
  g.lineWidth = s * 0.34;
  g.stroke();
  g.restore();
  trace(g, rim, true);
  g.strokeStyle = '#3d2f20';
  g.lineWidth = 0.0105;
  g.stroke();
}

/** Paints one tile into a square of this many pixels, with its north edge at the top. */
export function paint(g: G, kind: number, x0: number, y0: number, size: number) {
  const r = dice(kind + 1);
  const parts = PARTS[kind];
  const cities = parts.filter(p => p.kind === 'city').map(p => ({ part: p, ...city(p) }));
  const roads = parts.filter(p => p.kind === 'road').map(p => road(kind, p));
  const hub = roads.length > 2;
  const church = parts.some(p => p.kind === 'monastery') ? spotOf(kind) : null;
  const stands = STANDS[kind];
  g.save();
  g.translate(x0, y0);
  g.scale(size, size);
  g.beginPath();
  g.rect(0, 0, 1, 1);
  g.clip();
  g.lineJoin = g.lineCap = 'round';
  g.fillStyle = FIELD;
  g.fillRect(0, 0, 1, 1);
  // Fields: uneven washes that stay away from the edges, short strokes of the pen, and strips of worked land
  for (let i = 0; i < 24; i++) {
    const x = 0.14 + r() * 0.72;
    const y = 0.14 + r() * 0.72;
    const s = 0.05 + r() * 0.08;
    for (const k of [1, 0.75, 0.5]) {
      g.fillStyle = i % 2 ? 'rgb(166 178 116 / 13%)' : 'rgb(98 122 72 / 13%)';
      g.beginPath();
      g.ellipse(x, y, s * k, s * k * 0.6, i, 0, TAU);
      g.fill();
    }
  }
  const free = ([x, y]: P, far: number, edge = far) =>
    x > edge &&
    y > edge &&
    x < 1 - edge &&
    y < 1 - edge &&
    roads.every(w => near([x, y], w) > ROAD + far) &&
    cities.every(t => !inside([x, y], t.ground) && t.walls.every(w => near([x, y], w) > far + 0.02)) &&
    (!church || Math.abs(x - church[0]) > 0.28 + far || y - church[1] > 0.22 + far || church[1] - y > 0.28 + far) &&
    (!hub || Math.hypot(x - 0.5, y - 0.5) > 0.12 + far);
  const strips: P[] = [];
  const lot = 0.3;
  for (const [far, most] of [
    [0.17, 2],
    [0.115, 3],
  ])
    for (let i = 0; i < 300 && strips.length < most; i++) {
      const p: P = [0.13 + r() * 0.74, 0.13 + r() * 0.74];
      const a = pick([-0.3, -0.12, 0.16, 0.34], r);
      const k = far / 0.17;
      if (!free(p, far, 0.13 + (k - 0.67) * 0.1) || strips.some(q => Math.hypot(q[0] - p[0], q[1] - p[1]) < lot * 1.02))
        continue;
      strips.push(p);
      lots(g, p, 0.27 * k, 0.17 * k, a, r);
    }
  for (let i = 0; i < 90; i++) {
    const x = r();
    const y = r();
    const s = 0.006 + r() * 0.006;
    if (strips.some(q => Math.hypot(q[0] - x, q[1] - y) < 0.17)) continue;
    g.strokeStyle = 'rgb(84 67 47 / 38%)';
    g.lineWidth = 0.0026;
    for (const k of [-1, 0, 1]) {
      g.beginPath();
      g.moveTo(x + k * 0.005, y);
      g.lineTo(x + k * 0.0085, y - s * (k ? 0.8 : 1.2));
      g.stroke();
    }
  }
  // Roads: pale earth between two lines of ink, with the tracks of wheels
  for (const [wide, color] of [
    [ROAD * 2 + 0.024, INK],
    [ROAD * 2, '#eadfbf'],
  ] as [number, string][]) {
    g.strokeStyle = color;
    g.lineWidth = wide;
    g.lineCap = 'butt';
    for (const w of roads) {
      trace(g, w);
      g.stroke();
    }
    if (hub) {
      g.fillStyle = color;
      g.beginPath();
      g.arc(0.5, 0.5, 0.045 + wide / 2, 0, TAU);
      g.fill();
    }
  }
  g.save();
  g.globalCompositeOperation = 'multiply';
  g.strokeStyle = 'rgb(190 168 128 / 55%)';
  g.lineWidth = ROAD * 0.95;
  for (const w of roads) {
    trace(g, w);
    g.stroke();
  }
  g.strokeStyle = 'rgb(236 226 200)';
  g.restore();
  g.strokeStyle = 'rgb(226 214 184 / 90%)';
  g.lineWidth = ROAD * 0.62;
  for (const w of roads) {
    trace(g, w);
    g.stroke();
  }
  g.lineCap = 'round';
  if (hub) {
    g.fillStyle = '#e2d6b8';
    g.beginPath();
    g.arc(0.5, 0.5, 0.075, 0, TAU);
    g.fill();
    g.fillStyle = '#cfc1a1';
    g.strokeStyle = INK;
    g.lineWidth = 0.007;
    g.beginPath();
    g.arc(0.5, 0.5, 0.042, 0, TAU);
    g.fill();
    g.stroke();
    g.fillStyle = LEAD;
    g.lineWidth = 0.004;
    g.beginPath();
    g.arc(0.5, 0.5, 0.028, 0, TAU);
    g.fill();
    g.stroke();
  } // a well ends every road that meets here
  for (const { part, walls, ground } of cities) {
    trace(g, ground, true);
    g.fillStyle = '#d9b45f';
    g.fill();
    const i = parts.indexOf(part);
    const stand = stands[i];
    const sign: P | null = part.shield ? shieldAt(ground, stand) : null;
    const all: { at: P; what: number }[] = [];
    let big = 0;
    g.fillStyle = '#ead08c';
    g.strokeStyle = 'rgb(84 60 30 / 55%)';
    g.lineWidth = 0.004;
    g.beginPath();
    g.ellipse(stand[0], stand[1], 0.115, 0.095, 0, 0, TAU);
    g.fill();
    g.stroke();
    // Only a few buildings, large enough to be seen from a chair, with open sand around them (owner)
    const n = part.ports.length;
    const most = [0, 3, 6, 7, 9][n];
    for (let k = 0; k < 6000 && all.length < most; k++) {
      const p: P = [r(), r()];
      const what = big < (n > 1 ? (n > 3 ? 2 : 1) : 0) && k < 2500 ? (big % 2 ? 2 : 1) : 0;
      const tall = what === 1 ? 0.3 : what ? 0.24 : 0.1;
      const wide = what === 1 ? 0.115 : 0.05;
      if (
        (n > 1 && !big && k < 2500 && !what) ||
        !inside(p, ground) ||
        p[0] < wide + 0.025 ||
        p[0] > 0.975 - wide ||
        p[1] < tall + 0.02 ||
        p[1] > 0.965 ||
        !inside([p[0], p[1] - tall], ground) ||
        walls.some(q =>
          [-wide, 0, wide].some(a =>
            [0, 0.05, 0.1, ...(what ? [0.15, 0.2] : [])].some(
              h => near([p[0] + a, p[1] - h], q) < (n > 1 ? 0.05 : 0.036),
            ),
          ),
        ) ||
        Math.hypot(p[0] - stand[0], (p[1] - 0.05 - stand[1]) * 0.95) < (what ? 0.24 : n > 1 ? 0.18 : 0.145) ||
        (sign &&
          Math.abs(p[0] - sign[0]) < (what ? 0.2 : 0.15) &&
          p[1] - sign[1] > -0.1 &&
          p[1] - sign[1] < (what ? 0.38 : 0.22)) ||
        all.some(
          q =>
            Math.abs(q.at[0] - p[0]) < (what || q.what ? 0.19 : 0.16) &&
            Math.abs(q.at[1] - p[1]) < ((q.at[1] > p[1] ? q.what : what) ? 0.33 : what || q.what ? 0.14 : 0.13),
        )
      )
        continue;
      if (what) big++;
      all.push({ at: p, what });
    }
    all.sort((a, b) => a.at[1] - b.at[1]);
    for (const {
      at: [x, y],
      what,
    } of all)
      if (what === 1) {
        g.save();
        g.translate(x, y);
        g.scale(2.1, 2.1);
        g.translate(-x, -y);
        fill(g, PLASTER[1], [
          [x - 0.05, y],
          [x - 0.05, y - 0.055],
          [x + 0.05, y - 0.055],
          [x + 0.05, y],
        ]);
        for (const k of [-0.03, 0, 0.03]) opening(g, x + k, y - 0.036, 0.012, k ? 0.02 : 0.036);
        dome(g, x, y - 0.052, 0.08);
        g.restore();
      } else if (what === 2) tower(g, x, y, 0.05, 0.17);
      else house(g, x, y, 0.095 + r() * 0.018, r);
    if (sign) shield(g, sign);
    // The wall with its battlements, and round towers on it
    for (const w of walls) {
      g.lineCap = 'butt';
      g.save();
      g.translate(0.007, 0.009);
      g.strokeStyle = 'rgb(84 67 47 / 28%)';
      g.lineWidth = 0.042;
      trace(g, w);
      g.stroke();
      g.restore();
      for (const [wide, c] of [
        [0.074, INK],
        [0.055, '#c3bfb4'],
      ] as [number, string][]) {
        g.strokeStyle = c;
        g.lineWidth = wide;
        trace(g, w);
        g.stroke();
      }
      g.strokeStyle = 'rgb(84 67 47 / 75%)';
      g.lineWidth = 0.055;
      g.setLineDash([0.0042, 0.0165]);
      trace(g, w);
      g.stroke();
      g.setLineDash([]);
      g.strokeStyle = '#96928a';
      g.lineWidth = 0.013;
      trace(g, w);
      g.stroke();
      g.lineCap = 'round';
      for (const k of [6, 18]) {
        const [x, y] = w[k];
        g.fillStyle = 'rgb(84 67 47 / 28%)';
        g.beginPath();
        g.arc(x + 0.01, y + 0.012, 0.031, 0, TAU);
        g.fill();
        g.fillStyle = '#d3c7ad';
        g.strokeStyle = INK;
        g.lineWidth = 0.0055;
        g.beginPath();
        g.arc(x, y, 0.031, 0, TAU);
        g.fill();
        g.stroke();
        g.fillStyle = CLAY[1];
        g.lineWidth = 0.0035;
        g.beginPath();
        g.arc(x, y, 0.0215, 0, TAU);
        g.fill();
        g.stroke();
        g.lineWidth = 0.0025;
        for (let q = 0; q < 10; q++) {
          const a = (q / 10) * TAU;
          g.beginPath();
          g.moveTo(x, y);
          g.lineTo(x + Math.cos(a) * 0.0215, y + Math.sin(a) * 0.0215);
          g.stroke();
        }
      }
    }
  }
  parts.forEach(p => {
    if (p.kind !== 'road' || p.ports.length > 1 || hub || church) return;
    const w = road(kind, p);
    const [x, y] = w[w.length - 1];
    g.save();
    g.translate(x, y);
    g.rotate((p.ports[0] * Math.PI) / 2);
    g.fillStyle = '#d3c7ad';
    g.strokeStyle = INK;
    g.lineWidth = 0.0055;
    g.fillRect(-0.072, -0.034, 0.144, 0.052);
    g.strokeRect(-0.072, -0.034, 0.144, 0.052);
    g.fillStyle = '#6b5641';
    g.fillRect(-0.034, -0.034, 0.068, 0.052);
    g.strokeRect(-0.034, -0.034, 0.068, 0.052);
    g.restore();
  });
  if (church) {
    const [x, y] = church;
    g.save();
    g.translate(x, y);
    g.scale(1.4, 1.4);
    g.translate(-x, -y);
    monastery(g, church);
    g.restore();
  }
  const trees: P[] = [];
  const clear = (p: P) => strips.every(q => Math.abs(q[0] - p[0]) > 0.15 || Math.abs(q[1] - p[1]) > 0.125);
  for (let i = 0; i < 400 && trees.length < 13; i++) {
    const p: P = [r(), r()];
    if (
      !free(p, 0.035, 0.05) ||
      (i < 330 && !clear(p)) ||
      !free([p[0], p[1] - 0.05], 0.015, 0.02) ||
      trees.some(q => Math.hypot(q[0] - p[0], q[1] - p[1]) < 0.045) ||
      stands.some((s, k) => parts[k].kind === 'field' && Math.hypot(s[0] - p[0], s[1] - p[1] + 0.02) < 0.15)
    )
      continue;
    trees.push(p);
  }
  trees.sort((a, b) => a[1] - b[1]);
  for (const p of trees) tree(g, ...p, 0.015 + r() * 0.007, r);
  // The grain of old paper, the same strength everywhere, so that no edge shows
  for (let i = 0; i < 1500; i++) {
    g.fillStyle = i % 2 ? 'rgb(84 67 47 / 11%)' : 'rgb(250 242 220 / 13%)';
    g.fillRect(r(), r(), 0.004 + r() * 0.006, 0.0026);
  }
  g.restore();
}
/** Beside the place for the meeple, inside the city. */
function shieldAt(ground: P[], [x, y]: P): P {
  let best: P = [x, y];
  let most = -1;
  for (let i = 0.12; i < 0.9; i += 0.02)
    for (let j = 0.12; j < 0.9; j += 0.02) {
      const p: P = [i, j];
      if (!inside(p, ground)) continue;
      const d = Math.min(near(p, ground), Math.hypot(i - x, j - y) * 0.62, i, j, 1 - i, 1 - j);
      if (d > most) {
        most = d;
        best = p;
      }
    }
  return best;
}
/** The back of every tile: knots of gold line on dark green leather, like a bookbinding, around a rosette. */
export function back(g: G, x0: number, y0: number, size: number) {
  g.save();
  g.translate(x0, y0);
  g.scale(size, size);
  g.fillStyle = '#3f4a3c';
  g.fillRect(0, 0, 1, 1);
  g.strokeStyle = '#b99a5c';
  for (const [k, w] of [
    [0.07, 0.011],
    [0.1, 0.005],
    [0.2, 0.008],
  ]) {
    g.lineWidth = w;
    g.strokeRect(k, k, 1 - 2 * k, 1 - 2 * k);
  }
  g.lineWidth = 0.007;
  for (let s = 0; s < 4; s++)
    for (let i = 0; i < 6; i++) {
      g.save();
      g.translate(0.5, 0.5);
      g.rotate((s * Math.PI) / 2);
      g.beginPath();
      g.arc(-0.29 + i * 0.116, -0.35, 0.041, 0, TAU);
      g.stroke();
      g.restore();
    }
  for (let i = 0; i < 16; i++) {
    g.save();
    g.translate(0.5, 0.5);
    g.rotate((i * TAU) / 16);
    g.beginPath();
    g.ellipse(0, -0.13, 0.034, 0.12, 0, 0, TAU);
    g.stroke();
    g.restore();
  }
  g.fillStyle = '#b99a5c';
  g.beginPath();
  g.arc(0.5, 0.5, 0.036, 0, TAU);
  g.fill();
  g.restore();
}
