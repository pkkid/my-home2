// The rules of the tile game Field and Steeple, which are those of the real base game of Carcassonne: which tiles there are, where they fit, who owns a road, city, monastery, or farm, and what it is worth.
// Nothing in here knows about visitors, time, or pictures. steeple-table.ts says who plays, and the page and the computer player use the same rules.
//
// Edges are numbered clockwise: 0 north, 1 east, 2 south, 3 west. Farms count in halves of an edge, also clockwise: 0 and 1 are the west and east half of the north edge, and so on.

/** What the game is called, on the box and on the page. After changing it, draw the box again with materials/print-game-steeple/make.mjs. */
export const NAME = 'Field and Steeple';

export type Feature = 'road' | 'city' | 'field' | 'monastery';
/** ports: the edges it reaches, or the halves of edges for a field. cities: which cities of the same tile a field touches. */
export interface Part {
  kind: Feature;
  ports: number[];
  shield: boolean;
  cities: number[];
}
/** city, road: groups of edges that belong together. bars: groups of edges that keep fields apart, where roads meet or end at a city. */
interface Plan {
  count: number;
  city?: string[];
  road?: string[];
  bars?: string[];
  shield?: boolean;
  monastery?: boolean;
}

// The 72 tiles of the base game. The kinds, how many there are of each, and how their fields hang together were checked against the list in the printed rules and against the tile list of an open source Carcassonne program.
const PLANS: Plan[] = [
  { count: 8, road: ['NS'] },
  { count: 9, road: ['SW'] },
  { count: 4, road: ['E', 'S', 'W'], bars: ['ESW'] },
  { count: 1, road: ['N', 'E', 'S', 'W'], bars: ['NESW'] },
  { count: 4, monastery: true },
  { count: 2, monastery: true, road: ['S'] },
  { count: 5, city: ['N'] },
  { count: 4, city: ['N'], road: ['EW'] },
  { count: 3, city: ['N'], road: ['ES'] },
  { count: 3, city: ['N'], road: ['SW'] },
  { count: 3, city: ['N'], road: ['E', 'S', 'W'], bars: ['ESW'] },
  { count: 3, city: ['N', 'S'] },
  { count: 2, city: ['N', 'E'] },
  { count: 3, city: ['NE'] },
  { count: 2, city: ['NE'], shield: true },
  { count: 3, city: ['NE'], road: ['SW'] },
  { count: 2, city: ['NE'], road: ['SW'], shield: true },
  { count: 1, city: ['EW'] },
  { count: 2, city: ['EW'], shield: true },
  { count: 3, city: ['NEW'] },
  { count: 1, city: ['NEW'], shield: true },
  { count: 1, city: ['NEW'], road: ['S'], bars: ['NESW'] },
  { count: 2, city: ['NEW'], road: ['S'], bars: ['NESW'], shield: true },
  { count: 1, city: ['NESW'], shield: true },
];
/** The tile that lies on the table when a game begins. */
export const START = 7,
  FOLK = 7,
  TILES = PLANS.reduce((n, p) => n + p.count, 0);
export const COUNTS = PLANS.map(p => p.count);

const edges = (s: string) => [...s].map(c => 'NESW'.indexOf(c));
/** Fields are what is left between the cities and roads: two halves of edges belong together unless something that crosses the tile lies between them. */
function build(p: Plan): Part[] {
  const cities = (p.city ?? []).map(edges);
  const roads = (p.road ?? []).map(edges);
  const walls = [...cities, ...roads, ...(p.bars ?? []).map(edges)].filter(g => g.length > 1);
  const built = new Set(cities.flat());
  const free = Array.from({ length: 8 }, (_, h) => h).filter(h => !built.has(h >> 1));
  const side = (h: number) => walls.map(g => g.filter(e => 2 * e + 0.5 < h).length % g.length).join();
  const fields = new Map<string, number[]>();
  for (const h of free) fields.set(side(h), [...(fields.get(side(h)) ?? []), h]);
  const parts: Part[] = [
    ...cities.map(ports => ({ kind: 'city' as const, ports, shield: !!p.shield, cities: [] })),
    ...roads.map(ports => ({ kind: 'road' as const, ports, shield: false, cities: [] })),
  ];
  if (p.monastery) parts.push({ kind: 'monastery', ports: [], shield: false, cities: [] });
  // Beside a city lies the first field one meets on the way around the tile, unless the same city comes first
  const beside = (g: number[]) =>
    new Set(
      g.flatMap(e =>
        [1, -1].map(d => {
          for (let i = 1; i < 8; i++) {
            const h = (2 * e + (d > 0 ? 1 : 0) + d * i + 16) % 8;
            if (g.includes(h >> 1)) return -1;
            if (!built.has(h >> 1)) return h;
          }
          return -1;
        }),
      ),
    );
  for (const ports of fields.values())
    parts.push({
      kind: 'field',
      ports,
      shield: false,
      cities: cities.flatMap((g, i) => (ports.some(h => beside(g).has(h)) ? [i] : [])),
    });
  return parts;
}
export const PARTS: Part[][] = PLANS.map(build);
/** What every edge of a tile is. */
export const EDGES: Feature[][] = PARTS.map(parts =>
  [0, 1, 2, 3].map(e => parts.find(p => p.kind !== 'field' && p.ports.includes(e))?.kind ?? 'field'),
);
const STEP = [
  [0, 1],
  [1, 0],
  [0, -1],
  [-1, 0],
];
const across = (h: number) => (h === 2 || h === 3 || h > 5 ? 9 : 5) - h;

