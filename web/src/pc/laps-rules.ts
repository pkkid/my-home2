// The rules of Hot Laps: tracks, cars, what lies on the road, the neighbors who drive against the visitor, and the points. No pictures and no sounds here, so node can play it.
// Lengths are pixels of the small picture, times are seconds. y points down.

export const WIDE = 480;
export const DEEP = 256;
export const HALF = 19; // half the road
const NARROW = 12; // half a shortcut
export const SPACE = 4; // between two points of a road
export const SIZE = 6; // half a car, for bumping into things
export const LAPS = 4;
export const TRIES = 3;
export const COST = 3; // wrenches for one part
export const FULL = 5; // how often a part can get better
const WAIT = 12; // seconds the others wait at the finish
export const PRIZES = [500, 300, 150, 50];
/** Neither neighbors nor names of anybody real. */
export const RIVALS = ['Doris', 'Earl', 'Skip'];
type Point = [x: number, y: number];

/** points: where the road goes, the first one on the starting line. high: from which point to which one it is a bridge.
 *  cut: a narrow way between two of the points. ramps: at which points, with fractions. */
export interface Plan {
  name: string;
  points: Point[];
  high?: [number, number];
  cut?: { from: number; to: number; via: Point[] };
  ramps?: number[];
  rain?: boolean;
  night?: boolean;
  ducks?: number;
  pond?: [x: number, y: number, wide: number, deep: number];
  oil: number;
  puddles?: number;
  whirl?: boolean;
}
export const PLANS: Plan[] = [
  {
    name: 'Cul-de-sac',
    points: [
      [250, 214],
      [120, 214],
      [48, 182],
      [40, 100],
      [90, 42],
      [190, 40],
      [240, 78],
      [300, 42],
      [390, 40],
      [440, 100],
      [432, 182],
      [370, 214],
    ],
    oil: 1,
  },
  {
    name: 'Garden Hose',
    points: [
      [240, 226],
      [130, 226],
      [56, 220],
      [34, 180],
      [34, 74],
      [66, 32],
      [240, 30],
      [410, 32],
      [444, 64],
      [410, 96],
      [260, 96],
      [150, 98],
      [118, 130],
      [150, 162],
      [270, 162],
      [390, 160],
      [444, 180],
      [424, 220],
      [350, 226],
    ],
    oil: 2,
    puddles: 1,
  },
  {
    name: 'The Overpass',
    points: [
      [395, 216],
      [316, 190],
      [240, 128],
      [164, 66],
      [85, 40],
      [36, 84],
      [36, 172],
      [85, 216],
      [164, 190],
      [240, 128],
      [316, 66],
      [395, 40],
      [444, 84],
      [444, 172],
    ],
    high: [8.35, 9.65],
    oil: 2,
  },
  {
    name: 'Duck Pond',
    points: [
      [240, 34],
      [370, 34],
      [440, 66],
      [440, 140],
      [390, 172],
      [386, 216],
      [320, 226],
      [262, 180],
      [218, 180],
      [160, 226],
      [94, 216],
      [90, 172],
      [40, 140],
      [40, 66],
      [110, 34],
    ],
    cut: {
      from: 6,
      to: 9,
      via: [
        [284, 226],
        [196, 226],
      ],
    },
    pond: [240, 108, 118, 34],
    ducks: 0.02,
    oil: 2,
    puddles: 1,
  },
  {
    name: 'Night Shift',
    points: [
      [170, 30],
      [300, 30],
      [420, 32],
      [446, 76],
      [408, 112],
      [330, 104],
      [276, 132],
      [330, 164],
      [420, 164],
      [446, 200],
      [400, 228],
      [260, 226],
      [200, 178],
      [140, 226],
      [60, 224],
      [34, 180],
      [70, 140],
      [130, 122],
      [120, 84],
      [58, 82],
      [36, 50],
      [74, 30],
    ],
    ramps: [10.5],
    night: true,
    oil: 2,
  },
  {
    name: 'Wash Day',
    points: [
      [36, 128],
      [36, 70],
      [78, 32],
      [150, 40],
      [180, 100],
      [220, 132],
      [262, 100],
      [296, 40],
      [370, 30],
      [440, 56],
      [446, 130],
      [434, 200],
      [380, 226],
      [310, 192],
      [230, 188],
      [160, 226],
      [80, 224],
      [38, 190],
    ],
    ramps: [8.5],
    rain: true,
    oil: 1,
    puddles: 4,
    whirl: true,
  },
  {
    name: 'Pretzel',
    points: [
      [240, 226],
      [120, 226],
      [44, 206],
      [38, 130],
      [44, 56],
      [110, 30],
      [180, 50],
      [210, 100],
      [260, 118],
      [340, 118],
      [404, 100],
      [406, 44],
      [340, 28],
      [290, 56],
      [286, 118],
      [310, 168],
      [370, 178],
      [430, 176],
      [448, 204],
      [410, 228],
      [320, 228],
    ],
    high: [13.35, 14.8],
    oil: 2,
    whirl: true,
  },
  {
    name: 'Street Lights',
    points: [
      [34, 140],
      [34, 70],
      [70, 32],
      [130, 46],
      [146, 110],
      [176, 166],
      [214, 110],
      [224, 46],
      [280, 30],
      [320, 62],
      [310, 120],
      [350, 156],
      [388, 110],
      [396, 50],
      [440, 44],
      [448, 110],
      [446, 190],
      [400, 226],
      [240, 226],
      [80, 226],
      [36, 200],
    ],
    ramps: [17.6],
    night: true,
    rain: true,
    oil: 3,
    puddles: 2,
    whirl: true,
  },
];

