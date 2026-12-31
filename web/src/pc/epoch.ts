// Epoch 95 on the PC of bedroom A: a friend's space shooter as it might have looked on an old home computer, with 16 colors and a handful of
// polygons. A lit table seen at a slant, with platforms drifting by below. Its rules are in epoch-rules.ts. Models, words, and sounds are our own.
import { dice, paper, wide, write, type Game, type Kit, type Pad } from './kit';
import { FAVORITE, Flight, HULL, POWER, type Foe, type Gift } from './epoch-rules';

type P3 = [number, number, number];
/** The 16 colors there are, by letter. */
const HEX: Record<string, string> = {
  k: '#000000',
  b: '#0000aa',
  g: '#00aa00',
  c: '#00aaaa',
  r: '#aa0000',
  m: '#aa00aa',
  o: '#aa5500',
  s: '#aaaaaa',
  S: '#555555',
  B: '#5555ff',
  G: '#55ff55',
  C: '#55ffff',
  R: '#ff5555',
  M: '#ff55ff',
  y: '#ffff55',
  w: '#ffffff',
};
const INK: Record<string, number> = {};
for (const [n, h] of Object.entries(HEX))
  INK[n] =
    (0xff000000 |
      (parseInt(h.slice(5, 7), 16) << 16) |
      (parseInt(h.slice(3, 5), 16) << 8) |
      parseInt(h.slice(1, 3), 16)) >>>
    0;
/** From dark to light, two letters a step: they are mixed like a chessboard. */
const TONES: Record<string, string[]> = {
  white: ['SS', 'Ss', 'ss', 'sw', 'ww'],
  blue: ['bb', 'bb', 'bB', 'BB', 'Bw'],
  pink: ['mm', 'mm', 'mM', 'MM', 'Mw'],
  red: ['rr', 'rr', 'rR', 'RR', 'Rw'],
  gold: ['oo', 'oo', 'oy', 'oy', 'yy'],
  green: ['gg', 'gg', 'gG', 'GG', 'Gw'],
  cyan: ['cc', 'cc', 'cC', 'CC', 'Cw'],
  gray: ['kS', 'SS', 'SS', 'Ss', 'ss'],
  rock: ['kS', 'So', 'oo', 'os', 'ss'],
  hull: ['kS', 'kS', 'kS', 'kS', 'kS'],
  side: ['bb', 'bb', 'bb', 'bb', 'bb'],
  tank: ['kb', 'kS', 'SS', 'Ss', 'Ss'],
  cell: ['kb', 'bb', 'bb', 'bc', 'cc'],
};
interface Face {
  at: P3[];
  tone: string;
}
const flat = (tone: string, ...at: P3[]): Face => ({ at, tone });
const both = (tone: string, ...at: P3[]): Face[] => [
  flat(tone, ...at),
  flat(tone, ...at.map(([x, y, z]) => [-x, y, z] as P3)),
];
/** A drum or a box: n corners around the middle. */
function drum(
  n: number,
  rx: number,
  ry: number,
  z0: number,
  z1: number,
  top: string,
  side: string,
  { x = 0, y = 0, turn = 0, slim = 1 } = {},
): Face[] {
  const ring = (z: number, k: number) =>
    Array.from({ length: n }, (_, i): P3 => {
      const a = ((i + 0.5) / n) * Math.PI * 2 + turn;
      return [x + Math.cos(a) * rx * k, y + Math.sin(a) * ry * k, z];
    });
  const low = ring(z0, 1);
  const high = ring(z1, slim);
  return [...low.map((p, i) => flat(side, p, low[(i + 1) % n], high[(i + 1) % n], high[i])), flat(top, ...high)];
}
const box = (w: number, d: number, z0: number, z1: number, top: string, side: string, x = 0, y = 0) =>
  drum(4, w * Math.SQRT1_2, d * Math.SQRT1_2, z0, z1, top, side, { x, y });
