// The pictures of the train game, all our own and painted by code, like the wall map in the waiting room of an old station: a cream country with inked rivers and hills, a deep green frame, and colored lines.
// Every color is also a load with a shape of its own, on the cards and on the lines, so that nobody has to tell colors apart: apples, pumpkins, corn, timber, fish, grapes, coal, and milk. The engine goes with all.
import { ANY, CITIES, NAME, ROUTES, TICKETS } from '../../server/rails.ts';
import { BOARD, CAR, DOT, LONG, SLOTS, spot, TOWNS } from './layout.ts';

type G = CanvasRenderingContext2D;
export const COLOR = [
    '#b8322a',
    '#de7a1f',
    '#e3bb2c',
    '#3d8a48',
    '#2f6fae',
    '#80479a',
    '#34323a',
    '#f4efe2',
    '#b7ab93',
  ],
  LOADS = ['Apples', 'Pumpkins', 'Corn', 'Timber', 'Fish', 'Grapes', 'Coal', 'Milk', 'Engine'],
  WORDS = ['red', 'orange', 'yellow', 'green', 'blue', 'purple', 'black', 'white', 'any color'];
const INK = '#2f3a36';
const LAND = '#eadfc2';
const SEA = '#a9c3bd';
const FRAME = '#27463d';
const GOLD = '#c9a45a';
const TAU = Math.PI * 2;
export const dice = (seed: number) => {
  let s = seed * 7919 + 13;
  return () => (s = (s * 48271) % 2147483647) / 2147483647;
};
const dark = (c: number) => (c === 7 || c === 2 || c === ANY ? '#4b4438' : '#fff8e6');

/** The sign of a load, one unit high around the middle. */
export function sign(g: G, c: number, x: number, y: number, size: number, ink = dark(c)) {
  g.save();
  g.translate(x, y);
  g.scale(size, size);
  g.fillStyle = g.strokeStyle = ink;
  g.lineWidth = 0.1;
  g.lineCap = g.lineJoin = 'round';
  const dot = (a: number, b: number, r: number) => {
    g.beginPath();
    g.arc(a, b, r, 0, TAU);
    g.fill();
  };
  const path = (p: number[][], fill = true) => {
    g.beginPath();
    for (const [a, b] of p) g.lineTo(a, b);
    g.closePath();
    if (fill) g.fill();
    else g.stroke();
  };
  if (c === 0) {
    dot(-0.15, 0.08, 0.27);
    dot(0.15, 0.08, 0.27);
    g.beginPath();
    g.moveTo(0, -0.14);
    g.quadraticCurveTo(0.02, -0.36, 0.17, -0.44);
    g.stroke();
  } else if (c === 1) {
    for (const [a, w] of [
      [-0.24, 0.17],
      [0.24, 0.17],
      [0, 0.2],
    ]) {
      g.beginPath();
      g.ellipse(a, 0.09, w, 0.31, 0, 0, TAU);
      g.fill();
    }
    g.beginPath();
    g.moveTo(0, -0.2);
    g.lineTo(0.07, -0.42);
    g.stroke();
  } else if (c === 2) {
    g.beginPath();
    g.ellipse(0, -0.08, 0.15, 0.38, 0, 0, TAU);
    g.fill();
    for (const s of [-1, 1]) {
      g.beginPath();
      g.moveTo(0, 0.46);
      g.quadraticCurveTo(s * 0.42, 0.3, s * 0.32, -0.12);
      g.quadraticCurveTo(s * 0.18, 0.2, 0, 0.46);
      g.fill();
    }
  } else if (c === 3) {
    path([
      [0, -0.47],
      [0.24, -0.1],
      [-0.24, -0.1],
    ]);
    path([
      [0, -0.24],
      [0.34, 0.25],
      [-0.34, 0.25],
    ]);
    g.fillRect(-0.06, 0.2, 0.12, 0.26);
  } else if (c === 4) {
    g.beginPath();
    g.moveTo(-0.44, 0);
    g.quadraticCurveTo(-0.08, -0.42, 0.24, 0);
    g.quadraticCurveTo(-0.08, 0.42, -0.44, 0);
    g.fill();
    path([
      [0.16, 0],
      [0.45, -0.26],
      [0.45, 0.26],
    ]);
  } else if (c === 5) {
    for (const [a, b] of [
      [-0.24, -0.14],
      [0, -0.14],
      [0.24, -0.14],
      [-0.12, 0.08],
      [0.12, 0.08],
      [0, 0.3],
    ])
      dot(a, b, 0.135);
    g.beginPath();
    g.moveTo(0, -0.2);
    g.lineTo(0.05, -0.45);
    g.stroke();
  } else if (c === 6)
    path([
      [-0.42, 0.1],
      [-0.2, -0.32],
      [0.16, -0.38],
      [0.42, -0.04],
      [0.28, 0.34],
      [-0.2, 0.36],
    ]);
  else if (c === 7) {
    g.fillRect(-0.12, -0.46, 0.24, 0.12);
    path([
      [-0.1, -0.3],
      [0.1, -0.3],
      [0.22, -0.08],
      [0.22, 0.45],
      [-0.22, 0.45],
      [-0.22, -0.08],
    ]);
  } else {
    g.fillRect(-0.42, -0.12, 0.56, 0.28);
    g.fillRect(0.1, -0.36, 0.3, 0.52);
    g.fillRect(-0.34, -0.36, 0.13, 0.26);
    for (const a of [-0.26, 0.02, 0.28]) dot(a, 0.28, 0.13);
  }
  g.restore();
}

