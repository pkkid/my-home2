// Orbital Defense on the PC of bedroom B: a small tug above a blue planet, and swarms of space bugs. They sweep in along curves, settle into rows, and
// then dive, alone or in pairs. Ships, ways, and sounds are our own.
import { dice, paper, sprite, wide, write, type Game, type Kit, type Pad } from './kit';

type P = [number, number];
type Mood = 'wait' | 'in' | 'home' | 'sit' | 'dive';
interface Foe {
  kind: number;
  col: number;
  row: number;
  mood: Mood;
  x: number;
  y: number;
  vx: number;
  vy: number;
  way: Way | null;
  s: number;
  wait: number;
  hits: number;
  shots: number;
  hurt: number;
  side: number;
}
interface Bit {
  x: number;
  y: number;
  vx: number;
  vy: number;
  left: number;
  c: string;
}
const PAINT = {
  w: '#ffffff',
  c: '#5fd0e8',
  C: '#2b7f9e',
  s: '#c9d3da',
  S: '#7f8c96',
  o: '#ff9a3d',
  O: '#c8601f',
  g: '#7ddb5a',
  G: '#3c9440',
  v: '#c58cff',
  V: '#7a49c2',
  y: '#ffe04a',
  k: '#141a28',
  p: '#ff7aa8',
};
const TUG = [
  '......w......',
  '......s......',
  '.....sss.....',
  '.....scs.....',
  '....ssCss....',
  'o...sssss...o',
  's..sssssss..s',
  'sSssSsssSssSs',
  'sSSsSsssSsSSs',
  'S...SoOoS...S',
  '....o.O.o....',
];
/** Two pictures each: with the wings up and down. */
const BUGS = [
  [
    [
      '...g...g...',
      '....g.g....',
      '.gg.ggg.gg.',
      'g.ggGgGgg.g',
      'g.ggggggg.g',
      '..gwkgkwg..',
      '...ggggg...',
      '...G.G.G...',
    ],
    [
      '...g...g...',
      '....g.g....',
      '....ggg....',
      '.gggGgGggg.',
      'g.ggggggg.g',
      'g.gwkgkwg.g',
      '...ggggg...',
      '..G..G..G..',
    ],
  ],
  [
    [
      'o.........o',
      'oo..ooo..oo',
      'ooo.oOo.ooo',
      '.ooooOoooo.',
      '..owkokwo..',
      '...ooooo...',
      '....oyo....',
      '.....y.....',
    ],
    [
      '....ooo....',
      'o...oOo...o',
      'oo.ooOoo.oo',
      'ooooooooooo',
      'o.owkokwo.o',
      '...ooooo...',
      '....oyo....',
      '.....y.....',
    ],
  ],
  [
    [
      'vv.......vv',
      'vVv.v.v.vVv',
      'vVVvvvvvVVv',
      '.vVvpvpvVv.',
      '..vwkvkwv..',
      '.vvvvvvvvv.',
      'v..v.v.v..v',
      '...V...V...',
    ],
    [
      '....v.v....',
      '.vv.vvv.vv.',
      'vVVvvvvvVVv',
      'vVvvpvpvvVv',
      'v.vwkvkwv.v',
      '..vvvvvvv..',
      '..v.v.v.v..',
      '.V.......V.',
    ],
  ],
];
const COLORS = ['#7ddb5a', '#ff9a3d', '#c58cff'];
const WORTH = [50, 80, 150];
const ROWS = [
  [4, 2],
  [8, 1],
  [10, 0],
  [10, 0],
];
const REST = 1.5;
/** How the swarms come in, as parts of the width and the height. Each one also mirrored. */
const WAYS: P[][] = [
  [
    [-0.06, 0.55],
    [0.18, 0.64],
    [0.42, 0.5],
    [0.4, 0.24],
    [0.22, 0.24],
    [0.2, 0.46],
    [0.42, 0.52],
  ],
  [
    [0.42, -0.08],
    [0.42, 0.2],
    [0.2, 0.36],
    [0.1, 0.58],
    [0.26, 0.7],
    [0.42, 0.5],
  ],
  [
    [-0.06, 0.14],
    [0.3, 0.2],
    [0.62, 0.42],
    [0.78, 0.62],
    [0.62, 0.72],
    [0.48, 0.5],
  ],
  [
    [0.1, -0.08],
    [0.1, 0.3],
    [0.32, 0.62],
    [0.55, 0.44],
    [0.36, 0.28],
    [0.26, 0.46],
  ],
];

