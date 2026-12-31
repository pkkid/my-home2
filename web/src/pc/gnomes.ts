// Off My Lawn on the PC of the office: garden gnomes follow a path through one of three gardens, and the visitor builds beside it. In Infinite there is no path:
// the gnomes cut across an open lawn from gate to gate, what stands there makes their way longer, and they never stop coming. Both ideas are old ones.
// Gnomes, towers, pictures, and sounds are our own.
import { dice, paper, sprite, wide, write, type Game, type Kit } from './kit';
import {
  COLS,
  Defense,
  GARDENS,
  SHORT,
  GATE,
  gate,
  LAST,
  MAKES,
  ROWS,
  STEP,
  wave,
  type Garden,
  type Gnome,
  type Kind,
  type Make,
  type News,
  type Tower,
} from './gnomes-rules';

type G = CanvasRenderingContext2D;
const S = 2;
const C = 24;
const PANEL = 282;
const TURNS = 16;
const LIGHT = '#ffe2b2';
const DIM = '#a9bfae';
const DARK = '#1c2a22';
const ORDER: Make[] = ['hose', 'mud', 'potato', 'zapper']; // S: how large a pixel of the lawn is. C: how many of them a cell is wide
const TOLD: Record<Make, [string, string, string]> = {
  hose: ['Garden hose', 'Quick and cheap', 'Weak against metal'],
  mud: ['Mud slinger', 'Slows them down', 'Not up in the air'],
  potato: ['Potato gun', 'Hits a whole group', 'Reaches far'],
  zapper: ['Bug zapper', 'Very strong', 'Only close by'],
};
const NEW: Record<number, string> = {
  1: 'Here they come',
  3: 'Scooters are fast',
  5: 'Metal keeps water off',
  6: 'Mud misses what flies',
  10: 'A big one takes 5 lives',
};
const NO = {
  path: 'Not on the path',
  wet: 'Too wet for that',
  taken: '',
  gate: 'The gates stay open',
  gnome: 'Somebody stands there',
  way: 'They need a way through',
};
const HATS = [
  ['#d8402f', '#a52c20'],
  ['#3f8fd0', '#2a659a'],
  ['#e8a52c', '#b57a18'],
  ['#8a5cc4', '#643f96'],
];
const BOOTS = '#4a3222';
const SKIN = {
  p: '#f2bd96',
  n: '#dd8f6c',
  k: '#23201e',
  w: '#f7f4ec',
  W: '#d5d0c4',
  b: '#3f7a4c',
  B: '#2c5937',
  y: '#e9c34a',
  o: BOOTS,
  s: '#b9c3ca',
  S: '#7f8b94',
  l: '#dfe7ec',
  t: '#33383c',
};
const HAT = [
  '...r......',
  '...rr.....',
  '..rrrr....',
  '..rrrrr...',
  '.RRRRRRR..',
  '..wpkpp...',
  '..wpppnn..',
  '.wwwwwww..',
  '.bwwwwwb..',
  '.bbwwwbb..',
  '.BbbybbB..',
];
const WALK = [
  [...HAT, '..bb..bb..', '.oo...oo..'],
  [...HAT, '...bbbb...', '...oooo...'],
];
const RIDE = [
  ...HAT.slice(0, 10).map(r => `..${r}....`),
  '...BbbybbBttt...',
  '...bbb.....s....',
  '.ssssssssssss...',
  '.tt........tt...',
  '.tt........tt...',
];
const PUSH = (legs: string[]) => [
  ...HAT.slice(0, 5).map(r => `${r}.........`),
  '..wpkpp..lllllllls.',
  '..wpppnn.lssssssssS',
  '.wwwwwww.lssssssssS',
  '.bwwwwwbbbssssssssS',
  '.bbwwwbb..sssssssS.',
  '.BbbybbB...SSSSSS..',
  `${legs[0]}...tt....`,
  `${legs[1]}...tt....`,
];
/** What there is to choose from. The last one is the open lawn. */
const PLACES: (Garden | null)[] = [...GARDENS, null];
/** Kept as long as the page is open, so that nobody loses a lawn by looking up from the screen. */
let kept: { d: Defense; stay: boolean } | null = null;

interface Bit {
  x: number;
  y: number;
  vx: number;
  vy: number;
  left: number;
  c: string;
  big: number;
}
interface Button {
  id: string;
  x: number;
  y: number;
  w: number;
  h: number;
}

