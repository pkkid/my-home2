// How the cornhole bags fly, fold, slide, push each other, and drop into the hole. Without any picture, so that the service works out every throw itself (corn.ts) and the pages show the same one.
//
// Everything is in the axes of the court, in meters: x from one board to the other, y across, z up, with the middle of the court at 0. A bag is a soft net of 4 by 4 points. They stay about as
// far apart as in the flat bag, and each one is a small ball that touches the board, the grass, and the balls of other bags. That is enough for a bag to hang over the edge of the hole and slip in.

/** Where it is played: the middle in house coordinates, the way from one board to the other in degrees, and the height of the lawn there. Open, nearly flat, and away from trees and beds. */
export const COURT = [1.0, 17.5, 0, -0.705] as const;
/** How far apart the front edges of the boards are (27 feet), half of it, and what the lawn does there: how it falls to one side, and how high the grass carries a bag. */
export const APART = 8.23,
  FRONT = APART / 2,
  FALL = -0.1,
  GRASS = 0.04;
/** The board, see assets/cornhole-board: width, length, height of the frame with the plywood, the hole. SLOPE: how it stands. BASE: its front edge stands on the higher side of the lawn, and level. */
export const WIDE = 0.61,
  LONG = 1.219,
  DEEP = 0.102,
  HOLE = 0.0762,
  FAR = LONG - 0.2286,
  SLOPE = Math.asin((0.305 - DEEP) / LONG),
  BASE = 0.0305;
export const SIDE = 4,
  POINTS = SIDE * SIDE,
  GAP = 0.043,
  BALL = 0.0155,
  PLY = 0.0125;
const STEP = 1 / 240;
const ROUNDS = 5;
const G = 9.81;
const RUB = 0.5;
const RIM = 0.08;
const CLOTH = 0.45;
const LAWN = 0.95;
const LONGEST = 7;
const COS = Math.cos(SLOPE);
const SIN = Math.sin(SLOPE);

export type Lies = 'air' | 'off' | 'on' | 'in';
/** One throw: where the bag leaves the hand, how fast, and how it spins, in turns a second. */
export interface Throw {
  at: number[];
  v: number[];
  spin: number;
}

/** Pairs of points that keep their distance, and how firmly. Neighbors hardly give, others let the bag fold. */
const TIES: [number, number, number, number][] = [];
for (let i = 0; i < SIDE; i++)
  for (let j = 0; j < SIDE; j++)
    for (const [a, b, firm] of [
      [1, 0, 0.9],
      [0, 1, 0.9],
      [1, 1, 0.3],
      [1, -1, 0.3],
      [2, 0, 0.03],
      [0, 2, 0.03],
    ]) {
      const x = i + a;
      const y = j + b;
      if (x < SIDE && y >= 0 && y < SIDE) TIES.push([i * SIDE + j, x * SIDE + y, Math.hypot(a, b) * GAP, firm]);
    }

