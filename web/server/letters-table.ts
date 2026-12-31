// The dining table with Sealed with Wax on it: who plays, the round that is going on, and the cubes. letters.ts has the rules of a round, seats.ts who plays.
// The service keeps all cards. Everybody is told what lies open on the table, and each player also what is in their own hand (`secret`). The computers think here too, so that no page ever learns what they hold.
// Without a service the same table runs in the page.
//
// What somebody can ask for besides what seats.ts lists, as ["letters", what, ...]:
//   play, n, card, target, guess   n: how many cards were played before, so that one that comes late or twice does nothing. target: a place, or -1. guess: a card, or -1
//   next                     does not wait any longer for the next round

import { type Event, GOAL, type Move, type Player, Round, type State } from './letters.ts';
import { think } from './letters-mind.ts';
import { COMPUTER, FREE, person, type Seat, type SeatTold as Told, type State as Seats, Table } from './seats.ts';

/** When the others may ask for help. A card takes less thought than a tile. */
export const SLOW = 60_000;
/** How long a computer takes for its turn, so that everybody can follow, and how long the cards of a finished round lie open. */
export const PACE = 4600,
  SHOW = 14_000;
type Phase = 'set' | 'on' | 'show' | 'over';
interface Place extends Seat {
  cubes: number;
}
export interface SeatTold extends Told {
  cubes: number;
}
/** cards: how many are in the hand. open: the card itself, once a round is over, or 0. */
export interface PlayerTold {
  out: boolean;
  safe: boolean;
  played: number[];
  cards: number;
  open: number;
}
/** n: how many cards were played in this game. log: what happened in this round. won: who gets a cube for it. left: cards in the pile. aside: whether the card that was put aside is still there. spare: cards that lie open beside the pile. goal: cubes that win. first: who began this round. */
export interface LettersTold {
  up: boolean;
  seats: SeatTold[];
  phase: Phase;
  round: number;
  n: number;
  players: PlayerTold[];
  log: Event[];
  won: number[];
  left: number;
  aside: boolean;
  spare: number[];
  first: number;
  turn: number;
  goal: number;
  slow: boolean;
  mine?: Mine | null;
}
/** What only one player is told. known: what each of the others holds, as far as this one knows, or 0. */
export interface Mine {
  hand: number[];
  known: number[];
}
interface Saved extends Seats<Place> {
  phase: Phase;
  round: number;
  n: number;
  state: State | null;
  log: Event[];
  won: number[];
  first: number;
}

const HOME = (): Saved => ({
  up: false,
  seats: [],
  phase: 'set',
  round: 0,
  n: 0,
  state: null,
  log: [],
  won: [],
  first: 0,
  since: 0,
  help: -1,
});