/** A picture that points to the right, turned to every side without soft edges. */
function turned(pic: HTMLCanvasElement) {
  const src = pic.getContext('2d')!.getImageData(0, 0, C, C).data;
  return Array.from({ length: TURNS }, (_, i) => {
    const g = paper(C, C);
    const a = (i / TURNS) * Math.PI * 2;
    const c = Math.cos(a);
    const s = Math.sin(a);
    const m = C / 2 - 0.5;
    for (let y = 0; y < C; y++)
      for (let x = 0; x < C; x++) {
        const u = Math.round((x - m) * c + (y - m) * s + m);
        const v = Math.round(-(x - m) * s + (y - m) * c + m);
        if (u < 0 || v < 0 || u >= C || v >= C) continue;
        const o = (v * C + u) * 4;
        if (!src[o + 3]) continue;
        g.fillStyle = `rgb(${src[o]} ${src[o + 1]} ${src[o + 2]})`;
        g.fillRect(x, y, 1, 1);
      }
    return g.canvas;
  });
}
const disc = (g: G, x: number, y: number, r: number, c: string) => {
  g.fillStyle = c;
  for (let b = -Math.ceil(r); b < r; b++) {
    const n = Math.round(Math.sqrt(Math.max(0, r * r - (b + 0.5) ** 2)));
    if (n) g.fillRect(Math.round(x) - n, Math.round(y) + b, n * 2, 1);
  }
};
/** What a tower stands on, and the part that turns. */
function build(make: Make, level: number) {
  const under = paper(C, C);
  const over = paper(C, C);
  const box = (g: G, x: number, y: number, w: number, h: number, c: string) => {
    g.fillStyle = c;
    g.fillRect(x, y, w, h);
  };
  disc(under, 13, 14, 11, 'rgb(12 34 14 / 40%)');
  if (make === 'hose') {
    disc(under, 12, 12, 10, '#6d7478');
    disc(under, 12, 11, 10, '#a9b1b3');
    disc(under, 12, 11, 8, '#2f7a3d');
    disc(under, 12, 11, 6, '#56ad55');
    disc(under, 12, 11, 4, '#2f7a3d'); // a rolled up hose
    for (const y of [[11], [9, 13], [8, 11, 14]][level]) {
      box(over, 11, y, 10, 2, '#d9a63a');
      box(over, 11, y, 10, 1, '#f6d377');
      box(over, 20, y - (level < 1 ? 1 : 0), 2, level < 1 ? 4 : 2, '#a87a20');
    }
    disc(over, 11, 12, 4, '#c08d2a');
    disc(over, 11, 11, 3, '#f0c65c');
  } else if (make === 'mud') {
    disc(under, 12, 12, 10, '#503521');
    disc(under, 12, 11, 10, '#8d5f38');
    disc(under, 12, 11, 8, '#5a3c24');
    disc(under, 11, 10, 6, '#6f4a2c');
    for (const [x, y] of [
      [6, 8],
      [15, 15],
      [9, 16],
    ])
      box(under, x, y, 2, 1, '#9c7148');
    const w = 8 + level * 2;
    box(over, 8, 12 - w / 2, 12, w, '#59636a');
    box(over, 8, 12 - w / 2, 12, 2, '#8c989f');
    box(over, 19, 11 - w / 2, 3, w + 2, '#3b444a');
    box(over, 20, 13 - w / 2, 2, w - 2, '#5a3c24');
    disc(over, 9, 12, 5, '#6d787f');
    if (level) box(over, 12, 12 - w / 2, 2, w, '#d9a63a');
    if (level > 1) box(over, 16, 12 - w / 2, 2, w, '#d9a63a');
  } else if (make === 'potato') {
    box(under, 2, 3, 20, 19, '#6e4b2b');
    box(under, 2, 2, 20, 18, '#a97a48');
    for (const y of [2, 8, 14]) {
      box(under, 2, y, 20, 1, '#c99a62');
      box(under, 2, y + 5, 20, 1, '#7d5631');
    }
    for (const [x, y] of [
      [3, 4],
      [19, 4],
      [3, 16],
      [19, 16],
    ])
      box(under, x, y, 2, 2, '#4b3420');
    const w = 5 + level * 2;
    const y = 12 - Math.floor(w / 2) - 1;
    box(over, 2, y, 20, w, '#e8e6dc');
    box(over, 2, y + w - 2, 20, 2, '#a9a798');
    box(over, 2, y, 20, 1, '#ffffff');
    box(over, 3, y - 1, 6, w + 2, '#d8662c');
    box(over, 3, y - 1, 6, 1, '#f39050');
    box(over, 20, y, 2, w, '#3a3a34');
    if (level) box(over, 12, y, 2, w, '#d8662c');
    if (level > 1) box(over, 16, y, 2, w, '#d8662c');
  } else {
    disc(under, 12, 13, 9, '#22272b');
    disc(under, 12, 12, 9, '#4a5359');
    box(under, 6, 3, 12, 16, '#23282c');
    box(under, 8, 5, 8, 12, '#3b2b7a');
    for (let x = 8 + +(level < 1); x < 16; x += level < 1 ? 5 : level < 2 ? 3 : 2) {
      box(under, x, 5, level < 1 ? 2 : 1, 12, '#b9a2ff');
    }
    for (const x of [7, 16]) box(under, x, 4, 1, 14, '#6d787f');
    for (const y of [8, 12]) box(under, 7, y, 10, 1, '#6d787f');
    box(under, 5, 2, 14, 2, '#d9a63a');
    box(under, 5, 18, 14, 2, '#2f363b');
    box(under, 11, 0, 2, 2, '#f6d377');
  }
  for (let i = 0; i < level; i++) {
    box(under, 1 + i * 6, 18, 5, 5, '#5a3d00');
    box(under, 2 + i * 6, 19, 3, 3, '#ffd84a');
  }
  return { under: under.canvas, over: make === 'zapper' ? null : turned(over.canvas) };
}

export class Gnomes implements Game {
  readonly mouse = true;
  d: Defense;
  pick: Make | null = 'hose';
  chosen: Tower | null = null;
  paused = false;
  speed = 1;
  over = false;
  /** The visitor chooses where to play. */
  menu: boolean;
  private maps: HTMLCanvasElement[];
  /** Goes on after the last wave. */
  private stay: boolean;
  private s: G;
  private ground!: HTMLCanvasElement;
  private ox: number;
  private oy: number;
  private side: number;
  readonly buttons: Button[];
  private arts = Object.fromEntries(ORDER.map(m => [m, [0, 1, 2].map(l => build(m, l))])) as Record<
    Make,
    ReturnType<typeof build>[]
  >;
  private folk = HATS.map(([r, R]) => {
    const c = { ...SKIN, r, R };
    return {
      gnome: WALK.map(f => sprite(f, c)),
      scooter: [sprite(RIDE, c)],
      barrow: [
        ['..bb..bb..', '.oo...oo..'],
        ['...bbbb...', '...oooo...'],
      ].map(l => sprite(PUSH(l), c)),
    };
  });
  private here: [number, number] | null = null;
  private finger = false;
  private rest = 0;
  private age = 0;
  private since = 0;
  private note = '';
  private noteLeft = 0;
  private bits: Bit[] = [];
  private marks: { x: number; y: number; r: number; left: number; c: string }[] = [];
  private pays: { x: number; y: number; text: string; left: number }[] = [];
  private bolts: { way: [number, number][]; left: number }[] = [];
  private heard: Record<string, number> = {};
  private flash = 0;
  private record = false;
  private way: [number, number][] = [];
  private asked = '';
  private answer: ReturnType<Defense['no']> = '';

