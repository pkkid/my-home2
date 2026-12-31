// Rock, paper, scissors between two visitors who stand near each other. The service holds what both chose until both are in, and nothing before that says more than that somebody
// has chosen. Then the choices go out together and cannot be changed any more, and the pages count down and show the hands at the same moment.
//
// What a visitor can ask for, as ["rps", what, ...]:
//   ask, who        wants to play with this character
//   yes | no        answers, or takes the question back
//   pick, 0..2, n   rock, paper, scissors. n: the number of the try, so that a late one does nothing
//   stop            walks away

import type { Around, Play } from './play.ts';

export const NEAR = 320,
  FAR = 600,
  HIGH = 130; // in centimeters: from how close somebody can be asked, how far they can move apart during a game, and how much higher one can stand
export const ASKED = 14_000,
  CHOOSE = 25_000,
  COUNT = 2100,
  SEEN = 2400,
  REST = 7000,
  QUIET = 12_000; // milliseconds to answer, to choose, from the first beat to the hands, how long a tie stays before the next try, how long the end stays, and how long nobody asks again after a no
export type How = 'won' | 'left' | 'late' | 'no';
/** two: who asked, and who was asked. try: counts up after a tie. ready: who has chosen. picks: only once both have. won: 0 or 1, or -1. wins: so far, while the two keep playing. since: milliseconds since this phase began. */
export interface Duel {
  two: [number, number];
  phase: 'ask' | 'choose' | 'show' | 'over';
  try: number;
  ready: [boolean, boolean];
  picks: [number, number] | null;
  won: number;
  wins: [number, number];
  how: How | null;
  since: number;
}
type Kept = Omit<Duel, 'ready' | 'picks' | 'since'> & { chosen: [number, number]; at: number };

/** Who wins: 0 or 1, or -1 for a tie. */
export const beats = (a: number, b: number) => (a === b ? -1 : (a - b + 3) % 3 === 1 ? 0 : 1);
const LAST = { ask: ASKED, choose: CHOOSE, show: COUNT + SEEN, over: REST } as const;

export class Signs implements Play {
  private all: Kept[] = [];
  /** Who said no to whom, and until when that counts. */
  private shy = new Map<string, number>();
  told(t: number): Duel[] | null {
    return this.all.length
      ? this.all.map(({ chosen, at, ...d }) => ({
          ...structuredClone(d),
          ready: [chosen[0] >= 0, chosen[1] >= 0],
          picks: chosen[0] >= 0 && chosen[1] >= 0 ? ([...chosen] as [number, number]) : null,
          since: Math.max(0, t - at),
        }))
      : null;
  }
  private of(who: number) {
    return this.all.find(d => d.two.includes(who));
  }
  private close(a: number, b: number, far: number, { at }: Around) {
    const p = at(a);
    const q = at(b);
    return !!p && !!q && Math.hypot(p[0] - q[0], p[2] - q[2]) <= far && Math.abs(p[1] - q[1]) <= HIGH;
  }

  ask(who: number, _key: string, m: unknown[], t: number, around: Around) {
    const late = this.tick(t);
    return this.act(who, m, t, around) || late;
  }
  private act(who: number, [what, a, b]: unknown[], t: number, around: Around): boolean {
    const d = this.of(who);
    const i = d ? d.two.indexOf(who) : -1;
    const busy = (x?: Kept) => !!x && x.phase !== 'over';
    if (what === 'ask') {
      if (
        typeof a !== 'number' ||
        a === who ||
        !around.here.includes(a) ||
        busy(d) ||
        !this.close(who, a, NEAR, around)
      )
        return false;
      const other = this.of(a);
      if (busy(other) || (this.shy.get(`${a}:${who}`) ?? 0) > t) return false;
      const again = d && d === other ? d : null;
      const wins: [number, number] = again
        ? again.two[0] === who
          ? [...again.wins]
          : [again.wins[1], again.wins[0]]
        : [0, 0];
      this.all = this.all.filter(x => x !== d && x !== other);
      this.all.push({ two: [who, a], phase: 'ask', try: 0, chosen: [-1, -1], won: -1, wins, how: null, at: t });
      return true;
    }
    if (!d || !busy(d)) return false;
    if (what === 'yes') {
      if (d.phase !== 'ask' || i !== 1) return false;
      if (!this.close(d.two[0], d.two[1], FAR, around)) this.end(d, 'left', -1, t);
      else {
        d.phase = 'choose';
        d.at = t;
      }
      return true;
    }
    if (what === 'no') {
      if (d.phase !== 'ask') return false;
      if (i === 1) {
        this.shy.set(`${who}:${d.two[0]}`, t + QUIET);
        this.end(d, 'no', -1, t);
      } else this.all = this.all.filter(x => x !== d);
      return true;
    }
    if (what === 'pick') {
      if (d.phase !== 'choose' || b !== d.try || (a !== 0 && a !== 1 && a !== 2) || d.chosen[i] >= 0) return false;
      if (!this.close(d.two[0], d.two[1], FAR, around)) {
        this.end(d, 'left', -1, t);
        return true;
      }
      d.chosen[i] = a;
      if (d.chosen[1 - i] < 0) return true;
      d.phase = 'show';
      d.at = t;
      d.won = beats(d.chosen[0], d.chosen[1]);
      return true;
    }
    if (what === 'stop') {
      if (d.phase === 'show') return false;
      this.end(d, 'left', -1, t);
      return true;
    }
    return false;
  }
  private end(d: Kept, how: How, won: number, t: number) {
    d.phase = 'over';
    d.how = how;
    d.won = won;
    d.at = t;
    if (how !== 'won') d.chosen = [-1, -1];
  }

  get due() {
    let first = Infinity;
    for (const d of this.all) first = Math.min(first, d.at + LAST[d.phase]);
    return first === Infinity ? null : first;
  }
  tick(t: number) {
    let any = false;
    for (const [k, v] of this.shy) if (v <= t) this.shy.delete(k);
    for (const d of [...this.all]) {
      if (t < d.at + LAST[d.phase]) continue;
      any = true;
      if (d.phase === 'over' || d.phase === 'ask') this.all = this.all.filter(x => x !== d);
      else if (d.phase === 'choose') this.end(d, 'late', -1, t);
      else if (d.won < 0) {
        d.phase = 'choose';
        d.try++;
        d.chosen = [-1, -1];
        d.at = t;
      } // the same again
      else {
        d.wins[d.won]++;
        this.end(d, 'won', d.won, t);
      }
    }
    return any;
  }
  leave(who: number, t: number) {
    const d = this.of(who);
    if (!d) return false;
    if (d.phase === 'over' || d.phase === 'ask') this.all = this.all.filter(x => x !== d);
    else this.end(d, 'left', -1, t);
    return true;
  }
  back() {
    return false;
  }
  playing() {
    return this.all.length > 0;
  }
  stays() {
    return this.all.length > 0;
  }
  rest() {
    this.load(null);
  }
  save() {
    return this.all;
  }
  load(s: unknown) {
    this.all = s ? (structuredClone(s) as Kept[]) : [];
    this.shy.clear();
  }
}
