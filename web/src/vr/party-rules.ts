// The rules of Block Party, without a picture or sound: which key belongs to which block, how well it was timed, and what that is worth.
export type Way = 'W' | 'A' | 'S' | 'D';
export type Level = 'easy' | 'normal' | 'hard';
export interface Song {
  title: string;
  /** Who made it, if it is not ours. */
  by?: string;
  bpm: number;
  lead: number;
  bars: number;
  seconds: number;
  parts: [number, string][];
  charts: Record<Level, [number, Way][]>;
}
export interface Block {
  n: number;
  at: number;
  way: Way;
  /** Whether it is still coming, was cut, or got past. */
  state: 'coming' | 'cut' | 'missed';
  /** How late it was cut, in seconds. Early is below zero. */
  off: number;
}
export type Grade = 'perfect' | 'great' | 'good' | 'early' | 'late';
export interface Cut {
  block: Block;
  points: number;
  grade: Grade;
  worth: number;
}

/** The left saber cuts to the left and down, the right one up and to the right. */
export const hand = (w: Way) => (w === 'A' || w === 'S' ? 0 : 1);
/** How much too early and too late a block can still be cut, in seconds. */
export const EARLY = 0.13,
  LATE = 0.15;
/** Up to this far off nobody could do better, and what the last possible moment is worth. */
const SHARP = 0.02;
const LEAST = 30;
/** Timing decides everything: 100 points for the exact moment, and fewer the further off. */
export function points(off: number) {
  const d = Math.max(0, Math.abs(off) - SHARP) / (LATE - SHARP);
  return Math.round(100 - (100 - LEAST) * Math.min(1, d) ** 1.2);
}
export const grade = (off: number): Grade => {
  const d = Math.abs(off);
  return d <= 0.032 ? 'perfect' : d <= 0.06 ? 'great' : d <= 0.095 ? 'good' : off < 0 ? 'early' : 'late';
};
/** How many cuts in a row lead from each multiplier to the next. */
export const STEPS = [2, 4, 8],
  TIMES = [1, 2, 4, 8];
/** What a miss costs and a cut gives back, out of 1. */
export const COST: Record<Level, number> = { easy: 0.07, normal: 0.09, hard: 0.1 },
  GAIN = 0.02;
export const rank = (accuracy: number) =>
  accuracy >= 95
    ? 'SS'
    : accuracy >= 88
      ? 'S'
      : accuracy >= 78
        ? 'A'
        : accuracy >= 65
          ? 'B'
          : accuracy >= 50
            ? 'C'
            : 'D';

export class Round {
  readonly blocks: Block[];
  score = 0;
  combo = 0;
  longest = 0;
  /** Which multiplier, and how many cuts toward the next. */
  step = 0;
  toward = 0;
  energy = 0.5;
  failed = false;
  readonly count = { perfect: 0, great: 0, good: 0, early: 0, late: 0, missed: 0 };
  readonly offs: number[] = [];
  private sum = 0;
  private next = 0;
  readonly song: Song;
  readonly level: Level;
  constructor(song: Song, level: Level) {
    this.song = song;
    this.level = level;
    this.blocks = song.charts[level].map(([at, way], n) => ({ n, at, way, state: 'coming', off: 0 }));
  }
  get times() {
    return TIMES[this.step];
  }
  get done() {
    return this.next >= this.blocks.length;
  }
  private get judged() {
    return this.offs.length + this.count.missed;
  }
  /** From 0 to 100: how well timed the average block was. A missed one counts as nothing. */
  get accuracy() {
    return this.judged ? this.sum / this.judged : 100;
  }
  /** What a perfect round is worth. */
  get most() {
    let step = 0;
    let toward = 0;
    let all = 0;
    for (let i = 0; i < this.blocks.length; i++) {
      if (step < 3 && ++toward >= STEPS[step]) {
        step++;
        toward = 0;
      }
      all += 100 * TIMES[step];
    }
    return all;
  }

  /** A key went down. Returns what it cut, or null for a swing through the air, which costs nothing. */
  swing(way: Way, now: number): Cut | null {
    if (this.failed) return null;
    for (let i = this.next; i < this.blocks.length; i++) {
      const b = this.blocks[i];
      if (b.at - now > EARLY) return null;
      if (b.state !== 'coming' || b.way !== way || now - b.at > LATE) continue;
      b.state = 'cut';
      b.off = now - b.at;
      const p = points(b.off);
      const g = grade(b.off);
      this.offs.push(b.off);
      this.sum += p;
      this.count[g]++;
      this.combo++;
      this.longest = Math.max(this.longest, this.combo);
      if (this.step < 3 && ++this.toward >= STEPS[this.step]) {
        this.step++;
        this.toward = 0;
      }
      const worth = p * this.times;
      this.score += worth;
      this.energy = Math.min(1, this.energy + GAIN);
      this.pass();
      return { block: b, points: p, grade: g, worth };
    }
    return null;
  }
  /** Time goes on. Returns the blocks that got past. */
  tick(now: number): Block[] {
    const gone: Block[] = [];
    if (this.failed) return gone;
    for (let i = this.next; i < this.blocks.length; i++) {
      const b = this.blocks[i];
      if (now - b.at <= LATE) break;
      if (b.state !== 'coming') continue;
      b.state = 'missed';
      gone.push(b);
      this.count.missed++;
      this.combo = 0;
      this.toward = 0;
      this.step = Math.max(0, this.step - 1);
      this.energy -= COST[this.level];
      if (this.energy <= 1e-6) {
        this.energy = 0;
        this.failed = true;
        break;
      }
    }
    this.pass();
    return gone;
  }
  private pass() {
    while (this.next < this.blocks.length && this.blocks[this.next].state !== 'coming') this.next++;
  }
  /** The middle of all timings, in seconds: a visitor who is always late by the same amount has slow speakers, not slow hands. */
  get lean() {
    const o = [...this.offs].sort((a, b) => a - b);
    return o.length ? o[o.length >> 1] : 0;
  }
}