  constructor(private kit: Kit) {
    const w = Math.ceil(kit.w / S);
    const h = Math.ceil(kit.h / S);
    this.s = paper(w, h);
    this.d = kept?.d ?? new Defense(GARDENS[0]);
    this.stay = kept?.stay ?? false;
    this.paused = !!kept && this.d.begun;
    this.side = kit.w - PANEL;
    this.ox = Math.floor((this.side / S - COLS * C) / 2);
    this.oy = Math.floor((h - ROWS * C) / 2);
    this.menu = !kept;
    this.maps = PLACES.map(p => this.map(p));
    this.settle();
    const x = this.side + 14;
    const W = PANEL - 28;
    const half = (W - 8) / 2;
    this.buttons = [
      ...ORDER.map((id, i) => ({ id, x: x + (i % 2) * (half + 8), y: 104 + (i >> 1) * 92, w: half, h: 84 })),
      { id: 'better', x, y: 362, w: half, h: 76 },
      { id: 'sell', x: x + half + 8, y: 362, w: half, h: 76 },
      { id: 'next', x, y: 454, w: W, h: 46 },
      { id: 'speed', x, y: 508, w: half, h: 46 },
      { id: 'pause', x: x + half + 8, y: 508, w: half, h: 46 },
    ];
  }
  /** The lawn of the game that begins or goes on. */
  private settle() {
    this.ground = this.lawn();
    this.kit.list(this.d.garden ? 'path' : 'gnomes');
    this.renew();
  }
  private begin(garden: Garden | null) {
    this.d = new Defense(garden);
    this.stay = !garden;
    this.over = this.menu = this.paused = false;
    this.chosen = null;
    this.pick = 'hose';
    this.speed = 1;
    this.bits = [];
    this.marks = [];
    this.pays = [];
    this.bolts = [];
    this.rest = 0;
    this.noteLeft = 0;
    this.settle();
  }
  /** A small picture of a garden, for the choice. */
  private map(garden: Garden | null) {
    const k = 5;
    const g = paper(COLS * k, ROWS * k);
    const d = new Defense(garden);
    for (let j = 0; j < ROWS; j++)
      for (let i = 0; i < COLS; i++) {
        const path = garden ? d.path(i, j) : gate(i, j);
        g.fillStyle = path ? '#d8c294' : d.wet(i, j) ? '#4f9cc0' : (i + j) % 2 ? '#7dbb50' : '#86c458';
        g.fillRect(i * k, j * k, k, k);
      }
    if (!garden)
      for (const [i, from] of [
        [5, 0],
        [10, 2],
        [15, 0],
      ])
        for (let j = from; j < from + 9; j++) {
          g.fillStyle = '#2f7a3d';
          g.fillRect(i * k, j * k, k, k);
          g.fillStyle = '#d9a63a';
          g.fillRect(i * k + 1, j * k + 1, k - 2, k - 2);
        }
    return g.canvas;
  }
  /** The path, with worn edges, and the pond. */
  private trail(g: G, r: () => number) {
    const { d, ox, oy } = this;
    const out = (i: number, j: number) =>
      i < 0 || j < 0 || i >= COLS || j >= ROWS ? d.ways.some(w => w.some(q => q[0] === i && q[1] === j)) : d.path(i, j);
    const cells = new Map(d.ways.flat().map(q => [`${q}`, q]));
    for (const [i, j] of cells.values()) {
      // Beyond the lawn it goes on through the hedge
      const [x0, wide] = i < 0 ? [0, ox] : i >= COLS ? [ox + COLS * C, this.side / S - ox - COLS * C] : [ox + i * C, C];
      const y0 = oy + j * C;
      const open = [out(i - 1, j) || i <= 0, out(i + 1, j) || i >= COLS - 1, out(i, j - 1), out(i, j + 1)];
      for (let y = 0; y < C; y++)
        for (let x = 0; x < wide; x++) {
          const edge = Math.min(open[0] ? 9 : x, open[1] ? 9 : wide - 1 - x, open[2] ? 9 : y, open[3] ? 9 : C - 1 - y);
          if (edge < 1 + r() * 2.2) continue;
          const n = r();
          g.fillStyle = edge < 4 && n < 0.7 ? '#a88f60' : n < 0.12 ? '#e2cfa2' : n < 0.24 ? '#b39b6c' : '#cdb786';
          g.fillRect(x0 + x, y0 + y, 1, 1);
        }
      if (r() < 0.5) {
        g.fillStyle = '#9b9384';
        g.fillRect(x0 + 4 + Math.floor(r() * 14), y0 + 4 + Math.floor(r() * 14), 2, 1);
      }
    }
    const p = d.garden?.pond;
    if (!p) return;
    const [x, y, w, h] = [ox + p[0] * C, oy + p[1] * C, p[2] * C, p[3] * C];
    for (let b = 0; b < h; b++)
      for (let a = 0; a < w; a++) {
        const q = Math.hypot((a - w / 2) / (w / 2), (b - h / 2) / (h / 2)) + (r() - 0.5) * 0.04;
        if (q > 1) continue;
        g.fillStyle = q > 0.9 ? '#b9b3a4' : q > 0.84 ? '#2b6a86' : q > 0.55 ? '#3f86a8' : '#4f9cc0';
        g.fillRect(x + a, y + b, 1, 1);
      }
    for (const [a, b] of [
      [0.3, 0.35],
      [0.62, 0.62],
      [0.7, 0.3],
    ]) {
      disc(g, x + w * a, y + h * b, 5, '#2f7a3d');
      disc(g, x + w * a, y + h * b - 1, 4, '#5aa84a');
      g.fillStyle = '#f0b3c6';
      g.fillRect(Math.round(x + w * a) - 1, Math.round(y + h * b) - 3, 3, 3);
    }
  }
  /** The lawn with its hedge and its gates, drawn once. Light and dark squares show where something can stand. */
  private lawn() {
    const { width: w, height: h } = this.s.canvas;
    const g = paper(w, h);
    const r = dice(21);
    const { ox, oy } = this;
    const W = this.side / S;
    g.fillStyle = '#2c5a30';
    g.fillRect(0, 0, w, h);
    for (let y = 0; y < h; y += 5)
      for (let x = 0; x < W; x += 5) {
        const u = x + r() * 4;
        const v = y + r() * 4;
        const R = 3 + r() * 2;
        disc(g, u + 1, v + 2, R, '#1d4425');
        disc(g, u, v, R, r() < 0.5 ? '#2f6a35' : '#377a3b');
        g.fillStyle = '#4f9a48';
        g.fillRect(Math.round(u) - 1, Math.round(v) - 2, 2, 1);
        if (r() < 0.05) {
          g.fillStyle = '#f3dbe4';
          g.fillRect(Math.round(u), Math.round(v), 2, 2);
        }
      }
    for (let j = 0; j < ROWS; j++)
      for (let i = 0; i < COLS; i++) {
        g.fillStyle = (i + j) % 2 ? '#7dbb50' : '#86c458';
        g.fillRect(ox + i * C, oy + j * C, C, C);
      }
    for (let n = 0; n < 900; n++) {
      g.fillStyle = r() < 0.5 ? '#92cd62' : '#70ad46';
      g.fillRect(ox + Math.floor(r() * COLS * C), oy + Math.floor(r() * ROWS * C), 1, 2);
    }
    for (let n = 0; n < 34; n++) {
      const x = ox + 2 + Math.floor(r() * (COLS * C - 4));
      const y = oy + 2 + Math.floor(r() * (ROWS * C - 4));
      g.fillStyle = ['#ffffff', '#ffe04a', '#c9a6ea'][n % 3];
      g.fillRect(x - 1, y, 3, 1);
      g.fillRect(x, y - 1, 1, 3);
      g.fillStyle = '#e8a52c';
      g.fillRect(x, y, 1, 1);
    }
    g.fillStyle = 'rgb(14 44 18 / 34%)';
    g.fillRect(ox, oy, COLS * C, 3);
    g.fillRect(ox, oy, 3, ROWS * C);
    if (this.d.garden) this.trail(g, r);
    // Where the hedge is open: on the right, the first row, and how many
    const gates: [boolean, number, number][] = this.d.garden
      ? this.d.ways.flatMap((w): [boolean, number, number][] => [
          [false, w[0][1], 1],
          [true, w.at(-1)![1], 1],
        ])
      : [
          [false, GATE[0], GATE.length],
          [true, GATE[0], GATE.length],
        ];
    for (const [right, row, rows] of gates) {
      const y0 = oy + row * C;
      const high = rows * C;
      const x = right ? ox + COLS * C : 0;
      const long = right ? W - x : ox;
      const u = right ? x - C : 0;
      const n = long + C;
      for (let y = 0; y < high && !this.d.garden; y++)
        for (let a = 0; a < n; a++) {
          const q = (right ? a : n - 1 - a) / C + (r() - 0.5) * 0.5;
          if (q < 0.25) continue;
          g.fillStyle = r() < 0.3 ? '#c9b48a' : r() < 0.5 ? '#b8a277' : '#c0ab80';
          g.fillRect(u + a, y0 + y, 1, 1);
        }
      for (const y of [y0 - 5, y0 + high - 1]) {
        const p = right ? x - 1 : ox - 5;
        g.fillStyle = 'rgb(14 34 18 / 45%)';
        g.fillRect(p + 2, y + 3, 6, 6);
        g.fillStyle = '#f2efe6';
        g.fillRect(p, y, 6, 6);
        g.fillStyle = '#c4beb0';
        g.fillRect(p, y + 5, 6, 1);
        g.fillStyle = '#ffffff';
        g.fillRect(p + 1, y + 1, 3, 3);
      }
    }
    g.fillStyle = '#22392b';
    g.fillRect(W, 0, w - W, h);
    g.fillStyle = '#3f6149';
    g.fillRect(W, 0, 1, h);
    return g.canvas;
  }

