// Writes the score with chalk on the slate inside the door of the dart cabinet. The letters are strokes of our own, so they look the same on every computer.
import * as THREE from 'three/webgpu';
import { tsl } from './tsl';
import { surfacePoint, toHouse } from './coords';
import { touch } from './still';
import { CLOSED, NUMBERS } from './match';
import type { Room } from './materials';

/** The slate between its frame, seen from the front and in meters. The door has a line down the middle and one below the head drawn on it already. */
export const WIDE = 0.172,
  HIGH = 0.39;
const MIDDLE = 0.086;
const HEAD = 0.047;
const SCALE = 3000;

/** Strokes on a grid of 4 by 6, from the upper left. */
const LETTERS: Record<string, string> = {
  '0': '13 11 20 31 34 25 16 05 02 11',
  '1': '11 20 26',
  '2': '01 10 30 41 42 06 46',
  '3': '00 40 22 33 44 45 36 16 05',
  '4': '30 04 44|32 36',
  '5': '40 10 03 23 34 35 26 06',
  '6': '30 12 04 15 26 35 34 23 03',
  '7': '00 40 16',
  '8': '22 11 10 30 31 22 04 05 16 26 35 34 22',
  '9': '43 23 12 11 20 30 41 42 26',
  A: '06 20 46|14 34',
  B: '00 06 36 45 44 33 03|33 42 41 30 00',
  C: '41 30 10 01 05 16 36 45',
  D: '00 06 26 44 42 20 00',
  E: '40 00 06 46|03 33',
  F: '40 00 06|03 33',
  G: '41 30 10 01 05 16 36 45 43 23',
  H: '00 06|40 46|03 43',
  I: '20 26',
  K: '00 06|40 03 46',
  L: '00 06 46',
  M: '06 00 23 40 46',
  N: '06 00 46 40',
  O: '10 01 05 16 36 45 41 30 10',
  R: '06 00 30 41 42 33 03|23 46',
  S: '41 30 10 01 02 13 33 44 45 36 16 05',
  T: '00 40|20 26',
  U: '00 05 16 36 45 40',
  V: '00 26 40',
  W: '00 16 23 36 40',
  Y: '00 23 40|23 26',
  '-': '13 33',
  '+': '13 33|22 24',
};
export interface Column {
  name: string;
  /** Older scores are crossed out, the last one counts. */
  scores: string[];
  turn: boolean;
  won: boolean;
}
/** head: one word left and one right of the line. */
export interface Slate {
  head: [string, string];
  columns: Column[];
  /** The darts of this turn, on the right side while somebody plays alone. */
  darts: string[];
  /** Cricket: how often both hit each number. two: somebody plays along. */
  marks?: [number[], number[]];
  two?: boolean;
}

export class Chalk {
  readonly mesh: THREE.Mesh;
  /** What stands there, for tests. */
  said = '';
  private canvas = document.createElement('canvas');
  private g: CanvasRenderingContext2D;
  private picture: THREE.CanvasTexture;
  private seed = 1;

  // Drawn by the processor: on the graphics card the canvas stays empty in Chrome with WebGPU on Linux.
  constructor(room: Room) {
    this.canvas.width = Math.round(WIDE * SCALE);
    this.canvas.height = Math.round(HIGH * SCALE);
    this.g = this.canvas.getContext('2d', { willReadFrequently: true })!;
    this.picture = new THREE.CanvasTexture(this.canvas);
    this.picture.anisotropy = 8;
    const m = new THREE.MeshBasicNodeMaterial({ transparent: true, depthWrite: false });
    m.name = 'chalk';
    m.toneMapped = false;
    m.colorNode = room.volume
      .irradiance(toHouse(surfacePoint), toHouse(tsl.normalWorldGeometry))
      .div(Math.PI)
      .mul(0.78);
    m.opacityNode = tsl.texture(this.picture).a;
    this.mesh = new THREE.Mesh(new THREE.PlaneGeometry(WIDE, HIGH), m);
    this.mesh.name = 'dart-score';
    this.mesh.visible = false;
    this.mesh.renderOrder = 1;
  }

  private chance() {
    this.seed = (this.seed * 16807) % 2147483647;
    return this.seed / 2147483647;
  }
  /** One line of chalk between points in meters, a little unsteady. */
  private stroke(points: number[][], thick: number) {
    const { g } = this;
    const off = () => (this.chance() - 0.5) * 0.0007;
    g.lineWidth = thick * SCALE;
    g.beginPath();
    points.forEach(([x, y], i) => {
      g[i ? 'lineTo' : 'moveTo']((x + off()) * SCALE, (y + off()) * SCALE);
    });
    g.stroke();
  }
  /** Writes a word in the middle around x. high: the height of its letters. */
  private write(word: string, x: number, y: number, high: number, wide = Infinity) {
    const k = high / 6;
    const step = Math.min(k * 5.7, wide / word.length);
    const s = Math.min(k, step / 5.4);
    const from = x - (step * word.length) / 2 + (step - 4 * s) / 2;
    [...word].forEach((c, i) => {
      for (const line of (LETTERS[c] ?? '').split('|'))
        if (line)
          this.stroke(
            line.split(' ').map(p => [from + i * step + +p[0] * s, y + +p[1] * k]),
            0.0011 + high * 0.055,
          );
    });
  }

