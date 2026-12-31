// The rules of Epoch 95, without a picture: a flight over a table that is 2 * hw wide and 16 long. The far end is +y, and the ship flies toward it.
// The idea comes from a friend's game, EPOCH: guns that fire by themselves, formations that hold and then dive, weapons with a favorite enemy, and
// guardians that show where they will shoot. All numbers, levels, and ways here are our own.

export type Weapon = 'pulse' | 'lance' | 'scatter';
export type Kind = 'dart' | 'weaver' | 'gunner' | 'rock';
export type Boss = 'warden' | 'twins' | 'carrier' | 'lattice' | 'koschei';
export type Gift = Weapon | 'power' | 'hull' | 'rapid' | 'wing';
type Shape = 'chevron' | 'arc' | 'pincer' | 'column' | 'line';
export interface Foe {
  id: number;
  kind: Kind | Boss;
  boss: boolean;
  x: number;
  y: number;
  vx: number;
  vy: number;
  fromX: number;
  fromY: number;
  toX: number;
  toY: number;
  age: number;
  enter: number;
  hold: number;
  diving: boolean;
  shoots: number;
  hits: number;
  full: number;
  r: number;
  hurt: number;
  side: number;
  gift: Gift | null;
  plan: Plan | null;
  planned: number;
  next: number;
  turn: number;
}
export interface Shot {
  x: number;
  y: number;
  vx: number;
  vy: number;
  bad: boolean;
  look: 'pulse' | 'lance' | 'scatter' | 'wing' | 'ball' | 'mine';
  r: number;
  harm: number;
  through: number;
  wait: number;
  left: number;
  spin: number;
  spinFor: number;
  burst: number;
  hit: number[];
}
/** What a guardian is about to fire. It is shown on the table for `warn` seconds. */
export interface Plan {
  shots: Shot[];
  warn: number;
  rest: number;
}
export interface Drop {
  x: number;
  y: number;
  age: number;
  gift: Gift;
}
export interface News {
  what: 'fire' | 'hit' | 'boom' | 'bigboom' | 'hurt' | 'lost' | 'gift' | 'foefire' | 'warning' | 'wave' | 'clear';
  x: number;
  y: number;
  gift?: Gift;
  kind?: Foe['kind'];
}

export const HL = 8,
  HULL = 3,
  POWER = 8,
  SHIP = 0.45,
  REACH = { low: -7.4, high: 5.5 };
export const FAVORITE: Record<Foe['kind'], Weapon> = {
  dart: 'scatter',
  weaver: 'pulse',
  gunner: 'lance',
  rock: 'lance',
  warden: 'lance',
  twins: 'pulse',
  carrier: 'scatter',
  lattice: 'lance',
  koschei: 'pulse',
};
export const LEVELS: { name: string; boss: Boss; waves: [Kind, Shape, number][] }[] = [
  {
    name: 'Outer orbit',
    boss: 'warden',
    waves: [
      ['dart', 'chevron', 7],
      ['weaver', 'pincer', 6],
      ['rock', 'line', 7],
      ['gunner', 'line', 4],
    ],
  },
  {
    name: 'Relay',
    boss: 'twins',
    waves: [
      ['weaver', 'arc', 8],
      ['gunner', 'pincer', 4],
      ['rock', 'line', 8],
      ['dart', 'column', 10],
    ],
  },
  {
    name: 'Scrapyard',
    boss: 'carrier',
    waves: [
      ['dart', 'pincer', 10],
      ['rock', 'line', 9],
      ['gunner', 'arc', 5],
      ['weaver', 'chevron', 9],
    ],
  },
  {
    name: 'The cloud',
    boss: 'lattice',
    waves: [
      ['gunner', 'chevron', 5],
      ['weaver', 'column', 10],
      ['rock', 'line', 10],
      ['dart', 'arc', 11],
    ],
  },
  {
    name: 'The array',
    boss: 'koschei',
    waves: [
      ['dart', 'chevron', 11],
      ['gunner', 'arc', 6],
      ['rock', 'line', 11],
      ['weaver', 'pincer', 10],
    ],
  },
];
const WORTH: Record<Foe['kind'], number> = {
  dart: 100,
  weaver: 140,
  gunner: 180,
  rock: 75,
  warden: 3000,
  twins: 2000,
  carrier: 4000,
  lattice: 4000,
  koschei: 6000,
};
const TOUGH: Record<Foe['kind'], number> = {
  dart: 3,
  weaver: 3,
  gunner: 6,
  rock: 4,
  warden: 130,
  twins: 90,
  carrier: 210,
  lattice: 250,
  koschei: 330,
};
const SIZE: Record<Foe['kind'], number> = {
  dart: 0.75,
  weaver: 0.8,
  gunner: 0.95,
  rock: 0.85,
  warden: 2,
  twins: 1.5,
  carrier: 2.5,
  lattice: 1.9,
  koschei: 2.6,
};
const EVERY: Record<Weapon, number> = { pulse: 0.2, lance: 0.32, scatter: 0.25 };
const HARM: Record<Weapon, number> = { pulse: 1, lance: 1.5, scatter: 1.1 };
/** What the waves of a level bring besides power, in turns. */
const EXTRA: Gift[] = ['scatter', 'rapid', 'lance', 'hull', 'pulse', 'rapid'];
const cut = (v: number, low: number, high: number) => Math.min(high, Math.max(low, v));

