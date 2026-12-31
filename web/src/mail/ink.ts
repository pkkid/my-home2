// What the mail is drawn with: words, little pictures, paper, stamps, and envelopes. One unit is a millimeter.

export type G = CanvasRenderingContext2D;
export type Art = (g: G) => void;
export const TEXT = '"Suburbia Text", "Arial Narrow", Arial, sans-serif',
  HAND = '"Suburbia Hand", "Comic Sans MS", cursive',
  TITLE = '"Suburbia Title", Georgia, serif',
  PLAIN = 'Arial, "Liberation Sans", sans-serif',
  FAT = 'Impact, "Arial Black", "Liberation Sans Narrow", sans-serif',
  TYPE = '"Courier New", "Liberation Mono", monospace';
let coming: Promise<unknown> | null = null;
/** Loads the letters. */
export const inked = () =>
  (coming ??= Promise.all([TEXT, HAND, TITLE].map(f => document.fonts.load(`20px ${f}`).catch(() => null))));
export const dice = (seed: number) => {
  let s = seed * 7919 + 13;
  return () => (s = (s * 48271) % 2147483647) / 2147483647;
};

// ---------------------------------------------- words and lines

export interface Pen {
  size?: number;
  font?: string;
  color?: string;
  align?: CanvasTextAlign;
  bold?: boolean;
  slant?: boolean;
  turn?: number;
  wide?: number;
}
/** Words at a place. wide: they get smaller until they fit. */
export function say(
  g: G,
  text: string,
  x: number,
  y: number,
  { size = 5, font = TEXT, color = '#26262a', align = 'left', bold, slant, turn = 0, wide }: Pen = {},
) {
  g.save();
  g.translate(x, y);
  g.rotate(turn);
  g.fillStyle = color;
  g.textAlign = align;
  g.textBaseline = 'alphabetic';
  const set = (s: number) => {
    g.font = `${slant ? 'italic ' : ''}${bold || font === FAT ? '700 ' : ''}${s * 10}px ${font}`;
  };
  let s = size;
  set(s);
  if (wide) {
    const w = g.measureText(text).width / 10;
    if (w > wide) set((s *= wide / w));
  }
  g.scale(0.1, 0.1);
  g.fillText(text, 0, 0);
  g.restore();
}
export const many = (g: G, all: string[], x: number, y: number, step: number, pen: Pen = {}) =>
  all.forEach((t, i) => say(g, t, x, y + i * step, pen));
export const fill = (g: G, color: string, x: number, y: number, w: number, h: number) => {
  g.fillStyle = color;
  g.fillRect(x, y, w, h);
};
export const shape = (g: G, color: string, points: number[][]) => {
  g.fillStyle = color;
  g.beginPath();
  points.forEach(([x, y], i) => (i ? g.lineTo(x, y) : g.moveTo(x, y)));
  g.closePath();
  g.fill();
};
export const disc = (g: G, color: string, x: number, y: number, rx: number, ry = rx, turn = 0) => {
  g.fillStyle = color;
  g.beginPath();
  g.ellipse(x, y, rx, ry, turn, 0, 7);
  g.fill();
};
export const line = (g: G, color: string, w: number, points: number[][]) => {
  g.strokeStyle = color;
  g.lineWidth = w;
  g.lineCap = g.lineJoin = 'round';
  g.beginPath();
  points.forEach(([x, y], i) => (i ? g.lineTo(x, y) : g.moveTo(x, y)));
  g.stroke();
};
export const round = (g: G, color: string, x: number, y: number, w: number, h: number, r: number) => {
  g.fillStyle = color;
  g.beginPath();
  g.roundRect(x, y, w, h, r);
  g.fill();
};
export const at = (g: G, x: number, y: number, s: number, art: Art, turn = 0) => {
  g.save();
  g.translate(x, y);
  g.rotate(turn);
  g.scale(s, s);
  art(g);
  g.restore();
};
/** A star with many points, for what costs nothing. */
export const burst = (g: G, color: string, x: number, y: number, r: number, n = 18) =>
  shape(
    g,
    color,
    Array.from({ length: n * 2 }, (_, i) => {
      const a = (i * Math.PI) / n;
      const k = i % 2 ? r : r * 0.84;
      return [x + Math.cos(a) * k, y + Math.sin(a) * k];
    }),
  );
