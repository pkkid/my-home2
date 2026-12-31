// The time inside the house. A whole day takes one real hour, and the real clock says where in it we are, so everybody who comes at the same moment finds the same time of day. Whoever goes on to the next time of day
// takes their own clock along.
import * as THREE from 'three/webgpu';

const DAY = 86400;
const parse = (s: string) => {
  const [h, m] = s.split(':').map(Number);
  return h * 3600 + m * 60;
};

/** How long a day takes, in real milliseconds, and at which hour each time of day begins. A bit past five the sun comes up in May, and at eight it goes. */
const LASTS = 3600e3;
const BEGINS: [number, string][] = [
  [20, 'night'],
  [9.5, 'day'],
  [5.5, 'early'],
  [0, 'night'],
];
const real = () => ((Date.now() % LASTS) / LASTS) * DAY;
const at = (now: number) => BEGINS.find(b => now >= b[0] * 3600)![1];
/** The time of day right now. */
export const daytime = () => at(real());
/** It is night, or will be in the next three minutes. */
export const darkens = () => at((real() + 180 * 24) % DAY) === 'night' || daytime() === 'night';
/** Tests and pictures need a day that stands still: tools/browser.mjs says so. */
export const halted = () => !!(window as any).halt;

export class HouseClock {
  /** The day goes by. */
  runs = false;
  /** How far this clock is ahead of the real one, in its own seconds. */
  ahead = 0;
  get due() {
    return at(this.now);
  }
  /** Follows the real clock from now on. */
  join(ahead = 0) {
    this.runs = true;
    this.ahead = ahead;
    this.k = 1;
    this.now = (real() + ahead) % DAY;
  }
  /** Seconds since midnight. */
  now = 0;
  private from = 0;
  private to = 0;
  private k = 1;
  private long = 3;
  constructor(private hours: Record<string, string>) {}

  /** Goes forward to the hour of a time of day, while the light changes. */
  set(time: string, seconds: number) {
    const goal = this.hours[time] ? parse(this.hours[time]) : 12 * 3600;
    this.ahead = (((goal - real() - (seconds * DAY * 1000) / LASTS) % DAY) + DAY) % DAY;
    if (seconds <= 0) {
      this.now = goal;
      this.k = 1;
      return;
    }
    this.from = this.now;
    this.to = goal;
    while (this.to <= this.from) this.to += DAY;
    this.k = 0;
    this.long = seconds;
  }
  tick(dt: number) {
    if (this.k < 1) {
      this.k = Math.min(1, this.k + dt / this.long);
      this.now = (this.from + (this.to - this.from) * this.k * this.k * (3 - 2 * this.k)) % DAY;
    } else this.now = this.runs ? (real() + this.ahead) % DAY : (this.now + dt) % DAY;
  }
  /** Turns of the hands from twelve, in radians. */
  get hour() {
    return (this.now / 43200) * Math.PI * 2;
  }
  get minute() {
    return (this.now / 3600) * Math.PI * 2;
  }
  get digits() {
    const h = Math.floor(this.now / 3600);
    const m = Math.floor(this.now / 60) % 60;
    return `${h % 12 || 12}:${String(m).padStart(2, '0')}`;
  }
  /** Which half of the day it is. Midnight is 12 AM, noon is 12 PM. */
  get half() {
    return this.now < 43200 ? 'AM' : 'PM';
  }
}

/** How a display looks. lcd: dark segments on gray green. led: glowing digits behind black glass. drum: glowing digits that shine through a gray shell. */
export type FaceStyle = 'lcd' | 'led' | 'drum';
const INK = { lcd: '#1c211c', led: '#bfeaff', drum: '#ffffff' };
const OFF = { lcd: 'rgb(60 70 58 / 9%)', led: 'rgb(150 200 230 / 3%)', drum: 'rgb(0 0 0 / 0%)' };

/** Pixels of the picture for one unit of the drawing, which is 256 x 128. */
const FINE = 2;

