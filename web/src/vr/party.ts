// Block Party, the game on the VR headset: blocks come down a street at night, and two sabers slice them to the music. W and D swing the right saber
// up and to the right, A and S the left one to the left and down. What a cut is worth is in party-rules.ts, and the picture is drawn by stage.ts.
import { PartySound, type Out } from './party-sound';
import { hand, rank, Round, STEPS, type Block, type Cut, type Level, type Way } from './party-rules';
import { RECORDS, type Record as Vinyl } from './songs';
import {
  add,
  cross,
  mix3,
  mul,
  spin,
  Stage,
  sub,
  times,
  turned,
  unit,
  type Look,
  type Moment,
  type Quat,
  type V3,
} from './stage';

export interface Host {
  /** Where sound goes, as soon as it is allowed. */
  audio(): Out | null;
  calm: boolean;
  touch: boolean;
  /** A weaker graphics card. */
  lite: boolean;
  /** Best results and the like, as text. */
  keep: { get(k: string): string | null; set(k: string, v: string): void };
  /** The visitor takes the headset off. */
  leave(): void;
}
const KEYS: Record<string, Way> = {
  KeyW: 'W',
  ArrowUp: 'W',
  KeyA: 'A',
  ArrowLeft: 'A',
  KeyS: 'S',
  ArrowDown: 'S',
  KeyD: 'D',
  ArrowRight: 'D',
};
const WAYS: Way[] = ['W', 'A', 'S', 'D'];
const LEVELS: Level[] = ['easy', 'normal', 'hard'];
const NAMES = { easy: 'Easy', normal: 'Normal', hard: 'Hard' };
/** Which way each key cuts, and how fast the blocks come, in meters a second. */
const CUTS: Record<Way, V3> = { W: [0, 1, 0], A: [-1, 0, 0], S: [0, -1, 0], D: [1, 0, 0] };
const TURN: Record<Way, number> = { W: 0, A: Math.PI / 2, S: Math.PI, D: -Math.PI / 2 };
const SPEED = { easy: 10.5, normal: 13, hard: 16 };
const HIT = -1.65;
const AHEAD = 2.2;
const SIZE = 0.44;
const BEFORE = 2.4;
const GROUND = -1.6;
const GAP = 11;
const HOUSES = 7;
/** How much is going on in each part of a song. */
const POWER: Record<string, number> = {
  intro: 0.35,
  verse: 0.55,
  pre: 0.7,
  build: 0.75,
  drop: 1,
  chorus: 1,
  break: 0.35,
  outro: 0.9,
};
const WHITE: V3 = [1, 1, 1];
const WARM: V3 = [1, 0.78, 0.36];
const clamp = (x: number, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const ease = (x: number) => {
  x = clamp(x);
  return x * x * (3 - 2 * x);
};
const dice = (n: number) => {
  const x = Math.sin(n * 127.1 + 11.7) * 43758.5453;
  return x - Math.floor(x);
};
const clock = (s: number) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}`;

/** Where a block is cut, and how far it is tilted. The same moment of a song always gives the same place. */
function place(b: Block): { at: V3; tilt: number } {
  const r = Math.floor(dice(Math.round(b.at * 1000)) * 3);
  switch (b.way) {
    case 'W': {
      const x = [-0.12, 0.16, 0.4][r];
      return { at: [x, 0.76, HIT], tilt: -x * 0.75 };
    }
    case 'S': {
      const x = [0.12, -0.16, -0.4][r];
      return { at: [x, -0.7, HIT], tilt: -x * 0.75 };
    }
    case 'A': {
      const y = [-0.22, 0.03, 0.27][r];
      return { at: [-0.98, y, HIT], tilt: -y * 0.9 };
    }
    default: {
      const y = [-0.22, 0.03, 0.27][r];
      return { at: [0.98, y, HIT], tilt: y * 0.9 };
    }
  }
}
interface Swing {
  at: number;
  to: V3;
  cut: V3;
  from: V3;
}
interface Half {
  at: V3;
  v: V3;
  turn: Quat;
  axis: V3;
  rate: number;
  clip: number[];
  color: V3;
  age: number;
}
interface Spark {
  at: V3;
  v: V3;
  age: number;
  life: number;
  color: V3;
  wide: number;
}
interface Pop {
  at: V3;
  text: string;
  small: string;
  color: V3;
  age: number;
  tall: number;
}
interface Button {
  x: number;
  y: number;
  w: number;
  h: number;
  use: () => void;
}

export class Party {
  state: 'loading' | 'menu' | 'playing' | 'results' | 'broken' = 'loading';
  round: Round | null = null;
  paused = false;
  /** For tests: plays by itself, this many seconds off at most. */
  auto: number | null = null;
  private stage: Stage;
  private sound: PartySound | null = null;
  private pickSong = 0;
  private pickLevel = 0;
  private record: Vinyl = RECORDS[0];
  private look: Look = RECORDS[0].look;
  private tape: { b: AudioBuffer; skip: number } | null = null;
  private shift = 0;
  private held = 0;
  private starting = false;
  private now = 0;
  private last = 0;
  private time = 0;
  private scroll = 0;
  private open = 0;
  private power = 0.3;
  private beat = 0;
  private hurt = 0;
  private gray = 0;
  private flash: V3 = [0, 0, HIT];
  private flashColor: V3 = [0, 0, 0];
  private bright = 0;
  private kick: V3 = [0, 0, 0];
  private over = 0;
  private news = '';
  private newsAge = 9;
  private best = false;
  private counted = -9;
  private swings: (Swing | null)[] = [null, null];
  private trails: { t: number; a: V3; b: V3 }[][] = [[], []];
  private halves: Half[] = [];
  private sparks: Spark[] = [];
  private pops: Pop[] = [];
  private learned: Record<Way, number> = { W: 0, A: 0, S: 0, D: 0 };
  private pressed: Record<Way, number> = { W: -9, A: -9, S: -9, D: -9 };
  private buttons: Button[] = [];
  private gone = false;

  constructor(
    readonly canvas: HTMLCanvasElement,
    private host: Host,
  ) {
    this.stage = new Stage(canvas, host.lite);
    this.shift = Number(host.keep.get('shift')) || 0;
    this.pickLevel = clamp(Number(host.keep.get('level') ?? 0) || 0, 0, 2);
    this.pickSong = clamp(Number(host.keep.get('song') ?? 0) || 0, 0, RECORDS.length - 1);
    this.record = RECORDS[this.pickSong];
    this.look = this.record.look;
    void this.stage.write().then(() => {
      this.state = 'menu';
      this.hear();
    });
  }
  /** What the visitor can press now. */
  get hints(): [string, string][] {
    if (this.state === 'playing')
      return [
        ['W A S D', 'Slice'],
        ['Q', 'Stop'],
      ];
    if (this.state === 'results')
      return [
        ['E', 'Again'],
        ['Q', 'Songs'],
      ];
    return [
      ['W S', 'Song'],
      ['A D', 'Difficulty'],
      ['E', 'Start'],
      ['Q', 'Take it off'],
    ];
  }

  // ------------------------------------------------ choosing, starting, stopping

  private wake() {
    if (this.sound) return this.sound;
    const o = this.host.audio();
    return (this.sound = o ? new PartySound(o) : null);
  }
  private tapeOf(r: Vinyl) {
    return this.sound!.load(r.url, r.song.lead);
  }
  /** Plays a piece of the chosen song in the menu. */
  private hear() {
    const s = this.wake();
    if (!s || this.state !== 'menu') return;
    const { song, best } = this.record;
    const i = song.parts.findIndex(p => p[1] === best);
    const from = song.parts[i][0];
    const bar = 240 / song.bpm;
    s.preview(this.tapeOf(this.record), from, from + 16 * bar).catch(() => {});
  }
  private choose(song: number, level: number) {
    const s = clamp(song, 0, RECORDS.length - 1);
    const l = clamp(level, 0, 2);
    if (s === this.pickSong && l === this.pickLevel) return;
    const other = s !== this.pickSong;
    this.pickSong = s;
    this.pickLevel = l;
    this.record = RECORDS[s];
    this.host.keep.set('song', String(s));
    this.host.keep.set('level', String(l));
    this.wake()?.pick(l + s);
    if (other) this.hear();
  }
  private async begin() {
    if (this.starting) return;
    const s = this.wake();
    if (!s) return;
    this.starting = true;
    try {
      const tape = (this.tape = await this.tapeOf(this.record));
      if (this.gone) return;
      this.round = new Round(this.record.song, LEVELS[this.pickLevel]);
      this.state = 'playing';
      this.over = 0;
      this.gray = 0;
      this.halves = [];
      this.sparks = [];
      this.pops = [];
      this.newsAge = 9;
      this.best = false;
      this.counted = -9;
      this.swings = [null, null];
      this.host.keep.set('shift', String(this.shift));
      s.play(tape, -BEFORE);
      s.tune(this.record.tune);
    } catch (e) {
      console.warn('The song did not load:', (e as Error).message);
      this.news = 'That song did not load. Try again in a moment.';
      this.newsAge = 0;
    } finally {
      this.starting = false;
    }
  }
  private toMenu() {
    this.sound?.stop(0.4);
    this.state = 'menu';
    this.round = null;
    this.gray = 0;
    this.hear();
  }
  private finish() {
    const r = this.round!;
    this.state = 'results';
    this.over = 0;
    this.sound?.stop(r.failed ? 0.1 : 1.2);
    if (r.failed) return;
    const key = `${this.record.id}:${r.level}`;
    const old = this.result(this.record, r.level);
    if (!old || r.score > old.score) {
      this.best = !!old;
      this.host.keep.set(key, `${r.score} ${r.accuracy.toFixed(1)}`);
    }
    this.sound?.tune([...this.record.tune, this.record.tune[0] + 12, this.record.tune[2] + 12], 0.1);
  }
  private result(v: Vinyl, l: Level) {
    const [score, accuracy] = (this.host.keep.get(`${v.id}:${l}`) ?? '').split(' ').map(Number);
    return accuracy ? { score, accuracy } : null;
  }
  /** The game waits, for example while the first page is open. */
  pause(on: boolean) {
    if (on === this.paused) return;
    this.paused = on;
    if (this.state !== 'playing' || !this.sound || !this.tape) {
      if (on) this.sound?.stop(0.2);
      else this.hear();
      return;
    }
    if (on) {
      this.held = this.now;
      this.sound.stop(0.05);
    } else if (!this.round!.failed) this.sound.play(this.tape, Math.max(-BEFORE, this.held - 1.2)); // a little earlier, to find the beat again
  }
  /** One step out. */
  private back() {
    this.sound?.pick(-2);
    if (this.state === 'playing' || this.state === 'results') this.toMenu();
    else this.host.leave();
  }
  end() {
    this.gone = true;
    this.sound?.end();
    this.stage.close();
  }

  // ------------------------------------------------ keys and fingers

  /** at: when it happened, as in an event of the browser. Returns whether the key was for the game. */
  key(code: string, down: boolean, at = performance.now(), again = false) {
    const way = KEYS[code];
    if (!down) return !!way;
    if (this.paused) return false;
    if (code === 'KeyQ' || code === 'Backspace') {
      if (!again) this.back();
      return true;
    }
    const go = /^(KeyE|Enter|NumpadEnter|Space)$/.test(code);
    if (!way && !go && code !== 'KeyF') return false;
    if (again) return true;
    if (this.state === 'playing') {
      if (way) this.swing(way, at);
    } else if (this.state === 'menu') {
      if (go) void this.begin();
      else if (way)
        this.choose(
          this.pickSong + (way === 'S' ? 1 : way === 'W' ? -1 : 0),
          this.pickLevel + (way === 'D' ? 1 : way === 'A' ? -1 : 0),
        );
    } else if (this.state === 'results' && this.over > 0.5) {
      if (go) void this.begin();
      else if (code === 'KeyF') this.adjust();
    }
    return true;
  }
  /** A finger or a click, from 0 to 1 across the canvas. While playing, the side that was touched says which way to cut. */
  touch(x: number, y: number, at = performance.now()) {
    if (this.paused) return;
    if (this.state === 'playing') {
      const a = (x - 0.5) * Math.max(1, this.stage.aspect);
      const b = 0.5 - y;
      if (b > 0.42 && x < 0.16) {
        this.back();
        return;
      }
      this.swing(Math.abs(a) > Math.abs(b) ? (a > 0 ? 'D' : 'A') : b > 0 ? 'W' : 'S', at);
      return;
    }
    const px = x * 2 - 1;
    const py = 1 - y * 2;
    for (const b of this.buttons)
      if (Math.abs(px - b.x) < b.w && Math.abs(py - b.y) < b.h) {
        b.use();
        return;
      }
    if (!this.sound) this.hear();
  }
  private swing(way: Way, ms: number) {
    const r = this.round!;
    const h = hand(way);
    const now = this.sound!.heard(ms) - this.shift;
    const cut = r.failed ? null : r.swing(way, now);
    this.pressed[way] = this.time;
    let to: V3 = [...mul(CUTS[way], way === 'W' || way === 'S' ? 0.72 : 0.95).slice(0, 2), HIT] as V3;
    if (cut) {
      to = this.sliced(cut);
      this.sound!.cut(cut.points, h ? 1 : -1);
    } else this.sound!.swish(h ? 1 : -1);
    const old = this.saber(h, this.time);
    this.swings[h] = {
      at: this.time,
      to: [to[0], to[1], clamp(to[2], -2.1, -1.3)],
      cut: cut ? this.course(cut.block) : CUTS[way],
      from: unit(sub(old.b, old.a)),
    };
  }
  /** Which way a block wants to be cut, with its tilt. */
  private course(b: Block) {
    return turned(spin([0, 0, 1], TURN[b.way] + place(b).tilt), [0, 1, 0]);
  }
  private sliced({ block: b, points, grade, worth }: Cut): V3 {
    const { calm } = this.host;
    const p = this.where(b, this.now);
    const way = this.course(b);
    const color = this.color(b.way);
    const q = p.turn;
    const side = cross(way, [0, 0, 1]);
    const off = (dice(b.n) - 0.5) * 0.12;
    const v = -1.2;
    for (const s of [1, -1]) {
      const n = mul(side, s);
      const local = turned([-q[0], -q[1], -q[2], q[3]], n);
      this.halves.push({
        at: p.at,
        v: [n[0] * 1.5 + way[0] * 1.8, n[1] * 1.5 + way[1] * 1.8 + 0.3, v - dice(b.n + s) * 1.5],
        turn: q,
        axis: unit([way[1] + 0.2, -way[0], s * 0.7]),
        rate: s * (4 + dice(b.n + 3) * 4),
        clip: [...local, off * s],
        color,
        age: 0,
      });
    }
    const n = Math.round((this.host.lite ? 14 : 26) * (0.6 + points / 160));
    for (let i = 0; i < n; i++) {
      const a = (dice(b.n * 31 + i) - 0.5) * 2.2;
      const k = 2 + dice(b.n * 17 + i) * 6;
      const c = Math.cos(a);
      const s = Math.sin(a);
      this.sparks.push({
        at: add(p.at, side, (dice(i + b.n) - 0.5) * 0.3),
        v: [(way[0] * c - way[1] * s) * k, (way[1] * c + way[0] * s) * k, (dice(b.n * 7 + i) - 0.35) * 5],
        age: 0,
        life: 0.25 + dice(b.n * 3 + i) * 0.4,
        color: i % 3 ? color : WHITE,
        wide: 0.008 + dice(i) * 0.008,
      });
    }
    this.pops.push({
      at: add(add(p.at, way, 0.34), [0, 0, 1], -0.5),
      text: String(points),
      small: grade === 'perfect' ? '' : b.off < 0 ? 'early' : 'late',
      color: grade === 'perfect' ? WARM : grade === 'great' ? WHITE : mul(WHITE, 0.6),
      age: 0,
      tall: grade === 'perfect' ? 0.25 : grade === 'great' ? 0.2 : 0.16,
    });
    this.flash = p.at;
    this.flashColor = color;
    this.bright = 1;
    if (!calm) this.kick = add(this.kick, way, 0.01 + points * 0.00006);
    this.learned[b.way]++;
    const { combo } = this.round!;
    if (combo === 25 || combo === 50 || (combo && combo % 100 === 0)) {
      this.news = `${combo} in a row`;
      this.newsAge = 0;
    }
    void worth;
    return p.at;
  }
  /** Takes the visitor's usual lateness out, which comes from their speakers and keyboard. */
  private adjust() {
    const r = this.round!;
    const by = Math.round(r.lean * 1000) / 1000;
    if (Math.abs(by) < 0.008 || r.offs.length < 15 || this.best === null) return;
    this.shift = clamp(this.shift + by, -0.25, 0.25);
    r.offs.length = 0;
    this.host.keep.set('shift', String(this.shift));
    this.news = `The beat now comes ${Math.abs(Math.round(this.shift * 1000))} ms ${this.shift < 0 ? 'earlier' : 'later'}`;
    this.newsAge = 0;
    this.sound?.pick(3);
  }

  // ------------------------------------------------ every frame

  private color(w: Way) {
    return hand(w) ? this.look.right : this.look.left;
  }
  /** Where a block is at a moment of the song. */
  private where(b: Block, now: number): { at: V3; turn: Quat; k: number } {
    const { at, tilt } = place(b);
    const left = b.at - now;
    const k = ease((AHEAD - left) / 0.45);
    const rise = ease((AHEAD - left) / 0.8);
    return {
      at: [at[0], at[1] + (1 - rise) * (GROUND * 0.6 - at[1] * 0.5), HIT - left * SPEED[this.round!.level]],
      turn: spin([0, 0, 1], TURN[b.way] + tilt * rise + (1 - rise) * (hand(b.way) ? -1.6 : 1.6)),
      k,
    };
  }
  /** Where a saber is, from the grip to the tip. Its swing passes through the block it cuts. */
  private saber(h: number, t: number): { a: V3; b: V3 } {
    const s = h ? 1 : -1;
    const sway = this.host.calm ? 0 : 1;
    const home: V3 = [
      s * 0.36,
      -0.5 + 0.012 * Math.sin(t * 1.7 + h * 2) * sway - 0.012 * this.beat * this.power * sway,
      -0.52,
    ];
    const rest = unit([
      s * (0.16 + 0.03 * Math.sin(t * 1.1 + h) * sway),
      0.3 + 0.03 * Math.sin(t * 1.4 + h * 3) * sway,
      -1,
    ]);
    const w = this.swings[h];
    const reach = 1.12;
    const u = w ? t - w.at : 9;
    if (!w || u > 0.44) return { a: home, b: add(home, rest, reach) };
    const way = (f: number) => unit(add(sub(w.to, hold), w.cut, f));
    const out = u < 0.05 ? ease(u / 0.05) : 1 - ease((u - 0.15) / 0.29);
    const hold = add(home, sub(w.to, home), 0.3 * out);
    let d: V3;
    if (u < 0.16) {
      const f = 1 - (1 - clamp(u / 0.1)) ** 2.4;
      d = way(-0.55 + 1.6 * f);
      if (u < 0.018) d = unit(mix3(w.from, d, u / 0.018));
    } else d = unit(mix3(way(1.05), rest, ease((u - 0.16) / 0.28)));
    return { a: hold, b: add(hold, d, reach) };
  }

  /** Draws the next picture. ms: performance.now or the time of the frame. */
  frame(ms: number) {
    if (this.gone) return;
    const dt = clamp((ms - this.last) / 1000, 0, 0.05);
    const { calm } = this.host;
    this.last = ms;
    if (this.paused) return;
    this.time += dt;
    this.over += dt;
    this.newsAge += dt;
    const s = this.sound;
    s?.listen();
    const { round } = this;
    const { song } = this.record;
    let tell = 0.3;
    let playing = false;
    if (s) this.now = s.heard(performance.now()) - (this.state === 'playing' ? this.shift : 0);
    if (this.state === 'playing' && round) {
      playing = !round.failed;
      if (playing) {
        if (this.auto !== null) this.play(round);
        this.missed(round.tick(this.now));
      }
      const n = Math.floor((this.now - song.lead) / (60 / song.bpm));
      if (n > this.counted) {
        if (n < 0 && n >= -4 && s) s.tick(n === -4);
        this.counted = n;
      }
      if (round.failed && !this.gray) {
        this.gray = 0.01;
        this.over = 0;
        s?.fail();
      }
      if (round.failed) {
        this.gray = Math.min(1, this.gray + dt * 1.2);
        if (this.over > 2) this.finish();
      } else if (round.done && this.now > song.lead + (song.bars * 240) / song.bpm + 1.4) this.finish();
    }
    const heard = this.now;
    const i = song.parts.findLastIndex(p => p[0] <= heard);
    const part = song.parts[Math.max(0, i)];
    const next = song.parts[i + 1]?.[0] ?? song.seconds;
    const on = (playing || this.state === 'menu') && !!s && heard > 0;
    tell = on ? (POWER[part[1]] ?? 0.5) : 0.25;
    if (on && part[1] === 'build') tell = 0.45 + (0.55 * (heard - part[0])) / (next - part[0]);
    if (this.state === 'menu') tell *= 0.6;
    this.power += (tell - this.power) * (1 - Math.exp(-dt * 7));
    const since = (((((heard - song.lead) * song.bpm) / 60) % 1) + 1) % 1;
    this.beat = on ? Math.exp(-since * 4.2) : 0.15 + 0.1 * Math.sin(this.time * 2);
    if (calm) this.beat *= 0.35;
    if (!calm) this.scroll += dt * (playing ? 4.5 + 3 * this.power : 1.1) * (1 - this.gray);
    this.open = calm ? 1 : Math.min(1, this.open + dt / 0.9);
    this.hurt *= Math.exp(-dt * 5);
    this.bright *= Math.exp(-dt * 9);
    this.kick = mul(this.kick, Math.exp(-dt * 9));
    const f = 1 - Math.exp(-dt * 5);
    const L = this.look;
    const T = this.record.look;
    this.look = {
      left: mix3(L.left, T.left, f),
      right: mix3(L.right, T.right, f),
      low: mix3(L.low, T.low, f),
      high: mix3(L.high, T.high, f),
      sunA: mix3(L.sunA, T.sunA, f),
      sunB: mix3(L.sunB, T.sunB, f),
    };
    const m: Moment = {
      time: this.time,
      beat: this.beat,
      power: this.power,
      scroll: this.scroll,
      open: ease(this.open),
      hurt: this.hurt,
      gray: this.gray * 0.85,
      eye: calm ? [0, 0, 0] : [Math.sin(this.time * 0.5) * 0.02, Math.sin(this.time * 0.8) * 0.012, 0],
      yaw: -this.kick[0],
      pitch: -0.03 + this.kick[1],
      roll: -this.kick[0] * 0.5,
      look: this.look,
      flash: [...this.flash, this.bright],
      flashColor: this.flashColor,
    };
    this.stage.aim(m);
    this.buttons = [];
    this.street();
    this.board();
    if (this.state === 'playing' && round) {
      this.blocks(round);
      this.sabers();
      this.hud(round);
    } else if (this.state === 'menu') this.menu();
    else if (this.state === 'results' && round) this.results(round);
    this.bits(dt);
    if (this.newsAge < 1.6) {
      const k = this.newsAge;
      this.stage.text(this.news, [0, 1.35 + k * 0.1, -4], 0.42, WARM, ease(k / 0.12) * ease((1.6 - k) / 0.5), {
        top: true,
        solid: 0.4,
      });
    }
    this.stage.show(m);
  }
  private play(r: Round) {
    for (const b of r.blocks) {
      if (b.at - this.now > 0.1) break;
      if (b.state === 'coming' && this.now >= b.at + (dice(b.n * 5) * 2 - 1) * this.auto!)
        this.swing(b.way, performance.now());
    }
  }
  private missed(gone: Block[]) {
    for (const b of gone) {
      this.sound?.miss();
      this.hurt = 0.55;
      const p = place(b).at;
      this.pops.push({
        at: [p[0] * 1.05, p[1] * 1.05 - 0.38, -1.9],
        text: 'Miss',
        small: '',
        color: [1, 0.25, 0.25],
        age: 0,
        tall: 0.17,
      });
    }
  }

  // ------------------------------------------------ the street

  private street() {
    const { stage: S, look: L, host, power, beat, time } = this;
    const pulse = beat * power;
    const lite = host.lite;
    const step = this.scroll % GAP;
    for (let i = 0; i < HOUSES; i++)
      for (const s of [-1, 1]) {
        const n = i - Math.floor(this.scroll / GAP);
        const id = n * 2 + (s + 1) / 2;
        const z = -4 - i * GAP + step - (s > 0 ? 4 : 0);
        const x = s * (10.2 + dice(id) * 1.6);
        const big = 0.9 + dice(id + 7) * 0.35;
        const turn = spin([0, 1, 0], (-s * Math.PI) / 2);
        const at: V3 = [x, GROUND, z];
        const tint = mix3([0.7, 0.72, 0.8], [0.8, 0.6, 0.55], dice(id + 3));
        S.solid('house', at, turn, [big, big * (0.95 + dice(id + 5) * 0.2), big], tint, { more: dice(id + 1) });
        const tall = big * (0.95 + dice(id + 5) * 0.2);
        const P = (a: number, b: number, c = 3.06): V3 => add(at, turned(turn, [a * big, b * tall, c * big]));
        const color = (id & 1) === (s > 0 ? 1 : 0) || dice(id + 9) > 0.3 ? (s < 0 ? L.left : L.right) : WARM;
        const k = (0.35 + 1.5 * pulse) * (0.7 + 0.3 * dice(id + Math.floor(time * 2)));
        for (const [a, b] of [
          [
            [-3.85, 2.78],
            [0, 5.32],
          ],
          [
            [0, 5.32],
            [3.85, 2.78],
          ],
        ])
          S.line(P(a[0], a[1], 3.4), P(b[0], b[1], 3.4), 0.055, color, k * 1.5);
        if (!lite)
          for (const [a, b] of [
            [
              [-3.5, 0],
              [-3.5, 2.9],
            ],
            [
              [3.5, 0],
              [3.5, 2.9],
            ],
            [
              [-3.5, 2.9],
              [3.5, 2.9],
            ],
          ])
            S.line(P(a[0], a[1]), P(b[0], b[1]), 0.035, color, k * 0.55);
        if (this.pickSong === 1 && i < 5) this.sprinkler([s * 5.6, GROUND + 0.1, z + 3.5], id, s);
      }
    // The picket fence is as high as the music is loud, from the low notes nearby to the high ones far away
    const N = lite ? 26 : 44;
    const gap = 0.62;
    for (let i = 0; i < N; i++)
      for (const s of [-1, 1]) {
        const z = -1.6 - i * gap + (this.scroll % gap);
        const v = this.sound ? this.sound.level(i / N) : 0;
        const h = 0.42 + 0.95 * v ** 2 * (0.4 + power);
        const c = s < 0 ? L.left : L.right;
        S.line([s * 4.15, GROUND, z], [s * 4.15, GROUND + h, z], 0.045, mix3(c, WHITE, 0.25), 0.25 + 0.9 * v * power);
      }
    for (const s of [-1, 1])
      S.line(
        [s * 4.15, GROUND + 0.28, -1.4],
        [s * 4.15, GROUND + 0.28, -1.6 - N * gap],
        0.02,
        s < 0 ? L.left : L.right,
        0.35,
      );
    // Strings of lights across the street
    const swing = this.scroll % 9;
    for (let i = 0; i < 6; i++) {
      const z = -7 - i * 9 + swing;
      const id = i - Math.floor(this.scroll / 9);
      const y = GROUND + 5.6;
      const sag = 1.0;
      const P = (u: number): V3 => [u * 6.4, y - sag * (1 - u * u), z + Math.sin(u * 3 + id) * 0.4];
      const n = lite ? 8 : 13;
      for (let j = 0; j < n; j++) {
        const a = (j / n) * 2 - 1;
        const b = ((j + 1) / n) * 2 - 1;
        S.line(P(a), P(b), 0.012, [0.3, 0.3, 0.4], 0.6);
        const p = P((a + b) / 2);
        const on = (j + id + Math.floor(this.counted / 1)) % 2 === 0 ? 1 : 0.35;
        const c = [L.left, WARM, L.right][(((j + id) % 3) + 3) % 3];
        S.line(add(p, [0, -0.09, 0]), add(p, [0, -0.12, 0]), 0.13, c, 0.5 + 2.2 * pulse * on, 0.35);
      }
    }
    // Searchlights behind the roofs
    if (!host.calm)
      for (let i = 0; i < 6; i++) {
        const s = i & 1 ? 1 : -1;
        const z = -30 - i * 7;
        const a = Math.sin(time * (0.35 + 0.5 * power) + i * 1.9) * 0.55 + s * 0.15;
        S.line(
          [s * (13 + i), GROUND, z],
          [s * (13 + i) + Math.sin(a) * 60, GROUND + Math.cos(a) * 60, z - 12],
          0.42,
          s < 0 ? L.left : L.right,
          0.1 * power ** 2 + 0.55 * pulse * power ** 2,
        );
      }
  }
  private sprinkler(at: V3, id: number, s: number) {
    const a = this.time * 2.2 + id * 1.3;
    const c = this.look.right;
    for (let j = 0; j < 3; j++) {
      const b = a + (j * Math.PI * 2) / 3;
      const dx = Math.cos(b);
      const dz = Math.sin(b);
      let p = at;
      for (let k = 1; k <= 6; k++) {
        const u = k / 6;
        const q: V3 = [at[0] + dx * u * 2 * (s > 0 ? 1 : 1), at[1] + 2.6 * u * (1.05 - u), at[2] + dz * u * 2];
        S2(this.stage, p, q, c, (1.2 - u) * (0.35 + 0.8 * this.beat * this.power));
        p = q;
      }
    }
  }
  /** What the visitor stands on. */
  private board() {
    const { stage: S, look: L } = this;
    const k = 0.5 + 0.9 * this.beat * this.power;
    const z0 = 0.6;
    const z1 = -2.9;
    const y = GROUND + 0.16;
    const w = 1.25;
    S.solid('box', [0, y - 0.05, (z0 + z1) / 2], undefined, [w * 2, 0.1, z0 - z1], [0.05, 0.05, 0.07]);
    S.line([-w, y, z1], [0, y, z1], 0.035, L.left, k * 1.6, 0.4);
    S.line([0, y, z1], [w, y, z1], 0.035, L.right, k * 1.6, 0.4);
    S.line([-w, y, z0], [-w, y, z1], 0.03, L.left, k * 1.3, 0.4);
    S.line([w, y, z0], [w, y, z1], 0.03, L.right, k * 1.3, 0.4);
  }

  // ------------------------------------------------ playing

  private blocks(r: Round) {
    const { stage: S, now } = this;
    const fade = 1 - this.gray;
    const seen = new Set<Way>();
    for (let i = r.blocks.length - 1; i >= 0; i--) {
      const b = r.blocks[i];
      const left = b.at - now;
      if (left > AHEAD) continue;
      if (left < -0.6) break;
      if (b.state === 'cut') continue;
      const p = this.where(b, now);
      const k = b.state === 'missed' ? 0.35 : 1;
      if (p.at[2] > -0.15) continue;
      S.solid('block', p.at, p.turn, mul([SIZE, SIZE, SIZE], Math.max(0.01, p.k)), this.color(b.way), {
        glow: fade * k * (1 + 0.5 * this.beat),
        more: k,
      });
    }
    // A frame where the next block of each key has to be cut, so that eyes and fingers know the moment
    for (const b of r.blocks) {
      const left = b.at - now;
      if (left > 0.75 || seen.size === 4) break;
      if (b.state !== 'coming' || seen.has(b.way)) continue;
      seen.add(b.way);
      const { at, tilt } = place(b);
      const q = spin([0, 0, 1], TURN[b.way] + tilt);
      const near = ease((0.75 - left) / 0.6);
      const grow = 1 + 0.55 * clamp(left / 0.75);
      const h = SIZE * 0.56 * grow;
      S.flat(
        'frame',
        at,
        turned(q, [h, 0, 0]),
        turned(q, [0, h, 0]),
        mix3(this.color(b.way), WHITE, Math.abs(left) < 0.035 ? 0.9 : 0.25),
        near * fade * (left < -0.02 ? 0.3 : 0.75),
        { round: 0.06, thick: 0.007, solid: 0 },
      );
    }
    for (const w of WAYS) {
      const c = CUTS[w];
      const hit = this.time - this.pressed[w];
      const show = Math.max(r.level === 'easy' || this.host.touch ? 0.5 : 0, 1 - this.learned[w] / 8) * fade;
      const k = Math.max(show * 0.8, 1 - hit / 0.2);
      if (k <= 0) continue;
      const at: V3 = [c[0] * 1.38, c[1] * 1.12 + (w === 'S' ? 0.03 : 0), HIT - 0.05];
      S.flat('frame', at, [0.105, 0, 0], [0, 0.105, 0], this.color(w), k * (hit < 0.2 ? 1.5 : 0.6), {
        round: 0.03,
        thick: 0.006,
        solid: 0,
      });
      S.text(w, at, 0.13, WHITE, k * 0.9, { solid: 0 });
    }
  }
  private sabers() {
    const { stage: S, time } = this;
    for (const h of [0, 1]) {
      const c = h ? this.look.right : this.look.left;
      const now = this.saber(h, time);
      const t = this.trails[h];
      const from = Math.max(time - 0.05, t.at(-1)?.t ?? time - 0.02);
      for (let u = from + 0.004; u < time; u += 0.004) t.push({ t: u, ...this.saber(h, u) });
      t.push({ t: time, ...now });
      while (t.length && time - t[0].t > 0.13) t.shift();
      const w = this.swings[h];
      const swift = w && time - w.at < 0.3 ? 1 : 0;
      if (swift)
        S.sheet(
          t.map(p => ({ a: add(p.a, sub(p.b, p.a), 0.45), b: p.b, color: c, k: 0.9 * (1 - (time - p.t) / 0.13) ** 2 })),
        );
      const d = unit(sub(now.b, now.a));
      const a = add(now.a, d, 0.1);
      S.line(a, now.b, 0.07, c, 1.7, 1);
      S.line(add(now.a, d, -0.16), add(now.a, d, 0.06), 0.03, [0.5, 0.52, 0.58], 0.55);
      const q = facing(d);
      S.solid('box', add(now.a, d, -0.06), q, [0.045, 0.24, 0.045], [0.25, 0.25, 0.28]);
      S.solid('box', add(now.a, d, 0.07), q, [0.07, 0.03, 0.07], c, { more: 1 });
    }
  }
  private hud(r: Round) {
    const { stage: S } = this;
    const z = -4.6;
    const portrait = S.aspect < 1.2;
    const x = Math.min(4.3, S.across * -z * 0.76, portrait ? 9 : S.across * -z - 1.1);
    const k = 1 - this.gray * 0.6;
    const y = portrait ? 2.5 : 1.55;
    const l = portrait ? 0 : 0.16;
    const pop = 1 + 0.18 * this.bright;
    const put = (p: V3, s: V3, up: number): V3 => add(add(p, s, 0), [0, 1, 0], up);
    const left: V3 = [Math.cos(l), 0, -Math.sin(l)];
    const right: V3 = [Math.cos(l), 0, Math.sin(l)];
    const A: V3 = [-x, y, z];
    const B: V3 = [x, y, z];
    const say = (text: string, p: V3, side: V3, up: number, tall: number, color: V3, a: number) =>
      S.text(text, put(p, side, up), tall, color, a * k, { side, top: true }); // both boards are turned a little toward the visitor, and are in front of flying halves
    for (const [p, s] of [
      [A, left],
      [B, right],
    ] as [V3, V3][])
      S.flat(
        'panel',
        add(put(p, s, -0.14), [0, 0, -1], 0.06),
        mul(s, 0.95),
        [0, 1.24, 0],
        [0.012, 0.012, 0.02],
        0.78 * k,
        { round: 0.16, top: true },
      );
    say('In a row', A, left, 0.72, 0.24, WHITE, 0.8);
    say(String(r.combo), A, left, 0.24, 0.66 * pop, WHITE, 1);
    say(r.score.toLocaleString('en-US'), A, left, -0.42, 0.36, WHITE, 1);
    say(`${r.accuracy.toFixed(1)}%  ${rank(r.accuracy)}`, A, left, -0.88, 0.26, WARM, 1);
    const full = r.step === 3 ? 1 : r.toward / STEPS[r.step];
    const c = r.step === 3 ? WARM : this.look.right;
    S.flat('ring', put(B, right, 0.26), mul(right, 0.62), [0, 0.62, 0], c, k, { round: full, solid: 0.2, top: true });
    say(`×${r.times}`, B, right, 0.26, 0.55 * (r.step === 3 ? 1 + 0.06 * this.beat : 1), WHITE, 1);
    const { title, bars, bpm } = this.record.song;
    say(title, B, right, -0.62, Math.min(0.24, 1.7 / S.measure(title)), WHITE, 0.85);
    say(clock(Math.max(0, (bars * 240) / bpm - this.now)), B, right, -0.98, 0.3, WHITE, 0.9);
    // How much of the party is left, on the front edge of the board
    const e = clamp(r.energy);
    const w = 1.05;
    const low = e < 0.25;
    const col: V3 = low ? [1, 0.12, 0.1] : e >= 0.999 ? WARM : mix3(this.look.right, WHITE, 0.35);
    const Y = GROUND + 0.34;
    const Z = -3.0;
    S.flat('panel', [0, Y, Z], [w, 0, 0], [0, 0.045, 0], [0.09, 0.09, 0.12], 0.85, { round: 0.045 });
    if (e > 0.01)
      S.flat(
        'panel',
        [-w * (1 - e), Y, Z + 0.01],
        [w * e, 0, 0],
        [0, 0.03, 0],
        mul(col, low ? 1 + Math.sin(this.time * 14) * 0.6 : 1.3),
        k,
        { round: 0.03, solid: 0.5 },
      );
    const n = this.record.song.lead - this.now;
    if (n > 0 && n < 2.2) {
      const beat = 60 / this.record.song.bpm;
      const c = Math.ceil(n / beat);
      if (c <= 3)
        S.text(String(c), [0, 0.1, -4], 1.1 + 0.5 * (n / beat - c + 1), WHITE, n / beat - c + 1, {
          top: true,
          solid: 0.3,
        });
    }
  }
  private bits(dt: number) {
    const { stage: S } = this;
    for (const h of this.halves) {
      h.age += dt;
      h.v[1] -= 9 * dt;
      h.at = add(h.at, h.v, dt);
      h.turn = times(spin(h.axis, h.rate * dt), h.turn);
      const k = 1 - ease((h.age - 0.25) / 0.45);
      if (k > 0.02)
        S.solid('block', h.at, h.turn, mul([SIZE, SIZE, SIZE], 0.55 + 0.45 * k), h.color, {
          clip: h.clip,
          more: 0.4 + 0.6 * k,
        });
    }
    this.halves = this.halves.filter(h => h.age < 0.7);
    for (const p of this.sparks) {
      p.age += dt;
      p.v = mul(p.v, Math.exp(-dt * 3.2));
      p.v[1] -= 5 * dt;
      p.at = add(p.at, p.v, dt);
      const k = 1 - p.age / p.life;
      if (k > 0) S.line(add(p.at, p.v, -0.03), p.at, p.wide, p.color, 3.2 * k * k);
    }
    this.sparks = this.sparks.filter(p => p.age < p.life);
    for (const p of this.pops) {
      p.age += dt;
      const k = ease(p.age / 0.06) * ease((0.62 - p.age) / 0.25);
      const at = add(p.at, [p.at[0] * 0.25, 0.35, -0.6], p.age);
      if (k <= 0) continue;
      S.text(p.text, at, p.tall * (1 + 0.35 * Math.max(0, 1 - p.age / 0.1)), mul(p.color, 1.25), k, {
        top: true,
        solid: 0.5,
      });
      if (p.small) S.text(p.small, add(at, [0, -0.15, 0]), 0.1, WHITE, k * 0.75, { top: true, solid: 0.5 });
    }
    this.pops = this.pops.filter(p => p.age < 0.65);
    if (this.bright > 0.05 && this.state === 'playing')
      S.flat('spot', this.flash, [0.9, 0, 0], [0, 0.9, 0], this.flashColor, this.bright * 0.9, { solid: 0, top: true });
  }

  // ------------------------------------------------ choosing a song, and how it went

  private button(at: V3, w: number, h: number, use: () => void) {
    const a = this.stage.spot([at[0] - w, at[1] - h, at[2]]);
    const b = this.stage.spot([at[0] + w, at[1] + h, at[2]]);
    if (a && b)
      this.buttons.push({
        x: (a[0] + b[0]) / 2,
        y: (a[1] + b[1]) / 2,
        w: (b[0] - a[0]) / 2,
        h: (b[1] - a[1]) / 2,
        use,
      });
  }
  private foot(rows: [string, string][], y: number, z: number) {
    const { stage: S } = this;
    const tall = 0.17;
    const cap = (k: string) => S.measure(k) * tall + 0.14;
    const wide = rows.reduce((a, [k, t]) => a + cap(k) + 0.1 + S.measure(t) * tall + 0.38, -0.38);
    let x = -wide / 2;
    for (const [k, t] of rows) {
      const c = cap(k);
      S.flat('frame', [x + c / 2, y, z], [c / 2, 0, 0], [0, 0.14, 0], WHITE, 0.45, {
        round: 0.05,
        thick: 0.007,
        top: true,
      });
      S.text(k, [x + c / 2, y, z], tall, WHITE, 0.95, { top: true });
      x += c + 0.1;
      S.text(t, [x, y, z], tall, WHITE, 0.6, { place: 'left', top: true });
      x += S.measure(t) * tall + 0.38;
    }
  }
  private title(y: number, z: number) {
    const { stage: S, look: L, time } = this;
    const a = 'Block';
    const b = 'Party';
    const tall = 0.92;
    const wa = S.measure(a) * tall;
    const wb = S.measure(b) * tall;
    const gap = 0.2;
    const x = -(wa + wb + gap) / 2;
    const buzz = this.host.calm ? 1 : dice(Math.floor(time * 11)) > 0.97 ? 0.45 : 1;
    const k = 1.5 + 0.7 * this.beat;
    S.text(a, [x, y, z], tall, mul(mix3(L.left, WHITE, 0.18), k * buzz), 1, { place: 'left', solid: 0.6 });
    S.text(b, [x + wa + gap, y, z], tall, mul(mix3(L.right, WHITE, 0.18), k), 1, { place: 'left', solid: 0.6 });
    const w = (wa + wb + gap) / 2 + 0.3;
    const yy = y - 0.56;
    S.line([-w, yy, z], [-0.05, yy, z], 0.05, L.left, 1.6 * buzz, 0.5);
    S.line([0.05, yy, z], [w, yy, z], 0.05, L.right, 1.6, 0.5);
  }
  private menu() {
    const { stage: S, look: L, host } = this;
    const z = -4;
    this.title(1.85, z);
    RECORDS.forEach((v, i) => {
      const y = 0.9 - i * 0.66;
      const on = i === this.pickSong;
      const old = this.result(v, LEVELS[this.pickLevel]);
      const c = mix3(v.look.right, WHITE, 0.15);
      S.flat(
        'panel',
        [0, y, z],
        [2.75, 0, 0],
        [0, 0.3, 0],
        on ? [0.05, 0.05, 0.09] : [0.025, 0.025, 0.045],
        on ? 0.92 : 0.8,
        { round: 0.12 },
      );
      S.flat('frame', [0, y, z + 0.01], [2.75, 0, 0], [0, 0.3, 0], on ? mul(c, 1.3) : [0.3, 0.3, 0.38], on ? 1 : 0.5, {
        round: 0.12,
        thick: on ? 0.018 : 0.008,
        solid: 0.5,
      });
      S.text(v.song.title, [-2.45, y + 0.07, z + 0.02], 0.31, WHITE, on ? 1 : 0.55, { place: 'left' });
      S.text(
        `${v.song.by ? `by ${v.song.by} · ` : ''}${v.song.bpm} beats a minute · ${clock((v.song.bars * 240) / v.song.bpm)}`,
        [-2.45, y - 0.165, z + 0.02],
        0.155,
        WHITE,
        on ? 0.65 : 0.35,
        { place: 'left' },
      );
      if (old) {
        S.text(rank(old.accuracy), [2.45, y + 0.07, z + 0.02], 0.31, WARM, on ? 1 : 0.5, { place: 'right' });
        S.text(
          `Best ${old.score.toLocaleString('en-US')} · ${old.accuracy.toFixed(1)}%`,
          [2.45, y - 0.165, z + 0.02],
          0.155,
          WHITE,
          on ? 0.65 : 0.35,
          { place: 'right' },
        );
      }
      this.button([0, y, z], 2.75, 0.32, () => {
        if (on && host.touch) void this.begin();
        else this.choose(i, this.pickLevel);
      });
    });
    LEVELS.forEach((l, i) => {
      const x = (i - 1) * 1.85;
      const y = -1.08;
      const on = i === this.pickLevel;
      S.flat('panel', [x, y, z], [0.84, 0, 0], [0, 0.23, 0], on ? mul(L.right, 0.5) : [0.025, 0.025, 0.045], 0.9, {
        round: 0.23,
      });
      S.flat(
        'frame',
        [x, y, z + 0.01],
        [0.84, 0, 0],
        [0, 0.23, 0],
        on ? mul(mix3(L.right, WHITE, 0.3), 1.2) : [0.3, 0.3, 0.38],
        on ? 1 : 0.5,
        { round: 0.23, thick: 0.01, solid: 0.5 },
      );
      S.text(NAMES[l], [x, y, z + 0.02], 0.24, WHITE, on ? 1 : 0.55);
      this.button([x, y, z], 0.9, 0.27, () => this.choose(this.pickSong, i));
    });
    S.text(
      this.starting
        ? 'Loading'
        : 'Slice each block the moment it fits its frame. The closer to the beat, the more it is worth.',
      [0, -1.42, z],
      0.17,
      WHITE,
      0.75,
    );
    if (host.touch) {
      S.flat('panel', [0, -1.9, z], [1, 0, 0], [0, 0.25, 0], mul(L.left, 0.8), 1, { round: 0.25 });
      S.text('Start', [0, -1.9, z + 0.02], 0.26, WHITE);
      this.button([0, -1.9, z], 1.05, 0.3, () => void this.begin());
      S.text('Take it off', [0, -2.4, z], 0.18, WHITE, 0.6);
      this.button([0, -2.4, z], 0.8, 0.2, () => host.leave());
    } else
      this.foot(
        [
          ['W S', 'Song'],
          ['A D', 'Difficulty'],
          ['E', 'Start'],
          ['Q', 'Take it off'],
        ],
        -1.77,
        z,
      );
  }
  private results(r: Round) {
    const { stage: S, look: L, host } = this;
    const z = -4;
    const k = ease(this.over / 0.4);
    const song = this.record.song;
    const share = Math.round((100 * r.blocks.filter(b => b.state !== 'coming').length) / r.blocks.length);
    this.gray = Math.max(0, this.gray - 0.02);
    S.flat('panel', [0, 0.1, z - 0.05], [3.2, 0, 0], [0, 1.72, 0], [0.02, 0.02, 0.04], 0.88 * k, { round: 0.16 });
    S.flat('frame', [0, 0.1, z - 0.04], [3.2, 0, 0], [0, 1.72, 0], mix3(L.left, L.right, 0.5), 0.8 * k, {
      round: 0.16,
      thick: 0.012,
      solid: 0.5,
    });
    S.text(
      r.failed ? 'The party is over' : this.best ? 'A new best' : 'Well sliced',
      [0, 1.45, z],
      0.36,
      r.failed ? WHITE : WARM,
      k,
    );
    S.text(`${song.title}${song.by ? ` by ${song.by}` : ''} · ${NAMES[r.level]}`, [0, 1.12, z], 0.18, WHITE, 0.6 * k);
    if (r.failed) S.text(`${share}%`, [-1.9, 0.35, z], 0.75, WHITE, k);
    else
      S.text(rank(r.accuracy), [-1.9, 0.35, z], 1.15 * (2 - ease(this.over / 0.35)), mul(WARM, 1.5), k, { solid: 0.6 });
    S.text(r.failed ? 'of the way' : `${r.accuracy.toFixed(1)}% on time`, [-1.9, -0.3, z], 0.2, WHITE, 0.8 * k);
    const count = Math.round(r.score * ease(this.over / 1.1));
    S.text(count.toLocaleString('en-US'), [-0.55, 0.62, z], 0.52, WHITE, k, { place: 'left' });
    S.text(`Longest row ${r.longest}`, [2.85, 0.62, z], 0.2, WHITE, 0.7 * k, { place: 'right' });
    const rows: [string, number, V3][] = [
      ['Perfect', r.count.perfect, WARM],
      ['Great', r.count.great, WHITE],
      ['Good', r.count.good, WHITE],
      ['Way off', r.count.early + r.count.late, WHITE],
      ['Missed', r.count.missed, [1, 0.35, 0.3]],
    ];
    rows.forEach(([t, n, c], i) => {
      const x = -0.3 + i * 0.75;
      S.text(String(n), [x, 0.12, z], 0.3, c, k);
      S.text(t, [x, -0.14, z], 0.15, WHITE, 0.6 * k);
    });
    // Early on the left, late on the right
    const wide = 2.6;
    const bins = new Array(27).fill(0);
    for (const b of r.blocks) if (b.state === 'cut') bins[clamp(Math.floor((b.off + 0.135) / 0.01), 0, 26)]++;
    const most = Math.max(1, ...bins);
    bins.forEach((n, i) => {
      const x = (((i - 13) / 13.5) * wide) / 1.05;
      const d = Math.abs(i - 13);
      const h = 0.02 + ((0.34 * n) / most) * ease(this.over / 0.8 - i * 0.012);
      S.flat(
        'panel',
        [x, -0.98 + h / 2, z],
        [0.07, 0, 0],
        [0, h / 2, 0],
        d < 4 ? WARM : mix3(L.right, WHITE, 0.2),
        (n ? 0.95 : 0.25) * k,
        { round: 0.01, solid: 0.6 },
      );
    });
    S.text('early', [-wide, -1.12, z], 0.14, WHITE, 0.5 * k, { place: 'left' });
    S.text('late', [wide, -1.12, z], 0.14, WHITE, 0.5 * k, { place: 'right' });
    S.text('on the beat', [0, -1.12, z], 0.14, WARM, 0.7 * k);
    const by = Math.round(r.lean * 1000);
    const can = Math.abs(by) >= 8 && r.offs.length >= 15;
    S.text(
      can
        ? `You are usually ${Math.abs(by)} ms ${by < 0 ? 'early' : 'late'}. The speakers may be to blame.`
        : 'Right on the beat. The neighbors are dancing.',
      [0, -1.38, z],
      0.16,
      WHITE,
      (r.failed && !can ? 0 : 0.7) * k,
    );
    if (host.touch) {
      for (const [x, t, use] of [
        [-1.3, 'Again', () => void this.begin()],
        [1.3, 'Songs', () => this.toMenu()],
      ] as [number, string, () => void][]) {
        S.flat('panel', [x, -2.05, z], [1, 0, 0], [0, 0.24, 0], mul(x < 0 ? L.left : L.right, 0.6), k, { round: 0.24 });
        S.text(t, [x, -2.05, z + 0.02], 0.24, WHITE, k);
        this.button([x, -2.05, z], 1.05, 0.3, use);
      }
    } else
      this.foot(
        [['E', 'Again'], ...(can ? ([['F', 'Move the beat to suit me']] as [string, string][]) : []), ['Q', 'Songs']],
        -1.76,
        z,
      );
  }
}
function S2(s: Stage, a: V3, b: V3, c: V3, k: number) {
  s.line(a, b, 0.03, mix3(c, WHITE, 0.3), k);
}
/** Turns the long side of a box, which is up, to a direction. */
function facing(d: V3): Quat {
  const c = cross([0, 1, 0], d);
  const w = 1 + d[1];
  const l = Math.hypot(...c, w) || 1;
  return [c[0] / l, c[1] / l, c[2] / l, w / l];
}