/** A smooth line through some points, walked at an even pace. */
class Way {
  readonly long: number;
  private at: P[] = [];
  private far: number[] = [0];
  constructor(points: P[]) {
    const n = points.length;
    const q = (i: number) => points[Math.min(n - 1, Math.max(0, i))];
    for (let i = 0; i + 1 < n; i++)
      for (let k = 0; k < 14; k++) {
        const t = k / 14;
        const [a, b, c, d] = [q(i - 1), q(i), q(i + 1), q(i + 2)];
        const f = (j: 0 | 1) =>
          0.5 *
          (2 * b[j] +
            (c[j] - a[j]) * t +
            (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * t * t +
            (3 * b[j] - a[j] - 3 * c[j] + d[j]) * t ** 3);
        this.at.push([f(0), f(1)]);
      }
    this.at.push(points[n - 1]);
    for (let i = 1; i < this.at.length; i++)
      this.far.push(this.far[i - 1] + Math.hypot(this.at[i][0] - this.at[i - 1][0], this.at[i][1] - this.at[i - 1][1]));
    this.long = this.far.at(-1)!;
  }
  spot(s: number): P {
    let i = 1;
    while (i < this.at.length - 1 && this.far[i] < s) i++;
    const k = Math.min(1, Math.max(0, (s - this.far[i - 1]) / Math.max(1e-6, this.far[i] - this.far[i - 1])));
    const a = this.at[i - 1];
    const b = this.at[i];
    return [a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k];
  }
}

export class Orbital implements Game {
  readonly steers = true;
  readonly hints: [string, string][];
  foes: Foe[] = [];
  shots: { x: number; y: number }[] = [];
  drops: { x: number; y: number; vx: number; vy: number }[] = [];
  x: number;
  lives = 3;
  score = 0;
  wave = 0;
  over = false;
  begun = false;
  safe = 0;
  gone = 0;
  private w: number;
  private h: number;
  private s: CanvasRenderingContext2D;
  private sky: HTMLCanvasElement;
  private planet: HTMLCanvasElement;
  private tug = sprite(TUG, PAINT);
  private bugs = BUGS.map(b => b.map(f => sprite(f, PAINT)));
  private bright = BUGS.map(b =>
    sprite(
      b[0].map(r => r.replace(/[^.]/g, 'w')),
      PAINT,
    ),
  );
  private age = 0;
  private hot = 0;
  private diving = 0;
  private calls = 0;
  private between = 0;
  private bits: Bit[] = [];
  private note = '';
  private noteLeft = 0;
  private best: number;
  private record = false;
  private wait = 0;
  private stars: { x: number; y: number; v: number; c: string }[];
  private vx = 0;
  private extra = 4000;

  constructor(private kit: Kit) {
    this.hints = kit.touch
      ? []
      : [
          ['Arrows', 'Move'],
          ['Space', 'Fire'],
        ];
    const w = (this.w = Math.round(kit.w / 3));
    const h = (this.h = Math.round(kit.h / 3));
    this.s = paper(w, h);
    this.x = w / 2;
    this.best = kit.best.get() ?? 0;
    const r = dice(3);
    const g = paper(w, h);
    const sky = g.createLinearGradient(0, 0, 0, h);
    sky.addColorStop(0, '#070a18');
    sky.addColorStop(0.7, '#0d1530');
    sky.addColorStop(1, '#16264a');
    g.fillStyle = sky;
    g.fillRect(0, 0, w, h);
    for (const [x, y, R, c] of [
      [0.22, 0.3, 46, '110 60 150'],
      [0.74, 0.42, 58, '40 90 150'],
      [0.6, 0.16, 34, '150 70 90'],
    ] as [number, number, number, string][]) {
      const f = g.createRadialGradient(w * x, h * y, 0, w * x, h * y, R);
      f.addColorStop(0, `rgb(${c} / 22%)`);
      f.addColorStop(1, `rgb(${c} / 0%)`);
      g.fillStyle = f;
      g.fillRect(0, 0, w, h);
    }
    this.sky = g.canvas;
    this.stars = Array.from({ length: 70 }, (_, i) => ({
      x: Math.floor(r() * w),
      y: r() * h,
      v: 3 + (i % 3) * 5,
      c: ['#4d5a80', '#8a97bd', '#e4ebff'][i % 3],
    }));
    // The planet: only its upper edge
    const p = paper(w, 30);
    const R = w * 1.15;
    const cy = R + 9;
    for (let y = 0; y < 30; y++)
      for (let x = 0; x < w; x++) {
        const d = Math.hypot(x - w / 2, y - cy) - R;
        if (d > 6) continue;
        if (d > 0) {
          p.fillStyle = `rgb(110 190 255 / ${Math.round((1 - d / 6) * 38)}%)`;
        } else {
          const land =
            Math.sin(x * 0.055 + 1) + Math.sin(x * 0.021 + y * 0.13) + Math.sin(x * 0.13 - y * 0.2) * 0.5 > 0.75;
          const cloud = Math.sin(x * 0.09 - y * 0.35 + 2) + Math.sin(x * 0.037 + y * 0.2) > 1.25;
          p.fillStyle = d > -1.5 ? '#bfe8ff' : cloud ? '#dcecf5' : land ? '#4d9a58' : '#2a66a8';
        }
        p.fillRect(x, y, 1, 1);
      }
    this.planet = p.canvas;
    this.next();
  }

