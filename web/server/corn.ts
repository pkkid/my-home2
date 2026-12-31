// Cornhole on the lawn: whether the boards are out, who plays, whose turn it is, where every bag lies, and the score. bags.ts has the way the bags fly and slide.
// The service works out every throw itself, so everybody sees the bags in the same places and nobody can score without throwing.
//
// What somebody can ask for, as ["corn", what, ...]:
//   up, down            carries the boards and bags to the lawn, or back into the shed
//   play                picks up the bags: alone, or against whoever plays alone right now
//   throw, n, [7 numbers]   n: how many bags were thrown in this round before, so that one that comes late or twice does nothing. The numbers: where the bag leaves the hand,
//                       how fast, in the axes of the court (see bags.ts), and its spin in turns a second
//   next                picks the bags up at the other board, and begins the next round there
//   stop                has enough

import type { Around, Play } from './play.ts';
import { Bag, Court, COURT, FRONT, type Lies } from './bags.ts';

export const NOBODY = -1,
  BAGS = 8,
  GOAL = 21,
  WALK = 3.2,
  IDLE = 240_000,
  REST = 120_000,
  HOLD = 90_000; // WALK: how near the board one has to be to pick up the bags. After how long a player who does nothing is out, how long the result stays, and how long somebody can be away
/** The last throw. n: which one of the round it was. took: how long until everything lay still, in milliseconds. */
export interface Last {
  n: number;
  bag: number;
  way: number[];
  took: number;
}
/** end: from which side they throw, -1 or 1. first: who throws first in this round. lies: what every bag counts for. won: the last round, as points of each side. best: of somebody who plays alone, in one round. */
export interface CornTold {
  up: boolean;
  players: [number, number];
  alone: boolean;
  scores: [number, number];
  round: number;
  end: number;
  turn: number;
  first: number;
  thrown: number;
  bags: (number[] | null)[];
  lies: Lies[];
  last: Last | null;
  won: [number, number] | null;
  best: number;
  over: { won: number; left: boolean } | null;
  away: [boolean, boolean];
  since: number;
}
interface Saved {
  up: boolean;
  players: [number, number];
  keys: [string, string];
  alone: boolean;
  scores: [number, number];
  round: number;
  end: number;
  first: number;
  thrown: number;
  bags: (number[] | null)[];
  lies: Lies[];
  last: Last | null;
  won: [number, number] | null;
  best: number;
  over: { won: number; left: boolean } | null;
  away: [number, number];
  since: number;
}

const HOME: Saved = {
  up: false,
  players: [NOBODY, NOBODY],
  keys: ['', ''],
  alone: true,
  scores: [0, 0],
  round: 0,
  end: -1,
  first: 0,
  thrown: 0,
  bags: Array(BAGS).fill(null),
  lies: Array(BAGS).fill('air'),
  last: null,
  won: null,
  best: 0,
  over: null,
  away: [0, 0],
  since: 0,
};
export const POINTS_OF: Record<Lies, number> = { air: 0, off: 0, on: 1, in: 3 };
/** Which bag is thrown as the nth one of a round. Bags 0 to 3 are red and belong to the first player, 4 to 7 are blue. */
export const bagOf = (n: number, first: number) => ((n + first) % 2) * 4 + (n >> 1);
/** What the bags of both sides count, before one is taken from the other. */
export const count = (lies: Lies[]): [number, number] =>
  [0, 4].map(i => lies.slice(i, i + 4).reduce((s, l) => s + POINTS_OF[l], 0)) as [number, number];

