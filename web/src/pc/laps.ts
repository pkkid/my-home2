// Hot Laps on the PC of bedroom B: small cars seen from above, four laps, three neighbors. Sliding through a bend fills the turbo, oil spins a car around,
// and three wrenches buy a better part between two races. All rules are in laps-rules.ts.
import { dice, paper, wide, write, type Game, type Kit, type Pad } from './kit';
import {
  COST,
  DEEP,
  FULL,
  HALF,
  LAPS,
  PARTS,
  PLANS,
  Race,
  RIVALS,
  Season,
  TRIES,
  WIDE,
  type Car,
  type News,
  type Parts,
  type Way,
} from './laps-rules';

const STEP = 1 / 120;
const BAR = 50; // pixels at the top for lap, place, and the rest
const PAINT = ['#e23b2e', '#f2b632', '#3f8fe0', '#8a5bd0'];
const DARK = ['#a3221a', '#b57d12', '#24609e', '#5c3795'];
const NAMES = ['You', ...RIVALS];
const PLACES = ['1st', '2nd', '3rd', '4th'];
const SAYS = ['Holds in bends', 'Faster', 'Lasts longer'];
const KEYS = ['tires', 'engine', 'turbo'] as const satisfies (keyof Parts)[];
type G = CanvasRenderingContext2D;
interface Bit {
  x: number;
  y: number;
  vx: number;
  vy: number;
  left: number;
  life: number;
  size: number;
  grow: number;
  color: string;
}
interface Scene {
  ground: HTMLCanvasElement;
  bridge: HTMLCanvasElement | null;
  dark: HTMLCanvasElement | null;
}

export class Laps implements Game {
  readonly steers = true;
  readonly hints: [string, string][];
  state: 'title' | 'race' | 'result' | 'garage' | 'over' = 'title';
  season = new Season(Math.random);
  /** The race on the screen. Behind the title everybody drives alone. */
  race: Race;
  private scene!: Scene;
  /** How many pixels one of the rules is, and where the field begins. */
  private s: number;
  private ox: number;
  private oy: number;
  private cars: HTMLCanvasElement[];
  private beam: HTMLCanvasElement;
  private night: G;
  private bits: Bit[] = [];
  private marks: ([number, number] | null)[][] = Array.from({ length: 4 }, () => [null, null]);
  private pops: { x: number; y: number; text: string; color: string; left: number }[] = [];
  private rest = 0;
  private age = 0;
  private wait = 0;
  private at = 3;
  private good = false;
  private won = 0;
  private best: number;
  private record = false;
  private shake = 0;
  private hum: ReturnType<Kit['chip']['hum']> = null;
  private squeal = 0;

  constructor(private kit: Kit) {
    this.hints = kit.touch
      ? []
      : [
          ['W', 'Gas'],
          ['A D', 'Steer'],
          ['S', 'Brake'],
          ['Space', 'Turbo'],
        ];
    this.s = Math.min(kit.w / WIDE, (kit.h - BAR) / DEEP);
    this.ox = (kit.w - WIDE * this.s) / 2;
    this.oy = BAR + (kit.h - BAR - DEEP * this.s) / 2;
    this.cars = PAINT.map((_, i) => this.body(i));
    this.beam = this.light();
    this.night = paper(Math.ceil(kit.w / 2), Math.ceil(kit.h / 2));
    this.best = kit.best.get() ?? 0;
    this.race = new Race(PLANS[2], { tires: 1, engine: 0, turbo: 0 }, 2, Math.random);
    this.race.time = -0.01;
    this.paint();
  }

  // ------------------------------------------------ what a race looks like before anybody drives

