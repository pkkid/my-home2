// Minefield on the PC of bedroom A: a lawn with mines under it. Uncover everything else. The numbers say how many mines lie around a place.
import { COLS, Field, MINES, ROWS } from './minefield-rules';
import { clock, type Game, type Kit } from './kit';

const FONT = 'system-ui, "Segoe UI", Roboto, sans-serif';
const LIGHT = '#ffe2b2';
const DARK = '#1f2a30';
const COLORS = ['', '#2f6fb0', '#2f7a3a', '#c23b2e', '#5b3f9b', '#8a4a1c', '#1c7d80', '#2a2a2a', '#6a6a6a'];
const HOLD = 0.38;
interface Button {
  id: string;
  label: string;
  x: number;
  y: number;
  w: number;
  h: number;
}

export class Minefield implements Game {
  readonly mouse = true;
  readonly hints: [string, string][];
  field = new Field(Math.random);
  private time = 0;
  private size: number;
  private x: number;
  private y: number;
  private buttons: Button[];
  private flagging = false;
  private shine = -1;
  private shineLeft = 0;
  private changed = true;
  private over = -1;
  private finger: { q: number; t: number } | null = null;
  private pop = new Map<number, number>();
  private note = '';
  private noteLeft = 0;
  private since = 0;
  private record = false;
  private second = 0;

  constructor(private kit: Kit) {
    const { w, h } = kit;
    this.size = Math.floor(Math.min(50, (w - 226) / COLS, (h - 24) / ROWS));
    const wide = COLS * this.size;
    const side = 190;
    const all = wide + 24 + side;
    this.x = Math.round((w - all) / 2);
    this.y = Math.round((h - ROWS * this.size) / 2);
    const x = this.x + wide + 24;
    this.hints = kit.touch
      ? []
      : [
          ['E', 'Uncover'],
          ['F', 'Flag'],
          ['H', 'Hint'],
        ];
    this.buttons = [...(kit.touch ? [['flag', 'Flags']] : []), ['hint', 'Hint'], ['new', 'New field']].map(
      ([id, label], i) => ({ id, label, x, y: 262 + i * 66, w: side, h: 54 }),
    );
  }

  // ------------------------------------------------ what the visitor does

  private at(x: number, y: number) {
    const i = Math.floor((x - this.x) / this.size);
    const j = Math.floor((y - this.y) / this.size);
    return i >= 0 && j >= 0 && i < COLS && j < ROWS ? j * COLS + i : -1;
  }
  private say(text: string) {
    this.note = text;
    this.noteLeft = 3;
  }
  private dig(q: number) {
    const {
      field,
      kit: { chip },
    } = this;
    const out = field.dig(q);
    this.shine = -1;
    this.changed = true;
    if (!out.length) return;
    this.since = 0;
    if (field.lost >= 0) {
      chip.burst(0.7, { from: 1400, to: 60, loud: 1.5 });
      chip.tone(140, 0.5, { to: 38, shape: 'triangle', loud: 1.3 });
      return;
    }
    if (!this.kit.calm) out.forEach((p, i) => this.pop.set(p, -Math.min(0.35, i * 0.006)));
    chip.burst(0.06, { from: 2200, to: 500, loud: 0.9 });
    if (out.length > 6) chip.tune([392, 494, 587], 0.05, { shape: 'triangle', loud: 0.6 });
    if (field.won) {
      const best = this.kit.best.get();
      this.record = best === null || this.time < best;
      this.kit.best.set(this.time);
      chip.tune([523, 659, 784, 1047, 1319], 0.1, { shape: 'triangle' });
    }
  }
  private mark(q: number) {
    if (q >= 0 && this.field.mark(q)) {
      this.kit.chip.tone(this.field.flag[q] ? 740 : 520, 0.06, { shape: 'triangle' });
      this.changed = true;
    }
  }
  private choose(id: string) {
    this.changed = true;
    this.kit.chip.tone(620, 0.05, { shape: 'triangle', loud: 0.7 });
    if (id === 'flag') {
      this.flagging = !this.flagging;
      return;
    }
    if (id === 'new') {
      this.field = new Field(Math.random);
      this.time = this.second = 0;
      this.shine = -1;
      this.noteLeft = 0;
      this.pop.clear();
      return;
    }
    if (this.field.over) return;
    const q = this.field.hint();
    if (q < 0) return;
    if (this.field.flag[q]) this.say('This flag is wrong');
    this.shine = q;
    this.shineLeft = 2.5;
  }
  /** F and the right mouse button set a flag where the arrow is. */
  press(what: string) {
    if (what === 'KeyF' || what === 'MouseRight') this.mark(this.over);
    if (what === 'KeyH') this.choose('hint');
    if (what === 'KeyN') this.choose('new');
  }
  point(x: number, y: number, what: 'move' | 'down' | 'up', finger: boolean) {
    const q = this.at(x, y);
    if (q !== this.over) {
      this.over = q;
      this.changed = true;
    }
    if (what === 'down') {
      const b = this.buttons.find(b => x > b.x && x < b.x + b.w && y > b.y - 5 && y < b.y + b.h + 5);
      if (b) {
        this.choose(b.id);
        return;
      }
      if (q < 0) return;
      if (this.field.over) {
        if (this.since > 0.8) this.choose('new');
        return;
      }
      if (finger && !this.flagging) this.finger = { q, t: 0 };
      else if (this.flagging && !this.field.open[q]) this.mark(q);
      else this.dig(q);
    } else if (this.finger && q !== this.finger.q) this.finger = null;
    if (what === 'up') {
      if (this.finger) this.dig(this.finger.q);
      this.finger = null;
      if (finger) this.over = -1;
    }
  }
  /** For the arrow keys: every place and button. */
  spots(): [number, number][] {
    const { size: s } = this;
    return [
      ...Array.from(
        { length: COLS * ROWS },
        (_, q) => [this.x + ((q % COLS) + 0.5) * s, this.y + (Math.floor(q / COLS) + 0.5) * s] as [number, number],
      ),
      ...this.buttons.map(b => [b.x + b.w / 2, b.y + b.h / 2] as [number, number]),
    ];
  }

