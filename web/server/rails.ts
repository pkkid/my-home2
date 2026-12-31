// The rules of the train game: cards, routes, tickets, the longest line, and the count. The map is our own, see rails-map.ts. rails-table.ts has the table around it: who plays, and whose turn it is.
import { CITIES, ROUTES, TICKETS } from './rails-map.ts';
export { CITIES, ROUTES, TICKETS };

/** Our own name (owner: never the name of another game). The box shows it too: draw it again after a change, see materials/print-game-rails/make.mjs. */
export const NAME = 'Cross Ties';
/** ANY: the engine, which goes with every color. As the color of a route: any one color will do. */
export const ANY = 8,
  COLORS = 9,
  EACH = 12,
  ENGINES = 14,
  CARS = 45,
  ROW = 5,
  LAST = 2,
  LONGEST = 10;
/** Points for a route of so many cars. */
export const POINTS = [0, 1, 2, 4, 7, 10, 15];

export const shuffle = <T>(all: T[], chance: () => number) => {
  for (let i = all.length - 1; i > 0; i--) {
    const j = Math.floor(chance() * (i + 1));
    [all[i], all[j]] = [all[j], all[i]];
  }
  return all;
};
/** All cards, one number each: their color. */
export const cards = () =>
  Array.from({ length: COLORS }, (_, c) => Array(c === ANY ? ENGINES : EACH).fill(c) as number[]).flat();
export const total = (hand: readonly number[]) => hand.reduce((a, b) => a + b, 0);
/** The other line of a double one, or -1. */
export const TWIN: readonly number[] = ROUTES.map(([a, b, , , pair], i) =>
  pair ? ROUTES.findIndex((r, j) => j !== i && r[0] === a && r[1] === b) : -1,
);
/** The routes at every city. */
export const AT: readonly (readonly number[])[] = CITIES.map((_, c) =>
  ROUTES.flatMap((r, i) => (r[0] === c || r[1] === c ? [i] : [])),
);
export const across = (route: number, from: number) =>
  ROUTES[route][0] === from ? ROUTES[route][1] : ROUTES[route][0];

/** Whether this player may still build there, cards aside. Nobody owns both lines of a double one, and with two or three players only one of them is used at all. */
export function open(route: number, who: number, owner: readonly number[], players: number) {
  if (owner[route] >= 0) return false;
  const twin = TWIN[route];
  const by = twin < 0 ? -1 : owner[twin];
  return by < 0 || (by !== who && players > 3);
}
/** Every way to pay for a route with this hand, as [color, engines]: with as few engines as possible first. color ANY: only engines. */
export function ways(route: number, hand: readonly number[]): [color: number, engines: number][] {
  const [, , long, want] = ROUTES[route];
  const all: [number, number][] = [];
  for (let c = 0; c < ANY; c++)
    if (want === ANY || want === c)
      for (let e = Math.max(0, long - hand[c]); e < long && e <= hand[ANY]; e++) all.push([c, e]);
  if (hand[ANY] >= long) all.push([ANY, long]);
  return all.sort((a, b) => a[1] - b[1] || hand[b[0]] - hand[a[0]]);
}
/** Which cities somebody has joined: two cities with the same number are connected. */
export function joined(who: number, owner: readonly number[]) {
  const of = CITIES.map((_, i) => i);
  const root = (i: number): number => (of[i] === i ? i : (of[i] = root(of[i])));
  owner.forEach((o, i) => {
    if (o === who) of[root(ROUTES[i][0])] = root(ROUTES[i][1]);
  });
  return of.map((_, i) => root(i));
}
export const reached = (ticket: number, net: readonly number[]) => net[TICKETS[ticket][0]] === net[TICKETS[ticket][1]];
/** The longest line somebody could ride without using a route twice. Cities may come again. */
export function longest(who: number, owner: readonly number[]): { cars: number; routes: number[] } {
  const used = new Set<number>();
  const way: number[] = [];
  let best = 0;
  let routes: number[] = [];
  const all = owner.flatMap((o, i) => (o === who ? [i] : []));
  const whole = all.reduce((s, i) => s + ROUTES[i][2], 0);
  const go = (city: number, cars: number) => {
    if (cars > best) {
      best = cars;
      routes = [...way];
    }
    if (best === whole) return;
    for (const r of AT[city])
      if (owner[r] === who && !used.has(r)) {
        used.add(r);
        way.push(r);
        go(across(r, city), cars + ROUTES[r][2]);
        way.pop();
        used.delete(r);
      }
  };
  for (const c of new Set(all.flatMap(i => [ROUTES[i][0], ROUTES[i][1]]))) go(c, 0);
  return { cars: best, routes };
}
export interface Count {
  /** For routes. */
  routes: number;
  /** For tickets, less those not reached. */
  tickets: number;
  /** Every ticket, and whether it was reached. */
  done: [ticket: number, reached: boolean][];
  line: number;
  bonus: number;
  sum: number;
}
export function count(owner: readonly number[], tickets: readonly (readonly number[])[]): Count[] {
  const lines = tickets.map((_, i) => longest(i, owner).cars);
  const most = Math.max(...lines);
  return tickets.map((own, i) => {
    const net = joined(i, owner);
    const routes = built(i, owner);
    const done = own.map((t): [number, boolean] => [t, reached(t, net)]);
    const sum = done.reduce((s, [t, ok]) => s + (ok ? 1 : -1) * TICKETS[t][2], 0);
    const bonus = most && lines[i] === most ? LONGEST : 0;
    return { routes, tickets: sum, done, line: lines[i], bonus, sum: routes + sum + bonus };
  });
}
/** The points for routes alone, which everybody can see. */
export const built = (who: number, owner: readonly number[]) =>
  owner.reduce((s, o, i) => s + (o === who ? POINTS[ROUTES[i][2]] : 0), 0);
/** Who won, one or more: by points, then by tickets reached, then by the longest line. */
export function winners(all: Count[]) {
  const key = (c: Count) => [c.sum, c.done.filter(d => d[1]).length, c.bonus];
  const more = (a: number[], b: number[]) => {
    const i = a.findIndex((v, k) => v !== b[k]);
    return i < 0 ? 0 : a[i] - b[i];
  };
  const best = all.map(key).reduce((a, b) => (more(b, a) > 0 ? b : a));
  return all.flatMap((c, i) => (more(key(c), best) ? [] : [i]));
}