// ------------------------------------------------ the road

export interface Way {
  x: Float32Array;
  y: Float32Array;
  /** The way ahead. The right hand is at (-ty, tx). */
  tx: Float32Array;
  ty: Float32Array;
  /** Which points of the plan it lies between. */
  u: Float32Array;
  n: number;
}
/** Takes the points off a closed line, so that no corner is tighter than a car can drive. */
function round(p: [number, number, number][]) {
  const n = p.length;
  const wide = 9;
  for (let k = 0; k < 6; k++) {
    const old = p.map(q => [q[0], q[1]]);
    for (let i = 0; i < n; i++) {
      let x = 0;
      let y = 0;
      for (let d = -wide; d <= wide; d++) {
        const q = old[(i + d + n) % n];
        x += q[0];
        y += q[1];
      }
      p[i][0] = x / (2 * wide + 1);
      p[i][1] = y / (2 * wide + 1);
    }
  }
}
/** A smooth line through all points, with the same space from each sample to the next. */
export function smooth(points: Point[], closed: boolean): Way {
  const n = points.length;
  const at = (i: number) => (closed ? points[(i + n) % n] : points[Math.min(n - 1, Math.max(0, i))]);
  const fine: [number, number, number][] = [];
  const spans = closed ? n : n - 1;
  for (let i = 0; i < spans; i++) {
    const [a, b, c, d] = [at(i - 1), at(i), at(i + 1), at(i + 2)];
    for (let k = 0; k < 40; k++) {
      const t = k / 40;
      const mix = (q: 0 | 1) =>
        0.5 *
        (2 * b[q] +
          (c[q] - a[q]) * t +
          (2 * a[q] - 5 * b[q] + 4 * c[q] - d[q]) * t * t +
          (3 * b[q] - a[q] - 3 * c[q] + d[q]) * t ** 3);
      fine.push([mix(0), mix(1), i + t]);
    }
  }
  if (closed) round(fine);
  fine.push(closed ? [fine[0][0], fine[0][1], spans] : [...at(spans), spans]);
  let long = 0;
  const far = fine.map((p, i) => (long += i ? Math.hypot(p[0] - fine[i - 1][0], p[1] - fine[i - 1][1]) : 0));
  const count = Math.round(long / SPACE);
  const size = closed ? count : count + 1;
  const w: Way = {
    x: new Float32Array(size),
    y: new Float32Array(size),
    tx: new Float32Array(size),
    ty: new Float32Array(size),
    u: new Float32Array(size),
    n: size,
  };
  let j = 0;
  for (let i = 0; i < size; i++) {
    const want = (i / count) * long;
    while (j < far.length - 2 && far[j + 1] < want) j++;
    const k = (want - far[j]) / (far[j + 1] - far[j] || 1);
    w.x[i] = fine[j][0] + (fine[j + 1][0] - fine[j][0]) * k;
    w.y[i] = fine[j][1] + (fine[j + 1][1] - fine[j][1]) * k;
    w.u[i] = fine[j][2] + (fine[j + 1][2] - fine[j][2]) * k;
  }
  for (let i = 0; i < size; i++) {
    const a = closed ? (i + size - 1) % size : Math.max(0, i - 1);
    const b = closed ? (i + 1) % size : Math.min(size - 1, i + 1);
    const l = Math.hypot(w.x[b] - w.x[a], w.y[b] - w.y[a]) || 1;
    w.tx[i] = (w.x[b] - w.x[a]) / l;
    w.ty[i] = (w.y[b] - w.y[a]) / l;
  }
  return w;
}