/** A platform: a flat box with its corners cut off. */
function plate(w: number, d: number, z: number): Face[] {
  const c = 0.7;
  const at = [
    [w, d - c],
    [w - c, d],
    [c - w, d],
    [-w, d - c],
    [-w, c - d],
    [c - w, -d],
    [w - c, -d],
    [w, c - d],
  ];
  return [
    ...at.map(([x, y], i) => {
      const [q, r] = at[(i + 1) % 8];
      return flat('side', [x, y, z - 0.9], [q, r, z - 0.9], [q, r, z], [x, y, z]);
    }),
    flat('hull', ...at.map(([x, y]) => [x, y, z] as P3)),
  ];
}
const MODELS: Record<string, Face[]> = {
  ship: [
    ...both('white', [0, 1.7, 0], [-0.36, -0.3, 0], [0, -0.1, 0.42]),
    ...both('white', [-0.36, -0.3, 0], [-0.2, -1.1, 0.05], [0, -0.1, 0.42]),
    flat('blue', [-0.2, -1.1, 0.05], [0.2, -1.1, 0.05], [0, -0.1, 0.42]),
    ...both('blue', [-0.3, 0.45, 0.02], [-1.5, -0.95, -0.1], [-0.3, -0.85, 0.02]),
    ...both('red', [-1.05, -0.45, 0.02], [-1.5, -0.95, 0], [-1, -0.92, 0.02]),
    ...both('white', [-0.95, 0.35, 0], [-1.08, -0.9, 0.1], [-0.8, -0.9, 0.1]),
    flat('cyan', [-0.13, 0.55, 0.25], [0.13, 0.55, 0.25], [0, 0, 0.46]),
  ],
  wing: [...both('cyan', [0, 0.7, 0], [-0.55, -0.45, 0], [0, -0.2, 0.25])],
  dart: [
    ...both('white', [0, -1.25, 0], [-0.24, 0.3, 0], [0, 0.5, 0.35]),
    ...both('pink', [-0.15, -0.2, 0.05], [-1.2, 0.35, 0.1], [-0.2, 0.75, 0.05]),
  ],
  weaver: [
    ...both('green', [0, -0.5, 0.1], [-1.25, -0.75, 0], [-0.75, 0.45, 0.1], [0, 0.3, 0.3]),
    flat('gold', [-0.25, -0.45, 0.2], [0.25, -0.45, 0.2], [0.18, 0.1, 0.4], [-0.18, 0.1, 0.4]),
  ],
  gunner: [
    ...drum(6, 0.95, 0.85, 0, 0.35, 'red', 'gray', { slim: 0.7 }),
    ...box(0.3, 1.1, 0.2, 0.45, 'gold', 'gray', -0.5, -0.7),
    ...box(0.3, 1.1, 0.2, 0.45, 'gold', 'gray', 0.5, -0.7),
  ],
  rock: [
    ...both('rock', [0, 0.9, 0], [-0.8, 0.1, 0.1], [0, 0.1, 0.75]),
    ...both('rock', [0, -0.8, 0.1], [-0.8, 0.1, 0.1], [0, 0.1, 0.75]),
    ...both('rock', [0, -0.8, 0.1], [-0.8, 0.1, 0.1], [0, 0, -0.7]),
  ],
  warden: [
    ...drum(8, 2.1, 1.8, 0, 0.5, 'gray', 'gray', { slim: 0.8 }),
    ...drum(6, 0.9, 0.9, 0.5, 1.1, 'red', 'gold', { slim: 0.7 }),
    ...both('blue', [-1.5, 0.8, 0.2], [-3, -0.6, 0.1], [-1.6, -0.8, 0.2]),
    ...box(0.5, 1.6, 0.1, 0.5, 'gold', 'gray', 0, -1.6),
  ],
  twins: [
    ...both('pink', [0, -1.9, 0.1], [-1.7, 0.7, 0], [0, 0.9, 0.7]),
    ...both('blue', [-0.8, 0.2, 0.2], [-2, 1.4, 0.2], [-0.5, 1, 0.3]),
    flat('gold', [-0.3, -0.5, 0.6], [0.3, -0.5, 0.6], [0, 0.4, 0.9]),
  ],
  carrier: [
    ...box(5, 2, 0, 0.6, 'gray', 'gray'),
    ...box(1.1, 3.4, 0, 0.75, 'gold', 'gray', -2.1),
    ...box(1.1, 3.4, 0, 0.75, 'gold', 'gray', 2.1),
    ...drum(6, 0.8, 0.8, 0.6, 1.2, 'cyan', 'blue', { slim: 0.6 }),
    ...box(1.6, 0.4, 0.6, 0.7, 'red', 'red', 0, -0.7),
  ],
  lattice: [
    ...drum(3, 2.2, 2, 0, 0.4, 'cyan', 'blue', { turn: Math.PI / 2 }),
    ...drum(3, 1.7, 1.6, 0.6, 1, 'white', 'cyan', { turn: -Math.PI / 2 }),
    ...drum(6, 0.5, 0.5, 1, 1.6, 'pink', 'pink', { slim: 0.3 }),
  ],
  koschei: [
    ...drum(8, 2.7, 2.2, 0, 0.5, 'gray', 'red', { slim: 0.85 }),
    ...both('red', [-1.6, 1.2, 0.3], [-3.8, 0.2, 0.2], [-2.6, -2, 0.2], [-1.5, -0.8, 0.4]),
    ...drum(6, 1.3, 1.2, 0.5, 1.2, 'gold', 'red', { slim: 0.7 }),
    ...drum(5, 0.6, 0.6, 1.2, 1.8, 'white', 'pink', { slim: 0.4 }),
  ],
};
const GIFTS: Record<Gift, [string, string, string]> = {
  power: ['P', 'cyan', 'More power'],
  hull: ['+', 'green', 'Hull repaired'],
  rapid: ['F', 'gold', 'Fast guns'],
  wing: ['W', 'white', 'A wingman'],
  pulse: ['1', 'blue', 'Pulse guns'],
  lance: ['2', 'pink', 'Lance, goes through'],
  scatter: ['3', 'green', 'Scatter guns'],
};
const NAMES = { warden: 'Warden', twins: 'The twins', carrier: 'Carrier', lattice: 'Lattice', koschei: 'Koschei' };
/** What comes over the radio after a level. */
const RADIO = [
  'Somebody out here knows your ship.',
  'The convoy left its lights on for you.',
  'It counts to nine, then it starts again.',
  'The voice on the radio is yours.',
  'The way home is open. More are coming.',
];