  /** Draws in the lengths of the rules. */
  private field(g: G) {
    g.setTransform(this.s, 0, 0, this.s, this.ox, this.oy);
    g.imageSmoothingEnabled = true;
  }
  private trace(g: G, w: Way, closed: boolean, from = 0, to = w.n - 1, off?: ArrayLike<number> | number) {
    g.beginPath();
    for (let i = from; i <= to; i++) {
      const o = off === undefined ? 0 : typeof off === 'number' ? off : off[i];
      g.lineTo(w.x[i] - w.ty[i] * o, w.y[i] + w.tx[i] * o);
    }
    if (closed) g.closePath();
  }
  /** The road itself, or the part of it that is a bridge. */
  private road(g: G, w: Way, closed: boolean, from = 0, to = w.n - 1) {
    const { line } = this.race.track;
    const { rain } = this.race.track.plan;
    g.lineJoin = 'round';
    g.lineCap = 'butt';
    this.trace(g, w, closed, from, to);
    g.strokeStyle = rain ? '#474b57' : '#56575e';
    g.lineWidth = HALF * 2;
    g.stroke();
    this.trace(g, w, closed, from, to, line);
    g.strokeStyle = 'rgb(20 20 26 / 16%)';
    g.lineWidth = 11;
    g.stroke();
    this.trace(g, w, closed, from, to);
    g.setLineDash([7, 9]);
    g.strokeStyle = 'rgb(255 255 255 / 26%)';
    g.lineWidth = 0.9;
    g.stroke();
    g.setLineDash([]);
  }
  private paint() {
    const { kit, race } = this;
    const { track } = race;
    const { main: m, cut, plan } = track;
    const r = dice(plan.name.length * 977 + plan.points[0][0]);
    const g = paper(kit.w, kit.h);
    g.fillStyle = plan.rain ? '#4f8a4a' : '#62a850';
    g.fillRect(0, 0, kit.w, kit.h);
    g.fillStyle = 'rgb(255 255 255 / 6%)';
    for (let x = -kit.h; x < kit.w; x += 64) {
      g.beginPath();
      g.moveTo(x, kit.h);
      g.lineTo(x + kit.h, 0);
      g.lineTo(x + kit.h + 32, 0);
      g.lineTo(x + 32, kit.h);
      g.fill();
    }
    this.field(g);
    const left = -this.ox / this.s;
    const all = kit.w / this.s;
    for (let i = 0; i < 900; i++) {
      g.fillStyle = r() < 0.5 ? 'rgb(30 80 30 / 22%)' : 'rgb(190 230 130 / 20%)';
      g.fillRect(left + r() * all, r() * (DEEP + 8) - 4, 0.8, 1.6);
    }
    if (plan.pond) this.pond(g, plan.pond);
    if (cut) {
      this.trace(g, cut, false);
      g.lineCap = 'butt';
      g.strokeStyle = '#8c6c42';
      g.lineWidth = 27;
      g.stroke();
      g.strokeStyle = '#b8935f';
      g.lineWidth = 23;
      g.stroke();
      for (let i = 0; i < 160; i++) {
        const k = Math.floor(r() * cut.n);
        const o = (r() * 2 - 1) * 10;
        g.fillStyle = r() < 0.5 ? 'rgb(90 62 30 / 35%)' : 'rgb(240 214 160 / 35%)';
        g.fillRect(cut.x[k] - cut.ty[k] * o, cut.y[k] + cut.tx[k] * o, 1.4, 1);
      }
    }
    // Curbs, then the road over them
    this.trace(g, m, true);
    g.lineJoin = 'round';
    g.strokeStyle = 'rgb(20 40 20 / 30%)';
    g.lineWidth = HALF * 2 + 10;
    g.stroke();
    g.strokeStyle = '#f0ece2';
    g.lineWidth = HALF * 2 + 6;
    g.stroke();
    g.setLineDash([7, 7]);
    g.strokeStyle = '#cf3d33';
    g.stroke();
    g.setLineDash([]);
    if (cut) {
      // No curb where the shortcut leaves and comes back
      g.save();
      this.trace(g, cut, false);
      g.strokeStyle = '#b8935f';
      g.lineWidth = 22;
      g.stroke();
      g.restore();
    }
    this.road(g, m, true);
    for (let i = 0; i < 1500; i++) {
      const k = Math.floor(r() * m.n);
      const [x, y] = track.spot(k, (r() * 2 - 1) * (HALF - 1));
      g.fillStyle = r() < 0.5 ? 'rgb(255 255 255 / 7%)' : 'rgb(0 0 0 / 10%)';
      g.fillRect(x, y, 1, 1);
    }
    this.lines(g);
    this.grown(g, r);
    this.scene = { ground: g.canvas, bridge: plan.high ? this.bridge() : null, dark: plan.night ? this.dusk(r) : null };
    this.bits = [];
    this.pops = [];
    for (const w of this.marks) w.fill(null);
  }
  /** The start, the places on it, and the ramps. */
  private lines(g: G) {
    const { track } = this.race;
    const m = track.main;
    const turn = (i: number, f: () => void) => {
      g.save();
      g.translate(m.x[i], m.y[i]);
      g.rotate(Math.atan2(m.ty[i], m.tx[i]));
      f();
      g.restore();
    };
    turn(0, () => {
      for (let a = 0; a < 2; a++)
        for (let b = 0; b < 10; b++) {
          g.fillStyle = (a + b) % 2 ? '#f4f1ea' : '#1c1d22';
          g.fillRect(a * 3 - 1, b * 3.8 - 19, 3, 3.8);
        }
    });
    g.strokeStyle = 'rgb(255 255 255 / 55%)';
    g.lineWidth = 0.9;
    for (let p = 0; p < 4; p++)
      turn((m.n - 5 - p * 5) % m.n, () => {
        const y = p % 2 ? 8 : -8;
        g.beginPath();
        g.moveTo(5, y - 6);
        g.lineTo(9, y - 6);
        g.lineTo(9, y + 6);
        g.lineTo(5, y + 6);
        g.stroke();
      });
    for (const q of track.ramps)
      turn(q, () => {
        g.fillStyle = 'rgb(0 0 0 / 35%)';
        g.fillRect(-3, -12, 19, 27);
        const c = g.createLinearGradient(-4, 0, 14, 0);
        c.addColorStop(0, '#a8702e');
        c.addColorStop(1, '#f0c070');
        g.fillStyle = c;
        g.fillRect(-4, -13, 18, 26);
        g.strokeStyle = '#fff3d0';
        g.lineWidth = 2;
        for (const x of [0, 6]) {
          g.beginPath();
          g.moveTo(x - 1, -8);
          g.lineTo(x + 4, 0);
          g.lineTo(x - 1, 8);
          g.stroke();
        }
      });
  }
  private bridge() {
    const { track } = this.race;
    const m = track.main;
    const g = paper(this.kit.w, this.kit.h);
    this.field(g);
    let from = 0;
    while (!track.high(from)) from++;
    let to = from;
    while (track.high(to + 1)) to++;
    g.lineCap = 'butt';
    g.save();
    g.translate(3, 5);
    this.trace(g, m, false, from + 2, to - 2);
    g.strokeStyle = 'rgb(0 0 0 / 32%)';
    g.lineWidth = HALF * 2 + 6;
    g.stroke();
    g.restore();
    this.trace(g, m, false, from, to);
    g.strokeStyle = '#d8d3c6';
    g.lineWidth = HALF * 2 + 7;
    g.stroke();
    g.strokeStyle = '#8d897e';
    g.lineWidth = HALF * 2 + 2;
    g.stroke();
    this.road(g, m, false, from, to);
    return g.canvas;
  }
  private pond(g: G, [x, y, w, h]: [number, number, number, number]) {
    for (const [color, more] of [
      ['#c9b283', 5],
      ['#3f86a8', 0],
      ['#5aa5c4', -7],
    ] as const) {
      g.fillStyle = color;
      g.beginPath();
      g.ellipse(x, y, w + more, h + more, 0, 0, 7);
      g.fill();
    }
    g.strokeStyle = 'rgb(255 255 255 / 35%)';
    g.lineWidth = 0.8;
    for (const [a, b, l] of [
      [-60, -8, 16],
      [-20, 12, 22],
      [40, -10, 18],
      [66, 6, 12],
    ]) {
      g.beginPath();
      g.moveTo(x + a, y + b);
      g.quadraticCurveTo(x + a + l / 2, y + b - 3, x + a + l, y + b);
      g.stroke();
    }
  }
  /** Houses, trees, and flowers, wherever the road leaves room for them. */
  private grown(g: G, r: () => number) {
    const { main: m, cut, plan } = this.race.track;
    const there: [number, number, number][] = [];
    const edge = this.ox / this.s;
    const room = (x: number, y: number, size: number) => {
      for (let i = 0; i < m.n; i += 2) if (Math.hypot(m.x[i] - x, m.y[i] - y) < HALF + 5 + size) return false;
      if (cut) for (let i = 0; i < cut.n; i += 2) if (Math.hypot(cut.x[i] - x, cut.y[i] - y) < 15 + size) return false;
      if (
        plan.pond &&
        Math.hypot((plan.pond[0] - x) / (plan.pond[2] + size + 5), (plan.pond[1] - y) / (plan.pond[3] + size + 5)) < 1
      )
        return false;
      return there.every(t => Math.hypot(t[0] - x, t[1] - y) > t[2] + size);
    };
    const put = (tries: number, size: () => number, draw: (x: number, y: number, s: number) => void) => {
      for (let i = 0; i < tries; i++) {
        const s = size();
        const x = -edge + r() * (WIDE + edge * 2);
        const y = 4 + r() * (DEEP - 6);
        if (!room(x, y, s)) continue;
        there.push([x, y, s]);
        draw(x, y, s);
      }
    };
    const roofs = ['#a9553f', '#6d7480', '#8a6a4c', '#54768c'];
    put(
      130,
      () => 19,
      (x, y) => {
        const c = roofs[Math.floor(r() * roofs.length)];
        const turned = r() < 0.5;
        g.save();
        g.translate(x, y);
        if (turned) g.rotate(Math.PI / 2);
        g.fillStyle = 'rgb(0 0 0 / 28%)';
        g.fillRect(turned ? -11 : -13, turned ? -14 : -7, 30, 22);
        g.fillStyle = c;
        g.fillRect(-15, -11, 30, 22);
        g.fillStyle = 'rgb(255 255 255 / 16%)';
        g.fillRect(-15, -11, 30, 11);
        g.fillStyle = 'rgb(0 0 0 / 14%)';
        for (let k = -9; k < 11; k += 3) g.fillRect(-15, k, 30, 0.6);
        g.fillStyle = '#e8e2d4';
        g.fillRect(-15, -0.6, 30, 1.2);
        g.fillStyle = '#7a3b2e';
        g.fillRect(6, -8, 4, 4);
        g.restore();
      },
    );
    put(
      420,
      () => 5 + r() * 6,
      (x, y, s) => {
        const c = [
          ['#2f6b34', '#3f8a41', '#5aa850'],
          ['#3a6f2c', '#548f38', '#79b14a'],
          ['#a2607c', '#d487a2', '#f0b3c6'],
        ][r() < 0.12 ? 2 : r() < 0.5 ? 1 : 0];
        g.fillStyle = 'rgb(0 0 0 / 25%)';
        g.beginPath();
        g.arc(x + 2.5, y + 3.5, s, 0, 7);
        g.fill();
        for (let k = 0; k < 3; k++) {
          g.fillStyle = c[k];
          for (let j = 0; j < 6; j++) {
            const a = j + r();
            const d = s * (0.42 - k * 0.12);
            g.beginPath();
            g.arc(x + Math.cos(a) * d - k * s * 0.13, y + Math.sin(a) * d - k * s * 0.15, s * (0.62 - k * 0.17), 0, 7);
            g.fill();
          }
        }
      },
    );
    put(
      260,
      () => 2,
      (x, y) => {
        g.fillStyle = ['#fff6d8', '#ffd45a', '#f08aa8', '#c9a4f0'][Math.floor(r() * 4)];
        for (let k = 0; k < 4; k++) g.fillRect(x + r() * 5 - 2, y + r() * 5 - 2, 1.2, 1.2);
      },
    );
  }
  /** The dark of a night race, with holes under the street lights. */
  private dusk(r: () => number) {
    const m = this.race.track.main;
    const g = paper(this.night.canvas.width, this.night.canvas.height);
    g.fillStyle = 'rgb(8 12 40 / 74%)';
    g.fillRect(0, 0, g.canvas.width, g.canvas.height);
    g.setTransform(this.s / 2, 0, 0, this.s / 2, this.ox / 2, this.oy / 2);
    g.globalCompositeOperation = 'destination-out';
    for (let i = Math.floor(r() * 20); i < m.n; i += 42) {
      const [x, y] = this.race.track.spot(i, HALF + 2);
      const c = g.createRadialGradient(x, y, 2, x, y, 42);
      c.addColorStop(0, 'rgb(0 0 0 / 85%)');
      c.addColorStop(1, 'rgb(0 0 0 / 0%)');
      g.fillStyle = c;
      g.fillRect(x - 42, y - 42, 84, 84);
    }
    return g.canvas;
  }
  /** A car that looks to the right, four times as large as it is drawn. */
  private body(i: number) {
    const k = this.s * 2;
    const g = paper(Math.ceil(20 * k), Math.ceil(14 * k));
    g.setTransform(k, 0, 0, k, 10 * k, 7 * k);
    const box = (color: string, x: number, y: number, w: number, h: number, r = 0) => {
      g.fillStyle = color;
      g.beginPath();
      g.roundRect(x, y, w, h, r);
      g.fill();
    };
    for (const x of [-6.2, 3]) for (const y of [-5.2, 3.2]) box('#17181c', x, y, 3.6, 2, 0.6);
    box(DARK[i], -8, -4.4, 16, 8.8, 2.4);
    box(PAINT[i], -7.6, -3.9, 15.2, 7.4, 2.2);
    box('#ffffff', -7.6, -0.9, 15.2, 1.6);
    box('#1d2733', -3.6, -3.1, 7, 5.8, 1.5);
    box('#8fc4dc', 1.3, -2.6, 1.7, 4.8, 0.7);
    box(PAINT[i], -2.7, -2.5, 3.6, 4.6, 1);
    box('#ffffff', -2.7, -0.9, 3.6, 1.6);
    box(DARK[i], -8.6, -4.6, 1.8, 9.2, 0.6);
    box('#fff6c8', 6.5, -3.3, 1.3, 1.7, 0.5);
    box('#fff6c8', 6.5, 1.6, 1.3, 1.7, 0.5);
    return g.canvas;
  }
  /** What the lights of a car reach. */
  private light() {
    const g = paper(100, 80);
    const c = g.createRadialGradient(18, 40, 2, 18, 40, 80);
    c.addColorStop(0, 'rgb(255 244 200 / 100%)');
    c.addColorStop(0.4, 'rgb(255 244 200 / 62%)');
    c.addColorStop(1, 'rgb(255 244 200 / 0%)');
    g.fillStyle = c;
    g.beginPath();
    g.moveTo(14, 38);
    g.lineTo(100, 8);
    g.lineTo(100, 72);
    g.lineTo(14, 42);
    g.fill();
    const a = g.createRadialGradient(14, 40, 0, 14, 40, 14);
    a.addColorStop(0, 'rgb(255 244 200 / 80%)');
    a.addColorStop(1, 'rgb(255 244 200 / 0%)');
    g.fillStyle = a;
    g.fillRect(0, 26, 28, 28);
    return g.canvas;
  }

