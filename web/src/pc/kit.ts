// What every game on the PCs shares: how it is told what the visitor does, small letters made of pixels, and sounds made from numbers.
import type { Sounds } from '../engine/sound';

/** What is held down. x, y: the direction as a number from -1 to 1, up is positive. A stick can say less than 1. */
export interface Pad {
  left: boolean;
  right: boolean;
  up: boolean;
  down: boolean;
  go: boolean;
  x: number;
  y: number;
}
export type Press = 'left' | 'right' | 'up' | 'down' | 'go' | (string & {});
export interface Kit {
  /** The size of the picture, in pixels. */
  w: number;
  h: number;
  touch: boolean;
  calm: boolean;
  chip: Chip;
  /** From now on the results belong to another list of the same game, one of `lists` in games.ts. */
  list: (id: string) => void;
  /** The best result of this visit, kept until the page is closed. */
  best: {
    get: () => number | null;
    set: (v: number) => void;
  };
}
export interface Game {
  /** The walking keys and the stick belong to it. */
  steers?: boolean;
  /** It is played with an arrow on the screen. */
  mouse?: boolean;
  /** What the large button does, on phones. */
  button?: string;
  /** Other keys it uses, by code, though they do something else in the house. */
  keys?: RegExp;
  hints: [string, string][];
  /** Goes on for a moment. Returns whether the picture has changed. */
  tick(dt: number, pad: Pad): boolean;
  draw(g: CanvasRenderingContext2D): void;
  press?(what: Press): void;
  /** The arrow, or a finger. finger: it was a finger, which hides what it points at. */
  point?(x: number, y: number, what: 'move' | 'down' | 'up', finger: boolean): void;
  /** Where the arrow goes with the arrow keys. */
  spots?(): [number, number][];
  /** The visitor stopped playing. */
  end?(): void;
}
export type Start = (kit: Kit) => Game;

// ------------------------------------------------ pictures

/** A small canvas to draw on. */
export function paper(w: number, h: number) {
  const c = document.createElement('canvas');
  c.width = w;
  c.height = h;
  const g = c.getContext('2d')!;
  g.imageSmoothingEnabled = false;
  return g;
}

