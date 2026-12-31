// The chess board on the coffee table: who plays which side, whose turn it is, the clock, and how a game ends. chess.ts has the rules of the pieces.
// The service keeps it, so everybody sees the same game, nobody can move for somebody else, and it goes on when a player comes back after a moment.
//
// What a player can ask for, as ["chess", what, ...]:
//   sit, side, turned begins a game, or plays the pieces of the computer or of somebody who went away. 0: white, 1: black. turned: white is on the other side of the table
//   move, move, n     n: how many moves were made before, so that one that comes late or twice does nothing. The page of the other player also moves for the computer
//   draw | no | give  offers a draw or accepts one, says no to it, gives up
//   agree             the computer accepts the draw
//   near, 1 or 0      is at the board, or walked away
//   clock, minutes    how long each side may think, 0: as long as they like. Not after the first move
//   level, n          how strong the computer plays, see LEVELS. Not after the first move
//   clear             puts the pieces back

import { type Ending, Position } from './chess.ts';
import type { Play } from './play.ts';

export const NOBODY = -1,
  COMPUTER = 9,
  CLOCKS = [0, 3, 5, 10, 15],
  LEVELS = [600, 800, 1000, 1200, 1500],
  USUAL = 1000,
  FREE = 20_000,
  HOLD = 180_000,
  REST = 90_000,
  STILL = 600_000; // after how long somebody else can play for a player who is away, how long they can be away before the game is over, how long a finished game stays on the table, and after how long without a move nobody is thinking any more
export type Side = 0 | 1;
export type How = Ending | 'time' | 'given' | 'agreed' | 'left';
/** won: which side, or -1 for a draw. */
export interface Over {
  how: How;
  won: number;
}
/** left: milliseconds each side has. runs: whose clock is running, or -1. away: whether a player is not at the board. draw: the side that offers one, or -1. */
export interface ChessTold {
  players: [number, number];
  moves: number[];
  clock: number;
  left: [number, number];
  runs: number;
  away: [boolean, boolean];
  draw: number;
  over: Over | null;
  turned?: boolean;
  /** How strong the computer plays, in Elo. */
  level?: number;
}
interface Saved {
  players: [number, number];
  keys: [string, string];
  moves: number[];
  clock: number;
  left: [number, number];
  since: number;
  away: [number, number];
  draw: number;
  over: Over | null;
  done: number;
  turned?: boolean;
  /** Nobody plays, but the pieces stand as they were left. Whoever sits down goes on. */
  parked?: boolean;
}

const IDLE: Saved = {
  players: [NOBODY, NOBODY],
  keys: ['', ''],
  moves: [],
  clock: 0,
  left: [0, 0],
  since: 0,
  away: [0, 0],
  draw: -1,
  over: null,
  done: 0,
};
const pair = (who: number, side: Side, other: number): [number, number] => (side ? [other, who] : [who, other]);

export class Table implements Play {
  private s: Saved | null = null;
  private clock = 0;
  private level = USUAL;
  private p = new Position();

  /** While nobody plays, only the chosen clock. */
  told(t: number): ChessTold {
    const s = this.s ?? { ...IDLE, clock: this.clock };
    const runs = this.runs;
    return {
      players: [...s.players],
      moves: [...s.moves],
      clock: s.clock,
      left: s.left.map((v, i) => Math.max(0, i === runs ? v - (t - s.since) : v)) as [number, number],
      runs,
      away: s.away.map(v => v > 0) as [boolean, boolean],
      draw: s.draw,
      over: s.over,
      turned: !!s.turned,
      level: this.level,
    };
  }
  private get turn(): Side {
    return this.p.turn > 0 ? 0 : 1;
  }
  /** The clocks start with the first move. */
  private get runs(): number {
    const { s } = this;
    return s && s.clock && !s.over && !s.parked && s.moves.length ? this.turn : -1;
  }
  private side(who: number): number {
    return this.s?.players.indexOf(who) ?? -1;
  }

