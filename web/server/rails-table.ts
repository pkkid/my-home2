// The dining table with the train game on it: whose turn it is, and all cards. rails.ts has the rules, seats.ts who plays, rails-mind.ts the computers, which think here, so that no page ever learns what they hold.
// Everybody is told what lies open on the table, and each player also what is in their own hand (`secret`). Without a service the same table runs in the page.
//
// What somebody can ask for besides what seats.ts lists, as ["rails", what, ...], with n: how many things happened in this game before, so that a message that comes late or twice does nothing:
//   keep, n, [ticket, ...]        keeps these of the tickets on offer: two or more at the beginning, later one or more
//   card, n, i                    takes the open card i, or one from the pile with -1
//   claim, n, route, color, engines   builds a route with cards of this color, so many of them engines
//   tickets, n                    looks at three more tickets

import {
  ANY,
  built,
  cards,
  CARS,
  COLORS,
  type Count,
  count,
  LAST,
  open,
  ROUTES,
  ROW,
  shuffle,
  TICKETS,
  total,
  winners,
  ways,
} from './rails.ts';
import { choose, think, type View } from './rails-mind.ts';
import { COMPUTER, FREE, person, type Seat, type SeatTold as Told, type State, Table, USUAL } from './seats.ts';

/** How long a computer takes, so that everybody can follow: for its turn, and for a second card. */
export const PACE = 3000,
  SECOND = 1700;
type Phase = 'set' | 'pick' | 'on' | 'over';
/** hand, tickets: how many. offer: how many tickets they choose from right now. */
export interface SeatTold extends Told {
  cars: number;
  hand: number;
  tickets: number;
  offer: number;
  points: number;
}
/** What happened last. card: a color, or -1 for one nobody saw. slot: from where in the row, or -1. route, kept: which one was built, and how many tickets were kept. */
export interface Did {
  who: number;
  what: 'card' | 'claim' | 'look' | 'keep';
  card?: number;
  slot?: number;
  route?: number;
  paid?: number[];
  kept?: number;
}
/** row: the open cards, -1 where none is left. deck, pile: how many cards and tickets are left. owner: which place built each route, or -1. drawn: one card is taken already. last: how many turns are left at the end, or -1. end, won: the count, once it is over. */
export interface RailsTold {
  up: boolean;
  seats: SeatTold[];
  phase: Phase;
  n: number;
  row: number[];
  deck: number;
  pile: number;
  owner: number[];
  turn: number;
  drawn: boolean;
  last: number;
  did: Did | null;
  slow: boolean;
  end: Count[] | null;
  won: number[];
  mine?: Mine | null;
}
/** What only one player is told. hand: how many of each color. */
export interface Mine {
  hand: number[];
  tickets: number[];
  offer: number[];
}
interface Hand {
  cards: number[];
  tickets: number[];
  offer: number[];
  cars: number;
}
interface Saved extends State {
  phase: Phase;
  n: number;
  hands: Hand[];
  deck: number[];
  row: number[];
  discard: number[];
  pile: number[];
  owner: number[];
  turn: number;
  drawn: boolean;
  last: number;
  did: Did | null;
}

const HOME = (): Saved => ({
  up: false,
  seats: [],
  phase: 'set',
  n: 0,
  hands: [],
  deck: [],
  row: [],
  discard: [],
  pile: [],
  owner: ROUTES.map(() => -1),
  turn: -1,
  drawn: false,
  last: -1,
  did: null,
  since: 0,
  help: -1,
});
const none = () => Array(COLORS).fill(0) as number[];
const whole = (v: unknown): v is number => Number.isInteger(v);
export const EMPTY: RailsTold = {
  up: false,
  seats: [],
  phase: 'set',
  n: 0,
  row: [],
  deck: 0,
  pile: 0,
  owner: [],
  turn: -1,
  drawn: false,
  last: -1,
  did: null,
  slow: false,
  end: null,
  won: [],
};