export class Flight {
  x = 0;
  y = -5;
  vx = 0;
  vy = 0;
  hull = HULL;
  safe = 0;
  weapon: Weapon = 'pulse';
  power = 0;
  wings = 0;
  rapid = 0;
  score = 0;
  time = 0;
  /** Counts on after the last level, and everything gets tougher. */
  level = 1;
  wave = 0;
  state: 'fly' | 'clear' | 'lost' = 'fly';
  since = 0;
  foes: Foe[] = [];
  shots: Shot[] = [];
  drops: Drop[] = [];
  news: News[] = [];
  mates: { x: number; y: number }[] = [];
  private ids = 1;
  private hot = 0.5;
  private calm = 1.2;
  private extras = 0;
  private called = false;
  readonly hw: number;
  private dice: () => number;

  constructor(hw: number, dice: () => number) {
    this.hw = hw;
    this.dice = dice;
  }
  get plan() {
    return LEVELS[(this.level - 1) % LEVELS.length];
  }
  get waves() {
    return this.plan.waves.length + 1;
  }
  get bosses() {
    return this.foes.filter(f => f.boss);
  }
  private tell(what: News['what'], x = this.x, y = this.y, more: Partial<News> = {}) {
    this.news.push({ what, x, y, ...more });
  }

  /** x, y: where the visitor steers, from -1 to 1. */
  step(dt: number, x: number, y: number) {
    this.time += dt;
    this.since += dt;
    if (this.state !== 'lost') {
      this.fly(dt, x, y);
      if (this.state === 'fly') this.call(dt);
    }
    this.move(dt);
    this.strike(dt);
    this.collect(dt);
    if (this.state === 'clear' && this.since > 3.4) {
      this.level++;
      this.wave = 0;
      this.called = false;
      this.calm = 0.8;
      this.go('fly');
      this.hull = Math.min(HULL, this.hull + 1);
    }
  }
  private go(state: Flight['state']) {
    this.state = state;
    this.since = 0;
  }

  // ------------------------------------------------ the ship

