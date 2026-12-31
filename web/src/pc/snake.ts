// Snake on the PC of the craft room: a hungry snake in a vegetable bed. It gets a little faster with every bite.
import { paper, sprite, write, type Game, type Kit, type Pad } from './kit';

const CELL = 12;
const COLS = 26;
const ROWS = 13;
const SLOW = 6.2;
const FAST = 11.5;
const WAY: Record<string, [number, number]> = { left: [-1, 0], right: [1, 0], up: [0, -1], down: [0, 1] };
const COLORS = {
  r: '#d8402f',
  R: '#a82a22',
  g: '#5fae45',
  w: '#fff4dc',
  o: '#f08a2c',
  O: '#c8661a',
  y: '#ffd45a',
  Y: '#e2a52a',
  p: '#a45bc0',
  P: '#7d3f98',
};
const FOODS = [
  [
    '....g.....',
    '...gg.g...',
    '..rrgrrr..',
    '.rrrrrrrr.',
    '.rwrrrrRr.',
    '.rrrrrrRr.',
    '.rrrrrRRr.',
    '..rrrrRr..',
    '...rRRr...',
  ],
  [
    '..g..g....',
    '...gg.g...',
    '...gggg...',
    '..oooooo..',
    '..oOoooo..',
    '..oooOoo..',
    '...oooo...',
    '...oOoo...',
    '....oo....',
    '....o.....',
  ],
  ['....gg....', '...gggg...', '..pppppp..', '.pppppppp.', '.pwpppPpp.', '.ppppppPp.', '.pppppPPp.', '..ppPPpp..'],
];
const TREAT = [
  '....yy....',
  '...yyyy...',
  'yyyyyyyyyy',
  '.yywyyyYy.',
  '..yyyyYy..',
  '..yyyyYy..',
  '.yyyYYyyy.',
  '.yy....yy.',
];
interface Cell {
  x: number;
  y: number;
}

export class Snake implements Game {
  readonly steers = true;
  readonly hints: [string, string][];
  body: Cell[] = [];
  food: Cell & { kind: number } = { x: 0, y: 0, kind: 0 };
  treat: (Cell & { left: number }) | null = null;
  score = 0;
  over = false;
  started = false;
  private way: Cell = { x: 1, y: 0 };
  private turns: Cell[] = [];
  private gone: Cell | null = null;
  private p = 0;
  private grow = 0;
  private pause = 0;
  private age = 0;
  private ate = 0;
  private pops: { x: number; y: number; vx: number; vy: number; left: number; c: string }[] = [];
  private s = paper(1, 1);
  private bed: HTMLCanvasElement;
  private pics = FOODS.map(f => sprite(f, COLORS));
  private star = sprite(TREAT, COLORS);
  private ox: number;
  private oy = 25;
  private best: number;
  private record = false;