  // ------------------------------------------------ playing

  get button() {
    if (this.state === 'race') return 'Turbo';
    if (this.wait > 0) return '';
    if (this.state === 'garage') return this.at < 3 ? 'Buy' : 'Race';
    return this.state === 'over' ? 'Again' : 'Go';
  }
  press(what: string) {
    if (this.wait > 0) return;
    if (this.state === 'garage' && (what === 'left' || what === 'right')) {
      this.at = (this.at + (what === 'right' ? 1 : 3)) % 4;
      this.kit.chip.tone(440, 0.04, { loud: 0.6 });
    }
    if (what !== 'go') return;
    if (this.state === 'title' || this.state === 'over') {
      if (this.state === 'over') this.season = new Season(Math.random);
      this.record = false;
      this.begin();
    } else if (this.state === 'result') {
      if (this.season.over) this.close();
      else {
        this.state = 'garage';
        this.at = KEYS.some(k => this.season.can(k)) ? 0 : 3;
        this.wait = 0.25;
      }
    } else if (this.state === 'garage') this.choose();
  }
  point(x: number, y: number, what: 'move' | 'down' | 'up') {
    if (what !== 'down' || this.state === 'race') return;
    if (this.state !== 'garage') {
      this.press('go');
      return;
    }
    const i = this.boxes().findIndex(b => x > b[0] && x < b[0] + b[2] && y > b[1] && y < b[1] + b[3]);
    if (i < 0 || this.wait > 0) return;
    this.at = i;
    this.choose();
  }
  private choose() {
    const { chip } = this.kit;
    if (this.at === 3) {
      this.season.next();
      this.begin();
    } else if (this.season.buy(KEYS[this.at])) {
      chip.burst(0.12, { from: 5000, to: 900, loud: 0.8 });
      chip.tune([392, 523, 659], 0.07);
      if (!KEYS.some(k => this.season.can(k))) this.at = 3;
      this.wait = 0.2;
    } else chip.tone(130, 0.16, { to: 90 });
  }
  private begin() {
    this.race = this.season.race;
    this.state = 'race';
    this.rest = 0;
    this.shake = 0;
    this.paint();
  }
  private finish() {
    const { race, season, kit } = this;
    const place = race.order.indexOf(0);
    const was = season.score;
    this.good = season.settle();
    this.won = season.score - was;
    this.state = 'result';
    this.wait = 0.7;
    kit.chip.tune(this.good ? [523, 659, 784, 1047] : [330, 294, 247, 196], 0.12, { shape: 'triangle' });
    if (place !== 0 || kit.calm) return;
    for (let i = 0; i < 90; i++)
      this.bits.push({
        x: Math.random() * WIDE,
        y: -Math.random() * 60,
        vx: Math.random() * 20 - 10,
        vy: 50 + Math.random() * 50,
        left: 3.5,
        life: 3.5,
        size: 2.4,
        grow: 0,
        color: [...PAINT, '#ffffff'][i % 5],
      });
  }
  private close() {
    const { score } = this.season;
    this.state = 'over';
    this.wait = 1;
    if (!score) return;
    this.record = score > this.best;
    this.best = Math.max(this.best, score);
    this.kit.best.set(score);
  }