  private fly(dt: number, x: number, y: number) {
    const k = 1 - Math.exp(-dt * 14);
    this.vx += (x * 9.5 - this.vx) * k;
    this.vy += (y * 8 - this.vy) * k;
    this.x = cut(this.x + this.vx * dt, -this.hw, this.hw);
    this.y = cut(this.y + this.vy * dt, REACH.low, REACH.high);
    this.safe -= dt;
    this.rapid -= dt;
    while (this.mates.length < this.wings) this.mates.push({ x: this.x, y: this.y });
    this.mates.forEach((m, i) => {
      const q = 1 - Math.exp(-dt * 7);
      m.x += (this.x + (i ? -2 : 2) - m.x) * q;
      m.y += (this.y - 0.8 - m.y) * q;
    });
    if ((this.hot -= dt) > 0 || this.state !== 'fly') return;
    this.hot = EVERY[this.weapon] * (this.rapid > 0 ? 0.55 : 1);
    const n = Math.min(5, this.power + 1);
    const harm = HARM[this.weapon] * (1 + Math.max(0, this.power - 4) * 0.25);
    const fan = this.weapon === 'scatter' ? 0.17 : 0.03;
    const gap = this.weapon === 'scatter' ? 0.15 : 0.42;
    const v = this.weapon === 'lance' ? 21 : 17;
    for (let i = 0; i < n; i++) {
      const s = i - (n - 1) / 2;
      this.shoot({
        x: this.x + s * gap,
        y: this.y + 1.2 - Math.abs(s) * 0.25,
        vx: Math.sin(s * fan) * v,
        vy: Math.cos(s * fan) * v,
        look: this.weapon,
        harm,
        through: this.weapon === 'lance' ? 3 : 1,
      });
    }
    for (const m of this.mates) this.shoot({ x: m.x, y: m.y + 0.6, vy: v, look: 'wing', harm: 0.6 });
    this.tell('fire');
  }
  private shot(s: Partial<Shot>): Shot {
    return {
      x: 0,
      y: 0,
      vx: 0,
      vy: 0,
      bad: false,
      look: 'pulse',
      r: 0.22,
      harm: 1,
      through: 1,
      wait: 0,
      left: 7,
      spin: 0,
      spinFor: 0,
      burst: 0,
      hit: [],
      ...s,
    };
  }
  private shoot(s: Partial<Shot>) {
    if (this.shots.length < 260) this.shots.push(this.shot(s));
  }
  /** Something dangerous. */
  private ball(x: number, y: number, a: number, v: number, more: Partial<Shot> = {}) {
    return this.shot({
      x,
      y,
      vx: Math.cos(a) * v,
      vy: Math.sin(a) * v,
      bad: true,
      look: 'ball',
      r: 0.26,
      left: 9,
      ...more,
    });
  }
  private hurt() {
    if (this.safe > 0 || this.state !== 'fly') return;
    this.hull--;
    this.safe = 1.5;
    if (this.hull > 0) {
      this.tell('hurt');
      this.power = Math.max(0, this.power - 1);
      return;
    }
    this.tell('lost');
    this.go('lost');
  }

  // ------------------------------------------------ who comes