export class Bag {
  /** Where its points are, and where they were a step ago. */
  p = new Float64Array(POINTS * 3);
  q = new Float64Array(POINTS * 3);
  lies: Lies = 'air';
  still = true;
  /** Not thrown yet. */
  waits = true;
  private calm = 0;
  /** Which points went through the hole. */
  under = new Uint8Array(POINTS);
  /** Touched the lawn in this step. */
  low = false;
  /** Enough of it is through the hole to pull the rest along. */
  hangs = false;
  /** Steps since most of it is through. A last corner that stays on the rim then slips in as well. */
  sinks = 0;
  /** Flat, with its middle here. */
  put(x: number, y: number, z: number, turn = 0) {
    const c = Math.cos(turn);
    const s = Math.sin(turn);
    const m = (SIDE - 1) / 2;
    for (let i = 0; i < POINTS; i++) {
      const a = (Math.floor(i / SIDE) - m) * GAP;
      const b = ((i % SIDE) - m) * GAP;
      this.p[i * 3] = x + a * c - b * s;
      this.p[i * 3 + 1] = y + a * s + b * c;
      this.p[i * 3 + 2] = z;
    }
    this.q.set(this.p);
  }
  throw({ at, v, spin }: Throw) {
    this.put(at[0], at[1], at[2], Math.atan2(v[1], v[0]));
    const w = spin * 2 * Math.PI;
    const { p, q } = this;
    for (let i = 0; i < POINTS; i++) {
      const dx = p[i * 3] - at[0];
      const dy = p[i * 3 + 1] - at[1];
      q[i * 3] = p[i * 3] - (v[0] - w * dy) * STEP;
      q[i * 3 + 1] = p[i * 3 + 1] - (v[1] + w * dx) * STEP;
      q[i * 3 + 2] = p[i * 3 + 2] - v[2] * STEP;
    }
    this.still = this.waits = false;
    this.calm = 0;
    this.lies = 'air';
    this.under.fill(0);
    this.sinks = 0;
  }
  get middle(): [number, number, number] {
    let x = 0;
    let y = 0;
    let z = 0;
    for (let i = 0; i < POINTS; i++) {
      x += this.p[i * 3];
      y += this.p[i * 3 + 1];
      z += this.p[i * 3 + 2];
    }
    return [x / POINTS, y / POINTS, z / POINTS];
  }
  /** Its points in millimeters, to send them. */
  get packed() {
    return Array.from(this.p, v => Math.round(v * 1000));
  }
  set packed(n: number[]) {
    n.forEach((v, i) => {
      this.p[i] = v / 1000;
    });
    this.q.set(this.p);
    this.waits = false;
    this.still = true;
  }
  wake() {
    if (!this.waits) {
      this.still = false;
      this.calm = 0;
    }
  }
  /** Falls asleep after it hardly moved for a while. */
  rest() {
    const { p, q } = this;
    let most = 0;
    for (let i = 0; i < p.length; i++) most = Math.max(most, Math.abs(p[i] - q[i]));
    this.calm = most < 0.05 * STEP ? this.calm + 1 : 0;
    if (this.calm > 40) {
      this.still = true;
      q.set(p);
    }
  }
}
export const lawn = (y: number) => FALL * y;

/** Where a point is, seen from a board: along it from the front edge, across, and above the ground it stands on, at a right angle to it. end: -1 or 1. */
export const seen = (end: number, x: number, z: number): [number, number] => {
  const a = x * end - FRONT;
  const b = z - BASE;
  return [a * COS + b * SIN, b * COS - a * SIN];
};
export class Court {
  time = 0;
  /** Something struck, with how hard: for the sounds. */
  hits: { bag: number; hard: number; on: 'board' | 'lawn' | 'bag' }[] = [];
  bags: Bag[];
  constructor(bags: Bag[]) {
    this.bags = bags;
  }
  get still() {
    return this.bags.every(b => b.still);
  }

  step() {
    const { bags } = this;
    const awake = bags.filter(b => !b.still);
    this.time += STEP;
    for (const b of awake) {
      const { p, q } = b;
      b.low = false;
      const n = b.under.reduce((a, u) => a + u, 0);
      b.hangs = n > 3;
      b.sinks = n > 9 ? b.sinks + 1 : 0;
      if (b.sinks > 50) b.under.fill(1);
      for (let i = 0; i < p.length; i += 3)
        for (let c = 0; c < 3; c++) {
          const now = p[i + c];
          const v = (now - q[i + c]) * 0.9996;
          q[i + c] = now;
          p[i + c] = now + v - (c === 2 ? G * STEP * STEP : 0);
        }
    }
    for (const b of awake) if (b.hangs) this.pull(b);
    for (let r = 0; r < ROUNDS; r++) {
      for (const b of awake) {
        const { p } = b;
        for (const [i, j, far, firm] of TIES) {
          const a = i * 3;
          const c = j * 3;
          const x = p[c] - p[a];
          const y = p[c + 1] - p[a + 1];
          const z = p[c + 2] - p[a + 2];
          const d = Math.sqrt(x * x + y * y + z * z) || 1e-9;
          const k = ((d - far) / d) * 0.5 * firm;
          p[a] += x * k;
          p[a + 1] += y * k;
          p[a + 2] += z * k;
          p[c] -= x * k;
          p[c + 1] -= y * k;
          p[c + 2] -= z * k;
        }
      }
      for (let i = 0; i < bags.length; i++)
        for (let j = i + 1; j < bags.length; j++) if (!bags[i].still || !bags[j].still) this.meet(i, j, r);
      for (const b of awake) for (let i = 0; i < POINTS; i++) this.touch(b, i * 3, r);
    }
    for (const b of awake) b.rest();
  }

