// The computer player of the train game. It looks for the cheapest way to join the cities on its tickets, collects the cards for that, and builds what somebody else could take first. It is only told what a
// player at the table knows. It runs in the service, because no page may know the cards of the others, so it has to be quick: a few milliseconds a move.
import { across, ANY, AT, CARS, CITIES, joined, open, POINTS, reached, ROUTES, TICKETS, total, ways } from './rails.ts';

/** What somebody at the table knows. */
export interface View {
  me: number;
  players: number;
  owner: readonly number[];
  cars: readonly number[];
  hand: readonly number[];
  tickets: readonly number[];
  row: readonly number[];
  deck: number;
  pile: number;
  /** One card is drawn already. */
  drawn: boolean;
  /** Turns that are left at the end of the game, or -1. */
  last: number;
}
export type Act = ['card', number] | ['claim', number, number, number] | ['tickets'] | null;
/** noise: how far off it is about what a way costs, which matters most. more: takes new tickets with at least so many cars left. greed: how much points count when it chooses a way. engines: takes open ones.
 *  misses: how often it does not look at the open cards. soon: what it is ready to pay for building at once, in cards it needs elsewhere and engines. hoard: with more cards than this it builds anyway. */
export const STRENGTHS: Record<
  number,
  { noise: number; more: number; greed: number; engines: boolean; misses: number; soon: number; hoard: number }
> = {
  1: { noise: 2.4, more: 99, greed: 0, engines: false, misses: 0.4, soon: 5, hoard: 14 },
  2: { noise: 0.8, more: 30, greed: 0.12, engines: true, misses: 0.12, soon: 5, hoard: 14 },
  3: { noise: 0, more: 14, greed: 0.3, engines: true, misses: 0, soon: 2.3, hoard: 16 },
};

