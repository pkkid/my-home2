// Snack Attack on the PC of bedroom B: a mouse in a kitchen at night, and the robot vacuums that are after it. Whoever pulls a plug has a few quiet
// seconds. Every kitchen is a new maze without dead ends.
import { paper, sprite, wide, write, type Game, type Kit, type Pad } from './kit';

export const COLS = 29,
  ROWS = 17;
const CELL = 10;
const NX = 14;
const NY = 8;
const TOP = 17;
const RUN = 6.7;
const QUIET = 6;
const CHASE = 15;
const CALM = 5;
interface Way {
  x: number;
  y: number;
  name: string;
}
const WAYS: Way[] = [
  { x: 0, y: -1, name: 'up' },
  { x: -1, y: 0, name: 'left' },
  { x: 0, y: 1, name: 'down' },
  { x: 1, y: 0, name: 'right' },
];
const back = (a: Way, b: Way | null) => !!b && a.x === -b.x && a.y === -b.y;
interface Mover {
  x: number;
  y: number;
  way: Way | null;
  p: number;
}
interface Vac extends Mover {
  mind: number;
  wait: number;
  off: number;
  color: string;
}
const PAINT = {
  w: '#f4f1ea',
  g: '#b9bcc6',
  G: '#8d919e',
  p: '#f5a3b5',
  k: '#1a1c28',
  y: '#ffd45a',
  Y: '#dd9f2a',
  r: '#e0503c',
  b: '#a5713c',
  B: '#7a4f2a',
  c: '#5fd0e8',
  n: '#6cbf4f',
};
const SNACKS = [
  ['....yyy..', '..yyyyyyy', 'yyyyYyyyy', 'yYyyyyyYy', 'yyyyyYyyy', 'YYYYYYYYY'],
  ['..bbbbb..', '.bbkbbbb.', 'bbbbbbkbb', 'bkbbbbbbb', 'bbbbkbbbb', '.bbbbbkb.', '..bbbbb..'],
  ['..n.n.n..', '...nnn...', '.rrrrrrr.', '.rwrrrwr.', '..rrwrr..', '..rrrrr..', '...rrr...'],
  ['..ppppp..', '.pwppppp.', 'pppk.kppp', 'ppp...ppp', 'pppk.kppp', '.ppppprp.', '..ppppp..'],
];
const MOUSE = ['.pp...pp.', 'pggp.pggp', 'pggggggpp', '.ggggggg.', '.gkgggkg.', '.ggggggg.', '..ggggg..', '...gpg...'];
const PLUG = ['.w..w.', '.w..w.', 'cccccc', 'cccccc', '.cccc.', '..cc..'];
const LIGHTS = ['#ff5a5a', '#ffa13d', '#c58cff', '#7ddb5a'];

/** A kitchen: 1 is a counter. Its left and right halves mirror each other, there is no dead end, and everything can be reached. */
export function kitchen(random: () => number) {
  const wall = new Uint8Array(COLS * ROWS).fill(1);
  const at = (x: number, y: number) => y * COLS + x;
  const half = NX / 2;
  const clear = (x: number, y: number) => {
    wall[at(x, y)] = 0;
    wall[at(COLS - 1 - x, y)] = 0;
  };
  const seen = new Set<number>();
  const list: [number, number][] = [[Math.floor(random() * half), Math.floor(random() * NY)]];
  seen.add(list[0][1] * half + list[0][0]);
  clear(list[0][0] * 2 + 1, list[0][1] * 2 + 1);
  while (list.length) {
    const [i, j] = list.at(-1)!;
    const free = WAYS.filter(
      w => i + w.x >= 0 && i + w.x < half && j + w.y >= 0 && j + w.y < NY && !seen.has((j + w.y) * half + i + w.x),
    );
    if (!free.length) {
      list.pop();
      continue;
    }
    const w = free[Math.floor(random() * free.length)];
    const a = i + w.x;
    const b = j + w.y;
    seen.add(b * half + a);
    clear(i * 2 + 1 + w.x, j * 2 + 1 + w.y);
    clear(a * 2 + 1, b * 2 + 1);
    list.push([a, b]);
  }
  const doors = Array.from({ length: NY }, (_, j) => j)
    .sort(() => random() - 0.5)
    .slice(0, 4);
  if (!doors.includes(3)) doors.push(3);
  for (const j of doors) wall[at(half * 2, j * 2 + 1)] = 0;
  for (let j = 0; j < NY; j++)
    for (let i = 0; i < half; i++) {
      const x = i * 2 + 1;
      const y = j * 2 + 1;
      const shut = () =>
        WAYS.filter(
          w => x + w.x > 0 && y + w.y > 0 && y + w.y < ROWS - 1 && wall[at(x + w.x, y + w.y)] && x + w.x < half * 2,
        );
      while (WAYS.filter(w => !wall[at(x + w.x, y + w.y)]).length < 2) {
        const s = shut();
        const w = s[Math.floor(random() * s.length)];
        if (!w) break;
        clear(x + w.x, y + w.y);
      }
      if (random() < 0.12) {
        const s = shut();
        if (s.length) {
          const w = s[Math.floor(random() * s.length)];
          clear(x + w.x, y + w.y);
        }
      }
    }
  clear(half * 2 - 2, ROWS - 2);
  return wall; // beside the start there is always a way to run
}