  /** The part of a bag that hangs in the hole pulls the rest after it, around the rim. */
  private pull(b: Bag) {
    const { p } = b;
    const end = p[0] < 0 ? -1 : 1;
    const hx = (FRONT + FAR * COS) * end;
    for (let i = 0; i < POINTS; i++)
      if (!b.under[i]) {
        const x = hx - p[i * 3];
        const y = -p[i * 3 + 1];
        const l = Math.sqrt(x * x + y * y);
        if (l > 0.02 && l < HOLE + 0.13) {
          p[i * 3] += (x / l) * 5 * STEP * STEP;
          p[i * 3 + 1] += (y / l) * 5 * STEP * STEP;
        }
      }
  }

  /** Pushes a point out of what it is in, along n and so far, and rubs: it loses as much of its way along the surface as it was pushed out, times rub. */
  private push(
    b: Bag,
    i: number,
    nx: number,
    ny: number,
    nz: number,
    far: number,
    rub: number,
    on: 'board' | 'lawn',
    first: boolean,
  ) {
    const { p, q } = b;
    if (first) {
      const into = -((p[i] - q[i]) * nx + (p[i + 1] - q[i + 1]) * ny + (p[i + 2] - q[i + 2]) * nz) / STEP;
      if (into > 0.8) this.strike(b, into, on);
    }
    const was = Math.max(0, (p[i] - q[i]) * nx + (p[i + 1] - q[i + 1]) * ny + (p[i + 2] - q[i + 2]) * nz);
    p[i] += nx * far;
    p[i + 1] += ny * far;
    p[i + 2] += nz * far;
    const over = (p[i] - q[i]) * nx + (p[i + 1] - q[i + 1]) * ny + (p[i + 2] - q[i + 2]) * nz - was;
    if (over > 0) {
      q[i] += nx * over;
      q[i + 1] += ny * over;
      q[i + 2] += nz * over;
    } // being pushed out gives no speed
    let x = p[i] - q[i];
    let y = p[i + 1] - q[i + 1];
    let z = p[i + 2] - q[i + 2];
    const n = x * nx + y * ny + z * nz;
    x -= n * nx;
    y -= n * ny;
    z -= n * nz;
    const d = Math.sqrt(x * x + y * y + z * z);
    if (d < 1e-12) return;
    const k = Math.min(1, (rub * far) / d);
    p[i] -= x * k;
    p[i + 1] -= y * k;
    p[i + 2] -= z * k;
  }
  private strike(b: Bag, hard: number, on: 'board' | 'lawn' | 'bag') {
    const bag = this.bags.indexOf(b);
    const last = this.hits.at(-1);
    if (last?.bag === bag && last.on === on) last.hard = Math.max(last.hard, hard);
    else this.hits.push({ bag, hard, on });
  }