  private call(dt: number) {
    if (this.foes.length) return;
    if (this.called) {
      if (this.shots.some(s => s.bad)) return;
      this.score += 500 + this.hull * 100;
      this.tell('clear');
      this.go('clear');
      return;
    }
    if ((this.calm -= dt) > 0) return;
    this.calm = 1;
    const { waves, boss } = this.plan;
    if (this.wave < waves.length) {
      this.send(...waves[this.wave++]);
      this.tell('wave');
      return;
    }
    this.wave++;
    this.called = true;
    this.tell('warning');
    const two = boss === 'twins';
    for (const side of two ? [-1, 1] : [1])
      this.foes.push(
        this.foe(boss, {
          boss: true,
          fromX: side * (two ? this.hw * 0.45 : 0),
          fromY: HL + 9,
          toX: side * (two ? this.hw * 0.45 : 0),
          toY: HL - 3,
          enter: 2.4,
          side,
          next: 3.4 + (side < 0 ? 1.6 : 0),
        }),
      );
  }
  private foe(kind: Foe['kind'], more: Partial<Foe>): Foe {
    const full = TOUGH[kind] * (1 + (this.level - 1) * (more.boss ? 0.3 : 0.45));
    const f = {
      id: this.ids++,
      kind,
      boss: false,
      x: 0,
      y: 0,
      vx: 0,
      vy: 0,
      fromX: 0,
      fromY: 0,
      toX: 0,
      toY: 0,
      age: 0,
      enter: 1.5,
      hold: 2,
      diving: false,
      shoots: Infinity,
      hits: full,
      full,
      r: SIZE[kind],
      hurt: 0,
      side: 1,
      gift: null,
      plan: null,
      planned: 0,
      next: 0,
      turn: 0,
      ...more,
    };
    f.x = f.fromX;
    f.y = f.fromY;
    return f;
  }
  private send(kind: Kind, shape: Shape, n: number, bay = false) {
    const { hw, level } = this;
    const wide = Math.min(hw * 0.8, 9.5);
    const list: Foe[] = [];
    for (let i = 0; i < n; i++) {
      const s = n > 1 ? (i - (n - 1) / 2) / ((n - 1) / 2) : 0;
      const side = i % 2 ? 1 : -1;
      const half = i >> 1;
      if (kind === 'rock') {
        list.push(this.rock(this.foe(kind, { side, age: -i * 0.65 })));
        continue;
      }
      const [x, y] =
        shape === 'chevron'
          ? [s * wide, 2.8 + Math.abs(s) * 3]
          : shape === 'arc'
            ? [
                Math.cos(Math.PI * (0.06 + (0.88 * i) / Math.max(1, n - 1))) * wide,
                5.8 - Math.sin((Math.PI * i) / Math.max(1, n - 1)) * 2.8,
              ]
            : shape === 'pincer'
              ? [side * wide * (1 - half * 0.18), 6 - half * 1.1]
              : shape === 'column'
                ? [side * wide * (half % 2 ? 0.62 : 0.3), 6.2 - half * 1.15]
                : [s * wide, 5.4 - (i % 2) * 1.5];
      const wings = shape === 'pincer' || shape === 'arc';
      list.push(
        this.foe(kind, {
          side,
          fromX: wings ? side * (hw + 5) : x - side * 3,
          fromY: wings ? 6.5 - (i % 4) : HL + 4 + i * 0.5,
          toX: x,
          toY: y,
          age: -i * 0.07,
          hold: kind === 'gunner' ? Infinity : 1.8 + i * 0.26,
          shoots:
            kind === 'gunner' ? 2.4 + i * 0.35 : level > 1 && i % (level > 3 ? 2 : 3) === 0 ? 2.2 + i * 0.2 : Infinity,
        }),
      );
    }
    if (!bay) {
      list[n >> 1].gift = 'power';
      if (kind === 'rock') list[n - 2].gift = this.wings < 2 ? 'wing' : 'hull';
      else if (this.wave > 1 || level > 1) list[0].gift = EXTRA[this.extras++ % EXTRA.length];
    }
    this.foes.push(...list);
  }
  /** Rocks cross the table at a slant. */
  private rock(f: Foe) {
    const { hw, dice } = this;
    const side = dice() < 0.5 ? -1 : 1;
    const x = side * hw * (0.2 + dice() * 0.8);
    const to = -side * hw * dice() * 0.8;
    const v = 4 + Math.min(5, this.level * 0.8) + dice();
    const long = Math.hypot(to - x, 22);
    f.x = f.fromX = x;
    f.y = f.fromY = HL + 3.5;
    f.vx = ((to - x) / long) * v;
    f.vy = (-22 / long) * v;
    return f;
  }