  tick(dt: number, pad: Pad) {
    const { race, state } = this;
    this.age += dt;
    this.wait = Math.max(0, this.wait - dt);
    this.shake = Math.max(0, this.shake - dt * 3);
    const quiet = state === 'title';
    if (state !== 'garage' && state !== 'over') {
      const { me } = race;
      this.rest = Math.min(0.1, this.rest + dt);
      while (this.rest >= STEP) {
        this.rest -= STEP;
        race.tick(STEP, quiet ? race.think(me) : this.wish(pad, me));
        this.rub();
      }
      for (const n of race.news) this.hear(n, quiet);
      race.news.length = 0;
      this.smoke(dt);
      if (state === 'race' && race.over) this.finish();
    }
    this.sound(state === 'race');
    this.fly(dt);
    return true;
  }
  /** Keys steer. The stick points where the car should go, because nobody thinks in left and right with a thumb. */
  private wish(pad: Pad, me: Car) {
    if (!this.kit.touch)
      return { turn: pad.x && Math.sign(pad.x), gas: pad.up ? 1 : pad.down ? -1 : pad.go ? 1 : 0, turbo: pad.go };
    const push = Math.hypot(pad.x, pad.y);
    if (push < 0.2) return { turn: 0, gas: pad.go ? 1 : 0, turbo: pad.go };
    const a = Math.atan2(-pad.y, pad.x) - me.face;
    const off = Math.atan2(Math.sin(a), Math.cos(a));
    return {
      turn: Math.max(-1, Math.min(1, off * 2.6)),
      gas: Math.abs(off) > 1.5 ? 0.4 : 1,
      turbo: pad.go,
    };
  }

  // ------------------------------------------------ smoke, marks, and sounds

  /** Tires that slide leave marks, which stay until the race is over. */
  private rub() {
    const { race, scene } = this;
    for (const c of race.cars) {
      const w = this.marks[c.who];
      const slides = c.air <= 0 && (c.drift > 0.04 || (c.spin > 0 && Math.hypot(c.vx, c.vy) > 40));
      if (!slides) {
        w[0] = w[1] = null;
        continue;
      }
      const high = scene.bridge && race.track.high(c.at);
      const g = (high ? scene.bridge! : scene.ground).getContext('2d')!;
      [-3.6, 3.6].forEach((o, i) => {
        const x = c.x - Math.cos(c.face) * 5 - Math.sin(c.face) * o;
        const y = c.y - Math.sin(c.face) * 5 + Math.cos(c.face) * o;
        const was = w[i];
        if (was && Math.hypot(was[0] - x, was[1] - y) < 2) return;
        if (was) {
          this.field(g);
          g.strokeStyle = c.cutting ? 'rgb(80 52 24 / 30%)' : 'rgb(14 14 18 / 30%)';
          g.lineWidth = 1.7;
          g.beginPath();
          g.moveTo(was[0], was[1]);
          g.lineTo(x, y);
          g.stroke();
        }
        w[i] = [x, y];
      });
    }
  }
  private puff(x: number, y: number, color: string, more: Partial<Bit> = {}) {
    if (this.bits.length > 170) return;
    const a = Math.random() * 7;
    const v = Math.random() * 12;
    const life = more.life ?? 0.5;
    this.bits.push({
      x,
      y,
      vx: Math.cos(a) * v,
      vy: Math.sin(a) * v,
      size: 2,
      grow: 7,
      color,
      ...more,
      life,
      left: life,
    });
  }
  private smoke(dt: number) {
    const { rain } = this.race.track.plan;
    const often = dt * (this.kit.calm ? 8 : 30);
    for (const c of this.race.cars) {
      const bx = c.x - Math.cos(c.face) * 7;
      const by = c.y - Math.sin(c.face) * 7;
      if (c.air > 0 || Math.hypot(c.vx, c.vy) < 40) continue;
      if ((c.drift > 0.05 || c.spin > 0) && Math.random() < often)
        this.puff(bx, by, rain ? 'rgb(190 215 235 / 60%)' : 'rgb(235 235 235 / 50%)');
      if (c.burning)
        for (const color of ['#ffd45a', '#ff7a2a'])
          if (Math.random() < often * 2)
            this.puff(bx, by, color, {
              vx: -Math.cos(c.face) * 40,
              vy: -Math.sin(c.face) * 40,
              life: 0.18,
              size: 2.2,
              grow: -6,
            });
      if (c.cutting && Math.random() < often) this.puff(bx, by, 'rgb(196 160 104 / 55%)');
      else if (rain && Math.random() < often * 0.5) this.puff(bx, by, 'rgb(200 222 240 / 35%)', { life: 0.3 });
    }
  }
  private fly(dt: number) {
    for (const b of this.bits) {
      b.left -= dt;
      b.x += b.vx * dt;
      b.y += b.vy * dt;
      b.size = Math.max(0.2, b.size + b.grow * dt);
    }
    this.bits = this.bits.filter(b => b.left > 0);
    for (const p of this.pops) p.left -= dt;
    this.pops = this.pops.filter(p => p.left > 0);
  }
  private pop(x: number, y: number, text: string, color = '#ffffff') {
    this.pops.push({ x, y, text, color, left: 1.1 });
  }
  private hear(n: News, quiet: boolean) {
    const { chip, calm } = this.kit;
    const mine = n.car === 0;
    const count = calm ? 0.3 : 1;
    const spray = (color: string, many: number, more: Partial<Bit>) => {
      for (let i = 0; i < many * count; i++) {
        const a = Math.random() * 7;
        const v = 20 + Math.random() * 60;
        this.puff(n.x, n.y, color, {
          vx: Math.cos(a) * v,
          vy: Math.sin(a) * v,
          size: 1.3,
          grow: -1.5,
          life: 0.35,
          ...more,
        });
      }
    };
    if (n.what === 'wall' || n.what === 'bump') spray('#ffe08a', 6, {});
    if (n.what === 'splash') spray('#a8d4ee', 7, { life: 0.4 });
    if (n.what === 'land') spray('rgb(225 220 205 / 70%)', 8, { grow: 6 });
    if (n.what === 'wrench') this.pop(n.x, n.y, 'Wrench', '#bfe8ff');
    if (n.what === 'coin') this.pop(n.x, n.y, '+20', '#ffd45a');
    if (n.what === 'duck') this.pop(n.x, n.y - 8, 'Quack!');
    if (quiet) return;
    if (n.what === 'lap' && mine) {
      const last = this.race.me.lap === LAPS - 1;
      this.pop(n.x, n.y - 10, last ? 'Last lap' : `Lap ${this.race.me.lap + 1}`, '#ffd45a');
      chip.tune(last ? [659, 784, 988] : [659, 784], 0.08);
    }
    if (n.what === 'lamp') chip.tone(330, 0.16);
    else if (n.what === 'go') chip.tone(660, 0.4);
    else if (n.what === 'duck') chip.tune([520, 430, 520, 430], 0.07, { shape: 'sawtooth' });
    if (!mine) return;
    if (n.what === 'wall' || n.what === 'bump') {
      chip.burst(0.14, { from: 1600, to: 120, loud: Math.min(1.4, 0.4 + n.hard) });
      if (!calm) this.shake = Math.min(1, n.hard * 0.7);
    } else if (n.what === 'oil' || n.what === 'whirl') chip.tone(900, 0.7, { to: 180, shape: 'sawtooth', loud: 0.6 });
    else if (n.what === 'splash') chip.burst(0.16, { from: 5000, to: 700, loud: 0.5 });
    else if (n.what === 'cone') chip.tone(220, 0.09, { to: 120 });
    else if (n.what === 'wrench') chip.tune([784, 1047, 1319], 0.06);
    else if (n.what === 'coin') chip.tune([988, 1319], 0.06);
    else if (n.what === 'jump') chip.tone(260, 0.35, { to: 620, shape: 'triangle' });
    else if (n.what === 'land') chip.burst(0.12, { from: 700, to: 90 });
  }
  private sound(on: boolean) {
    this.hum ??= this.kit.chip.hum('sawtooth');
    const { me } = this.race;
    const v = Math.hypot(me.vx, me.vy);
    if (!on) {
      this.hum?.(40, 0);
      return;
    }
    // Four gears, so that it does not howl all the time
    const gear = Math.min(3, Math.floor(v / 48));
    this.hum?.(46 + (v - gear * 48) * 0.75 + gear * 11 + (me.burning ? 24 : 0), 0.55 + v / 500);
    if (me.drift > 0.05 && this.age > this.squeal) {
      this.squeal = this.age + 0.11;
      this.kit.chip.tone(1050 + Math.random() * 240, 0.13, { to: 920, shape: 'triangle', loud: 0.22 });
    }
  }