export class Snack implements Game {
  readonly steers = true;
  readonly hints: [string, string][];
  wall: Uint8Array = new Uint8Array();
  crumbs = new Set<number>();
  plugs = new Set<number>();
  me: Mover = { x: 0, y: 0, way: null, p: 0 };
  vacs: Vac[] = [];
  score = 0;
  lives = 3;
  level = 0;
  over = false;
  begun = false;
  quiet = 0;
  gone = 0;
  private want: Way | null = null;
  private asked = 0;
  private s: CanvasRenderingContext2D;
  private room!: HTMLCanvasElement;
  private critter = sprite(MOUSE, PAINT);
  private plug = sprite(PLUG, PAINT);
  private snacks = SNACKS.map(s => sprite(s, PAINT));
  private ox: number;
  private age = 0;
  private clock = 0;
  private best: number;
  private record = false;
  private wait = 0;
  private treat: { kind: number; left: number } | null = null;
  private all = 0;
  private chain = 0;
  private pops: { x: number; y: number; text: string; left: number }[] = [];
  private done = -1;
  private nib = 0;
  private face = 1;

  constructor(private kit: Kit) {
    this.hints = kit.touch ? [] : [['Arrows', 'Run']];
    this.s = paper(Math.round(kit.w / 3), Math.round(kit.h / 3));
    this.ox = Math.floor((this.s.canvas.width - COLS * CELL) / 2);
    this.best = kit.best.get() ?? 0;
    this.next();
  }

  // ------------------------------------------------ the kitchen

  private at(x: number, y: number) {
    return y * COLS + x;
  }
  private open(x: number, y: number) {
    return x >= 0 && y >= 0 && x < COLS && y < ROWS && !this.wall[this.at(x, y)];
  }
  private next() {
    this.level++;
    this.wall = kitchen(Math.random);
    this.crumbs.clear();
    this.plugs.clear();
    for (let q = 0; q < this.wall.length; q++) if (!this.wall[q]) this.crumbs.add(q);
    for (const [x, y] of [
      [1, 3],
      [COLS - 2, 3],
      [1, ROWS - 4],
      [COLS - 2, ROWS - 4],
    ]) {
      this.plugs.add(this.at(x, y));
      this.crumbs.delete(this.at(x, y));
    }
    this.crumbs.delete(this.at(13, ROWS - 2));
    this.all = this.crumbs.size;
    this.treat = null;
    this.done = -1;
    this.paint();
    this.place();
  }
  private place() {
    this.me = { x: 13, y: ROWS - 2, way: null, p: 0 };
    this.want = null;
    this.quiet = 0;
    this.clock = 0;
    this.vacs = LIGHTS.slice(0, Math.min(4, 1 + this.level)).map((color, mind) => ({
      x: 14,
      y: 7,
      way: null,
      p: 0,
      mind,
      wait: 0.6 + mind * 3.5,
      off: 0,
      color,
    }));
  }
  private paint() {
    const g = paper(this.s.canvas.width, this.s.canvas.height);
    const { ox } = this;
    g.fillStyle = '#151a30';
    g.fillRect(0, 0, g.canvas.width, g.canvas.height);
    for (let y = 0; y < ROWS; y++)
      for (let x = 0; x < COLS; x++) {
        const px = ox + x * CELL;
        const py = TOP + y * CELL;
        if (this.open(x, y)) {
          g.fillStyle = (x + y) % 2 ? '#262d4e' : '#2b3357';
          g.fillRect(px, py, CELL, CELL);
          if (!this.open(x, y - 1)) {
            g.fillStyle = 'rgb(0 0 0 / 30%)';
            g.fillRect(px, py, CELL, 2);
          }
          continue;
        }
        g.fillStyle = '#3f8f94';
        g.fillRect(px, py, CELL, CELL);
        if (this.open(x, y - 1)) {
          g.fillStyle = '#6fc3c0';
          g.fillRect(px, py, CELL, 1);
        }
        if (this.open(x, y + 1)) {
          g.fillStyle = '#23585f';
          g.fillRect(px, py + CELL - 3, CELL, 3);
        }
        if (this.open(x - 1, y)) {
          g.fillStyle = '#5bb0b0';
          g.fillRect(px, py, 1, CELL - (this.open(x, y + 1) ? 3 : 0));
        }
        if (this.open(x + 1, y)) {
          g.fillStyle = '#2f7178';
          g.fillRect(px + CELL - 1, py, 1, CELL);
        }
      }
    g.fillStyle = '#e8edf5';
    g.fillRect(ox + 14 * CELL + 1, TOP + 7 * CELL + 7, 8, 2);
    this.room = g.canvas;
  }