/** The shape of the country, as places in degrees: coast and borders, simple enough for a board. */
const COAST: [number, number][] = [
  [48.4, -124.7],
  [48.1, -123],
  [47.2, -122.6],
  [48.4, -122.5],
  [49, -122.8],
  [49, -119],
  [49, -114],
  [49, -109],
  [49, -104],
  [49, -99],
  [49, -95.2],
  [49.35, -95.1],
  [48.6, -93.5],
  [48.1, -91],
  [48, -89.6],
  [47.2, -91.3],
  [46.7, -92.1],
  [46.9, -90.8],
  [46.6, -90.4],
  [47.45, -88],
  [46.6, -87.4],
  [46.6, -85.2],
  [46.4, -84.4],
  [46, -83.8],
  [45.9, -84.8],
  [45.9, -86.4],
  [45, -87.6],
  [44.6, -88],
  [45.2, -87],
  [43.8, -87.7],
  [42.5, -87.8],
  [41.7, -87.4],
  [42, -86.6],
  [43.4, -86.5],
  [44.8, -86.1],
  [45.7, -84.9],
  [45, -83.4],
  [44, -83.4],
  [43.7, -83.9],
  [44, -82.8],
  [43, -82.4],
  [42, -83.2],
  [41.5, -82.7],
  [41.9, -80.9],
  [42.8, -78.9],
  [43.3, -79],
  [43.3, -76.6],
  [44.2, -76.2],
  [45, -74.8],
  [45, -71.5],
  [45.4, -70.8],
  [47.4, -69.2],
  [47.1, -67.9],
  [45.7, -67.8],
  [44.8, -67],
  [44.3, -68.6],
  [43.7, -70.1],
  [42.8, -70.8],
  [42.2, -70.9],
  [41.8, -70.5],
  [42.05, -70.1],
  [41.6, -70],
  [41.5, -71.3],
  [41.2, -72.9],
  [41.05, -72],
  [40.6, -73.8],
  [39.6, -74.2],
  [39, -74.9],
  [39.5, -75.5],
  [38.5, -75.1],
  [37.2, -75.9],
  [38.3, -76.2],
  [39.2, -76.3],
  [38, -76.4],
  [37, -76.3],
  [36.2, -75.8],
  [35.2, -75.6],
  [34.6, -76.6],
  [33.9, -78],
  [33, -79.4],
  [32, -80.9],
  [30.7, -81.4],
  [28.5, -80.5],
  [26.8, -80],
  [25.3, -80.4],
  [25.2, -81.1],
  [26.6, -82.2],
  [27.8, -82.8],
  [29.1, -83],
  [30.1, -84.2],
  [29.7, -85.3],
  [30.4, -86.6],
  [30.3, -88.1],
  [30.3, -89.4],
  [29.1, -89.3],
  [29.2, -90.8],
  [29.6, -92.2],
  [29.7, -93.9],
  [28.7, -95.7],
  [27.6, -97.3],
  [25.9, -97.2],
  [26.4, -99.1],
  [27.6, -99.6],
  [29.7, -101.4],
  [29, -103.2],
  [30.6, -105],
  [31.8, -106.5],
  [31.8, -108.2],
  [31.3, -108.2],
  [31.3, -111],
  [32.5, -114.8],
  [32.5, -117.1],
  [33.7, -118.3],
  [34.4, -120.5],
  [36.3, -121.9],
  [37.8, -122.5],
  [39, -123.7],
  [40.4, -124.4],
  [42.8, -124.5],
  [46.2, -124],
];
const RIVERS: [number, number][][] = [
  [
    [47.2, -95.2],
    [45, -93.2],
    [43.5, -91.2],
    [41.5, -90.6],
    [38.8, -90.1],
    [36.6, -89.4],
    [35.1, -90.1],
    [32.4, -91],
    [30.4, -91.2],
    [29.2, -89.4],
  ],
  [
    [45.9, -111.5],
    [47.8, -110.6],
    [48, -104],
    [46.8, -100.8],
    [43, -98.5],
    [41.2, -95.9],
    [39.1, -94.6],
    [38.8, -90.2],
  ],
  [
    [40.4, -80],
    [38.4, -82.4],
    [39.1, -84.5],
    [37.9, -87.5],
    [37, -89.1],
  ],
  [
    [40.2, -105.8],
    [39.1, -108.6],
    [37, -111.2],
    [36.1, -112.1],
    [36, -114.7],
    [32.6, -114.8],
  ],
  [
    [37.8, -106.9],
    [35.1, -106.7],
    [31.8, -106.5],
    [29.6, -104.4],
    [29.8, -101.5],
    [27.5, -99.5],
    [25.9, -97.2],
  ],
  [
    [48.9, -118],
    [47.8, -119.6],
    [45.9, -119.2],
    [45.6, -121.5],
    [46.2, -123.9],
  ],
];
const HILLS: [number, number, number, number][] = [
  [48.3, -114.4, 5, 1],
  [46, -113.6, 7, 1],
  [44.2, -110.2, 7, 1.15],
  [41.8, -110.2, 4, 0.9],
  [39.4, -106.6, 7, 1.2],
  [37.2, -106.6, 4, 1],
  [34.1, -108.4, 4, 0.8],
  [47, -121.4, 4, 1.05],
  [44, -121.6, 4, 0.9],
  [38, -119.2, 6, 1.05],
  [36.2, -118.2, 3, 0.9],
  [38.9, -115.6, 5, 0.7],
  [37.6, -81.3, 5, 0.75],
  [40.6, -78.2, 4, 0.7],
  [44.1, -71.9, 3, 0.75],
];
const WOODS: [number, number, number][] = [
  [47.6, -94.4, 8],
  [45.6, -90, 7],
  [46.3, -86.2, 4],
  [45.6, -69.2, 7],
  [34.6, -93.6, 6],
  [31.6, -83.6, 7],
  [32.6, -89.4, 6],
  [42.4, -122.6, 5],
  [44.6, -84.6, 5],
];

