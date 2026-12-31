// The second half of the mail, see paint.ts.
import {
  at,
  bars,
  book,
  burst,
  dice,
  disc,
  fade,
  FAT,
  fill,
  flower,
  folds,
  HAND,
  house,
  letter,
  line,
  many,
  note,
  paid,
  paper,
  PLAIN,
  round,
  say,
  shape,
  TITLE,
  written,
  type Art,
  type G,
} from './ink';

// ---------------------------------------------- pictures, one unit in every direction from their middle

const phone: Art = g => {
  round(g, '#2f5f56', -0.75, 0, 1.5, 0.75, 0.2);
  round(g, '#3d7a6e', -0.95, -0.55, 1.9, 0.36, 0.17);
  for (const x of [-0.95, 0.5]) round(g, '#3d7a6e', x, -0.5, 0.45, 0.45, 0.12);
  disc(g, '#f4f0e2', 0, 0.36, 0.3);
  for (let i = 0; i < 9; i++) {
    const a = i * 0.62 - 1.2;
    disc(g, '#2f5f56', Math.cos(a) * 0.21, 0.36 + Math.sin(a) * 0.21, 0.045);
  }
};
const flame: Art = g => {
  for (const [c, s] of [
    ['#d9541e', 1],
    ['#f29b2c', 0.68],
    ['#fbdc6a', 0.38],
  ] as [string, number][]) {
    g.fillStyle = c;
    g.beginPath();
    g.moveTo(0.05 * s, 0.9 - 1.8 * s);
    g.bezierCurveTo(0.2 * s, 0.9 - 1.2 * s, 0.75 * s, 0.9 - s, 0.62 * s, 0.9 - 0.45 * s);
    g.bezierCurveTo(0.55 * s, 0.9, -0.55 * s, 0.9, -0.62 * s, 0.9 - 0.45 * s);
    g.bezierCurveTo(-0.65 * s, 0.9 - 0.9 * s, -0.1 * s, 0.9 - 1.1 * s, 0.05 * s, 0.9 - 1.8 * s);
    g.fill();
  }
};
const pig: Art = g => {
  disc(g, '#e79aa8', 0, 0.05, 0.78, 0.55);
  disc(g, '#e79aa8', 0.62, -0.1, 0.33);
  disc(g, '#d57f90', 0.88, -0.03, 0.1, 0.14);
  shape(g, '#d57f90', [
    [0.45, -0.35],
    [0.5, -0.66],
    [0.7, -0.38],
  ]);
  for (const x of [-0.45, 0.35]) fill(g, '#d57f90', x, 0.45, 0.18, 0.35);
  disc(g, '#3a2226', 0.68, -0.17, 0.04);
  fill(g, '#8c4654', -0.2, -0.47, 0.35, 0.05);
  disc(g, '#e5b93c', -0.02, -0.7, 0.17);
  line(g, '#d57f90', 0.06, [
    [-0.76, -0.02],
    [-0.92, -0.12],
    [-0.86, -0.24],
  ]);
};
const car: Art = g => {
  shape(g, '#c4503a', [
    [-0.95, 0.12],
    [-0.65, 0.04],
    [-0.42, -0.36],
    [0.32, -0.36],
    [0.6, 0.02],
    [0.95, 0.1],
    [0.95, 0.42],
    [-0.95, 0.42],
  ]);
  shape(g, '#cfe3ec', [
    [-0.52, 0.02],
    [-0.36, -0.27],
    [-0.06, -0.27],
    [-0.06, 0.02],
  ]);
  shape(g, '#cfe3ec', [
    [0.02, 0.02],
    [0.02, -0.27],
    [0.27, -0.27],
    [0.46, 0.02],
  ]);
  for (const x of [-0.55, 0.55]) {
    disc(g, '#26262a', x, 0.42, 0.21);
    disc(g, '#c6cbd0', x, 0.42, 0.1);
  }
  disc(g, '#fbe59a', 0.9, 0.18, 0.06);
};
const masks: Art = g => {
  for (const [x, y, c, m, t] of [
    [-0.36, -0.12, '#d9b14a', 1, -0.15],
    [0.38, 0.12, '#8f6fb0', -1, 0.15],
  ] as [number, number, string, number, number][]) {
    g.save();
    g.translate(x, y);
    g.rotate(t);
    g.fillStyle = c;
    g.beginPath();
    g.moveTo(-0.45, -0.5);
    g.lineTo(0.45, -0.5);
    g.bezierCurveTo(0.48, 0.25, 0.25, 0.62, 0, 0.66);
    g.bezierCurveTo(-0.25, 0.62, -0.48, 0.25, -0.45, -0.5);
    g.fill();
    for (const e of [-0.2, 0.2]) disc(g, '#2b2226', e, -0.15, 0.1, 0.06, e * m);
    line(g, '#2b2226', 0.07, [
      [-0.22, 0.25 - 0.05 * m],
      [0, 0.25 + 0.1 * m],
      [0.22, 0.25 - 0.05 * m],
    ]);
    g.restore();
  }
};
const camera: Art = g => {
  round(g, '#3a3d44', -0.85, -0.42, 1.7, 1.05, 0.14);
  fill(g, '#b9bec4', -0.85, -0.2, 1.7, 0.12);
  round(g, '#3a3d44', -0.3, -0.62, 0.6, 0.3, 0.06);
  disc(g, '#b9bec4', 0, 0.16, 0.4);
  disc(g, '#20242b', 0, 0.16, 0.32);
  disc(g, '#4b6d8c', 0, 0.16, 0.2);
  disc(g, '#cfe0ee', -0.08, 0.08, 0.06);
  disc(g, '#d9b14a', 0.62, -0.3, 0.07);
};
const pot: Art = g => {
  round(g, '#c4503a', -0.75, -0.1, 1.5, 0.72, 0.16);
  round(g, '#d9674f', -0.82, -0.24, 1.64, 0.2, 0.08);
  round(g, '#c4503a', -0.68, -0.36, 1.36, 0.14, 0.06);
  disc(g, '#8c3322', 0, -0.42, 0.11, 0.08);
  for (const x of [-0.98, 0.76]) round(g, '#8c3322', x, 0, 0.22, 0.14, 0.05);
  for (const x of [-0.3, 0, 0.3])
    line(g, 'rgb(120 110 100 / 45%)', 0.05, [
      [x, -0.55],
      [x + 0.07, -0.68],
      [x - 0.03, -0.8],
      [x + 0.05, -0.95],
    ]);
};
const sweater: Art = g => {
  shape(g, '#3f7a6b', [
    [-0.5, -0.65],
    [0.5, -0.65],
    [0.95, 0.35],
    [0.7, 0.48],
    [0.48, 0.02],
    [0.48, 0.8],
    [-0.48, 0.8],
    [-0.48, 0.02],
    [-0.7, 0.48],
    [-0.95, 0.35],
  ]);
  disc(g, '#f3ead2', 0, -0.66, 0.24, 0.13);
  for (const [y, c] of [
    [-0.18, '#e8c35a'],
    [0.12, '#d9694f'],
    [0.42, '#e8c35a'],
  ] as [number, string][])
    line(
      g,
      c,
      0.06,
      Array.from({ length: 13 }, (_, i) => [-0.45 + i * 0.075, y + (i % 2 ? 0.07 : -0.07)]),
    );
  fill(g, '#2f6054', -0.48, 0.72, 0.96, 0.08);
};
const bunting: Art = g => {
  line(g, '#6a5a44', 0.03, [
    [-1.5, -0.3],
    [-0.8, 0],
    [0, 0.1],
    [0.8, 0],
    [1.5, -0.3],
  ]);
  for (let i = 0; i < 9; i++) {
    const x = -1.3 + i * 0.325;
    const y = 0.1 - 0.18 * x * x;
    shape(g, ['#d1503f', '#e9b23a', '#3f86a8', '#5d9a52'][i % 4], [
      [x - 0.13, y],
      [x + 0.13, y],
      [x, y + 0.36],
    ]);
  }
};
const stork: Art = g => {
  disc(g, '#fff', -0.1, 0, 0.5, 0.3, -0.2);
  shape(g, '#33363d', [
    [-0.85, 0.12],
    [-0.3, -0.02],
    [-0.42, 0.24],
  ]);
  line(g, '#fff', 0.13, [
    [0.28, -0.1],
    [0.36, -0.42],
    [0.46, -0.58],
  ]);
  disc(g, '#fff', 0.48, -0.62, 0.14);
  shape(g, '#e08a34', [
    [0.58, -0.68],
    [0.62, -0.55],
    [1, -0.42],
  ]);
  disc(g, '#222', 0.51, -0.65, 0.025);
  for (const x of [-0.12, 0.04])
    line(g, '#e08a34', 0.045, [
      [x, 0.26],
      [x + 0.02, 0.9],
      [x + 0.15, 0.9],
    ]);
  shape(g, '#a9d3e6', [
    [0.86, -0.42],
    [0.66, -0.05],
    [1.06, -0.05],
  ]);
  disc(g, '#a9d3e6', 0.86, 0, 0.23, 0.19);
};
const beach: Art = g => {
  fade(g, '#4fb0dc', '#cdeef4', -1.5, -1, 3, 1);
  fade(g, '#2b93b8', '#7fd0d4', -1.5, -0.12, 3, 0.45);
  shape(g, '#f1dba6', [
    [-1.5, 0.3],
    [-0.4, 0.2],
    [0.6, 0.32],
    [1.5, 0.18],
    [1.5, 1],
    [-1.5, 1],
  ]);
  disc(g, '#fff3c0', -0.95, -0.6, 0.15);
  line(g, '#f4f0e6', 0.04, [
    [0.65, 0.72],
    [0.48, -0.25],
  ]);
  for (let i = 0; i < 6; i++)
    shape(g, i % 2 ? '#fff' : '#d8483c', [
      [0.46, -0.4],
      [-0.1 + i * 0.2, 0.05 - i * 0.03],
      [0.1 + i * 0.2, 0.02 - i * 0.03],
    ]);
  shape(g, '#3f86a8', [
    [-0.7, 0.42],
    [0.2, 0.35],
    [0.3, 0.5],
    [-0.65, 0.58],
  ]);
  line(g, '#fff', 0.03, [
    [-0.66, 0.5],
    [0.24, 0.42],
  ]);
};
const peaks: Art = g => {
  fade(g, '#f0a66a', '#fbe6c0', -1.5, -1, 3, 1.3);
  disc(g, '#fff3cf', 0.15, -0.28, 0.17);
  shape(g, '#8a7fa6', [
    [-1.5, 0.3],
    [-1.1, -0.35],
    [-0.6, 0.1],
    [-0.1, -0.62],
    [0.45, 0.02],
    [0.95, -0.45],
    [1.5, 0.3],
  ]);
  shape(g, '#fff', [
    [-0.26, -0.4],
    [-0.1, -0.62],
    [0.09, -0.4],
    [-0.02, -0.33],
    [-0.12, -0.4],
  ]);
  shape(g, '#566f7a', [
    [-1.5, 0.35],
    [-0.7, 0],
    [0, 0.4],
    [0.8, 0.08],
    [1.5, 0.4],
    [1.5, 0.6],
    [-1.5, 0.6],
  ]);
  fill(g, '#3d5f4b', -1.5, 0.3, 3, 0.7);
  for (let i = 0; i < 13; i++) {
    const x = -1.4 + i * 0.235;
    const y = 0.75 + (i % 3) * 0.07;
    shape(g, i % 2 ? '#2d4a39' : '#35563f', [
      [x - 0.13, y],
      [x, y - 0.5],
      [x + 0.13, y],
    ]);
  }
};
const cone: Art = g => {
  shape(g, '#d9a05a', [
    [-0.36, 0],
    [0.36, 0],
    [0, 0.95],
  ]);
  for (const x of [-0.18, 0.02]) {
    line(g, '#b57d3c', 0.025, [
      [x - 0.12, 0.04],
      [x + 0.12, 0.56],
    ]);
    line(g, '#b57d3c', 0.025, [
      [x + 0.28, 0.04],
      [x, 0.6],
    ]);
  }
  disc(g, '#f3b7c4', 0, -0.25, 0.46);
  for (const x of [-0.32, -0.02, 0.29]) disc(g, '#f3b7c4', x, 0, 0.17, 0.13);
  disc(g, '#fbdde3', -0.16, -0.4, 0.12);
  disc(g, '#c1303c', 0.05, -0.76, 0.12);
};
const clamp: Art = g => {
  fill(g, '#8d959b', -0.95, -0.62, 1.9, 0.17);
  for (let i = 0; i < 17; i++) fill(g, '#6c747a', -0.9 + i * 0.11, -0.62, 0.03, 0.05);
  for (const x of [-0.85, 0.32]) round(g, '#d9682a', x, -0.72, 0.24, 1, 0.05);
  fill(g, '#c69a5e', -0.6, -0.02, 0.92, 0.26);
  line(g, '#a87c42', 0.02, [
    [-0.55, 0.08],
    [0.27, 0.06],
  ]);
  round(g, '#8d959b', 0.5, 0.06, 0.34, 0.1, 0.02);
  round(g, '#b98549', 0.72, -0.02, 0.28, 0.26, 0.07);
};
const pane: Art = g => {
  fill(g, '#fff', -0.75, -0.9, 1.5, 1.7);
  fill(g, '#8fc3dd', -0.65, -0.8, 1.3, 1.5);
  shape(g, 'rgb(255 255 255 / 45%)', [
    [-0.1, -0.8],
    [0.25, -0.8],
    [-0.4, 0.7],
    [-0.65, 0.7],
    [-0.65, 0.5],
  ]);
  fill(g, '#fff', -0.04, -0.8, 0.08, 1.5);
  fill(g, '#fff', -0.65, -0.1, 1.3, 0.08);
  fill(g, '#e3e0d6', -0.85, 0.78, 1.7, 0.12);
};
const umbrella =
  (color: string): Art =>
  g => {
    line(g, '#4a3a2c', 0.07, [
      [0, -0.8],
      [0, 0.65],
      [0.08, 0.8],
      [0.22, 0.8],
      [0.28, 0.66],
    ]);
    g.fillStyle = color;
    g.beginPath();
    g.arc(0, -0.05, 0.85, Math.PI, 0);
    for (const x of [0.57, 0, -0.57]) g.arc(x, -0.05, 0.285, 0, Math.PI, true);
    g.fill();
    line(g, 'rgb(0 0 0 / 25%)', 0.03, [
      [-0.28, -0.05],
      [-0.15, -0.6],
      [0, -0.88],
      [0.15, -0.6],
      [0.28, -0.05],
    ]);
  };