  // ------------------------------------------------ playing

  get button() {
    return this.over && this.wait <= 0 ? 'Again' : '';
  }
  press(what: string) {
    if (this.over) {
      if (what === 'go' && this.wait <= 0) {
        this.over = this.record = false;
        this.score = 0;
        this.lives = 3;
        this.level = 0;
        this.gone = 0;
        this.begun = true;
        this.next();
      }
      return;
    }
    const w = WAYS.find(w => w.name === what);
    if (w) {
      this.want = w;
      this.asked = 0.6;
      if (!this.begun) {
        this.begun = true;
        this.kit.chip.tune([262, 330, 392, 523], 0.09, { shape: 'triangle' });
      }
    }
  }
  /** Moves along for some part of a cell. choose: which way next, asked in the middle of every cell. */
  private along(m: Mover, far: number, choose: () => Way | null) {
    for (let i = 0; i < 4 && far > 0; i++) {
      if (m.p <= 0) {
        m.way = choose();
        if (!m.way) return;
      }
      const s = Math.min(far, 1 - m.p);
      m.p += s;
      far -= s;
      if (m.p >= 0.9999) {
        m.x += m.way!.x;
        m.y += m.way!.y;
        m.p = 0;
      }
    }
  }
  private spot(m: Mover) {
    return { x: m.x + (m.way?.x ?? 0) * m.p, y: m.y + (m.way?.y ?? 0) * m.p };
  }
  private think(v: Vac): Way | null {
    const me = this.me;
    const roam = this.clock % (CHASE + CALM) > CHASE;
    let tx = me.x;
    let ty = me.y;
    if (roam) {
      tx = v.mind % 2 ? COLS - 2 : 1;
      ty = v.mind < 2 ? 1 : ROWS - 2;
    } else if (v.mind === 1 && me.way) {
      tx += me.way.x * 5;
      ty += me.way.y * 5;
    }
    const all = WAYS.filter(w => this.open(v.x + w.x, v.y + w.y));
    const ways = all.filter(w => !back(w, v.way));
    if (!ways.length) return all[0] ?? null;
    if ((v.mind === 2 && Math.hypot(tx - v.x, ty - v.y) > 8) || Math.random() < (v.mind === 3 ? 0.35 : 0.12))
      return ways[Math.floor(Math.random() * ways.length)];
    return ways.sort(
      (a, b) => Math.hypot(v.x + a.x - tx, v.y + a.y - ty) - Math.hypot(v.x + b.x - tx, v.y + b.y - ty),
    )[0];
  }
  private pop(x: number, y: number, n: number) {
    this.score += n;
    this.pops.push({ x, y, text: String(n), left: 0.9 });
  }
  private eat() {
    const {
      me,
      kit: { chip },
    } = this;
    const q = this.at(me.x, me.y);
    if (this.crumbs.delete(q)) {
      this.score += 10;
      this.nib ^= 1;
      chip.tone(this.nib ? 520 : 440, 0.045, { shape: 'triangle', loud: 0.7 });
      const eaten = this.all - this.crumbs.size;
      if (eaten === Math.floor(this.all / 3) || eaten === Math.floor((this.all * 2) / 3))
        this.treat = { kind: (this.level * 2 + +(eaten > this.all / 2)) % 4, left: 10 };
      if (!this.crumbs.size) {
        this.done = 0;
        chip.tune([523, 659, 784, 1047], 0.1, { shape: 'triangle' });
      }
    }
    if (this.plugs.delete(q)) {
      this.score += 50;
      this.quiet = Math.max(2.5, QUIET - this.level * 0.4);
      this.chain = 0;
      chip.tone(700, 0.6, { to: 90, loud: 0.6 });
    }
    if (this.treat && me.y === 7 && me.x === 14) {
      this.pop(14, 7, 200 + this.treat.kind * 100);
      this.treat = null;
      chip.tune([659, 880, 1175], 0.07, { shape: 'triangle' });
    }
  }
  private caught() {
    this.lives--;
    this.gone = 1.4;
    this.kit.chip.tune([494, 415, 349, 262], 0.13);
    this.kit.chip.burst(0.5, { from: 900, to: 300, loud: 0.8 });
    if (this.lives <= 0) {
      this.over = true;
      this.wait = 1.1;
      this.record = this.score > this.best;
      this.best = Math.max(this.best, this.score);
      if (this.score) this.kit.best.set(this.score);
    }
  }
  tick(dt: number, pad: Pad) {
    dt = Math.min(dt, 0.05);
    this.age += dt;
    this.wait -= dt;
    for (const p of this.pops) p.left -= dt;
    this.pops = this.pops.filter(p => p.left > 0);
    if (!this.begun || this.over) {
      this.gone -= dt;
      return true;
    }
    if (this.done >= 0) {
      if ((this.done += dt) > 1.4) this.next();
      return true;
    }
    if (this.gone > 0) {
      if ((this.gone -= dt) <= 0) this.place();
      return true;
    }
    this.clock += dt;
    this.asked -= dt;
    const { me } = this;
    const held = WAYS.find(w => pad[w.name as 'up']);
    if (held && this.asked <= 0) this.want = held;
    if (me.p > 0 && back(this.want ?? WAYS[0], me.way) && this.want) {
      me.x += me.way!.x;
      me.y += me.way!.y;
      me.p = 1 - me.p;
      me.way = this.want;
    }
    const was = this.at(me.x, me.y);
    this.along(me, dt * RUN, () => {
      const { want } = this;
      if (this.at(me.x, me.y) !== was || me.p === 0) this.eat();
      if (want && this.open(me.x + want.x, me.y + want.y)) return want;
      return me.way && this.open(me.x + me.way.x, me.y + me.way.y) ? me.way : null;
    });
    if (me.way?.x) this.face = me.way.x;
    if (this.done >= 0) return true;
    if (this.treat && (this.treat.left -= dt) <= 0) this.treat = null;
    const still = this.quiet > 0;
    this.quiet -= dt;
    if (still && this.quiet <= 0) this.kit.chip.tone(120, 0.35, { to: 480, loud: 0.5 });
    const a = this.spot(me);
    const pace = Math.min(6.3, 4.5 + this.level * 0.25);
    for (const v of this.vacs) {
      if (v.wait > 0) {
        v.wait -= dt;
        continue;
      }
      if (this.quiet <= 0) this.along(v, dt * pace, () => this.think(v));
      const b = this.spot(v);
      if (Math.hypot(a.x - b.x, a.y - b.y) > 0.72) continue;
      if (this.quiet > 0) {
        this.pop(b.x, b.y, 200 * 2 ** Math.min(3, this.chain++));
        Object.assign(v, { x: 14, y: 7, way: null, p: 0, wait: this.quiet + 2.5 });
        this.kit.chip.tone(300, 0.2, { to: 900, loud: 0.7 });
      } else {
        this.caught();
        break;
      }
    }
    return true;
  }