/** A picture in 16 colors, filled point by point, so that nothing has soft edges. */
class Screen {
  readonly g: CanvasRenderingContext2D;
  private data: ImageData;
  private px: Uint32Array;
  constructor(
    readonly w: number,
    readonly h: number,
  ) {
    this.g = paper(w, h);
    this.data = this.g.createImageData(w, h);
    this.px = new Uint32Array(this.data.data.buffer);
  }
  copy(from: Uint32Array) {
    this.px.set(from);
  }
  get points() {
    return this.px;
  }
  show() {
    this.g.putImageData(this.data, 0, 0);
  }
  dot(x: number, y: number, ink: string, size = 1) {
    x = Math.round(x);
    y = Math.round(y);
    for (let j = y; j < y + size; j++)
      for (let i = x; i < x + size; i++)
        if (i >= 0 && j >= 0 && i < this.w && j < this.h) this.px[j * this.w + i] = INK[ink];
  }
  line(a: number[], b: number[], ink: string, gaps = 0) {
    const n = Math.ceil(Math.max(Math.abs(a[0] - b[0]), Math.abs(a[1] - b[1])));
    if (n > 2000) return;
    for (let i = 0; i <= n; i++)
      if (!gaps || i % (gaps * 2) < gaps)
        this.dot(a[0] + ((b[0] - a[0]) * i) / (n || 1), a[1] + ((b[1] - a[1]) * i) / (n || 1), ink);
  }
  /** A shape without dents. inks: two letters, mixed like a chessboard. */
  fill(at: number[][], inks: string) {
    const { w, h, px } = this;
    const a = INK[inks[0]];
    const b = INK[inks[1] ?? inks[0]];
    let y0 = Infinity;
    let y1 = -Infinity;
    for (const p of at) {
      y0 = Math.min(y0, p[1]);
      y1 = Math.max(y1, p[1]);
    }
    y0 = Math.max(0, Math.ceil(y0 - 0.5));
    y1 = Math.min(h - 1, Math.floor(y1 - 0.5));
    for (let y = y0; y <= y1; y++) {
      let l = Infinity;
      let r = -Infinity;
      const m = y + 0.5;
      for (let i = 0; i < at.length; i++) {
        const p = at[i];
        const q = at[(i + 1) % at.length];
        if (p[1] <= m === q[1] <= m) continue;
        const x = p[0] + ((q[0] - p[0]) * (m - p[1])) / (q[1] - p[1]);
        if (x < l) l = x;
        if (x > r) r = x;
      }
      const end = Math.min(w - 1, Math.floor(r - 0.5));
      for (let x = Math.max(0, Math.ceil(l - 0.5)); x <= end; x++) px[y * w + x] = (x + y) & 1 ? a : b;
    }
  }
}

// ------------------------------------------------ the table