  // ------------------------------------------------ what the visitor does

  get hints(): [string, string][] {
    if (this.kit.touch) return [];
    if (this.menu || this.ends) return [['E', 'Choose']];
    const { chosen: t } = this;
    return t
      ? [...(this.d.price(t) ? ([['U', 'Better']] as [string, string][]) : []), ['X', 'Sell'], ['E', 'Back']]
      : [
          ['1 to 4', 'Choose'],
          ['E', 'Build'],
          ['R', 'Next wave'],
          ['F', 'Faster'],
          ['P', 'Pause'],
        ];
  }
  /** The last wave is over, and the visitor has to say whether they go on. */
  private get asks() {
    return this.d.won && !this.stay && !this.over;
  }
  private get ends() {
    return this.over || this.asks;
  }
  /** What can be pressed besides the panel. */
  private get signs(): Button[] {
    if (this.menu) return this.cards;
    const x = this.side / 2;
    if (this.paused && !this.ends) return [{ id: 'leave', x: x - 85, y: 72, w: 170, h: 38 }];
    const y = this.kit.h / 2 + 34;
    return this.over
      ? [
          { id: 'again', x: x - 206, y, w: 196, h: 50 },
          { id: 'others', x: x + 10, y, w: 196, h: 50 },
        ]
      : this.asks
        ? [
            { id: 'stay', x: x - 206, y, w: 196, h: 50 },
            { id: 'stop', x: x + 10, y, w: 196, h: 50 },
          ]
        : [];
  }
  private get cards(): Button[] {
    const { w } = this.kit;
    const wide = (w - 90) / 2;
    return PLACES.map((_, i) => ({
      id: `place${i}`,
      x: 30 + (i % 2) * (wide + 30),
      y: 142 + (i >> 1) * 204,
      w: wide,
      h: 184,
    }));
  }
  private at(x: number, y: number): [number, number] | null {
    const i = Math.floor((x / S - this.ox) / C);
    const j = Math.floor((y / S - this.oy) / C);
    return i >= 0 && j >= 0 && i < COLS && j < ROWS ? [i, j] : null;
  }
  private say(text: string) {
    if (text) {
      this.note = text;
      this.noteLeft = 2.6;
    }
  }
  private renew() {
    this.way = this.d.route();
    this.asked = '';
  }
  private finish() {
    this.over = true;
    this.since = 0;
    kept = null;
    const best = this.kit.best.get() ?? 0;
    this.record = this.d.score > best;
    if (this.d.score) this.kit.best.set(this.d.score);
  }
  private choose(id: string) {
    const {
      d,
      chosen: t,
      kit: { chip },
    } = this;
    const tick = () => chip.tone(620, 0.05, { shape: 'triangle', loud: 0.7 });
    const bad = () => chip.tone(150, 0.12, { loud: 0.6 });
    if (id === 'again') {
      if (this.since < 0.8) return;
      this.begin(this.d.garden);
      tick();
      return;
    }
    if (id === 'others') {
      if (this.since < 0.8) return;
      this.menu = true;
      this.over = false;
      tick();
      return;
    }
    if (id.startsWith('place')) {
      this.begin(PLACES[+id.slice(5)]);
      tick();
      return;
    }
    if (id === 'leave') {
      this.paused = false;
      this.finish();
      return;
    }
    if (this.over) return;
    if (id === 'stay') {
      this.stay = true;
      this.say('More of them, and tougher');
      tick();
      return;
    }
    if (id === 'stop') {
      this.finish();
      return;
    }
    if (this.asks) return;
    if (ORDER.includes(id as Make)) {
      this.pick = this.pick === id && !t ? null : (id as Make);
      this.chosen = null;
      tick();
    } else if (id === 'better' && t) {
      if (d.better(t)) chip.tune([392, 523, 659], 0.06, { shape: 'triangle' });
      else if (d.price(t)) {
        this.say('Not enough money');
        bad();
      }
    } else if (id === 'sell' && t) {
      if (d.sell(t)) {
        this.chosen = null;
        this.renew();
        chip.tune([523, 392], 0.07, { shape: 'triangle' });
      }
    } else if (id === 'next') {
      if (d.call()) this.paused = false;
      else bad();
    } else if (id === 'speed') {
      this.speed = (this.speed % 3) + 1;
      tick();
    } else if (id === 'pause' && d.begun) {
      this.paused = !this.paused;
      tick();
    }
  }
  press(what: string) {
    const n = /^(?:Digit|Numpad)([1-4])$/.exec(what);
    if (this.menu) {
      if (n) this.choose(`place${+n[1] - 1}`);
    } else if (n) {
      this.pick = null;
      this.choose(ORDER[+n[1] - 1]);
    } else if (what === 'MouseRight') {
      this.chosen = null;
      this.pick = null;
    } else {
      const id = { KeyU: 'better', KeyX: 'sell', KeyR: 'next', KeyF: 'speed', KeyP: 'pause' }[what];
      if (id) this.choose(id);
    }
  }
  point(x: number, y: number, what: 'move' | 'down' | 'up', finger: boolean) {
    this.here = x < this.side && !this.menu ? this.at(x, y) : null;
    const { here } = this;
    if (what === 'down') {
      const hit = (b: Button) => x > b.x - 3 && x < b.x + b.w + 3 && y > b.y - 3 && y < b.y + b.h + 3;
      const b = [...this.signs, ...(this.menu || this.ends ? [] : this.buttons)].find(hit);
      if (b) {
        this.choose(b.id);
        this.here = null;
        return;
      }
      if (this.ends || !here) {
        this.chosen = null;
        return;
      }
      const t = this.d.at[here[1] * COLS + here[0]];
      if (t) {
        this.chosen = t === this.chosen ? null : t;
        this.kit.chip.tone(520, 0.05, { shape: 'triangle', loud: 0.6 });
      } else if (this.chosen) this.chosen = null;
      else if (finger) this.finger = true;
      else this.put();
    }
    if (what === 'up') {
      if (this.finger) {
        this.finger = false;
        if (here) this.put();
      }
      if (finger) this.here = null;
    } // a finger can still look for the right place
  }
  private put() {
    const { d, pick, here } = this;
    if (!pick || !here) return;
    const no = d.no(...here);
    if (!no && d.build(pick, ...here)) {
      this.renew();
      this.kit.chip.burst(0.08, { from: 1500, to: 300 });
      this.kit.chip.tone(240, 0.08, { to: 330, shape: 'triangle' });
      return;
    }
    if (no === 'taken') return;
    this.say(no ? NO[no] : 'Not enough money');
    this.kit.chip.tone(150, 0.12, { loud: 0.6 });
  }
  /** For the arrow keys: every place and button. */
  spots(): [number, number][] {
    const mid = (b: Button): [number, number] => [b.x + b.w / 2, b.y + b.h / 2];
    return this.menu || this.ends
      ? this.signs.map(mid)
      : [
          ...Array.from(
            { length: COLS * ROWS },
            (_, q) =>
              [(this.ox + ((q % COLS) + 0.5) * C) * S, (this.oy + (Math.floor(q / COLS) + 0.5) * C) * S] as [
                number,
                number,
              ],
          ),
          ...this.buttons.filter(b => this.chosen || !/better|sell/.test(b.id)).map(mid),
          ...this.signs.map(mid),
        ];
  }