  // ------------------------------------------------ the picture

  draw(g: G) {
    const { race, scene, kit } = this;
    const { track } = race;
    g.setTransform(1, 0, 0, 1, 0, 0);
    if (this.shake > 0) g.translate((Math.random() - 0.5) * this.shake * 7, (Math.random() - 0.5) * this.shake * 7);
    g.drawImage(scene.ground, 0, 0);
    g.translate(this.ox, this.oy);
    g.scale(this.s, this.s);
    g.imageSmoothingEnabled = true;
    this.lying(g);
    this.gate(g);
    const up = (c: Car) => c.air > 0;
    const high = (c: Car) => !!scene.bridge && track.high(c.at) && !up(c);
    for (const c of race.cars) if (!up(c) && !high(c)) this.car(g, c);
    if (scene.bridge) {
      g.save();
      g.scale(1 / this.s, 1 / this.s);
      g.drawImage(scene.bridge, -this.ox, -this.oy);
      g.restore();
    }
    for (const c of race.cars) if (high(c)) this.car(g, c);
    for (const c of race.cars) if (up(c)) this.car(g, c);
    if (race.whirl) this.whirl(g, race.whirl.x, race.whirl.y);
    for (const b of this.bits) {
      g.globalAlpha = Math.min(1, (b.left / b.life) * 1.4);
      g.fillStyle = b.color;
      g.beginPath();
      g.arc(b.x, b.y, b.size, 0, 7);
      g.fill();
    }
    g.globalAlpha = 1;
    if (track.plan.rain) this.rain(g);
    if (scene.dark) this.dim(g, scene.dark);
    if (this.state === 'race') this.arrow(g);
    g.setTransform(1, 0, 0, 1, 0, 0);
    for (const p of this.pops)
      write(g, p.text, this.ox + p.x * this.s, this.oy + (p.y - (1.1 - p.left) * 16) * this.s, p.color, {
        size: 2,
        at: 'middle',
        shade: '#1a1c22',
      });
    if (this.state === 'title') this.title(g);
    else this.bar(g);
    if (this.state === 'race') this.lamps(g);
    if (this.state === 'result') this.result(g);
    if (this.state === 'garage') this.garage(g);
    if (this.state === 'over') this.lost(g);
    if (kit.touch && this.state === 'race' && race.time < 0) this.say(g, 'Push where you want to go', kit.h - 34);
  }
  private car(g: G, c: Car) {
    const up = c.air > 0 ? Math.sin(Math.min(1, c.air / 0.5) * Math.PI) : 0;
    const w = 20 * (1 + up * 0.3);
    const h = 14 * (1 + up * 0.3);
    g.save();
    g.translate(c.x + 1.2 + up * 7, c.y + 1.8 + up * 10);
    g.rotate(c.face);
    g.fillStyle = 'rgb(0 0 0 / 30%)';
    g.beginPath();
    g.roundRect(-8, -4.6, 16, 9.2, 2);
    g.fill();
    g.restore();
    g.save();
    g.translate(c.x, c.y - up * 4);
    g.rotate(c.face);
    g.drawImage(this.cars[c.who], -w / 2, -h / 2, w, h);
    g.restore();
  }
  private lying(g: G) {
    const { race, age } = this;
    for (const t of race.things) {
      const { x, y } = t;
      g.save();
      g.translate(x, y);
      if (t.gone && t.kind !== 'cone') g.globalAlpha = Math.max(0, 1 - t.gone * 4);
      if (t.kind === 'oil') {
        g.fillStyle = '#15151b';
        for (const [a, b, r] of [
          [0, 0, 7.5],
          [5, 3, 4.5],
          [-5, 2, 5],
          [2, -5, 4],
        ]) {
          g.beginPath();
          g.ellipse(a, b, r, r * 0.8, 0, 0, 7);
          g.fill();
        }
        g.lineWidth = 1.2;
        for (const [color, r] of [
          ['rgb(190 110 220 / 65%)', 5],
          ['rgb(90 190 210 / 65%)', 3.4],
        ] as const) {
          g.strokeStyle = color;
          g.beginPath();
          g.arc(-1, 0, r, 3.4, 5.4);
          g.stroke();
        }
      } else if (t.kind === 'puddle') {
        g.fillStyle = 'rgb(120 165 200 / 62%)';
        g.beginPath();
        g.ellipse(0, 0, 12, 8.5, 0.3, 0, 7);
        g.ellipse(6, 4, 7, 5, 0, 0, 7);
        g.fill();
        g.strokeStyle = 'rgb(235 246 255 / 60%)';
        g.lineWidth = 0.8;
        g.beginPath();
        g.ellipse(-1, 0, 4 + ((age * 5) % 5), 2.6 + ((age * 3.4) % 3.4), 0.3, 0, 7);
        g.stroke();
      } else if (t.kind === 'cone') {
        if (t.gone) {
          g.globalAlpha = Math.max(0, 1.2 - t.gone);
          g.rotate(t.gone * 14);
        }
        g.fillStyle = '#c94f12';
        g.fillRect(-3.2, -3.2, 6.4, 6.4);
        g.fillStyle = '#ff8a3a';
        g.beginPath();
        g.arc(0, 0, 2.7, 0, 7);
        g.fill();
        g.fillStyle = '#ffffff';
        g.beginPath();
        g.arc(0, 0, 1.6, 0, 7);
        g.fill();
        g.fillStyle = '#ff8a3a';
        g.beginPath();
        g.arc(0, 0, 0.8, 0, 7);
        g.fill();
      } else if (t.kind === 'coin') {
        g.scale(this.kit.calm ? 1 : Math.max(0.2, Math.abs(Math.cos(age * 3 + t.at))), 1);
        g.fillStyle = '#b8801a';
        g.beginPath();
        g.arc(0, 0, 4, 0, 7);
        g.fill();
        g.fillStyle = '#ffd45a';
        g.beginPath();
        g.arc(0, 0, 3, 0, 7);
        g.fill();
      } else {
        g.fillStyle = `rgb(190 232 255 / ${this.kit.calm ? 30 : 24 + Math.round(12 * Math.sin(age * 5))}%)`;
        g.beginPath();
        g.arc(0, 0, 9, 0, 7);
        g.fill();
        g.rotate(this.kit.calm ? 0.7 : 0.7 + Math.sin(age * 2.4) * 0.35);
        this.wrench(g);
      }
      g.restore();
    }
    const flock = race.flock;
    flock.forEach(([x, y], i) => {
      const r = i ? 1.7 : 3;
      const way = race.ducks!.way;
      const m = race.track.main;
      const at = race.ducks!.at;
      const dx = -m.ty[at] * way;
      const dy = m.tx[at] * way;
      const bob = this.kit.calm ? 0 : Math.sin(age * 12 + i) * 0.5;
      g.fillStyle = 'rgb(0 0 0 / 25%)';
      g.beginPath();
      g.arc(x + 1, y + 1.4, r, 0, 7);
      g.fill();
      g.fillStyle = i ? '#ffdf5a' : '#f6f2e8';
      g.beginPath();
      g.arc(x + bob, y, r, 0, 7);
      g.arc(x + bob + dx * r * 1.1, y + dy * r * 1.1, r * 0.62, 0, 7);
      g.fill();
      g.fillStyle = '#f08a2a';
      g.beginPath();
      g.arc(x + bob + dx * r * 1.9, y + dy * r * 1.9, r * 0.35, 0, 7);
      g.fill();
    });
  }
  /** Lies along x, 13 long. */
  private wrench(g: G) {
    g.strokeStyle = '#22303a';
    g.fillStyle = '#e4edf2';
    g.lineWidth = 1;
    g.lineJoin = 'round';
    g.beginPath();
    g.moveTo(-6.5, -2.6);
    g.lineTo(-3.4, -1.3);
    g.lineTo(3, -1.3);
    g.lineTo(4, -3);
    g.lineTo(6.8, -3);
    g.lineTo(5, -1);
    g.lineTo(5, 1);
    g.lineTo(6.8, 3);
    g.lineTo(4, 3);
    g.lineTo(3, 1.3);
    g.lineTo(-3.4, 1.3);
    g.lineTo(-6.5, 2.6);
    g.closePath();
    g.stroke();
    g.fill();
  }
  private gate(g: G) {
    const { cut } = this.race.track;
    if (!cut) return;
    const i = Math.round((cut.n - 1) / 2);
    const { open, left } = this.race.gate;
    const k = open ? Math.min(1, left * 2.5) : Math.min(1, left < 0.4 ? 1 - left * 2.5 : 0);
    g.save();
    g.translate(cut.x[i] + cut.ty[i] * 13, cut.y[i] - cut.tx[i] * 13);
    g.rotate(Math.atan2(cut.tx[i], -cut.ty[i]) - k * 1.45);
    g.fillStyle = 'rgb(0 0 0 / 28%)';
    g.fillRect(1, 1, 27, 3);
    for (let x = 0; x < 6; x++) {
      g.fillStyle = x % 2 ? '#f4f1ea' : '#cf3d33';
      g.fillRect(x * 4.5, -1.5, 4.5, 3);
    }
    g.restore();
    const soon = open && left < 1.4 && Math.floor(left * 5) % 2 === 0;
    g.fillStyle = '#22252c';
    g.beginPath();
    g.arc(cut.x[i] + cut.ty[i] * 15, cut.y[i] - cut.tx[i] * 15, 3.6, 0, 7);
    g.fill();
    g.fillStyle = !open || soon ? '#ff5a4a' : '#7ddb5a';
    g.beginPath();
    g.arc(cut.x[i] + cut.ty[i] * 15, cut.y[i] - cut.tx[i] * 15, 2.2, 0, 7);
    g.fill();
  }
  private whirl(g: G, x: number, y: number) {
    g.lineWidth = 1.4;
    for (let i = 0; i < 6; i++) {
      const a = (this.kit.calm ? 1 : 9) * this.age + i * 1.1;
      g.strokeStyle = i % 2 ? 'rgb(255 255 255 / 60%)' : 'rgb(205 190 150 / 70%)';
      g.beginPath();
      g.arc(x + Math.sin(a * 0.4) * 1.5, y - i * 1.4, 3 + i * 1.5, a, a + 4);
      g.stroke();
    }
  }
  private rain(g: G) {
    g.strokeStyle = 'rgb(205 225 245 / 38%)';
    g.lineWidth = 0.6;
    g.beginPath();
    const r = this.kit.calm ? dice(7) : Math.random;
    const edge = this.ox / this.s;
    for (let i = 0; i < 80; i++) {
      const x = r() * (WIDE + edge * 2) - edge;
      const y = r() * DEEP;
      g.moveTo(x, y);
      g.lineTo(x - 3, y + 9);
    }
    g.stroke();
  }
  private dim(g: G, dark: HTMLCanvasElement) {
    const n = this.night;
    n.setTransform(1, 0, 0, 1, 0, 0);
    n.globalCompositeOperation = 'copy';
    n.drawImage(dark, 0, 0);
    n.globalCompositeOperation = 'destination-out';
    n.imageSmoothingEnabled = true;
    const k = this.s / 2;
    const shine = (to: G) => {
      for (const c of this.race.cars) {
        to.save();
        to.translate(c.x, c.y);
        to.rotate(c.face);
        to.drawImage(this.beam, -14, -40);
        to.restore();
      }
    };
    n.setTransform(k, 0, 0, k, this.ox / 2, this.oy / 2);
    shine(n);
    g.save();
    g.scale(1 / this.s, 1 / this.s);
    g.drawImage(n.canvas, -this.ox, -this.oy, n.canvas.width * 2, n.canvas.height * 2);
    g.restore();
    g.save();
    g.globalAlpha = 0.16;
    g.globalCompositeOperation = 'lighter';
    shine(g);
    g.restore();
    g.fillStyle = '#ff4a3a';
    for (const c of this.race.cars)
      for (const o of [-3, 3]) {
        g.beginPath();
        g.arc(
          c.x - Math.cos(c.face) * 7.6 - Math.sin(c.face) * o,
          c.y - Math.sin(c.face) * 7.6 + Math.cos(c.face) * o,
          1.1,
          0,
          7,
        );
        g.fill();
      }
  }
  /** Which car is the visitor's, and that it drives the wrong way. */
  private arrow(g: G) {
    const { me, time } = this.race;
    const y = me.y - 13 - (this.kit.calm ? 0 : Math.abs(Math.sin(this.age * 4)) * 2.5);
    g.globalAlpha = time < 3 ? 1 : 0.6;
    g.fillStyle = '#ffffff';
    g.strokeStyle = '#1a1c22';
    g.lineWidth = 1;
    g.beginPath();
    g.moveTo(me.x - 4, y - 4);
    g.lineTo(me.x + 4, y - 4);
    g.lineTo(me.x, y + 1.5);
    g.closePath();
    g.stroke();
    g.fill();
    g.globalAlpha = 1;
  }