const LEAN = 0.9;
const YAW = 0.17;
const AWAY = 26;
const [SL, CL, SY, CY] = [Math.sin(LEAN), Math.cos(LEAN), Math.sin(YAW), Math.cos(YAW)];
const DEEP = 5;
const LONG = 60;
interface Slab {
  x: number;
  y: number;
  w: number;
  d: number;
  z: number;
  far: number;
  faces: Face[];
  lamp: P3;
  ink: string;
}
/** Platforms that drift by. They come again after LONG. */
function slabs(r: () => number): Slab[] {
  const all: Slab[] = [];
  for (let row = 0; row < 8; row++)
    for (let col = -2; col <= 2; col++) {
      if (r() < 0.32) continue;
      const w = 4.6 + r() * 2.4;
      const d = 4 + r() * 2.2;
      const z = -DEEP + 0.6 + r() * 1.2;
      const x = col * 8.6 + (row % 2 ? 4.3 : 0) + (r() - 0.5) * 1.5;
      const y = (row * LONG) / 8 + r();
      const what = Math.floor(r() * 4);
      const faces = plate(w / 2, d / 2, z);
      if (what === 0)
        for (const s of [-0.8, 0.8])
          for (const [a, b, h, k] of [
            [0.7, 0.35, 0, 0.7],
            [0.35, -0.35, 0.7, 0.7],
            [-0.35, -0.7, 0.7, 0],
          ])
            faces.push(
              flat('tank', [s + a, -1.2, z + h], [s + b, -1.2, z + k], [s + b, 1.2, z + k], [s + a, 1.2, z + h]),
            );
      if (what === 0)
        for (const s of [-0.8, 0.8])
          faces.push(
            flat('cell', [s - 0.7, -1.2, z], [s - 0.35, -1.2, z + 0.7], [s + 0.35, -1.2, z + 0.7], [s + 0.7, -1.2, z]),
          );
      if (what === 1) {
        faces.push(...box(0.3, 0.3, z, z + 0.9, 'gray', 'gray'));
        for (const s of [-1, 1])
          faces.push(
            flat('cell', [s * 0.3, -1, z + 0.6], [s * 2, -1, z + 0.6], [s * 2, 1, z + 1.3], [s * 0.3, 1, z + 1.3]),
          );
      }
      if (what === 2)
        faces.push(
          ...box(1.6, 1.2, z, z + 0.6, 'tank', 'cell', -0.6, 0.4),
          ...box(0.7, 0.7, z, z + 1.5, 'tank', 'cell', 0.9, 0.2),
        );
      all.push({
        x,
        y,
        w,
        d,
        z,
        far: 0,
        faces,
        lamp: [w * 0.33 * (r() < 0.5 ? -1 : 1), -d * 0.3, z + 0.3],
        ink: 'MCy'[Math.floor(r() * 3)],
      });
    }
  return all;
}

interface Bit {
  x: number;
  y: number;
  z: number;
  vx: number;
  vy: number;
  vz: number;
  left: number;
  ink: string;
}
export class Epoch implements Game {
  readonly steers = true;
  readonly hints: [string, string][];
  flight: Flight;
  begun = false;
  over = false;
  readonly hw: number;
  private s: Screen;
  private f: number;
  private back: Uint32Array;
  private slabs = slabs(dice(11));
  private age = 0;
  private gone = 0;
  private bits: Bit[] = [];
  private rings: { x: number; y: number; age: number; ink: string; big: number }[] = [];
  private note = '';
  private noteLeft = 0;
  private shake = 0;
  private roll = 0;
  private best: number;
  private record = false;
  private wait = 0;
  private seed = 1;

  constructor(private kit: Kit) {
    this.hints = kit.touch ? [] : [['Arrows', 'Fly']];
    const w = Math.round(kit.w / 3);
    const h = Math.round(kit.h / 3);
    this.s = new Screen(w, h);
    this.f = h * 1.25;
    this.hw = Math.min(12.5, Math.max(6, (w / h) * 6.6));
    this.best = kit.best.get() ?? 0;
    this.flight = this.fresh();
    // Dark clouds behind everything, in black and blue
    const r = dice(5);
    const W = Array.from({ length: 6 }, () => [0.01 + r() * 0.035, (r() - 0.5) * 0.09, r() * 6]);
    for (let y = 0; y < h; y++)
      for (let x = 0; x < w; x++) {
        let v = -0.2;
        for (const [a, b, c] of W) v += Math.sin(x * a + y * b + c + Math.sin(y * 0.03 + c) * 1.5) * 0.42;
        const grain =
          [
            [0, 8, 2, 10],
            [12, 4, 14, 6],
            [3, 11, 1, 9],
            [15, 7, 13, 5],
          ][y & 3][x & 3] / 16;
        if (v > grain * 1.7 + 0.1) this.s.dot(x, y, 'b');
        else this.s.dot(x, y, 'k');
      }
    this.back = this.s.points.slice();
  }
  private fresh() {
    return new Flight(this.hw, dice(this.seed++ * 7919 + Math.floor(Math.random() * 1e6)));
  }

  // ------------------------------------------------ playing