export class Track {
  readonly main: Way;
  readonly cut: (Way & { from: number; to: number }) | null = null;
  readonly ramps: number[];
  /** What a good driver does: how far beside the middle, and how fast. */
  readonly line: Float32Array;
  readonly pace: Float32Array;
  readonly plan: Plan;
  /** turned: the other way around. */
  constructor(plan: Plan, turned = false) {
    const n = plan.points.length;
    const flip = (u: number) => (n - u) % n;
    this.plan = !turned
      ? plan
      : {
          ...plan,
          points: plan.points.map((_, i) => plan.points[(n - i) % n]),
          high: plan.high && [n - plan.high[1], n - plan.high[0]],
          ramps: plan.ramps?.map(flip),
          cut: plan.cut && { from: flip(plan.cut.to), to: flip(plan.cut.from), via: [...plan.cut.via].reverse() },
        };
    const p = this.plan;
    this.main = smooth(p.points, true);
    this.ramps = (p.ramps ?? []).map(u => this.near(u));
    if (p.cut) {
      const from = this.near(p.cut.from);
      const to = this.near(p.cut.to);
      const m = this.main;
      const way = smooth([[m.x[from], m.y[from]], ...p.cut.via, [m.x[to], m.y[to]]], false);
      this.cut = { ...way, from, to };
    }
    this.line = this.ideal();
    this.pace = this.speeds();
  }
  /** The sample closest to a point of the plan. */
  private near(u: number) {
    let best = 0;
    for (let i = 0; i < this.main.n; i++) if (Math.abs(this.main.u[i] - u) < Math.abs(this.main.u[best] - u)) best = i;
    return best;
  }
  high(i: number) {
    const { high } = this.plan;
    const u = this.main.u[i];
    return !!high && u > high[0] && u < high[1];
  }
  /** A place on the road: how far along, and how far to the right of the middle. */
  spot(i: number, off = 0): Point {
    const m = this.main;
    const k = ((Math.round(i) % m.n) + m.n) % m.n;
    return [m.x[k] - m.ty[k] * off, m.y[k] + m.tx[k] * off];
  }
  /** Pulls a string through the road, as tight as the edges allow. */
  private ideal() {
    const { n } = this.main;
    const o = new Float32Array(n);
    const most = HALF - 9;
    const m = this.main;
    for (let k = 0; k < 260; k++)
      for (let i = 0; i < n; i++) {
        const a = this.spot(i - 7, o[(i - 7 + n) % n]);
        const b = this.spot(i + 7, o[(i + 7) % n]);
        const to = ((a[0] + b[0]) / 2 - m.x[i]) * -m.ty[i] + ((a[1] + b[1]) / 2 - m.y[i]) * m.tx[i];
        o[i] = Math.max(-most, Math.min(most, o[i] + (to - o[i]) * 0.5));
      }
    for (let k = 0; k < 24; k++) {
      const old = o.slice();
      for (let i = 0; i < n; i++) o[i] = (old[(i - 1 + n) % n] + old[i] * 2 + old[(i + 1) % n]) / 4;
    }
    return o;
  }
  private speeds() {
    const { n } = this.main;
    const v = new Float32Array(n);
    for (let i = 0; i < n; i++) {
      const [a, b, c] = [-6, 0, 6].map(d => this.spot(i + d, this.line[(i + d + n) % n]));
      const turn = Math.atan2(c[1] - b[1], c[0] - b[0]) - Math.atan2(b[1] - a[1], b[0] - a[0]);
      const bend = Math.abs(Math.atan2(Math.sin(turn), Math.cos(turn))) / (6 * SPACE);
      v[i] = Math.min(230, Math.sqrt(BITE / Math.max(bend, 1e-4)), 14 + 2.9 / Math.max(bend, 1e-4));
    }
    for (let i = 2 * n - 1; i >= 0; i--) {
      const q = i % n;
      v[q] = Math.min(v[q], Math.sqrt(v[(q + 1) % n] ** 2 + 2 * 150 * SPACE));
    }
    return v;
  }
}

// ------------------------------------------------ cars

const TOP = 152;
const PULL = 1.35; // how quickly a car gets to its top speed
const STOP = 270;
const TURN = 3.7; // radians a second
const GRIP = 5.4;
const BITE = 270; // how hard a good driver takes a bend
const SLIDE = 26; // sideways speed from which it is a drift
const SPIN = 0.85;
const BURN = 0.42; // of a full turbo in a second
export const PARTS = ['Tires', 'Engine', 'Turbo'] as const;
export interface Parts {
  tires: number;
  engine: number;
  turbo: number;
}
export interface Wish {
  /** -1 is left. */
  turn: number;
  /** Below 0 it brakes, and then goes backward. */
  gas: number;
  turbo: boolean;
}
export interface Car {
  who: number;
  x: number;
  y: number;
  vx: number;
  vy: number;
  face: number;
  /** The nearest sample of the road, and all of them since the start, backward ones taken off. */
  at: number;
  far: number;
  best: number;
  lap: number;
  off: number;
  cutting: boolean;
  spin: number;
  spun: number;
  air: number;
  drift: number;
  turbo: number;
  burning: boolean;
  /** When it was over, or 0. */
  done: number;
  laps: number[];
  hits: number;
  wrong: number;
  stuck: number;
  bias: number;
  skill: number;
  parts: Parts;
}
export type Kind = 'oil' | 'puddle' | 'cone' | 'wrench' | 'coin';
export interface Thing {
  kind: Kind;
  x: number;
  y: number;
  at: number;
  off: number;
  size: number;
  /** Cones that were hit fly for a moment. */
  vx: number;
  vy: number;
  gone: number;
}
/** What happened, for sounds and sparks. */
export interface News {
  what:
    | 'wall'
    | 'bump'
    | 'oil'
    | 'splash'
    | 'cone'
    | 'wrench'
    | 'coin'
    | 'jump'
    | 'land'
    | 'lap'
    | 'done'
    | 'duck'
    | 'whirl'
    | 'gate'
    | 'go'
    | 'lamp';
  car: number;
  x: number;
  y: number;
  hard: number;
}
const wrap = (i: number, n: number) => ((i % n) + n) % n;
const angle = (a: number) => Math.atan2(Math.sin(a), Math.cos(a));
export const GATE = 9;
const OPEN = 5.2; // seconds of one round of the gate, and how long of it it is open

