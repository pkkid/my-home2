// Hide and seek for the visitors who are in the house together. The service decides who seeks, when time is up, and who was found, so everybody sees the same round.
// Nothing here knows about connections. visitors.ts passes on who asks for what, and sends `told()` to everybody whenever something changed.

export const CALL = 20_000,
  HIDE = 30_000,
  SEEK = 300_000,
  REST = 20_000,
  QUIET = 60_000; // time to join, to hide, and to search, how long the result stays, and how long nobody is asked again after nobody came
const CLOSE = 350; // centimeters between seeker and hider. The page is stricter. This is for messages that were on their way
/** call: who wants to play? hide: the seeker counts. seek. over: the result. */
export type Phase = 'call' | 'hide' | 'seek' | 'over';
/** left: milliseconds until the phase ends. found: in this order. won: the winners of the round that is over, also while the next one is called. */
export interface Round {
  phase: Phase;
  players: number[];
  seeker: number;
  found: number[];
  won: number[];
  left: number;
}
export interface SavedGame {
  phase: Phase;
  players: number[];
  seeker: number;
  found: number[];
  won: number[];
  ends: number;
  next: number;
  quiet: number;
}

export class Game {
  private s: SavedGame | null = null;
  private quiet = 0;
  private chance: () => number;
  constructor(chance: () => number = Math.random) {
    this.chance = chance;
  }

  /** What visitors are told, or null while nobody plays. */
  told(t: number): Round | null {
    const { s } = this;
    return (
      s && {
        phase: s.phase,
        players: s.players,
        seeker: s.seeker,
        found: s.found,
        won: s.won,
        left: Math.max(0, s.ends - t),
      }
    );
  }
  /** When something happens by itself. */
  get due() {
    return this.s?.ends ?? null;
  }
  /** Somebody wants to play. here: everyone in the house. Returns whether anything changed. */
  join(who: number, here: number[], t: number) {
    const { s } = this;
    if (s?.phase === 'hide' || s?.phase === 'seek') return false;
    if (s?.phase === 'call') {
      if (s.players.includes(who)) return false;
      s.players.push(who);
    } else {
      if (here.length < 2 || (!s && t < this.quiet)) return false;
      this.s = {
        phase: 'call',
        players: [who],
        seeker: -1,
        found: [],
        won: s?.won ?? [],
        ends: t + CALL,
        next: s?.next ?? -1,
        quiet: 0,
      };
    }
    if (here.every(w => this.s!.players.includes(w))) this.start(t);
    return true;
  }
  /** Somebody stops playing, or left the house. */
  leave(who: number, t: number) {
    const { s } = this;
    if (!s) return false;
    const was = s.players.includes(who);
    s.players = s.players.filter(w => w !== who);
    s.found = s.found.filter(w => w !== who);
    s.won = s.won.filter(w => w !== who);
    if (s.next === who) s.next = -1;
    if (!was) return false;
    if (!s.players.length) this.s = null;
    else if (s.phase === 'hide' || s.phase === 'seek') {
      if (who === s.seeker) this.end([], t);
      else this.judge(t);
    }
    return true;
  }
  /** The seeker saw somebody. from, to: where both are, as in ["at", ...]. */
  tag(seeker: number, who: number, from: number[] | null, to: number[] | null, t: number) {
    const { s } = this;
    if (
      s?.phase !== 'seek' ||
      seeker !== s.seeker ||
      who === seeker ||
      !s.players.includes(who) ||
      s.found.includes(who) ||
      !from ||
      !to ||
      Math.hypot(from[0] - to[0], from[1] - to[1], from[2] - to[2]) > CLOSE
    )
      return false;
    s.found.push(who);
    this.judge(t);
    return true;
  }
  /** Goes on when the time is up. Returns whether anything changed. */
  tick(t: number) {
    const { s } = this;
    if (!s || t < s.ends) return false;
    if (s.phase === 'call') {
      if (s.players.length > 1) this.start(t);
      else {
        this.s = null;
        this.quiet = t + QUIET;
      }
    } else if (s.phase === 'hide') {
      s.phase = 'seek';
      s.ends = t + SEEK;
    } else if (s.phase === 'seek') this.end(this.hidden, t);
    else this.s = null;
    return true;
  }

  private get hidden() {
    const s = this.s!;
    return s.players.filter(w => w !== s.seeker && !s.found.includes(w));
  }
  private start(t: number) {
    const s = this.s!;
    s.seeker = s.players.includes(s.next) ? s.next : s.players[Math.floor(this.chance() * s.players.length)];
    s.phase = 'hide';
    s.found = [];
    s.won = [];
    s.ends = t + HIDE;
  }
  /** The last one found wins. With nobody left to look for, the round is over. */
  private judge(t: number) {
    if (!this.hidden.length) this.end(this.s!.found.slice(-1), t);
  }
  /** Whoever was found first seeks next. If nobody was, the same one tries again. */
  private end(won: number[], t: number) {
    const s = this.s!;
    s.next = s.found[0] ?? (s.players.includes(s.seeker) ? s.seeker : -1);
    s.phase = 'over';
    s.won = won;
    s.ends = t + REST;
  }

  save(): SavedGame | null {
    return this.s
      ? { ...this.s, quiet: this.quiet }
      : this.quiet
        ? { phase: 'over', players: [], seeker: -1, found: [], won: [], ends: 0, next: -1, quiet: this.quiet }
        : null;
  }
  load(s: SavedGame | null | undefined) {
    this.quiet = s?.quiet ?? 0;
    this.s = s?.players.length ? s : null;
  }
}
