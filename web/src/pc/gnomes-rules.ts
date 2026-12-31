// The rules of Off My Lawn, without any picture: gnomes that follow a path through a garden, or look for the shortest way across an open lawn, and what stops
// them. Everything counts in cells and seconds, and the same moves always give the same game. The numbers were tried out with the player in tools/pc-rules.test.mjs.
export const COLS = 21,
  ROWS = 11,
  GATE = [4, 5, 6],
  LIVES = 20,
  WAVES = 50,
  STEP = 1 / 30,
  BETWEEN = 20,
  BACK = 0.75,
  LAST = 2; // GATE: the rows that are open on both sides. BETWEEN: seconds from one wave to the next. BACK: what a sale returns. LAST: the highest level
const MONEY = 50;
const DIAGONAL = Math.SQRT2;

export type Make = 'hose' | 'mud' | 'potato' | 'zapper';
/** One number for each of the three levels. rate: shots in a second. slow: what is left of their speed. air: reaches what flies. most: how many one shot hits. */
interface Maker {
  cost: number[];
  range: number[];
  rate: number[];
  hurt: number[];
  fast: number;
  air: boolean;
  splash?: number[];
  slow?: number[];
  most?: number[];
}
export const MAKES: Record<Make, Maker> = {
  hose: { cost: [5, 10, 25], range: [2.6, 2.9, 3.4], rate: [3, 3.5, 4], hurt: [3, 7, 17], fast: 15, air: true },
  mud: {
    cost: [10, 15, 30],
    range: [2.3, 2.6, 3],
    rate: [0.9, 1.1, 1.4],
    hurt: [2, 5, 14],
    fast: 8,
    air: false,
    splash: [0.8, 0.95, 1.1],
    slow: [0.62, 0.5, 0.4],
  },
  potato: {
    cost: [20, 35, 75],
    range: [3.7, 4.2, 4.9],
    rate: [0.6, 0.65, 0.75],
    hurt: [20, 56, 165],
    fast: 7,
    air: true,
    splash: [0.9, 1, 1.2],
  },
  zapper: {
    cost: [70, 90, 180],
    range: [2.3, 2.5, 2.9],
    rate: [0.7, 0.8, 0.9],
    hurt: [110, 260, 720],
    fast: 0,
    air: true,
    most: [1, 2, 3],
  },
};
const MUDDY = 1.8;

export type Kind = 'gnome' | 'scooter' | 'barrow' | 'copter' | 'boss';
/** tough: how much they take, as a part of what a plain gnome takes. takes: lives, when they get across. */
export const KINDS: Record<
  Kind,
  {
    tough: number;
    speed: number;
    worth: number;
    takes: number;
    /** What is left of water against its metal. */
    dry?: number;
  }
> = {
  gnome: { tough: 1, speed: 1.25, worth: 1, takes: 1 },
  scooter: { tough: 0.7, speed: 2.3, worth: 1, takes: 1 },
  barrow: { tough: 3.4, speed: 0.8, worth: 3, takes: 1, dry: 0.5 },
  copter: { tough: 1.1, speed: 1.35, worth: 2, takes: 1 },
  boss: { tough: 20, speed: 0.6, worth: 25, takes: 5, dry: 0.7 },
};
/** Who comes in a wave: kinds, and how many of each. The pattern repeats every ten waves, and there are more of them each time. */
export function wave(n: number): [Kind, number][] {
  const more = 1 + Math.min(1.6, (n - 1) * 0.04);
  const many = (k: number) => Math.max(1, Math.round(k * more));
  switch (n % 10) {
    case 3:
      return [['scooter', many(9)]];
    case 4:
      return [['gnome', many(12)]];
    case 5:
      return [['barrow', many(4)]];
    case 6:
      return [['copter', many(6)]];
    case 7:
      return [
        ['gnome', many(6)],
        ['scooter', many(6)],
      ];
    case 8:
      return [
        ['barrow', many(3)],
        ['gnome', many(7)],
      ];
    case 9:
      return [
        ['copter', many(5)],
        ['scooter', many(6)],
      ];
    case 0:
      return [
        ['boss', Math.ceil(n / 20)],
        ['gnome', many(6)],
      ];
    default:
      return [['gnome', many(n % 10 === 1 ? 8 : 10)]];
  }
}
/** What a plain gnome of a wave takes. */
export const tough = (n: number) => 8 * 1.145 ** (n - 1) + n * 3;