const swamp: Art = g => {
  fade(g, '#8fa79a', '#d5d9b4', -1.5, -1, 3, 1.2);
  fill(g, '#5c7350', -1.5, 0.1, 3, 0.9);
  for (const [x, h] of [
    [-1.1, 1],
    [-0.5, 0.8],
    [0.9, 1.1],
  ]) {
    shape(g, '#4f4a3a', [
      [x - 0.14, 0.35],
      [x - 0.04, 0.35 - h],
      [x + 0.05, 0.35 - h],
      [x + 0.15, 0.35],
    ]);
    for (const s of [-0.22, 0, 0.22])
      line(g, '#7d8f62', 0.05, [
        [x + s, 0.35 - h],
        [x + s * 1.2, 0.6 - h],
      ]);
    disc(g, '#5f7648', x, 0.32 - h, 0.36, 0.14);
  }
  for (const [x, y] of [
    [-0.3, 0.55],
    [0.5, 0.75],
    [1.1, 0.6],
  ])
    disc(g, '#86a35e', x, y, 0.17, 0.05);
  for (const x of [0.08, 0.26]) {
    disc(g, '#3f5a34', x, 0.38, 0.09);
    disc(g, '#f3e36a', x, 0.36, 0.045);
    disc(g, '#111', x, 0.36, 0.018, 0.04);
  }
  shape(g, '#3f5a34', [
    [-0.05, 0.4],
    [0.75, 0.42],
    [0.8, 0.5],
    [-0.05, 0.5],
  ]);
};
const crystal: Art = g => {
  shape(g, '#8c6a34', [
    [-0.5, 0.6],
    [0.5, 0.6],
    [0.66, 0.92],
    [-0.66, 0.92],
  ]);
  disc(g, '#5b4a94', 0, 0, 0.72);
  disc(g, '#8b78c8', -0.08, -0.08, 0.56);
  disc(g, '#c4b6ea', -0.24, -0.28, 0.2, 0.13, -0.6);
  for (const [x, y] of [
    [0.2, 0.1],
    [-0.15, 0.25],
    [0.3, -0.25],
  ]) {
    line(g, '#fff6c8', 0.03, [
      [x - 0.09, y],
      [x + 0.09, y],
    ]);
    line(g, '#fff6c8', 0.03, [
      [x, y - 0.09],
      [x, y + 0.09],
    ]);
  }
};
const mole: Art = g => {
  shape(g, '#7a5536', [
    [-1, 0.8],
    [-0.6, 0.25],
    [0, 0.1],
    [0.6, 0.25],
    [1, 0.8],
  ]);
  disc(g, '#4a4148', 0, 0, 0.42, 0.52);
  disc(g, '#6a5d66', 0, 0.08, 0.22, 0.17);
  disc(g, '#e58f9a', 0, 0.02, 0.1, 0.08);
  for (const x of [-0.17, 0.17]) {
    disc(g, '#111', x, -0.16, 0.035);
    g.strokeStyle = '#d9b14a';
    g.lineWidth = 0.035;
    g.beginPath();
    g.arc(x, -0.16, 0.12, 0, 7);
    g.stroke();
  }
  for (const x of [-0.42, 0.42]) disc(g, '#e58f9a', x, 0.33, 0.15, 0.09);
  shape(g, '#8f6642', [
    [-1, 0.85],
    [-0.55, 0.45],
    [0, 0.4],
    [0.55, 0.45],
    [1, 0.85],
  ]);
};
const slats: Art = g => {
  fill(g, '#cfe6ef', -0.75, -0.8, 1.5, 1.6);
  round(g, '#efe9da', -0.85, -0.92, 1.7, 0.16, 0.04);
  for (let i = 0; i < 9; i++) {
    fill(g, '#f7f2e4', -0.8, -0.7 + i * 0.16, 1.6, 0.11);
    fill(g, '#d2c9b2', -0.8, -0.6 + i * 0.16, 1.6, 0.02);
  }
  line(g, '#b8ad92', 0.02, [
    [0.6, -0.8],
    [0.6, 0.95],
  ]);
  disc(g, '#b8ad92', 0.6, 0.95, 0.05, 0.07);
};
const chimney: Art = g => {
  fill(g, '#a34c36', -0.45, -0.35, 0.9, 1.25);
  for (let y = 0; y < 7; y++) {
    line(g, '#d8c0ac', 0.02, [
      [-0.45, -0.2 + y * 0.17],
      [0.45, -0.2 + y * 0.17],
    ]);
    for (let x = 0; x < 3; x++)
      line(g, '#d8c0ac', 0.02, [
        [-0.32 + x * 0.3 + (y % 2) * 0.14, -0.2 + y * 0.17],
        [-0.32 + x * 0.3 + (y % 2) * 0.14, -0.03 + y * 0.17],
      ]);
  }
  fill(g, '#7f3a28', -0.55, -0.46, 1.1, 0.14);
  for (const [x, y, r] of [
    [0.05, -0.62, 0.15],
    [0.22, -0.78, 0.18],
    [0.5, -0.88, 0.14],
  ])
    disc(g, 'rgb(90 90 95 / 55%)', x, y, r);
};
const sun: Art = g => {
  for (let i = 0; i < 12; i++) {
    g.save();
    g.rotate((i * Math.PI) / 6);
    shape(g, '#f2a81d', [
      [-0.1, -0.62],
      [0.1, -0.62],
      [0, -0.96],
    ]);
    g.restore();
  }
  disc(g, '#ffd23e', 0, 0, 0.55);
  for (const x of [-0.2, 0.2]) round(g, '#222', x - 0.16, -0.18, 0.32, 0.2, 0.07);
  line(g, '#222', 0.05, [
    [-0.2, -0.12],
    [0.2, -0.12],
  ]);
  line(g, '#a86410', 0.05, [
    [-0.2, 0.2],
    [0, 0.29],
    [0.2, 0.2],
  ]);
};
const weight: Art = g => {
  fill(g, '#c9ced4', -0.95, -0.06, 1.9, 0.12);
  for (const s of [-1, 1]) {
    round(g, '#8b919c', s * 0.62 - 0.1, -0.55, 0.2, 1.1, 0.06);
    round(g, '#b3b8c2', s * 0.8 - 0.07, -0.38, 0.14, 0.76, 0.05);
  }
};
const sofa: Art = g => {
  round(g, '#3f7f8c', -0.85, -0.5, 1.7, 0.8, 0.14);
  for (const x of [-0.72, 0.02]) round(g, '#56a0ae', x, -0.05, 0.7, 0.36, 0.08);
  for (const x of [-1, 0.76]) round(g, '#357080', x, -0.2, 0.24, 0.72, 0.1);
  fill(g, '#357080', -0.8, 0.28, 1.6, 0.22);
  for (const x of [-0.8, 0.72]) fill(g, '#4a3524', x, 0.5, 0.08, 0.16);
};
const snail: Art = g => {
  disc(g, '#c9a46a', -0.05, 0.55, 0.8, 0.16);
  line(g, '#c9a46a', 0.2, [
    [0.62, 0.5],
    [0.76, 0.12],
  ]);
  for (const x of [0.68, 0.88]) {
    line(g, '#c9a46a', 0.05, [
      [0.76, 0.1],
      [x, -0.2],
    ]);
    disc(g, '#222', x, -0.22, 0.05);
  }
  disc(g, '#7a4fa0', -0.15, 0.08, 0.52);
  disc(g, '#9a72bf', -0.15, 0.08, 0.38);
  disc(g, '#7a4fa0', -0.12, 0.1, 0.24);
  disc(g, '#9a72bf', -0.1, 0.1, 0.12);
  for (const y of [-0.2, 0.1, 0.4])
    line(g, '#fff', 0.05, [
      [-1.35, y],
      [-0.85, y],
    ]);
};
const tub: Art = g => {
  round(g, '#7a4e2e', -0.95, 0, 1.9, 0.8, 0.08);
  for (let i = 1; i < 10; i++)
    line(g, '#5c3820', 0.02, [
      [-0.95 + i * 0.19, 0.05],
      [-0.95 + i * 0.19, 0.78],
    ]);
  disc(g, '#5fb7cf', 0, 0, 0.95, 0.2);
  for (const [x, y, r] of [
    [-0.5, 0, 0.09],
    [-0.2, 0.07, 0.07],
    [0.15, -0.04, 0.1],
    [0.5, 0.04, 0.08],
  ])
    disc(g, '#e4f6fa', x, y, r, r * 0.6);
  g.save();
  g.translate(0.05, -0.2);
  disc(g, '#f3c62c', 0, 0.06, 0.24, 0.15);
  disc(g, '#f3c62c', 0.16, -0.14, 0.13);
  shape(g, '#e0762a', [
    [0.27, -0.17],
    [0.42, -0.11],
    [0.27, -0.07],
  ]);
  disc(g, '#222', 0.19, -0.17, 0.022);
  g.restore();
  for (const x of [-0.6, -0.2, 0.55])
    line(g, 'rgb(255 255 255 / 60%)', 0.05, [
      [x, -0.35],
      [x + 0.08, -0.52],
      [x - 0.04, -0.68],
      [x + 0.05, -0.88],
    ]);
};
const sign: Art = g => {
  fill(g, '#e8e4d8', -0.72, -0.95, 0.12, 1.9);
  fill(g, '#e8e4d8', -0.72, -0.8, 1.5, 0.1);
  fill(g, '#b02a2a', -0.45, -0.62, 1.15, 0.72);
  say(g, 'SOLD', 0.12, -0.12, { size: 0.42, font: FAT, align: 'center', color: '#fff' });
  g.save();
  g.translate(0.12, 0.28);
  g.rotate(-0.06);
  fill(g, '#f3c62c', -0.5, -0.1, 1, 0.22);
  say(g, 'SORT OF', 0, 0.07, { size: 0.17, align: 'center', bold: true });
  g.restore();
};
const dog: Art = g => {
  shape(g, '#8a5a34', [
    [-0.4, 0.3],
    [0.4, 0.3],
    [0.62, 1],
    [-0.62, 1],
  ]);
  shape(g, '#2f4a7a', [
    [-0.46, 0.42],
    [0.46, 0.42],
    [0.66, 1],
    [-0.66, 1],
  ]);
  shape(g, '#fff', [
    [-0.16, 0.42],
    [0.16, 0.42],
    [0, 0.85],
  ]);
  for (const s of [-1, 1]) {
    shape(g, '#b83a3a', [
      [0, 0.44],
      [s * 0.26, 0.31],
      [s * 0.26, 0.57],
    ]);
    disc(g, '#6b4326', s * 0.46, -0.12, 0.16, 0.38, -s * 0.2);
  }
  disc(g, '#8a5a34', 0, -0.12, 0.44, 0.47);
  disc(g, '#e7cda8', 0, 0.12, 0.25, 0.2);
  disc(g, '#26190f', 0, 0.02, 0.09, 0.065);
  line(g, '#26190f', 0.03, [
    [-0.12, 0.2],
    [0, 0.15],
    [0.12, 0.2],
  ]);
  for (const x of [-0.17, 0.17]) disc(g, '#26190f', x, -0.18, 0.05);
  fill(g, '#26262c', -0.34, -0.58, 0.68, 0.07);
  fill(g, '#26262c', -0.23, -0.98, 0.46, 0.42);
  fill(g, '#b83a3a', -0.23, -0.66, 0.46, 0.07);
};
const gadget: Art = g => {
  disc(g, '#f6efe0', 0, 0.28, 0.42, 0.52);
  g.save();
  g.rotate(-0.15);
  round(g, '#d9542e', -0.62, -0.62, 1.24, 0.22, 0.08);
  for (let i = 0; i < 11; i++) fill(g, '#d9542e', -0.57 + i * 0.108, -0.42, 0.05, 0.36);
  g.restore();
  for (const [x, y] of [
    [-0.8, -0.1],
    [0.8, 0],
    [0.62, 0.7],
  ]) {
    line(g, '#f3c62c', 0.04, [
      [x - 0.11, y],
      [x + 0.11, y],
    ]);
    line(g, '#f3c62c', 0.04, [
      [x, y - 0.11],
      [x, y + 0.11],
    ]);
  }
};
const candle =
  (color: string): Art =>
  g => {
    round(g, 'rgb(255 255 255 / 55%)', -0.46, -0.2, 0.92, 1.1, 0.09);
    round(g, color, -0.4, 0.05, 0.8, 0.8, 0.06);
    fill(g, '#fdfaf0', -0.3, 0.25, 0.6, 0.36);
    line(g, '#333', 0.03, [
      [0, 0.06],
      [0, -0.12],
    ]);
    at(g, 0, -0.32, 0.24, flame);
  };