export class RailsTable extends Table<Seat, Saved> {
  protected home() {
    return HOME();
  }
  protected seat(q: Seat) {
    return q;
  }
  protected get step() {
    return this.s.n;
  }
  told(t: number): RailsTold {
    const { s } = this;
    const end =
      s.phase === 'over' && s.hands.length
        ? count(
            s.owner,
            s.hands.map(h => h.tickets),
          )
        : null;
    return {
      up: s.up,
      seats: s.seats.map((_, i) => {
        const h = s.hands[i];
        return {
          ...this.seatTold(i, t),
          cars: h?.cars ?? CARS,
          hand: h ? total(h.cards) : 0,
          tickets: h?.tickets.length ?? 0,
          offer: h?.offer.length ?? 0,
          points: built(i, s.owner),
        };
      }),
      phase: s.phase,
      n: s.n,
      row: [...s.row],
      deck: s.deck.length,
      pile: s.pile.length,
      owner: [...s.owner],
      turn: s.phase === 'on' ? s.turn : -1,
      drawn: s.drawn,
      last: s.last,
      did: s.did,
      slow: this.isSlow(t),
      end,
      won: end ? winners(end) : [],
    };
  }
  secret(who: number): Mine | null {
    const h = this.s.hands[this.place(who)];
    return h ? { hand: [...h.cards], tickets: [...h.tickets], offer: [...h.offer] } : null;
  }
  protected get waiting() {
    const { s } = this;
    return s.phase === 'on'
      ? [s.turn]
      : s.phase === 'pick'
        ? s.hands.flatMap((h, i) => (h.offer.length ? [i] : []))
        : [];
  }
  protected does(mine: number, what: unknown, [n, ...v]: unknown[], t: number) {
    const { s } = this;
    if (what === 'keep' && s.phase === 'pick') return Array.isArray(v[0]) && this.keep(mine, v[0], t); // all choose at the same time, so n says nothing here
    if (n !== s.n || s.turn !== mine) return false;
    return what === 'keep' ? Array.isArray(v[0]) && this.keep(mine, v[0], t) : this.takes(mine, what, v, t);
  }
  /** Something in the own turn. */
  private takes(i: number, what: unknown, v: unknown[], t: number): boolean {
    const { s } = this;
    if (s.phase !== 'on' || s.hands[i].offer.length) return false;
    if (what === 'card') return whole(v[0]) && this.card(i, v[0], t);
    if (s.drawn) return false;
    if (what === 'claim') return this.claim(i, v, t);
    if (what === 'tickets') return this.look(i, t);
    return false;
  }
  // ------------------------------------------------ the game