  // ------------------------------------------------ the picture

  draw(out: CanvasRenderingContext2D) {
    const { s: g, ox, age, me } = this;
    const { width: w, height: h } = g.canvas;
    const mid = (x: number, y: number) => [Math.round(ox + x * CELL + 5), Math.round(TOP + y * CELL + 5)];
    g.drawImage(this.room, 0, 0);
    g.fillStyle = '#ffd98a';
    for (const q of this.crumbs) {
      const [x, y] = mid(q % COLS, Math.floor(q / COLS));
      g.fillRect(x - 1, y - 1, 2, 2);
    }
    for (const q of this.plugs) {
      const [x, y] = mid(q % COLS, Math.floor(q / COLS));
      g.drawImage(this.plug, x - 3, y - 3 + Math.round(Math.sin(age * 5)));
    }
    if (this.treat && (this.treat.left > 2.5 || Math.floor(age * 8) % 2)) {
      const [x, y] = mid(14, 7);
      const p = this.snacks[this.treat.kind];
      g.drawImage(p, x - 5, y - 4);
    }
    for (const v of this.vacs) {
      const b = this.spot(v);
      const [x, y] = mid(b.x, b.y);
      const off = this.quiet > 0 && v.wait <= 0;
      const dim = off && !(this.quiet < 1.6 && Math.floor(age * 8) % 2);
      g.fillStyle = 'rgb(0 0 0 / 35%)';
      g.fillRect(x - 4, y + 4, 9, 2);
      g.fillStyle = dim ? '#4c5266' : '#e6e9ef';
      for (const [i, n] of [2, 4, 4, 5, 5, 5, 4, 4, 2].entries()) g.fillRect(x - n + 1, y - 5 + i, n * 2 - 1, 1);
      g.fillStyle = dim ? '#3a4054' : '#9aa1b0';
      g.fillRect(x - 3, y + 3, 7, 1);
      g.fillStyle = dim ? '#30354a' : '#23283a';
      g.fillRect(x - 2, y - 3, 5, 4);
      g.fillStyle = dim ? '#6d7489' : v.color;
      const d = v.way ?? WAYS[2];
      if (dim) {
        g.fillRect(x - 1, y - 1, 3, 1);
      } else {
        g.fillRect(x - 1 + d.x, y - 2 + d.y, 1, 2);
        g.fillRect(x + 1 + d.x, y - 2 + d.y, 1, 2);
        const s = Math.floor(age * 12) % 2;
        g.fillRect(x - 5, y + (s ? -1 : 1), 1, 1);
        g.fillRect(x + 5, y + (s ? 1 : -1), 1, 1);
      }
    }
    if (!(this.over && this.gone < 0.6) && !(this.gone > 0 && Math.floor(age * 12) % 2)) {
      const a = this.spot(me);
      const [x, y] = mid(a.x, a.y);
      const run = me.way && this.begun ? Math.floor(age * 12) % 2 : 0;
      g.fillStyle = 'rgb(0 0 0 / 35%)';
      g.fillRect(x - 3, y + 4, 7, 2);
      g.fillStyle = '#f5a3b5';
      g.fillRect(x - this.face * 5, y + 1 + run, 2, 1);
      g.drawImage(this.critter, x - 4, y - 5 + run);
    }
    for (const p of this.pops) {
      const [x, y] = mid(p.x, p.y);
      write(g, p.text, x, y - 4 - Math.round((0.9 - p.left) * 9), '#fff', { at: 'middle', shade: '#151a30' });
    }
    write(g, `Score ${this.score}`, 8, 6, '#fff');
    if (this.best) write(g, `Best ${Math.max(this.best, this.score)}`, w - 8, 6, '#ffe2b2', { at: 'right' });
    for (let i = 0; i < this.lives - 1; i++) g.drawImage(this.critter, Math.round(w / 2) - 10 + i * 12, 5);
    if (this.quiet > 0) {
      g.fillStyle = '#5fd0e8';
      g.fillRect(ox, h - 3, Math.round((COLS * CELL * this.quiet) / QUIET), 2);
    }
    const sign = (big: string, small: string) => {
      const half = Math.max(wide(big, 3), wide(small)) / 2 + 12;
      const y = Math.round(h * 0.5) - 20;
      g.fillStyle = 'rgb(14 17 34 / 90%)';
      g.fillRect(Math.round(w / 2 - half), y, Math.round(half * 2), 44);
      write(g, big, w / 2, y + 8, '#ffe2b2', { size: 3, at: 'middle' });
      write(g, small, w / 2, y + 32, '#fff', { at: 'middle' });
    };
    if (!this.begun)
      sign(
        'Snack Attack',
        this.kit.touch ? 'Push the stick. Plugs stop the vacuums' : 'Arrow keys to run. Plugs stop the vacuums',
      );
    else if (this.over && this.wait < 0.2)
      sign(
        this.record ? 'New best' : 'Swept up',
        `${this.score} points, kitchen ${this.level}.  ${this.kit.touch ? 'Tap Again' : 'E to try again'}`,
      );
    else if (this.done > 0.2) sign('All eaten', `On to kitchen ${this.level + 1}`);
    out.imageSmoothingEnabled = false;
    out.drawImage(g.canvas, 0, 0, this.kit.w, this.kit.h);
  }
}
export const start = (kit: Kit) => new Snack(kit);