/** Letters five pixels high. */
const ROWS = `
A .###. #...# ##### #...# #...#|B ####. #...# ####. #...# ####.|C .#### #.... #.... #.... .####|D ####. #...# #...# #...# ####.|E ##### #.... ####. #.... #####|F ##### #.... ####. #.... #....
G .#### #.... #..## #...# .####|H #...# #...# ##### #...# #...#|I ### .#. .#. .#. ###|J ..### ...#. ...#. #..#. .##..|K #...# #..#. ###.. #..#. #...#|L #.... #.... #.... #.... #####
M #...# ##.## #.#.# #...# #...#|N #...# ##..# #.#.# #..## #...#|O .###. #...# #...# #...# .###.|P ####. #...# ####. #.... #....|Q .###. #...# #.#.# #..#. .##.#|R ####. #...# ####. #..#. #...#
S .#### #.... .###. ....# ####.|T ##### ..#.. ..#.. ..#.. ..#..|U #...# #...# #...# #...# .###.|V #...# #...# #...# .#.#. ..#..|W #...# #...# #.#.# ##.## #...#|X #...# .#.#. ..#.. .#.#. #...#
Y #...# .#.#. ..#.. ..#.. ..#..|Z ##### ...#. ..#.. .#... #####|0 .##. #..# #..# #..# .##.|1 .#. ##. .#. .#. ###|2 ###. ...# .##. #... ####|3 ###. ...# .##. ...# ###.
4 #..# #..# #### ...# ...#|5 #### #... ###. ...# ###.|6 .##. #... ###. #..# .##.|7 #### ...# ..#. .#.. .#..|8 .##. #..# .##. #..# .##.|9 .##. #..# .### ...# .##.
! # # # . #|. . . . . #|, .. .. .. .# #.|: . # . # .|? ###. ...# .##. .... .#..|- ... ... ### ... ...|% #..# ..#. .#.. #... #..#|' # # . . .|/ ...# ..#. ..#. .#.. #...|+ ... .#. ### .#. ...|( .# #. #. #. .#|) #. .# .# .# #.`;
const FONT = new Map<string, string[]>();
for (const l of ROWS.trim().split(/[\n|]/)) {
  const [name, ...rows] = l.split(' ');
  FONT.set(name, rows);
}
const each = (text: string, f: (rows: string[], x: number) => void) => {
  let x = 0;
  for (const c of text.toUpperCase()) {
    const rows = FONT.get(c);
    if (rows) {
      f(rows, x);
      x += rows[0].length + 1;
    } else x += 4;
  }
  return x - 1;
};
/** How wide a line of small letters is. */
export const wide = (text: string, size = 1) => each(text, () => {}) * size;
/** Writes small letters. x: the left edge, the middle, or the right edge. */
export function write(
  g: CanvasRenderingContext2D,
  text: string,
  x: number,
  y: number,
  color: string,
  { size = 1, at = 'left', shade = '' }: { size?: number; at?: 'left' | 'middle' | 'right'; shade?: string } = {},
) {
  const x0 = Math.round(at === 'left' ? x : at === 'middle' ? x - wide(text, size) / 2 : x - wide(text, size));
  if (shade) write(g, text, x0 + size, y + size, shade, { size });
  g.fillStyle = color;
  each(text, (rows, dx) => {
    rows.forEach((r, j) => {
      for (let i = 0; i < r.length; i++) if (r[i] === '#') g.fillRect(x0 + (dx + i) * size, y + j * size, size, size);
    });
  });
}
/** A picture from rows of letters, each of them a color. Everything else is see-through. */
export function sprite(rows: string[], colors: Record<string, string>) {
  const g = paper(Math.max(...rows.map(r => r.length)), rows.length);
  rows.forEach((r, y) => {
    for (let x = 0; x < r.length; x++) {
      const c = colors[r[x]];
      if (c) {
        g.fillStyle = c;
        g.fillRect(x, y, 1, 1);
      }
    }
  });
  return g.canvas;
}
/** The same numbers in the same order for the same seed. */
export function dice(seed: number) {
  let s = seed >>> 0;
  return () => {
    s = (s + 0x6d2b79f5) >>> 0;
    let t = Math.imul(s ^ (s >>> 15), 1 | s);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 2 ** 32;
  };
}
export const clock = (s: number) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}`;

// ------------------------------------------------ sounds

/** The small speaker of a PC. It goes through the same output as everything in the house, so the mute key works for it too. */
export class Chip {
  private hums = new Set<{ osc: OscillatorNode; gain: GainNode }>();
  private hiss: AudioBuffer | null = null;
  private playing = 0;
  constructor(private sounds: Sounds) {}
  private get out() {
    return this.sounds.awake ? this.sounds.music : null;
  }
  /** One tone. to: the pitch it glides to. */
  tone(from: number, last = 0.1, { to = from, shape = 'square' as OscillatorType, loud = 1, wait = 0 } = {}) {
    const { out } = this;
    if (!out || this.playing > 20) return;
    const { ctx } = out;
    const t = ctx.currentTime + wait;
    const o = ctx.createOscillator();
    const g = ctx.createGain();
    const top = 0.035 * loud * (shape === 'sine' || shape === 'triangle' ? 2.4 : 1);
    o.type = shape;
    o.frequency.setValueAtTime(from, t);
    if (to !== from) o.frequency.exponentialRampToValueAtTime(Math.max(20, to), t + last);
    g.gain.setValueAtTime(0, t);
    g.gain.linearRampToValueAtTime(top, t + 0.004);
    g.gain.setValueAtTime(top, t + last * 0.4);
    g.gain.exponentialRampToValueAtTime(1e-4, t + last);
    o.connect(g).connect(out.out);
    o.start(t);
    o.stop(t + last + 0.02);
    this.playing++;
    o.onended = () => {
      this.playing--;
      o.disconnect();
      g.disconnect();
    };
  }
  /** Several tones, one after the other. */
  tune(notes: number[], each = 0.09, options: { shape?: OscillatorType; loud?: number } = {}) {
    notes.forEach((n, i) => {
      if (n) this.tone(n, each * 1.5, { ...options, wait: i * each });
    });
  }
  /** A short rush of noise that gets duller: a burst, or a card on a table. */
  burst(last = 0.3, { from = 3000, to = 200, loud = 1 } = {}) {
    const { out } = this;
    if (!out || this.playing > 20) return;
    const { ctx } = out;
    const t = ctx.currentTime;
    if (!this.hiss) {
      const b = (this.hiss = ctx.createBuffer(1, ctx.sampleRate, ctx.sampleRate));
      const a = b.getChannelData(0);
      for (let i = 0; i < a.length; i++) a[i] = Math.random() * 2 - 1;
    }
    const s = ctx.createBufferSource();
    const f = ctx.createBiquadFilter();
    const g = ctx.createGain();
    s.buffer = this.hiss;
    f.type = 'lowpass';
    f.frequency.setValueAtTime(from, t);
    f.frequency.exponentialRampToValueAtTime(to, t + last);
    g.gain.setValueAtTime(0.11 * loud, t);
    g.gain.exponentialRampToValueAtTime(1e-4, t + last);
    s.connect(f).connect(g).connect(out.out);
    s.start(t, Math.random() * 0.5);
    s.stop(t + last);
    this.playing++;
    s.onended = () => {
      this.playing--;
      for (const n of [s, f, g]) n.disconnect();
    };
  }
  /** A tone that goes on until `still` is called. Returns how to change it. */
  hum(shape: OscillatorType = 'sawtooth') {
    const { out } = this;
    if (!out) return null;
    const { ctx } = out;
    const osc = ctx.createOscillator();
    const gain = ctx.createGain();
    const f = ctx.createBiquadFilter();
    osc.type = shape;
    f.type = 'lowpass';
    f.frequency.value = 420;
    gain.gain.value = 0;
    osc.connect(f).connect(gain).connect(out.out);
    osc.start();
    const h = { osc, gain };
    this.hums.add(h);
    return (pitch: number, loud: number) => {
      const t = ctx.currentTime;
      osc.frequency.setTargetAtTime(pitch, t, 0.06);
      gain.gain.setTargetAtTime(0.05 * loud, t, 0.08);
    };
  }
  still() {
    const { out } = this;
    for (const { osc, gain } of this.hums) {
      if (out) {
        gain.gain.setTargetAtTime(0, out.ctx.currentTime, 0.05);
        osc.stop(out.ctx.currentTime + 0.4);
      } else osc.stop();
    }
    this.hums.clear();
  }
}