  protected begin(t: number) {
    const { s, chance } = this;
    s.phase = 'pick';
    s.owner = ROUTES.map(() => -1);
    s.deck = shuffle(cards(), chance);
    s.pile = shuffle(
      TICKETS.map((_, i) => i),
      chance,
    );
    s.discard = [];
    s.hands = s.seats.map(() => ({ cards: none(), tickets: [], offer: s.pile.splice(-3), cars: CARS }));
    for (const h of s.hands) for (let k = 0; k < 4; k++) h.cards[s.deck.pop()!]++;
    s.row = Array(ROW).fill(-1);
    this.fill();
    s.turn = Math.floor(chance() * s.seats.length);
    s.drawn = false;
    s.last = -1;
    s.did = null;
    s.n = 0;
    s.since = t;
    s.help = -1;
  }
  /** The next card of the pile. When it is used up, the played ones are mixed again. */
  private draw() {
    const { s } = this;
    if (!s.deck.length) {
      s.deck = shuffle(s.discard, this.chance);
      s.discard = [];
    }
    return s.deck.pop() ?? -1;
  }
  /** Fills the row. Three engines or more in it are put away with the rest, and five new cards come, unless there is hardly anything else left. */
  private fill() {
    const { s } = this;
    for (let k = 0; k < 20; k++) {
      for (let i = 0; i < ROW; i++) if (s.row[i] < 0) s.row[i] = this.draw();
      if (
        s.row.filter(c => c === ANY).length < 3 ||
        [...s.row, ...s.deck, ...s.discard].filter(c => c >= 0 && c !== ANY).length < 3
      )
        break;
      s.discard.push(...s.row.filter(c => c >= 0));
      s.row.fill(-1);
    }
    if (!s.deck.length && s.discard.length) {
      s.deck = shuffle(s.discard, this.chance);
      s.discard = [];
    }
  }
  private card(i: number, slot: number, t: number) {
    const { s } = this;
    const h = s.hands[i];
    if (slot < -1 || slot >= ROW) return false;
    const c = slot < 0 ? this.draw() : s.row[slot];
    if (c < 0 || (slot >= 0 && c === ANY && s.drawn)) return false;
    h.cards[c]++;
    if (slot >= 0) s.row[slot] = -1;
    this.fill();
    this.note(t, { who: i, what: 'card', card: slot < 0 ? -1 : c, slot });
    if (s.drawn || (slot >= 0 && c === ANY) || (!s.deck.length && s.row.every(q => q < 0 || q === ANY))) this.next();
    else s.drawn = true;
    return true;
  }
  private claim(i: number, v: unknown[], t: number) {
    const { s } = this;
    const h = s.hands[i];
    const [route, color, engines] = v as number[];
    if (!v.slice(0, 3).every(whole) || !ROUTES[route] || !open(route, i, s.owner, s.seats.length)) return false;
    const long = ROUTES[route][2];
    if (long > h.cars || !ways(route, h.cards).some(([c, e]) => c === color && e === engines)) return false;
    const paid = none();
    paid[ANY] += engines;
    if (color !== ANY) paid[color] += long - engines;
    paid.forEach((n, c) => {
      h.cards[c] -= n;
      for (let k = 0; k < n; k++) s.discard.push(c);
    });
    h.cars -= long;
    s.owner[route] = i;
    this.fill();
    this.note(t, { who: i, what: 'claim', route, paid });
    if (s.last < 0 && h.cars <= LAST) s.last = s.seats.length + 1;
    this.next();
    return true;
  }
  private look(i: number, t: number) {
    const { s } = this;
    if (!s.pile.length) return false;
    s.hands[i].offer = s.pile.splice(-3);
    this.note(t, { who: i, what: 'look' });
    return true;
  }
  private keep(i: number, some: unknown[], t: number) {
    const { s } = this;
    const h = s.hands[i];
    const kept = h.offer.filter(q => some.includes(q));
    if (!h.offer.length || kept.length !== some.length || kept.length < this.least(i)) return false;
    h.tickets.push(...kept);
    s.pile.unshift(...h.offer.filter(q => !kept.includes(q)));
    h.offer = [];
    if (s.phase === 'pick') {
      if (s.hands.every(q => !q.offer.length)) {
        s.phase = 'on';
        s.since = t;
      }
      return true;
    }
    this.note(t, { who: i, what: 'keep', kept: kept.length });
    this.next();
    return true;
  }
  /** How many tickets somebody has to keep. */
  private least(i: number) {
    const { s } = this;
    return Math.min(s.hands[i].offer.length, s.phase === 'pick' ? 2 : 1);
  }
  private note(t: number, did: Did) {
    const { s } = this;
    s.n++;
    s.did = did;
    s.since = t;
    s.help = -1;
  }
  /** Whether there is anything at all that somebody could do. */
  private able(i: number) {
    const { s } = this;
    const h = s.hands[i];
    return (
      s.deck.length > 0 ||
      s.row.some(c => c >= 0) ||
      s.pile.length > 0 ||
      ROUTES.some((r, k) => r[2] <= h.cars && open(k, i, s.owner, s.seats.length) && ways(k, h.cards).length > 0)
    );
  }
  /** On to the next player who can do something. After somebody has two cars or fewer left, everybody has one more turn, they too. */
  private next() {
    const { s } = this;
    s.drawn = false;
    for (let k = 0; k < s.seats.length; k++) {
      if (s.last > 0) s.last--;
      if (s.last === 0) break;
      s.turn = (s.turn + 1) % s.seats.length;
      if (this.able(s.turn)) return;
    }
    this.finish(s.since);
  }
  private finish(t: number) {
    const { s } = this;
    s.phase = 'over';
    s.drawn = false;
    s.turn = -1;
    s.since = t;
    for (const h of s.hands) {
      s.pile.push(...h.offer);
      h.offer = [];
    }
  }
  protected deserted(t: number) {
    this.finish(t);
  }