  // ------------------------------------------------ the swarm

  private next() {
    this.wave++;
    const { wave, w, h } = this;
    const rows = ROWS.slice(0, wave > 1 ? 4 : 3);
    const foes: Foe[] = [];
    rows.forEach(([n, kind], row) => {
      for (let i = 0; i < n; i++)
        foes.push({
          kind,
          col: i - (n - 1) / 2,
          row,
          mood: 'wait',
          x: -20,
          y: -20,
          vx: 0,
          vy: 1,
          way: null,
          s: 0,
          wait: 0,
          hits: kind === 2 ? 2 : 1,
          shots: 0,
          hurt: 0,
          side: i < n / 2 ? -1 : 1,
        });
    });
    // They come in groups, two at the same time from both sides
    const groups: Foe[][] = [[], [], [], [], [], []];
    foes.forEach((f, i) => groups[(Math.floor(i / 2) % 3) * 2 + (f.side > 0 ? 1 : 0)].push(f));
    groups.forEach((g, k) => {
      const pattern = WAYS[(wave - 1 + (k >> 1)) % WAYS.length];
      const way = new Way(pattern.map(([x, y]) => [(k & 1 ? 1 - x : x) * w, y * h]));
      g.forEach((f, i) => {
        f.way = way;
        f.wait = 1.6 + (k >> 1) * 2.7 + i * 0.17;
      });
    });
    this.foes = foes;
    this.calls = 0;
    this.diving = 0;
    this.note = `Wave ${wave}`;
    this.noteLeft = 1.8;
    if (this.begun) this.kit.chip.tune([330, 440, 554, 659], 0.09, { shape: 'triangle' });
  }
  /** Where the place of a bug in its row is now: the rows sway and breathe. */
  private home(f: Foe): P {
    const t = this.age;
    return [
      this.w / 2 + f.col * (19 + Math.sin(t * 1.1) * 1.2) + Math.sin(t * 0.55) * 22,
      27 + f.row * 15 + Math.sin(t * 1.1 + f.col * 0.4) * 1.5,
    ];
  }
  private dive(f: Foe, late = 0, mirrored = false) {
    const { w, h, x: px } = this;
    const a = (mirrored ? -1 : 1) * (f.x > w / 2 ? 1 : -1);
    const cut = (x: number) => Math.min(w - 9, Math.max(9, x));
    const { x, y } = f;
    f.mood = 'dive';
    f.wait = late;
    f.s = 0;
    f.shots = this.wave > 1 || Math.random() < 0.6 ? 1 + +(this.wave > 3 && Math.random() < 0.5) : 0;
    f.way = new Way(
      f.kind === 2
        ? [
            [x, y],
            [cut(x - a * 22), y - 13],
            [cut(w / 2 - a * w * 0.36), h * 0.42],
            [cut(w / 2 + a * w * 0.32), h * 0.6],
            [cut(px + a * 18), h * 0.82],
            [cut(px - a * 26), h + 16],
          ]
        : f.kind === 1
          ? [
              [x, y],
              [cut(x + a * 15), y - 11],
              [cut(x + a * 27), y + 12],
              [cut((x + px) / 2 - a * 34), h * 0.5],
              [cut(px + a * 24), h * 0.72],
              [cut(px - a * 6), h + 16],
            ]
          : [
              [x, y],
              [cut(x + a * 12), y - 9],
              [cut(x + a * 20), y + 10],
              [cut(x - a * 16), h * 0.45],
              [cut((x + px * 2) / 3 + a * 24), h * 0.66],
              [cut(px + a * 10), h + 16],
            ],
    );
    if (!late) this.kit.chip.tone(760, 0.55, { to: 210, shape: 'triangle', loud: 0.45 });
  }
  private boom(x: number, y: number, colors: string[], n: number) {
    for (let i = 0; i < n; i++) {
      const a = Math.random() * 6.3;
      const v = 14 + Math.random() * 60;
      this.bits.push({
        x,
        y,
        vx: Math.cos(a) * v,
        vy: Math.sin(a) * v,
        left: 0.25 + Math.random() * 0.4,
        c: colors[i % colors.length],
      });
    }
  }
  private hit() {
    if (this.safe > 0 || this.gone > 0 || this.over) return;
    this.lives--;
    this.gone = 1.5;
    this.boom(this.x, this.h - 24, ['#c9d3da', '#ff9a3d', '#ffe04a', '#fff'], this.kit.calm ? 14 : 44);
    this.kit.chip.burst(0.7, { from: 2400, to: 90, loud: 1.4 });
    this.kit.chip.tone(220, 0.5, { to: 45, loud: 0.8 });
    this.drops = [];
    if (this.lives <= 0) {
      this.over = true;
      this.wait = 1.1;
      this.record = this.score > this.best;
      this.best = Math.max(this.best, this.score);
      if (this.score) this.kit.best.set(this.score);
    }
  }