  private move(dt: number) {
    const { hw, level } = this;
    for (const f of [...this.foes]) {
      f.age += dt;
      f.hurt -= dt;
      if (f.age < 0) continue;
      const ox = f.x;
      const oy = f.y;
      if (f.kind === 'rock') {
        f.x += f.vx * dt;
        f.y += f.vy * dt;
        if (f.y < -HL - 4) {
          this.rock(f);
          f.age = -0.8;
        }
        continue;
      }
      if (f.age < f.enter) {
        const k = 1 - (1 - f.age / f.enter) ** 3;
        f.x = f.fromX + (f.toX - f.fromX) * k;
        f.y = f.fromY + (f.toY - f.fromY) * k;
      } else if (f.boss) this.guard(f, dt);
      else {
        const t = f.age - f.enter;
        const out = t - f.hold;
        if (out < 0) {
          const k = Math.min(1, t);
          f.x = cut(
            f.toX + Math.sin(t * (f.kind === 'gunner' ? 0.7 : 1.3) + f.id) * (f.kind === 'gunner' ? 1.8 : 0.3) * k,
            -hw,
            hw,
          );
          f.y = f.toY + Math.sin(t * 1.6 + f.id * 0.7) * 0.25 * k;
        } else {
          if (!f.diving) {
            f.diving = true;
            f.toX = f.x;
          }
          const v =
            (f.kind === 'weaver' ? 3.6 : 4.8) * Math.min(1, 0.35 + out * 1.3) * (1 + Math.min(0.8, level * 0.12));
          f.y -= v * dt;
          if (f.kind === 'weaver')
            f.x =
              cut(f.toX, -hw + 1.8, hw - 1.8) +
              Math.sin(out * 2.5 + (f.side > 0 ? 0 : Math.PI)) * 2.4 * Math.min(1, out) +
              (f.toX - cut(f.toX, -hw + 1.8, hw - 1.8)) * Math.exp(-out * 2);
        }
        if (f.age > f.shoots && f.y > -2) {
          f.shoots = f.age + Math.max(1, 2.7 - level * 0.28);
          const a = Math.atan2(this.y - f.y, this.x - f.x);
          const n = f.kind === 'gunner' ? (level > 3 ? 5 : level > 1 ? 3 : 1) : 1;
          for (let i = 0; i < n; i++)
            this.shots.push(this.ball(f.x, f.y - 0.8, a + (i - (n - 1) / 2) * 0.22, this.pace));
          this.tell('foefire', f.x, f.y);
        }
        // Whoever got past comes back over the far end, near where the ship is
        if (f.y < -HL - 2.5)
          Object.assign(f, {
            diving: false,
            age: -0.5,
            enter: 1.3,
            hold: 0.7,
            shoots: Infinity,
            toX: cut(this.x + f.side * (1 + this.dice() * hw * 0.4), -hw + 1, hw - 1),
            toY: 4 + this.dice() * 2,
            fromX: this.x,
            fromY: HL + 4,
            x: this.x,
            y: HL + 4,
          });
      }
      if (f.age > 0 && dt) {
        f.vx = (f.x - ox) / dt;
        f.vy = (f.y - oy) / dt;
      }
    }
  }
  /** How fast shots of the others are. */
  private get pace() {
    return Math.min(8.5, 4 + this.level * 0.6);
  }

  // ------------------------------------------------ guardians