  /** One step of the computer at this place. */
  private play(i: number, t: number) {
    const { s, chance } = this;
    const h = s.hands[i];
    const q = s.seats[i];
    const level = person(q) ? USUAL : q.level;
    const v: View = {
      me: i,
      players: s.seats.length,
      owner: s.owner,
      cars: s.hands.map(o => o.cars),
      hand: h.cards,
      tickets: h.tickets,
      row: s.row,
      deck: s.deck.length,
      pile: s.pile.length,
      drawn: s.drawn,
      last: s.last,
    };
    if (h.offer.length) {
      if (!this.keep(i, choose(v, h.offer, this.least(i), level, chance), t)) this.keep(i, [...h.offer], t);
      return;
    }
    const act = think(v, level, chance);
    if (act && this.takes(i, act[0], act.slice(1), t)) return;
    for (const slot of [-1, 0, 1, 2, 3, 4]) if (this.takes(i, 'card', [slot], t)) return;
    if (this.takes(i, 'tickets', [], t)) return;
    this.note(t, { who: i, what: 'keep', kept: 0 });
    this.next(); // it always goes on
  }
  /** When the next computer does something. */
  protected get acts() {
    const { s } = this;
    const all = this.waiting.map(i => {
      const q = s.seats[i];
      if (!person(q) || s.help === s.n) return s.since + (s.phase === 'pick' ? 400 : s.drawn ? SECOND : PACE);
      return q.away ? Math.max(q.away + FREE, s.since + PACE) : Infinity;
    });
    return Math.min(Infinity, ...all);
  }

  protected act(t: number) {
    if (this.s.phase === 'on') this.play(this.s.turn, t);
    else for (const i of this.waiting) if (this.stands(i, t)) this.play(i, t);
  }

  /** Goes on by itself after the service is gone. Computers take the places of the others, with new cards and tickets, because only the service knew what they held. */
  static from(told: RailsTold, me: number, t: number, chance: () => number = Math.random) {
    const table = new RailsTable(chance);
    if (!told.up) return table;
    const at = told.seats.findIndex(q => q.who === me && me >= 0);
    const seats = told.seats.map((q, i) =>
      i === at ? { who: me, key: '', level: USUAL, away: 0 } : { who: COMPUTER, key: '', level: q.level, away: 0 },
    );
    if (told.phase === 'set' || told.phase === 'over') {
      table.load({ ...HOME(), up: true, seats, since: t });
      return table;
    }
    const left = none();
    const own = told.mine;
    for (const c of cards()) left[c]++;
    own?.hand.forEach((n, c) => {
      left[c] -= n;
    });
    for (const c of told.row) if (c >= 0) left[c]--;
    const deck = shuffle(
      left.flatMap((n, c) => Array(n).fill(c) as number[]),
      chance,
    );
    const pile = shuffle(
      TICKETS.map((_, i) => i).filter(i => !own?.tickets.includes(i) && !own?.offer.includes(i)),
      chance,
    );
    const hands = told.seats.map((q, i): Hand => {
      if (i === at && own)
        return { cards: [...own.hand], tickets: [...own.tickets], offer: [...own.offer], cars: q.cars };
      const h = none();
      for (const c of deck.splice(0, q.hand)) h[c]++;
      return { cards: h, tickets: pile.splice(0, q.tickets), offer: pile.splice(0, q.offer), cars: q.cars };
    });
    const discard = deck.splice(Math.min(told.deck, deck.length));
    table.load({
      ...HOME(),
      up: true,
      seats,
      phase: told.phase,
      n: told.n,
      hands,
      deck,
      row: [...told.row],
      discard,
      pile,
      owner: [...told.owner],
      turn: told.turn < 0 ? 0 : told.turn,
      drawn: told.drawn,
      last: told.last,
      since: t,
    } satisfies Saved);
    return table;
  }
}