  // ------------------------------------------------ playing

  get button() {
    return this.over ? (this.wait > 0 ? '' : 'Again') : 'Fire';
  }
  press(what: string) {
    if (this.over) {
      if (what === 'go' && this.wait <= 0) {
        Object.assign(this, {
          over: false,
          lives: 3,
          score: 0,
          wave: 0,
          safe: 0,
          gone: 0,
          record: false,
          between: 0,
          extra: 4000,
          x: this.w / 2,
        });
        this.shots = [];
        this.drops = [];
        this.begun = true;
        this.next();
      }
      return;
    }
    if (!this.begun) {
      this.begun = true;
      this.kit.chip.tune([330, 440, 554, 659], 0.09, { shape: 'triangle' });
      if (what === 'go') this.hot = 0.25;
    }
  }
  private fire() {
    if (this.gone > 0 || this.hot > 0 || this.shots.length > 2) return;
    this.hot = 0.24;
    this.shots.push({ x: Math.round(this.x), y: this.h - 32 });
    this.kit.chip.tone(980, 0.09, { to: 260, loud: 0.55 });
  }
  tick(dt: number, pad: Pad) {
    dt = Math.min(dt, 0.05);
    const { w, h, kit } = this;
    this.age += dt;
    for (const s of this.stars) {
      s.y += s.v * dt * (kit.calm ? 0 : 1);
      if (s.y > h) {
        s.y = 0;
        s.x = Math.floor(Math.random() * w);
      }
    }
    for (const b of this.bits) {
      b.x += b.vx * dt;
      b.y += b.vy * dt;
      b.vx *= 1 - dt * 2;
      b.vy *= 1 - dt * 2;
      b.left -= dt;
    }
    this.bits = this.bits.filter(b => b.left > 0);
    if (!this.begun) return true;
    this.noteLeft -= dt;
    this.wait -= dt;
    this.hot -= dt;
    this.safe -= dt;
    if (this.gone > 0 && !this.over) {
      this.gone -= dt;
      if (this.gone <= 0) {
        this.safe = 2;
        this.x = w / 2;
        this.vx = 0;
      }
    }
    if (this.gone <= 0 && !this.over) {
      this.vx += (pad.x * 132 - this.vx) * Math.min(1, dt * 16);
      this.x = Math.min(w - 10, Math.max(10, this.x + this.vx * dt));
      if (pad.go) this.fire();
    }
    for (const s of this.shots) s.y -= 270 * dt;
    this.shots = this.shots.filter(s => s.y > -6);
    const pace = Math.min(1.45, 1 + (this.wave - 1) * 0.07);
    const py = h - 24;
    for (const f of this.foes) {
      const ox = f.x;
      const oy = f.y;
      f.hurt -= dt;
      if (f.mood === 'wait') {
        if ((f.wait -= dt) <= 0) f.mood = 'in';
        else continue;
      }
      if (f.mood === 'in' || f.mood === 'dive') {
        if (f.mood === 'dive' && f.wait > 0) {
          if ((f.wait -= dt) > 0) {
            [f.x, f.y] = this.home(f);
            continue;
          }
        }
        f.s += dt * (f.mood === 'in' ? 128 : 104 * pace);
        [f.x, f.y] = f.way!.spot(f.s);
        if (f.s >= f.way!.long) {
          if (f.mood === 'dive') {
            f.y = -14;
            f.x = this.home(f)[0];
          }
          f.mood = 'home';
        }
      } else {
        const [hx, hy] = this.home(f);
        const dx = hx - f.x;
        const dy = hy - f.y;
        const far = Math.hypot(dx, dy);
        if (f.mood === 'sit' || far < 2.5) {
          f.mood = 'sit';
          f.x = hx;
          f.y = hy;
        } else {
          const v = Math.min(far, 115 * dt);
          f.x += (dx / far) * v;
          f.y += (dy / far) * v;
        }
      }
      if (f.mood !== 'sit' && dt) {
        f.vx = (f.x - ox) / dt;
        f.vy = (f.y - oy) / dt;
      } else {
        f.vx *= 0.8;
        f.vy = Math.max(1, f.vy);
      }
      if (f.mood === 'dive' && f.shots && this.gone <= 0 && f.y > h * (f.shots > 1 ? 0.3 : 0.42) && f.y < h * 0.66) {
        f.shots--;
        const v = 78 + Math.min(40, this.wave * 6);
        this.drops.push({ x: f.x, y: f.y + 5, vx: Math.max(-26, Math.min(26, (this.x - f.x) * 0.45)), vy: v });
        kit.chip.tone(420, 0.12, { to: 170, shape: 'triangle', loud: 0.35 });
      }
      if (this.gone <= 0 && this.safe <= 0 && !this.over && Math.abs(f.x - this.x) < 10 && Math.abs(f.y - py) < 8) {
        f.hits = 0;
        this.fell(f);
        this.hit();
      }
    }
    for (const s of this.shots)
      for (const f of this.foes) {
        if (f.hits < 1 || f.mood === 'wait' || Math.abs(s.x - f.x) > 7 || Math.abs(s.y - f.y) > 7) continue;
        s.y = -99;
        f.hits--;
        if (f.hits) {
          f.hurt = 0.12;
          kit.chip.tone(300, 0.06, { to: 420, loud: 0.6 });
        } else {
          this.score += WORTH[f.kind] * (f.mood === 'dive' || f.mood === 'in' ? 2 : 1);
          this.fell(f);
        }
        break;
      }
    this.foes = this.foes.filter(f => f.hits > 0);
    for (const d of this.drops) {
      d.x += d.vx * dt;
      d.y += d.vy * dt;
      if (Math.abs(d.x - this.x) < 6 && Math.abs(d.y - py) < 6 && this.gone <= 0 && this.safe <= 0) {
        d.y = 999;
        this.hit();
      }
    }
    this.drops = this.drops.filter(d => d.y < h + 4);
    if (this.score >= this.extra && !this.over) {
      this.extra += 8000;
      if (this.lives < 5) {
        this.lives++;
        this.note = 'Extra tug';
        this.noteLeft = 1.5;
        kit.chip.tune([659, 784, 988, 1319], 0.08, { shape: 'triangle' });
      }
    }
    // Who dives next: first after all have arrived, one or two at a time
    if (!this.over && this.foes.length && this.foes.every(f => f.mood !== 'wait' && f.mood !== 'in')) {
      this.diving += dt;
      const out = this.foes.filter(f => f.mood === 'dive').length;
      const every = Math.max(1.1, 2.5 - this.wave * 0.16);
      const most = this.foes.length < 5 ? 3 : 1 + Math.min(3, this.wave);
      if (this.diving > every && this.gone <= 0 && out < most) {
        this.diving = 0;
        this.calls++;
        const sit = this.foes.filter(f => f.mood === 'sit');
        if (sit.length) {
          const lead = sit[Math.floor(Math.random() * sit.length)];
          this.dive(lead);
          if (this.calls % 3 === 0) {
            const mate = sit
              .filter(f => f !== lead)
              .sort((a, b) => Math.hypot(a.x - lead.x, a.y - lead.y) - Math.hypot(b.x - lead.x, b.y - lead.y))[0];
            if (mate) this.dive(mate, 0.28, Math.random() < 0.5);
          }
        }
      }
    }
    if (!this.foes.length && !this.over) {
      this.between += dt;
      if (this.between > REST) {
        this.between = 0;
        this.next();
      }
    }
    return true;
  }
  private fell(f: Foe) {
    this.boom(f.x, f.y, [COLORS[f.kind], '#fff', '#ffe04a'], this.kit.calm ? 6 : 16);
    this.kit.chip.burst(0.2, { from: 2600, to: 300, loud: 0.8 });
    this.kit.chip.tone(520 - f.kind * 110, 0.14, { to: 120, loud: 0.6 });
  }