/** In a garden there are fewer waves, and they get tougher sooner. */
export const SHORT = 30;
const STEEP = 1.2;
type Cell = [i: number, j: number];
/** A garden with a path. ways: the corners of the path, the first one outside, the last one outside as well. Several ways take turns. pond: cells where nothing
 *  can stand. tough: against the open lawn, where the way is much longer. worth: how much more points are. */
export interface Garden {
  id: string;
  name: string;
  told: string;
  ways: Cell[][];
  pond?: [i: number, j: number, wide: number, deep: number];
  tough: number;
  worth: number;
}
export const GARDENS: Garden[] = [
  {
    id: 'path',
    name: 'Garden Path',
    told: 'Three long rows',
    ways: [
      [
        [-1, 2],
        [17, 2],
        [17, 5],
        [3, 5],
        [3, 8],
        [21, 8],
      ],
    ],
    tough: 1.1,
    worth: 1,
  },
  {
    id: 'pond',
    name: 'Round the Pond',
    told: 'They pass twice',
    ways: [
      [
        [-1, 8],
        [14, 8],
        [14, 2],
        [6, 2],
        [6, 10],
        [18, 10],
        [18, 5],
        [21, 5],
      ],
    ],
    pond: [8, 4, 5, 3],
    tough: 1,
    worth: 1.1,
  },
  {
    id: 'gates',
    name: 'Two Gates',
    told: 'From both corners',
    ways: [
      [
        [-1, 1],
        [5, 1],
        [5, 5],
        [9, 5],
        [9, 1],
        [13, 1],
        [13, 9],
        [17, 9],
        [17, 5],
        [21, 5],
      ],
      [
        [-1, 9],
        [5, 9],
        [5, 5],
        [9, 5],
        [9, 1],
        [13, 1],
        [13, 9],
        [17, 9],
        [17, 5],
        [21, 5],
      ],
    ],
    tough: 0.85,
    worth: 1.25,
  },
];
/** Every cell from one corner to the next. */
export const pave = (corners: Cell[]) => {
  const out: Cell[] = [corners[0]];
  for (const [i, j] of corners.slice(1))
    for (let [a, b] = out.at(-1)!; a !== i || b !== j; ) {
      a += Math.sign(i - a);
      b += Math.sign(j - b);
      out.push([a, b]);
    }
  return out;
};

export interface Gnome {
  id: number;
  kind: Kind;
  wave: number;
  x: number;
  y: number;
  /** The cell it goes to. */
  tx: number;
  ty: number;
  hp: number;
  full: number;
  slow: number;
  muddy: number;
  left: boolean;
  hit: number;
  /** In a garden: which way, and how many cells of it are behind them. */
  way: number;
  k: number;
}
export interface Tower {
  make: Make;
  i: number;
  j: number;
  level: number;
  paid: number;
  wait: number;
  /** Where it points. */
  turn: number;
  fired: number;
}
interface Shot {
  make: Make;
  level: number;
  x: number;
  y: number;
  to: Gnome | null;
  tx: number;
  ty: number;
}
/** What happened, for the ears and eyes. */
export type News = {
  what: 'shot' | 'splash' | 'gone' | 'across' | 'zap' | 'wave' | 'won' | 'lost';
  x: number;
  y: number;
  make?: Make;
  kind?: Kind;
  worth?: number;
  far?: number;
  way?: [number, number][];
};

const cell = (i: number, j: number) => j * COLS + i;
const inside = (i: number, j: number) => i >= 0 && j >= 0 && i < COLS && j < ROWS;
export const gate = (i: number, j: number) => (i === 0 || i === COLS - 1) && GATE.includes(j);

