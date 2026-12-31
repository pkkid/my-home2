// Mow My Lawn on the PC of the office: this yard from above, and a small mower. Every pass leaves a stripe. Nothing can go wrong, there is only grass.
import { clock, dice, paper, sprite, wide, write, type Game, type Kit, type Pad } from './kit';
import { FINE, GRASS, Lawn, PAVED, inside, stout, type Yard } from './mowing-rules';
import data from './yard.json';

const yard = data as unknown as Yard;
const SPEED = 8.4 * FINE;
const PANEL = 104;
const ROAD = 26;
const TOP = 8;
const TURNS = 24;
const TUFT = 40;
const LONG = ['#3f7d33', '#478839', '#397230', '#52933f'];
const MOWN = [
  [130, 188, 86],
  [137, 196, 91],
  [124, 181, 82],
  [134, 192, 89],
  [127, 184, 84],
];
const rgb = (h: string) => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16));
const MOWER = [
  '....hhh....',
  '...gGGGg...',
  '...gGGGg...',
  'kk.gGGGg.kk',
  'kk.gGGGg.kk',
  '...gyyyg...',
  '.dddddddddd',
  'ddddkkkdddd',
  'dddgwwwgddd',
  'kkgwwwwwgkk',
  'kkgwbbbwgkk',
  'kkgwwwwwgkk',
  'kkggwwwggkk',
  '..gyyyyyg..',
];
const PAINT = {
  h: '#fff6c8',
  g: '#2f9a3c',
  G: '#58c74e',
  y: '#ffd23c',
  k: '#20242a',
  d: '#1f6e33',
  w: '#ecd698',
  b: '#a5713c',
};
/** The work goes on where it was, as long as the page is open. */
let kept: { lawn: Lawn; x: number; y: number; a: number; time: number } | null = null;

type G = CanvasRenderingContext2D;
/** A round heap of leaves, seen from above, with the sun from the upper left. */
function leaves(g: G, x: number, y: number, r: number, colors: string[], random: () => number) {
  for (let b = -Math.ceil(r); b <= r; b++)
    for (let a = -Math.ceil(r); a <= r; a++) {
      const d = Math.hypot(a, b) / r + (random() - 0.5) * 0.22;
      if (d > 1) continue;
      const light = (-(a + b) / r) * 0.55 + (random() - 0.5) * 0.9 - (d > 0.8 ? 0.5 : 0);
      g.fillStyle = colors[light > 0.35 ? 2 : light > -0.4 ? 1 : 0];
      g.fillRect(Math.round(x + a), Math.round(y + b), 1, 1);
    }
}
const LEAFY = ['#23562c', '#347a38', '#5da14c'];
const DARK = ['#1a4033', '#275c44', '#3f7f5a'];
const BLOOM = ['#e98fa8', '#fff1f4', '#f4c74f', '#b78fe0'];

export class Mowing implements Game {
  readonly steers = true;
  readonly hints: [string, string][];
  lawn: Lawn;
  x: number;
  y: number;
  time: number;
  done = -1;
  readonly road: number;
  private a: number;
  private speed = 0;
  private s: G;
  private ground: G;
  private px: ImageData;
  private dirty = [1e9, 1e9, -1, -1];
  private fixed: HTMLCanvasElement;
  private over: HTMLCanvasElement;
  private mini: G;
  private frames: HTMLCanvasElement[];
  private mx: number;
  private cam = 0;
  private wait = 0;
  private lead: [number, number] | null = null;
  private age = 0;
  private moved = false;
  private bits: { x: number; y: number; vx: number; vy: number; left: number; c: string }[] = [];
  private birds: { x: number; y: number; up: number; way: number }[];
  private hum: ((pitch: number, loud: number) => void) | null = null;
  private fell = 0;
  private again = 0;