  // ------------------------------------------------ the picture

  draw(out: CanvasRenderingContext2D) {
    const { s: g, w, h, age } = this;
    g.drawImage(this.sky, 0, 0);
    for (const s of this.stars) {
      g.fillStyle = s.c;
      g.fillRect(s.x, Math.floor(s.y), 1, 1);
    }
    g.drawImage(this.planet, 0, h - 16);
    g.fillStyle = '#fff';
    for (const s of this.shots) {
      g.fillStyle = '#5fd0e8';
      g.fillRect(s.x - 1, Math.round(s.y) - 1, 3, 6);
      g.fillStyle = '#fff';
      g.fillRect(s.x, Math.round(s.y) - 2, 1, 6);
    }
    for (const f of this.foes) {
      if (f.mood === 'wait') continue;
      const pic =
        f.hurt > 0
          ? this.bright[f.kind]
          : this.bugs[f.kind][Math.floor(age * (f.mood === 'sit' ? 2.2 : 9) + f.col) & 1];
      const a = f.mood === 'sit' ? 0 : Math.round(Math.atan2(-f.vx, f.vy) / (Math.PI / 8)) * (Math.PI / 8);
      g.save();
      g.translate(Math.round(f.x), Math.round(f.y));
      if (a) g.rotate(a);
      g.drawImage(pic, -Math.floor(pic.width / 2), -Math.floor(pic.height / 2));
      g.restore();
    }
    for (const d of this.drops) {
      const x = Math.round(d.x);
      const y = Math.round(d.y);
      g.fillStyle = '#ff5a6e';
      g.fillRect(x - 1, y - 2, 3, 5);
      g.fillStyle = '#fff';
      g.fillRect(x, y - 1, 1, 3);
    }
    if (this.gone <= 0 && !this.over && (this.safe <= 0 || Math.floor(age * 10) % 2)) {
      const x = Math.round(this.x);
      const y = h - 30;
      g.drawImage(this.tug, x - 6, y);
      g.fillStyle = Math.floor(age * 16) % 2 ? '#ffe04a' : '#ff9a3d';
      g.fillRect(x - 2, y + 11, 1, 2);
      g.fillRect(x + 2, y + 11, 1, 2);
    }
    for (const b of this.bits) {
      g.fillStyle = b.c;
      g.fillRect(Math.round(b.x), Math.round(b.y), b.left > 0.3 ? 2 : 1, b.left > 0.3 ? 2 : 1);
    }
    write(g, `Score ${this.score}`, 7, 6, '#fff');
    if (this.best) write(g, `Best ${Math.max(this.best, this.score)}`, w - 7, 6, '#ffe2b2', { at: 'right' });
    for (let i = 0; i < this.lives - +(this.gone <= 0 && !this.over); i++)
      g.drawImage(this.tug, 6 + i * 13, h - 13, 10, 9);
    const sign = (big: string, small: string) => {
      const half = Math.max(wide(big, 3), wide(small)) / 2 + 12;
      const y = Math.round(h * 0.52);
      g.fillStyle = 'rgb(10 14 30 / 84%)';
      g.fillRect(Math.round(w / 2 - half), y, Math.round(half * 2), 44);
      write(g, big, w / 2, y + 8, '#ffe2b2', { size: 3, at: 'middle' });
      write(g, small, w / 2, y + 32, '#fff', { at: 'middle' });
    };
    if (!this.begun)
      sign('Orbital Defense', this.kit.touch ? 'Stick to move. Tap Fire to begin' : 'Arrows to move, space to fire');
    else if (this.over && this.wait < 0.2)
      sign(
        this.record ? 'New best' : 'Orbit lost',
        `${this.score} points, wave ${this.wave}.  ${this.kit.touch ? 'Tap Again' : 'E to try again'}`,
      );
    else if (this.noteLeft > 0)
      write(g, this.note, w / 2, h * 0.56, '#ffe2b2', { size: 2, at: 'middle', shade: '#141a28' });
    out.imageSmoothingEnabled = false;
    out.drawImage(g.canvas, 0, 0, this.kit.w, this.kit.h);
  }
}
export const start = (kit: Kit) => new Orbital(kit);