/** Soft light from above to below. */
export const fade = (g: G, top: string, low: string, x: number, y: number, w: number, h: number) => {
  const f = g.createLinearGradient(0, y, 0, y + h);
  f.addColorStop(0, top);
  f.addColorStop(1, low);
  g.fillStyle = f;
  g.fillRect(x, y, w, h);
};

// ---------------------------------------------- pictures, one unit in every direction from their middle

export const tree: Art = g => {
  fill(g, '#6b4a30', -0.08, 0.2, 0.16, 0.7);
  for (const [x, y, r] of [
    [0, -0.35, 0.5],
    [-0.35, 0, 0.38],
    [0.35, 0, 0.38],
    [0, 0.08, 0.42],
  ])
    disc(g, '#4f8a3c', x, y, r);
  for (const [x, y, r] of [
    [-0.12, -0.48, 0.26],
    [-0.42, -0.1, 0.18],
    [0.26, -0.12, 0.18],
  ])
    disc(g, '#6ba650', x, y, r);
};
export const house: Art = g => {
  fill(g, '#f4efe2', -0.75, -0.15, 1.5, 0.95);
  shape(g, '#474b55', [
    [-0.95, -0.12],
    [0, -0.85],
    [0.95, -0.12],
  ]);
  shape(g, '#5b606c', [
    [-0.95, -0.12],
    [0, -0.85],
    [0, -0.7],
    [-0.74, -0.12],
  ]);
  fill(g, '#8b3a2c', -0.15, 0.25, 0.32, 0.55);
  for (const x of [-0.58, 0.32]) {
    fill(g, '#fff', x - 0.03, 0.02, 0.32, 0.36);
    fill(g, '#7fa6c4', x, 0.05, 0.26, 0.3);
    line(g, '#fff', 0.03, [
      [x + 0.13, 0.05],
      [x + 0.13, 0.35],
    ]);
  }
  disc(g, '#e5c35a', 0.1, 0.54, 0.025);
};
export const gutter: Art = g => {
  shape(g, '#51565f', [
    [-1, -0.75],
    [0.75, -0.75],
    [1, -0.2],
    [-1, -0.2],
  ]);
  for (let i = 0; i < 6; i++)
    line(g, '#424751', 0.02, [
      [-1, -0.65 + i * 0.09],
      [0.8 + i * 0.03, -0.65 + i * 0.09],
    ]);
  fill(g, '#fbfbf8', -1, -0.22, 2, 0.24);
  fill(g, '#c9ccce', -1, -0.02, 2, 0.05);
  fill(g, '#fbfbf8', -1.02, -0.26, 2.04, 0.07);
  round(g, '#f1f2f0', 0.55, 0, 0.22, 0.95, 0.03);
  fill(g, '#cfd3d4', 0.7, 0.03, 0.06, 0.9);
  for (const y of [0.25, 0.65]) fill(g, '#dadcdb', 0.51, y, 0.3, 0.06);
  for (const [x, y] of [
    [-0.6, -0.33],
    [-0.42, -0.36],
    [-0.5, -0.29],
  ])
    disc(g, '#c98a35', x, y, 0.1, 0.05, x * 3);
};
export const rake: Art = g => {
  g.save();
  g.rotate(0.6);
  line(g, '#b98549', 0.085, [
    [0, -1],
    [0, 0.45],
  ]);
  line(g, '#d6a86a', 0.025, [
    [-0.02, -0.95],
    [-0.02, 0.4],
  ]);
  for (let i = -4; i <= 4; i++)
    line(g, '#2d7d46', 0.05, [
      [0, 0.42],
      [i * 0.115, 0.86],
      [i * 0.115, 0.98],
    ]);
  line(g, '#23653a', 0.06, [
    [-0.32, 0.72],
    [0.32, 0.72],
  ]);
  g.restore();
};
export const pizza: Art = g => {
  disc(g, '#c98236', 0, 0, 0.95);
  disc(g, '#e9b24a', 0, 0, 0.82);
  disc(g, '#f2c863', -0.1, -0.08, 0.66);
  for (const [x, y] of [
    [-0.45, -0.3],
    [0.05, -0.5],
    [0.45, -0.15],
    [0.3, 0.4],
    [-0.2, 0.15],
    [-0.48, 0.4],
  ]) {
    disc(g, '#a52c1e', x, y, 0.16);
    disc(g, '#c8452f', x - 0.02, y - 0.02, 0.12);
  }
  for (const [x, y, a] of [
    [0.15, 0.05, 0.4],
    [-0.1, -0.2, 2],
    [0.02, 0.58, 1],
  ])
    disc(g, '#3f7d35', x, y, 0.11, 0.05, a);
  for (const a of [0.2, 1.25, 2.3])
    line(g, '#a8672a', 0.02, [
      [Math.cos(a) * -0.93, Math.sin(a) * -0.93],
      [Math.cos(a) * 0.93, Math.sin(a) * 0.93],
    ]);
};
export const mower: Art = g => {
  shape(g, '#2f9a41', [
    [-0.75, 0.3],
    [-0.7, -0.1],
    [-0.1, -0.15],
    [0.05, 0.2],
    [0.8, 0.2],
    [0.85, 0.42],
    [-0.7, 0.42],
  ]);
  shape(g, '#e8c62c', [
    [0.2, 0.2],
    [0.28, -0.12],
    [0.6, -0.12],
    [0.72, -0.5],
    [0.82, -0.48],
    [0.76, 0.2],
  ]);
  line(g, '#2b2b2b', 0.06, [
    [-0.05, 0],
    [0.05, -0.42],
  ]);
  line(g, '#2b2b2b', 0.07, [
    [-0.08, -0.36],
    [0.18, -0.46],
  ]);
  for (const [x, r] of [
    [-0.5, 0.2],
    [0.52, 0.3],
  ]) {
    disc(g, '#222', x, 0.6 - r * 0.4, r);
    disc(g, '#e8c62c', x, 0.6 - r * 0.4, r * 0.45);
  }
};
export const gnome: Art = g => {
  shape(g, '#c22d22', [
    [-0.4, -0.15],
    [0.06, -1],
    [0.4, -0.15],
  ]);
  shape(g, '#a3231a', [
    [0.1, -0.15],
    [0.06, -1],
    [0.4, -0.15],
  ]);
  round(g, '#2d5fa8', -0.45, 0.1, 0.9, 0.75, 0.25);
  disc(g, '#efbd97', 0, 0, 0.3, 0.24);
  shape(g, '#f6f3ea', [
    [-0.33, 0],
    [-0.24, 0.42],
    [0, 0.72],
    [0.24, 0.42],
    [0.33, 0],
    [0.12, 0.14],
    [-0.12, 0.14],
  ]);
  disc(g, '#e59a78', 0, 0.06, 0.09, 0.08);
  for (const x of [-0.12, 0.12]) disc(g, '#222', x, -0.06, 0.03);
  fill(g, '#3a2a1c', -0.45, 0.6, 0.9, 0.09);
  for (const x of [-0.24, 0.24]) disc(g, '#3a2a1c', x, 0.88, 0.22, 0.1);
};
export const tooth: Art = g => {
  g.fillStyle = '#fff';
  g.beginPath();
  g.moveTo(-0.6, -0.35);
  g.bezierCurveTo(-0.6, -0.95, -0.15, -0.75, 0, -0.65);
  g.bezierCurveTo(0.15, -0.75, 0.6, -0.95, 0.6, -0.35);
  g.bezierCurveTo(0.6, 0.1, 0.42, 0.3, 0.38, 0.8);
  g.bezierCurveTo(0.2, 0.95, 0.16, 0.2, 0, 0.2);
  g.bezierCurveTo(-0.16, 0.2, -0.2, 0.95, -0.38, 0.8);
  g.bezierCurveTo(-0.42, 0.3, -0.6, 0.1, -0.6, -0.35);
  g.fill();
  for (const x of [-0.2, 0.2]) disc(g, '#2b4a5c', x, -0.28, 0.05);
  line(g, '#2b4a5c', 0.045, [
    [-0.16, -0.1],
    [-0.07, -0.03],
    [0.07, -0.03],
    [0.16, -0.1],
  ]);
};
export const ship: Art = g => {
  shape(g, '#fff', [
    [-0.95, 0.25],
    [0.95, 0.15],
    [0.72, 0.6],
    [-0.75, 0.6],
  ]);
  fill(g, '#fff', -0.6, -0.05, 1.15, 0.3);
  fill(g, '#f3f3f3', -0.42, -0.28, 0.8, 0.24);
  for (const x of [-0.25, 0.1]) {
    shape(g, '#d1412f', [
      [x, -0.28],
      [x + 0.03, -0.7],
      [x + 0.2, -0.7],
      [x + 0.23, -0.28],
    ]);
  }
  for (let i = 0; i < 9; i++) {
    disc(g, '#4b7ea0', -0.52 + i * 0.125, 0.1, 0.035);
    disc(g, '#4b7ea0', -0.62 + i * 0.155, 0.36, 0.035);
  }
  shape(g, '#c93a2d', [
    [-0.78, 0.52],
    [0.76, 0.52],
    [0.72, 0.6],
    [-0.75, 0.6],
  ]);
};
export const flower =
  (petal: string, heart = '#f2c033'): Art =>
  g => {
    line(g, '#4c8a3b', 0.07, [
      [0, 0],
      [0.04, 0.95],
    ]);
    disc(g, '#4c8a3b', 0.2, 0.62, 0.22, 0.08, -0.5);
    for (let i = 0; i < 8; i++) {
      const a = (i * Math.PI) / 4;
      disc(g, petal, Math.cos(a) * 0.33, -0.25 + Math.sin(a) * 0.33, 0.27, 0.15, a);
    }
    disc(g, heart, 0, -0.25, 0.18);
  };