  get button() {
    return !this.begun ? 'Launch' : this.over && this.wait <= 0 ? 'Again' : '';
  }
  press(what: string) {
    if (what !== 'go' || this.wait > 0 || (this.begun && !this.over)) return;
    this.begun = true;
    this.over = false;
    this.record = false;
    this.flight = this.fresh();
    this.bits = [];
    this.rings = [];
    this.say(`Level 1: ${this.flight.plan.name}`, 2.2);
    this.kit.chip.tune([220, 277, 330, 440], 0.1, { shape: 'sawtooth', loud: 0.6 });
  }
  private say(text: string, long = 1.6) {
    this.note = text;
    this.noteLeft = long;
  }
  tick(dt: number, pad: Pad) {
    dt = Math.min(dt, 0.05);
    this.age += dt;
    this.gone += dt * (this.kit.calm ? 0 : 3.2);
    this.noteLeft -= dt;
    this.wait -= dt;
    this.shake = Math.max(0, this.shake - dt * 2.5);
    for (const b of this.bits) {
      b.x += b.vx * dt;
      b.y += b.vy * dt;
      b.z += b.vz * dt;
      b.vz -= 9 * dt;
      b.left -= dt;
    }
    this.bits = this.bits.filter(b => b.left > 0);
    for (const r of this.rings) r.age += dt;
    this.rings = this.rings.filter(r => r.age < 0.45);
    if (!this.begun) return true;
    const { flight: f } = this;
    const { level } = f;
    const n = Math.ceil(dt / 0.017);
    for (let i = 0; i < n; i++) f.step(dt / n, this.over ? 0 : pad.x, this.over ? 0 : pad.y);
    this.roll += (f.vx * 0.055 - this.roll) * Math.min(1, dt * 10);
    if (f.level !== level) this.say(`Level ${f.level}: ${f.plan.name}`, 2.2);
    this.hear();
    return true;
  }
  private boom(x: number, y: number, inks: string, n: number, big = 1) {
    this.rings.push({ x, y, age: 0, ink: inks[0], big });
    if (this.kit.calm) n = Math.ceil(n / 3);
    for (let i = 0; i < n; i++) {
      const a = Math.random() * 6.3;
      const v = (1.5 + Math.random() * 5) * Math.sqrt(big);
      this.bits.push({
        x,
        y,
        z: 0.2,
        vx: Math.cos(a) * v,
        vy: Math.sin(a) * v,
        vz: Math.random() * 5,
        left: 0.3 + Math.random() * 0.5 * big,
        ink: inks[i % inks.length],
      });
    }
  }
  /** Everything that just happened gets its sound, its sparks, or its words. */
  private hear() {
    const {
      flight: f,
      kit: { chip },
    } = this;
    for (const n of f.news.splice(0)) {
      if (n.what === 'fire')
        chip.tone(f.weapon === 'lance' ? 1250 : f.weapon === 'scatter' ? 520 : 820, 0.06, { to: 240, loud: 0.22 });
      else if (n.what === 'hit') {
        if (this.bits.length < 90)
          this.bits.push({ x: n.x, y: n.y, z: 0.3, vx: (Math.random() - 0.5) * 5, vy: -2, vz: 2, left: 0.2, ink: 'w' });
      } else if (n.what === 'boom') {
        this.boom(n.x, n.y, n.kind === 'rock' ? 'osS' : 'yRwM', 14);
        chip.burst(0.22, { from: 2200, to: 200, loud: 0.8 });
        chip.tone(300, 0.16, { to: 70, loud: 0.5 });
      } else if (n.what === 'bigboom') {
        this.boom(n.x, n.y, 'wyRrM', 70, 3);
        this.shake = 1;
        chip.burst(1.1, { from: 2600, to: 60, loud: 1.6 });
        chip.tone(160, 0.9, { to: 30, loud: 1 });
      } else if (n.what === 'hurt') {
        this.boom(n.x, n.y, 'RyC', 18);
        this.shake = 0.7;
        this.say(f.hull === 1 ? 'Last piece of hull' : 'Hull hit');
        chip.burst(0.4, { from: 1400, to: 90, loud: 1.2 });
      } else if (n.what === 'foefire') chip.tone(330, 0.1, { to: 150, shape: 'triangle', loud: 0.35 });
      else if (n.what === 'warning') {
        if (f.bosses.length && f.bosses[0].age < 0.1) this.say(`Warning: ${NAMES[f.plan.boss]}`, 2.4);
        chip.tune([466, 349], 0.13, { loud: 0.45 });
      } else if (n.what === 'wave') {
        const k = f.foes[0].kind;
        if (f.wave > 1 || f.level > 1) this.say(k === 'rock' ? 'Asteroids' : `Wave ${f.wave}, weak to ${FAVORITE[k]}`);
      } else if (n.what === 'gift') {
        this.rings.push({ x: n.x, y: n.y, age: 0, ink: 'C', big: 1 });
        this.say(GIFTS[n.gift!][2], 1.1);
        chip.tune([523, 784, 1047], 0.05, { shape: 'triangle', loud: 0.8 });
      } else if (n.what === 'clear') {
        this.noteLeft = 0;
        chip.tune([392, 523, 659, 784, 0, 1047], 0.1, { shape: 'triangle' });
      } else if (n.what === 'lost') {
        this.boom(n.x, n.y, 'wCyRB', 60, 2.4);
        this.shake = 1;
        this.over = true;
        this.wait = 1.2;
        this.noteLeft = 0;
        this.record = f.score > this.best;
        this.best = Math.max(this.best, f.score);
        if (f.score) this.kit.best.set(f.score);
        chip.burst(1, { from: 2400, to: 60, loud: 1.5 });
        chip.tune([330, 262, 196, 131], 0.16, { loud: 0.6 });
      }
    }
  }