  // ------------------------------------------------ time

  tick(dt: number) {
    dt = Math.min(dt, 0.1);
    this.age += dt;
    this.since += dt;
    this.noteLeft -= dt;
    this.flash -= dt;
    const { d } = this;
    if (this.menu) return true;
    if (!this.over) kept = d.begun ? { d, stay: this.stay } : null;
    if (!this.paused && !this.ends) {
      this.rest += dt * this.speed;
      while (this.rest >= STEP && !this.ends) {
        this.rest -= STEP;
        d.step();
        if (d.news.length) {
          for (const n of d.news) this.hear(n);
          d.news.length = 0;
        }
      }
      if (this.chosen && !d.towers.includes(this.chosen)) this.chosen = null;
    }
    for (const b of this.bits) {
      b.x += b.vx * dt;
      b.y += b.vy * dt;
      b.vy += 90 * dt;
      b.left -= dt;
    }
    this.bits = this.bits.filter(b => b.left > 0);
    for (const list of [this.marks, this.pays, this.bolts]) {
      for (const m of list) m.left -= dt;
    }
    this.marks = this.marks.filter(m => m.left > 0);
    this.pays = this.pays.filter(m => m.left > 0);
    this.bolts = this.bolts.filter(m => m.left > 0);
    return true;
  }
  /** Many things happen at once, so the same sound waits a moment. */
  private loud(id: string, wait: number, play: () => void) {
    if (this.age - (this.heard[id] ?? -9) < wait) return;
    this.heard[id] = this.age;
    play();
  }
  private spray(x: number, y: number, colors: string[], n: number, fast = 40) {
    if (this.bits.length > 240) return;
    for (let i = 0; i < (this.kit.calm ? n / 3 : n); i++) {
      const a = Math.random() * 6.3;
      const v = fast * (0.3 + Math.random() * 0.7);
      this.bits.push({
        x,
        y,
        vx: Math.cos(a) * v,
        vy: Math.sin(a) * v - 22,
        left: 0.25 + Math.random() * 0.35,
        c: colors[i % colors.length],
        big: 1 + (i % 2),
      });
    }
  }
  private hear(n: News) {
    const { chip } = this.kit;
    const x = this.ox + (n.x + 0.5) * C;
    const y = this.oy + (n.y + 0.5) * C;
    if (n.what === 'shot') {
      if (n.make === 'hose') this.loud('hose', 0.13, () => chip.burst(0.05, { from: 5200, to: 1800, loud: 0.22 }));
      else if (n.make === 'mud')
        this.loud('mud', 0.15, () => chip.tone(170, 0.09, { to: 95, shape: 'triangle', loud: 0.45 }));
      else
        this.loud('potato', 0.12, () => {
          chip.burst(0.12, { from: 900, to: 120, loud: 0.7 });
          chip.tone(120, 0.1, { to: 60, shape: 'triangle', loud: 0.7 });
        });
    } else if (n.what === 'splash') {
      const mud = n.make === 'mud';
      this.marks.push({ x, y, r: n.far! * C * 0.8, left: mud ? 1.4 : 0.16, c: mud ? '#6f4a2c' : '#fff3c9' });
      this.spray(x, y, mud ? ['#6f4a2c', '#8d5f38'] : ['#e2b765', '#c08a3c', '#fff3c9'], mud ? 7 : 14, mud ? 30 : 62);
      if (!mud) this.loud('boom', 0.1, () => chip.burst(0.2, { from: 1700, to: 130, loud: 0.8 }));
    } else if (n.what === 'zap') {
      this.bolts.push({ way: n.way!, left: 0.16 });
      this.loud('zap', 0.12, () => {
        chip.tone(1500, 0.12, { to: 180, shape: 'sawtooth', loud: 0.5 });
        chip.burst(0.1, { from: 7000, to: 1500, loud: 0.4 });
      });
    } else if (n.what === 'gone') {
      const big = n.kind === 'boss';
      this.spray(x, y - 4, ['#d8402f', '#f7f4ec', '#3f7a4c', '#f2bd96'], big ? 50 : 11, big ? 90 : 48);
      if (this.pays.length < 24) this.pays.push({ x, y: y - 8, text: `+${n.worth}`, left: 0.8 });
      this.loud('gone', 0.07, () => {
        chip.burst(0.09, { from: 6500, to: 2200, loud: 0.5 });
        chip.tone(big ? 330 : 880, big ? 0.4 : 0.06, { to: big ? 90 : 1180, shape: 'triangle', loud: 0.45 });
      });
    } else if (n.what === 'across') {
      this.flash = 0.35;
      this.loud('across', 0.15, () => chip.tone(330, 0.3, { to: 140, loud: 0.8 }));
    } else if (n.what === 'wave') {
      const last = this.d.garden && this.d.n === this.d.all;
      this.say(last ? 'The last ones' : (NEW[this.d.n] ?? `Wave ${this.d.n}`));
      chip.tune([392, 494, 587], 0.08, { shape: 'triangle', loud: 0.8 });
    } else if (n.what === 'won') {
      if (this.stay) this.say(`${this.d.n} waves. Still not enough`);
      this.since = 0;
      chip.tune([392, 494, 587, 784, 587, 784, 988], 0.13, { shape: 'triangle' });
    } else if (n.what === 'lost') {
      chip.tune([392, 330, 262, 196], 0.16, { shape: 'triangle' });
      this.finish();
    }
  }