  private touch(b: Bag, i: number, r: number) {
    const { p } = b;
    const end = p[i] < 0 ? -1 : 1;
    const y = p[i + 1];
    const [d, h] = seen(end, p[i], p[i + 2]);
    const half = WIDE / 2;
    let ground = lawn(y) + GRASS;
    if (d > -BALL && d < LONG + BALL && Math.abs(y) < half + BALL && h < DEEP + BALL) {
      const e = d - FAR;
      const far = Math.sqrt(e * e + y * y);
      const was = seen(end, b.q[i], b.q[i + 2])[1];
      const k = i / 3;
      const flat = (nd: number, nh: number): [number, number, number] => [
        (nd * COS - nh * SIN) * end,
        0,
        nd * SIN + nh * COS,
      ];
      if (b.under[k]) {
        // came through the hole: the frame and the plywood above keep it there
        ground = lawn(y) + 0.02;
        const D = LONG - 0.05;
        const Y = half - 0.05;
        if (((far < HOLE && h > DEEP - PLY) || h > DEEP) && b.sinks <= 50) b.under[k] = 0;
        else {
          if (far >= HOLE - 0.004 && h > DEEP - PLY - BALL * 0.6) {
            const n = flat(0, -1);
            this.push(
              b,
              i,
              n[0],
              0,
              n[2],
              (h - (DEEP - PLY - BALL * 0.6)) * (h > DEEP - PLY ? 0.04 : 1),
              RIM,
              'board',
              false,
            );
          }
          if (d > D) {
            const n = flat(-1, 0);
            this.push(b, i, n[0], 0, n[2], d - D, RIM, 'board', !r);
          }
          if (Math.abs(y) > Y) this.push(b, i, 0, -Math.sign(y), 0, Math.abs(y) - Y, RIM, 'board', false);
        }
      } else if (far < HOLE) {
        // in the hole, or on its edge
        if (h < DEEP - PLY) b.under[k] = 1;
        const gap = HOLE - far;
        const deep = DEEP - h;
        const c = far || 1e-9;
        if (deep > 0) {
          if (gap < BALL * 0.5) {
            const n = flat(-e / c, 0);
            this.push(b, i, n[0], -y / c, n[2], BALL * 0.5 - gap, RIM, 'board', !r);
          }
        } else {
          const l = Math.sqrt(gap * gap + deep * deep) || 1e-9;
          if (l < BALL) {
            const n = flat(((-e / c) * gap) / l, -deep / l);
            this.push(b, i, n[0], ((-y / c) * gap) / l, n[2], BALL - l, RIM, 'board', !r);
          }
        }
      } else if (was > DEEP - PLY || (h > DEEP - 0.02 && d > 0.02 && d < LONG - 0.02 && Math.abs(y) < half - 0.02)) {
        if (d > 0 && d < LONG && Math.abs(y) < half) {
          const n = flat(0, 1);
          this.push(
            b,
            i,
            n[0],
            0,
            n[2],
            DEEP + BALL - h,
            b.hangs && far < HOLE + 0.13 ? 0.02 : far < HOLE + 0.02 ? RIM * 2 : RUB,
            'board',
            !r,
          );
        } else this.edge(b, i, end, d, y, h, r);
      } else this.beside(b, i, end, d, y, h, r);
    }
    if (p[i + 2] < ground) {
      b.low = true;
      this.push(b, i, 0, -FALL, 1, ground - p[i + 2], LAWN, 'lawn', !r);
    }
  }
  /** Over the rim of the board: a rounded edge. */
  private edge(b: Bag, i: number, end: number, d: number, y: number, h: number, r: number) {
    const half = WIDE / 2;
    const x = d - Math.min(LONG, Math.max(0, d));
    const s = y - Math.min(half, Math.max(-half, y));
    const u = h - Math.min(DEEP, h);
    const l = Math.sqrt(x * x + s * s + u * u);
    if (l >= BALL || l < 1e-9) return;
    const nd = x / l;
    const nh = u / l;
    this.push(b, i, (nd * COS - nh * SIN) * end, s / l, nd * SIN + nh * COS, BALL - l, RUB, 'board', !r);
  }
  /** Against the frame, from outside. */
  private beside(b: Bag, i: number, end: number, d: number, y: number, h: number, r: number) {
    if (h < -0.05) return;
    const half = WIDE / 2 + BALL;
    const ways: [number, number, number, number][] = [
      [d + BALL, -1, 0, 0],
      [LONG + BALL - d, 1, 0, 0],
      [y + half, 0, -1, 0],
      [half - y, 0, 1, 0],
      [DEEP + BALL - h, 0, 0, 1],
    ];
    let best = ways[0];
    for (const w of ways) if (w[0] < best[0]) best = w;
    const [far, nd, ny, nh] = best;
    if (far <= 0) return;
    this.push(b, i, (nd * COS - nh * SIN) * end, ny, nd * SIN + nh * COS, far, RUB, 'board', !r);
  }