  // ------------------------------------------------ time and picture

  tick(dt: number) {
    let news = this.changed;
    this.changed = false;
    const { field } = this;
    this.since += dt;
    if (field.begun && !field.over) this.time += dt;
    if (Math.floor(this.time) !== this.second) {
      this.second = Math.floor(this.time);
      news = true;
    }
    if (this.finger && (this.finger.t += dt) > HOLD) {
      this.mark(this.finger.q);
      this.finger = null;
      news = true;
    } // a finger that stays sets a flag
    if (this.shine >= 0) {
      news = true;
      if ((this.shineLeft -= dt) <= 0) this.shine = -1;
    }
    if (this.noteLeft > 0 && (this.noteLeft -= dt) <= 0) news = true;
    for (const [q, t] of this.pop) {
      news = true;
      if (t > 0.16) this.pop.delete(q);
      else this.pop.set(q, t + dt);
    }
    return news || (field.over && this.since < 1.2);
  }
  draw(g: CanvasRenderingContext2D) {
    const {
      field,
      size: s,
      kit: { w, h },
    } = this;
    g.fillStyle = '#24483a';
    g.fillRect(0, 0, w, h);
    g.textAlign = 'center';
    g.textBaseline = 'middle';
    g.fillStyle = '#17332a';
    g.beginPath();
    g.roundRect(this.x - 6, this.y - 6, COLS * s + 12, ROWS * s + 12, 10);
    g.fill();
    for (let q = 0; q < COLS * ROWS; q++) {
      const i = q % COLS;
      const j = Math.floor(q / COLS);
      const x = this.x + i * s;
      const y = this.y + j * s;
      const odd = (i + j) % 2;
      const t = this.pop.get(q);
      const shown = field.open[q] && (t === undefined || t >= 0);
      const end = field.lost >= 0;
      if (shown) {
        g.fillStyle = odd ? '#dccba6' : '#e6d7b5';
        g.fillRect(x, y, s, s);
        if (field.count[q]) {
          g.fillStyle = COLORS[field.count[q]];
          g.font = `750 ${Math.round(s * 0.58)}px ${FONT}`;
          g.fillText(String(field.count[q]), x + s / 2, y + s / 2 + 2);
        }
        if (t !== undefined) {
          g.globalAlpha = 1 - t / 0.16;
          this.grass(g, x, y, s, odd, false);
          g.globalAlpha = 1;
        }
      } else if (end && field.mine[q] && !field.flag[q]) {
        g.fillStyle = q === field.lost ? '#d8402f' : '#a98f63';
        g.fillRect(x, y, s, s);
        this.bomb(g, x + s / 2, y + s / 2, s * 0.25);
      } else {
        this.grass(g, x, y, s, odd, q === this.over && !field.over);
        if (field.flag[q]) {
          this.pole(g, x, y, s);
          if (end && !field.mine[q]) {
            g.strokeStyle = '#1c1f1c';
            g.lineWidth = 5;
            g.beginPath();
            g.moveTo(x + 9, y + 9);
            g.lineTo(x + s - 9, y + s - 9);
            g.moveTo(x + s - 9, y + 9);
            g.lineTo(x + 9, y + s - 9);
            g.stroke();
          }
        }
      }
      if (field.open[q] && q === this.over && field.count[q] && !field.over) {
        g.strokeStyle = 'rgb(60 50 30 / 45%)';
        g.lineWidth = 2.5;
        g.strokeRect(x + 2, y + 2, s - 4, s - 4);
      }
      if (q === this.shine) {
        g.strokeStyle = LIGHT;
        g.lineWidth = 6;
        g.strokeRect(x + 3, y + 3, s - 6, s - 6);
      }
    }
    const { x, w: bw } = this.buttons[0];
    const best = this.kit.best.get();
    g.textAlign = 'left';
    g.textBaseline = 'alphabetic';
    g.fillStyle = 'rgb(255 255 255 / 72%)';
    g.font = `500 19px ${FONT}`;
    g.fillText('Mines', x, 40);
    g.fillText('Time', x, 122);
    if (best !== null) g.fillText(`Best ${clock(best)}`, x, 204);
    g.fillStyle = '#fff';
    g.font = `650 36px ${FONT}`;
    g.fillText(String(Math.max(0, MINES - field.flags)), x, 78);
    g.fillText(clock(this.time), x, 160);
    g.textAlign = 'center';
    g.textBaseline = 'middle';
    for (const b of this.buttons) {
      const lit = b.id === 'flag' ? this.flagging : b.id === 'new' && field.over;
      g.globalAlpha = b.id !== 'new' && field.over ? 0.45 : 1;
      g.fillStyle = lit ? LIGHT : '#f1ecdf';
      g.beginPath();
      g.roundRect(b.x, b.y, b.w, b.h, 9);
      g.fill();
      g.fillStyle = DARK;
      g.font = `650 21px ${FONT}`;
      g.fillText(
        b.id === 'flag' ? (this.flagging ? 'Flags: on' : 'Flags: off') : b.label,
        b.x + b.w / 2,
        b.y + b.h / 2 + 1,
      );
    }
    g.globalAlpha = 1;
    const line = this.noteLeft > 0 ? this.note : !field.begun ? 'Start anywhere' : '';
    if (line) {
      g.fillStyle = LIGHT;
      g.font = `600 18px ${FONT}`;
      g.fillText(line, x + bw / 2, 484);
    }
    if (field.over && this.since > 0.6) {
      const cx = this.x + (COLS * s) / 2;
      const cy = h / 2;
      g.fillStyle = 'rgb(16 30 26 / 84%)';
      g.beginPath();
      g.roundRect(cx - 220, cy - 75, 440, 150, 18);
      g.fill();
      g.fillStyle = LIGHT;
      g.font = `700 40px ${FONT}`;
      g.fillText(field.won ? (this.record ? 'New best' : 'All clear') : 'Boom', cx, cy - 24);
      g.fillStyle = '#fff';
      g.font = `500 23px ${FONT}`;
      g.fillText(
        field.won ? clock(this.time) : `${field.left} left. ${this.kit.touch ? 'Tap' : 'E'} to try again`,
        cx,
        cy + 28,
      );
    }
  }
  private grass(g: CanvasRenderingContext2D, x: number, y: number, s: number, odd: number, lit: boolean) {
    g.fillStyle = lit ? '#a5dc74' : odd ? '#74b54c' : '#80c156';
    g.fillRect(x, y, s, s);
    g.fillStyle = 'rgb(255 255 255 / 16%)';
    g.fillRect(x, y, s, 3);
    g.fillStyle = 'rgb(20 50 15 / 20%)';
    g.fillRect(x, y + s - 4, s, 4);
  }
  private pole(g: CanvasRenderingContext2D, x: number, y: number, s: number) {
    g.fillStyle = 'rgb(20 40 15 / 35%)';
    g.beginPath();
    g.ellipse(x + s * 0.5, y + s * 0.82, s * 0.2, s * 0.06, 0, 0, 7);
    g.fill();
    g.fillStyle = '#f6f2e6';
    g.fillRect(x + s * 0.38, y + s * 0.18, s * 0.08, s * 0.64);
    g.fillStyle = '#d8402f';
    g.beginPath();
    g.moveTo(x + s * 0.46, y + s * 0.18);
    g.lineTo(x + s * 0.8, y + s * 0.34);
    g.lineTo(x + s * 0.46, y + s * 0.51);
    g.fill();
  }
  private bomb(g: CanvasRenderingContext2D, x: number, y: number, r: number) {
    g.strokeStyle = g.fillStyle = '#23262b';
    g.lineWidth = r * 0.3;
    g.lineCap = 'round';
    g.beginPath();
    for (let k = 0; k < 4; k++) {
      const a = (k * Math.PI) / 4;
      const c = Math.cos(a) * r * 1.4;
      const d = Math.sin(a) * r * 1.4;
      g.moveTo(x - c, y - d);
      g.lineTo(x + c, y + d);
    }
    g.stroke();
    g.beginPath();
    g.arc(x, y, r, 0, 7);
    g.fill();
    g.fillStyle = 'rgb(255 255 255 / 75%)';
    g.beginPath();
    g.arc(x - r * 0.35, y - r * 0.35, r * 0.24, 0, 7);
    g.fill();
  }
}
export const start = (kit: Kit) => new Minefield(kit);