export const mattress: Art = g => {
  round(g, '#e4ebf3', -0.95, -0.2, 1.9, 0.62, 0.12);
  round(g, '#fff', -0.95, -0.3, 1.9, 0.4, 0.12);
  for (let i = 0; i < 9; i++) disc(g, '#c6d3e2', -0.8 + i * 0.2, -0.1, 0.02);
  line(g, '#9fb3c9', 0.03, [
    [-0.93, 0.14],
    [0.93, 0.14],
  ]);
  round(g, '#fdfdfd', -0.85, -0.52, 0.6, 0.27, 0.1);
  round(g, '#dfe7f0', -0.82, -0.31, 0.56, 0.05, 0.02);
};
export const book: Art = g => {
  shape(g, '#2c5f7d', [
    [-0.95, -0.45],
    [0, -0.3],
    [0.95, -0.45],
    [0.95, 0.5],
    [0, 0.65],
    [-0.95, 0.5],
  ]);
  shape(g, '#fffdf4', [
    [-0.85, -0.5],
    [-0.04, -0.35],
    [-0.04, 0.55],
    [-0.85, 0.4],
  ]);
  shape(g, '#f4efe0', [
    [0.85, -0.5],
    [0.04, -0.35],
    [0.04, 0.55],
    [0.85, 0.4],
  ]);
  for (let i = 0; i < 5; i++)
    for (const s of [-1, 1])
      line(g, '#a9a391', 0.025, [
        [s * 0.74, -0.32 + i * 0.14],
        [s * 0.16, -0.21 + i * 0.14],
      ]);
};
export const knives: Art = g => {
  for (const [i, a] of [
    [0, -0.45],
    [1, -0.15],
    [2, 0.15],
    [3, 0.45],
  ]) {
    g.save();
    g.translate(0, 0.8);
    g.rotate(a);
    shape(g, '#d9dee2', [
      [-0.06, -0.55],
      [-0.06, -1.5],
      [0.07, -1.25],
      [0.07, -0.55],
    ]);
    shape(g, '#a9b2b8', [
      [0.03, -0.55],
      [0.03, -1.32],
      [0.07, -1.25],
      [0.07, -0.55],
    ]);
    round(g, '#3a2418', -0.075, -0.57, 0.15, 0.5, 0.05);
    for (const y of [-0.47, -0.32, -0.17]) disc(g, '#c9a55b', 0, y, 0.022);
    g.restore();
    if (i < 0) return;
  }
};
export const shower: Art = g => {
  fill(g, '#cfe3ea', -0.7, -0.9, 1.4, 1.75);
  for (let i = 0; i < 6; i++)
    line(g, '#fff', 0.02, [
      [-0.7, -0.6 + i * 0.27],
      [0.7, -0.6 + i * 0.27],
    ]);
  for (const x of [-0.72, 0, 0.72]) fill(g, '#8b9298', x - 0.025, -0.92, 0.05, 1.8);
  fill(g, '#8b9298', -0.74, -0.94, 1.48, 0.06);
  fill(g, '#8b9298', -0.74, 0.83, 1.48, 0.06);
  shape(g, 'rgb(255 255 255 / 50%)', [
    [0.1, -0.8],
    [0.35, -0.8],
    [0.1, 0.1],
    [0.06, 0.1],
  ]);
  line(g, '#5a6166', 0.05, [
    [0.1, -0.15],
    [0.1, 0.2],
  ]);
};
export const armchair: Art = g => {
  round(g, '#cbb999', -0.62, -0.7, 1.24, 1.1, 0.22);
  round(g, '#d8c8aa', -0.5, -0.02, 1, 0.42, 0.1);
  for (const x of [-0.86, 0.56]) round(g, '#bfac8a', x, -0.2, 0.3, 0.86, 0.12);
  round(g, '#bfac8a', -0.6, 0.36, 1.2, 0.3, 0.05);
  for (const x of [-0.7, 0.7]) fill(g, '#8a7456', x - 0.04, 0.64, 0.08, 0.2);
};
export const drop: Art = g => {
  g.fillStyle = '#3c8fc4';
  g.beginPath();
  g.moveTo(0, -0.95);
  g.bezierCurveTo(0.15, -0.4, 0.65, 0, 0.6, 0.4);
  g.arc(0, 0.35, 0.6, 0.08, Math.PI - 0.08);
  g.bezierCurveTo(-0.65, 0, -0.15, -0.4, 0, -0.95);
  g.fill();
  disc(g, '#8cc6e8', -0.22, 0.4, 0.13, 0.22, 0.4);
};
export const bolt: Art = g =>
  shape(g, '#eda81c', [
    [0.2, -0.95],
    [-0.5, 0.15],
    [-0.05, 0.15],
    [-0.2, 0.95],
    [0.5, -0.2],
    [0.05, -0.2],
  ]);