const smooth = (g: G, p: number[][]) => {
  g.moveTo(p[0][0], p[0][1]);
  for (let i = 1; i < p.length - 1; i++)
    g.quadraticCurveTo(p[i][0], p[i][1], (p[i][0] + p[i + 1][0]) / 2, (p[i][1] + p[i + 1][1]) / 2);
  g.lineTo(...(p[p.length - 1] as [number, number]));
};
/** A little way from one point to the next one. */
const toward = (a: number[], b: number[], far: number): [number, number] => {
  const w = Math.min(0.5, far / Math.hypot(b[0] - a[0], b[1] - a[1]));
  return [a[0] + (b[0] - a[0]) * w, a[1] + (b[1] - a[1]) * w];
};
/** Letters with a rim, so that they can be read over lines. */
const letters = (g: G, t: string, x: number, y: number, size: number, rim = LAND) => {
  g.font = `600 ${size}px "Suburbia Text", "Arial Narrow", sans-serif`;
  g.textBaseline = 'middle';
  g.lineJoin = 'round';
  g.strokeStyle = rim;
  g.lineWidth = size * 0.34;
  g.strokeText(t, x, y);
  g.fillStyle = INK;
  g.fillText(t, x, y);
};
/** Where the name of a town has most room: beside it, away from its lines, other towns, and names that are written already. The towns with the most lines choose first. */
export const NAMES: [number, number, CanvasTextAlign][] = (() => {
  const all: [number, number, CanvasTextAlign][] = TOWNS.map(([x, y]) => [x, y, 'left']);
  const taken: number[][] = [];
  const lines = TOWNS.map((_, i) => ROUTES.filter(r => r[0] === i || r[1] === i).length);
  for (const i of TOWNS.map((_, i) => i).sort((a, b) => lines[b] - lines[a])) {
    const [x, y] = TOWNS[i];
    const wide = CITIES[i][0].length * 0.0052 + 0.002;
    const high = 0.0115;
    let best = Infinity;
    for (let a = 0; a < 24; a++)
      for (const far of [0, 0.004, 0.009]) {
        const c = Math.cos((a / 24) * TAU);
        const n = Math.sin((a / 24) * TAU);
        const mx = x + c * (wide / 2 + 0.0085 + far);
        const my = y + n * (high / 2 + 0.0085 + far);
        const l = mx - wide / 2;
        const r = mx + wide / 2;
        const u = my - high / 2;
        const d = my + high / 2;
        let cost = far * 60 + Math.abs(n) * 0.2;
        SLOTS.forEach((q, k) => {
          for (const s of q)
            for (const e of [-0.45, -0.22, 0, 0.22, 0.45]) {
              const p = s.x + Math.cos(s.turn) * e * LONG[k];
              const o = s.y + Math.sin(s.turn) * e * LONG[k];
              if (p > l - 0.004 && p < r + 0.004 && o > u - 0.004 && o < d + 0.004) cost++;
            }
        });
        TOWNS.forEach(([p, o]) => {
          if (p > l - DOT && p < r + DOT && o > u - DOT && o < d + DOT) cost += 9;
        });
        for (const t of Object.values(taken))
          if (t !== taken[i]) {
            const [p, o, q, m] = t;
            if (l < q + 0.003 && r > p - 0.003 && u < m + 0.002 && d > o - 0.002) cost += 12;
          }
        if (l < -BOARD[0] / 2 + 0.022 || r > BOARD[0] / 2 - 0.022) cost += 30;
        if (cost < best) {
          best = cost;
          all[i] = [mx, my, 'center'];
          taken[i] = [l, u, r, d];
        }
      }
  }
  return all;
})();