  // ------------------------------------------------ words

  private panel(g: G, x: number, y: number, w: number, h: number, color = 'rgb(18 22 30 / 88%)') {
    g.fillStyle = color;
    g.beginPath();
    g.roundRect(x, y, w, h, 12);
    g.fill();
  }
  private say(g: G, text: string, y: number, color = '#f4f1ea', size = 2) {
    write(g, text, this.kit.w / 2, y, color, { size, at: 'middle', shade: '#15171c' });
  }
  private bar(g: G) {
    const { race, season, kit } = this;
    const { me } = race;
    g.fillStyle = '#171b24';
    g.fillRect(0, 0, kit.w, BAR - 4);
    g.fillStyle = '#e23b2e';
    g.fillRect(0, BAR - 6, kit.w, 2);
    const racing = this.state === 'race' || this.state === 'result';
    const place = race.place(0);
    write(g, PLACES[place], 20, 10, ['#ffd45a', '#e8edf2', '#e0a070', '#9aa3b0'][place], { size: 5 });
    write(g, 'Lap', 128, 10, '#8f99a8', { size: 2 });
    write(g, `${Math.min(LAPS, me.lap + 1)}/${LAPS}`, 128, 24, '#ffffff', { size: 2 });
    // The turbo
    const w = 170;
    write(g, 'Turbo', 200, 10, '#8f99a8', { size: 2 });
    g.fillStyle = '#2c3340';
    g.fillRect(200, 24, w, 11);
    if (racing) {
      g.fillStyle = me.burning ? '#ff7a2a' : me.turbo > 0.95 ? '#ffd45a' : '#5fd0e8';
      g.fillRect(200, 24, w * me.turbo, 11);
    }
    write(g, 'Wrenches', 410, 10, '#8f99a8', { size: 2 });
    const n = season.wrenches + (this.state === 'race' ? race.wrenches : 0);
    g.save();
    g.translate(424, 30);
    g.scale(1.7, 1.7);
    this.wrench(g);
    g.restore();
    write(g, String(n), 442, 24, '#ffffff', { size: 2 });
    write(g, 'Tries', 560, 10, '#8f99a8', { size: 2 });
    for (let i = 0; i < TRIES; i++) {
      g.globalAlpha = i < season.tries ? 1 : 0.2;
      g.drawImage(this.cars[0], 556 + i * 32, 20, 30, 21);
    }
    g.globalAlpha = 1;
    const score = season.score + (this.state === 'race' ? race.points : 0);
    write(g, 'Points', kit.w - 20, 10, '#8f99a8', { size: 2, at: 'right' });
    write(g, String(score), kit.w - 20, 24, '#ffffff', { size: 2, at: 'right' });
  }
  private lamps(g: G) {
    const { kit, race, season } = this;
    const { time, me, late, order } = race;
    const x = kit.w / 2;
    if (time < 1) {
      const y = BAR + (kit.h - BAR) * 0.38;
      this.panel(g, x - 105, y - 34, 210, 68);
      const lit = time >= 0 ? 0 : 3 - Math.ceil(-time) + 1;
      for (let i = 0; i < 3; i++) {
        g.fillStyle = time >= 0 ? '#7ddb5a' : i < lit ? '#ff5a4a' : '#3a2226';
        g.beginPath();
        g.arc(x - 62 + i * 62, y, 22, 0, 7);
        g.fill();
      }
      if (time < 0) {
        this.say(g, season.plan.name, y - 82, '#ffd45a', 5);
        const twice = season.year % 2 === 0;
        const kind = [season.plan.night && 'night', season.plan.rain && 'rain', twice && 'the other way around'].filter(
          Boolean,
        );
        this.say(g, `Race ${season.round + 1}${kind.length ? ', ' : ''}${kind.join(', ')}`, y + 48);
      } else this.say(g, 'Go!', y + 46, '#ffffff', 4);
    } else if (me.wrong > 0.6) this.say(g, 'Wrong way', BAR + 40, '#ff7a6a', 5);
    else if (order.length === 3 && !me.done) this.say(g, `They wait ${Math.ceil(late)} s`, BAR + 40, '#ffd45a', 3);
  }
  private title(g: G) {
    const { kit } = this;
    g.fillStyle = 'rgb(12 16 26 / 52%)';
    g.fillRect(0, 0, kit.w, kit.h);
    const y = kit.h * 0.26;
    const size = 16;
    const text = 'Hot Laps';
    const w = wide(text, size);
    for (let i = 0; i < 3; i++) {
      g.fillStyle = ['#e23b2e', '#f2b632', '#3f8fe0'][i];
      g.fillRect(kit.w / 2 - w / 2 - 40 + i * 24, y + size * 5 + 24 + i * 12, w + 80 - i * 48, 7);
    }
    write(g, text, kit.w / 2 + 6, y + 6, '#a3221a', { size, at: 'middle' });
    write(g, text, kit.w / 2, y, '#ffffff', { size, at: 'middle' });
    this.say(g, 'First or second, or it costs a try', kit.h * 0.64, '#f4f1ea', 3);
    this.say(g, 'Slide through bends to fill the turbo', kit.h * 0.64 + 32, '#b9c4d0');
    this.say(g, kit.touch ? 'Touch to start' : 'Space to start', kit.h * 0.8, '#ffd45a', 3);
    if (this.best) this.say(g, `Best ${this.best}`, kit.h * 0.89, '#b9c4d0');
  }
  private result(g: G) {
    const { kit, race, season } = this;
    const w = 480;
    const h = 330;
    const x = (kit.w - w) / 2;
    const y = BAR + (kit.h - BAR - h) / 2;
    this.panel(g, x, y, w, h);
    const place = race.order.indexOf(0);
    this.say(g, place < 0 ? 'Too late' : `${PLACES[place]} place`, y + 26, this.good ? '#ffd45a' : '#e0a898', 6);
    race.places.forEach((who, i) => {
      const c = race.cars[who];
      const yy = y + 88 + i * 34;
      if (!who) this.panel(g, x + 24, yy - 8, w - 48, 30, 'rgb(255 255 255 / 10%)');
      write(g, PLACES[i], x + 44, yy, '#8f99a8', { size: 3 });
      g.drawImage(this.cars[who], x + 108, yy - 6, 40, 28);
      write(g, NAMES[who], x + 164, yy, '#f4f1ea', { size: 3 });
      write(g, c.done ? `${c.done.toFixed(1)} s` : '-', x + w - 44, yy, '#f4f1ea', { size: 3, at: 'right' });
    });
    const best = race.me.laps.length ? `Best lap ${Math.min(...race.me.laps).toFixed(1)} s   ` : '';
    this.say(g, `${best}+${this.won}`, y + 236, '#b9c4d0');
    const left = season.tries;
    const text = this.good
      ? 'On to the next one'
      : left > 1
        ? `${left} tries left`
        : left
          ? 'One try left'
          : 'That was the last try';
    this.say(g, text, y + 262, this.good ? '#9fe07a' : '#ff9a8a', 3);
    if (this.wait <= 0) this.say(g, kit.touch ? 'Touch to go on' : 'Space to go on', y + 298, '#ffd45a');
  }
  private boxes(): [number, number, number, number][] {
    const { w, h } = this.kit;
    const wide = 210;
    const x = (w - wide * 3 - 40) / 2;
    const y = BAR + (h - BAR) * 0.24;
    return [
      ...[0, 1, 2].map((i): [number, number, number, number] => [x + i * (wide + 20), y, wide, 200]),
      [w / 2 - 130, y + 226, 260, 54],
    ];
  }
  private garage(g: G) {
    const { kit, season } = this;
    g.fillStyle = 'rgb(12 16 26 / 70%)';
    g.fillRect(0, BAR - 4, kit.w, kit.h);
    this.say(g, 'Garage', BAR + 28, '#ffffff', 6);
    this.say(
      g,
      `${season.wrenches === 1 ? '1 wrench' : `${season.wrenches} wrenches`}. A part costs ${COST}`,
      BAR + 72,
      '#b9c4d0',
    );
    this.boxes().forEach(([x, y, w, h], i) => {
      this.panel(g, x, y, w, h, i === 3 ? '#b32c22' : '#222938');
      if (i === this.at) {
        g.strokeStyle = '#ffd45a';
        g.lineWidth = 5;
        g.stroke();
      }
      const mid = x + w / 2;
      if (i === 3) {
        write(g, 'Race', mid, y + 17, '#ffffff', { size: 4, at: 'middle' });
        return;
      }
      const key = KEYS[i];
      const has = season.parts[key];
      write(g, PARTS[i], mid, y + 20, '#ffffff', { size: 4, at: 'middle' });
      g.save();
      g.translate(mid, y + 82);
      this.part(g, i);
      g.restore();
      for (let k = 0; k < FULL; k++) {
        g.fillStyle = k < has ? '#7ddb5a' : '#3b4456';
        g.fillRect(mid - FULL * 14 + k * 28 + 2, y + 126, 24, 9);
      }
      write(g, SAYS[i], mid, y + 146, '#8f99a8', { size: 2, at: 'middle' });
      const ok = season.can(key);
      const text = has >= FULL ? 'As good as it gets' : ok ? 'Buy' : 'Not enough';
      write(g, text, mid, y + 170, ok ? '#ffd45a' : '#6f7a8a', { size: 2, at: 'middle' });
    });
  }
  private part(g: G, i: number) {
    if (i === 0) {
      for (const [r, color] of [
        [28, '#101114'],
        [24, '#2a2c33'],
        [15, '#c9d3da'],
        [12, '#7f8c96'],
        [5, '#e8edf2'],
      ] as const) {
        g.fillStyle = color;
        g.beginPath();
        g.arc(0, 0, r, 0, 7);
        g.fill();
      }
    } else if (i === 1) {
      g.fillStyle = '#7f8c96';
      g.fillRect(-34, -4, 68, 28);
      g.fillStyle = '#e23b2e';
      g.fillRect(-28, -22, 56, 20);
      g.fillStyle = '#c9d3da';
      for (let k = 0; k < 4; k++) g.fillRect(-23 + k * 13, -28, 7, 8);
      g.fillStyle = '#4c5560';
      for (let k = 0; k < 3; k++) g.fillRect(-26, 3 + k * 6, 52, 3);
    } else {
      g.fillStyle = '#ffd45a';
      g.beginPath();
      g.moveTo(8, -30);
      g.lineTo(-18, 6);
      g.lineTo(-2, 6);
      g.lineTo(-8, 30);
      g.lineTo(18, -8);
      g.lineTo(2, -8);
      g.closePath();
      g.fill();
    }
  }
  private lost(g: G) {
    const { kit, season } = this;
    g.fillStyle = 'rgb(12 16 26 / 70%)';
    g.fillRect(0, 0, kit.w, kit.h);
    this.say(g, 'Out of tries', kit.h * 0.24, '#ff9a8a', 7);
    this.say(g, String(season.score), kit.h * 0.42, '#ffffff', 9);
    const won = season.round === 1 ? '1 race' : `${season.round} races`;
    this.say(g, `Through ${won}`, kit.h * 0.56, '#b9c4d0', 3);
    this.say(g, this.record ? 'New best' : `Best ${this.best}`, kit.h * 0.64, '#ffd45a', 3);
    if (this.wait <= 0) this.say(g, kit.touch ? 'Touch for another season' : 'Space for another season', kit.h * 0.78);
  }
}
export const start = (kit: Kit) => new Laps(kit);