  constructor(private kit: Kit) {
    this.hints = kit.touch ? [] : [['Arrows', 'Drive']];
    const w = Math.round(kit.w / 3);
    const h = Math.round(kit.h / 3);
    this.s = paper(w, h);
    this.road = w - PANEL;
    const k = kept;
    const lawn = (this.lawn = k?.lawn ?? new Lawn(yard));
    this.mx = Math.floor((this.road - lawn.w) / 2);
    const [sx, sy] = lawn.cell(yard.start);
    this.x = k?.x ?? sx;
    this.y = k?.y ?? sy;
    this.a = k?.a ?? Math.PI / 2;
    this.time = k?.time ?? 0;
    this.moved = !!k;
    const high = lawn.h + TOP + ROAD;
    this.ground = paper(this.road, high);
    this.around(high);
    this.px = this.ground.getImageData(this.mx, TOP, lawn.w, lawn.h);
    for (let q = 0; q < lawn.kind.length; q++) this.paint(q);
    this.flush(true);
    this.fixed = this.things(high);
    this.over = this.shade(high);
    this.mini = paper(Math.ceil(lawn.w / 3), Math.ceil(lawn.h / 3));
    this.small();
    const pic = sprite(MOWER, PAINT);
    const src = pic.getContext('2d')!.getImageData(0, 0, pic.width, pic.height);
    this.frames = Array.from({ length: TURNS }, (_, i) => {
      const g = paper(20, 20);
      const a = (i / TURNS) * Math.PI * 2;
      const c = Math.cos(a);
      const s = Math.sin(a);
      for (let y = 0; y < 20; y++)
        for (let x = 0; x < 20; x++) {
          const u = x - 9.5;
          const v = y - 9.5;
          const p = Math.floor(u * c + v * s + pic.width / 2);
          const q = Math.floor(-u * s + v * c + pic.height / 2);
          if (p < 0 || q < 0 || p >= pic.width || q >= pic.height) continue;
          const o = (q * pic.width + p) * 4;
          if (!src.data[o + 3]) continue;
          g.fillStyle = `rgb(${src.data[o]} ${src.data[o + 1]} ${src.data[o + 2]})`;
          g.fillRect(x, y, 1, 1);
        }
      return g.canvas;
    });
    this.birds = [
      [2, 21],
      [-15.5, -9],
      [11, -7],
      [-3, 26],
    ].map((p, i) => {
      const [x, y] = lawn.cell(p);
      return { x, y, up: -1, way: i % 2 ? 1 : -1 };
    });
    this.cam = this.goal();
    if (lawn.left === 0) this.done = 9;
    else this.cutHere();
  }

  // ------------------------------------------------ the yard