  /** A ring of chalk that overlaps a little at its end. */
  private ring(x: number, y: number, wide: number, high: number, thick: number) {
    this.stroke(
      Array.from({ length: 26 }, (_, k) => {
        const a = (k / 24) * 2 * Math.PI - 2;
        return [x + Math.cos(a) * wide, y + Math.sin(a) * (high + k * 0.00005)];
      }),
      thick,
    );
  }
  /** The numbers in the middle, on the line of the slate, and on both sides a stroke, a cross, and a ring around it. */
  private cricket(s: Slate) {
    const half = MIDDLE - 0.01;
    const top = HEAD + 0.043;
    const row = 0.0355;
    const R = 0.0125;
    NUMBERS.forEach((n, i) => {
      const y = top + i * row;
      const done = s.marks!.slice(0, s.two ? 2 : 1).every(m => m[i] >= CLOSED);
      this.write(n === 25 ? 'BULL' : String(n), MIDDLE, y, 0.024, 0.06);
      if (done)
        this.stroke(
          [
            [MIDDLE - 0.027, y + 0.016],
            [MIDDLE + 0.027, y + 0.008],
          ],
          0.0024,
        );
      s.marks!.forEach((m, k) => {
        const x = k ? WIDE - 0.029 : 0.029;
        const c = y + 0.012;
        const d = 0.0085;
        if (m[i] > 0)
          this.stroke(
            [
              [x - d, c + d],
              [x + d, c - d],
            ],
            0.0026,
          );
        if (m[i] > 1)
          this.stroke(
            [
              [x - d, c - d],
              [x + d, c + d],
            ],
            0.0026,
          );
        if (m[i] > 2) this.ring(x, c, R + 0.001, R, 0.0024);
      });
    });
    s.columns.forEach((c, k) => {
      const x = k ? WIDE - MIDDLE / 2 : MIDDLE / 2;
      const y = top + NUMBERS.length * row + 0.003;
      const v = c.scores.at(-1);
      const above = s.two ? HEAD + 0.01 : y;
      if (s.two && c.name) {
        this.write(c.name, x, above, 0.016, half);
        if (c.turn)
          this.stroke(
            [
              [x - 0.026, above + 0.0225],
              [x + 0.026, above + 0.0215],
            ],
            0.0022,
          );
      }
      if (v === undefined) return;
      if (!s.two) this.write(c.name, MIDDLE / 2, y + 0.004, 0.017, half);
      this.write(v, x, y, 0.025, half);
      if (c.won) this.ring(x, y + 0.0125, Math.min(0.038, v.length * 0.012 + 0.01), 0.0175, 0.0022);
    });
  }

  /** Wipes the slate and writes the score. null leaves it empty. */
  show(s: Slate | null) {
    const said = s ? JSON.stringify(s) : '';
    if (said === this.said) return;
    this.said = said;
    const { g, canvas } = this;
    g.globalCompositeOperation = 'source-over';
    g.clearRect(0, 0, canvas.width, canvas.height);
    this.mesh.visible = !!s;
    if (!s) return;
    this.seed = 77;
    g.strokeStyle = '#fff';
    g.lineCap = g.lineJoin = 'round';
    const half = MIDDLE - 0.01;
    const left = MIDDLE / 2;
    const right = WIDE - MIDDLE / 2;
    s.head.forEach((w, i) => this.write(w, i ? right : left, 0.017, 0.02, half));
    if (s.marks) this.cricket(s);
    else
      s.columns.forEach((c, i) => {
        const x = i ? right : left;
        let y = HEAD + 0.012;
        if (c.name) {
          this.write(c.name, x, y, 0.016, half);
          if (c.turn)
            this.stroke(
              [
                [x - 0.026, y + 0.0225],
                [x + 0.026, y + 0.0215],
              ],
              0.0022,
            );
          y += 0.034;
        }
        const room = Math.floor((HIGH - 0.012 - y) / 0.042);
        const list = c.scores.slice(-room);
        list.forEach((v, n) => {
          const last = n === list.length - 1;
          const w = (v.length * 0.0055 * 5.7) / 1.6;
          this.write(v, x, y, 0.03, half);
          if (!last)
            this.stroke(
              [
                [x - w - 0.004, y + 0.02],
                [x + w + 0.004, y + 0.01],
              ],
              0.0024,
            );
          else if (c.won) {
            const ring = Array.from({ length: 26 }, (_, k) => {
              const a = (k / 24) * 2 * Math.PI - 2;
              return [x + Math.cos(a) * Math.min(0.038, w + 0.012), y + 0.015 + Math.sin(a) * (0.0215 + k * 0.00005)];
            });
            this.stroke(ring, 0.0022);
          }
          y += 0.042;
        });
      });
    s.darts.forEach((v, n) => this.write(v, right, HEAD + 0.018 + n * 0.042, 0.024, half));
    // Chalk catches only the high spots of the slate: small gaps, always the same
    g.globalCompositeOperation = 'destination-out';
    for (let i = 0; i < 26000; i++) {
      g.globalAlpha = 0.25 + this.chance() * 0.6;
      const r = 1 + this.chance() * 2.2;
      g.fillRect(this.chance() * canvas.width, this.chance() * canvas.height, r, r);
    }
    g.globalAlpha = 1;
    g.globalCompositeOperation = 'source-over';
    this.picture.needsUpdate = true;
    touch(this.mesh.material as THREE.Material);
  }
}