  /** 1 to 3: a guardian gets angrier the less is left of it. */
  phase(f: Foe) {
    return f.hits > f.full * 0.58 ? 1 : f.hits > f.full * 0.28 ? 2 : 3;
  }
  private guard(f: Foe, dt: number) {
    f.turn += dt * (f.plan ? 0 : 1);
    const reach = f.kind === 'twins' ? this.hw * 0.25 : this.hw * 0.4;
    const t = f.turn;
    f.x = f.toX + Math.sin(t * 0.7) * reach * f.side;
    f.y = f.toY + Math.sin(t * 0.9) * 0.4;
    if (!f.plan) {
      if (f.age >= f.next) {
        f.plan = this.attack(f);
        f.planned = 0;
        f.side = f.kind === 'twins' ? f.side : 1;
        this.tell('warning', f.x, f.y);
      }
      return;
    }
    f.planned += dt;
    if (f.planned < f.plan.warn) return;
    this.shots.push(...f.plan.shots);
    this.tell('foefire', f.x, f.y);
    f.next = f.age + f.plan.rest;
    f.plan = null;
    f.hold++;
  }
  /** What a guardian does next. Each has two attacks, in turns. Every one leaves a way out. */
  attack(f: Foe): Plan {
    const { hw } = this;
    const p = this.phase(f);
    const odd = f.hold % 2 === 1;
    const v = this.pace;
    const shots: Shot[] = [];
    const down = -Math.PI / 2;
    const y = f.y - f.r * 0.7;
    const aim = Math.atan2(this.y - y, this.x - f.x);
    const plan = (warn: number, rest: number): Plan => ({ shots, warn, rest: rest - p * 0.25 });
    const wall = (gap: number, wide: number, step: number, wait = 0) => {
      for (let x = -hw; x <= hw + 0.01; x += step)
        if (Math.abs(x - gap) > wide / 2) shots.push(this.ball(x, HL - 2, down, v, { wait }));
    };
    const hole = () => cut(this.x + (this.dice() - 0.5) * hw * 1.1, -hw * 0.75, hw * 0.75);
    if (f.kind === 'warden') {
      if (!odd) {
        wall(hole(), 5, 1.4);
        return plan(1.4, 2.8);
      }
      const n = 3 + p * 2;
      for (let k = 0; k < 2; k++)
        for (let i = 0; i < n; i++)
          shots.push(this.ball(f.x, y, aim + (i - (n - 1) / 2 + k / 2) * 0.23, v, { wait: k * 0.55 }));
      return plan(1.2, 2.6);
    }
    if (f.kind === 'twins') {
      if (!odd) {
        for (let i = 0; i < 3 + p; i++)
          shots.push(
            this.ball(f.x, y, aim + f.side * 0.35 + (i - (2 + p) / 2) * 0.15, v, { spin: -f.side * 0.35, spinFor: 1 }),
          );
        return plan(1.2, 3.2);
      }
      for (let k = 0; k < 2 + p; k++)
        for (const s of [-1, 0, 1]) shots.push(this.ball(f.x + s * hw * 0.2, y, down, v * 1.15, { wait: k * 0.26 }));
      return plan(1.2, 3);
    }
    if (f.kind === 'carrier') {
      if (this.foes.length < 4) this.send(p === 3 ? 'weaver' : 'dart', 'pincer', 1 + p, true);
      if (!odd) {
        for (let i = 0; i < 2 + p; i++)
          shots.push(
            this.ball(f.x, y, down + (i - (1 + p) / 2) * 0.45, v * 0.85, { look: 'mine', r: 0.4, burst: 1.7 }),
          );
        return plan(1.3, 4);
      }
      for (const s of [-1, 1])
        for (let i = 0; i < 3 + p; i++)
          shots.push(this.ball(f.x + s * 2, y, down + s * (0.16 + i * 0.17), v, { wait: i * 0.1 }));
      return plan(1.2, 3.4);
    }
    if (f.kind === 'lattice') {
      if (!odd) {
        const a = hole();
        wall(a, 4.6, 1.2);
        if (p > 1) wall(cut(a + (a > 0 ? -1 : 1) * 3.5, -hw, hw), 4.6, 1.2, 1.7);
        return plan(1.4, 3.3);
      }
      for (const s of [-1, 1])
        for (let i = -3; i <= 3; i++)
          shots.push(this.ball(i * 4 - s * 3, HL - 2, down + s * 0.42, v, { wait: s > 0 ? 0.6 : 0 }));
      return plan(1.4, 3);
    }
    if (f.hold % 3 === 2) {
      wall(hole(), 5, 1.3);
      return plan(1.4, 2.9);
    }
    if (!odd) {
      for (const s of [-1, 1])
        for (let i = 0; i < 2 + p; i++)
          shots.push(
            this.ball(s * hw * 0.85, HL - 2, down + s * (0.45 + i * 0.13), v, { spin: -s * 0.8, spinFor: 1.3 }),
          );
      return plan(1.5, 3.2);
    }
    for (const s of [-4.4, -1.9, 1.9, 4.4])
      for (let k = 0; k < 3 + p; k++)
        shots.push(this.ball(cut(f.x + s + cut(this.x - f.x, -3, 3), -hw, hw), y, down, v * 1.25, { wait: k * 0.2 }));
    return plan(1.3, 2.9);
  }