  /** What lies around our lot: the neighbors' grass and the road. */
  private around(high: number) {
    const g = this.ground;
    const r = dice(5);
    g.fillStyle = '#5c8a50';
    g.fillRect(0, 0, this.road, high);
    for (let i = 0; i < (this.road * high) / 14; i++) {
      g.fillStyle = r() < 0.5 ? '#64945a' : '#557f4a';
      g.fillRect(Math.floor(r() * this.road), Math.floor(r() * high), 1, 2);
    }
    const y = TOP + this.lawn.h + 4;
    g.fillStyle = '#8b8583';
    g.fillRect(0, y, this.road, high - y);
    for (let i = 0; i < 500; i++) {
      g.fillStyle = r() < 0.5 ? '#958f8c' : '#807a79';
      g.fillRect(Math.floor(r() * this.road), y + 1 + Math.floor(r() * ROAD), 1, 1);
    }
    g.fillStyle = '#74706f';
    g.fillRect(0, y, this.road, 1);
  }
  /** The color of one cell of our lot. */
  private paint(q: number) {
    const {
      lawn: { kind, need, cut, w },
      px: { data },
    } = this;
    const k = kind[q];
    if (!k) return;
    const x = q % w;
    const y = Math.floor(q / w);
    const n = (Math.imul((x * 374761393 + y * 668265263) ^ 0x5bd1e995, 1274126177) >>> 8) & 1023;
    let c: number[];
    if (k === GRASS && need[q] && !cut[q]) {
      c = rgb(n > 1016 ? '#ffe04a' : n > 1012 ? '#f3f6ec' : LONG[(n + (y % 3 ? 0 : 1)) & 3]);
    } else {
      c = MOWN[cut[q]];
      const d = (n % 3) * 3 - 3;
      c = [c[0] + d, c[1] + d, c[2] + d];
    }
    const o = q * 4;
    data[o] = c[0];
    data[o + 1] = c[1];
    data[o + 2] = c[2];
    data[o + 3] = 255;
    const b = this.dirty;
    if (x < b[0]) b[0] = x;
    if (y < b[1]) b[1] = y;
    if (x > b[2]) b[2] = x;
    if (y > b[3]) b[3] = y;
  }
  private flush(all = false) {
    const [a, b, c, d] = all ? [0, 0, this.lawn.w - 1, this.lawn.h - 1] : this.dirty;
    if (c < a) return;
    this.ground.putImageData(this.px, this.mx, TOP, a, b, c - a + 1, d - b + 1);
    this.dirty = [1e9, 1e9, -1, -1];
  }
  /** Everything that stands or lies on the grass. */
  private things(high: number) {
    const { lawn, mx } = this;
    const g = paper(this.road, high);
    const r = dice(11);
    const at = (p: number[]) => {
      const [x, y] = lawn.cell(p);
      return [x + mx, y + TOP];
    };
    // Hard edges, pixel by pixel, with a color for every spot
    const area = (outline: number[][], color: (x: number, y: number) => string, dx = 0, dy = 0) => {
      const q = outline.map(at);
      const X = q.map(p => p[0]);
      const Y = q.map(p => p[1]);
      for (let y = Math.floor(Math.min(...Y)); y < Math.max(...Y); y++)
        for (let x = Math.floor(Math.min(...X)); x < Math.max(...X); x++)
          if (inside(q, x + 0.5, y + 0.5)) {
            g.fillStyle = color(x, y);
            g.fillRect(x + dx, y + dy, 1, 1);
          }
    };
    const pick =
      (...c: string[]) =>
      () =>
        c[Math.floor(r() * c.length)];
    const shadow = (o: number[][]) => area(o, () => 'rgb(10 30 16 / 42%)', 2, 3);
    for (const { what, outline } of yard.paved)
      area(
        outline,
        what === 'asphalt'
          ? pick('#5a5b5f', '#5e5f63', '#56575b', '#5a5b5f')
          : what === 'gravel'
            ? pick('#a5a29c', '#8f8c87', '#b5b2ab')
            : what === 'brick'
              ? (x, y) => ((x + y) % 4 < 2 === ((x - y) & 3) < 2 ? '#a88377' : '#94908c')
              : (x, y) => (x % 4 === 0 || y % 4 === 0 ? '#aaa59b' : '#c5c0b5'),
      );
    for (const b of yard.beds) {
      area(b, pick('#54402f', '#4a3729', '#5d4735', '#503c2d'));
    }
    area(yard.step, (x, y) => {
      const q = (y - TOP) * lawn.w + x - mx;
      return lawn.need[q] ? 'rgb(0 0 0 / 0%)' : '#7eb852';
    });
    {
      const q = yard.step.map(at);
      for (let y = 0; y < high; y++)
        for (let x = 0; x < this.road; x++)
          if (inside(q, x + 0.5, y + 0.5) && lawn.kind[(y - TOP) * lawn.w + x - mx] === GRASS) g.clearRect(x, y, 1, 1);
    } // grass again, over the beds
    // Flowers in the beds, but not under things
    for (const b of yard.beds) {
      const q = b.map(at);
      const X = q.map(p => p[0]);
      const Y = q.map(p => p[1]);
      const n = ((Math.max(...X) - Math.min(...X)) * (Math.max(...Y) - Math.min(...Y))) / 34;
      for (let i = 0; i < n; i++) {
        const x = Math.min(...X) + r() * (Math.max(...X) - Math.min(...X));
        const y = Math.min(...Y) + r() * (Math.max(...Y) - Math.min(...Y));
        if (!inside(q, x, y) || lawn.kind[Math.floor(y - TOP) * lawn.w + Math.floor(x) - mx] === GRASS) continue;
        leaves(g, x, y, 1.6 + r(), LEAFY, r);
        if (r() < 0.5) {
          g.fillStyle = BLOOM[Math.floor(r() * 4)];
          g.fillRect(Math.round(x), Math.round(y), 1, 1);
        }
      }
    }
    area(yard.play, pick('#c49a66', '#b58a58', '#d0a878'));
    {
      const { at: c, turn, wide: w, deep: d } = yard.swing;
      const a = (turn * Math.PI) / 180;
      const spot = (u: number, v: number) =>
        at([c[0] + Math.cos(a) * u - Math.sin(a) * v, c[1] + Math.sin(a) * u + Math.cos(a) * v]);
      const line = (p: number[], q: number[], color: string, t = 1) => {
        const n = Math.ceil(Math.hypot(q[0] - p[0], q[1] - p[1]));
        g.fillStyle = color;
        for (let i = 0; i <= n; i++)
          g.fillRect(Math.round(p[0] + ((q[0] - p[0]) * i) / n), Math.round(p[1] + ((q[1] - p[1]) * i) / n), t, t);
      };
      for (const e of [-w / 2, w / 2]) line(spot(e, -d / 2), spot(e, d / 2), '#7a5533');
      line(spot(-w / 2 - 0.2, 0), spot(w / 2 + 0.2, 0), '#93683f', 2);
      ['#2f62b8', '#e0b83a', '#c23b33'].forEach((color, i) => {
        const [x, y] = spot(-1.6 + i * 1.6, 0.45);
        g.fillStyle = color;
        g.fillRect(Math.round(x), Math.round(y), 2, 4);
      });
    }
    for (const d of yard.deck) shadow(d);
    area(yard.deck[1], x => (x % 3 ? '#a3a8ad' : '#83888d'));
    area(yard.deck[0], (_, y) => (y % 3 ? '#9ba0a6' : '#7c8187'));
    area(yard.gazebo, (x, y) => ((x + y) % 5 ? '#33373b' : '#42474c'));
    {
      const [x, y] = at(yard.umbrella);
      for (let b = -7; b <= 7; b++)
        for (let a = -7; a <= 7; a++)
          if (a * a + b * b < 50) {
            g.fillStyle = Math.floor((Math.atan2(b, a) + Math.PI) / (Math.PI / 4)) % 2 ? '#c4322d' : '#d9463d';
            g.fillRect(Math.round(x + a), Math.round(y + b), 1, 1);
          }
    }
    for (const b of yard.raised) {
      shadow(b);
      area(b, () => '#3f6b4c');
      const [[x0, y0], , [x1, y1]] = b.map(at);
      g.fillStyle = '#4a3729';
      g.fillRect(Math.round(x0) + 1, Math.round(y1) + 1, Math.round(x1 - x0) - 2, Math.round(y0 - y1) - 2);
      for (let y = Math.round(y1) + 2; y < y0 - 2; y += 3)
        for (let x = Math.round(x0) + 2; x < x1 - 1; x += 2) {
          g.fillStyle = (x + y) % 5 ? '#6cbf4f' : '#e0503c';
          g.fillRect(x, y, 1, 2);
        }
    }
    const tiles: Record<string, [string, string]> = {
      front: ['#6a6058', '#5c534c'],
      back: ['#5a524b', '#4e4741'],
      left: ['#645a53', '#574e48'],
      right: ['#544c46', '#48413c'],
    };
    const roof = (outline: number[][], falls: string) =>
      area(outline, (x, y) => {
        const along = falls === 'left' || falls === 'right' ? x : y;
        return along % 4 === 0 ? '#443d38' : tiles[falls][(x * 3 + Math.floor(along / 4) * 5) % 7 < 3 ? 0 : 1];
      });
    for (const { outline } of yard.roofs) shadow(outline);
    shadow(yard.shed);
    for (const { outline, falls } of yard.roofs) roof(outline, falls);
    area(yard.skylight, (x, y) => ((x - y) % 6 ? '#8fc0d8' : '#cfe8f2'));
    area(yard.chimney, (x, y) => ((x + y) % 2 ? '#9c4a3c' : '#86402f'));
    {
      const [a, , c] = yard.shed;
      const my = (a[1] + c[1]) / 2;
      roof(
        [
          [a[0], a[1]],
          [c[0], a[1]],
          [c[0], my],
          [a[0], my],
        ],
        'front',
      );
      roof(
        [
          [a[0], my],
          [c[0], my],
          [c[0], c[1]],
          [a[0], c[1]],
        ],
        'back',
      );
      area(yard.ramp, (_, y) => (y % 3 ? '#c09a68' : '#a27f52'));
    }
    {
      const [x, y] = at(yard.post);
      g.fillStyle = '#f2efe6';
      g.fillRect(Math.round(x) - 1, Math.round(y) - 2, 3, 4);
      g.fillStyle = '#b8b3a6';
      g.fillRect(Math.round(x) - 1, Math.round(y) + 2, 3, 1);
    }
    // Trees where the mower drives, shrubs, and the dark woods at the back
    const roofed = (p: number[]) => yard.roofs.some(o => inside(o.outline, p[0], p[1]));
    for (const t of [...yard.shrubs, ...yard.trees]) {
      if (roofed(t.at)) continue;
      const [x, y] = at(t.at);
      const R = stout(t) * FINE;
      g.fillStyle = 'rgb(10 30 16 / 34%)';
      for (let b = -R; b < R; b++) {
        const n = Math.sqrt(R * R - b * b);
        g.fillRect(Math.round(x - n + 2), Math.round(y + b + 3), Math.round(n * 2), 1);
      }
      leaves(g, x, y, R, t.dark ? DARK : LEAFY, r);
    }
    const line = [
      [-1e3, 1e3],
      ...yard.woods.map((p, i) => (i ? (i === yard.woods.length - 1 ? [1e3, p[1]] : p) : [-1e3, p[1]])),
      [1e3, 1e3],
    ].map(at);
    for (let y = -4; y < 120; y += 7)
      for (let x = -4; x < this.road + 8; x += 8) {
        const u = x + r() * 7;
        const v = y + r() * 6;
        if (inside(line, u, v + 5)) {
          g.fillStyle = 'rgb(10 30 16 / 40%)';
          g.fillRect(Math.round(u) - 5, Math.round(v) + 5, 11, 3);
          leaves(g, u, v, 6 + r() * 3, r() < 0.3 ? DARK : ['#1f4f29', '#2d6b32', '#4a8c41'], r);
        }
      }
    return g.canvas;
  }
  /** Loose shade below the tall trees of the lawn. */
  private shade(high: number) {
    const { lawn, mx } = this;
    const g = paper(this.road, high);
    g.fillStyle = 'rgb(12 44 30 / 20%)';
    for (const t of yard.trees) {
      if (t.crown < 4) continue;
      const [x, y] = lawn.cell(t.at);
      const R = t.crown * 0.42 * FINE;
      const cx = x + mx + 5;
      const cy = y + TOP + 7;
      for (let b = -R; b < R; b++)
        for (let a = -R; a < R; a++) {
          const d = Math.hypot(a, b) / R + Math.sin(a * 0.9 + b * 0.5) * 0.08 + Math.sin(b * 1.1 - a * 0.4) * 0.08;
          if (d < 0.95) {
            const q = (Math.floor(cy + b) - TOP) * lawn.w + Math.floor(cx + a) - mx;
            const k = lawn.kind[q];
            if (k === GRASS || k === PAVED) g.fillRect(Math.floor(cx + a), Math.floor(cy + b), 1, 1);
          }
        }
    }
    return g.canvas;
  }
  /** The little map at the side: dark is still to do. */
  private small() {
    const { lawn, mini: g } = this;
    const { width: w, height: h } = g.canvas;
    const d = g.createImageData(w, h);
    for (let y = 0; y < h; y++)
      for (let x = 0; x < w; x++) {
        const q = Math.min(lawn.h - 1, y * 3 + 1) * lawn.w + Math.min(lawn.w - 1, x * 3 + 1);
        const k = lawn.kind[q];
        const c = !k
          ? null
          : lawn.need[q]
            ? lawn.cut[q]
              ? [160, 212, 104]
              : [44, 104, 44]
            : k === GRASS
              ? [126, 184, 82]
              : k === PAVED
                ? [130, 130, 134]
                : [84, 70, 62];
        if (c) d.data.set([...c, 255], (y * w + x) * 4);
      }
    g.putImageData(d, 0, 0);
  }