export class Defense {
  money = MONEY;
  lives = LIVES;
  score = 0;
  n = 0;
  /** Seconds until the next wave. */
  next = BETWEEN;
  begun = false;
  lost = false;
  won = false;
  gnomes: Gnome[] = [];
  towers: Tower[] = [];
  shots: Shot[] = [];
  news: News[] = [];
  readonly at: (Tower | null)[] = Array(COLS * ROWS).fill(null);
  /** How far it is to the other side from every cell. */
  far = this.measure(-1);
  private queue: { kind: Kind; wait: number; wave: number }[] = [];
  private ids = 0;
  /** null: the open lawn. */
  readonly garden: Garden | null;
  readonly ways: Cell[][];
  private paved = new Set<number>();
  constructor(garden: Garden | null = null) {
    this.garden = garden;
    this.ways = (garden?.ways ?? []).map(pave);
    for (const [i, j] of this.ways.flat()) if (inside(i, j)) this.paved.add(cell(i, j));
  }
  /** After how many waves it is won. */
  get all() {
    return this.garden ? SHORT : WAVES;
  }
  path(i: number, j: number) {
    return this.paved.has(cell(i, j));
  }
  wet(i: number, j: number) {
    const p = this.garden?.pond;
    return !!p && i >= p[0] && j >= p[1] && i < p[0] + p[2] && j < p[1] + p[3];
  }

  // ------------------------------------------------ the way across

  /** block: a cell to look at as if something stood there. */
  private measure(block: number) {
    const far = new Float64Array(COLS * ROWS).fill(Infinity);
    const todo: number[] = [];
    for (const j of GATE) {
      const q = cell(COLS - 1, j);
      far[q] = 0;
      todo.push(q);
    }
    for (let k = 0; k < todo.length; k++) {
      const q = todo[k];
      const i = q % COLS;
      const j = Math.floor(q / COLS);
      for (const [a, b, d] of this.around(i, j, block)) {
        const p = cell(a, b);
        if (far[q] + d < far[p] - 1e-9) {
          far[p] = far[q] + d;
          todo.push(p);
        }
      }
    }
    return far;
  }
  /** The cells next to one, and how far they are. Nobody squeezes through between two towers that touch at a corner. */
  private around(i: number, j: number, block = -1) {
    const open = (a: number, b: number) => inside(a, b) && !this.at[cell(a, b)] && cell(a, b) !== block;
    const out: [number, number, number][] = [];
    for (let b = -1; b <= 1; b++)
      for (let a = -1; a <= 1; a++)
        if ((a || b) && open(i + a, j + b) && (!a || !b || (open(i + a, j) && open(i, j + b))))
          out.push([i + a, j + b, a && b ? DIAGONAL : 1]);
    return out;
  }
  private static here(g: Gnome): [number, number] {
    return [Math.min(COLS - 1, Math.max(0, Math.round(g.x))), Math.round(g.y)];
  }
  /** Why nothing can be built here. Empty if it can. */
  no(i: number, j: number): '' | 'taken' | 'gate' | 'gnome' | 'way' | 'path' | 'wet' {
    if (!inside(i, j) || this.at[cell(i, j)]) return 'taken';
    if (this.garden) return this.path(i, j) ? 'path' : this.wet(i, j) ? 'wet' : '';
    if (gate(i, j)) return 'gate';
    const walk = this.gnomes.filter(g => g.kind !== 'copter');
    if (walk.some(g => Math.abs(g.x - i) < 0.75 && Math.abs(g.y - j) < 0.75)) return 'gnome';
    const far = this.measure(cell(i, j));
    return GATE.some(r => far[cell(0, r)] === Infinity) || walk.some(g => far[cell(...Defense.here(g))] === Infinity)
      ? 'way'
      : '';
  }
  private changed() {
    if (this.garden) return;
    // Whoever was on the way to a cell that is taken now turns around
    this.far = this.measure(-1);
    for (const g of this.gnomes) {
      if (g.kind === 'copter' || g.tx < 0 || g.tx >= COLS || g.x < 0) continue;
      const [i, j] = Defense.here(g);
      if ((g.tx !== i || g.ty !== j) && !this.around(i, j).some(([a, b]) => a === g.tx && b === g.ty)) {
        g.tx = i;
        g.ty = j;
      }
    }
  }