  ask(who: number, key: string, m: unknown[], t: number) {
    const late = this.tick(t);
    return this.act(who, key, m, t) || late;
  }
  private act(who: number, key: string, [what, a, b]: unknown[], t: number) {
    const s = this.s;
    const mine = this.side(who);
    const on = !!s && !s.over;
    if (what === 'sit') {
      if (a !== 0 && a !== 1) return false;
      return on ? this.join(who, key, a, t) : this.begin(who, key, a, !!b, t);
    }
    if (what === 'clock' || what === 'level') {
      if ((on && (mine < 0 || s.moves.length)) || !(what === 'clock' ? CLOCKS : LEVELS).includes(a as number))
        return false;
      if (what === 'level') {
        if (this.level === a) return false;
        this.level = a as number;
        return true;
      }
      this.clock = a as number;
      if (on) {
        s.clock = this.clock;
        s.left = [this.clock * 60_000, this.clock * 60_000];
      } else this.s = null;
      return true;
    }
    if (!s || mine < 0) return false;
    const other = (1 - mine) as Side;
    const alone = s.players[other] === COMPUTER;
    if (what === 'near') {
      const at = a ? 0 : s.away[mine] || t;
      if (at === s.away[mine]) return false;
      s.away[mine] = at;
      return true;
    }
    if (what === 'clear') {
      if (on && !alone) return false;
      this.s = null;
      return true;
    }
    if (!on) return false;
    if (what === 'move') return b === s.moves.length && (this.turn === mine || alone) && this.move(a, t);
    if (what === 'draw') {
      if (s.draw === mine || !s.moves.length) return false;
      if (s.draw === other) this.end({ how: 'agreed', won: -1 }, t);
      else s.draw = mine;
      return true;
    }
    if (what === 'no') {
      if (s.draw < 0 || (s.draw === mine && !alone)) return false;
      s.draw = -1;
      return true;
    }
    if (what === 'agree') {
      if (!alone || s.draw !== mine) return false;
      this.end({ how: 'agreed', won: -1 }, t);
      return true;
    }
    if (what === 'give') {
      this.end({ how: 'given', won: other }, t);
      return true;
    }
    return false;
  }
  /** Whoever played the last game together, and is still at the board, plays again. */
  private begin(who: number, key: string, side: Side, turned: boolean, t: number) {
    const { s } = this;
    const i = this.side(who);
    const o = 1 - i;
    const again = s && i >= 0 && s.players[o] !== COMPUTER && !s.away[o];
    this.p = new Position();
    const long = this.clock * 60_000;
    this.s = {
      ...IDLE,
      players: pair(who, side, again ? s.players[o] : COMPUTER),
      keys: side ? [again ? s.keys[o] : '', key] : [key, again ? s.keys[o] : ''],
      moves: [],
      clock: this.clock,
      left: [long, long],
      since: t,
      away: [0, 0],
      turned,
    };
    return true;
  }
  /** The side of the computer, or of somebody who is away, whatever was asked for. */
  private join(who: number, key: string, side: Side, t: number) {
    const s = this.s!;
    if (this.side(who) >= 0) return false;
    const free = ([side, 1 - side] as Side[]).find(
      i => s.players[i] === COMPUTER || (s.away[i] && t - s.away[i] >= FREE),
    );
    if (free === undefined) return false;
    s.players = pair(who, free, s.players[1 - free]);
    s.keys[free] = key;
    s.away[free] = 0;
    if (s.parked) {
      s.parked = false;
      s.players[1 - free] = COMPUTER;
      s.away[1 - free] = 0;
      s.since = t;
    }
    if (s.draw >= 0) s.draw = -1;
    if (!s.moves.length) s.since = t;
    return true;
  }
  private move(m: unknown, t: number) {
    const s = this.s!;
    const { p, turn } = this;
    if (!p.allows(m)) return false;
    if (this.runs >= 0) s.left[turn] = Math.max(0, s.left[turn] - (t - s.since));
    if (s.draw === 1 - turn) s.draw = -1; // an answer on the board is an answer to the offer, too
    s.since = t;
    p.play(m);
    s.moves.push(m);
    const how = p.ending();
    if (how) this.end({ how, won: how === 'mate' ? turn : -1 }, t);
    return true;
  }
  private end(over: Over, t: number) {
    const s = this.s!;
    const runs = this.runs;
    if (runs >= 0) s.left[runs] = Math.max(0, s.left[runs] - (t - s.since));
    s.since = t;
    s.over = over;
    s.draw = -1;
    s.done = t;
  }