export const wrench: Art = g => {
  g.save();
  g.rotate(0.75);
  round(g, '#49677c', -0.13, -0.5, 0.26, 1.35, 0.12);
  disc(g, '#49677c', 0, -0.6, 0.36);
  g.fillStyle = '#fff';
  g.fillRect(-0.13, -1.02, 0.26, 0.5);
  g.restore();
};
export const crest: Art = g => {
  g.fillStyle = '#35564a';
  g.beginPath();
  g.moveTo(-0.7, -0.8);
  g.lineTo(0.7, -0.8);
  g.lineTo(0.7, 0);
  g.bezierCurveTo(0.7, 0.5, 0.3, 0.8, 0, 0.95);
  g.bezierCurveTo(-0.3, 0.8, -0.7, 0.5, -0.7, 0);
  g.fill();
  at(g, 0, -0.05, 0.6, tree);
};
export const lake: Art = g => {
  fade(g, '#7db7dc', '#f6d9b0', -1.5, -1, 3, 1.1);
  disc(g, '#fdf1c9', 0.7, -0.35, 0.16);
  shape(g, '#6f8aa3', [
    [-1.5, 0.1],
    [-0.95, -0.55],
    [-0.45, 0],
    [0.05, -0.42],
    [0.65, 0.1],
  ]);
  shape(g, '#e9eef2', [
    [-1.08, -0.4],
    [-0.95, -0.55],
    [-0.82, -0.41],
    [-0.95, -0.36],
  ]);
  shape(g, '#4f7f63', [
    [-1.5, 0.1],
    [-1.5, -0.12],
    [-0.9, 0],
    [-0.2, -0.08],
    [0.6, 0],
    [1.5, -0.2],
    [1.5, 0.1],
  ]);
  fade(g, '#5d9cbb', '#2f6c8e', -1.5, 0.08, 3, 0.95);
  for (let i = 0; i < 9; i++)
    line(g, 'rgb(255 255 255 / 35%)', 0.012, [
      [0.45 + (i % 3) * 0.12 - i * 0.02, 0.16 + i * 0.07],
      [0.8 + (i % 2) * 0.15, 0.16 + i * 0.07],
    ]);
  shape(g, '#8c3b2a', [
    [-0.75, 0.42],
    [-0.05, 0.42],
    [-0.18, 0.56],
    [-0.62, 0.56],
  ]);
  shape(g, '#fff', [
    [-0.42, 0.4],
    [-0.42, -0.25],
    [-0.05, 0.36],
  ]);
  shape(g, '#f0e4cf', [
    [-0.46, 0.4],
    [-0.46, -0.15],
    [-0.7, 0.36],
  ]);
};
export const drive: Art = g => {
  fade(g, '#8fc0de', '#dbeaf0', -1.5, -1, 3, 1);
  fill(g, '#5e9a45', -1.5, -0.1, 3, 1.1);
  at(g, -0.55, -0.22, 0.6, house);
  shape(g, '#3a3b3e', [
    [0.05, 0.05],
    [0.4, 0.05],
    [1.2, 1],
    [-0.7, 1],
  ]);
  line(g, '#77797c', 0.02, [
    [0.2, 0.2],
    [0.12, 0.45],
    [0.3, 0.6],
    [0.2, 0.95],
  ]);
  line(g, '#77797c', 0.02, [
    [0.3, 0.6],
    [0.62, 0.75],
  ]);
  at(g, 1.05, -0.2, 0.45, tree);
};
export const carpet: Art = g => {
  shape(g, '#a5485a', [
    [-0.9, 0],
    [0.55, 0],
    [0.95, 0.75],
    [-1, 0.75],
  ]);
  shape(g, '#c76a7a', [
    [-0.75, 0.08],
    [0.48, 0.08],
    [0.78, 0.65],
    [-0.82, 0.65],
  ]);
  for (let i = 0; i < 4; i++) disc(g, '#f0d6b8', -0.5 + i * 0.32, 0.36, 0.11, 0.07);
  disc(g, '#8a3a4a', 0.62, -0.1, 0.32);
  disc(g, '#c76a7a', 0.62, -0.1, 0.2);
  disc(g, '#8a3a4a', 0.62, -0.1, 0.09);
  for (const [x, y] of [
    [-0.6, -0.4],
    [-0.2, -0.65],
    [0.1, -0.35],
  ]) {
    line(g, '#fff', 0.03, [
      [x - 0.1, y],
      [x + 0.1, y],
    ]);
    line(g, '#fff', 0.03, [
      [x, y - 0.12],
      [x, y + 0.12],
    ]);
  }
};
export const grass: Art = g => {
  for (let i = 0; i < 26; i++) {
    const x = -1.2 + i * 0.096;
    const h = 0.5 + 0.35 * Math.sin(i * 2.3);
    shape(g, i % 3 ? '#4f9440' : '#77b355', [
      [x - 0.05, 0.9],
      [x + 0.08 * Math.sin(i), 0.9 - h],
      [x + 0.06, 0.9],
    ]);
  }
  disc(g, '#fff', -0.18, 0.35, 0.13, 0.16);
  disc(g, '#fff', 0.18, 0.35, 0.13, 0.16);
  disc(g, '#222', -0.14, 0.38, 0.06);
  disc(g, '#222', 0.14, 0.38, 0.06);
  line(g, '#23491c', 0.04, [
    [-0.16, 0.68],
    [0, 0.6],
    [0.16, 0.68],
  ]);
};
export const cake: Art = g => {
  for (const [w, y] of [
    [0.8, 0.3],
    [0.58, -0.05],
    [0.36, -0.38],
  ]) {
    round(g, '#fff', -w, y, w * 2, 0.36, 0.05);
    for (let i = 0; i < 9; i++) disc(g, '#d9b3b8', -w + 0.06 + (i * (w * 2 - 0.12)) / 8, y + 0.32, 0.045);
  }
  for (const x of [-0.08, 0.08]) disc(g, '#c1475c', x, -0.47, 0.1);
  shape(g, '#c1475c', [
    [-0.17, -0.44],
    [0.17, -0.44],
    [0, -0.25],
  ]);
};
export const saw: Art = g => {
  shape(g, '#cfd5d9', [
    [-0.95, 0.3],
    [0.45, -0.25],
    [0.45, 0.35],
  ]);
  for (let i = 0; i < 16; i++)
    shape(g, '#cfd5d9', [
      [-0.9 + i * 0.084, 0.31],
      [-0.82 + i * 0.084, 0.31],
      [-0.86 + i * 0.084, 0.4],
    ]);
  round(g, '#a8703a', 0.4, -0.35, 0.5, 0.75, 0.16);
  round(g, '#fdf6e3', 0.55, -0.12, 0.2, 0.32, 0.09);
};
export const disk: Art = g => {
  disc(g, '#e06d1c', 0, 0, 0.9, 0.42);
  disc(g, '#f08a35', 0, -0.05, 0.88, 0.38);
  disc(g, '#e06d1c', 0, -0.06, 0.6, 0.24);
  disc(g, '#f39a4c', 0, -0.08, 0.56, 0.21);
};