  // ------------------------------------------------ driving

  private goal() {
    return Math.min(
      Math.max(0, this.y + TOP - this.s.canvas.height / 2),
      this.ground.canvas.height - this.s.canvas.height,
    );
  }
  private change = (q: number) => this.paint(q);
  private cutHere() {
    const a = ((this.a % (Math.PI * 2)) + Math.PI * 2) % (Math.PI * 2);
    const how = [1, 3, 2, 4][Math.round(a / (Math.PI / 2)) % 4];
    const n = this.lawn.mow(this.x, this.y, how, this.change);
    this.fell += n;
    return n;
  }
  get button() {
    return this.done > 1 ? 'Again' : '';
  }
  press(what: string) {
    if (what === 'go' && this.done > 1) {
      kept = null;
      this.lawn = new Lawn(yard);
      this.time = 0;
      this.done = -1;
      this.moved = false;
      const [x, y] = this.lawn.cell(yard.start);
      this.x = x;
      this.y = y;
      this.a = Math.PI / 2;
      this.speed = 0;
      this.lead = null;
      for (let q = 0; q < this.lawn.kind.length; q++) this.paint(q);
      this.flush(true);
      this.small();
      this.cutHere();
    }
  }
  tick(dt: number, pad: Pad) {
    const { lawn, kit } = this;
    this.age += dt;
    this.hum ??= kit.chip.hum('sawtooth');
    if (this.done >= 0) {
      this.done += dt;
      this.hum?.(46, 0.25);
      this.cam += (this.goal() - this.cam) * Math.min(1, dt * 4);
      this.fly(dt);
      return true;
    }
    const push = Math.hypot(pad.x, pad.y);
    const to = push > 0.15 ? Math.atan2(pad.x, pad.y) : this.a;
    const off = Math.atan2(Math.sin(to - this.a), Math.cos(to - this.a));
    this.a += Math.sign(off) * Math.min(Math.abs(off), dt * 8.5);
    const want =
      push > 0.15 ? SPEED * Math.min(1, push) * Math.max(0.25, Math.cos(Math.min(Math.abs(off), Math.PI / 2))) : 0;
    this.speed += (want - this.speed) * Math.min(1, dt * 9);
    if (push > 0.15) this.moved = true;
    if (this.moved) this.time += dt;
    let n = 0;
    for (let far = this.speed * dt; far > 0.01; far -= 1) {
      const s = Math.min(1, far);
      const dx = Math.sin(this.a) * s;
      const dy = -Math.cos(this.a) * s;
      if (lawn.fits(this.x + dx, this.y + dy)) {
        this.x += dx;
        this.y += dy;
      } else if (Math.abs(dx) > 0.1 && lawn.fits(this.x + dx, this.y)) this.x += dx;
      else if (Math.abs(dy) > 0.1 && lawn.fits(this.x, this.y + dy)) this.y += dy;
      else {
        let slid = false;
        for (const k of [1, -1, 2, -2, 3, -3]) {
          const u = dy ? k * Math.sign(1) : 0;
          const v = dx ? k : 0;
          if (
            Math.abs(dy) > Math.abs(dx)
              ? lawn.fits(this.x + u, this.y + dy) && lawn.fits(this.x + Math.sign(u), this.y)
              : lawn.fits(this.x + dx, this.y + v) && lawn.fits(this.x, this.y + Math.sign(v))
          ) {
            if (Math.abs(dy) > Math.abs(dx)) this.x += Math.sign(u) * 0.6;
            else this.y += Math.sign(v) * 0.6;
            slid = true;
            break;
          }
        }
        if (!slid) {
          this.speed *= 0.5;
          break;
        }
      }
      n += this.cutHere();
    }
    this.hum?.(52 + (this.speed / SPEED) * 34 + (n ? -5 : 0), 0.45 + (this.speed / SPEED) * 0.35 + (n ? 0.35 : 0));
    if (n && !kit.calm && this.bits.length < 60)
      for (let i = 0; i < 2; i++) {
        const a = this.a + Math.PI / 2 + (Math.random() - 0.5);
        this.bits.push({
          x: this.x + Math.sin(a) * 5,
          y: this.y - Math.cos(a) * 5,
          vx: Math.sin(a) * 26,
          vy: -Math.cos(a) * 26,
          left: 0.25 + Math.random() * 0.25,
          c: i ? '#8ccf5a' : '#4d9340',
        });
      }
    this.wait -= dt;
    if (this.wait <= 0) {
      this.wait = 0.5;
      if (this.fell) {
        this.fell = 0;
        lawn.tidy(lawn.left < lawn.total * 0.004 ? 1e9 : TUFT, 1, this.change);
        this.small();
      }
      this.lead = lawn.left && lawn.left < lawn.total * 0.12 ? lawn.nearest(this.x, this.y) : null;
      if (!lawn.left) {
        this.done = 0;
        this.lead = null;
        this.record();
        kit.chip.tune([392, 494, 587, 784, 587, 784, 988], 0.13, { shape: 'triangle' });
      }
    }
    this.flush();
    this.cam += (this.goal() - this.cam) * Math.min(1, dt * 6);
    this.fly(dt);
    kept = { lawn, x: this.x, y: this.y, a: this.a, time: this.time };
    return true;
  }
  private record() {
    const best = this.kit.best.get();
    const t = Math.max(1, Math.floor(this.time));
    this.again = best !== null && t >= best ? 1 : 0;
    this.kit.best.set(t);
  }
  /** Clippings, and the birds that make way. */
  private fly(dt: number) {
    for (const b of this.bits) {
      b.x += b.vx * dt;
      b.y += b.vy * dt;
      b.left -= dt;
    }
    this.bits = this.bits.filter(b => b.left > 0);
    for (const b of this.birds) {
      if (b.up < 0) {
        if (Math.hypot(b.x - this.x, b.y - this.y) < 30) {
          b.up = 0;
          b.way = b.x < this.x ? -1 : 1;
          this.kit.chip.tone(2300, 0.07, { to: 3100, shape: 'sine', loud: 0.4 });
          this.kit.chip.tone(2600, 0.06, { to: 3300, shape: 'sine', loud: 0.3, wait: 0.1 });
        }
      } else {
        b.up += dt;
        b.x += b.way * 60 * dt;
        b.y -= 46 * dt;
      }
    }
    this.birds = this.birds.filter(b => b.up < 5);
  }