/** Whether somebody can really throw like this: from beside or behind their own board, forward, and not with the strength of a cannon. */
export function fair(way: unknown, end: number): way is number[] {
  if (!Array.isArray(way) || way.length !== 7 || !way.every(v => typeof v === 'number' && Number.isFinite(v)))
    return false;
  const [x, y, z, a, b, c, spin] = way as number[];
  const back = x * end;
  return (
    back > FRONT - 0.5 &&
    back < FRONT + 2.4 &&
    Math.abs(y) < 2 &&
    z > 0.1 &&
    z < 2.1 &&
    -a * end > 0 &&
    Math.hypot(a, b, c) < 14 &&
    Math.abs(spin) < 3
  );
}
/** Whether a visitor, as in ["at", ...] and so in centimeters, is near the board at this end. */
export const beside = (at: number[], end: number) => {
  const a = (COURT[2] * Math.PI) / 180;
  const far = (FRONT + 0.6) * end;
  return Math.hypot(at[0] / 100 - COURT[0] - far * Math.cos(a), -at[2] / 100 - COURT[1] - far * Math.sin(a)) < WALK;
};
/** Lets a bag go, among the others that lie there. Leaves the court as it is when all is still. */
export function toss(bags: (number[] | null)[], bag: number, way: number[]) {
  const court = new Court(Array.from({ length: BAGS }, () => new Bag()));
  bags.forEach((p, i) => {
    if (p) court.bags[i].packed = p;
  });
  court.bags[bag].throw({ at: way.slice(0, 3), v: way.slice(3, 6), spin: way[6] });
  return court;
}

export class Corn implements Play {
  private s: Saved = structuredClone(HOME);

  told(t: number): CornTold {
    const { keys, away, since, ...s } = structuredClone(this.s);
    void keys;
    return { ...s, turn: this.turn, away: away.map(v => v > 0) as [boolean, boolean], since: t - since };
  }
  private get on() {
    return this.s.players[0] !== NOBODY && !this.s.over;
  }
  private get turn() {
    const { s } = this;
    return s.alone ? 0 : (s.thrown + s.first) % 2;
  }
  private side(who: number) {
    return this.s.players.indexOf(who);
  }

  ask(who: number, key: string, m: unknown[], t: number, around: Around) {
    const late = this.tick(t);
    return this.act(who, key, m, t, around) || late;
  }
  private act(who: number, key: string, [what, n, way]: unknown[], t: number, around: Around): boolean {
    const { s } = this;
    const mine = this.side(who);
    if (what === 'up') {
      if (s.up) return false;
      this.s = { ...structuredClone(HOME), up: true, since: t };
      return true;
    }
    if (!s.up) return false;
    if (what === 'down') {
      if (this.on && (mine < 0 || !s.alone)) return false;
      this.s = structuredClone(HOME);
      return true;
    }
    if (what === 'play') return this.join(who, key, t);
    if (mine < 0 || !this.on) return false;
    if (what === 'stop') {
      if (s.alone) this.done(t);
      else this.end(1 - mine, true, t);
      return true;
    }
    if (what === 'throw')
      return (
        n === s.thrown &&
        s.thrown < BAGS &&
        this.turn === mine &&
        t - s.since >= (s.last?.took ?? 0) - 800 &&
        fair(way, s.end) &&
        this.throw(way, t)
      );
    if (what === 'next') {
      const at = around.at(who);
      if (s.thrown < BAGS || t - s.since < (s.last?.took ?? 0) - 800 || (at && !beside(at, -s.end))) return false;
      this.next(t);
      return true;
    }
    return false;
  }
  private join(who: number, key: string, t: number) {
    const { s } = this;
    const mine = this.side(who);
    if (this.on) {
      if (mine >= 0 || !s.alone) return false;
      if (s.away[0]) this.begin([who, NOBODY], [key, ''], t);
      else this.begin([s.players[0], who], [s.keys[0], key], t);
      return true;
    }
    const old = s.over && mine >= 0 && s.players[1 - mine] >= 0 && !s.away[1 - mine] ? s : null;
    if (old) this.begin([...old.players], [...old.keys], t);
    else this.begin([who, NOBODY], [key, ''], t);
    return true; // the same two again
  }
  /** They begin at the end where they are, with all bags in their hands. */
  private begin(players: [number, number], keys: [string, string], t: number) {
    const { end, over, first, thrown } = this.s;
    this.s = {
      ...structuredClone(HOME),
      up: true,
      players,
      keys,
      alone: players[1] === NOBODY,
      end: thrown >= BAGS ? -end : end,
      first: over && !over.left ? over.won : first,
      since: t,
    };
  }
  private throw(way: number[], t: number) {
    const { s } = this;
    const bag = bagOf(s.thrown, s.alone ? 0 : s.first);
    const before = s.bags;
    const court = toss(before, bag, way);
    court.settle();
    s.last = { n: s.thrown, bag, way: [...way], took: Math.round(court.time * 1000) };
    s.bags = court.bags.map(b => (b.waits ? null : b.packed));
    s.lies = court.bags.map(b => b.lies);
    s.thrown++;
    s.since = t;
    s.won = null;
    if (s.thrown === BAGS) this.score(t);
    return true;
  }
  private score(t: number) {
    const { s } = this;
    const both = count(s.lies);
    if (s.alone) {
      s.won = [both[0] + both[1], 0];
      s.scores[0] = s.won[0];
      s.best = Math.max(s.best, s.won[0]);
      return;
    }
    const d = both[0] - both[1];
    s.won = [Math.max(0, d), Math.max(0, -d)];
    s.scores = [s.scores[0] + s.won[0], s.scores[1] + s.won[1]];
    const w = s.scores.findIndex(v => v >= GOAL);
    if (w >= 0) this.end(w, false, t);
  }
  /** Whoever scored throws first. */
  private next(t: number) {
    const { s } = this;
    if (s.won && !s.alone && s.won[0] !== s.won[1]) s.first = s.won[0] ? 0 : 1;
    Object.assign(s, {
      thrown: 0,
      bags: HOME.bags.slice(),
      lies: HOME.lies.slice(),
      last: null,
      end: -s.end,
      round: s.round + 1,
      since: t,
    });
    if (s.alone) s.scores[0] = 0;
  }
  private end(won: number, left: boolean, t: number) {
    this.s.over = { won, left };
    this.s.since = t;
  }
  /** Nobody plays any more. The bags stay where they are. */
  private done(t: number) {
    Object.assign(this.s, {
      players: [NOBODY, NOBODY],
      keys: ['', ''],
      over: null,
      scores: [0, 0],
      alone: true,
      away: [0, 0],
      since: t,
    });
  }