export class Race {
  readonly track: Track;
  readonly cars: Car[] = [];
  things: Thing[] = [];
  news: News[] = [];
  /** Below 0 the lamps are still counting down. */
  time = -3.2;
  /** The ones who are through, in their order. */
  order: number[] = [];
  whirl: { x: number; y: number; at: number; off: number; way: number } | null = null;
  ducks: { k: number; at: number; wait: number; scared: number; way: number } | null = null;
  points = 0;
  wrenches = 0;
  private nextWrench = 1;
  private lamp = 3;
  private clean = true;
  private random: () => number;

  /** level: how many races were won before, which makes the neighbors faster. */
  constructor(plan: Plan, parts: Parts, level: number, random: () => number, turned = false) {
    this.random = random;
    this.track = new Track(plan, turned);
    const { track } = this;
    const m = track.main;
    const none = { tires: 0, engine: 0, turbo: 0 };
    for (let who = 0; who < 4; who++) {
      const place = who ? who - 1 : 3; // the visitor starts last
      const at = wrap(-5 - place * 5, m.n);
      const off = place % 2 ? 8 : -8;
      const [x, y] = track.spot(at, off);
      this.cars.push({
        who,
        x,
        y,
        vx: 0,
        vy: 0,
        face: Math.atan2(m.ty[at], m.tx[at]),
        at,
        far: at - m.n,
        best: at - m.n,
        lap: 0,
        off,
        cutting: false,
        spin: 0,
        spun: 0,
        air: 0,
        drift: 0,
        turbo: who ? 0.3 : 0.4,
        burning: false,
        done: 0,
        laps: [],
        hits: 0,
        wrong: 0,
        stuck: 0,
        bias: (who - 2) * 4,
        skill: Math.min(1.12, 0.62 + level * 0.038 + [0, 0, 0.025, 0.05][who]),
        parts: who ? none : parts,
      });
    }
    const put = (kind: Kind, size: number, count: number, wide = HALF - 9) => {
      for (let i = 0; i < count; i++) {
        const s = this.free(wide);
        if (s) this.things.push({ kind, size, ...s, vx: 0, vy: 0, gone: 0 });
      }
    };
    put('oil', 9, plan.oil + (level > 7 ? 1 : 0));
    put('puddle', 11, plan.puddles ?? 0);
    put('cone', 3, 3, HALF - 5);
    put('coin', 5, 4);
    if (plan.whirl) {
      const at = Math.floor(m.n * 0.5);
      const [x, y] = track.spot(at);
      this.whirl = { x, y, at, off: 0, way: 1 };
    }
    if (plan.ducks !== undefined)
      this.ducks = { k: 0, at: wrap(Math.round(m.n * 0.13), m.n), wait: 6, scared: 0, way: 1 };
  }
  /** A place on the road with nothing else near. */
  private free(wide: number) {
    const { main, ramps } = this.track;
    for (let k = 0; k < 60; k++) {
      const at = Math.floor(20 + this.random() * (main.n - 50));
      const off = (this.random() * 2 - 1) * wide;
      const [x, y] = this.track.spot(at, off);
      const high = [-6, 0, 6].some(d => this.track.high(wrap(at + d, main.n)));
      if (high || ramps.some(r => Math.abs(r - at) < 14)) continue;
      if (this.things.every(t => t.gone || Math.hypot(t.x - x, t.y - y) > 34)) return { x, y, at, off };
    }
    return null;
  }
  get me() {
    return this.cars[0];
  }
  tell(what: News['what'], car: Car | null, x: number, y: number, hard = 1) {
    this.news.push({ what, car: car?.who ?? -1, x, y, hard });
  }
  /** Who is where now. Whoever is through stays there. */
  get places() {
    const rest = this.cars.filter(c => !c.done).sort((a, b) => b.far - a.far);
    return [...this.order, ...rest.map(c => c.who)];
  }
  place(who: number) {
    return this.places.indexOf(who);
  }
  /** Whether the gate is open, and for how long it stays like that. */
  get gate() {
    const t = wrap(this.time, GATE);
    return t < OPEN ? { open: true, left: OPEN - t } : { open: false, left: GATE - t };
  }
  get over() {
    return !!this.me.done || this.late <= 0;
  }
  /** Seconds until nobody waits for the visitor any more. It begins when everybody else is through. */
  late = WAIT;