  /** Two bags: every ball of one against every ball of the other. */
  private meet(m: number, n: number, r: number) {
    const a = this.bags[m];
    const b = this.bags[n];
    if (a.waits || b.waits) return;
    const [x0, y0, z0] = a.middle;
    const [x1, y1, z1] = b.middle;
    if (Math.abs(x0 - x1) > 0.24 || Math.abs(y0 - y1) > 0.24 || Math.abs(z0 - z1) > 0.2) return;
    const D = 2 * BALL;
    const P = a.p;
    const Q = b.p;
    for (let i = 0; i < P.length; i += 3)
      for (let j = 0; j < Q.length; j += 3) {
        const x = Q[j] - P[i];
        const y = Q[j + 1] - P[i + 1];
        const z = Q[j + 2] - P[i + 2];
        const d2 = x * x + y * y + z * z;
        if (d2 >= D * D || d2 < 1e-12) continue;
        const d = Math.sqrt(d2);
        const nx = x / d;
        const ny = y / d;
        const nz = z / d;
        const vx = Q[j] - b.q[j] - P[i] + a.q[i];
        const vy = Q[j + 1] - b.q[j + 1] - P[i + 1] + a.q[i + 1];
        const vz = Q[j + 2] - b.q[j + 2] - P[i + 2] + a.q[i + 2];
        const into = -(vx * nx + vy * ny + vz * nz);
        if (into > 0.25 * STEP) {
          a.wake();
          b.wake();
          if (!r && into > 1.2 * STEP) this.strike(b, into / STEP, 'bag');
        }
        const far = (D - d) * 0.5;
        const wa = a.still ? 0 : b.still ? 2 : 1;
        const wb = b.still ? 0 : a.still ? 2 : 1;
        P[i] -= nx * far * wa;
        P[i + 1] -= ny * far * wa;
        P[i + 2] -= nz * far * wa;
        Q[j] += nx * far * wb;
        Q[j + 1] += ny * far * wb;
        Q[j + 2] += nz * far * wb;
        const tx = vx + into * nx;
        const ty = vy + into * ny;
        const tz = vz + into * nz;
        const t = Math.sqrt(tx * tx + ty * ty + tz * tz);
        if (t < 1e-12) continue;
        const k = Math.min(1, (CLOTH * 2 * far) / t) * 0.5;
        P[i] += tx * k * wa;
        P[i + 1] += ty * k * wa;
        P[i + 2] += tz * k * wa;
        Q[j] -= tx * k * wb;
        Q[j + 1] -= ty * k * wb;
        Q[j + 2] -= tz * k * wb;
      }
  }

  /** What a bag counts for: in the hole, on the board without touching the lawn, or nothing. */
  judge(b: Bag): Lies {
    if (b.waits) return 'air';
    const [x, y, z] = b.middle;
    const end = x < 0 ? -1 : 1;
    const [d, h] = seen(end, x, z);
    if (h < DEEP - 0.028 && d > 0.3 && d < LONG && Math.abs(y) < WIDE / 2 - 0.03) return 'in';
    let on = false;
    for (let i = 0; i < b.p.length; i += 3) {
      if (b.p[i + 2] < lawn(b.p[i + 1]) + GRASS + 0.004) return 'off';
      const [u, v] = seen(end, b.p[i], b.p[i + 2]);
      if (u > -0.02 && u < LONG + 0.02 && v < DEEP + 0.07) on = true;
    }
    return on ? 'on' : 'off';
  }
  /** Lets everything come to rest at once. */
  settle() {
    const until = this.time + LONGEST;
    while (!this.still && this.time < until) this.step();
    for (const b of this.bags) {
      if (!b.waits) {
        b.q.set(b.p);
        b.still = true;
        b.lies = this.judge(b);
      }
    }
  }
  private left = 0;
  /** For the pages: goes on by this much time. Returns true while something moves. */
  tick(dt: number) {
    this.left = Math.min(0.1, this.left + dt);
    while (this.left >= STEP) {
      this.left -= STEP;
      if (!this.still) this.step();
    }
    return !this.still;
  }
}