/** The digits of a clock or a thermometer. size: how much of the height they fill. For the glowing kinds, the picture holds only the light. */
export class ClockFace {
  readonly texture: THREE.CanvasTexture;
  private shown = '';
  private g: CanvasRenderingContext2D;
  constructor(
    readonly style: FaceStyle = 'lcd',
    private size = 0.62,
  ) {
    const c = document.createElement('canvas');
    c.width = 256 * FINE;
    c.height = 128 * FINE;
    this.g = c.getContext('2d', { willReadFrequently: true })!;
    this.texture = new THREE.CanvasTexture(c);
    this.texture.generateMipmaps = true;
    this.texture.minFilter = THREE.LinearMipmapLinearFilter;
    this.texture.anisotropy = 8;
    this.texture.colorSpace = THREE.SRGBColorSpace;
  }
  /** half: AM or PM, small behind the digits and on their baseline. */
  show(text: string, half = '') {
    if (text + half === this.shown) return;
    this.shown = text + half;
    const { g, style } = this;
    const ink = INK[style];
    g.setTransform(FINE, 0, 0, FINE, 0, 0);
    g.fillStyle = style === 'lcd' ? '#9aa391' : '#000';
    g.fillRect(0, 0, 256, 128);
    const SEG: Record<string, string> = {
      0: 'abcdef',
      1: 'bc',
      2: 'abged',
      3: 'abgcd',
      4: 'fgbc',
      5: 'afgcd',
      6: 'afgedc',
      7: 'abc',
      8: 'abcdefg',
      9: 'abcdfg',
    };
    const w = 38;
    const h = 80;
    const t = 9;
    const gap = 13;
    const wide = [...text].reduce((s, c) => s + (c === ':' ? 14 : w) + gap, -gap);
    g.font = '700 37px Arial, Helvetica, sans-serif';
    const all = wide + (half ? 12 + g.measureText(half).width : 0);
    const k = Math.min(this.size / 0.625, 240 / all);
    g.setTransform(FINE * k, 0, 0, FINE * k, FINE * (128 - 128 * k), FINE * (64 - 64 * k));
    let x = (256 - all) / 2;
    const y = 24;
    const bar = (on: boolean, pts: number[][]) => {
      g.fillStyle = on ? ink : OFF[style];
      g.beginPath();
      pts.forEach(([a, b], i) => (i ? g.lineTo(a, b) : g.moveTo(a, b)));
      g.fill();
    };
    for (const c of text) {
      if (c === ':') {
        g.fillStyle = ink;
        g.fillRect(x + 2, y + 24, 9, 9);
        g.fillRect(x + 2, y + 48, 9, 9);
        x += 14 + gap;
        continue;
      }
      const on = SEG[c];
      const flat = (k: string, yy: number) =>
        bar(on.includes(k), [
          [x + 3, yy + t / 2],
          [x + 3 + t / 2, yy],
          [x + w - 3 - t / 2, yy],
          [x + w - 3, yy + t / 2],
          [x + w - 3 - t / 2, yy + t],
          [x + 3 + t / 2, yy + t],
        ]);
      const tall = (k: string, xx: number, yy: number) =>
        bar(on.includes(k), [
          [xx + t / 2, yy + 2],
          [xx + t, yy + 2 + t / 2],
          [xx + t, yy + h / 2 - 2 - t / 2],
          [xx + t / 2, yy + h / 2 - 2],
          [xx, yy + h / 2 - 2 - t / 2],
          [xx, yy + 2 + t / 2],
        ]);
      flat('a', y);
      flat('g', y + h / 2 - t / 2);
      flat('d', y + h - t);
      tall('f', x, y);
      tall('b', x + w - t, y);
      tall('e', x, y + h / 2);
      tall('c', x + w - t, y + h / 2);
      x += w + gap;
    }
    if (half) {
      g.fillStyle = ink;
      g.textBaseline = 'alphabetic';
      g.fillText(half, x - gap + 12, y + h);
    }
    this.texture.needsUpdate = true;
  }
}