  // ------------------------------------------------ one moment

  tick(dt: number, wish: Wish) {
    const was = this.time;
    this.time += dt;
    if (this.time < 0) {
      if (Math.ceil(-this.time) < this.lamp) {
        this.lamp = Math.ceil(-this.time);
        this.tell('lamp', null, 0, 0);
      }
      return;
    }
    if (was < 0) this.tell('go', null, 0, 0);
    const shut = !this.gate.open;
    for (const c of this.cars) this.drive(c, c.who || c.done ? this.think(c) : wish, dt, shut);
    if (this.order.length === 3 && !this.me.done) this.late -= dt;
    this.bumps();
    this.lying(dt);
    this.alive(dt);
  }

  private drive(c: Car, w: Wish, dt: number, shut: boolean) {
    const { rain } = this.track.plan;
    const { parts } = c;
    let fx = Math.cos(c.face);
    let fy = Math.sin(c.face);
    let ahead = c.vx * fx + c.vy * fy;
    let side = -c.vx * fy + c.vy * fx;
    if (c.air > 0) {
      c.air -= dt;
      if (c.air <= 0) {
        c.air = 0;
        this.tell('land', c, c.x, c.y);
      }
    } else {
      const spinning = c.spin > 0;
      if (spinning) {
        c.spin -= dt;
        c.face += c.spun * dt * 9 * Math.min(1, c.spin * 2.5);
      } else {
        const hold = Math.max(-1, Math.min(1, ahead / 55));
        c.face += w.turn * TURN * (1 + parts.tires * 0.045) * hold * (1 - 0.22 * Math.min(1, ahead / 230)) * dt;
      }
      c.burning = w.turbo && c.turbo > 0.02 && !spinning && w.gas > 0;
      if (c.burning) c.turbo = Math.max(0, c.turbo - BURN * dt * (1 - parts.turbo * 0.08));
      const top = TOP * (c.who ? c.skill : 1 + parts.engine * 0.035) * (c.burning ? 1.34 + parts.turbo * 0.025 : 1);
      const pull = PULL * (1 + parts.engine * 0.05) * (c.burning ? 1.5 : 1);
      if (spinning) ahead -= ahead * 1.1 * dt;
      else if (w.gas >= 0) ahead += (top * w.gas - ahead) * pull * (w.gas ? 1 : 0.7) * dt;
      else ahead = ahead > 0 ? Math.max(0, ahead + STOP * w.gas * dt) : ahead + (-46 - ahead) * 2.4 * -w.gas * dt;
      const braking = w.gas < 0 && ahead > 40;
      const grip = GRIP * (1 + parts.tires * 0.09) * (rain ? 0.68 : 1) * (spinning ? 0.22 : braking ? 0.5 : 1);
      const kept = side * Math.exp(-grip * dt);
      ahead += (Math.abs(side) - Math.abs(kept)) * 0.42 * Math.sign(ahead || 1);
      side = kept;
      const sliding = Math.abs(side) > SLIDE && ahead > 50 && !spinning;
      c.drift = sliding ? c.drift + dt : 0;
      if (sliding && !c.burning)
        c.turbo = Math.min(1, c.turbo + dt * (0.24 + parts.turbo * 0.03) * Math.min(2, Math.abs(side) / 45));
      fx = Math.cos(c.face);
      fy = Math.sin(c.face);
      c.vx = ahead * fx - side * fy;
      c.vy = ahead * fy + side * fx;
      this.draft(c, dt);
    }
    c.x += c.vx * dt;
    c.y += c.vy * dt;
    this.keep(c, shut);
    this.count(c, dt);
  }
  /** Right behind somebody else, the air pulls along. */
  private draft(c: Car, dt: number) {
    for (const o of this.cars) {
      if (o === c || o.air > 0) continue;
      const dx = o.x - c.x;
      const dy = o.y - c.y;
      const d = Math.hypot(dx, dy);
      if (d < 14 || d > 52 || Math.hypot(c.vx, c.vy) < 80) continue;
      const v = Math.hypot(c.vx, c.vy);
      if ((dx * c.vx + dy * c.vy) / d / v < 0.95 || Math.abs(this.apart(o, c)) > 20) continue;
      c.vx += (c.vx / v) * 22 * dt;
      c.vy += (c.vy / v) * 22 * dt;
      if (!c.burning) c.turbo = Math.min(1, c.turbo + 0.07 * dt);
      return;
    }
  }
  /** How many samples one car is ahead of another, whatever lap they are in. */
  private apart(a: Car, b: Car) {
    const { n } = this.track.main;
    const d = wrap(a.at - b.at, n);
    return d > n / 2 ? d - n : d;
  }