  // ------------------------------------------------ hits and gifts

  private strike(dt: number) {
    const more: Shot[] = [];
    this.shots = this.shots.filter(s => {
      if ((s.wait -= dt) > 0) return true;
      s.left -= dt;
      if (s.spinFor > 0) {
        s.spinFor -= dt;
        const a = s.spin * dt;
        const c = Math.cos(a);
        const q = Math.sin(a);
        [s.vx, s.vy] = [s.vx * c - s.vy * q, s.vx * q + s.vy * c];
      }
      s.x += s.vx * dt;
      s.y += s.vy * dt;
      if (s.left < 0 || Math.abs(s.x) > this.hw + 3 || s.y > HL + 1.5 || s.y < -HL - 3) return false;
      if (s.bad) {
        if (s.burst && (s.burst -= dt) <= 0) {
          for (let i = 0; i < 8; i++) more.push(this.ball(s.x, s.y, ((i + 0.5) * Math.PI) / 4, this.pace));
          this.tell('foefire', s.x, s.y);
          return false;
        }
        if (this.state === 'fly' && this.safe <= 0 && Math.hypot(s.x - this.x, s.y - this.y) < SHIP + s.r) {
          this.hurt();
          return false;
        }
        return true;
      }
      for (const f of this.foes) {
        if (f.age < 0 || f.hits <= 0 || s.hit.includes(f.id) || Math.hypot(s.x - f.x, s.y - f.y) > f.r + s.r) continue;
        s.hit.push(f.id);
        f.hits -= s.harm * (s.look === FAVORITE[f.kind] ? 1.6 : 1);
        f.hurt = 0.08;
        if (f.hits <= 0) this.fell(f);
        else this.tell('hit', s.x, s.y);
        if (--s.through <= 0) return false;
      }
      return true;
    });
    this.shots.push(...more);
    this.foes = this.foes.filter(f => f.hits > 0);
    if (
      this.state === 'fly' &&
      this.safe <= 0 &&
      this.foes.some(f => f.age > 0 && Math.hypot(f.x - this.x, f.y - this.y) < f.r * 0.85 + SHIP)
    )
      this.hurt();
  }
  private fell(f: Foe) {
    this.score += WORTH[f.kind];
    this.tell(f.boss ? 'bigboom' : 'boom', f.x, f.y, { kind: f.kind });
    if (f.gift) this.drops.push({ x: cut(f.x, -this.hw, this.hw), y: Math.min(f.y, HL - 1), age: 0, gift: f.gift });
    // The last guardian takes everybody else along
    if (f.boss && !this.foes.some(q => q.boss && q.hits > 0)) {
      for (const q of this.foes)
        if (q.hits > 0) {
          q.hits = 0;
          this.fell(q);
        }
      this.shots = this.shots.filter(s => !s.bad);
      this.drops.push({ x: f.x, y: f.y, age: 0, gift: 'power' });
    }
  }
  private collect(dt: number) {
    this.drops = this.drops.filter(d => {
      d.age += dt;
      const dx = this.x - d.x;
      const dy = this.y - d.y;
      const far = Math.hypot(dx, dy);
      if (this.state !== 'lost' && (far < 3.5 || this.state === 'clear')) {
        const v = Math.min(far, (this.state === 'clear' ? 16 : 9) * dt);
        d.x += (dx / (far || 1)) * v;
        d.y += (dy / (far || 1)) * v;
      } else d.y -= 2.3 * dt;
      if (d.y < -HL - 2) return false;
      if (this.state === 'lost' || far > 1) return true;
      this.score += 25;
      if (d.gift === 'power') this.power = Math.min(POWER, this.power + 1);
      else if (d.gift === 'hull') this.hull = Math.min(HULL, this.hull + 1);
      else if (d.gift === 'rapid') this.rapid = 8;
      else if (d.gift === 'wing') this.wings = Math.min(2, this.wings + 1);
      else this.weapon = d.gift;
      this.tell('gift', d.x, d.y, { gift: d.gift });
      return false;
    });
  }
}