  get due() {
    const { s } = this;
    if (!s || s.parked) return null;
    if (s.over) return s.done + REST;
    let first = s.since + 2 * STILL;
    const runs = this.runs;
    if (runs >= 0) first = Math.min(first, s.since + s.left[runs]);
    for (const v of s.away) if (v) first = Math.min(first, v + HOLD);
    return first;
  }
  tick(t: number) {
    const { s } = this;
    const { due } = this;
    if (!s || due === null || t < due) return false;
    if (s.over) {
      this.s = null;
      return true;
    }
    const runs: number = this.runs;
    // Nobody at the board any more: the pieces stay as they are. If only one went away, the other one is told
    const gone = s.players.map((w, i) => w === COMPUTER || (s.away[i] > 0 && t >= s.away[i] + HOLD));
    if (gone[0] && gone[1]) {
      this.park(t);
      return true;
    }
    if (runs >= 0 && t >= s.since + s.left[runs]) {
      const other = 1 - runs;
      this.end({ how: 'time', won: this.p.could(other ? -1 : 1) ? other : -1 }, t);
      return true;
    }
    if (!gone[0] && !gone[1]) this.s = null;
    else this.end({ how: 'left', won: gone[0] ? 1 : 0 }, t);
    return true;
  }
  /** Nobody plays any more, and nobody is remembered. A board on which nothing was moved is as good as a fresh one. */
  private park(t: number) {
    const s = this.s!;
    if (!s.moves.length) {
      this.s = null;
      return;
    }
    const { runs } = this;
    if (runs >= 0)
      s.left[runs] = Math.max(1000, s.left[runs] - Math.max(0, Math.min(...s.away.filter(v => v), t) - s.since));
    s.parked = true;
    s.keys = ['', ''];
    s.players = s.players.map((w, i) => (w === COMPUTER ? w : -2 - i)) as [number, number];
    s.away = s.players.map(w => (w === COMPUTER ? 0 : 1)) as [number, number];
    s.draw = -1;
    s.since = t;
  }
  rest(t: number) {
    const { s } = this;
    if (s?.over) this.s = null;
    else if (s && !s.parked) this.park(t);
  }
  stays() {
    return !!this.s || !!this.clock || this.level !== USUAL;
  }
  playing() {
    const { s } = this;
    return !!s && !s.over && !s.parked && s.players.some((w, i) => w >= 0 && w !== COMPUTER && !s.away[i]);
  }
  leave(who: number, t: number) {
    const { s } = this;
    const i = this.side(who);
    if (!s || i < 0) return false;
    s.away[i] ||= t;
    s.players[i] = -2 - i;
    return true;
  } // -2 and -3: somebody who is not in the house right now
  back(who: number, key: string) {
    const { s } = this;
    const i = s ? s.keys.findIndex((k, n) => k === key && s.players[n] <= -2) : -1;
    if (!s || i < 0) return false;
    s.players[i] = who;
    if (!s.over) s.away[i] = 0;
    return true;
  }

  save() {
    return { s: this.s, clock: this.clock, level: this.level };
  }
  load(saved: unknown) {
    const {
      s = null,
      clock = 0,
      level = USUAL,
    } = (saved ?? {}) as { s?: Saved | null; clock?: number; level?: number };
    this.clock = clock;
    this.level = level;
    this.s = s && structuredClone(s);
    this.p = new Position();
    for (const m of s?.moves ?? []) this.p.play(m);
  }
  /** Goes on by itself after the service is gone: the computer takes the place of whoever is not here. */
  static from(told: ChessTold, me: number, t: number) {
    const table = new Table();
    const i = told.players.indexOf(me);
    table.clock = told.clock;
    table.level = told.level ?? USUAL;
    if (i < 0 || told.over) return table;
    table.load({
      clock: told.clock,
      level: table.level,
      s: {
        ...IDLE,
        players: pair(me, i as Side, COMPUTER),
        keys: ['', ''],
        moves: [...told.moves],
        clock: told.clock,
        left: [...told.left],
        since: t,
        away: [0, 0],
        turned: told.turned,
      },
    });
    return table;
  }
}