  /** Finds a car on the road and keeps it there. */
  private keep(c: Car, shut: boolean) {
    const { main: m, cut } = this.track;
    let at = c.at;
    let least = Infinity;
    for (let d = -5; d <= 5; d++) {
      const i = wrap(c.at + d, m.n);
      const q = (c.x - m.x[i]) ** 2 + (c.y - m.y[i]) ** 2;
      if (q < least) {
        least = q;
        at = i;
      }
    }
    const off = (c.x - m.x[at]) * -m.ty[at] + (c.y - m.y[at]) * m.tx[at];
    const out = Math.max(Math.abs(off), Math.sqrt(least) - 2) - (HALF - SIZE + 1);
    let moved = wrap(at - c.at + m.n / 2, m.n) - m.n / 2;
    c.cutting = false;
    if (cut && out > 0) {
      let i = 0;
      let near = Infinity;
      for (let k = 0; k < cut.n; k++) {
        const q = (c.x - cut.x[k]) ** 2 + (c.y - cut.y[k]) ** 2;
        if (q < near) {
          near = q;
          i = k;
        }
      }
      const beside = (c.x - cut.x[i]) * -cut.ty[i] + (c.y - cut.y[i]) * cut.tx[i];
      const over = Math.abs(beside) - (NARROW - SIZE + 1);
      const all = wrap(cut.to - cut.from, m.n);
      const from = wrap(c.at - cut.from, m.n);
      if (over < out && Math.sqrt(near) < NARROW + 6 && (from <= all + 6 || from > m.n - 7)) {
        c.cutting = true;
        const now = wrap(cut.from + Math.round((i / (cut.n - 1)) * all), m.n);
        moved = wrap(now - c.at + m.n / 2, m.n) - m.n / 2;
        at = now;
        c.off = beside;
        if (over > 0) this.wall(c, -cut.ty[i] * Math.sign(beside), cut.tx[i] * Math.sign(beside), over);
        const mid = (cut.n - 1) / 2;
        const past = (c.x - cut.x[Math.round(mid)]) * cut.tx[i] + (c.y - cut.y[Math.round(mid)]) * cut.ty[i];
        if (shut && Math.abs(past) < SIZE + 3 && c.air <= 0) {
          const s = past < 0 ? 1 : -1;
          this.wall(c, cut.tx[i] * s, cut.ty[i] * s, SIZE + 3 - Math.abs(past));
        }
      }
    }
    if (!c.cutting) {
      c.off = off;
      if (out > 0) {
        const s = Math.sign(off);
        this.wall(c, -m.ty[at] * s, m.tx[at] * s, out);
      }
    }
    c.at = at;
    c.far += moved;
  }
  /** nx, ny: the way into the wall. */
  private wall(c: Car, nx: number, ny: number, deep: number) {
    c.x -= nx * deep;
    c.y -= ny * deep;
    const into = c.vx * nx + c.vy * ny;
    if (into <= 0) return;
    c.vx -= nx * into * 1.38;
    c.vy -= ny * into * 1.38;
    if (into < 22) return;
    const slow = 1 - Math.min(0.32, into / 420);
    c.vx *= slow;
    c.vy *= slow;
    c.hits++;
    if (!c.who) this.clean = false;
    this.tell('wall', c, c.x + nx * SIZE, c.y + ny * SIZE, into / 100);
  }

  private count(c: Car, dt: number) {
    const m = this.track.main;
    for (const r of this.track.ramps)
      if (c.air <= 0 && !c.cutting && c.at >= r && c.at < r + 3 && Math.abs(c.off) < 13) {
        const v = c.vx * m.tx[r] + c.vy * m.ty[r];
        if (v > 85) {
          c.air = 0.28 + v / 560;
          this.tell('jump', c, c.x, c.y);
          if (!c.who && !c.done) this.points += 10;
        }
      }
    c.wrong = c.far < c.best - 8 && c.vx * m.tx[c.at] + c.vy * m.ty[c.at] < -15 ? c.wrong + dt : 0;
    c.best = Math.max(c.best, c.far);
    if (c.done) return;
    const lap = Math.floor(c.far / m.n);
    if (lap <= c.lap - 1 || c.far < (c.lap + 1) * m.n) return;
    c.lap++;
    c.laps.push(this.time - c.laps.reduce((a, b) => a + b, 0));
    if (!c.who) {
      if (this.clean) this.points += 25;
      this.clean = true;
    }
    if (c.lap < LAPS) {
      this.tell('lap', c, c.x, c.y);
      return;
    }
    c.done = this.time;
    this.order.push(c.who);
    if (!c.who) this.points += PRIZES[this.order.length - 1];
    this.tell('done', c, c.x, c.y);
  }

  private bumps() {
    for (let i = 0; i < 4; i++)
      for (let j = i + 1; j < 4; j++) {
        const a = this.cars[i];
        const b = this.cars[j];
        const dx = b.x - a.x;
        const dy = b.y - a.y;
        const d = Math.hypot(dx, dy) || 0.01;
        if (d >= SIZE * 2 - 1 || a.air > 0 !== b.air > 0 || Math.abs(this.apart(a, b)) > 24) continue;
        const nx = dx / d;
        const ny = dy / d;
        const deep = (SIZE * 2 - 1 - d) / 2;
        a.x -= nx * deep;
        a.y -= ny * deep;
        b.x += nx * deep;
        b.y += ny * deep;
        const into = (a.vx - b.vx) * nx + (a.vy - b.vy) * ny;
        if (into <= 0) continue;
        const k = into * 0.72;
        a.vx -= nx * k;
        a.vy -= ny * k;
        b.vx += nx * k;
        b.vy += ny * k;
        if (into > 18) this.tell('bump', i ? b : a, a.x + nx * SIZE, a.y + ny * SIZE, into / 100);
      }
  }

