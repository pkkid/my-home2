// The rules of the dart games, without any picture, so that they can be tested by themselves (tools/match.test.mjs). darts.ts throws, and chalk.ts writes the score.

export const GAMES = ['practice', '301', 'Around the Clock', 'High score', 'Cricket'] as const;
export const PRACTICE = 0,
  DOWN = 1,
  CLOCK = 2,
  HIGH = 3,
  CRICKET = 4,
  ROUNDS = 5;
/** Cricket: what has to be closed, the bull as 25. LAST: rounds of a game for two. The darts stray so much that closing everything takes both of them about 25 rounds, so after these the points decide. */
export const NUMBERS = [20, 19, 18, 17, 16, 15, 25],
  CLOSED = 3,
  LAST = 12;
/** open: still going. won: who won, 0 or 1, or 2 for a draw. left: somebody went away before the end. */
export type Ending = 'open' | 'won' | 'left';

export interface Hit {
  points: number;
  name: string;
}
/** The number that was hit, whatever the ring. 0 for a miss and for both parts of the bullseye. */
export const number = (h: Hit) => {
  const n = Number(/(\d+)$/.exec(h.name)?.[1] ?? 0);
  return h.points ? n : 0;
};
/** What a dart is worth in Cricket: which of NUMBERS it hit, or -1, and how many marks that makes. */
export const marks = (h: Hit): [number, number] => {
  const bull = h.points === 25 || h.points === 50 ? !number(h) : false;
  const i = NUMBERS.indexOf(bull ? 25 : number(h));
  return i < 0 ? [-1, 0] : [i, bull ? h.points / 25 : h.points / number(h)];
};

export class Match {
  /** Who plays, by the number of their character. The second is -1 while somebody plays alone. */
  players: [number, number] = [-1, -1];
  scores: [number, number] = [0, 0];
  turn: 0 | 1 = 0;
  ending: Ending = 'open';
  winner: 0 | 1 | 2 = 0;
  /** Cricket: the marks of both on each of NUMBERS, up to three. */
  marks: [number[], number[]] = [NUMBERS.map(() => 0), NUMBERS.map(() => 0)];
  /** Finished turns, of both together. */
  visits = 0;
  /** Darts of this turn, and whether it is over before the third one. */
  thrown = 0;
  bust = false;
  private before = 0;
  readonly game: number;
  constructor(game: number, first: number, second = -1) {
    this.game = game;
    this.players = [first, second];
    this.scores = this.game === DOWN ? [301, 301] : this.game === CLOCK ? [1, 1] : [0, 0];
    this.before = this.scores[0];
  }

  get two() {
    return this.players[1] >= 0;
  }
  get over() {
    return this.ending !== 'open';
  }
  /** The round that is being played, counted from 1. */
  get round() {
    return Math.floor(this.visits / (this.two ? 2 : 1)) + 1;
  }
  /** Whose turn it is. */
  get now() {
    return this.players[this.turn];
  }
  side(who: number): 0 | 1 | -1 {
    return who === this.players[0] ? 0 : who >= 0 && who === this.players[1] ? 1 : -1;
  }
  /** Whether no more darts may be thrown in this turn. */
  get done() {
    return this.over || this.bust || this.thrown >= 3;
  }