  // ------------------------------------------------ the picture

  /** Where a place above the table is on the screen, and how far away. */
  spot(x: number, y: number, z = 0): [number, number, number] {
    const X = x * CY + y * SY;
    const Y = y * CY - x * SY;
    const far = AWAY + Y * CL - z * SL;
    const k = this.f / far;
    return [this.s.w / 2 + X * k, this.s.h * 0.48 - (Y * SL + z * CL) * k, far];
  }
  /** Draws a model. put: moves and turns its corners. white: it was just hit. */
  private model(faces: Face[], put: (p: P3) => P3, white = false) {
    const list = faces
      .map(({ at, tone }) => {
        const q = at.map(put);
        const [a, b, c] = q;
        const u = [b[0] - a[0], b[1] - a[1], b[2] - a[2]];
        const v = [c[0] - a[0], c[1] - a[1], c[2] - a[2]];
        let n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]];
        const long = Math.hypot(n[0], n[1], n[2]) || 1;
        const up = n[2] - n[1] * 0.6 < 0 ? -1 : 1;
        n = n.map(e => (e / long) * up);
        const lit = n[0] * -0.5 + n[1] * 0.25 + n[2] * 0.8;
        const s = q.map(p => this.spot(...p));
        return {
          s,
          inks: white ? 'ww' : TONES[tone][Math.min(4, Math.max(0, Math.floor(lit * 4.6 + 0.4)))],
          far: s.reduce((t, p) => t + p[2], 0) / s.length,
        };
      })
      .sort((a, b) => b.far - a.far);
    for (const f of list) this.s.fill(f.s, f.inks);
  }
  /** Stands at x, y, turned around itself, and leaning to the side. */
  private at(x: number, y: number, turn = 0, roll = 0, z = 0, size = 1) {
    const c = Math.cos(turn) * size;
    const q = Math.sin(turn) * size;
    const a = Math.cos(roll);
    const b = Math.sin(roll);
    return ([px, py, pz]: P3): P3 => {
      const rx = px * a + pz * b;
      const rz = pz * a - px * b;
      return [x + rx * c - py * q, y + rx * q + py * c, z + rz * size];
    };
  }
  private ring(x: number, y: number, r: number, ink: string, gaps = 0) {
    let last = this.spot(x + r, y);
    for (let i = 1; i <= 18; i++) {
      const a = (i / 18) * Math.PI * 2;
      const p = this.spot(x + Math.cos(a) * r, y + Math.sin(a) * r);
      if (!gaps || i % 2) this.s.line(last, p, ink);
      last = p;
    }
  }
  private table() {
    const { s, gone } = this;
    const step = 6;
    const shift = (gone * 0.8) % step;
    const W = 27;
    for (let i = -5; i <= 5; i++) s.line(this.spot(i * step, -14, -DEEP - 1), this.spot(i * step, 32, -DEEP - 1), 'b');
    for (let y = -12; y < 32; y += step)
      s.line(this.spot(-W, y - shift, -DEEP - 1), this.spot(W, y - shift, -DEEP - 1), 'b');
    const all = this.slabs
      .map(b => {
        const y = ((((b.y - gone) % LONG) + LONG) % LONG) - 18;
        return { b, y, far: this.spot(b.x, y, b.z)[2] };
      })
      .filter(({ y }) => y < 30)
      .sort((p, q) => q.far - p.far);
    for (const { b, y } of all) {
      const p = this.spot(b.x, y, b.z);
      if (p[0] < -70 || p[0] > s.w + 70 || p[1] > s.h + 60 || p[1] < -40) continue;
      this.model(b.faces, ([px, py, pz]) => [b.x + px, y + py, pz]);
      const e = [-b.w / 2 + 0.8, -0.1, b.w / 2 - 0.8].map(x => this.spot(b.x + x, y - b.d / 2, b.z));
      s.line(e[0], e[1], 'c');
      s.line(e[1], e[2], 'm');
      const l = this.spot(b.x + b.lamp[0], y + b.lamp[1], b.lamp[2]);
      s.dot(l[0] - 1, l[1] - 1, b.ink === 'M' ? 'm' : b.ink === 'C' ? 'c' : 'o', 3);
      s.dot(l[0], l[1], b.ink);
    }
  }
  private foe(f: Foe) {
    const { s, age } = this;
    if (f.age < 0) return;
    const turn =
      f.kind === 'rock'
        ? f.age * (f.side * 1.4) + f.id
        : f.kind === 'lattice'
          ? 0
          : Math.max(-0.5, Math.min(0.5, f.vx * 0.05));
    const roll = f.kind === 'rock' ? f.age * 1.1 : f.boss ? 0 : Math.max(-0.7, Math.min(0.7, f.vx * 0.09));
    if (f.kind !== 'rock')
      this.ring(f.x, f.y, f.r * 1.25, f.shoots - f.age < 0.5 && Math.floor(age * 14) % 2 ? 'y' : 'r');
    this.model(
      MODELS[f.kind],
      this.at(f.x, f.y, turn, roll, 0, f.kind === 'rock' ? 1.1 : 1),
      f.hurt > 0 && !(f.boss && this.kit.calm) && !(f.boss && Math.floor(age * 12) % 3),
    );
    if (f.gift && Math.floor(age * 5) % 2) {
      const p = this.spot(f.x, f.y, 0.7);
      s.dot(p[0] - 1, p[1] - 1, 'C', 2);
    }
  }
  /** What a guardian is about to do: dotted ways on the table. */
  private warn(f: Foe) {
    if (!f.plan || Math.floor(this.age * 9) % 3 === 0) return;
    for (const q of f.plan.shots) {
      if (q.wait > 0.7) continue;
      let { x, y, vx, vy } = q;
      let from = this.spot(x, y);
      for (let t = 0; t < 1.5; t += 0.25) {
        if (t < q.spinFor) {
          const a = q.spin * 0.25;
          const c = Math.cos(a);
          const d = Math.sin(a);
          [vx, vy] = [vx * c - vy * d, vx * d + vy * c];
        }
        x += vx * 0.25;
        y += vy * 0.25;
        const to = this.spot(x, y);
        this.s.line(from, to, 'R', 2);
        from = to;
      }
    }
  }
  private ship(x: number, y: number, turn = 0, size = 1) {
    const { s, age } = this;
    const put = this.at(x, y, turn, this.roll, 0, size);
    const burn = 0.5 + (Math.floor(age * 20) % 3) * 0.25;
    for (const e of [-0.3, 0.3]) {
      const a = this.spot(...put([e, -1, 0]));
      const b = this.spot(...put([e, -1.1 - burn, 0]));
      s.line(a, b, 'C');
      s.line([a[0] + 1, a[1]], [b[0] + 1, b[1]], 'B');
    }
    this.model(MODELS.ship, put);
  }
  draw(out: CanvasRenderingContext2D) {
    const { s, flight: f, age, kit } = this;
    const { w, h } = s;
    const { g } = s;
    s.copy(this.back);
    this.table();
    const spot = (x: number, y: number, z = 0) => this.spot(x, y, z);
    if (this.begun) {
      for (const b of f.bosses) this.warn(b);
      for (const q of [...f.foes].sort((a, b) => b.y - a.y)) this.foe(q);
      for (const d of f.drops) {
        this.model(drum(6, 0.62, 0.62, 0, 0.3, GIFTS[d.gift][1], 'gray'), this.at(d.x, d.y, age * 2));
        this.ring(d.x, d.y, 0.95, Math.floor(age * 6) % 2 ? 'w' : 'C');
      }
      if (f.state !== 'lost') {
        for (const m of f.mates) this.model(MODELS.wing, this.at(m.x, m.y, 0, this.roll));
        if (f.safe <= 0 || Math.floor(age * 12) % 2) {
          this.ring(f.x, f.y, 1.45, 'c', 1);
          this.ship(f.x, f.y);
        }
      }
      for (const q of f.shots) {
        if (q.wait > 0) continue;
        const p = spot(q.x, q.y);
        if (q.bad) {
          if (q.look === 'mine') {
            s.dot(p[0] - 3, p[1] - 3, 'r', 7);
            s.dot(p[0] - 2, p[1] - 2, Math.floor(age * 10) % 2 ? 'y' : 'R', 5);
          } else {
            s.dot(p[0] - 2, p[1] - 1, 'r', 1);
            s.dot(p[0] - 1, p[1] - 2, 'R', 4);
            s.dot(p[0], p[1] - 1, 'w', 2);
          }
          continue;
        }
        const v = Math.hypot(q.vx, q.vy);
        const k = q.look === 'lance' ? 1.1 : 0.55;
        const e = spot(q.x - (q.vx / v) * k, q.y - (q.vy / v) * k);
        const ink = q.look === 'lance' ? 'M' : q.look === 'scatter' ? 'G' : 'C';
        s.line([p[0] + 1, p[1]], [e[0] + 1, e[1]], ink);
        s.line(p, e, q.look === 'wing' ? ink : 'w');
      }
      for (const r of this.rings) this.ring(r.x, r.y, 0.4 + r.age * 5 * r.big, r.ink, 1);
      for (const b of this.bits) {
        const p = spot(b.x, b.y, b.z);
        s.dot(p[0], p[1], b.ink, b.left > 0.3 ? 2 : 1);
      }
    } else this.ship(3.4, -2.6, Math.sin(age * 0.7) * 0.35, 2.6);
    s.show();
    // Which gift it is, over the shapes
    if (this.begun)
      for (const d of f.drops) {
        const p = spot(d.x, d.y, 0.3);
        write(g, GIFTS[d.gift][0], p[0] + 1, p[1] - 2, HEX.k, { at: 'middle' });
      }
    this.words(g, w, h);
    const j = kit.calm ? 0 : this.shake ** 2 * 4;
    const dx = Math.round(Math.sin(age * 71) * j) * 3;
    const dy = Math.round(Math.cos(age * 57) * j) * 3;
    out.imageSmoothingEnabled = false;
    out.fillStyle = '#000';
    out.fillRect(0, 0, kit.w, kit.h);
    out.drawImage(g.canvas, dx, dy, kit.w, kit.h);
  }
  private words(g: CanvasRenderingContext2D, w: number, h: number) {
    const { flight: f, kit } = this;
    const dark = { shade: HEX.k };
    const sign = (big: string, lines: string[], y: number) => {
      const half = Math.round(Math.max(wide(big, 3), ...lines.map(l => wide(l))) / 2) + 10;
      const high = 27 + lines.length * 11;
      g.fillStyle = HEX.w;
      g.fillRect(Math.round(w / 2) - half - 1, y - 1, half * 2 + 2, high + 2);
      g.fillStyle = HEX.b;
      g.fillRect(Math.round(w / 2) - half, y, half * 2, high);
      write(g, big, w / 2, y + 7, HEX.y, { size: 3, at: 'middle' });
      lines.forEach((l, i) => write(g, l, w / 2, y + 28 + i * 11, i ? HEX.C : HEX.w, { at: 'middle' }));
    };
    if (!this.begun) {
      write(g, 'Epoch', 14, 34, HEX.w, { size: 6, shade: HEX.b });
      write(g, '95', 14 + wide('Epoch', 6) + 7, 34, HEX.y, { size: 3, shade: HEX.r });
      write(g, 'The signal is calling. In 16 colors', 15, 74, HEX.C, dark);
      if (Math.floor(this.age * 2) % 3)
        write(g, kit.touch ? 'Tap Launch' : 'E to launch', 15, h - 48, HEX.y, { size: 2, shade: HEX.k });
      write(g, 'The guns fire by themselves', 15, h - 28, HEX.w, dark);
      if (this.best) write(g, `Best ${this.best}`, 15, h - 16, HEX.s);
      return;
    }
    for (let i = 0; i < HULL; i++) {
      g.fillStyle = i < f.hull ? (f.hull === 1 ? HEX.R : HEX.C) : HEX.S;
      g.fillRect(7 + i * 15, 14, 13, 4);
    }
    write(g, 'Hull', 7, 6, HEX.w, dark);
    write(g, `Level ${f.level}  Wave ${Math.max(1, f.wave)}/${f.waves}`, w / 2, 6, HEX.w, { at: 'middle', ...dark });
    write(g, String(f.score).padStart(6, '0'), w - 7, 6, HEX.w, { at: 'right', size: 2, ...dark });
    write(g, `${f.weapon}${f.rapid > 0 ? ' fast' : ''}`, 7, h - 17, f.rapid > 0 ? HEX.y : HEX.w, dark);
    for (let i = 0; i < POWER; i++) {
      g.fillStyle = i < f.power ? HEX.C : HEX.S;
      g.fillRect(7 + i * 7, h - 9, 5, 3);
    }
    const { bosses } = f;
    if (bosses.length) {
      const all = LEFT(bosses);
      const long = 110;
      const x = Math.round(w / 2 - long / 2);
      g.fillStyle = HEX.S;
      g.fillRect(x, 22, long, 3);
      g.fillStyle = HEX.R;
      g.fillRect(x, 22, Math.round((long * all) / (f.plan.boss === 'twins' ? 2 : 1)), 3);
      write(g, NAMES[f.plan.boss], w / 2, 14, HEX.R, { at: 'middle', ...dark });
    }
    if (this.over && this.wait < 0.3)
      sign(
        this.record ? 'New best' : 'Ship lost',
        [`${f.score} points, level ${f.level}`, kit.touch ? 'Tap Again' : 'E to try again'],
        Math.round(h * 0.36),
      );
    else if (f.state === 'clear' && f.since > 0.7)
      sign('Level clear', [`Bonus ${500 + f.hull * 100}`, RADIO[(f.level - 1) % RADIO.length]], Math.round(h * 0.34));
    else if (this.noteLeft > 0)
      write(g, this.note, w / 2, h * 0.3, HEX.y, {
        size: wide(this.note, 2) < w - 20 ? 2 : 1,
        at: 'middle',
        shade: HEX.k,
      });
  }
}
const LEFT = (bosses: Foe[]) => bosses.reduce((n, b) => n + Math.max(0, b.hits) / b.full, 0);
export const start = (kit: Kit) => new Epoch(kit);