// ---------------------------------------------- paper

/** Paper with its fibers, and a little darker toward the edges. */
export function paper(g: G, color: string, w: number, h: number, seed: number) {
  fill(g, color, 0, 0, w, h);
  const r = dice(seed);
  for (let i = 0; i < 260; i++)
    fill(g, r() < 0.5 ? 'rgb(90 80 60 / 4%)' : 'rgb(255 255 255 / 10%)', r() * w, r() * h, 0.8 + r() * 5, 0.25);
  g.strokeStyle = 'rgb(60 50 30 / 16%)';
  g.lineWidth = 0.7;
  g.strokeRect(0.2, 0.2, w - 0.4, h - 0.4);
}
/** Where the flap at the back shows through. */
export const folds = (g: G, w: number, h: number) => {
  g.strokeStyle = 'rgb(60 50 30 / 7%)';
  g.lineWidth = 0.5;
  g.beginPath();
  g.moveTo(0, 0);
  g.lineTo(w / 2, h * 0.52);
  g.lineTo(w, 0);
  g.moveTo(0, h);
  g.lineTo(w * 0.42, h * 0.5);
  g.moveTo(w, h);
  g.lineTo(w * 0.58, h * 0.5);
  g.stroke();
};
/** The little bars that sorting machines print. */
export const bars = (g: G, x: number, y: number, seed: number, n = 52) => {
  const r = dice(seed);
  for (let i = 0; i < n; i++) {
    const up = r() < 0.5 ? 1.1 : 0;
    const down = r() < 0.5 ? 1.1 : 0;
    fill(g, '#33333a', x + i * 1.15, y - up, 0.42, 1.2 + up + down);
  }
};
/** A stamp with its teeth, and the waves of the post over it. */
export function stamp(g: G, x: number, y: number, back: string, art: Art, seed: number) {
  g.save();
  g.translate(x, y);
  g.rotate((dice(seed)() - 0.5) * 0.07);
  fill(g, '#fdfcf6', 0, 0, 21, 25);
  for (let i = 0; i < 11; i++) for (const e of [0, 25]) disc(g, 'rgb(120 110 90 / 40%)', 0.5 + i * 2, e, 0.55);
  for (let i = 0; i < 13; i++) for (const e of [0, 21]) disc(g, 'rgb(120 110 90 / 40%)', e, 0.5 + i * 2, 0.55);
  fill(g, back, 1.8, 1.8, 17.4, 21.4);
  at(g, 10.5, 12, 7.2, art);
  say(g, 'First', 3, 22, { size: 2.6, color: '#fff', bold: true });
  g.restore();
  g.save();
  g.strokeStyle = 'rgb(30 30 40 / 55%)';
  g.lineWidth = 0.55;
  for (let k = 0; k < 5; k++) {
    g.beginPath();
    for (let i = 0; i <= 40; i++) {
      const X = x - 34 + i * 1.2;
      const Y = y + 6 + k * 3.2 + Math.sin(i * 0.55) * 0.9;
      if (i) g.lineTo(X, Y);
      else g.moveTo(X, Y);
    }
    g.stroke();
  }
  g.beginPath();
  g.arc(x - 42, y + 12, 9.5, 0, 7);
  g.moveTo(x - 35, y + 12);
  g.arc(x - 42, y + 12, 7, 0, 7);
  g.stroke();
  say(g, 'MILD', x - 42, y + 11.4, {
    size: 2.9,
    color: 'rgb(30 30 40 / 65%)',
    align: 'center',
    bold: true,
    font: PLAIN,
  });
  say(g, 'SPRING', x - 42, y + 15, { size: 2.4, color: 'rgb(30 30 40 / 65%)', align: 'center', font: PLAIN });
  g.restore();
}
/** What companies print instead of a stamp. */
export const paid = (
  g: G,
  x: number,
  y: number,
  text = ['BULK RATE', 'POSTAGE PAID', 'SORT OF'],
  color = '#3a3a42',
) => {
  g.strokeStyle = color;
  g.lineWidth = 0.4;
  g.strokeRect(x, y, 27, 17);
  many(g, text, x + 13.5, y + 5.2, 4.6, { size: 3.1, align: 'center', color, font: PLAIN });
};
/** For whom it is. */
export const to = (g: G, x: number, y: number, name: string, hand = false, color = hand ? '#26324f' : '#222') =>
  many(
    g,
    hand ? [name, 'The house with the porch', 'Mild Suburbia'] : [name, 'THIS HOUSE', 'MILD SUBURBIA'],
    x,
    y,
    hand ? 9.5 : 5.4,
    hand ? { size: 9, font: HAND, color } : { size: 4.6, font: PLAIN, color },
  );

