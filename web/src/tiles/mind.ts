// The computer player of the tile game. It tries every place, turn, and figure, and judges the table afterwards: what is already paid, what will probably be finished with the tiles nobody has seen yet, and
// how many figures are left for later. It never knows more than a player at the table. Runs in worker.ts, and in tools/steeple-mind.test.mjs, which lets the strengths play each other.
import { EDGES, Match, type Move, onTable, PARTS, type Region } from '../../server/steeple.ts';

/** noise: how far its opinion is off, in points. fields: whether it knows what farms are worth. others: how much it minds what the others get. ahead: for how many of its best moves it also thinks about the answer. */
export const STRENGTHS: Record<
  number,
  { noise: number; fields: boolean; others: number; ahead: number; misses: number }
> = {
  1: { noise: 3.2, fields: false, others: 0, ahead: 0, misses: 0.45 },
  2: { noise: 2, fields: true, others: 0.5, ahead: 0, misses: 0.22 },
  3: { noise: 0, fields: true, others: 0.9, ahead: 5, misses: 0 },
};
/** What it thinks things are worth, in points. grow: every open end of a farm, up to most. stay: what it costs that a figure in a farm never comes home, at the beginning of the game. hope: how much a city beside a farm counts that is not finished. back: a figure that probably comes home. last, each: having a figure left at all, and every one of them. tries: a fitting tile comes to the right place in one of so many draws. */
export const HABITS = { grow: 0, most: 3, back: 1.4, last: 5, each: 1.3, tries: 14, city: 1.2, stay: 1.5, hope: 0.7 };
const STEP = [
  [0, 1],
  [1, 0],
  [0, -1],
  [-1, 0],
];
const LETTER = { field: 1, road: 2, city: 3, monastery: 0 };
/** Every kind of tile in its four turns, as four edges of two bits. */
const LOOKS = EDGES.map(e => [
  ...new Set([0, 1, 2, 3].map(t => [0, 1, 2, 3].reduce((n, i) => n | (LETTER[e[(i - t + 4) % 4]] << (2 * i)), 0))),
]);

class Judge {
  private odds = new Map<number, number>();
  private total: number;
  private rest: number[];
  private draws: number;
  constructor(rest: number[]) {
    this.rest = rest;
    this.total = rest.reduce((a, b) => a + b, 0);
    this.draws = this.total;
  }
  /** How probably somebody draws a tile for this place in the rest of the game, and lays it there. Never beyond the edge of the table. */
  private chance(m: Match, x: number, y: number) {
    if (!onTable(x, y)) return 0;
    let want = 0;
    let mask = 0;
    for (let e = 0; e < 4; e++) {
      const n = m.tile(x + STEP[e][0], y + STEP[e][1]);
      if (n < 0) continue;
      const t = m.tiles[n];
      want |= LETTER[EDGES[t.kind][(e + 2 - t.turn + 4) % 4]] << (2 * e);
      mask |= 3 << (2 * e);
    }
    const key = (mask << 8) | want;
    let p = this.odds.get(key);
    if (p === undefined) {
      let n = 0;
      this.rest.forEach((c, k) => {
        if (c && LOOKS[k].some(l => (l & mask) === want)) n += c;
      });
      p = n ? 1 - Math.pow(1 - Math.min(1, n / Math.max(1, this.total)), this.draws / HABITS.tries) : 0;
      this.odds.set(key, p);
    }
    return p;
  }
  /** How probably something gets finished. */
  private done(m: Match, r: Region) {
    if (!r.open) return 1;
    const cells = new Set<number>();
    let p = 1;
    const look = (x: number, y: number) => {
      const c = x * 512 + y;
      if (m.tile(x, y) >= 0 || cells.has(c)) return;
      cells.add(c);
      p *= this.chance(m, x, y);
    };
    if (r.kind === 'monastery') {
      const t = m.tiles[r.parts[0][0]];
      for (let dx = -1; dx < 2; dx++) for (let dy = -1; dy < 2; dy++) look(t.x + dx, t.y + dy);
      return p;
    }
    for (const [n, i] of r.parts) {
      const t = m.tiles[n];
      for (const port of ports(t.kind, i)) {
        const e = (port + t.turn) % 4;
        look(t.x + STEP[e][0], t.y + STEP[e][1]);
      }
    }
    return p;
  }
  /** What everybody will probably have at the end. */
  sums(m: Match, fields: boolean) {
    const v = [...m.score];
    const seen = new Set<number>();
    const turns = this.draws / m.players;
    const late = Math.min(1, turns / 9);
    const cities = new Map<number, number>();
    for (const f of m.folk) {
      const r = m.region(f.tile, f.part);
      if (seen.has(r.key)) continue;
      seen.add(r.key);
      let worth: number;
      const early = Math.min(1, turns / 25);
      if (r.kind === 'field') {
        if (!fields) continue;
        worth = 0;
        const once = new Set<number>();
        for (const [n, i] of r.parts)
          for (const t of touching(m.tiles[n].kind, i)) {
            const own = n * 16 + t;
            if (once.has(own)) continue;
            const city = m.region(n, t);
            for (const [a, b] of city.parts) once.add(a * 16 + b);
            let p = cities.get(city.key);
            if (p === undefined) cities.set(city.key, (p = this.done(m, city)));
            worth += 3 * (p === 1 ? 1 : p * HABITS.hope);
          }
        worth += Math.min(HABITS.most, r.open * HABITS.grow) * late;
        for (const g of r.folk) v[g.who] -= HABITS.stay * early;
      } else {
        const p = this.done(m, r);
        worth =
          r.kind === 'monastery'
            ? r.tiles.size + r.open * p * 0.8 + r.open * 0.45 * late
            : r.kind === 'road'
              ? r.tiles.size + 0.7 * late
              : (r.tiles.size + r.shields) * (1 + p) + HABITS.city * p * late;
        for (const g of r.folk) v[g.who] += p * HABITS.back * late;
      }
      for (const w of m.owners(r)) v[w] += worth;
    }
    for (let i = 0; i < v.length; i++) {
      const n = m.left(i);
      v[i] += late * (n > 0 ? HABITS.last : 0) + late * HABITS.each * n;
    }
    return v;
  }
}
const ports = (kind: number, part: number) => PARTS[kind][part].ports;
const touching = (kind: number, part: number) => PARTS[kind][part].cities;