  // ------------------------------------------------ what is on the road

  private slip(c: Car, what: 'oil' | 'whirl') {
    if (c.spin > 0) return;
    c.spin = SPIN * (what === 'whirl' ? 1.15 : 1) * (1 - c.parts.tires * 0.07);
    c.spun = this.random() < 0.5 ? -1 : 1;
    this.tell(what, c, c.x, c.y);
  }
  private lying(dt: number) {
    for (const t of this.things) {
      if (t.gone) {
        t.gone += dt;
        t.x += t.vx * dt;
        t.y += t.vy * dt;
        t.vx *= Math.exp(-2.5 * dt);
        t.vy *= Math.exp(-2.5 * dt);
        continue;
      }
      for (const c of this.cars) {
        if (c.air > 0 || Math.hypot(c.x - t.x, c.y - t.y) > t.size + (t.kind === 'oil' ? 2 : 4)) continue;
        if (t.kind === 'oil') {
          if (Math.hypot(c.vx, c.vy) > 45) this.slip(c, 'oil');
        } else if (t.kind === 'puddle') {
          const v = Math.hypot(c.vx, c.vy);
          if (v > 55) {
            const k = Math.exp(-1.7 * dt);
            c.vx *= k;
            c.vy *= k;
            if (Math.floor(this.time * 9) !== Math.floor((this.time - dt) * 9))
              this.tell('splash', c, c.x, c.y, v / 100);
          }
        } else if (t.kind === 'cone') {
          t.gone = dt;
          t.vx = c.vx * 0.9 + (this.random() - 0.5) * 60;
          t.vy = c.vy * 0.9 + (this.random() - 0.5) * 60;
          c.vx *= 0.88;
          c.vy *= 0.88;
          this.tell('cone', c, t.x, t.y);
        } else if (!c.who && !c.done) {
          t.gone = dt;
          if (t.kind === 'wrench') {
            this.wrenches++;
            this.points += 50;
          } else this.points += 20;
          this.tell(t.kind, c, t.x, t.y);
        }
        if (t.gone) break;
      }
    }
    this.things = this.things.filter(t => t.gone < 1.2);
    if (this.time > this.nextWrench && !this.things.some(t => t.kind === 'wrench')) {
      this.nextWrench = this.time + 8 + this.random() * 4;
      const s = this.free(HALF - 8);
      if (s) this.things.push({ kind: 'wrench', size: 6, ...s, vx: 0, vy: 0, gone: 0 });
    }
  }
  /** Where the ducks are, the mother first. */
  get flock(): Point[] {
    const d = this.ducks;
    if (!d || d.k <= 0) return [];
    return [0, 1, 2, 3].map(i => {
      const [x, y] = this.track.spot(
        d.at - (d.scared ? (i - 1.5) * d.scared * 14 : 0),
        (-34 + d.k * 26 - i * 7) * d.way,
      );
      return [x, y];
    });
  }
  private alive(dt: number) {
    const w = this.whirl;
    const m = this.track.main;
    if (w) {
      w.at += dt * 9 * w.way;
      if (this.random() < dt * 0.12) w.way *= -1;
      w.off = Math.sin(this.time * 0.9) * 13;
      [w.x, w.y] = this.track.spot(w.at, w.off);
      const i = wrap(Math.round(w.at), m.n);
      for (const c of this.cars) {
        const d = Math.abs(wrap(c.at - i + m.n / 2, m.n) - m.n / 2);
        if (c.air <= 0 && d < 9 && Math.hypot(c.x - w.x, c.y - w.y) < 10) this.slip(c, 'whirl');
      }
    }
    const d = this.ducks;
    if (!d) return;
    if (d.wait > 0) {
      d.wait -= dt;
      return;
    }
    d.k += dt * (d.scared ? 2.4 : 0.5);
    if (d.scared) d.scared += dt;
    if (d.k > 3.6) {
      Object.assign(d, { k: 0, wait: 7 + this.random() * 5, scared: 0, way: -d.way });
      return;
    }
    if (d.scared) return;
    for (const c of this.cars)
      if (c.air <= 0 && Math.abs(c.at - d.at) < 14 && this.flock.some(([x, y]) => Math.hypot(c.x - x, c.y - y) < 14)) {
        d.scared = dt; // they always get away
        c.vx *= 0.45;
        c.vy *= 0.45;
        this.tell('duck', c, c.x, c.y);
        return;
      }
  }

  // ------------------------------------------------ the neighbors