const NICE = ['FIRST CLASS', 'POSTAGE', 'PAID'];
/** A picture that fills a postcard up to a white edge. */
const view = (art: Art, words: (g: G, w: number, h: number) => void) => (g: G, w: number, h: number, s: number) => {
  paper(g, '#fff', w, h, s);
  g.save();
  g.beginPath();
  g.rect(5, 5, w - 10, h - 10);
  g.clip();
  at(g, w / 2, h / 2, w / 2.9, art);
  g.restore();
  words(g, w, h);
};

export const MORE: Record<string, (g: G, w: number, h: number, seed: number) => void> = {
  phone: letter({
    paper: '#eef4f1',
    from: ['Ding Dong Telephone', 'Still the one with the cord'],
    logo: phone,
    tint: '#2f5f56',
    bulk: NICE,
    shout: (g, w, h) => say(g, 'Your bill. Please hold', w - 14, h - 12, { size: 5, color: '#2f5f56', align: 'right' }),
  }),
  oil: letter({
    paper: '#fbf1e6',
    from: ['Warm & Cozy Heating', 'Your boiler says hello'],
    logo: flame,
    tint: '#a8431a',
    bulk: NICE,
    shout: (g, w, h) => {
      fill(g, '#d9541e', 0, 0, 4, h);
      say(g, 'Invoice enclosed. Sit by the fire first', w - 14, h - 12, {
        size: 4.6,
        color: '#a8431a',
        align: 'right',
      });
    },
  }),
  bank: letter({
    from: ['Mattress Savings Bank', 'Safer than under yours'],
    logo: pig,
    tint: '#8c4654',
    bulk: NICE,
    shout: (g, w, h) => {
      say(g, 'Monthly statement', w - 14, h - 20, { size: 6.4, bold: true, color: '#8c4654', align: 'right' });
      say(g, 'You earned interest: 11 cents', w - 14, h - 12, { size: 4.4, color: '#666', align: 'right' });
    },
  }),
  school: letter({
    paper: '#f4efd9',
    from: ['Mild Suburbia School', 'Office of Good Tries'],
    logo: book,
    tint: '#27465a',
    window: false,
    stamp: ['#a8583a', book],
    shout: (g, _w, h) => {
      g.save();
      g.translate(16, h - 14);
      g.rotate(-0.05);
      g.strokeStyle = '#b3261c';
      g.lineWidth = 0.7;
      g.strokeRect(0, -9, 70, 13);
      say(g, 'REPORT CARD. SIT DOWN FIRST', 35, 0, {
        size: 5.2,
        bold: true,
        align: 'center',
        color: '#b3261c',
        wide: 64,
      });
      g.restore();
    },
  }),
  mechanic: letter({
    paper: '#e8ecef',
    from: ['Dent & Daughter', 'Auto repair'],
    logo: car,
    tint: '#7a2f20',
    window: false,
    stamp: ['#b9c9d3', car],
    shout: (g, _w, h) =>
      say(g, 'It was only the gas cap. No charge', 12, h - 11, { size: 9, font: HAND, color: '#33405a' }),
  }),
  tickets: letter({
    paper: '#3b2846',
    from: ['The Old Playhouse'],
    logo: masks,
    tint: '#f0d58a',
    window: false,
    name: '',
    bulk: NICE,
    shout: (g, w, _h) => {
      round(g, '#f0d58a', 60, 38, 130, 48, 3);
      for (let i = 0; i < 9; i++) for (const x of [60, 190]) disc(g, '#3b2846', x, 41 + i * 5.3, 1.3);
      say(g, 'ADMIT TWO', 125, 55, { size: 13, font: TITLE, align: 'center', color: '#3b2846' });
      say(g, 'Row Q. Bring a tall cushion', 125, 65, { size: 5.4, align: 'center', color: '#3b2846' });
      say(g, 'THE NEIGHBORS, THIS HOUSE', 125, 78, { size: 4.2, font: PLAIN, align: 'center', color: '#3b2846' });
      g.strokeStyle = '#d9c8e6';
      g.lineWidth = 0.4;
      g.strokeRect(w - 36, 9, 27, 17);
      many(g, NICE, w - 22.5, 14.2, 4.6, { size: 3.1, align: 'center', color: '#d9c8e6', font: PLAIN });
    },
  }),
  photos: (g, w, h, s) => {
    paper(g, '#cfae7c', w, h, s);
    fill(g, '#fbfbf6', 38, 56, 92, 36);
    many(g, ['THE NEIGHBORS', 'THIS HOUSE', 'MILD SUBURBIA'], 44, 67, 7, { size: 5.4, font: PLAIN });
    g.save();
    g.translate(14, h - 14);
    g.rotate(-0.03);
    say(g, 'PHOTOS. DO NOT BEND', 0, 0, { size: 13, font: FAT, color: '#b3261c', wide: 150 });
    g.restore();
    at(g, 27, 26, 15, camera);
    say(g, 'One-Hour Prints', 48, 24, { size: 9, font: TITLE, color: '#4a3520' });
    say(g, 'Took us four weeks', 48, 33, { size: 5.6, slant: true, color: '#4a3520' });
    paid(g, w - 36, 9, NICE, '#4a3520');
  },
  thanks: (g, w, h, s) => {
    written('#e6efd9', ['#cfe0b8', pot], 'The Neighbors', '#3c5a2a')(g, w, h, s);
    say(g, 'Thank you for the casserole!', 11, 17, { size: 8.6, font: HAND, color: '#a8431a', wide: 78 });
    say(g, 'We think it was a casserole.', 11, h - 11, { size: 7.4, font: HAND, color: '#3c5a2a' });
    at(g, w - 30, h - 32, 19, pot);
  },
  knitter: (g, w, h, s) => {
    written('#f2dcd6', ['#ead9a8', sweater], 'My dears', '#6b3a52')(g, w, h, s);
    at(g, 27, 26, 17, sweater);
    say(g, 'There is a sweater coming. One for each of you.', 12, h - 11, {
      size: 7.4,
      font: HAND,
      color: '#6b3a52',
      wide: w - 24,
    });
  },
  party: (g, w, h, s) => {
    paper(g, '#fdf3cf', w, h, s);
    at(g, w / 2, 14, w / 2.7, bunting);
    say(g, 'Block Party!', w / 2, 66, { size: 25, font: TITLE, align: 'center', color: '#a8431a' });
    many(
      g,
      [
        'Saturday, on our street. All of it.',
        'Bring a chair and something to share.',
        'The one with the drums is not invited.',
      ],
      w / 2,
      82,
      10.4,
      { size: 8, font: HAND, align: 'center', color: '#33405a' },
    );
    say(g, 'To: the house with the porch', w / 2, h - 9, { size: 6.4, font: HAND, align: 'center', color: '#5d7a3f' });
  },
  baby: (g, w, h, s) => {
    written('#cfe4ee', ['#e39aa8', flower('#fff')], 'The Neighbors', '#2d5070')(g, w, h, s);
    at(g, w - 32, h - 34, 24, stork);
    say(g, 'Big news!', 11, 19, { size: 12, font: HAND, color: '#2d5070' });
    say(g, 'Very small news, really.', 11, h - 11, { size: 7.4, font: HAND, color: '#2d5070' });
  },
  beach: view(beach, (g, _w, h) => {
    say(g, 'Sunny Side', 42, 24, { size: 17, font: TITLE, color: '#fff' });
    say(g, 'Wish you were here. Bring sunscreen!', 12, h - 9, { size: 6.4, font: HAND, color: '#6b4a1a' });
  }),
  mountain: view(peaks, (g, w, h) => {
    say(g, 'The Big Hills', w / 2, 23, { size: 16, font: TITLE, align: 'center', color: '#6b3a2a' });
    say(g, 'We took the wrong trail. Lovely view, though', w / 2, h - 10, {
      size: 6.4,
      font: HAND,
      align: 'center',
      color: '#fff',
    });
  }),
  mixup: note(
    '#e9e2f2',
    [
      'Your mail came to me again.',
      'I only read the postcards.',
      'Your friend had a nice time',
      'at the lake.',
      'Coffee on Tuesday?',
    ],
    umbrella('#b84a6b'),
    '#4a3570',
    7.4,
  ),
  scoop: (g, w, h, s) => {
    paper(g, '#e3f3ee', w, h, s);
    for (let i = 0; i < 10; i++) fill(g, i % 2 ? '#fff' : '#f3b7c4', (i * w) / 10, 0, w / 10, 16);
    for (let i = 0; i < 10; i++) disc(g, i % 2 ? '#fff' : '#f3b7c4', ((i + 0.5) * w) / 10, 16, w / 20);
    at(g, w - 32, 62, 32, cone);
    say(g, 'One Free Scoop', 10, 45, { size: 16, font: TITLE, color: '#a8385a', wide: 90 });
    say(g, 'Really free. We checked twice.', 10, 58, { size: 6.6, color: '#33524a' });
    say(g, 'The Cold Spoon', 10, 82, { size: 9, bold: true, color: '#a8385a' });
    say(g, 'Closed when it rains', 10, 90, { size: 5.4, slant: true, color: '#33524a' });
  },
  clamps: (g, w, h, s) => {
    paper(g, '#e9e6dd', w, h, s);
    fill(g, '#27333d', 0, 0, w, 60);
    say(g, 'CLAMPS', w / 2, 38, { size: 38, font: FAT, align: 'center', color: '#f0a23a', wide: w - 24 });
    say(g, 'and a few other tools', w / 2, 52, { size: 9, align: 'center', color: '#e9e6dd' });
    at(g, w / 2, 134, 74, clamp);
    many(g, ['New: a clamp that holds clamps', 'You never have enough. We counted', 'Page 9: glue'], w / 2, 212, 12.4, {
      size: 9,
      align: 'center',
      color: '#27333d',
    });
    say(g, 'THE NEIGHBORS', 12, h - 6, { size: 4.2, font: PLAIN, color: '#666' });
  },

  windows: letter({
    from: ['Pane & Simple Windows'],
    logo: pane,
    tint: '#24638a',
    name: 'WINDOW OWNER',
    shout: (g, w, h) => {
      say(g, 'WE NOTICED', w - 14, 48, { size: 11, font: FAT, align: 'right', color: '#24638a' });
      say(g, 'YOUR WINDOWS', w - 14, 61, { size: 13, font: FAT, align: 'right', color: '#24638a', wide: 92 });
      say(g, 'All 19 of them. From the sidewalk', w - 14, h - 14, { size: 4.6, align: 'right', color: '#556' });
    },
  }),
  insurance: letter({
    paper: '#eef0fa',
    from: ['Double Umbrella', 'Insurance for your insurance'],
    logo: umbrella('#3a4fa0'),
    tint: '#3a4fa0',
    name: 'CAREFUL RESIDENT',
    shout: (g, w, h) => {
      at(g, w - 70, 60, 20, umbrella('#c4503a'));
      at(g, w - 40, 64, 17, umbrella('#3a4fa0'));
      say(g, 'What if the umbrella needs an umbrella?', w - 14, h - 9, {
        size: 5.2,
        bold: true,
        align: 'right',
        color: '#3a4fa0',
      });
    },
  }),
  survey: letter({
    from: ['National Survey of Surveys', 'Your opinion of opinions matters'],
    tint: '#4a4a55',
    name: 'RANDOM RESIDENT',
    shout: (g, w, h) => {
      say(g, 'Do you like surveys?', 134, 52, { size: 7.4, bold: true });
      for (const [i, t] of ['Yes', 'Very yes', 'Send me more'].entries()) {
        g.strokeStyle = '#333';
        g.lineWidth = 0.5;
        g.strokeRect(134, 58 + i * 9, 5, 5);
        say(g, t, 143, 62.6 + i * 9, { size: 5.4 });
      }
      say(g, 'Takes only 48 pages', w - 12, h - 8, { size: 4.4, align: 'right', color: '#777' });
    },
  }),
  rate: letter({
    paper: '#fdeedd',
    from: ['Rate Reduction Desk'],
    tint: '#9b1d1d',
    name: 'CURRENT RESIDENT',
    bulk: ['BULK RATE', 'BULKIER', 'THAN MOST'],
    shout: (g, w, h) => {
      g.save();
      g.translate(w - 62, 62);
      g.rotate(-0.09);
      g.strokeStyle = '#b3261c';
      g.lineWidth = 1.2;
      g.strokeRect(-46, -15, 92, 28);
      say(g, 'SECOND NOTICE', 0, 5, { size: 13, font: FAT, align: 'center', color: '#b3261c', wide: 84 });
      g.restore();
      say(g, 'Our ninth second notice this month', w - 14, h - 9, { size: 4.6, align: 'right', color: '#6b4a3a' });
    },
  }),
  million: letter({
    paper: '#fff6c9',
    from: ['Grand Prize Headquarters'],
    tint: '#7a5a06',
    name: 'RESIDENT NO. 1,000,000',
    shout: (g, w, _h) => {
      burst(g, '#d9a51e', w - 62, 62, 34, 22);
      burst(g, '#f3d25a', w - 62, 62, 28, 22);
      say(g, 'YOU ARE', w - 62, 55, { size: 7, font: FAT, align: 'center', color: '#7a2f10' });
      say(g, '1,000,000th!', w - 62, 66, { size: 9.4, font: FAT, align: 'center', color: '#b3261c', wide: 48 });
      say(g, 'again', w - 62, 75, { size: 6, font: HAND, align: 'center', color: '#7a2f10' });
    },
  }),
  renewal: letter({
    paper: '#d9ecf5',
    from: ['Gutters Weekly', 'Subscriptions'],
    tint: '#1d4d6b',
    name: 'FORMER READER',
    shout: (g, w, h) => {
      fill(g, '#1d4d6b', 130, 42, w - 130, 30);
      say(g, 'LAST CHANCE', w - 10, 63, { size: 17, font: FAT, align: 'right', color: '#ffe27a', wide: 92 });
      say(g, 'Same as the last eleven last chances', w - 10, 82, { size: 4.8, align: 'right', color: '#1d4d6b' });
      say(g, 'The gutters miss you', w - 10, h - 8, { size: 5.4, slant: true, align: 'right', color: '#1d4d6b' });
    },
  }),
  roofer: (g, w, h, s) => {
    paper(g, '#f3e6ee', w, h, s);
    folds(g, w, h);
    g.strokeStyle = '#a8839a';
    g.lineWidth = 0.7;
    g.strokeRect(6, 6, w - 12, h - 12);
    say(g, 'You Are Invited', w / 2, 58, { size: 20, font: TITLE, align: 'center', color: '#6b3a55' });
    say(g, 'to a free dinner', w / 2, 72, { size: 9, font: TITLE, align: 'center', color: '#6b3a55' });
    say(g, 'and a short talk about shingles. Four hours', w / 2, 90, { size: 5.6, align: 'center', color: '#8a6a7c' });
    say(g, 'RESIDENT + 1', w / 2, 110, { size: 5, font: PLAIN, align: 'center', color: '#444' });
    paid(g, w - 38, 12, undefined, '#8a6a7c');
    at(g, 27, 27, 13, house);
  },
  swamp: view(swamp, (g, w, h) => {
    say(g, 'OWN 1/52 OF PARADISE', w / 2, 22, { size: 12, font: FAT, align: 'center', color: '#fff', wide: w - 24 });
    say(g, 'Swamp Vista Timeshares. Your week is the wet one', w / 2, h - 10, {
      size: 5.6,
      bold: true,
      align: 'center',
      color: '#f4f0d0',
    });
  }),
  psychic: (g, w, h, s) => {
    paper(g, '#2d2352', w, h, s);
    const r = dice(s);
    for (let i = 0; i < 40; i++) disc(g, 'rgb(255 246 200 / 60%)', r() * w, r() * h, 0.3 + r() * 0.5);
    at(g, w - 36, 52, 32, crystal);
    say(g, 'Madame Maybe', 10, 26, { size: 13, font: TITLE, color: '#f0d58a', wide: 88 });
    say(g, 'sees all. More or less', 10, 36, { size: 6, slant: true, color: '#d9c8e6' });
    many(g, ['You will soon hold', 'a card with an owl on it.', 'No? Then a ball.'], 10, 56, 9.4, {
      size: 7.4,
      font: HAND,
      color: '#fff',
    });
    say(g, 'Palms, tea leaves, parking', 10, h - 9, { size: 5, color: '#f0d58a' });
  },
  moles: (g, w, h, s) => {
    paper(g, '#e6d9b8', w, h, s);
    fill(g, '#8fae5a', 0, 78, w, h - 78);
    at(g, w - 36, 56, 33, mole);
    say(g, 'MOLES?', 10, 34, { size: 25, font: FAT, color: '#4a3520', wide: 78 });
    say(g, 'We can hear them from here', 10, 46, { size: 6.4, bold: true, color: '#4a3520', wide: 78 });
    say(g, 'Holes & Sons', 10, 90, { size: 8.4, bold: true, color: '#26381a' });
    say(g, 'We knock. They leave', 10, 97, { size: 4.8, color: '#26381a' });
  },
  blinds: (g, w, h, s) => {
    paper(g, '#fbf7ec', w, h, s);
    at(g, w - 36, 50, 34, slats);
    say(g, "You can't miss", 10, 25, { size: 12, font: TITLE, color: '#6b5b36', wide: 78 });
    say(g, 'our blinds', 10, 40, { size: 15, font: TITLE, color: '#6b5b36', wide: 78 });
    many(g, ['Up. Down. Sideways.', 'Some of them even straight.'], 10, 60, 8, { size: 6, color: '#555' });
    say(g, 'Shady Dealers', 10, h - 11, { size: 8.4, bold: true, color: '#a87c2a' });
    bars(g, 88, h - 8, s, 48);
  },
  chimney: (g, w, h, s) => {
    paper(g, '#d6dbe0', w, h, s);
    at(g, w - 32, 54, 38, chimney);
    say(g, 'Your chimney', 10, 26, { size: 14, font: TITLE, color: '#26262a', wide: 88 });
    say(g, 'told us everything', 10, 41, { size: 14, font: TITLE, color: '#26262a', wide: 88 });
    many(g, ['Soot & Co. We come in black', 'and leave in black.', 'The carpet does, too.'], 10, 62, 8.4, {
      size: 6.2,
      color: '#444',
    });
    say(g, 'Ask about our second visit', 10, h - 8, { size: 4.6, slant: true, color: '#7a3b2a' });
  },
  solar: (g, w, h, s) => {
    paper(g, '#1f5f9b', w, h, s);
    fade(g, '#2f86c8', '#a7d7f0', 0, 0, w, h);
    at(g, w - 52, 56, 48, sun);
    say(g, 'THE SUN IS FREE', 10, 42, { size: 22, font: FAT, color: '#fff', wide: 112 });
    say(g, 'We are not', 10, 62, { size: 17, font: TITLE, color: '#ffe27a' });
    for (let i = 0; i < 6; i++) {
      shape(g, '#16305a', [
        [10 + i * 33, 134],
        [18 + i * 33, 112],
        [47 + i * 33, 112],
        [40 + i * 33, 134],
      ]);
      line(g, '#6f9ac8', 0.5, [
        [14 + i * 33, 123],
        [43.5 + i * 33, 123],
      ]);
      line(g, '#6f9ac8', 0.5, [
        [25 + i * 33, 134],
        [32 + i * 33, 112],
      ]);
    }
    say(g, 'Works all day. Except at night, in clouds, and on Sundays', 10, 100, {
      size: 6.2,
      bold: true,
      color: '#0f2f55',
    });
  },
  gym: (g, w, h, s) => {
    paper(g, '#26262c', w, h, s);
    shape(g, '#e0432a', [
      [0, 0],
      [w, 0],
      [w, 34],
      [0, 58],
    ]);
    say(g, 'JOIN TODAY!', 10, 34, { size: 27, font: FAT, color: '#fff', wide: 140 });
    say(g, 'Visit never', 10, 78, { size: 21, font: TITLE, color: '#f3c62c' });
    at(g, w - 52, 88, 42, weight);
    many(g, ['No pressure. No questions.', 'We only need the card number.'], 10, 96, 10, {
      size: 7.4,
      color: '#e6e6ea',
    });
    say(g, 'Iron Maybe Fitness', 10, h - 9, { size: 7.4, bold: true, color: '#e0432a' });
  },
  sofas: (g, w, h, s) => {
    paper(g, '#fff', w, h, s);
    fill(g, '#ffd93b', 0, 0, w, 66);
    say(g, 'CLOSING FOREVER!', w / 2, 34, { size: 27, font: FAT, align: 'center', color: '#c01818', wide: w - 20 });
    say(g, '23rd year in a row. Everything must go. Again', w / 2, 54, {
      size: 8,
      bold: true,
      align: 'center',
      color: '#26262a',
    });
    at(g, w - 60, 100, 46, sofa);
    say(g, 'Sofa Kingdom', 10, 86, { size: 14, font: TITLE, color: '#357080' });
    many(g, ['Buy one, get it', 'Zero down, zero up', 'Pillows while they are fluffy'], 10, 101, 10, {
      size: 7,
      color: '#444',
    });
  },
  internet: (g, w, h, s) => {
    paper(g, '#4b2a7a', w, h, s);
    at(g, w - 56, 78, 44, snail);
    say(g, 'INTERNET', 10, 38, { size: 28, font: FAT, color: '#fff', wide: 112 });
    say(g, 'so fast', 10, 56, { size: 16, font: TITLE, color: '#7fe0d0' });
    many(g, ['this ad arrived before', 'we had the idea.'], 10, 74, 10.6, { size: 8.4, color: '#e6daf6' });
    round(g, '#7fe0d0', 10, 100, 96, 17, 8);
    say(g, 'Up to some speed*', 58, 111.6, { size: 7.8, bold: true, align: 'center', color: '#2d1850' });
    say(g, '* at 4 in the morning, next to the box', 10, h - 8, { size: 4.6, color: '#c4b0e0' });
  },
  hottub: (g, w, h, s) => {
    paper(g, '#f6efe2', w, h, s);
    fade(g, '#e98a5a', '#f6d9b0', 0, 0, w, 70);
    at(g, w - 60, 82, 48, tub);
    say(g, 'HOT TUB EXPO', 10, 33, { size: 22, font: FAT, color: '#fff', wide: 124 });
    say(g, 'Seats eleven. Or one, properly', 10, 48, { size: 7.4, bold: true, color: '#5c2f18' });
    many(g, ['This weekend only.', 'Next weekend, too.', 'Duck not included.'], 10, 88, 11, {
      size: 8.4,
      color: '#5c3820',
    });
    say(g, 'Try one today. Please bring a towel', 10, h - 9, { size: 5.2, slant: true, color: '#7a5a40' });
  },
  realtor: (g, w, h, s) => {
    paper(g, '#eef3ea', w, h, s);
    fade(g, '#a7cfe6', '#e6f1f0', 0, 0, w, 90);
    fill(g, '#7fae5c', 0, 88, w, h - 88);
    at(g, w - 82, 62, 34, house);
    at(g, w - 28, 74, 30, sign);
    say(g, 'JUST SOLD!', 10, 34, { size: 25, font: FAT, color: '#b02a2a', wide: 92 });
    say(g, 'The house next door', 10, 48, { size: 8.6, bold: true, color: '#26381a', wide: 88 });
    say(g, 'They were very surprised.', 10, 60, { size: 7.4, font: HAND, color: '#26381a', wide: 82 });
    say(g, 'Are you next? I am very good at this', 10, 108, { size: 9.4, font: TITLE, color: '#fff' });
    say(g, "Open House Realty. We don't need a key", 10, 122, { size: 6.4, bold: true, color: '#e9f4dc' });
  },
  dogs: (g, w, h, s) => {
    paper(g, '#e9d9c3', w, h, s);
    fill(g, '#2f4a7a', 0, 0, w, 58);
    say(g, 'Dapper Dog', w / 2, 34, { size: 31, font: TITLE, align: 'center', color: '#f4e6cf', wide: w - 18 });
    say(g, 'Formal wear for four legs', w / 2, 52, { size: 7.4, align: 'center', color: '#c9d4ea' });
    g.save();
    g.beginPath();
    g.rect(0, 58, w, 142);
    g.clip();
    disc(g, '#dcc5a2', w / 2, 136, 66);
    at(g, w / 2, 134, 64, dog);
    g.restore();
    fill(g, '#b83a3a', 0, 198, w, 3);
    many(
      g,
      ['Vests, capes, one tiny monocle', 'Raincoats for dogs who hate rain', 'Cats: please do not ask again'],
      w / 2,
      216,
      12,
      { size: 8.6, align: 'center', color: '#3a2a1c' },
    );
    say(g, 'TO THE DOG OF THE HOUSE', w / 2, h - 7, { size: 4.2, font: PLAIN, align: 'center', color: '#7a6a55' });
  },
  gadgets: (g, w, h, s) => {
    paper(g, '#2a8c86', w, h, s);
    say(g, 'Things You', w / 2, 28, { size: 23, font: TITLE, align: 'center', color: '#fff' });
    say(g, "DON'T NEED", w / 2, 61, { size: 28, font: FAT, align: 'center', color: '#ffe27a', wide: w - 24 });
    burst(g, '#fff', w / 2, 132, 62, 24);
    at(g, w / 2, 132, 44, gadget);
    say(g, 'Finally: the egg comb', w / 2, 212, { size: 13, bold: true, align: 'center', color: '#fff', wide: w - 20 });
    many(
      g,
      ['A spoon with a map on it', 'Umbrella for soup. 2 sizes', 'Batteries that need batteries'],
      w / 2,
      226,
      9.6,
      { size: 7.2, align: 'center', color: '#d5f0ec' },
    );
    say(g, 'RESIDENT WITH A GARAGE', w - 10, h - 5, { size: 3.8, font: PLAIN, align: 'right', color: '#bfe4e0' });
  },
  candles: (g, w, h, s) => {
    paper(g, '#3d2f3a', w, h, s);
    fade(g, '#4a3946', '#7a5560', 0, 0, w, 200);
    say(g, 'Wick & Tired', w / 2, 38, { size: 28, font: TITLE, align: 'center', color: '#f6dfb8', wide: w - 20 });
    say(g, '400 candles. All of them smell', w / 2, 52, { size: 7.6, align: 'center', color: '#dcc3b8' });
    fill(g, '#5c3a2a', 0, 176, w, 10);
    for (const [x, c, t] of [
      [38, '#e8b0a0', 'Tuesday'],
      [100, '#a8c9a0', 'New Rake'],
      [162, '#e8d08a', 'Warm Soup'],
    ] as [number, string, string][]) {
      at(g, x, 124, 58, candle(c));
      say(g, t, x, 151.5, { size: 8, font: TITLE, align: 'center', color: '#4a3020', wide: 31 });
    }
    many(
      g,
      ['New: smells like the old one', 'Now also without smell', 'Our cat knocked this over: 40% off'],
      w / 2,
      212,
      13,
      { size: 9, align: 'center', color: '#f6dfb8' },
    );
    say(g, 'CURRENT RESIDENT', w / 2, h - 7, { size: 4.2, font: PLAIN, align: 'center', color: '#c4a89c' });
  },
};
