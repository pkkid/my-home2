// The rules of Sealed with Wax, the card game for the dining table: eight kinds of people at court, sixteen cards, and one letter that should reach the princess.
// Two to four players hold one card each. A turn is one more card, and then one of the two is played and does what it says. Whoever is caught is out until the next round.
// The cards, their numbers, and what they do are those of the classic edition of Love Letter (the owner wanted exactly these). The name of the game, its words, and its pictures are our own: never show the
// name of the real game on the site, and never copy its texts or art. This file knows one round and nothing about the table, the service, or the page.

export const NAME = 'Sealed with Wax';
/** How many cubes win the game, by the number of players. */
export const GOAL = [0, 0, 7, 5, 4];
/** Cards that lie open beside the pile when only two play. */
export const SPARE = 3;
export const GUARD = 1,
  PRIEST = 2,
  BARON = 3,
  HANDMAID = 4,
  PRINCE = 5,
  KING = 6,
  COUNTESS = 7,
  PRINCESS = 8,
  ALL = 16;
/** needs: whom a card is played on. other: somebody else. any: the player as well. */
export interface Card {
  name: string;
  count: number;
  needs?: 'other' | 'any';
  text: string;
}
export const CARDS: Card[] = [
  { name: '', count: 0, text: '' },
  {
    name: 'Guard',
    count: 5,
    needs: 'other',
    text: 'Name a card, but not the Guard. If the player you pick holds it, they are out.',
  },
  { name: 'Priest', count: 2, needs: 'other', text: "Look at another player's card." },
  {
    name: 'Baron',
    count: 2,
    needs: 'other',
    text: 'Compare cards with another player in secret. The lower one is out.',
  },
  { name: 'Handmaid', count: 2, text: 'Nobody can pick you until your next turn.' },
  {
    name: 'Prince',
    count: 2,
    needs: 'any',
    text: 'Somebody throws their card away and draws a new one. It can be you.',
  },
  { name: 'King', count: 1, needs: 'other', text: 'Swap cards with another player.' },
  {
    name: 'Countess',
    count: 1,
    text: 'Does nothing. But if you also hold the King or a Prince, you have to play her.',
  },
  { name: 'Princess', count: 1, text: 'If you play her or have to throw her away, you are out.' },
];

/** target: a player, or -1. guess: the card a Guard asks for, or -1. */
export interface Move {
  card: number;
  target: number;
  guess: number;
}
/** Something that happened, as everybody at the table saw it. hit: whether a guess was right. out: who is out now. thrown: a card that was thrown away because of a Prince. idle: there was nobody to pick. */
export interface Event {
  who: number;
  card: number;
  target: number;
  guess: number;
  hit: boolean;
  out: number[];
  thrown: number;
  idle: boolean;
}
/** hand: one card, or two for whoever's turn it is, or none. out: until the next round. safe: a Handmaid looks after them. known: which card each player holds, as far as this one knows for sure, or 0. heard: what everybody at the table knows about the card: one bit for each it could be. */
export interface Player {
  hand: number[];
  out: boolean;
  safe: boolean;
  played: number[];
  known: number[];
  heard: number;
}
/** aside: the card that nobody sees, or 0 once a Prince had to take it. spare: those that lie open. */
export interface State {
  deck: number[];
  aside: number;
  spare: number[];
  players: Player[];
  turn: number;
  over: boolean;
}

export const ANY = 0b111111110,
  bit = (card: number) => 1 << card;
export function shuffled(chance: () => number) {
  const all = CARDS.flatMap((c, k) => Array(c.count).fill(k) as number[]);
  for (let i = all.length - 1; i > 0; i--) {
    const j = Math.floor(chance() * (i + 1));
    [all[i], all[j]] = [all[j], all[i]];
  }
  return all;
}

/** One round, from the first card to the last. */
export class Round {
  s: State;
  constructor(s: State) {
    this.s = s;
  }
  static deal(players: number, first: number, chance: () => number) {
    const deck = shuffled(chance);
    const aside = deck.pop()!;
    const spare = players === 2 ? deck.splice(-SPARE) : [];
    const r = new Round({
      deck,
      aside,
      spare,
      turn: first,
      over: false,
      players: Array.from({ length: players }, () => ({
        hand: [deck.pop()!],
        out: false,
        safe: false,
        played: [],
        known: Array(players).fill(0),
        heard: ANY,
      })),
    });
    r.draw();
    return r;
  }
  copy() {
    const { s } = this;
    return new Round({
      ...s,
      deck: [...s.deck],
      players: s.players.map(p => ({ ...p, hand: [...p.hand], played: [...p.played], known: [...p.known] })),
    });
  }