export class LettersTable extends Table<Place, Saved> {
  protected patience = SLOW;
  protected home() {
    return HOME();
  }
  protected seat(q: Seat) {
    return { ...q, cubes: 0 };
  }
  protected get step() {
    return this.s.n;
  }
  protected get waiting() {
    return this.s.phase === 'on' ? [this.turn] : [];
  }
  told(t: number): LettersTold {
    const { s } = this;
    const open = s.phase === 'show' || s.phase === 'over';
    const players = (s.state?.players ?? []).map(
      (p): PlayerTold => ({
        out: p.out,
        safe: p.safe,
        played: [...p.played],
        cards: p.hand.length,
        open: open ? (p.hand[0] ?? 0) : 0,
      }),
    );
    const { turn } = this;
    return {
      up: s.up,
      seats: s.seats.map((q, i) => ({ ...this.seatTold(i, t), cubes: q.cubes })),
      phase: s.phase,
      round: s.round,
      n: s.n,
      players,
      log: [...s.log],
      won: s.won,
      left: s.state?.deck.length ?? 0,
      aside: !!s.state?.aside,
      spare: s.state?.spare ?? [],
      first: s.first,
      turn,
      goal: GOAL[s.seats.length] ?? 0,
      slow: this.isSlow(t),
    };
  }
  secret(who: number): Mine | null {
    const { s } = this;
    const i = this.place(who);
    const p = s.state?.players[i] as Player | undefined;
    return p ? { hand: [...p.hand], known: [...p.known] } : null;
  }
  private get turn() {
    const { s } = this;
    return s.phase === 'on' ? s.state!.turn : -1;
  }
  protected begin(t: number) {
    const { s } = this;
    s.n = s.round = 0;
    this.deal(Math.floor(this.chance() * s.seats.length), t);
  }
  protected does(mine: number, what: unknown, v: unknown[], t: number) {
    const { s } = this;
    if (what === 'next') {
      if (s.phase !== 'show') return false;
      this.deal(s.won[0], t);
      return true;
    }
    const [n, card, target, guess] = v;
    return (
      what === 'play' &&
      this.turn === mine &&
      n === s.n &&
      v.length === 4 &&
      this.play({ card, target, guess } as Move, t)
    );
  }
  private deal(first: number, t: number) {
    const { s } = this;
    Object.assign(s, {
      phase: 'on',
      round: s.round + 1,
      state: Round.deal(s.seats.length, first, this.chance).s,
      log: [],
      won: [],
      first,
      since: t,
      help: -1,
    } satisfies Partial<Saved>);
  }
  private play(m: Move, t: number) {
    const { s } = this;
    const r = new Round(s.state!);
    const e = r.play(m);
    if (!e) return false;
    s.log.push(e);
    s.n++;
    s.since = t;
    s.help = -1;
    if (!r.s.over) return true;
    s.won = r.winners;
    for (const i of s.won) s.seats[i].cubes++;
    s.phase = s.seats.some(q => q.cubes >= GOAL[s.seats.length]) ? 'over' : 'show';
    return true;
  }
  protected deserted() {
    this.clear();
  }

  /** When the next round begins, or the next computer plays. */
  protected get acts() {
    const { s } = this;
    if (s.phase === 'show') return s.since + SHOW;
    if (s.phase !== 'on') return Infinity;
    const q = s.seats[this.turn];
    if (!person(q) || s.help === s.n) return s.since + PACE;
    return q.away ? Math.max(s.since + PACE, q.away + FREE) : Infinity;
  }
  protected act(t: number) {
    const { s, turn } = this;
    if (s.phase === 'show') this.deal(s.won[0], t);
    else this.play(think(s.state!, s.seats[turn].level, this.chance), t);
  }
  protected get worth() {
    return super.worth || this.s.phase === 'show';
  }
  /** Goes on by itself after the service is gone. Computers take the places of the others. Only the service knew the cards, so the round that was going on is dealt anew, and the cubes stay. */
  static from(told: LettersTold, me: number, t: number, chance: () => number = Math.random) {
    const table = new LettersTable(chance);
    if (!told.up) return table;
    const seats = told.seats.map(
      (q): Place => ({ who: q.who === me ? me : COMPUTER, key: '', level: q.level, away: 0, cubes: q.cubes }),
    );
    table.load({
      ...HOME(),
      up: true,
      seats,
      phase: told.phase === 'over' ? 'over' : 'set',
      round: told.round,
      n: told.n,
      since: t,
      won: told.won,
      log: told.log,
    } satisfies Saved);
    if (told.phase === 'on' || told.phase === 'show') {
      table.s.round -= told.phase === 'on' ? 1 : 0;
      table.deal(told.phase === 'show' ? told.won[0] : told.first, t);
    } else if (told.phase === 'over')
      table.s.state = {
        deck: [],
        aside: 0,
        spare: told.spare,
        turn: 0,
        over: true,
        players: told.players.map(p => ({
          hand: p.open ? [p.open] : [],
          out: p.out,
          safe: p.safe,
          played: p.played,
          known: told.seats.map(() => 0),
          heard: 0,
        })),
      };
    return table;
  }
}