  // ------------------------------------------------ the picture

  private gnome(g: G, q: Gnome) {
    const x = Math.round(this.ox + (q.x + 0.5) * C + ((q.id * 5) % 7) - 3);
    const y = Math.round(this.oy + (q.y + 0.5) * C + ((q.id * 3) % 7) - 3);
    const pics = this.folk[q.kind === 'boss' ? 2 : q.id % HATS.length];
    const flies = q.kind === 'copter';
    const big = q.kind === 'boss' ? 2 : 1;
    const up = flies ? 13 + (this.kit.calm ? 0 : Math.round(Math.sin(this.age * 5 + q.id))) : 0;
    const set = pics[q.kind === 'scooter' ? 'scooter' : q.kind === 'barrow' ? 'barrow' : 'gnome'];
    const pic =
      set[flies ? 1 : Math.floor((this.paused ? 0 : this.age) * (big > 1 ? 4 : 7) * q.slow + q.id) % set.length];
    const w = pic.width * big;
    const h = pic.height * big;
    const top = y + 6 * big - h - up;
    g.fillStyle = 'rgb(12 34 14 / 32%)';
    g.beginPath();
    g.ellipse(x, y + 6 * big, flies ? 5 : w * 0.38, 2 * big, 0, 0, 7);
    g.fill();
    g.save();
    g.translate(x, top);
    if (q.left) g.scale(-1, 1);
    g.drawImage(pic, -Math.floor(w / 2), 0, w, h);
    if (flies) {
      g.fillStyle = '#23282c';
      g.fillRect(-2, -3, 1, 4);
      const n = this.kit.calm || Math.floor(this.age * 20) % 2 ? 8 : 4;
      g.fillStyle = '#e6ecef';
      g.fillRect(-2 - n, -4, n * 2 + 1, 1);
    }
    g.restore();
    if (q.muddy > 0) {
      g.fillStyle = '#6f4a2c';
      for (const [a, b] of [
        [-3, 8],
        [1, 10],
        [3, 7],
        [-1, 5],
      ])
        g.fillRect(x + a, top + b * big, 2, 2);
    }
    if (q.hp < q.full) {
      const n = big > 1 ? 22 : 12;
      const k = Math.max(1, Math.round((n * q.hp) / q.full));
      g.fillStyle = '#1c2a22';
      g.fillRect(x - n / 2 - 1, top - 5 - +flies * 2, n + 2, 3);
      g.fillStyle = k > n / 2 ? '#8be05a' : k > n / 4 ? '#ffd23c' : '#ff6a4a';
      g.fillRect(x - n / 2, top - 4 - +flies * 2, k, 1);
    }
  }
  private ring(g: G, i: number, j: number, r: number, ok: boolean) {
    g.beginPath();
    g.arc(this.ox + (i + 0.5) * C, this.oy + (j + 0.5) * C, r * C, 0, 7);
    g.fillStyle = ok ? 'rgb(255 255 255 / 16%)' : 'rgb(216 64 47 / 20%)';
    g.fill();
    g.strokeStyle = ok ? 'rgb(255 255 255 / 75%)' : '#d8402f';
    g.lineWidth = 1;
    g.stroke();
  }
  private tower(g: G, make: Make, level: number, i: number, j: number, turn: number, kick = 0) {
    const art = this.arts[make][level];
    const x = this.ox + i * C;
    const y = this.oy + j * C;
    g.drawImage(art.under, x, y);
    if (art.over)
      g.drawImage(
        art.over[((Math.round((turn / (Math.PI * 2)) * TURNS) % TURNS) + TURNS) % TURNS],
        Math.round(x - Math.cos(turn) * kick),
        Math.round(y - 1 - Math.sin(turn) * kick),
      );
  }
  draw(out: G) {
    if (this.menu) {
      this.choice(out);
      return;
    }
    const { s: g, d, ox, oy, chosen, pick, here } = this;
    const mid = (v: number, o: number) => o + (v + 0.5) * C;
    g.drawImage(this.ground, 0, 0);
    g.save();
    g.beginPath();
    g.rect(0, 0, this.side / S, g.canvas.height);
    g.clip();
    if (!this.ends && (!d.n || this.paused || (here && pick && !chosen))) {
      const k = this.kit.calm ? 0 : Math.floor(this.age * 5);
      for (const way of d.garden ? d.ways : [this.way])
        way.forEach(([i, j], n) => {
          g.fillStyle = (n - k) % 4 ? 'rgb(255 255 255 / 34%)' : 'rgb(255 255 255 / 90%)';
          g.fillRect(mid(i, ox) - 1, mid(j, oy) - 1, 3, 3);
        });
    }
    for (const m of this.marks) {
      g.globalAlpha = Math.min(0.55, m.left);
      disc(g, m.x, m.y, m.r, m.c);
    }
    g.globalAlpha = 1;
    for (const t of d.towers) {
      this.tower(g, t.make, t.level, t.i, t.j, t.turn, t.fired < 0.08 ? 2 : 0);
      if (t.make === 'zapper' && t.fired < 0.18) {
        g.fillStyle = 'rgb(225 212 255 / 80%)';
        g.fillRect(ox + t.i * C + 8, oy + t.j * C + 5, 8, 12);
      }
    }
    if (chosen) {
      this.ring(g, chosen.i, chosen.j, MAKES[chosen.make].range[chosen.level], true);
      g.strokeStyle = LIGHT;
      g.strokeRect(ox + chosen.i * C + 0.5, oy + chosen.j * C + 0.5, C - 1, C - 1);
    }
    for (const q of d.gnomes.filter(q => q.kind !== 'copter').sort((a, b) => a.y - b.y)) this.gnome(g, q);
    for (const q of d.gnomes) if (q.kind === 'copter') this.gnome(g, q);
    for (const s of d.shots) {
      const x = Math.round(mid(s.x, ox));
      const y = Math.round(mid(s.y, oy));
      if (s.make === 'hose') {
        const a = Math.atan2(s.ty - s.y, s.tx - s.x);
        for (const [k, c] of [
          [0, '#ffffff'],
          [2, '#9fdcff'],
          [4, '#4aa3e0'],
        ] as [number, string][]) {
          g.fillStyle = c;
          g.fillRect(Math.round(x - Math.cos(a) * k), Math.round(y - Math.sin(a) * k) - 3, 2, 2);
        }
      } else {
        g.fillStyle = 'rgb(12 34 14 / 35%)';
        g.fillRect(x - 2, y + 3, 5, 2);
        disc(g, x, y - 4, s.make === 'mud' ? 3 : 4, s.make === 'mud' ? '#5a3c24' : '#a87432');
        g.fillStyle = s.make === 'mud' ? '#8d5f38' : '#dbb06a';
        g.fillRect(x - 2, y - 6, 2, 2);
      }
    }
    for (const b of this.bolts)
      for (const [c, wide] of [
        ['#8a6cff', 3],
        ['#ffffff', 1],
      ] as [string, number][]) {
        g.strokeStyle = c;
        g.lineWidth = wide;
        g.globalAlpha = Math.min(1, b.left * 9);
        g.beginPath();
        b.way.forEach(([i, j], n) => {
          const x = mid(i, ox);
          const y = mid(j, oy) - 4;
          if (!n) {
            g.moveTo(x, y - 4);
            return;
          }
          const [a, e] = b.way[n - 1];
          const u = mid(a, ox);
          const v = mid(e, oy) - 4;
          for (let k = 1; k < 4; k++)
            g.lineTo(
              u + ((x - u) * k) / 4 + Math.sin(k * 9 + n + b.left * (this.kit.calm ? 0 : 90)) * 4,
              v + ((y - v) * k) / 4 + Math.cos(k * 7 + b.left * (this.kit.calm ? 0 : 70)) * 4,
            );
          g.lineTo(x, y);
        });
        g.stroke();
      }
    g.globalAlpha = 1;
    for (const b of this.bits) {
      g.fillStyle = b.c;
      g.fillRect(Math.round(b.x), Math.round(b.y), b.big, b.big);
    }
    if (here && pick && !chosen && !this.ends && !d.at[here[1] * COLS + here[0]]) {
      const [i, j] = here;
      const key = `${i},${j},${d.towers.length},${gate(i, j) ? 0 : Math.floor(this.age * 6)}`;
      if (key !== this.asked) {
        this.asked = key;
        this.answer = d.no(i, j);
      }
      const ok = !this.answer && d.money >= MAKES[pick].cost[0];
      this.ring(g, i, j, MAKES[pick].range[0], ok);
      g.globalAlpha = 0.72;
      this.tower(g, pick, 0, i, j, Math.PI);
      g.globalAlpha = 1;
      if (!ok) {
        g.fillStyle = 'rgb(216 64 47 / 45%)';
        g.fillRect(ox + i * C, oy + j * C, C, C);
      }
    }
    if (this.flash > 0) {
      g.fillStyle = `rgb(216 64 47 / ${Math.round(this.flash * 90)}%)`;
      const row = d.ways[0]?.at(-1)![1];
      g.fillRect(ox + (COLS - 2) * C, oy + (row ?? GATE[0]) * C, C * 3, (d.garden ? 1 : GATE.length) * C);
    }
    g.restore();
    out.imageSmoothingEnabled = false;
    out.drawImage(g.canvas, 0, 0, g.canvas.width * S, g.canvas.height * S);
    for (const p of this.pays)
      write(out, p.text, p.x * S, p.y * S - (0.8 - p.left) * (this.kit.calm ? 0 : 34), LIGHT, {
        size: 2,
        at: 'middle',
        shade: DARK,
      });
    this.panel(out);
    this.words(out);
  }
  /** The side: money, lives, what can be built, and time. */
  private panel(g: G) {
    const { d, side, chosen: t, pick } = this;
    const x = side + 14;
    const W = PANEL - 28;
    write(g, String(d.money), x + 30, 16, LIGHT, { size: 6 });
    disc(g, x + 10, 31, 11, '#b57a18');
    disc(g, x + 10, 29, 11, '#ffd23c');
    g.fillStyle = '#b57a18';
    g.fillRect(x + 8, 23, 4, 13);
    const red = this.flash > 0 ? '#ff6a4a' : '#fff';
    const lives = String(d.lives);
    const hx = x + W - wide(lives, 5) - 32;
    write(g, lives, x + W, 18, red, { size: 5, at: 'right' });
    g.fillStyle = '#e0503c';
    ['.##.##.', '#######', '#######', '.#####.', '..###..', '...#...'].forEach((r, b) =>
      [...r].forEach((c, a) => {
        if (c === '#') g.fillRect(hx + a * 3, 21 + b * 3, 3, 3);
      }),
    );
    write(g, `Wave ${d.n}${this.stay ? '' : `/${d.all}`}`, x, 60, '#fff', { size: 3 });
    write(g, `Score ${d.score}`, x, 84, DIM, { size: 2 });
    const best = this.kit.best.get();
    if (best !== null) write(g, `Best ${Math.max(best, d.score)}`, x + W, 84, DIM, { size: 2, at: 'right' });
    for (const b of this.buttons) {
      const make = ORDER.includes(b.id as Make) ? (b.id as Make) : null;
      const cost = make ? MAKES[make].cost[0] : b.id === 'better' && t ? d.price(t) : 0;
      if ((b.id === 'better' || b.id === 'sell') && !t) continue;
      const lit = make
        ? make === pick && !t
        : (b.id === 'pause' && this.paused) ||
          (b.id === 'speed' && this.speed > 1) ||
          (b.id === 'next' && !d.n && d.begun);
      const dim =
        (b.id === 'better' && !cost) ||
        cost > d.money ||
        (b.id === 'next' && d.coming) ||
        (b.id === 'pause' && !d.begun);
      g.fillStyle = '#142219';
      g.fillRect(b.x, b.y + 3, b.w, b.h);
      g.fillStyle = lit ? LIGHT : '#3a5a45';
      g.fillRect(b.x, b.y, b.w, b.h);
      g.fillStyle = lit ? '#fff3dc' : '#54775f';
      g.fillRect(b.x, b.y, b.w, 3);
      g.globalAlpha = dim ? 0.45 : 1;
      const c = lit ? DARK : '#fff';
      const cx = b.x + b.w / 2;
      if (make) {
        const art = this.arts[make][0];
        g.drawImage(art.under, b.x + 10, b.y + 8, C * 2, C * 2);
        if (art.over) g.drawImage(art.over[TURNS - 2], b.x + 10, b.y + 6, C * 2, C * 2);
        write(g, String(cost), b.x + b.w - 12, b.y + 24, c, { size: 4, at: 'right' });
        write(g, make, cx, b.y + 66, c, { size: 2, at: 'middle' });
        if (!this.kit.touch)
          write(g, String(ORDER.indexOf(make) + 1), b.x + b.w - 8, b.y + 8, lit ? '#8a7650' : DIM, {
            size: 2,
            at: 'right',
          });
      } else if (b.id === 'better') {
        write(g, cost ? 'Better' : 'The best', cx, b.y + 18, c, { size: cost ? 3 : 2, at: 'middle' });
        if (cost) write(g, String(cost), cx, b.y + 44, dim ? c : LIGHT, { size: 4, at: 'middle' });
      } else if (b.id === 'sell') {
        write(g, 'Sell', cx, b.y + 18, c, { size: 3, at: 'middle' });
        write(g, `+${d.refund(t!)}`, cx, b.y + 44, LIGHT, { size: 4, at: 'middle' });
      } else if (b.id === 'next')
        write(
          g,
          !d.n ? 'Let them in' : d.coming ? 'Coming in' : `Next in ${Math.max(0, Math.ceil(d.next))}`,
          cx,
          b.y + 16,
          c,
          { size: 3, at: 'middle' },
        );
      else if (b.id === 'speed') write(g, `Speed ${this.speed}`, cx, b.y + 16, c, { size: 3, at: 'middle' });
      else write(g, this.paused ? 'Go on' : 'Pause', cx, b.y + 16, c, { size: 3, at: 'middle' });
      g.globalAlpha = 1;
    }
    const told = t ? TOLD[t.make] : pick ? TOLD[pick] : null;
    if (told) {
      write(g, told[0], x, 298, LIGHT, { size: 3 });
      if (t) write(g, `Level ${t.level + 1} of ${LAST + 1}`, x, 328, '#fff', { size: 2 });
      else {
        write(g, told[1], x, 328, '#fff', { size: 2 });
        write(g, told[2], x, 348, '#fff', { size: 2 });
      }
    } else {
      write(g, 'Choose what to', x, 304, DIM, { size: 2 });
      write(g, 'build', x, 322, DIM, { size: 2 });
    }
    if (!t && d.begun) {
      const next = [...new Set(wave(d.n + 1).map(([k]) => k))];
      if (this.stay || d.n < d.all) {
        write(g, 'Next', x, 402, DIM, { size: 2 });
        next.forEach((k, i) => this.face(g, k, x + 62 + i * 62, 376));
      }
    }
  }
  /** A small picture of who comes next. */
  private face(g: G, kind: Kind, x: number, y: number) {
    const p = this.folk[kind === 'boss' ? 2 : 0];
    const pic = p[kind === 'scooter' ? 'scooter' : kind === 'barrow' ? 'barrow' : 'gnome'][0];
    const k = kind === 'boss' ? 4 : 3;
    g.drawImage(pic, x, y + 66 - pic.height * k - 6, pic.width * k, pic.height * k);
    if (kind === 'copter') {
      g.fillStyle = '#e6ecef';
      g.fillRect(x - 6, y + 14, 36, 3);
      g.fillRect(x + 10, y + 14, 3, 10);
    }
  }
  private choice(g: G) {
    const { kit } = this;
    g.imageSmoothingEnabled = false;
    g.fillStyle = '#22392b';
    g.fillRect(0, 0, kit.w, kit.h);
    write(g, 'Off My Lawn', kit.w / 2, 30, LIGHT, { size: 8, at: 'middle', shade: '#0f1a13' });
    write(g, 'The gnomes next door are coming. Where?', kit.w / 2, 98, '#fff', { size: 2, at: 'middle' });
    this.cards.forEach((b, i) => {
      const p = PLACES[i];
      g.fillStyle = '#142219';
      g.fillRect(b.x, b.y + 4, b.w, b.h);
      g.fillStyle = '#3a5a45';
      g.fillRect(b.x, b.y, b.w, b.h);
      g.fillStyle = '#54775f';
      g.fillRect(b.x, b.y, b.w, 3);
      const m = this.maps[i];
      g.fillStyle = '#1d4425';
      g.fillRect(b.x + 14, b.y + 34, m.width * 2 + 12, m.height * 2 + 12);
      g.drawImage(m, b.x + 20, b.y + 40, m.width * 2, m.height * 2);
      const x = b.x + 252;
      const words = (p?.name ?? 'Infinite').split(' ');
      const lines = words.length > 2 ? [words.slice(0, 2).join(' '), words.slice(2).join(' ')] : words;
      lines.forEach((l, n) => write(g, l, x, b.y + 40 + n * 24, LIGHT, { size: 3 }));
      write(g, p?.told ?? 'An open lawn', x, b.y + 104, '#fff', { size: 2 });
      write(g, p ? `${SHORT} waves` : 'They never stop', x, b.y + 124, DIM, { size: 2 });
      if (!kit.touch) write(g, String(i + 1), b.x + b.w - 12, b.y + 12, DIM, { size: 2, at: 'right' });
    });
  }
  private words(g: G) {
    const {
      d,
      side,
      kit: { h, touch },
    } = this;
    const cx = side / 2;
    const sign = (big: string, small: string[], y: number, size = 5) => {
      const w = Math.max(wide(big, size), ...small.map(s => wide(s, 2)), this.ends ? 400 : 0) + 56;
      const high = 32 + size * 5 + small.length * 20 + (this.ends ? 66 : 0);
      g.fillStyle = 'rgb(20 32 24 / 90%)';
      g.fillRect(cx - w / 2, y, w, high);
      g.fillStyle = LIGHT;
      g.fillRect(cx - w / 2, y, w, 3);
      write(g, big, cx, y + 18, LIGHT, { size, at: 'middle' });
      small.forEach((s, i) => write(g, s, cx, y + 30 + size * 5 + i * 20, '#fff', { size: 2, at: 'middle' }));
    };
    if (this.ends) {
      sign(
        this.over
          ? this.record
            ? 'New best'
            : d.won
              ? 'Lawn saved'
              : d.lost
                ? 'They got across'
                : 'Given up'
          : 'Lawn saved',
        this.over
          ? [`${d.score} points, wave ${d.n}`]
          : [`All ${d.all} waves, ${d.score} points`, 'More of them are waiting next door'],
        h / 2 - (this.over ? 50 : 70),
      );
      for (const b of this.signs) {
        g.fillStyle = LIGHT;
        g.fillRect(b.x, b.y, b.w, b.h);
        write(
          g,
          { again: 'Again', others: 'Elsewhere', stay: 'Keep going', stop: 'Stop here' }[b.id]!,
          b.x + b.w / 2,
          b.y + 18,
          DARK,
          {
            size: 3,
            at: 'middle',
          },
        );
      }
    } else if (!d.begun)
      sign(
        d.garden?.name ?? 'Infinite',
        d.garden
          ? ['They keep to the path.', touch ? 'Tap the grass beside it to build.' : 'Build on the grass beside it.']
          : [
              'They take the shortest way across.',
              touch ? 'Tap the grass to build in it, and make it a long one.' : 'Build in it, and make it a long one.',
            ],
        d.garden?.id === 'pond' ? 254 : 236,
      );
    else if (this.paused) {
      for (const b of this.signs) {
        g.fillStyle = 'rgb(20 32 24 / 90%)';
        g.fillRect(b.x, b.y, b.w, b.h);
        write(g, 'Give up', b.x + b.w / 2, b.y + 12, '#fff', { size: 3, at: 'middle' });
      }
      write(g, 'Paused', cx, 40, LIGHT, { size: 4, at: 'middle', shade: DARK });
    } else if (this.noteLeft > 0) write(g, this.note, cx, 40, '#fff', { size: 4, at: 'middle', shade: DARK });
  }
}
export const start = (kit: Kit) => new Gnomes(kit);