  // ------------------------------------------------ the picture

  draw(out: CanvasRenderingContext2D) {
    const { s: g, lawn, mx, road } = this;
    const { height: h } = g.canvas;
    const cam = Math.round(this.cam);
    const at = (x: number, y: number) => [Math.round(x + mx), Math.round(y + TOP - cam)];
    for (const c of [this.ground.canvas, this.over, this.fixed]) g.drawImage(c, 0, cam, road, h, 0, 0, road, h);
    const [x, y] = at(this.x, this.y);
    const turn = ((Math.round((this.a / (Math.PI * 2)) * TURNS) % TURNS) + TURNS) % TURNS;
    g.fillStyle = 'rgb(8 26 12 / 35%)';
    g.beginPath();
    g.arc(x + 1, y + 2, 7, 0, 7);
    g.fill();
    g.drawImage(
      this.frames[turn],
      x - 10,
      y - 10 + (this.speed > 4 && Math.floor(this.age * 14) % 2 && !this.kit.calm ? 1 : 0),
    );
    for (const b of this.bits) {
      const [u, v] = at(b.x, b.y);
      g.fillStyle = b.c;
      g.fillRect(u, v, 1, 1);
    }
    for (const b of this.birds) {
      const [u, v] = at(b.x, b.y);
      const hop = b.up < 0 ? +(Math.sin(this.age * 1.7 + b.x) > 0.8) : 0;
      g.fillStyle = 'rgb(8 26 12 / 30%)';
      g.fillRect(u - 1, v + 2 + Math.round(Math.max(0, b.up) * 14), 4, 1);
      g.fillStyle = '#5a4a40';
      g.fillRect(u - 1, v - hop, 4, 2);
      g.fillRect(u + (b.way > 0 ? 3 : -2), v - 1 - hop, 1, 2);
      g.fillStyle = '#d9703c';
      g.fillRect(u + (b.way > 0 ? 2 : -1), v + 1 - hop, 2, 1);
      if (b.up >= 0) {
        g.fillStyle = '#7a685c';
        if (Math.floor(b.up * 14) % 2) g.fillRect(u, v - 3, 2, 3);
        else g.fillRect(u, v + 2, 2, 2);
      }
    }
    if (this.lead) {
      const [tx, ty] = at(...this.lead);
      const a = Math.atan2(ty - y, tx - x);
      const far = Math.hypot(tx - x, ty - y);
      if (far > 14) {
        const p = 17 + Math.sin(this.age * 6) * 1.5;
        const u = x + Math.cos(a) * p;
        const v = y + Math.sin(a) * p;
        for (const [r, c] of [
          [5, '#2a2412'],
          [4, '#ffe04a'],
        ] as [number, string][]) {
          g.fillStyle = c;
          g.beginPath();
          g.moveTo(u + Math.cos(a) * r, v + Math.sin(a) * r);
          g.lineTo(u + Math.cos(a + 2.5) * r, v + Math.sin(a + 2.5) * r);
          g.lineTo(u + Math.cos(a - 2.5) * r, v + Math.sin(a - 2.5) * r);
          g.fill();
        }
      }
    }
    // The side: how much is done, the time, and the map
    g.fillStyle = '#1e3328';
    g.fillRect(road, 0, PANEL, h);
    g.fillStyle = '#3c5c46';
    g.fillRect(road, 0, 1, h);
    const px = road + 10;
    const done = lawn.left ? Math.min(99, Math.floor((1 - lawn.left / lawn.total) * 100)) : 100;
    const best = this.kit.best.get();
    write(g, `${done}%`, px, 9, '#ffe2b2', { size: 4 });
    if (done < 100) write(g, 'mown', px + wide(`${done}%`, 4) + 6, 24, '#b9cdb8');
    write(g, clock(this.time), px, 38, '#fff', { size: 2 });
    if (best !== null) write(g, `Best ${clock(best)}`, px, 53, '#b9cdb8');
    const m = this.mini.canvas;
    const ux = road + Math.floor((PANEL - m.width) / 2);
    const uy = h - m.height - 9;
    g.drawImage(m, ux, uy);
    if (Math.floor(this.age * 3) % 3 || this.kit.calm) {
      g.fillStyle = '#20242a';
      g.fillRect(ux + Math.round(this.x / 3) - 2, uy + Math.round(this.y / 3) - 2, 5, 5);
      g.fillStyle = '#ffd23c';
      g.fillRect(ux + Math.round(this.x / 3) - 1, uy + Math.round(this.y / 3) - 1, 3, 3);
    }
    const sign = (big: string, small: string) => {
      const half = Math.max(wide(big, 3), wide(small)) / 2 + 12;
      const cx = Math.round(road / 2);
      const cy = y > h / 2 ? 26 : h - 64;
      g.fillStyle = 'rgb(20 32 22 / 88%)';
      g.fillRect(Math.round(cx - half), cy, Math.round(half * 2), 44);
      write(g, big, cx, cy + 8, '#ffe2b2', { size: 3, at: 'middle' });
      write(g, small, cx, cy + 32, '#fff', { at: 'middle' });
    };
    if (!this.moved) sign('Mow My Lawn', this.kit.touch ? 'Push the stick to drive' : 'Drive with the arrow keys');
    else if (this.done > 0.6)
      sign(
        this.again ? 'All mown' : 'All mown, best time',
        `${clock(this.time)}.  ${this.kit.touch ? 'Tap Again' : 'E to let it grow back'}`,
      );
    out.imageSmoothingEnabled = false;
    out.drawImage(g.canvas, 0, 0, this.kit.w, this.kit.h);
  }
}
export const start = (kit: Kit) => new Mowing(kit);