  /** The shortest way across, cell by cell, as it is now. */
  route() {
    if (this.garden) return this.ways[0];
    let at: [number, number] = [0, GATE[1]];
    const out = [at];
    for (let k = 0; k < COLS * ROWS && this.far[cell(...at)] > 0; k++) {
      let best = Infinity;
      let to = at;
      for (const [a, b, d] of this.around(...at)) {
        const f = this.far[cell(a, b)] + d;
        if (f < best - 1e-9) {
          best = f;
          to = [a, b];
        }
      }
      at = to;
      out.push(at);
    }
    return out;
  }

  // ------------------------------------------------ what the visitor does

  build(make: Make, i: number, j: number) {
    const cost = MAKES[make].cost[0];
    if (this.lost || this.money < cost || this.no(i, j)) return null;
    const t: Tower = { make, i, j, level: 0, paid: cost, wait: 0, turn: Math.PI, fired: 9 };
    this.money -= cost;
    this.towers.push(t);
    this.at[cell(i, j)] = t;
    this.begun = true;
    this.changed();
    return t;
  }
  /** What the next level costs, or 0 if there is none. */
  price(t: Tower) {
    return t.level < LAST ? MAKES[t.make].cost[t.level + 1] : 0;
  }
  better(t: Tower) {
    const cost = this.price(t);
    if (this.lost || !cost || this.money < cost) return false;
    this.money -= cost;
    t.paid += cost;
    t.level++;
    return true;
  }
  /** Before the first wave everything can be undone. */
  refund(t: Tower) {
    return Math.floor(t.paid * (this.n ? BACK : 1));
  }
  sell(t: Tower) {
    if (this.lost || this.at[cell(t.i, t.j)] !== t) return false;
    this.money += this.refund(t);
    this.at[cell(t.i, t.j)] = null;
    this.towers.splice(this.towers.indexOf(t), 1);
    this.changed();
    return true;
  }
  /** Lets the next wave in now. The time it saves is worth something. */
  call() {
    if (this.lost || this.queue.length) return false;
    const early = this.n ? Math.floor(Math.max(0, this.next) / 4) : 0;
    this.money += early;
    this.score += early * 10;
    this.begun = true;
    this.come();
    return true;
  }
  /** Whether a wave is still walking in. */
  get coming() {
    return this.queue.length > 0;
  }

  // ------------------------------------------------ time