export interface Thought {
  move: Move;
  value: number;
}
/** The next move of whoever's turn it is. rest: how many tiles of every kind nobody has seen. */
export function think(
  m: Match,
  who: number,
  kind: number,
  rest: number[],
  level: number,
  chance: () => number = Math.random,
  until = Infinity,
): Thought | null {
  const h = STRENGTHS[level] ?? STRENGTHS[2];
  const judge = new Judge(rest);
  const self = (v: number[]) => v[who] - h.others * Math.max(...v.filter((_, i) => i !== who));
  const all: (Thought & { after: Match })[] = [];
  const places = m.places(kind);
  const some = places.filter(() => chance() >= h.misses);
  const left = m.left(who);
  for (const p of some.length ? some : places)
    for (const part of [-1, ...(left ? m.spots(kind, p) : [])]) {
      if (!h.fields && part >= 0 && PARTS[kind][part].kind === 'field') continue;
      const after = m.copy();
      const move = { ...p, part };
      if (!after.lay(who, kind, move)) continue;
      all.push({ move, after, value: self(judge.sums(after, h.fields)) + (chance() + chance() - 1) * h.noise });
    }
  if (!all.length) return null;
  all.sort((a, b) => b.value - a.value);
  if (!h.ahead || !rest.some(n => n)) return all[0];
  // What the next player could make of it, with a few tiles that may well come
  const next = (who + 1) % m.players;
  const bag = rest.flatMap((n, k) => Array(n).fill(k) as number[]);
  const draws = Array.from({ length: Math.min(6, bag.length) }, () => bag[Math.floor(chance() * bag.length)]);
  const best = all.slice(0, h.ahead);
  for (const t of best) {
    if (performance.now() > until) break;
    let sum = 0;
    for (const k of draws) {
      let top = -Infinity;
      let mine = t.value;
      for (const p of t.after.places(k))
        for (const part of [-1, ...(t.after.left(next) ? t.after.spots(k, p) : [])]) {
          const c = t.after.copy();
          if (!c.lay(next, k, { ...p, part })) continue;
          const v = judge.sums(c, true);
          const theirs = v[next] - 0.9 * Math.max(...v.filter((_, i) => i !== next));
          if (theirs > top) {
            top = theirs;
            mine = self(v);
          }
        }
      sum += mine;
    }
    t.value = t.value * 0.35 + (sum / draws.length) * 0.65;
  }
  return best.sort((a, b) => b.value - a.value)[0];
}