/** The board, w pixels wide. */
export function board(g: G, w: number) {
  const k = w / BOARD[0];
  const h = BOARD[1] * k;
  const X = (x: number) => (x + BOARD[0] / 2) * k;
  const Y = (y: number) => (y + BOARD[1] / 2) * k;
  const S = (p: [number, number]): [number, number] => {
    const [x, y] = spot(...p);
    return [X(x), Y(y)];
  };
  const r = dice(11);
  const mm = k / 1000;
  g.fillStyle = SEA;
  g.fillRect(0, 0, w, h);
  g.strokeStyle = 'rgb(255 255 255 / 22%)';
  g.lineWidth = 0.5 * mm;
  for (let y = 0; y < h; y += 6 * mm) {
    g.beginPath();
    for (let x = 0; x <= w; x += 4 * mm) g.lineTo(x, y + Math.sin(x / mm / 11 + y) * 0.8 * mm);
    g.stroke();
  }
  const coast = COAST.map(S);
  const land = () => {
    g.beginPath();
    coast.forEach((a, i) => {
      const b = coast[(i + 1) % coast.length];
      const d = Math.hypot(b[0] - a[0], b[1] - a[1]);
      const w = Math.min(0.5, (3 * mm) / d);
      g.lineTo(a[0] + (b[0] - a[0]) * w, a[1] + (b[1] - a[1]) * w);
      g.lineTo(b[0] - (b[0] - a[0]) * w, b[1] - (b[1] - a[1]) * w);
      g.quadraticCurveTo(b[0], b[1], ...toward(b, coast[(i + 2) % coast.length], 3 * mm));
    });
    g.closePath();
  };
  for (const [wide, see] of [
    [13, 10],
    [8, 16],
    [4, 26],
  ]) {
    g.strokeStyle = `rgb(244 236 214 / ${see}%)`;
    g.lineWidth = wide * mm;
    g.lineJoin = 'round';
    land();
    g.stroke();
  }
  // The neighbors to the north and south, paler
  g.save();
  g.fillStyle = '#d6d2b8';
  g.globalAlpha = 0.8;
  g.beginPath();
  for (const p of [
    [48.6, -123],
    [48.4, -110],
    [48.4, -95.2],
    [47.9, -91],
    [48.2, -88.6],
    [48.6, -86.4],
    [46.6, -84.4],
    [46, -83.6],
    [45, -80.6],
    [43.2, -81.7],
    [42.3, -82.6],
    [42.7, -80.2],
    [43, -79.1],
    [43.6, -79.5],
    [44, -77.2],
    [44.6, -75.4],
    [44.6, -71.5],
    [46.8, -69.2],
    [46.8, -67.9],
    [45.2, -67],
    [45.2, -64],
    [46, -60],
    [56, -52],
    [64, -96],
    [56, -140],
  ] as [number, number][])
    g.lineTo(...S(p));
  g.closePath();
  g.fill();
  g.beginPath();
  for (const p of [
    [32.7, -117.1],
    [32.9, -114.8],
    [31.8, -111],
    [31.8, -108.2],
    [32, -106.4],
    [31, -104.6],
    [29.4, -103],
    [30, -101.3],
    [27.9, -99.2],
    [26, -97.3],
    [21, -97.4],
    [18, -106],
    [23, -110],
    [28, -115],
  ] as [number, number][])
    g.lineTo(...S(p));
  g.closePath();
  g.fill();
  g.restore();
  g.fillStyle = LAND;
  land();
  g.fill();
  g.save();
  land();
  g.clip();
  for (let i = 0; i < 5200; i++) {
    g.fillStyle = r() < 0.5 ? 'rgb(150 126 84 / 9%)' : 'rgb(255 250 232 / 22%)';
    g.fillRect(r() * w, r() * h, (0.4 + r() * 1.6) * mm, 0.35 * mm);
  }
  for (const [a, b, wide, c] of [
    [40, -112, 150, '#d9b98a'],
    [35, -106, 120, '#dcb589'],
    [38, -82, 110, '#c2cb9c'],
    [46, -90, 110, '#bfca9f'],
    [46, -121, 80, '#b5c59c'],
    [32, -85, 110, '#cbcf9d'],
    [41, -98, 130, '#e8d79f'],
  ] as [number, number, number, string][]) {
    const [x, y] = S([a, b]);
    const q = g.createRadialGradient(x, y, 0, x, y, wide * mm);
    q.addColorStop(0, `${c}aa`);
    q.addColorStop(1, `${c}00`);
    g.fillStyle = q;
    g.fillRect(0, 0, w, h);
  }
  g.strokeStyle = '#7fa5a3';
  g.lineCap = 'round';
  for (const v of RIVERS) {
    g.lineWidth = 0.9 * mm;
    g.beginPath();
    smooth(g, v.map(S));
    g.stroke();
  }
  g.restore();
  g.strokeStyle = INK;
  g.lineWidth = 0.7 * mm;
  land();
  g.stroke();
  const [sx, sy] = S([41.2, -112.6]);
  g.fillStyle = SEA;
  g.strokeStyle = INK;
  g.lineWidth = 0.4 * mm;
  g.beginPath();
  g.ellipse(sx, sy, 3 * mm, 5 * mm, -0.3, 0, TAU);
  g.fill();
  g.stroke();
  const clear = (x: number, y: number, far: number) =>
    SLOTS.every(all => all.every(s => Math.hypot(X(s.x) - x, Y(s.y) - y) > far * mm)) &&
    TOWNS.every(([a, b]) => Math.hypot(X(a) - x, Y(b) - y) > far * mm) &&
    NAMES.every(([a, b, how], i) => {
      const wide = CITIES[i][0].length * 5.4 * mm;
      const l = X(a) - (how === 'right' ? wide : how === 'center' ? wide / 2 : 0);
      return x < l - 7 * mm || x > l + wide + 7 * mm || Math.abs(Y(b) - y) > 11 * mm;
    });
  const things: { x: number; y: number; s: number; hill: boolean }[] = [];
  const strew = (a: number, b: number, n: number, s: number, hill: boolean) => {
    const [x, y] = S([a, b]);
    for (let i = 0, t = 0; i < n && t < 90; t++) {
      const q = { x: x + (r() - 0.5) * 74 * mm, y: y + (r() - 0.5) * 54 * mm, s: s * (0.8 + r() * 0.4) * mm, hill };
      if (
        clear(q.x, q.y, hill ? 13 : 9) &&
        things.every(o => Math.hypot(o.x - q.x, (o.y - q.y) * 1.5) > (hill ? 10 : 6) * mm)
      ) {
        things.push(q);
        i++;
      }
    }
  };
  for (const [a, b, n, s] of HILLS) strew(a, b, n, s, true);
  for (const [a, b, n] of WOODS) strew(a, b, n, 1, false);
  for (const { x, y, s, hill } of things.sort((a, b) => a.y - b.y)) {
    g.strokeStyle = INK;
    g.lineWidth = 0.45 * mm;
    if (hill) {
      g.fillStyle = '#e2cfa3';
      g.beginPath();
      g.moveTo(x - 8 * s, y + 5 * s);
      g.quadraticCurveTo(x - 3 * s, y - 1 * s, x, y - 6 * s);
      g.quadraticCurveTo(x + 3 * s, y, x + 8 * s, y + 5 * s);
      g.fill();
      g.stroke();
      g.fillStyle = 'rgb(96 78 56 / 40%)';
      g.beginPath();
      g.moveTo(x, y - 6 * s);
      g.quadraticCurveTo(x + 3 * s, y, x + 8 * s, y + 5 * s);
      g.lineTo(x + 1.5 * s, y + 5 * s);
      g.lineTo(x + 0.6 * s, y);
      g.fill();
    } else {
      g.fillStyle = '#7f9a6a';
      g.beginPath();
      g.moveTo(x, y - 5 * s);
      g.lineTo(x + 2.6 * s, y + 2.4 * s);
      g.lineTo(x - 2.6 * s, y + 2.4 * s);
      g.closePath();
      g.fill();
      g.stroke();
      g.beginPath();
      g.moveTo(x, y + 2.4 * s);
      g.lineTo(x, y + 4 * s);
      g.stroke();
    }
  }
  // The lines: a bed of ballast, and a colored field with the sign of its load for every car
  ROUTES.forEach(([, , , c], i) =>
    SLOTS[i].forEach(s => {
      const a = LONG[i] * k;
      const b = CAR[1] * k;
      g.save();
      g.translate(X(s.x), Y(s.y));
      g.rotate(s.turn);
      g.fillStyle = 'rgb(47 58 54 / 85%)';
      g.beginPath();
      g.roundRect(-a / 2 - 0.7 * mm, -b / 2 - 0.7 * mm, a + 1.4 * mm, b + 1.4 * mm, 1.6 * mm);
      g.fill();
      g.fillStyle = COLOR[c];
      g.beginPath();
      g.roundRect(-a / 2, -b / 2, a, b, 1.1 * mm);
      g.fill();
      g.strokeStyle = 'rgb(255 255 255 / 34%)';
      g.lineWidth = 0.4 * mm;
      g.beginPath();
      g.moveTo(-a / 2 + 1.5 * mm, -b / 2 + 1 * mm);
      g.lineTo(a / 2 - 1.5 * mm, -b / 2 + 1 * mm);
      g.stroke();
      if (c !== ANY) {
        if (Math.cos(s.turn) < 0) g.rotate(Math.PI);
        sign(g, c, 0, 0, 6.6 * mm);
      } else {
        g.fillStyle = 'rgb(75 68 56 / 45%)';
        for (const q of [-0.25, 0, 0.25]) g.fillRect(q * a - 0.5 * mm, -b * 0.3, 1 * mm, b * 0.6);
      }
      g.restore();
    }),
  );
  TOWNS.forEach(([x, y], i) => {
    g.beginPath();
    g.arc(X(x), Y(y), DOT * k, 0, TAU);
    g.fillStyle = INK;
    g.fill();
    g.beginPath();
    g.arc(X(x), Y(y), DOT * k * 0.8, 0, TAU);
    g.fillStyle = '#f7efd9';
    g.fill();
    g.beginPath();
    g.arc(X(x), Y(y), DOT * k * 0.42, 0, TAU);
    g.fillStyle = '#a63c2c';
    g.fill();
    g.textAlign = NAMES[i][2];
    letters(g, CITIES[i][0], X(NAMES[i][0]), Y(NAMES[i][1]), 11.5 * mm);
  });
  // The name of the game in the sea below, and the frame
  const tx = X(-0.33);
  const ty = Y(0.262);
  g.textAlign = 'center';
  g.textBaseline = 'middle';
  g.font = `${40 * mm}px "Suburbia Title", Georgia, serif`;
  g.fillStyle = FRAME;
  g.fillText(NAME, tx, ty);
  g.strokeStyle = FRAME;
  g.lineWidth = 1 * mm;
  const tw = g.measureText(NAME).width / 2;
  for (const e of [-3, 3]) {
    g.beginPath();
    g.moveTo(tx - tw, ty + 27 * mm + e * mm);
    g.lineTo(tx + tw, ty + 27 * mm + e * mm);
    g.stroke();
  }
  g.lineWidth = 1.7 * mm;
  for (let x = tx - tw + 3 * mm; x < tx + tw; x += 6.4 * mm) {
    g.beginPath();
    g.moveTo(x, ty + 22 * mm);
    g.lineTo(x, ty + 32 * mm);
    g.stroke();
  }
  for (const [q, wide, c] of [
    [6, 12, FRAME],
    [13.6, 1.2, GOLD],
    [16.2, 0.6, FRAME],
  ] as [number, number, string][]) {
    g.strokeStyle = c;
    g.lineWidth = wide * mm;
    g.strokeRect(q * mm, q * mm, w - 2 * q * mm, h - 2 * q * mm);
  }
}