  private come() {
    const n = ++this.n;
    this.next = BETWEEN;
    const all = wave(n)
      .flatMap(([kind, many]) =>
        Array.from({ length: many }, (_, i) => ({
          kind,
          at: i * (kind === 'barrow' ? 1.9 : kind === 'boss' ? 5 : kind === 'scooter' ? 0.55 : 0.8),
        })),
      )
      .sort((a, b) => a.at - b.at);
    const last = all.at(-1)!.at;
    const tight = Math.min(1, (BETWEEN - 7) / last);
    let was = 0;
    for (const { kind, at } of all) {
      this.queue.push({ kind, wait: at * tight - was, wave: n });
      was = at * tight;
    }
    this.news.push({ what: 'wave', x: 0, y: 0 });
  }
  private enter(kind: Kind, n: number) {
    const id = ++this.ids;
    const row = kind === 'boss' ? GATE[1] : GATE[(id * 7) % 3];
    const hp = tough(this.garden ? 1 + (n - 1) * STEEP : n) * KINDS[kind].tough * (this.garden?.tough ?? 1);
    const way = id % Math.max(1, this.ways.length);
    const road = this.ways[way];
    const flies = kind === 'copter';
    const [tx, ty] = road ? road[flies ? road.length - 1 : 1] : [flies ? COLS : 0, row];
    this.gnomes.push({
      id,
      kind,
      wave: n,
      x: road ? road[0][0] : -1,
      y: road ? road[0][1] : row,
      tx,
      ty,
      way,
      k: flies && road ? road.length - 1 : 1,
      hp,
      full: hp,
      slow: 1,
      muddy: 0,
      left: false,
      hit: 9,
    });
  }
  /** How far a gnome still has to go. */
  private ahead(g: Gnome) {
    if (this.garden) return this.ways[g.way].length - g.k + Math.hypot(g.tx - g.x, g.ty - g.y);
    return g.kind === 'copter'
      ? COLS - g.x
      : g.tx >= COLS
        ? COLS - g.x - 1
        : (this.far[cell(Math.max(0, g.tx), g.ty)] ?? 0) + Math.hypot(g.tx - g.x, g.ty - g.y);
  }
  private walk(g: Gnome) {
    g.hit += STEP;
    if (g.muddy > 0 && (g.muddy -= STEP) <= 0) g.slow = 1;
    let go = KINDS[g.kind].speed * g.slow * STEP;
    while (go > 0) {
      const dx = g.tx - g.x;
      const dy = g.ty - g.y;
      const d = Math.hypot(dx, dy);
      if (Math.abs(dx) > 0.01) g.left = dx < 0;
      if (d > go) {
        g.x += (dx / d) * go;
        g.y += (dy / d) * go;
        return;
      }
      g.x = g.tx;
      g.y = g.ty;
      go -= d;
      if (this.garden) {
        const next = this.ways[g.way][++g.k];
        if (!next) {
          this.across(g);
          return;
        }
        [g.tx, g.ty] = next;
        continue;
      }
      if (g.x >= COLS) {
        this.across(g);
        return;
      }
      if (g.x === COLS - 1 && GATE.includes(g.y)) {
        g.tx = COLS;
        continue;
      }
      let best = Infinity;
      let to: [number, number] = [g.x, g.y];
      for (const [a, b, d] of this.around(g.x, g.y)) {
        const f = this.far[cell(a, b)] + d + ((g.id + a * 3 + b) & 3) * 1e-6;
        if (f < best) {
          best = f;
          to = [a, b];
        }
      }
      if (best === Infinity) return;
      [g.tx, g.ty] = to;
    }
  }
  private across(g: Gnome) {
    g.hp = 0;
    this.lives = Math.max(0, this.lives - KINDS[g.kind].takes);
    this.news.push({ what: 'across', x: Math.min(COLS - 1, g.x), y: g.y, kind: g.kind });
    if (!this.lives && !this.lost) {
      this.lost = true;
      this.news.push({ what: 'lost', x: g.x, y: g.y });
    }
  }
  private hurt(g: Gnome, much: number) {
    if (g.hp <= 0) return;
    g.hp -= much;
    g.hit = 0;
    if (g.hp > 0) return;
    const { worth } = KINDS[g.kind];
    const pays = worth + Math.floor((worth * g.wave) / 10);
    this.money += pays;
    this.score += Math.round(worth * (10 + g.wave) * (this.garden?.worth ?? 1));
    this.news.push({ what: 'gone', x: g.x, y: g.y, kind: g.kind, worth: pays });
  }
  private aim(t: Tower) {
    const m = MAKES[t.make];
    const r = m.range[t.level];
    let best: Gnome | null = null;
    let least = Infinity;
    for (const g of this.gnomes) {
      if (g.hp <= 0 || g.x < -0.4 || (!m.air && g.kind === 'copter') || Math.hypot(g.x - t.i, g.y - t.j) > r) continue;
      const f = this.ahead(g) + (m.slow && g.muddy > 0.4 && g.slow <= m.slow[t.level] ? 1000 : 0);
      if (f < least) {
        least = f;
        best = g;
      }
    }
    return best;
  }
  private fire(t: Tower) {
    t.fired += STEP;
    t.wait -= STEP;
    const g = this.aim(t);
    if (!g) return;
    t.turn = Math.atan2(g.y - t.j, g.x - t.i);
    if (t.wait > 0) return;
    const m = MAKES[t.make];
    t.wait = 1 / m.rate[t.level];
    t.fired = 0;
    if (!m.most) {
      this.shots.push({
        make: t.make,
        level: t.level,
        x: t.i + Math.cos(t.turn) * 0.4,
        y: t.j + Math.sin(t.turn) * 0.4,
        to: g,
        tx: g.x,
        ty: g.y,
      });
      this.news.push({ what: 'shot', make: t.make, x: t.i, y: t.j });
      return;
    }
    // The spark jumps on to whoever is close to the last one
    const way: [number, number][] = [[t.i, t.j]];
    const hit = [g];
    while (hit.length < m.most[t.level]) {
      const last = hit.at(-1)!;
      const near = this.gnomes
        .filter(o => o.hp > 0 && !hit.includes(o) && Math.hypot(o.x - last.x, o.y - last.y) < 1.8)
        .sort((a, b) => Math.hypot(a.x - last.x, a.y - last.y) - Math.hypot(b.x - last.x, b.y - last.y))[0];
      if (!near) break;
      hit.push(near);
    }
    for (const [i, o] of hit.entries()) {
      way.push([o.x, o.y]);
      this.hurt(o, m.hurt[t.level] * 0.7 ** i);
    }
    this.news.push({ what: 'zap', make: t.make, x: t.i, y: t.j, way });
  }
  /** Moves a shot. Returns whether it is still on its way. */
  private fly(s: Shot) {
    const m = MAKES[s.make];
    const l = s.level;
    if (s.to) {
      if (s.to.hp > 0) {
        s.tx = s.to.x;
        s.ty = s.to.y;
      } else s.to = null;
    }
    const dx = s.tx - s.x;
    const dy = s.ty - s.y;
    const d = Math.hypot(dx, dy);
    const go = m.fast * STEP;
    if (d > go) {
      s.x += (dx / d) * go;
      s.y += (dy / d) * go;
      return true;
    }
    const r = m.splash?.[l];
    if (!r) {
      if (s.to) this.hurt(s.to, m.hurt[l] * (KINDS[s.to.kind].dry ?? 1));
      return false;
    }
    for (const g of this.gnomes) {
      if (g.hp <= 0 || (!m.air && g.kind === 'copter')) continue;
      const far = Math.hypot(g.x - s.tx, g.y - s.ty);
      if (far > r) continue;
      if (m.slow) {
        g.slow = Math.min(g.slow, m.slow[l]);
        g.muddy = MUDDY;
      }
      this.hurt(g, m.hurt[l] * (far < 0.35 ? 1 : 0.6));
    }
    this.news.push({ what: 'splash', make: s.make, x: s.tx, y: s.ty, far: r });
    return false;
  }
  step() {
    if (this.lost || !this.begun) return;
    this.next -= STEP;
    if (this.queue.length) {
      this.queue[0].wait -= STEP;
      while (this.queue.length && this.queue[0].wait <= 0) {
        const q = this.queue.shift()!;
        if (this.queue.length) this.queue[0].wait += q.wait;
        this.enter(q.kind, q.wave);
      }
    } else if (this.next <= 0 && !(this.n >= this.all && !this.won)) this.come();
    for (const g of this.gnomes)
      if (g.hp > 0) {
        this.walk(g);
        if (this.lost) return;
      }
    for (const t of this.towers) this.fire(t);
    this.shots = this.shots.filter(s => this.fly(s));
    this.gnomes = this.gnomes.filter(g => g.hp > 0);
    if (this.n >= this.all && !this.won && !this.queue.length && !this.gnomes.length) {
      this.won = true;
      this.score += this.lives * 250;
      this.next = BETWEEN;
      this.news.push({ what: 'won', x: 0, y: 0 });
    }
  }
}