export interface Letter {
  paper?: string;
  from: string[];
  logo?: Art;
  tint?: string;
  window?: boolean;
  name?: string;
  shout?: (g: G, w: number, h: number) => void;
  stamp?: [string, Art];
  bulk?: string[];
}
/** A long envelope of a company. */
export const letter =
  ({
    paper: p = '#f7f6f1',
    from,
    logo,
    tint = '#333',
    window = true,
    name = 'THE NEIGHBORS',
    shout,
    stamp: s,
    bulk,
  }: Letter) =>
  (g: G, w: number, h: number, seed: number) => {
    paper(g, p, w, h, seed);
    folds(g, w, h);
    if (logo) at(g, 17, 16, 8, logo);
    from.forEach((t, i) =>
      say(g, t, logo ? 28 : 10, 14 + i * 4.8, {
        size: i ? 3.6 : 5.6,
        bold: !i,
        color: i ? '#555' : tint,
        font: i ? PLAIN : TEXT,
      }),
    );
    if (window) {
      round(g, '#dfe3e2', 22, 50, 98, 32, 4);
      round(g, '#fbfbf8', 23, 51, 96, 30, 3.4);
      to(g, 30, 60, name);
      bars(g, 30, 76, seed);
      shape(g, 'rgb(255 255 255 / 45%)', [
        [88, 51],
        [101, 51],
        [82, 81],
        [69, 81],
      ]);
      g.strokeStyle = 'rgb(70 80 80 / 35%)';
      g.lineWidth = 0.4;
      g.beginPath();
      g.roundRect(22, 50, 98, 32, 4);
      g.stroke();
    } else {
      to(g, 96, 58, name);
      bars(g, 150, h - 7, seed);
    }
    shout?.(g, w, h);
    if (s) stamp(g, w - 29, 8, ...s, seed);
    else paid(g, w - 36, 9, bulk);
  };
/** An envelope that somebody wrote on. */
export const written =
  (color: string, s: [string, Art], name = 'The Neighbors', ink = '#26324f', back?: string) =>
  (g: G, w: number, h: number, seed: number) => {
    paper(g, color, w, h, seed);
    folds(g, w, h);
    if (back) say(g, back, 9, 14, { size: 6.2, font: HAND, color: ink });
    g.save();
    g.translate(48, 70);
    g.rotate(-0.025);
    to(g, 0, 0, name, true, ink);
    g.restore();
    stamp(g, w - 29, 9, ...s, seed);
  };
/** A postcard with a note. */
export const note =
  (color: string, lines: string[], art: Art, ink = '#26324f', size = 8.2, head = '') =>
  (g: G, w: number, h: number, seed: number) => {
    paper(g, color, w, h, seed);
    if (head) say(g, head, 9, 15, { size: 8.5, font: TITLE, color: ink, wide: w - 48 });
    at(g, w - 25, 25, 15, art);
    many(g, lines, 9, head ? 30 : 20, size * 1.25, { size, font: HAND, color: ink });
  };