/** A card, lying: its load on a colored ground, w pixels wide and w / 1.55 high. */
export const CARD = 1.55;
export function card(g: G, c: number, x: number, y: number, w: number) {
  const h = w / CARD;
  const m = w * 0.045;
  g.save();
  g.translate(x, y);
  g.fillStyle = '#f5ecd6';
  g.beginPath();
  g.roundRect(0, 0, w, h, w * 0.055);
  g.fill();
  g.save();
  g.beginPath();
  g.roundRect(m, m, w - 2 * m, h - 2 * m, w * 0.03);
  g.clip();
  if (c === ANY)
    COLOR.slice(0, 8).forEach((q, i) => {
      g.fillStyle = q;
      g.beginPath();
      g.moveTo(w * (i / 8 - 0.06), h);
      g.lineTo(w * (i / 8 + 0.1), 0);
      g.lineTo(w * (i / 8 + 0.26), 0);
      g.lineTo(w * (i / 8 + 0.1), h);
      g.fill();
    });
  else {
    g.fillStyle = COLOR[c];
    g.fillRect(0, 0, w, h);
    g.fillStyle = 'rgb(255 255 255 / 9%)';
    for (let i = 0; i < 9; i += 2) {
      g.beginPath();
      g.moveTo(w / 2, h * 0.62);
      g.arc(w / 2, h * 0.62, w, (i * TAU) / 18 + Math.PI, ((i + 1) * TAU) / 18 + Math.PI);
      g.fill();
    }
  }
  // A goods wagon with the load on it, or the engine
  const b = h * 0.76;
  const ink = '#26302d';
  g.fillStyle = 'rgb(38 48 45 / 55%)';
  g.fillRect(0, b + h * 0.075, w, h * 0.02);
  for (let i = 0; i < 16; i++) g.fillRect((i * w) / 15.5, b + h * 0.095, w * 0.03, h * 0.035);
  if (c === ANY) {
    g.fillStyle = ink;
    g.fillRect(w * 0.2, h * 0.42, w * 0.42, h * 0.24);
    g.beginPath();
    g.arc(w * 0.2, h * 0.54, h * 0.12, 0, TAU);
    g.fill();
    g.fillRect(w * 0.58, h * 0.24, w * 0.22, h * 0.45);
    g.fillRect(w * 0.55, h * 0.21, w * 0.28, h * 0.05);
    g.fillRect(w * 0.25, h * 0.24, w * 0.06, h * 0.2);
    g.fillRect(w * 0.235, h * 0.21, w * 0.09, h * 0.05);
    g.beginPath();
    g.arc(w * 0.44, h * 0.42, h * 0.07, Math.PI, 0);
    g.fill();
    g.fillStyle = '#f7e7b0';
    g.fillRect(w * 0.63, h * 0.31, w * 0.11, h * 0.14);
    g.fillStyle = ink;
    g.fillRect(w * 0.13, h * 0.65, w * 0.7, h * 0.07);
    for (const [a, r] of [
      [0.24, 0.075],
      [0.4, 0.105],
      [0.55, 0.105],
      [0.71, 0.105],
    ]) {
      g.fillStyle = ink;
      g.beginPath();
      g.arc(w * a, b + h * 0.075 - r * h, r * h, 0, TAU);
      g.fill();
      g.fillStyle = GOLD;
      g.beginPath();
      g.arc(w * a, b + h * 0.075 - r * h, r * h * 0.45, 0, TAU);
      g.fill();
    }
    g.fillStyle = 'rgb(255 255 255 / 72%)';
    for (const [a, d, r] of [
      [0.3, 0.14, 0.05],
      [0.38, 0.1, 0.065],
      [0.48, 0.08, 0.05],
    ]) {
      g.beginPath();
      g.arc(w * a, h * d, h * r, 0, TAU);
      g.fill();
    }
  } else {
    g.save();
    const heap: [number, number][] = [
      [-0.19, 0],
      [-0.065, 0.02],
      [0.065, 0.01],
      [0.19, 0],
      [-0.13, -0.17],
      [0, -0.18],
      [0.13, -0.17],
    ];
    const tint = ['#e2574a', '#f2a04a', '#f6da66', '#6fb073', '#8cb7dd', '#b27fc8', '#17161b', '#ffffff'][c];
    for (const [dx, dy] of heap)
      sign(g, c, w * (0.5 + dx), h * (0.46 + dy), h * 0.27, ink),
        sign(g, c, w * (0.5 + dx), h * (0.46 + dy), h * 0.225, tint);
    g.restore();
    g.fillStyle = ink;
    g.fillRect(w * 0.2, h * 0.56, w * 0.6, h * 0.12);
    g.fillRect(w * 0.14, h * 0.67, w * 0.72, h * 0.045);
    g.strokeStyle = 'rgb(255 255 255 / 22%)';
    g.lineWidth = w * 0.004;
    for (let i = 1; i < 8; i++) {
      g.beginPath();
      g.moveTo(w * (0.2 + i * 0.075), h * 0.57);
      g.lineTo(w * (0.2 + i * 0.075), h * 0.67);
      g.stroke();
    }
    for (const a of [0.27, 0.38, 0.62, 0.73]) {
      g.fillStyle = ink;
      g.beginPath();
      g.arc(w * a, b + h * 0.005, h * 0.07, 0, TAU);
      g.fill();
      g.fillStyle = '#8b8574';
      g.beginPath();
      g.arc(w * a, b + h * 0.005, h * 0.03, 0, TAU);
      g.fill();
    }
  }
  g.restore();
  for (const [a, d] of [
    [m * 2.7, m * 2.7],
    [w - m * 2.7, h - m * 2.7],
  ]) {
    g.fillStyle = '#f5ecd6';
    g.beginPath();
    g.arc(a, d, w * 0.062, 0, TAU);
    g.fill();
    sign(g, c, a, d, w * 0.082, c === 7 ? '#8a8069' : c === ANY ? '#26302d' : COLOR[c]);
  }
  g.restore();
}
/** The back of a card, or of a ticket. */
export function back(g: G, x: number, y: number, w: number, ticket = false) {
  const h = w / CARD;
  const m = w * 0.045;
  g.save();
  g.translate(x, y);
  g.fillStyle = '#f5ecd6';
  g.beginPath();
  g.roundRect(0, 0, w, h, w * 0.055);
  g.fill();
  g.fillStyle = ticket ? '#8c3b2e' : FRAME;
  g.beginPath();
  g.roundRect(m, m, w - 2 * m, h - 2 * m, w * 0.03);
  g.fill();
  g.strokeStyle = GOLD;
  g.lineWidth = w * 0.008;
  g.strokeRect(m * 1.8, m * 1.8, w - m * 3.6, h - m * 3.6);
  g.lineWidth = w * 0.014;
  for (const e of [-0.055, 0.055]) {
    g.beginPath();
    g.moveTo(w * 0.14, h * 0.5 + e * w);
    g.lineTo(w * 0.86, h * 0.5 + e * w);
    g.stroke();
  }
  g.lineWidth = w * 0.022;
  for (let i = 0; i < 11; i++) {
    g.beginPath();
    g.moveTo(w * (0.17 + i * 0.066), h * 0.5 - w * 0.09);
    g.lineTo(w * (0.17 + i * 0.066), h * 0.5 + w * 0.09);
    g.stroke();
  }
  g.restore();
}
/** A ticket: a small map with its two towns, their names, and the points. */
export function ticket(g: G, t: number, x: number, y: number, w: number) {
  const [a, b, points] = TICKETS[t];
  const h = w / CARD;
  const m = w * 0.045;
  g.save();
  g.translate(x, y);
  g.fillStyle = '#f5ecd6';
  g.beginPath();
  g.roundRect(0, 0, w, h, w * 0.055);
  g.fill();
  g.fillStyle = '#8c3b2e';
  g.fillRect(m, m, w - 2 * m, h * 0.17);
  g.fillStyle = '#fbf3df';
  g.font = `600 ${w * 0.073}px "Suburbia Text", "Arial Narrow", sans-serif`;
  g.textAlign = 'center';
  g.textBaseline = 'middle';
  g.fillText(`${CITIES[a][0]} to ${CITIES[b][0]}`, w / 2, m + h * 0.09, w * 0.86);
  const k = w * 0.84;
  const X = (p: readonly number[]) => w * 0.07 + (p[0] + 0.49) * k * 0.86;
  const Y = (p: readonly number[]) => h * 0.27 + (p[1] + 0.3) * k * 0.86;
  const line = COAST.map(q => {
    const p = spot(...q);
    return [X(p), Y(p)];
  });
  g.fillStyle = '#e2d3ab';
  g.strokeStyle = '#7d765f';
  g.lineWidth = w * 0.004;
  g.beginPath();
  for (const [u, v] of line) g.lineTo(u, v);
  g.closePath();
  g.fill();
  g.stroke();
  g.strokeStyle = '#8c3b2e';
  g.lineWidth = w * 0.012;
  g.setLineDash([w * 0.02, w * 0.02]);
  g.beginPath();
  g.moveTo(X(TOWNS[a]), Y(TOWNS[a]));
  g.lineTo(X(TOWNS[b]), Y(TOWNS[b]));
  g.stroke();
  g.setLineDash([]);
  for (const c of [a, b]) {
    g.beginPath();
    g.arc(X(TOWNS[c]), Y(TOWNS[c]), w * 0.024, 0, TAU);
    g.fillStyle = '#8c3b2e';
    g.fill();
    g.strokeStyle = '#fbf3df';
    g.lineWidth = w * 0.007;
    g.stroke();
  }
  g.fillStyle = FRAME;
  g.beginPath();
  g.arc(w * 0.88, h * 0.81, w * 0.078, 0, TAU);
  g.fill();
  g.fillStyle = '#fbf3df';
  g.font = `${w * 0.09}px "Suburbia Title", Georgia, serif`;
  g.fillText(String(points), w * 0.88, h * 0.815);
  g.restore();
}