/** turn: quarter turns clockwise. part: where a figure stands, or -1. */
export interface Move {
  x: number;
  y: number;
  turn: number;
  part: number;
}
export interface Laid {
  x: number;
  y: number;
  kind: number;
  turn: number;
}
export interface Folk {
  tile: number;
  part: number;
  who: number;
}
/** Everything that hangs together. open: edges where it can still grow, or empty places around a monastery. */
export interface Region {
  kind: Feature;
  parts: [number, number][];
  tiles: Set<number>;
  open: number;
  shields: number;
  folk: Folk[];
  key: number;
}
/** What scored: for whom, how much, and which tiles and figures belong to it. */
export interface Score {
  kind: Feature;
  points: number;
  who: number[];
  tiles: number[];
  folk: Folk[];
}

/** House rule (owner): a tile that would not lie fully on the table cannot be laid. So many tiles fit to each side of the first one, and to the front and back: the dining table is 1.92 x 1.02 m, a tile is
 *  SIZE wide, and the score board and the bag keep the two ends of the table. */
export const SIZE = 0.045,
  REACH = [14, 10];
export const onTable = (x: number, y: number) => Math.abs(x) <= REACH[0] && Math.abs(y) <= REACH[1];
const cell = (x: number, y: number) => (x + 100) * 256 + y + 100;

export class Match {
  readonly tiles: Laid[] = [];
  folk: Folk[] = [];
  readonly score: number[];
  private at = new Map<number, number>();
  readonly players: number;
  constructor(players: number) {
    this.players = players;
    this.score = Array(players).fill(0);
    this.put({ x: 0, y: 0, kind: START, turn: 0 });
  }
  copy() {
    const m = new Match(this.players);
    m.tiles.length = 0;
    m.tiles.push(...this.tiles);
    m.at = new Map(this.at);
    m.folk = [...this.folk];
    this.score.forEach((s, i) => {
      m.score[i] = s;
    });
    return m;
  }
  private put(t: Laid) {
    this.at.set(cell(t.x, t.y), this.tiles.length);
    this.tiles.push(t);
  }
  /** The number of the tile there, or -1. */
  tile(x: number, y: number) {
    return this.at.get(cell(x, y)) ?? -1;
  }
  /** How many figures somebody has left. */
  left(who: number) {
    return FOLK - this.folk.filter(f => f.who === who).length;
  }

  fits(kind: number, x: number, y: number, turn: number) {
    if (!onTable(x, y) || this.tile(x, y) >= 0) return false;
    let any = false;
    for (let e = 0; e < 4; e++) {
      const n = this.tile(x + STEP[e][0], y + STEP[e][1]);
      if (n < 0) continue;
      any = true;
      const t = this.tiles[n];
      if (EDGES[kind][(e - turn + 4) % 4] !== EDGES[t.kind][(e + 2 - t.turn + 4) % 4]) return false;
    }
    return any;
  }
  /** Every place and turn that is allowed. Tiles that look the same after a turn are listed for each of them. */
  places(kind: number) {
    const seen = new Set<number>();
    const all: { x: number; y: number; turn: number }[] = [];
    for (const t of this.tiles)
      for (const [dx, dy] of STEP) {
        const x = t.x + dx;
        const y = t.y + dy;
        const c = cell(x, y);
        if (seen.has(c) || this.at.has(c)) continue;
        seen.add(c);
        for (let turn = 0; turn < 4; turn++) if (this.fits(kind, x, y, turn)) all.push({ x, y, turn });
      }
    return all;
  }