  constructor(private kit: Kit) {
    this.hints = kit.touch ? [] : [['Arrows', 'Turn']];
    const w = Math.round(kit.w / 3);
    const h = Math.round(kit.h / 3);
    this.s = paper(w, h);
    this.ox = Math.floor((w - COLS * CELL) / 2);
    this.bed = this.plant(w, h);
    this.best = kit.best.get() ?? 0;
    this.again();
  }
  /** The bed: dark soil in soft squares, with a wooden border and grass around it. */
  private plant(w: number, h: number) {
    const g = paper(w, h);
    const { ox, oy } = this;
    g.fillStyle = '#4f8a45';
    g.fillRect(0, 0, w, h);
    for (let i = 0; i < 700; i++) {
      g.fillStyle = i % 2 ? '#5b9950' : '#457a3c';
      g.fillRect((i * 97) % w, (i * 53) % h, 1, 2);
    }
    g.fillStyle = '#25382a';
    g.fillRect(0, 0, w, 17);
    g.fillStyle = '#8a6038';
    g.fillRect(ox - 4, oy - 4, COLS * CELL + 8, ROWS * CELL + 8);
    g.fillStyle = '#b98a55';
    g.fillRect(ox - 4, oy - 4, COLS * CELL + 8, 2);
    g.fillRect(ox - 4, oy - 4, 2, ROWS * CELL + 8);
    for (let y = 0; y < ROWS; y++)
      for (let x = 0; x < COLS; x++) {
        g.fillStyle = (x + y) % 2 ? '#4a3327' : '#50382b';
        g.fillRect(ox + x * CELL, oy + y * CELL, CELL, CELL);
        if ((x * 7 + y * 13) % 11 === 0) {
          g.fillStyle = '#5e4434';
          g.fillRect(ox + x * CELL + 4, oy + y * CELL + 6, 2, 1);
        }
      }
    return g.canvas;
  }
  private again() {
    this.body = [8, 7, 6, 5].map(x => ({ x, y: 6 }));
    this.way = { x: 1, y: 0 };
    this.turns = [];
    this.gone = null;
    this.p = 0;
    this.grow = 0;
    this.pause = 0;
    this.score = 0;
    this.ate = 0;
    this.over = this.started = this.record = false;
    this.treat = null;
    this.sow();
  }
  private free() {
    const all: Cell[] = [];
    for (let y = 0; y < ROWS; y++)
      for (let x = 0; x < COLS; x++)
        if (!this.body.some(b => b.x === x && b.y === y) && !(this.food.x === x && this.food.y === y))
          all.push({ x, y });
    return all;
  }
  private sow() {
    const all = this.free();
    const c = all[Math.floor(Math.random() * all.length)];
    if (c) this.food = { ...c, kind: Math.floor(Math.random() * FOODS.length) };
  }
  get button() {
    return this.over ? 'Again' : '';
  }
  get speed() {
    return SLOW + (FAST - SLOW) * (1 - Math.exp(-this.ate / 22));
  }
  press(what: string) {
    if (this.over) {
      if (what === 'go' && this.pause <= 0) {
        this.again();
        this.kit.chip.tone(440, 0.08);
      }
      return;
    }
    const w = WAY[what];
    if (!w) {
      if (what === 'go') this.started = true;
      return;
    }
    const last = this.turns.at(-1) ?? this.way;
    const [x, y] = w;
    if (!this.started) {
      this.started = true;
      if (x === -1) {
        this.body.reverse();
        this.way = { x, y };
        return;
      }
    }
    if ((x === last.x && y === last.y) || (x === -last.x && y === -last.y) || this.turns.length > 1) return;
    this.turns.push({ x, y });
  }
  private bad(c: Cell) {
    return (
      c.x < 0 ||
      c.y < 0 ||
      c.x >= COLS ||
      c.y >= ROWS ||
      this.body.some((b, i) => b.x === c.x && b.y === c.y && (i < this.body.length - 1 || this.grow > 0))
    );
  }
  private crumbs(c: Cell, color: string) {
    if (this.kit.calm) return;
    for (let i = 0; i < 9; i++) {
      const a = i * 0.7;
      this.pops.push({
        x: (c.x + 0.5) * CELL,
        y: (c.y + 0.5) * CELL,
        vx: Math.cos(a) * 38,
        vy: Math.sin(a) * 38,
        left: 0.35,
        c: color,
      });
    }
  }
  private step(late: number) {
    const turn = this.turns[0];
    const way = turn ?? this.way;
    const head = this.body[0];
    const next = { x: head.x + way.x, y: head.y + way.y };
    // A blink of time to still turn away
    if (this.bad(next)) {
      if (late < 0.13) return false;
      this.over = true;
      this.pause = 0.7;
      this.record = this.score > this.best;
      this.best = Math.max(this.best, this.score);
      if (this.score) this.kit.best.set(this.score);
      this.kit.chip.tone(300, 0.4, { to: 70 });
      this.kit.chip.burst(0.25, { from: 1200, loud: 0.8 });
      this.turns = [];
      return false;
    }
    if (turn) this.turns.shift();
    this.way = way;
    this.body.unshift(next);
    if (this.grow > 0) {
      this.grow--;
      this.gone = null;
    } else this.gone = this.body.pop()!;
    if (next.x === this.food.x && next.y === this.food.y) {
      this.score++;
      this.ate++;
      this.grow += 2;
      this.crumbs(next, ['#d8402f', '#f08a2c', '#a45bc0'][this.food.kind]);
      this.kit.chip.tone(430 + (this.ate % 8) * 45, 0.08, { to: 700 + (this.ate % 8) * 45 });
      this.sow();
      if (this.ate % 6 === 0) {
        const all = this.free();
        this.treat = { ...all[Math.floor(Math.random() * all.length)], left: 7 };
      }
    }
    if (this.treat && next.x === this.treat.x && next.y === this.treat.y) {
      this.score += 3;
      this.treat = null;
      this.crumbs(next, '#ffd45a');
      this.kit.chip.tune([784, 988, 1319], 0.06);
    }
    return true;
  }
  tick(dt: number, _pad: Pad) {
    this.age += dt;
    for (const p of this.pops) {
      p.x += p.vx * dt;
      p.y += p.vy * dt;
      p.left -= dt;
    }
    this.pops = this.pops.filter(p => p.left > 0);
    if (this.over) {
      this.pause -= dt;
      return true;
    }
    if (!this.started) return true;
    if (this.treat && (this.treat.left -= dt) <= 0) this.treat = null;
    this.p += dt * this.speed;
    for (let i = 0; i < 4 && this.p >= 1; i++) {
      if (!this.step((this.p - 1) / this.speed)) break;
      this.p -= 1;
    }
    return true;
  }
  draw(out: CanvasRenderingContext2D) {
    const { s: g, ox, oy, body, gone } = this;
    const p = Math.min(1, Math.max(0, this.p));
    const { width: w, height: h } = g.canvas;
    g.drawImage(this.bed, 0, 0);
    g.save();
    g.translate(ox, oy);
    const bob = Math.round(Math.sin(this.age * 5) * 0.7);
    const f = this.pics[this.food.kind];
    g.fillStyle = 'rgb(0 0 0 / 25%)';
    g.fillRect(this.food.x * CELL + 3, this.food.y * CELL + 10, 7, 2);
    g.drawImage(f, this.food.x * CELL + 1, this.food.y * CELL + (11 - f.height) + bob - 1);
    if (this.treat && (this.treat.left > 2 || Math.floor(this.age * 8) % 2))
      g.drawImage(this.star, this.treat.x * CELL + 1, this.treat.y * CELL + 2 - bob);
    // The body as straight pieces between the middles of its cells. Head and tail glide.
    const mid = (c: Cell) => ({ x: c.x * CELL + 6, y: c.y * CELL + 6 });
    const slip = (a: Cell, b: Cell, k: number) => ({
      x: (a.x + (b.x - a.x) * k) * CELL + 6,
      y: (a.y + (b.y - a.y) * k) * CELL + 6,
    });
    const n = body.length;
    const line = [this.started || this.over ? slip(body[1], body[0], p) : mid(body[0]), ...body.slice(1).map(mid)];
    if (gone && this.started) line[n - 1] = slip(gone, body[n - 1], p);
    else if (this.started) line[n - 1] = mid(body[n - 1]);
    const piece = (r: number, color: string, dx = 0, dy = 0) => {
      g.fillStyle = color;
      for (let i = 0; i + 1 < line.length; i++) {
        const a = line[i];
        const b = line[i + 1];
        const q = i > line.length - 4 ? Math.max(2, r - (i - line.length + 4)) : r;
        const x0 = Math.round(Math.min(a.x, b.x));
        const y0 = Math.round(Math.min(a.y, b.y));
        g.fillRect(
          x0 - q + dx,
          y0 - q + dy,
          Math.round(Math.abs(a.x - b.x)) + q * 2,
          Math.round(Math.abs(a.y - b.y)) + q * 2,
        );
      }
    };
    const dead = this.over;
    piece(4, 'rgb(0 0 0 / 28%)', 1, 2);
    piece(5, dead ? '#4c5c3c' : '#2f6b2c');
    piece(4, dead ? '#93a075' : '#7fce4e');
    g.fillStyle = dead ? '#7d8a60' : '#57a838';
    for (let i = 2; i < n - 1; i += 2) g.fillRect(line[i].x - 2, line[i].y - 2, 4, 4);
    const a = line[0];
    const d = this.turns[0] && this.p < 0.1 ? this.turns[0] : this.way;
    const x = Math.round(a.x);
    const y = Math.round(a.y);
    g.fillStyle = dead ? '#4c5c3c' : '#2f6b2c';
    g.fillRect(x - 6, y - 5, 12, 10);
    g.fillRect(x - 5, y - 6, 10, 12);
    g.fillStyle = dead ? '#93a075' : '#93e05c';
    g.fillRect(x - 5, y - 5, 10, 10);
    if (!dead && Math.floor(this.age * 1.6) % 3 === 0) {
      g.fillStyle = '#e8506a';
      g.fillRect(x + d.x * 7 - 1, y + d.y * 7 - 1, 2 + Math.abs(d.x) * 2, 2 + Math.abs(d.y) * 2);
    }
    for (const k of [-1, 1]) {
      const ex = x + d.x * 2 + d.y * 3 * k - 1;
      const ey = y + d.y * 2 + d.x * 3 * k - 1;
      g.fillStyle = '#fff';
      g.fillRect(ex - 1, ey - 1, 4, 4);
      g.fillStyle = '#1c2418';
      if (dead) {
        g.fillRect(ex - 1, ey, 4, 1);
      } else g.fillRect(ex + Math.max(0, d.x), ey + Math.max(0, d.y), 2, 2);
    }
    for (const q of this.pops) {
      g.fillStyle = q.c;
      g.fillRect(Math.round(q.x), Math.round(q.y), 2, 2);
    }
    g.restore();
    write(g, `Eaten ${this.score}`, 8, 6, '#fff4dc');
    if (this.best) write(g, `Best ${this.best}`, w - 8, 6, '#ffd45a', { at: 'right' });
    if (this.treat) {
      g.fillStyle = '#ffd45a';
      g.fillRect(w / 2 - 30, 7, Math.round((this.treat.left / 7) * 60), 3);
    }
    if (!this.started)
      this.sign(w, h, 'Snake', this.kit.touch ? 'Push the stick to begin' : 'Press an arrow key to begin');
    else if (this.over && this.pause < 0.25)
      this.sign(
        w,
        h,
        this.record ? 'New best' : 'Ouch',
        `${this.score} eaten.  ${this.kit.touch ? 'Tap Again' : 'E to try again'}`,
      );
    out.imageSmoothingEnabled = false;
    out.drawImage(g.canvas, 0, 0, this.kit.w, this.kit.h);
  }
  private sign(w: number, h: number, big: string, small: string) {
    const { s: g } = this;
    g.fillStyle = 'rgb(20 32 22 / 86%)';
    g.fillRect(w / 2 - 90, h / 2 + 22, 180, 46);
    write(g, big, w / 2, h / 2 + 30, '#ffe2b2', { size: 3, at: 'middle' });
    write(g, small, w / 2, h / 2 + 54, '#fff', { at: 'middle' });
  }
}
export const start = (kit: Kit) => new Snake(kit);