  get due() {
    const { s } = this;
    if (s.players[0] === NOBODY) return null;
    let first = s.since + (s.over ? REST : IDLE) + (s.last?.took ?? 0);
    for (const v of s.away) if (v && !s.over) first = Math.min(first, v + HOLD);
    return first;
  }
  tick(t: number) {
    const { due, s } = this;
    if (due === null || t < due) return false;
    if (s.over || s.alone) {
      this.done(t);
      return true;
    }
    const gone = s.away.map(v => v > 0 && t >= v + HOLD);
    const late = t >= s.since + IDLE;
    if ((gone[0] && gone[1]) || (late && s.thrown === BAGS)) this.done(t);
    else this.end(gone[0] || (!gone[1] && this.turn === 0) ? 1 : 0, true, t);
    return true;
  }
  leave(who: number, t: number) {
    const { s } = this;
    const i = this.side(who);
    if (i < 0) return false;
    if (s.over) {
      this.done(t);
      return true;
    }
    s.away[i] = t;
    s.players[i] = -2 - i;
    return true;
  }
  back(who: number, key: string, t: number) {
    const { s } = this;
    const i = s.keys.findIndex((k, n) => k && k === key && s.players[n] <= -2);
    if (i < 0) return false;
    s.players[i] = who;
    s.away[i] = 0;
    s.since = Math.max(s.since, t - IDLE / 2);
    return true;
  }

  playing() {
    return this.on && this.s.players.some(w => w >= 0);
  }
  stays() {
    return this.s.up;
  }
  rest(t: number) {
    if (this.s.players[0] !== NOBODY) this.done(t);
  }
  save() {
    return this.s;
  }
  load(s: unknown) {
    this.s = s ? structuredClone(s as Saved) : structuredClone(HOME);
  }
  /** Goes on alone after the service is gone. */
  static from(told: CornTold, me: number, t: number) {
    const c = new Corn();
    const { turn, away, since, ...s } = told;
    const mine = told.players.indexOf(me);
    c.s = { ...s, keys: ['', ''], away: [0, 0], since: t };
    if (told.up && (mine < 0 || told.over)) c.done(t);
    else if (mine >= 0 && !told.alone) {
      c.s = {
        ...structuredClone(HOME),
        up: true,
        end: told.end,
        players: [me, NOBODY],
        bags: told.bags,
        lies: told.lies,
        thrown: 0,
        since: t,
      };
      c.s.bags = HOME.bags.slice();
      c.s.lies = HOME.lies.slice();
    }
    return c;
  }
}
