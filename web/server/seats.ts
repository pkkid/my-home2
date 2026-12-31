// What all games at the dining table have in common: who has a place, the computers, going away and coming back, and the clock. steeple-table.ts, letters-table.ts, and rails-table.ts add their games.
// A game is kept by the service. Without a service the same table runs in the page.
//
// What somebody can ask of every table, as [game, what, ...]:
//   up, down                 sets the game up on the table, or packs it up
//   sit                      takes a place: a free one before the game, and in a game that of a computer or of somebody who went away
//   add, level | drop, n     a computer player more, or the player at place n less if it is a computer. Before the game
//   level, n, level          how strong the computer at place n plays. Before the game
//   start | again            begins with everybody who has a place. again: clears the table after a game, and everybody keeps their place
//   near, 1 or 0             is at the table, or walked away
//   help                     somebody has been thinking for very long: the computer does this one thing for them
//   stop                     gives the own place to a computer

import type { Play } from './play.ts';

export const COMPUTER = 9;
export const GONE = -2;
export const MOST = 4;
export const LEVELS = [1, 2, 3];
export const USUAL = 2;
/** After how long the computer plays for somebody who is away. */
export const FREE = 20_000;
/** How long until nobody is waited for. */
export const HOLD = 180_000;
/** When the others may ask for help. */
export const SLOW = 90_000;

/** who: a character, COMPUTER, or GONE. level: how strong the computer plays here. away: since when, or 0. */
export interface Seat {
  who: number;
  key: string;
  level: number;
  away: number;
}
/** stand: the computer plays when it is their turn. */
export interface SeatTold {
  who: number;
  level: number;
  away: boolean;
  stand: boolean;
}
/** phase: `set` before the game and `over` after it. Every other word means that a game is going on. since: when somebody last did something. help: which step the computer does for somebody, or -1. */
export interface State<S extends Seat = Seat> {
  up: boolean;
  seats: S[];
  phase: string;
  since: number;
  help: number;
}
export const person = (s: Seat) => s.who !== COMPUTER;

export abstract class Table<S extends Seat, G extends State<S>> implements Play {
  protected s: G = this.home();
  protected chance: () => number;
  /** Until when everybody was told how things are. Some things change only because time goes by. */
  private last = 0;
  protected patience = SLOW;
  constructor(chance: () => number = Math.random) {
    this.chance = chance;
  }

  // ------------------------------------------------ what each game says

  /** The game in its box. */
  protected abstract home(): G;
  /** Adds to a new place what the game keeps there. */
  protected abstract seat(q: Seat): S;
  abstract told(t: number): object;
  protected abstract begin(t: number): void;
  /** Something that only this game knows, while it is going on. */
  protected abstract does(mine: number, what: unknown, v: unknown[], t: number): boolean;
  /** How many things happened in this game before. What comes late or twice says another number. */
  protected abstract get step(): number;
  /** Which places have to do something now. */
  protected abstract get waiting(): number[];
  /** Nobody but computers is left in the game. */
  protected abstract deserted(t: number): void;
  /** When the game goes on by itself, while somebody is at the table. */
  protected get acts() {
    return Infinity;
  }
  /** Goes on by itself. */
  protected act(_t: number) {}
  /** Whether a game is worth keeping for whoever sits down next. */
  protected get worth() {
    return this.s.phase === 'on' && this.step > 0;
  }

  // ------------------------------------------------ who is there

  protected get going() {
    return this.s.phase !== 'set' && this.s.phase !== 'over';
  }
  /** The places where somebody sits who has to think. */
  protected get waited() {
    return this.waiting.filter(i => person(this.s.seats[i]));
  }
  protected isSlow(t: number) {
    return this.waited.length > 0 && t - this.s.since >= this.patience;
  }
  protected place(who: number) {
    return this.s.seats.findIndex(q => q.who === who && who >= 0 && who !== COMPUTER);
  }
  protected stands(i: number, t: number) {
    const { s } = this;
    const q = s.seats[i];
    return !person(q) || (q.away > 0 && t - q.away >= FREE) || (s.help === this.step && this.waiting.includes(i));
  }
  protected seatTold(i: number, t: number): SeatTold {
    const { who, level, away } = this.s.seats[i];
    return { who, level, away: away > 0, stand: this.stands(i, t) };
  }
  /** Whether somebody besides this visitor plays and is at the table. */
  protected others(who: number) {
    return this.s.seats.some(q => q.who >= 0 && person(q) && q.who !== who && !q.away);
  }
  /** Whether anybody is at the table. Computers alone do not play. */
  protected get watched() {
    return this.s.seats.some(q => person(q) && q.who >= 0 && !q.away);
  }

  // ------------------------------------------------ what somebody asks for