  region(tile: number, part: number): Region {
    const kind = PARTS[this.tiles[tile].kind][part].kind;
    const r: Region = { kind, parts: [], tiles: new Set(), open: 0, shields: 0, folk: [], key: Infinity };
    const seen = new Set([tile * 16 + part]);
    const todo: [number, number][] = [[tile, part]];
    for (let q = todo.pop(); q; q = todo.pop()) {
      const [n, i] = q;
      const t = this.tiles[n];
      const p = PARTS[t.kind][i];
      r.parts.push(q);
      r.tiles.add(n);
      r.key = Math.min(r.key, n * 16 + i);
      if (p.shield) r.shields++;
      for (const f of this.folk) if (f.tile === n && f.part === i) r.folk.push(f);
      if (kind === 'monastery') {
        for (let dx = -1; dx < 2; dx++)
          for (let dy = -1; dy < 2; dy++) {
            const o = this.tile(t.x + dx, t.y + dy);
            if (o < 0) r.open++;
            else r.tiles.add(o);
          }
        continue;
      }
      const half = kind === 'field';
      for (const port of p.ports) {
        const h = half ? (port + 2 * t.turn) % 8 : (port + t.turn) % 4;
        const e = half ? h >> 1 : h;
        const o = this.tile(t.x + STEP[e][0], t.y + STEP[e][1]);
        if (o < 0) {
          r.open++;
          continue;
        }
        const u = this.tiles[o];
        const want = half ? (across(h) - 2 * u.turn + 8) % 8 : (e + 2 - u.turn + 4) % 4;
        const j = PARTS[u.kind].findIndex(s => (s.kind === 'field') === half && s.ports.includes(want));
        const id = o * 16 + j;
        if (!seen.has(id)) {
          seen.add(id);
          todo.push([o, j]);
        }
      }
    }
    return r;
  }
  /** The parts of a tile where a figure could go if it were laid there. That comes before anything is paid, so figures that go home by this tile still count. */
  spots(kind: number, { x, y, turn }: { x: number; y: number; turn: number }) {
    const n = this.tiles.length;
    this.put({ x, y, kind, turn });
    const all = PARTS[kind].map((_, i) => i).filter(i => !this.region(n, i).folk.length);
    this.tiles.pop();
    this.at.delete(cell(x, y));
    return all;
  }
  /** The finished cities beside a field. */
  cities(r: Region) {
    const done = new Set<number>();
    for (const [n, i] of r.parts)
      for (const t of PARTS[this.tiles[n].kind][i].cities) {
        const city = this.region(n, t);
        if (!city.open) done.add(city.key);
      }
    return done.size;
  }
  /** What something is worth now. over: the game is over, so what is not finished counts less. */
  worth(r: Region, over = false) {
    if (r.kind === 'road') return r.tiles.size;
    if (r.kind === 'monastery') return r.tiles.size;
    if (r.kind === 'field') return 3 * this.cities(r);
    return (r.tiles.size + r.shields) * (over && r.open ? 1 : 2);
  }
  /** Whoever has the most figures there. With a tie, everybody who has as many. */
  owners(r: Region) {
    const n = Array(this.players).fill(0);
    for (const f of r.folk) n[f.who]++;
    const most = Math.max(...n);
    return most ? n.flatMap((v, i) => (v === most ? [i] : [])) : [];
  }
  private pay(r: Region, over: boolean): Score {
    const who = this.owners(r);
    const points = this.worth(r, over);
    for (const w of who) this.score[w] += points;
    return { kind: r.kind, points, who, tiles: [...r.tiles], folk: r.folk };
  }

  /** Lays the tile, puts a figure on it, and pays for everything that is finished by it. Null, and nothing changed, if that is not allowed. */
  lay(who: number, kind: number, { x, y, turn, part }: Move): Score[] | null {
    if (![x, y, turn, part].every(Number.isInteger) || turn < 0 || turn > 3 || !this.fits(kind, x, y, turn))
      return null;
    const n = this.tiles.length;
    this.put({ x, y, kind, turn });
    if (part !== -1) {
      if (part < 0 || part >= PARTS[kind].length || !this.left(who) || this.region(n, part).folk.length) {
        this.tiles.pop();
        this.at.delete(cell(x, y));
        return null;
      }
      this.folk = [...this.folk, { tile: n, part, who }];
    }
    const done: Region[] = [];
    const keys = new Set<number>();
    const look = (tile: number, i: number) => {
      const r = this.region(tile, i);
      if (!r.open && !keys.has(r.key)) {
        keys.add(r.key);
        done.push(r);
      }
    };
    PARTS[kind].forEach((p, i) => {
      if (p.kind === 'road' || p.kind === 'city') look(n, i);
    });
    for (let dx = -1; dx < 2; dx++)
      for (let dy = -1; dy < 2; dy++) {
        const o = this.tile(x + dx, y + dy);
        if (o >= 0)
          PARTS[this.tiles[o].kind].forEach((p, i) => {
            if (p.kind === 'monastery') look(o, i);
          });
      }
    const paid = done.filter(r => r.folk.length).map(r => this.pay(r, false));
    const home = new Set(paid.flatMap(s => s.folk));
    this.folk = this.folk.filter(f => !home.has(f));
    return paid;
  }
  /** The last count. The figures stay where they are, to show what they were for. */
  finish(): Score[] {
    const keys = new Set<number>();
    const all: Score[] = [];
    for (const f of this.folk) {
      const r = this.region(f.tile, f.part);
      if (!keys.has(r.key)) {
        keys.add(r.key);
        all.push(this.pay(r, true));
      }
    }
    return all;
  }
}
/** All tiles except the one on the table, in the order they come out of the bag. */
export function bag(chance: () => number) {
  const all = COUNTS.flatMap((n, k) => Array(k === START ? n - 1 : n).fill(k) as number[]);
  for (let i = all.length - 1; i > 0; i--) {
    const j = Math.floor(chance() * (i + 1));
    [all[i], all[j]] = [all[j], all[i]];
  }
  return all;
}