/** The cheapest routes that still have to be built between two cities, or null if there is no way any more. */
function way(from: number, to: number, cost: readonly number[]): { cost: number; routes: number[] } | null {
  const far = CITIES.map(() => Infinity);
  const via = CITIES.map(() => -1);
  const left = new Set(far.keys());
  far[from] = 0;
  while (left.size) {
    let u = -1;
    for (const c of left) if (u < 0 || far[c] < far[u]) u = c;
    if (far[u] === Infinity || u === to) break;
    left.delete(u);
    for (const r of AT[u]) {
      const v = across(r, u);
      const d = far[u] + cost[r];
      if (d < far[v]) {
        far[v] = d;
        via[v] = r;
      }
    }
  }
  if (far[to] === Infinity) return null;
  const routes: number[] = [];
  for (let c = to; c !== from; c = across(via[c], c)) routes.push(via[c]);
  return { cost: far[to], routes };
}
const costs = (v: View, level: number, chance: () => number) => {
  const h = STRENGTHS[level] ?? STRENGTHS[2];
  return ROUTES.map(([, , long, color], i) =>
    v.owner[i] === v.me
      ? 0
      : !open(i, v.me, v.owner, v.players) || long > v.cars[v.me]
        ? Infinity
        : long + 0.6 - POINTS[long] * h.greed + (color === ANY ? -0.2 : 0) + chance() * h.noise * long,
  );
};
/** All routes for these tickets together: the way of one makes that of the next one cheaper. Tickets for which the cars do not last are left out. */
function plan(v: View, tickets: readonly number[], cost: readonly number[]) {
  const now = [...cost];
  const routes = new Set<number>();
  const given: number[] = [];
  let cars = v.cars[v.me];
  const left = [...tickets];
  while (left.length) {
    const all = left
      .map(t => ({ t, w: way(TICKETS[t][0], TICKETS[t][1], now) }))
      .sort((a, b) => (a.w?.cost ?? 999) - TICKETS[a.t][2] * 0.4 - (b.w?.cost ?? 999) + TICKETS[b.t][2] * 0.4);
    const { t, w } = all[0];
    left.splice(left.indexOf(t), 1);
    const fresh = w?.routes.filter(r => v.owner[r] !== v.me && !routes.has(r)) ?? [];
    const need = fresh.reduce((s, r) => s + ROUTES[r][2], 0);
    if (!w || need > cars) {
      given.push(t);
      continue;
    }
    cars -= need;
    for (const r of fresh) {
      routes.add(r);
      now[r] = 0;
    }
  }
  return { routes: [...routes], cars, given };
}
/** Which of the offered tickets it keeps. */
export function choose(
  v: View,
  offer: readonly number[],
  least: number,
  level: number,
  chance: () => number = Math.random,
): number[] {
  const cost = costs(v, level, chance);
  let best: number[] = [];
  let top = -Infinity;
  for (let m = 1; m < 1 << offer.length; m++) {
    const some = offer.filter((_, i) => (m >> i) & 1);
    if (some.length < least) continue;
    const all = [...v.tickets, ...some];
    const p = plan(v, all, cost);
    const used = v.cars[v.me] - p.cars;
    const worth =
      some.reduce((s, t) => s + (p.given.includes(t) ? -1.2 : 1) * TICKETS[t][2], 0) -
      used * (used > 34 ? 0.9 : 0.5) -
      (p.given.length ? 6 : 0) +
      chance() * (4 - level);
    if (worth > top) {
      top = worth;
      best = some;
    }
  }
  return best;
}
export function think(v: View, level: number, chance: () => number = Math.random): Act {
  const h = STRENGTHS[level] ?? STRENGTHS[2];
  const { hand, row, me, owner } = v;
  const net = joined(me, owner);
  const todo = v.tickets.filter(t => !reached(t, net));
  const cost = costs(v, level, chance);
  const { routes } = plan(v, todo, cost);
  const others = Math.min(...v.cars.filter((_, i) => i !== me));
  const hurry = v.last >= 0 || others < 8;
  const free = ROUTES.flatMap((r, i) => (open(i, me, owner, v.players) && r[2] <= v.cars[me] ? [i] : []));
  // Without a ticket to reach, the long routes are worth the most
  const goals = routes.length
    ? routes
    : free
        .map(i => ({ i, worth: POINTS[ROUTES[i][2]] / (1 + Math.max(0, lacks(i, hand))) }))
        .sort((a, b) => b.worth - a.worth)
        .slice(0, 3)
        .map(q => q.i);
  const need = Array(9).fill(0) as number[];
  for (const i of goals) {
    const [, , long, c] = ROUTES[i];
    if (c !== ANY) need[c] = Math.max(need[c], long);
  }
  /** What a payment costs: cards that something else needs, and engines. */
  const price = (i: number, [c, e]: [number, number]) => {
    const long = ROUTES[i][2];
    let p = e * 2.2;
    if (c !== ANY && ROUTES[i][3] === ANY) p += Math.max(0, need[c] - (hand[c] - (long - e))) * 1.1;
    return p;
  };
  const pay = (i: number) =>
    ways(i, hand)
      .map(w => ({ w, p: price(i, w) }))
      .sort((a, b) => a.p - b.p)[0];
  if (!v.drawn) {
    const can = goals
      .flatMap(i => {
        const q = pay(i);
        return q ? [{ i, ...q, worth: rare(i, v) * 3 + ROUTES[i][2] - q.p }] : [];
      })
      .sort((a, b) => b.worth - a.worth);
    const wait = !routes.length && !hurry && v.cars[me] > 12;
    if (
      can.length &&
      (!wait || POINTS[ROUTES[can[0].i][2]] >= 7) &&
      (can[0].p < h.soon || hurry || total(hand) > h.hoard)
    )
      return ['claim', can[0].i, ...can[0].w];
    if (hurry || total(hand) > 20) {
      const any = free
        .flatMap(i => {
          const q = pay(i);
          return q ? [{ i, ...q }] : [];
        })
        .sort((a, b) => POINTS[ROUTES[b.i][2]] - POINTS[ROUTES[a.i][2]])[0];
      if (any && (!routes.length || v.last >= 0 || total(hand) > 24)) return ['claim', any.i, ...any.w];
    }
    if (!todo.length && v.pile && !hurry && v.cars[me] >= h.more && others > 14) return ['tickets'];
  }
  if (v.deck && chance() < h.misses) return ['card', -1];
  // Cards: what a goal lacks, an engine if much is missing, and otherwise one that nobody sees
  const miss = need.map((n, c) => (c === ANY ? 0 : Math.max(0, n - hand[c])));
  const gray = Math.max(0, ...goals.map(i => (ROUTES[i][3] === ANY ? ROUTES[i][2] : 0)));
  const rich = hand.slice(0, ANY).indexOf(Math.max(...hand.slice(0, ANY)));
  const seen = row
    .map((c, i) => ({
      i,
      worth:
        c < 0 || (c === ANY && v.drawn)
          ? -9
          : c === ANY
            ? h.engines && total(miss) > 3
              ? 1.6
              : 0.4
            : miss[c]
              ? 2 + 1 / miss[c]
              : gray && c === rich && hand[c] < gray
                ? 1.7
                : 0.2,
    }))
    .sort((a, b) => b.worth - a.worth)[0];
  if (seen.worth > (v.deck ? 1 : -9)) return ['card', seen.i];
  if (v.deck) return ['card', -1];
  if (v.drawn) return null;
  for (const i of free) {
    const q = pay(i);
    if (q) return ['claim', i, ...q.w];
  }
  return v.pile ? ['tickets'] : null;
}
/** How many cards are missing for a route. */
const lacks = (i: number, hand: readonly number[]) => {
  const [, , long, c] = ROUTES[i];
  const most = c === ANY ? Math.max(...hand.slice(0, ANY)) : hand[c];
  return long - most - hand[ANY];
};
/** How soon somebody else could take it, from 0 to 1: single lines, and short ones. */
const rare = (i: number, v: View) =>
  (ROUTES[i][4] && v.players > 3 ? 0.3 : 0.7) + (ROUTES[i][2] < 3 ? 0.3 : 0) - (v.cars[v.me] === CARS ? 0.2 : 0);