  /** One dart has landed. */
  land(h: Hit) {
    if (this.done) return;
    const { turn: t, scores: s } = this;
    if (!this.thrown) this.before = s[t];
    this.thrown++;
    if (this.game === DOWN) {
      if (h.points > s[t]) {
        this.bust = true;
        s[t] = this.before;
      } else {
        s[t] -= h.points;
        if (!s[t]) this.win(t);
      }
    } // more than what is left counts nothing, and the turn is over. No double is needed to finish
    else if (this.game === CLOCK) {
      if (number(h) === s[t]) {
        s[t]++;
        if (s[t] > 20) this.win(t);
      }
    } else if (this.game === HIGH) s[t] += h.points;
    else if (this.game === CRICKET) this.chalk(h);
    if (this.done && !this.over && this.game === HIGH && this.visits + 1 >= ROUNDS * (this.two ? 2 : 1))
      this.win(!this.two || s[0] > s[1] ? 0 : s[1] > s[0] ? 1 : 2);
  }
  private chalk(h: Hit) {
    const { turn: t, scores: s, marks: m } = this;
    const o = t ? 0 : 1;
    const [i, n] = marks(h);
    if (i >= 0) {
      const all = m[t][i] + n;
      m[t][i] = Math.min(CLOSED, all);
      if (this.two && m[o][i] < CLOSED) s[t] += Math.max(0, all - CLOSED) * NUMBERS[i];
    } // points only on what is closed here and still open there, and nobody needs any alone
    const sum = (k: number) => m[k].reduce((a, b) => a + b, 0);
    const ahead = s[0] - s[1] || sum(0) - sum(1);
    if (!this.open(t).length && (!this.two || s[t] >= s[o])) this.win(t);
    else if (this.two && this.done && this.visits + 1 >= LAST * 2) this.win(ahead > 0 ? 0 : ahead < 0 ? 1 : 2); // equal points: more marks
  }
  /** Which of NUMBERS somebody still has to close. */
  open(side: 0 | 1) {
    return NUMBERS.filter((_, i) => this.marks[side][i] < CLOSED);
  }
  /** All darts of whoever plays alone. */
  get darts() {
    return this.visits * 3 + this.thrown;
  }
  private win(w: 0 | 1 | 2) {
    this.ending = 'won';
    this.winner = w;
  }
  /** The darts are taken for the next turn. */
  next() {
    if (this.over || !this.done) return;
    this.visits++;
    this.thrown = 0;
    this.bust = false;
    if (this.two) this.turn = this.turn ? 0 : 1;
    this.before = this.scores[this.turn];
  }
  /** Somebody joins. Both begin anew, and what was thrown in this turn already counts. */
  join(who: number, landed: Hit[] = []) {
    const m = new Match(this.game, this.players[0], who);
    for (const h of landed) m.land(h);
    return m;
  }
  /** Somebody went away. */
  quit() {
    if (!this.over) this.ending = 'left';
  }

  /** For the other visitors: a few numbers. In Cricket, the marks of a player travel in the same number as their character. */
  get state() {
    return [
      this.game,
      ...this.players.map((who, k) => who + 5 * this.marks[k].reduce((a, v) => a * 4 + v, 0)),
      this.scores[0],
      this.scores[1],
      this.turn,
      this.visits,
      ['open', 'won', 'left'].indexOf(this.ending) * 100 + this.winner * 10 + this.thrown + (this.bust ? 5 : 0),
    ];
  }
  static from(n: number[]) {
    const ok = n.length === 8 && n.every(Number.isInteger) && n[0] > 0 && n[0] < GAMES.length;
    if (!ok) return null;
    const who = (v: number) => ((v + 1) % 5) - 1;
    const m = new Match(n[0], who(n[1]), who(n[2]));
    const k = n[7];
    m.marks = [n[1], n[2]].map(v => {
      let p = Math.floor((v + 1) / 5);
      return NUMBERS.map(() => {
        const d = p % 4;
        p = Math.floor(p / 4);
        return d;
      }).reverse();
    }) as [number[], number[]];
    m.scores = [n[3], n[4]];
    m.turn = n[5] ? 1 : 0;
    m.visits = n[6];
    m.ending = (['open', 'won', 'left'] as const)[Math.floor(k / 100)] ?? 'left';
    m.winner = (Math.floor(k / 10) % 10) as 0 | 1 | 2;
    m.bust = k % 10 >= 5;
    m.thrown = k % 5;
    m.before = m.scores[m.turn];
    return m;
  }

  /** What the board says beside the score of the one who throws. */
  aim() {
    const s = this.scores[this.turn];
    return this.game === DOWN
      ? `${s} to go`
      : this.game === CLOCK
        ? `Hit the ${Math.min(s, 20)}`
        : this.game === CRICKET
          ? (this.two && this.round >= LAST ? 'Last round. ' : '') +
            (this.open(this.turn).length
              ? `Still open: ${this.open(this.turn)
                  .map(v => (v === 25 ? 'bull' : v))
                  .join(', ')}`
              : 'All closed. Now it takes points')
          : `Round ${Math.min(this.round, ROUNDS)} of ${ROUNDS}`;
  }
}