  /** What a driver does who knows the way. Also drives the visitor's car after the finish, and plays in the tests. */
  think(c: Car): Wish {
    const { main: m, line, pace, cut } = this.track;
    const v = Math.hypot(c.vx, c.vy);
    const reach = Math.round(4 + v * 0.052);
    let bias = c.bias;
    // Around what lies there, if they notice it
    for (const t of this.things) {
      if (t.gone || (t.kind !== 'oil' && t.kind !== 'cone' && t.kind !== 'puddle')) continue;
      const d = wrap(t.at - c.at, m.n);
      if (d < 2 || d > 26 || (t.at * 7 + c.who * 13 + c.lap * 5) % 10 > c.skill * 10 - 2) continue;
      const mine = line[t.at] + bias;
      if (Math.abs(mine - t.off) < t.size + 8) bias += (t.off > 0 ? -1 : 1) * (t.size + 10);
    }
    for (const o of this.cars) {
      const d = this.apart(o, c);
      if (o !== c && d > 1 && d < 9 && Math.abs(o.off - c.off) < 11 && Math.hypot(o.vx, o.vy) < v)
        bias += o.off > 0 ? -11 : 11;
    }
    let to = wrap(c.at + reach, m.n);
    let [x, y] = this.track.spot(to, Math.max(-HALF + 8, Math.min(HALF - 8, line[to] + bias)));
    if (cut) {
      const before = wrap(cut.from - c.at, m.n);
      const all = wrap(cut.to - cut.from, m.n);
      const from = wrap(c.at - cut.from, m.n);
      const { open, left } = this.gate;
      const takes = c.cutting || ((c.lap + c.who) % 2 === 0 && open && left > 1.3);
      if (takes && (before <= reach || (c.cutting && from < all))) {
        const k = c.cutting ? (from / all) * (cut.n - 1) : -before;
        const i = Math.max(0, Math.round(k + reach * 0.8));
        if (i < cut.n) {
          x = cut.x[i];
          y = cut.y[i];
          to = -1;
        }
      }
    }
    const want = Math.atan2(y - c.y, x - c.x);
    const turn = Math.max(-1, Math.min(1, angle(want - c.face) * 3.2));
    const slow = Math.abs(angle(want - c.face)) > 1.2;
    const wet = this.track.plan.rain ? 0.88 : 1;
    const good = 1 + c.parts.tires * 0.02 + c.parts.engine * 0.012;
    let fast = to < 0 ? 130 : pace[wrap(c.at + 3, m.n)] * wet * good * (0.55 + c.skill * 0.45);
    // Not too far ahead of the visitor, and not hopelessly behind
    const lead = c.who ? (c.far - this.me.far) / m.n : 0;
    if (c.who) fast *= lead > 0.25 ? 0.93 : lead < -0.3 ? 1.05 : 1;
    if (c.done) fast = Math.min(fast, 85);
    const gas = slow ? 0.35 : v > fast * 1.06 ? -0.8 : v > fast ? 0.2 : 1;
    const straight = [0, 8, 16, 24].every(d => pace[wrap(c.at + d, m.n)] > 175);
    const turbo = !c.done && straight && Math.abs(turn) < 0.4 && (c.burning ? c.turbo > 0.05 : c.turbo > 0.55);
    if (v < 14 && this.time > 1.5) c.stuck++;
    else if (v > 40) c.stuck = 0;
    if (c.stuck > 60) {
      if (c.stuck > 150) c.stuck = 0;
      return { turn: -turn, gas: -1, turbo: false };
    }
    return { turn, gas, turbo };
  }
}

// ------------------------------------------------ a whole season

export class Season {
  readonly parts: Parts = { tires: 0, engine: 0, turbo: 0 };
  wrenches = 0;
  score = 0;
  tries = TRIES;
  /** Races won or second, which is also the number of the next one. */
  round = 0;
  race!: Race;
  private random: () => number;
  constructor(random: () => number) {
    this.random = random;
    this.next();
  }
  /** After all tracks, the same ones come the other way around. */
  get plan() {
    return PLANS[this.round % PLANS.length];
  }
  get year() {
    return Math.floor(this.round / PLANS.length) + 1;
  }
  next() {
    this.race = new Race(this.plan, this.parts, this.round, this.random, this.year % 2 === 0);
  }
  /** The visitor is through. The first two go on, everybody else needs another try. Returns whether they go on. */
  settle() {
    const { race } = this;
    const good = race.order.slice(0, 2).includes(0);
    this.score += Math.round(race.points * (1 + 0.1 * Math.min(10, this.round)));
    this.wrenches += race.wrenches;
    if (good) this.round++;
    else this.tries--;
    return good;
  }
  get over() {
    return this.tries <= 0;
  }
  can(part: keyof Parts) {
    return this.wrenches >= COST && this.parts[part] < FULL;
  }
  buy(part: keyof Parts) {
    if (!this.can(part)) return false;
    this.wrenches -= COST;
    this.parts[part]++;
    return true;
  }
}
