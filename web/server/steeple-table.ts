// The dining table with the tile game on it: the bag, and whose turn it is. steeple.ts has the rules of the tiles, seats.ts who plays.
// The service keeps the bag, and tells only the tile that is in somebody's hand. Without a service the same table runs in the page.
//
// What somebody can ask for besides what seats.ts lists, as ["steeple", what, ...]:
//   lay, n, x, y, turn, part   n: how many tiles were laid before, so that one that comes late or twice does nothing. The pages of the players also lay for the computers

import { bag, COUNTS, type Laid, Match, type Move, START } from './steeple.ts';
import { COMPUTER, type Seat, type SeatTold, type State, Table, USUAL } from './seats.ts';

/** laid: kind, x, y, turn, part of every tile after the first one. hand: the tile that has to be laid now, or -1. left: how many are in the bag. aside: tiles that fitted nowhere. first: which place began. slow: whether somebody may ask for help. */
export interface SteepleTold {
  up: boolean;
  seats: SeatTold[];
  phase: 'set' | 'on' | 'over';
  laid: number[][];
  hand: number;
  left: number;
  aside: number[];
  first: number;
  turn: number;
  slow: boolean;
}
interface Saved extends State {
  phase: 'set' | 'on' | 'over';
  laid: number[][];
  hand: number;
  bag: number[];
  aside: number[];
  first: number;
}

const HOME = (): Saved => ({
  up: false,
  seats: [],
  phase: 'set',
  laid: [],
  hand: -1,
  bag: [],
  aside: [],
  first: 0,
  since: 0,
  help: -1,
});
/** The board after these tiles. */
export function replay(players: number, first: number, laid: number[][]) {
  const m = new Match(players);
  laid.forEach(([kind, x, y, turn, part], i) => m.lay((first + i) % players, kind, { x, y, turn, part }));
  return m;
}
/** How many of every kind nobody has seen yet. */
export function unseen(t: Pick<SteepleTold, 'laid' | 'hand' | 'aside'>) {
  const n = [...COUNTS];
  n[START]--;
  for (const [k] of t.laid) n[k]--;
  for (const k of t.aside) n[k]--;
  if (t.hand >= 0) n[t.hand]--;
  return n;
}

export class SteepleTable extends Table<Seat, Saved> {
  private m: Match | null = null;
  protected home() {
    return HOME();
  }
  protected seat(q: Seat) {
    return q;
  }
  protected get step() {
    return this.s.laid.length;
  }
  protected get waiting() {
    return this.s.phase === 'on' ? [this.turn] : [];
  }
  told(t: number): SteepleTold {
    const { s } = this;
    return {
      up: s.up,
      seats: s.seats.map((_, i) => this.seatTold(i, t)),
      phase: s.phase,
      laid: s.laid.map(l => [...l]),
      hand: s.hand,
      left: s.bag.length,
      aside: [...s.aside],
      first: s.first,
      turn: this.turn,
      slow: this.isSlow(t),
    };
  }
  private get turn() {
    const { s } = this;
    return s.phase === 'on' ? (s.first + s.laid.length) % s.seats.length : -1;
  }
  protected begin(t: number) {
    const { s } = this;
    s.phase = 'on';
    s.first = Math.floor(this.chance() * s.seats.length);
    s.bag = bag(this.chance);
    s.laid = [];
    s.aside = [];
    this.m = new Match(s.seats.length);
    this.draw(t);
  }
  protected does(mine: number, what: unknown, [n, ...v]: unknown[], t: number) {
    const { turn } = this;
    return what === 'lay' && n === this.step && (turn === mine || this.stands(turn, t)) && this.lay(v, t);
  }
  private lay(v: unknown[], t: number) {
    const { s, turn } = this;
    const [x, y, q, part] = v as number[];
    const move: Move = { x, y, turn: q, part };
    if (v.length !== 4 || !this.m!.lay(turn, s.hand, move)) return false;
    s.laid.push([s.hand, x, y, q, part]);
    this.draw(t);
    return true;
  }
  /** The next tile out of the bag. What fits nowhere is set aside. */
  private draw(t: number) {
    const { s } = this;
    s.since = t;
    s.help = -1;
    for (let k = s.bag.pop(); k !== undefined; k = s.bag.pop()) {
      if (this.m!.places(k).length) {
        s.hand = k;
        return;
      }
      s.aside.push(k);
    }
    this.finish(t);
  }
  private finish(t: number) {
    const { s } = this;
    s.phase = 'over';
    s.hand = -1;
    s.since = t;
  }
  protected deserted(t: number) {
    this.finish(t);
  }
  protected clear() {
    super.clear();
    this.m = null;
  }
  load(saved: unknown) {
    super.load(saved);
    const { s } = this;
    this.m = s.phase === 'set' ? null : replay(s.seats.length, s.first, s.laid);
  }
  /** Goes on by itself after the service is gone. Computers take the places of the others, and the bag is mixed again, because only the service knew what is in it. */
  static from(told: SteepleTold, me: number, t: number, chance: () => number = Math.random) {
    const table = new SteepleTable(chance);
    if (!told.up) return table;
    const rest = unseen(told).flatMap((n, k) => Array(n).fill(k) as number[]);
    for (let i = rest.length - 1; i > 0; i--) {
      const j = Math.floor(chance() * (i + 1));
      [rest[i], rest[j]] = [rest[j], rest[i]];
    }
    table.load({
      ...HOME(),
      up: true,
      phase: told.phase,
      laid: told.laid,
      hand: told.hand,
      aside: told.aside,
      first: told.first,
      since: t,
      bag: told.phase === 'on' ? rest : [],
      seats: told.seats.map(q =>
        q.who === me
          ? { who: me, key: '', level: USUAL, away: 0 }
          : { who: COMPUTER, key: '', level: q.level, away: 0 },
      ),
    } satisfies Saved);
    return table;
  }
}
export type { Laid };