  get in() {
    return this.s.players.flatMap((p, i) => (p.out ? [] : [i]));
  }
  /** Whom a card can be played on. */
  targets(card: number) {
    const { players, turn } = this.s;
    const { needs } = CARDS[card];
    return !needs ? [] : this.in.filter(i => (i === turn ? needs === 'any' : !players[i].safe));
  }
  /** Everything that whoever's turn it is may do. */
  moves(): Move[] {
    const { players, turn, over } = this.s;
    const { hand } = players[turn];
    const all: Move[] = [];
    if (over) return all;
    for (const card of new Set(hand)) {
      if (!playable(card, hand)) continue;
      const to = this.targets(card);
      if (!to.length) all.push({ card, target: -1, guess: -1 });
      for (const target of to)
        if (card === GUARD) for (let guess = PRIEST; guess <= PRINCESS; guess++) all.push({ card, target, guess });
        else all.push({ card, target, guess: -1 });
    }
    return all;
  }
  allowed(m: Move) {
    return this.moves().some(q => q.card === m.card && q.target === m.target && q.guess === m.guess);
  }

  /** Plays a card. Null if it is not allowed. */
  play(m: Move): Event | null {
    return this.allowed(m) ? this.act(m) : null;
  }
  /** The same without asking, for whoever took the move from `moves`. */
  act({ card, target, guess }: Move): Event {
    const { s } = this;
    const { players, turn } = s;
    const me = players[turn];
    const you = players[target] as Player | undefined;
    const e: Event = {
      who: turn,
      card,
      target,
      guess,
      hit: false,
      out: [],
      thrown: 0,
      idle: !!CARDS[card].needs && target < 0,
    };
    const drawn = me.hand[1];
    me.hand.splice(me.hand.lastIndexOf(card), 1);
    me.played.push(card);
    this.kept(turn, card, drawn);
    if (card === GUARD && you) {
      e.hit = you.hand[0] === guess;
      if (e.hit) this.leave(target, e);
      else you.heard &= ~bit(guess);
    } else if (card === PRIEST && you) me.known[target] = you.hand[0];
    else if (card === BARON && you) {
      const [a] = me.hand;
      const [b] = you.hand;
      me.known[target] = b;
      you.known[turn] = a;
      if (a !== b) {
        const low = a < b ? turn : target;
        const high = a < b ? target : turn;
        const over = Math.min(a, b);
        this.leave(low, e);
        for (let c = 1; c <= over; c++) players[high].heard &= ~bit(c);
      }
    } else if (card === HANDMAID) me.safe = true;
    else if (card === PRINCE && you) {
      e.thrown = you.hand.pop()!;
      you.played.push(e.thrown);
      this.forget(target);
      if (e.thrown === PRINCESS) this.leave(target, e);
      else you.hand.push(s.deck.pop() ?? this.last());
    } else if (card === KING && you) this.swap(turn, target);
    else if (card === PRINCESS) this.leave(turn, e);
    if (this.in.length < 2 || !s.deck.length) s.over = true;
    else {
      do s.turn = (s.turn + 1) % players.length;
      while (players[s.turn].out);
      players[s.turn].safe = false;
      this.draw();
    }
    return e;
  }
  private draw() {
    const { deck, players, turn } = this.s;
    players[turn].hand.push(deck.pop()!);
  }
  /** The card that was put aside before the round. */
  private last() {
    const { aside } = this.s;
    this.s.aside = 0;
    return aside;
  }
  private leave(i: number, e: Event) {
    const p = this.s.players[i];
    p.out = true;
    p.safe = false;
    e.out.push(i);
    p.played.push(...p.hand);
    p.hand = [];
    this.forget(i);
  }
  /** Nobody knows any more what this player holds. */
  private forget(i: number) {
    for (const p of this.s.players) p.known[i] = 0;
    this.s.players[i].heard = ANY;
  }
  /** Somebody drew a card and played one. Whoever knew the other one still knows it, and what everybody heard is true for it only if the played one was the new one. */
  private kept(i: number, card: number, drawn: number) {
    const { players } = this.s;
    const p = players[i];
    const [left] = p.hand;
    for (const q of players) if (q !== p && q.known[i] && (q.known[i] === card || q.known[i] !== left)) q.known[i] = 0;
    if (card !== drawn || p.heard & bit(card)) p.heard = ANY;
  }
  private swap(a: number, b: number) {
    const { players } = this.s;
    const A = players[a];
    const B = players[b];
    [A.hand, B.hand] = [B.hand, A.hand];
    [A.heard, B.heard] = [B.heard, A.heard];
    players.forEach((p, i) => {
      if (i !== a && i !== b) [p.known[a], p.known[b]] = [p.known[b], p.known[a]];
    });
    A.known[b] = B.hand[0];
    B.known[a] = A.hand[0];
  }
  /** Who gets a cube, once the round is over: the last one left, or whoever holds the highest card. If two hold the same, the one who put more on the table, or both. */
  get winners() {
    const { players } = this.s;
    const best = (all: number[], of: (i: number) => number) => {
      const most = Math.max(...all.map(of));
      return all.filter(i => of(i) === most);
    };
    return best(
      best(this.in, i => players[i].hand[0]),
      i => players[i].played.reduce((n, c) => n + c, 0),
    );
  }
}
/** Whether a card may be played out of this hand. The Countess goes first when the King or a Prince is there too. */
export const playable = (card: number, hand: number[]) =>
  card === COUNTESS || !hand.includes(COUNTESS) || (card !== KING && card !== PRINCE);