  ask(who: number, key: string, m: unknown[], t: number) {
    const late = this.tick(t);
    return this.hear(who, key, m, t) || late;
  }
  private hear(who: number, key: string, [what, ...v]: unknown[], t: number): boolean {
    const { s } = this;
    const mine = this.place(who);
    const seat = s.seats[mine] as S | undefined;
    if (what === 'up') {
      if (s.up) return false;
      this.clear();
      Object.assign(this.s, { up: true, since: t, seats: [this.seat({ who, key, level: USUAL, away: 0 })] });
      return true;
    }
    if (!s.up) return false;
    if (what === 'down') {
      if (s.phase !== 'over' && this.others(who)) return false;
      this.clear();
      return true;
    }
    if (what === 'sit') return !seat && this.sit(who, key, t);
    if (!seat) return false;
    if (what === 'near') {
      const away = v[0] ? 0 : seat.away || t;
      if (away === seat.away) return false;
      seat.away = away;
      return true;
    }
    if (s.phase === 'set') return this.prepare(mine, what, v, t);
    if (what === 'again') {
      if (s.phase !== 'over') return false;
      const seats = s.seats
        .filter(q => !person(q) || (q.who >= 0 && !q.away))
        .map(({ who, key, level, away }) => this.seat({ who, key, level, away }));
      this.clear();
      Object.assign(this.s, { up: true, seats, since: t });
      return true;
    }
    if (s.phase === 'over') return false;
    if (what === 'help') {
      if (this.waiting.includes(mine) || !this.isSlow(t) || s.help === this.step) return false;
      s.help = this.step;
      s.since = t;
      return true;
    }
    if (what === 'stop') {
      s.seats[mine] = { ...seat, who: COMPUTER, key: '', level: USUAL, away: 0 };
      if (!s.seats.some(person)) this.deserted(t);
      return true;
    }
    return this.does(mine, what, v, t);
  }
  /** Before the game. */
  private prepare(mine: number, what: unknown, [a, b]: unknown[], t: number) {
    const { seats } = this.s;
    if (what === 'add') {
      if (seats.length >= MOST || !LEVELS.includes(a as number)) return false;
      seats.push(this.seat({ who: COMPUTER, key: '', level: a as number, away: 0 }));
      return true;
    }
    if (what === 'start') {
      if (seats.length < 2) return false;
      this.begin(t);
      return true;
    }
    if (what === 'stop') {
      seats.splice(mine, 1);
      return true;
    }
    const q = Number.isInteger(a) ? (seats[a as number] as S | undefined) : undefined;
    if (what === 'drop') {
      if (!q || (person(q) && !q.away)) return false;
      seats.splice(a as number, 1);
      return true;
    }
    if (what === 'level') {
      if (!q || person(q) || !LEVELS.includes(b as number) || q.level === b) return false;
      q.level = b as number;
      return true;
    }
    return false;
  }
  private sit(who: number, key: string, t: number) {
    const { s } = this;
    const own: Seat = { who, key, level: USUAL, away: 0 };
    if (s.phase === 'over') return false;
    if (s.phase === 'set' && s.seats.length < MOST) {
      s.seats.push(this.seat(own));
      return true;
    }
    let i = s.seats.findIndex(q => person(q) && q.away && t - q.away >= FREE);
    if (i < 0) i = s.seats.findIndex(q => !person(q));
    if (i < 0) return false;
    s.seats[i] = { ...s.seats[i], ...own };
    if (this.waiting.includes(i)) s.since = t;
    return true;
  }
  protected clear() {
    this.s = this.home();
  }

  // ------------------------------------------------ time

  get due() {
    const { s } = this;
    if (!s.up || !s.seats.length) return null;
    const all: number[] = [];
    for (const q of s.seats) if (q.away > 1) all.push(...(this.going ? [q.away + FREE] : []), q.away + HOLD);
    if (this.waited.length) all.push(s.since + this.patience);
    const next = Math.min(...all.filter(v => v > this.last), this.watched ? this.acts : Infinity);
    return next < Infinity ? next : null;
  }
  tick(t: number) {
    const { s, due } = this;
    if (due === null || t < due) return false;
    this.last = t;
    if (this.going) {
      if (this.watched && this.acts <= t) this.act(t);
      return true;
    }
    if (s.phase === 'over') return false; // the count goes by places, so they stay until the table is cleared
    const n = s.seats.length;
    s.seats = s.seats.filter(q => !person(q) || !q.away || t - q.away < HOLD);
    return s.seats.length !== n;
  }

  // ------------------------------------------------ for the house

  /** The last visitor left. A game that was going on stays on the table, for whoever sits down next. Otherwise it is packed up. */
  rest(t: number) {
    const { s } = this;
    if (!s.up) return;
    if (!this.worth) {
      this.clear();
      return;
    }
    for (const q of s.seats) if (person(q)) Object.assign(q, { who: GONE, key: '', away: 1 });
    s.since = t;
  }
  stays() {
    return this.s.up;
  }
  playing() {
    return this.going && this.watched;
  }
  leave(who: number, t: number) {
    const q = this.s.seats[this.place(who)];
    if (!q) return false;
    q.away ||= t;
    q.who = GONE;
    return true;
  }
  back(who: number, key: string) {
    const q = key ? this.s.seats.find(q => q.who === GONE && q.key === key) : undefined;
    if (!q) return false;
    q.who = who;
    q.away = 0;
    return true;
  }
  save(): unknown {
    return this.s;
  }
  load(saved: unknown) {
    this.last = 0;
    this.s = saved ? structuredClone(saved as G) : this.home();
  }
}
