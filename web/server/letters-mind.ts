// How a computer plays Sealed with Wax. It knows only what somebody in its place would know. It imagines a few hundred ways the hidden cards could be spread, plays each of them to the end in its head, and takes what
// went best. The service does this itself, in a few milliseconds, because no page may ever learn what a computer holds.
import { ANY, bit, CARDS, type Move, PRINCE, PRINCESS, Round, type State } from './letters.ts';

/** How many rounds a computer imagines for one card, how often it forgets what it has seen, and how often it just plays something, by its level. */
export const STRENGTHS = [
  { rounds: 0, forgets: 1, slips: 1 },
  { rounds: 14, forgets: 0.6, slips: 0.3 },
  { rounds: 60, forgets: 0.35, slips: 0.12 },
  { rounds: 1100, forgets: 0, slips: 0 },
];

/** A whole table as it could be, seen from one player. */
export function imagine(s: State, me: number, chance: () => number, forgets = false): Round {
  const own = s.players[me];
  const left = CARDS.map(c => c.count);
  const known = own.known.map(k => (forgets ? 0 : k));
  const r = new Round(s).copy();
  const { players } = r.s;
  for (const p of s.players) for (const c of p.played) left[c]--;
  for (const c of [...own.hand, ...s.spare]) left[c]--;
  const others = players.flatMap((p, i) => (i !== me && p.hand.length ? [i] : []));
  for (const i of others)
    if (known[i]) {
      left[known[i]]--;
      players[i].hand = [known[i]];
    }
  const pool = left.flatMap((n, c) => Array(Math.max(0, n)).fill(c) as number[]);
  const take = (fits: number) => {
    const good = pool.flatMap((c, k) => (fits & bit(c) ? [k] : []));
    const k = good.length ? good[Math.floor(chance() * good.length)] : Math.floor(chance() * pool.length);
    return pool.splice(k, 1)[0];
  };
  for (const i of others) if (!known[i]) players[i].hand = [take(forgets ? ANY : s.players[i].heard)];
  if (s.aside) r.s.aside = take(ANY);
  r.s.deck = s.deck.map(() => take(ANY));
  return r;
}
/** What somebody does without thinking much: keeps the higher card more often, and guesses what is likely. */
function usual(r: Round, chance: () => number): Move {
  const all = sane(r);
  const low = Math.min(...all.map(m => m.card));
  const some = chance() < 0.7 ? all.filter(m => m.card === low) : all;
  const m = some[Math.floor(chance() * some.length)];
  if (m.card === PRINCE && m.target === r.s.turn) {
    const [a, b] = r.s.players[m.target].hand;
    if ((a === PRINCE ? b : a) > 5) return some.find(q => q.target !== m.target) ?? m;
  }
  return m;
}
/** Nobody plays the Princess on purpose. There is always the other card. */
const sane = (r: Round) => r.moves().filter(m => m.card !== PRINCESS);
/** What a computer of this level plays now. */
export function think(s: State, level: number, chance: () => number = Math.random): Move {
  const { rounds, forgets, slips } = STRENGTHS[level];
  const me = s.turn;
  const first = new Round(s);
  const all = sane(first);
  if (all.length === 1) return all[0];
  if (chance() < slips) return usual(first, chance);
  const won = all.map(() => 0);
  const tries = Math.ceil(rounds / all.length);
  const dim = chance() < forgets;
  for (let k = 0; k < tries; k++) {
    const world = imagine(s, me, chance, dim);
    all.forEach((m, i) => {
      const r = world.copy();
      r.act(m);
      while (!r.s.over) r.act(usual(r, chance));
      const w = r.winners;
      if (w.includes(me)) won[i] += 1 / w.length;
    });
  }
  return all[won.indexOf(Math.max(...won))];
}
